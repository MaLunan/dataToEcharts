"""LLM abstraction — decouple agent logic from the specific LLM backend."""
from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class LLMCallable(Protocol):
    async def __call__(
        self,
        messages: list[dict],
        *,
        system: str | None = None,
    ) -> str: ...


class OpenAILLM:
    """LLM backend using LangChain + OpenAI-compatible endpoint."""

    def __init__(self) -> None:
        from langchain_openai import ChatOpenAI
        from .config import OPENAI_BASE_URL, OPENAI_MODEL
        self._llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0, base_url=OPENAI_BASE_URL)

    async def __call__(
        self,
        messages: list[dict],
        *,
        system: str | None = None,
    ) -> str:
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
        lc_msgs: list = []
        if system:
            lc_msgs.append(SystemMessage(content=system))
        for m in messages:
            role = m.get("role", "user")
            content = m.get("content", "")
            if role == "user":
                lc_msgs.append(HumanMessage(content=content))
            elif role == "assistant":
                lc_msgs.append(AIMessage(content=content))
        result = await self._llm.ainvoke(lc_msgs)
        return result.content
