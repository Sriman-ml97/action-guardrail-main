import json
import logging

from app.core.config import settings
from app.llm.base import LLMProvider, LLMResponse, ToolCall

logger = logging.getLogger("action-guardrails")

try:
    import boto3
    HAS_BOTO3 = True
except ImportError:
    HAS_BOTO3 = False
    logger.info("boto3 not installed — BedrockProvider unavailable")


class BedrockProvider(LLMProvider):
    def __init__(self):
        self.model_id = settings.bedrock_model_id or "anthropic.claude-3-sonnet-20240229"
        self.region = settings.aws_region or "us-east-1"

        if not HAS_BOTO3:
            raise RuntimeError(
                "boto3 is required for BedrockProvider. Install it with: pip install boto3"
            )

        self._client = boto3.client("bedrock-runtime", region_name=self.region)

    async def generate_response(self, system_prompt: str, user_message: str) -> LLMResponse:
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1024,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_message}],
        })
        response = self._client.invoke_model(
            modelId=self.model_id,
            contentType="application/json",
            accept="application/json",
            body=body,
        )
        result = json.loads(response["body"].read())
        content = result.get("content", [{}])[0].get("text", "")
        return LLMResponse(
            content=content,
            provider="bedrock",
            model=self.model_id,
        )

    async def generate_tool_call(self, system_prompt: str, user_message: str) -> ToolCall | None:
        raise NotImplementedError("Tool calls not yet supported for Bedrock")

    async def chat(self, messages: list[dict]) -> str:
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1024,
            "messages": messages,
        })
        response = self._client.invoke_model(
            modelId=self.model_id,
            contentType="application/json",
            accept="application/json",
            body=body,
        )
        result = json.loads(response["body"].read())
        return result.get("content", [{}])[0].get("text", "")
