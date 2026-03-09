"""Anthropic Claude 구현체."""
import os

import anthropic

from llm.base import BaseLLMClient, ChatResponse, ToolCall

_DEFAULT_MODEL = "claude-sonnet-4-6"
_DEFAULT_MAX_TOKENS = 4096


class AnthropicClient(BaseLLMClient):
    def __init__(
        self,
        model: str = _DEFAULT_MODEL,
        max_tokens: int = _DEFAULT_MAX_TOKENS,
        system: str | None = None,
    ) -> None:
        self._client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        self._model = model
        self._max_tokens = max_tokens
        self._system = system

    def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> ChatResponse:
        kwargs: dict = dict(
            model=self._model,
            max_tokens=self._max_tokens,
            messages=messages,
        )
        if self._system:
            kwargs["system"] = self._system
        if tools:
            kwargs["tools"] = tools

        resp = self._client.messages.create(**kwargs)

        text: str | None = None
        tool_calls: list[ToolCall] = []

        for block in resp.content:
            if block.type == "text":
                text = block.text
            elif block.type == "tool_use":
                tool_calls.append(
                    ToolCall(id=block.id, name=block.name, arguments=block.input)
                )

        return ChatResponse(text=text, tool_calls=tool_calls)

    def append_assistant_turn(
        self,
        messages: list[dict],
        response: ChatResponse,
    ) -> None:
        """Anthropic 형식 assistant 메시지를 messages에 추가.

        tool_use 블록이 있으면 content 리스트 형태로 추가한다.
        """
        content: list[dict] = []
        if response.text:
            content.append({"type": "text", "text": response.text})
        for tc in response.tool_calls:
            content.append(
                {
                    "type": "tool_use",
                    "id": tc.id,
                    "name": tc.name,
                    "input": tc.arguments,
                }
            )
        messages.append({"role": "assistant", "content": content})

    def append_tool_result(
        self,
        messages: list[dict],
        tool_call_id: str,
        name: str,
        result: str,
    ) -> None:
        """Anthropic 형식 tool 결과를 messages에 추가."""
        # Anthropic은 여러 tool_result를 하나의 user 메시지 content 리스트에 넣는다.
        # 마지막 메시지가 이미 tool_result user 메시지이면 content에 append한다.
        tool_result_block = {
            "type": "tool_result",
            "tool_use_id": tool_call_id,
            "content": result,
        }
        if (
            messages
            and messages[-1]["role"] == "user"
            and isinstance(messages[-1]["content"], list)
            and messages[-1]["content"]
            and messages[-1]["content"][0].get("type") == "tool_result"
        ):
            messages[-1]["content"].append(tool_result_block)
        else:
            messages.append({"role": "user", "content": [tool_result_block]})
