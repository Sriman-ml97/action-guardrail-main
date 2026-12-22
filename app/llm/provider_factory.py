import logging

from app.llm.base import LLMProvider

logger = logging.getLogger("action-guardrails")

PROVIDER_MAP: dict[str, type[LLMProvider]] = {}


def _load_providers():
    from app.llm.openai_provider import OpenAIProvider
    from app.llm.anthropic_provider import AnthropicProvider

    PROVIDER_MAP["openai"] = OpenAIProvider
    PROVIDER_MAP["anthropic"] = AnthropicProvider

    try:
        from app.llm.bedrock_provider import BedrockProvider
        PROVIDER_MAP["bedrock"] = BedrockProvider
    except Exception as e:
        logger.debug("Bedrock provider not available: %s", e)


_load_providers()


def get_provider(name: str) -> LLMProvider:
    name = name.lower()
    if name not in PROVIDER_MAP:
        available = list(PROVIDER_MAP.keys())
        raise ValueError(f"Unknown provider '{name}'. Available: {available}")

    provider_cls = PROVIDER_MAP[name]

    if name == "anthropic":
        from app.core.config import settings
        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY not set. Cannot use Anthropic provider.")

    if name == "openai":
        from app.core.config import settings
        if not settings.openai_api_key and not settings.groq_api_key:
            raise ValueError("No API key found. Set OPENAI_API_KEY or GROQ_API_KEY.")

    logger.info("Creating provider: %s", name)
    return provider_cls()


def list_providers() -> list[str]:
    return list(PROVIDER_MAP.keys())
