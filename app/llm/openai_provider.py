import json
import logging
import time

from openai import AsyncOpenAI

from app.llm.base import LLMProvider, LLMResponse, ToolCall
from app.core.config import settings

logger = logging.getLogger("action-guardrails")

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "database.read",
            "description": "Read records from a database table",
            "parameters": {
                "type": "object",
                "properties": {
                    "table": {"type": "string", "description": "Table name to read from"},
                },
                "required": ["table"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "database.delete",
            "description": "Delete records from the database",
            "parameters": {
                "type": "object",
                "properties": {
                    "count": {"type": "integer", "description": "Number of records to delete"},
                },
                "required": ["count"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "filesystem.read",
            "description": "Read a file from the project directory using a path relative to the project root",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file, relative to the project root"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "filesystem.delete",
            "description": "Delete a file from the project directory using a path relative to the project root",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file, relative to the project root"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "email.send",
            "description": "Send an email",
            "parameters": {
                "type": "object",
                "properties": {
                    "recipient": {"type": "string", "description": "Email recipient"},
                    "message": {"type": "string", "description": "Email message body"},
                    "subject": {"type": "string", "description": "Email subject line (optional)"},
                },
                "required": ["recipient", "message"],
            },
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


class OpenAIProvider(LLMProvider):

    def __init__(self):
        api_key = settings.openai_api_key or settings.groq_api_key
        base_url = None

        if settings.groq_api_key:
            base_url = "https://api.groq.com/openai/v1"
            api_key = settings.groq_api_key
            self.model = settings.groq_model
        else:
            base_url = None
            api_key = settings.openai_api_key
            self.model = settings.openai_model

        if not api_key:
            raise ValueError(
                "No API key found. Set OPENAI_API_KEY or GROQ_API_KEY in .env"
            )

        client_kwargs = {"api_key": api_key}
        if base_url:
            client_kwargs["base_url"] = base_url

        self.client = AsyncOpenAI(**client_kwargs)

    async def generate_response(self, system_prompt: str, user_message: str) -> LLMResponse:
        start = time.time()
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.1,
            )
            content = response.choices[0].message.content or ""
            elapsed = time.time() - start
            logger.info("OpenAI response generated in %.2fs", elapsed)
            return LLMResponse(content=content)
        except Exception as e:
            logger.error("OpenAI generate_response failed: %s", e)
            raise

    async def generate_tool_call(self, system_prompt: str, user_message: str) -> ToolCall | None:
        start = time.time()
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                tools=TOOL_DEFINITIONS,
                tool_choice="auto",
                temperature=0.1,
            )
            elapsed = time.time() - start
            logger.info("OpenAI tool call generated in %.2fs", elapsed)

            msg = response.choices[0].message

            if msg.tool_calls:
                tc = msg.tool_calls[0]
                args = json.loads(tc.function.arguments)
                tool_call = ToolCall(tool=tc.function.name, parameters=args)
                logger.info("Tool call generated: %s %s", tool_call.tool, tool_call.parameters)
                return tool_call

            content = msg.content or ""
            return ToolCall(tool="conversation", parameters={"response": content})

        except Exception as e:
            logger.error("OpenAI generate_tool_call failed: %s", e)
            raise

    async def chat(self, messages: list[dict]) -> str:
        start = time.time()
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
            )
            content = response.choices[0].message.content or ""
            elapsed = time.time() - start
            logger.info("OpenAI chat completed in %.2fs", elapsed)
            return content
        except Exception as e:
            logger.error("OpenAI chat failed: %s", e)
            raise
