from collections.abc import Iterator
import json
import os
from pathlib import Path
import sys
from typing import Any

API_DIR = Path(__file__).resolve().parents[1]
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://postgres:postgres@127.0.0.1:5433/trip_buddy")

import booking_agent.main  # noqa: E402,F401 - let all load_dotenv(override=True) run first
import core.llminfo  # noqa: E402,F401
import core.users  # noqa: E402,F401

# Prevent LangSmith client/network calls during offline pytest runs after load_dotenv(override=True)
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["DATABASE_URL"] = "postgresql+psycopg://postgres:postgres@127.0.0.1:5433/trip_buddy"

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from langchain_core.tools import tool
from pydantic import Field, PrivateAttr

from bots.trip_buddy.store import trip_cost


class FakeToolCallingLLM(BaseChatModel):
    """Scripted offline chat model returning deterministic AIMessages and supporting bind_tools() + streaming."""

    responses: list[AIMessage]
    seen_messages: list[list[BaseMessage]] = Field(default_factory=list)
    _cursor: int = PrivateAttr(default=0)

    @property
    def _llm_type(self) -> str:
        return "fake-tool-calling"

    def bind_tools(self, tools: Any, **kwargs: Any) -> "FakeToolCallingLLM":
        return self

    def _next_message(self, messages: list[BaseMessage]) -> AIMessage:
        self.seen_messages.append(list(messages))
        if self._cursor < len(self.responses):
            msg = self.responses[self._cursor]
            self._cursor += 1
        else:
            msg = self.responses[-1]
        return msg

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=self._next_message(messages))])

    def _stream(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> Iterator[ChatGenerationChunk]:
        msg = self._next_message(messages)
        if msg.tool_calls:
            tc_chunks = [
                {
                    "name": tc["name"],
                    "args": json.dumps(tc["args"]),
                    "id": tc.get("id", f"call-{i}"),
                    "index": i,
                }
                for i, tc in enumerate(msg.tool_calls)
            ]
            yield ChatGenerationChunk(message=AIMessageChunk(content="", tool_call_chunks=tc_chunks))
            return

        text = str(msg.content or "")
        for i in range(0, max(len(text), 1), 8):
            chunk_text = text[i : i + 8]
            yield ChatGenerationChunk(message=AIMessageChunk(content=chunk_text))


def make_fake_trip_tools() -> list[Any]:
    """Create offline fake LangChain tools matching ALLOWED_TOOL_NAMES."""

    @tool
    def lookup_destination(place: str) -> dict[str, Any]:
        """Lookup fake destination."""
        return {"found": True, "place_id": "GOA", "name": "Goa", "best_months": "Nov-Feb"}

    @tool
    def search_stays(place_id: str, max_price: int | None = None) -> list[dict[str, Any]]:
        """List fake stays."""
        rows = [
            {"stay_id": 1, "place_id": "GOA", "stay_name": "Palm Grove", "room_price_per_night": 2000},
            {"stay_id": 2, "place_id": "GOA", "stay_name": "Taj Exotica", "room_price_per_night": 6000},
        ]
        if max_price is not None:
            rows = [r for r in rows if r["room_price_per_night"] <= max_price]
        return rows

    @tool
    def get_weather(place_id: str, days: int = 3) -> dict[str, Any]:
        """Fake weather forecast."""
        return {"found": True, "place_id": place_id, "forecast_days": days, "daily": {"rain": [0, 0]}}

    @tool
    def compute_trip_cost(
        travel_cost_per_person: int,
        room_price_per_night: int,
        daily_spend_per_person: int,
        people: int = 2,
        nights: int = 2,
    ) -> dict[str, int]:
        """Fake cost calculator delegating to single trip_cost helper."""
        return trip_cost(travel_cost_per_person, room_price_per_night, daily_spend_per_person, people, nights)

    @tool
    def search_travel_tips_tool(query: str, place_id: str | None = None) -> list[dict[str, Any]]:
        """Fake travel tips."""
        return [{"doc_id": "goa-monsoon-1", "content": "Avoid swimming during heavy July swells."}]

    return [lookup_destination, search_stays, get_weather, compute_trip_cost, search_travel_tips_tool]
