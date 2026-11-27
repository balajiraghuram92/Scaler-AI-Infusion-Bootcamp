"""Offline doubles for the graph tests. Fictional data only.

Model replies are scripted by role, not by call order. RoleFakeModel routes each prompt to the first role whose
marker the prompt contains. That role's GenericFakeChatModel then returns its next scripted reply.

Roles:
- policy_grader and check_grader: matched by the grader markers in app.graph.router.
- policy_answer: matched by POLICY_ANSWER_MARK from app.policy.answer. There is no catch-all route, so a prompt
  with no marker raises KeyError.
"""

import itertools
import json
from datetime import date
from typing import TYPE_CHECKING, Any

from langchain_core.language_models import BaseChatModel
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

if TYPE_CHECKING:  # annotation only; the real import happens inside make_logging_store (phase rule above)
    from app.policy.store import InMemoryPolicyStore

# Phase rule: no app.graph, app.policy or other later-phase import at the top of this file. Each function that needs
# one imports it when it runs, so a Phase 1 or site test that imports this module still collects.

AS_OF = date(2026, 11, 26)
REQUESTER = "requester-asha"  # fictional user ids
REVIEWER = "reviewer-ravi"

SUPPORTED = '{"supported": true, "reason": "the quoted text supports the statement"}'
NOT_SUPPORTED = '{"supported": false, "reason": "the quote does not show the requirement is met"}'
NO_POLICY_VERDICT = '{"verdict": "unknown", "clause_ids": [], "rationale": "no scripted policy answer"}'


def policy_met(clause_id: str) -> str:
    return json.dumps({"verdict": "met", "clause_ids": [clause_id], "rationale": "the clause states the control"})


class RoleFakeModel(BaseChatModel):
    """Routes each prompt to a scripted role. routes is a list of (role name, marker, GenericFakeChatModel).
    Records the role of every call in `seen`. A prompt that matches no role raises, so a missing script fails loudly."""

    routes: list[Any] = Field(default_factory=list)
    seen: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "role-fake"

    def _generate(
        self, messages: list[BaseMessage], stop: list[str] | None = None, run_manager: Any = None, **kwargs: Any
    ) -> ChatResult:
        prompt = str(messages[-1].content)
        for role, marker, script in self.routes:
            if marker.lower() in prompt.lower():
                self.seen.append(role)
                reply = script.invoke(messages)
                return ChatResult(generations=[ChatGeneration(message=AIMessage(content=str(reply.content)))])
        raise KeyError(f"no scripted role matches this prompt: {prompt[:80]!r}")


def scripted(text: str) -> GenericFakeChatModel:
    """A GenericFakeChatModel that returns this text on every call."""
    return GenericFakeChatModel(messages=itertools.repeat(AIMessage(content=text)))


def make_model(
    *, policy_reply: str = NO_POLICY_VERDICT, policy_grade: str = SUPPORTED, check_grade: str = SUPPORTED
) -> RoleFakeModel:
    from app.graph.router import CHECK_GRADER_MARK, POLICY_GRADER_MARK
    from app.policy.answer import POLICY_ANSWER_MARK

    return RoleFakeModel(
        routes=[
            ("policy_grader", POLICY_GRADER_MARK, scripted(policy_grade)),
            ("check_grader", CHECK_GRADER_MARK, scripted(check_grade)),
            ("policy_answer", POLICY_ANSWER_MARK, scripted(policy_reply)),
        ]
    )


def make_logging_store() -> "InMemoryPolicyStore":
    """One fictional policy clause for the requester, on the logging requirement."""
    from app.policy.store import InMemoryPolicyStore, PolicyChunk

    store = InMemoryPolicyStore()
    store.add(
        [
            PolicyChunk(
                chunk_id="P1",
                user_id=REQUESTER,
                doc_id="logging-policy",
                section="4 Logging",
                text="Audit logs are kept for 12 months.",
            )
        ]
    )
    return store
