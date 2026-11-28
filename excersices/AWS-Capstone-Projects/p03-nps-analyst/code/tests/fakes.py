"""Offline fake chat model. It routes on markers in the prompt, so parallel analysts always get their own reply."""

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

SCORE_JSON = '{"summary": "NPS is low and falling fast."}'
VOC_JSON = '{"root_causes": ["login and OTP failures"], "summary": "Detractors cannot log in."}'
CHURN_JSON = '{"loud_vs_costly": "Wealth is quiet but costly.", "summary": "Money sits in Wealth."}'
PLAN_JSON = '{"why": "Login fixes recover the most NPS points."}'

# Figures match the fictional fixture: +7.5 overall, -30.8 latest month, 29.25 lakh at house rates, +15.0 top fix.
GOOD_BRIEF = """# NPS brief
ALERT: RED. Latest month NPS is -30.8, down from +40.0 in July.
HOW BAD: overall NPS is +7.5 on 40 answers.
WHY: login and OTP failures lead the detractor themes.
MONEY AT RISK: 29.25 lakh at house rates.
WHAT WE FIX FIRST: login_otp, worth +15.0 NPS points.
CALL BACK THIS WEEK: 10 detractors, 84.9 lakh.
DATA CAVEATS: one score-comment mismatch; every month is low sample."""

BAD_BRIEF = GOOD_BRIEF.replace("+7.5", "7.5")  # the sign is part of the fact


class RoutedFakeChat(BaseChatModel):
    rules: list[tuple[str, str]] = Field(default_factory=list)
    calls: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "routed-fake"

    def _generate(self, messages: list[BaseMessage], stop: list[str] | None = None,
                  run_manager: Any = None, **kwargs: Any) -> ChatResult:
        text = "\n".join(str(m.content) for m in messages)
        for marker, reply in self.rules:
            if marker in text:
                self.calls.append(marker)
                return ChatResult(generations=[ChatGeneration(message=AIMessage(content=reply))])
        raise AssertionError("RoutedFakeChat: no rule matched the prompt")


def standard_rules(first: str = GOOD_BRIEF, retry: str = GOOD_BRIEF) -> list[tuple[str, str]]:
    """Analyst JSON is fixed. The writer's first draft is `first`; a retry (failures listed) is `retry`."""
    return [
        ("ROLE:score_analyst", SCORE_JSON),
        ("ROLE:voice_of_customer", VOC_JSON),
        ("ROLE:churn_risk", CHURN_JSON),
        ("ROLE:action_planner", PLAN_JSON),
        ("FACT CHECK FAILURES", retry),
        ("ROLE:report_writer", first),
    ]


class FailingChat(BaseChatModel):
    """Every call raises, as a provider timeout or outage would. No canned reply is returned."""

    @property
    def _llm_type(self) -> str:
        return "failing-fake"

    def _generate(self, messages: list[BaseMessage], stop: list[str] | None = None,
                  run_manager: Any = None, **kwargs: Any) -> ChatResult:
        raise TimeoutError("provider timed out (offline fake)")
