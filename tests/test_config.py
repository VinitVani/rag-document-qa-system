import pytest
from pydantic import ValidationError

from ragqa.config import Settings, get_settings


def test_defaults_come_from_env():
    s = get_settings()
    assert s.llm_provider == "mock"
    assert s.embed_provider == "mock"
    assert s.anthropic_model == "claude-opus-5-5"


def test_env_override(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_EFFORT", "high")
    s = Settings()
    assert s.llm_provider == "anthropic"
    assert s.anthropic_effort == "high"


def test_reads_dotenv_file(tmp_path, monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER")
    (tmp_path / ".env").write_text("LLM_PROVIDER=openai\nOPENAI_MODEL=gpt-test\n")
    s = Settings()
    assert s.llm_provider == "openai"
    assert s.openai_model == "gpt-test"


def test_rejects_unknown_provider(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "nope")
    with pytest.raises(ValidationError):
        Settings()
