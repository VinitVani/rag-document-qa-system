import os

import pytest

from ragqa.config import get_settings


@pytest.fixture(autouse=True)
def _isolated_settings(monkeypatch, tmp_path):
    """Run every test in mock mode, ignoring any real .env or exported keys."""
    saved_env = dict(os.environ)  # load_dotenv writes os.environ directly; restore after
    monkeypatch.chdir(tmp_path)  # no .env here
    for var in ("LLM_PROVIDER", "EMBED_PROVIDER", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("EMBED_PROVIDER", "mock")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
    os.environ.clear()
    os.environ.update(saved_env)
