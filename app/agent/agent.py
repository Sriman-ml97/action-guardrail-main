import logging
import time

from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.base import LLMProvider
from app.llm.provider_factory import get_provider
from app.agent.tool_executor import ToolExecutor
from app.services.guardrail_service import GuardrailService
from app.core.config import settings

logger = logging.getLogger("action-guardrails")

AGENT_SYSTEM_PROMPT = """You are an AI assistant integrated with an Action Guardrail system.

Available tools:
- database.read(table: str) - Read records from a database table
- database.delete(count: int) - Delete a number of database records
- filesystem.read(path: str) - Read a file from the project directory (path is relative to the project root)
- filesystem.delete(path: str) - Delete a file from the project directory (path is relative to the project root)
- email.send(recipient: str, message: str, subject: str) - Send an email

When a user asks you to perform an action, call the appropriate tool with correct parameters.
If the request doesn't need a tool, respond conversationally."""


class AgentService:

    def __init__(self, guardrail_service: GuardrailService):
        self.guardrail_service = guardrail_service
        self.tool_executor = ToolExecutor(guardrail_service)
        self._provider_cache: dict[str, LLMProvider] = {}

    def _get_provider(self, provider_name: str) -> LLMProvider:
        if provider_name not in self._provider_cache:
            self._provider_cache[provider_name] = get_provider(provider_name)
        return self._provider_cache[provider_name]

    async def process_message(
        self,
        provider_name: str,
        message: str,
        db: AsyncSession,
    ) -> dict:
        start = time.time()
        provider = self._get_provider(provider_name)

        if settings.llm_log_prompts:
            logger.info("Agent prompt: %s", message)

        tool_call = await provider.generate_tool_call(AGENT_SYSTEM_PROMPT, message)

        if tool_call is None:
            elapsed = time.time() - start
            logger.info("Agent: no tool call generated (%.2fs)", elapsed)
            return {
                "response": "I couldn't determine what tool to use for your request.",
                "tool_call": None,
                "guardrail_decision": None,
                "execution_status": "no_tool",
                "latency_seconds": round(elapsed, 2),
            }

        if tool_call.tool == "conversation":
            elapsed = time.time() - start
            logger.info("Agent: conversational response (%.2fs)", elapsed)
            return {
                "response": tool_call.parameters.get("response", ""),
                "tool_call": None,
                "guardrail_decision": None,
                "execution_status": "conversation",
                "latency_seconds": round(elapsed, 2),
            }

        logger.info(
            "Agent: tool call generated — %s %s",
            tool_call.tool,
            tool_call.parameters,
        )

        exec_result = await self.tool_executor.execute(
            tool=tool_call.tool,
            parameters=tool_call.parameters,
            db=db,
        )

        elapsed = time.time() - start
        exec_result["latency_seconds"] = round(elapsed, 2)
        exec_result["tool_call"] = {
            "tool": tool_call.tool,
            "parameters": tool_call.parameters,
        }
        exec_result["guardrail_decision"] = exec_result.get("decision")

        logger.info(
            "Agent: completed — decision=%s status=%s (%.2fs)",
            exec_result.get("decision"),
            exec_result.get("status"),
            elapsed,
        )

        return exec_result
