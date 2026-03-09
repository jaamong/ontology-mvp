"""LLM 추상화 레이어 — BaseLLMClient 정의."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class ChatResponse:
    text: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)


class BaseLLMClient(ABC):
    """Anthropic / OpenAI 공통 인터페이스."""

    @abstractmethod
    def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> ChatResponse: ...

    @abstractmethod
    def append_assistant_turn(
        self,
        messages: list[dict],
        response: ChatResponse,
    ) -> None:
        """assistant 메시지를 messages에 인플레이스 추가."""
        ...

    @abstractmethod
    def append_tool_result(
        self,
        messages: list[dict],
        tool_call_id: str,
        name: str,
        result: str,
    ) -> None:
        """tool 실행 결과를 messages에 인플레이스 추가."""
        ...
