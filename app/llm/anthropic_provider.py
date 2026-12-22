import json
import logging
import time

from anthropic import AsyncAnthropic

from app.llm.base import LLMProvider, LLMResponse, ToolCall
from app.core.config import settings

logger = logging.getLogger("action-guardrails")

ANTHROPIC_TOOLS = [
    {
        "name": "database.read",
        "description": "Read records from a database table",
        "input_schema": {
            "type": "object",
            "properties": {
                "table": {"type": "string", "description": "Table name to read from"},
            },
            "required": ["table"],
        },
    },
    {
        "name": "database.delete",
        "description": "Delete records from the database",
        "input_schema": {
            "type": "object",
            "properties": {
                "count": {"type": "integer", "description": "Number of records to delete"},
            },
            "required": ["count"],
        },
    },
    {
        "name": "filesystem.read",
        "description": "Read a file from the project directory using a path relative to the project root",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the file, relative to the project root"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "filesystem.delete",
        "description": "Delete a file from the project directory using a path relative to the project root",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the file, relative to the project root"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "email.send",
        "description": "Send an email",
        "input_schema": {
            "type": "object",
            "properties": {
                "recipient": {"type": "string", "description": "Email recipient"},
                "message": {"type": "string", "description": "Email message body"},
                "subject": {"type": "string", "description": "Email subject line (optional)"},
            },
            "required": ["recipient", "message"],
        },
    },
]

SYSTEM_PROMPT = """You are an AI assistant that helps users by executing tools.

Available tools:
- database.read(table: str) - Read records from a database table
- database.delete(count: int) - Delete a number of database records
- filesystem.read(path: str) - Read a file from the project directory (path is relative to the project root)
- filesystem.delete(path: str) - Delete a file from the project directory (path is relative to the project root)
- email.send(recipient: str, message: str, subject: str) - Send an email

When a user asks you to perform an action, call the appropriate tool directly by its exact name with the correct parameters.
If the user's request doesn't require a tool, respond conversationally."""


class AnthropicProvider(LLMProvider):

    def __init__(self):
        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY not set in .env")
        self.client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        self.model = settings.anthropic_model

    async def generate_response(self, system_prompt: str, user_message: str) -> LLMResponse:
        start = time.time()
        try:
            response = await self.client.messages.create(
                model=self.model,
                system=system_prompt,
                messages=[{"role": "user", "content": user_message}],
                max_tokens=1024,
            )
            content = response.content[0].text if response.content else ""
            elapsed = time.time() - start
            logger.info("Anthropic response generated in %.2fs", elapsed)
            return LLMResponse(content=content)
        except Exception as e:
            logger.error("Anthropic generate_response failed: %s", e)
            raise

    async def generate_tool_call(self, system_prompt: str, user_message: str) -> ToolCall | None:
        start = time.time()
        try:
            response = await self.client.messages.create(
                model=self.model,
                system=system_prompt,
                messages=[{"role": "user", "content": user_message}],
                tools=ANTHROPIC_TOOLS,
                max_tokens=1024,
            )
            elapsed = time.time() - start
            logger.info("Anthropic tool call generated in %.2fs", elapsed)

            for block in response.content:
                if block.type == "tool_use":
                    tool_call = ToolCall(
                        tool=block.name,
                        parameters=block.input,
                    )
                    logger.info("Tool call generated: %s %s", tool_call.tool, tool_call.parameters)
                    return tool_call

                if block.type == "text":
                    return ToolCall(tool="conversation", parameters={"response": block.text})

            return None

        except Exception as e:
            logger.error("Anthropic generate_tool_call failed: %s", e)
            raise

    async def chat(self, messages: list[dict]) -> str:
        start = time.time()
        try:
            system = messages[0]["content"] if messages[0]["role"] == "system" else ""
            user_msgs = [m for m in messages if m["role"] != "system"]
            response = await self.client.messages.create(
                model=self.model,
                system=system,
                messages=user_msgs,
                max_tokens=1024,
            )
            content = response.content[0].text if response.content else ""
            elapsed = time.time() - start
            logger.info("Anthropic chat completed in %.2fs", elapsed)
            return content
        except Exception as e:
            logger.error("Anthropic chat failed: %s", e)
            raise
