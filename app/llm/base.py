from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ToolCall:
    tool: str
    parameters: dict


@dataclass
class LLMResponse:
    content: str
    tool_call: ToolCall | None = None


class LLMProvider(ABC):

    @abstractmethod
    async def generate_response(self, system_prompt: str, user_message: str) -> LLMResponse:
        ...

    @abstractmethod
    async def generate_tool_call(self, system_prompt: str, user_message: str) -> ToolCall | None:
        ...

    @abstractmethod
    async def chat(self, messages: list[dict]) -> str:
        ...
