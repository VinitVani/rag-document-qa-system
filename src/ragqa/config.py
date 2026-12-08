"""Runtime configuration, read from environment variables and an optional .env file."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import find_dotenv, load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

LLMProvider = Literal["openai", "anthropic", "ollama", "mock"]
EmbedProvider = Literal["openai", "local", "ollama", "mock"]
Effort = Literal["low", "medium", "high", "xhigh", "max"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_provider: LLMProvider = "ollama"
    embed_provider: EmbedProvider = "local"

    # API keys are not stored here: the OpenAI and Anthropic SDKs read them from the
    # environment themselves (Anthropic also accepts an `ant auth login` profile).
    openai_model: str = "gpt-4o-mini"
    openai_embed_model: str = "text-embedding-3-small"

    anthropic_model: str = "claude-opus-5-5"
    anthropic_effort: Effort = "medium"
    anthropic_fallbacks: Literal["default", "off"] = "default"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    ollama_embed_model: str = "nomic-embed-text"
    ollama_num_ctx: int = 8192

    local_embed_model: str = "BAAI/bge-small-en-v1.5"

    index_dir: Path = Path("index")
    request_timeout: float = 120.0


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    # Export ./.env into os.environ so the provider SDKs can see OPENAI_API_KEY etc.
    # usecwd=True matches Settings(env_file=".env"); the default would search upward
    # from this package's own directory instead of the folder you run ragqa in.
    load_dotenv(find_dotenv(usecwd=True), override=False)
    return Settings()
