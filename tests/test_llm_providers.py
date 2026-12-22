import pytest
from unittest.mock import patch, AsyncMock, MagicMock

from app.llm.base import ToolCall, LLMResponse
from app.llm.provider_factory import get_provider, list_providers


class TestProviderFactory:
    def test_get_provider_unknown(self):
        with pytest.raises(ValueError, match="Unknown provider"):
            get_provider("unknown_provider")

    def test_get_provider_case_insensitive(self):
        with patch("app.core.config.settings.openai_api_key", "test-key"):
            provider = get_provider("OpenAI")
        assert provider is not None

    def test_list_providers(self):
        providers = list_providers()
        assert isinstance(providers, list)
        assert "openai" in providers
        assert "anthropic" in providers
        assert "bedrock" in providers
        assert "mock" not in providers
        assert len(providers) >= 3

    def test_get_openai_raises_without_key(self):
        with patch("app.core.config.settings.openai_api_key", None):
            with patch("app.core.config.settings.groq_api_key", None):
                with pytest.raises(ValueError, match="API key"):
                    get_provider("openai")

    def test_get_anthropic_raises_without_key(self):
        with patch("app.core.config.settings.anthropic_api_key", None):
            with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
                get_provider("anthropic")

    def test_provider_map_contains_expected_keys(self):
        from app.llm.provider_factory import PROVIDER_MAP
        assert "openai" in PROVIDER_MAP
        assert "anthropic" in PROVIDER_MAP
        assert "bedrock" in PROVIDER_MAP
        assert "mock" not in PROVIDER_MAP


class TestToolCallDataclass:
    def test_tool_call_creation(self):
        tc = ToolCall(tool="database.delete", parameters={"count": 10})
        assert tc.tool == "database.delete"
        assert tc.parameters == {"count": 10}

    def test_tool_call_equality(self):
        tc1 = ToolCall(tool="test", parameters={"key": "val"})
        tc2 = ToolCall(tool="test", parameters={"key": "val"})
        assert tc1 == tc2


class TestLLMResponseDataclass:
    def test_response_without_tool_call(self):
        resp = LLMResponse(content="Hello")
        assert resp.content == "Hello"
        assert resp.tool_call is None

    def test_response_with_tool_call(self):
        tc = ToolCall(tool="test", parameters={})
        resp = LLMResponse(content="Done", tool_call=tc)
        assert resp.content == "Done"
        assert resp.tool_call == tc
