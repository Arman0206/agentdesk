"""Central configuration. Everything is overridable via env vars (12-factor)."""
from functools import lru_cache
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # provider: "mock" (offline, deterministic) | "gemini" (Gemini API / AI Studio key, free tier)
    #           | "vertex" (Gemini on Vertex AI, needs a billed GCP project)
    #           | "azure" (OpenAI models on Azure; LLM_MODEL = the Azure deployment name)
    llm_provider: str = "mock"
    embedding_provider: str = "hash"  # "hash" | "gemini" | "vertex"
    gemini_api_key: SecretStr = SecretStr("")          # from https://aistudio.google.com/app/apikey -- never commit it
    gemini_embedding_model: str = "gemini-embedding-001"  # verify the current name in AI Studio
    llm_cache: bool = True              # replay saved LLM answers (saves free-tier quota)
    llm_cache_dir: str = ".llm_cache"
    gemini_min_interval_s: float = 4.0  # client-side throttle to stay under free-tier requests/minute
    azure_openai_endpoint: str = ""                      # https://<resource>.openai.azure.com/
    azure_openai_api_key: SecretStr = SecretStr("")      # never commit it
    azure_openai_api_version: str = "2025-04-01-preview"
    azure_reasoning_effort: str = "low"                  # "" for non-reasoning models (sends temperature=0.2)
    gcp_project: str = ""
    gcp_location: str = "us-central1"
    llm_model: str = "gemini-3.8-flash"
    embedding_model: str = "text-embedding-005"

    # retrieval
    chroma_dir: str = ".chroma"
    top_k: int = 5
    rrf_k: int = 60
    min_score: float = 0.0

    # agent loop
    max_react_steps: int = 4
    max_revisions: int = 2

    # service
    api_key: SecretStr = SecretStr("")  # if empty, auth is disabled (local dev only)
    rate_limit_per_min: int = 30  # per client IP, protects the free Gemini quota
    data_dir: str = "data"
    trace_file: str = "traces.jsonl"
    orders_db: str = "data/orders.db"

    # console (web app): persistence + login
    db_path: str = "data/agentdesk.db"
    jwt_secret: SecretStr = SecretStr("")   # >= 32 chars; if empty, a random per-process secret is used (logins reset on restart)
    jwt_ttl_minutes: int = 480
    admin_email: str = ""                   # first-run admin (only created when the users table is empty)
    admin_password: SecretStr = SecretStr("")
    demo_seed: bool = False                 # create admin@demo.test / agent@demo.test (password "demo-password") on an empty DB: demos only
    console_dir: str = "frontend/dist"      # built console to serve; if the folder is missing the root redirects to /docs
    cors_origins: str = ""                  # comma-separated; leave empty when the console is served by this app


def reveal(v) -> str:
    """Return the plain value of a SecretStr (or str). Only call this at the point of use."""
    return v.get_secret_value() if hasattr(v, "get_secret_value") else str(v or "")


@lru_cache
def get_settings() -> Settings:
    return Settings()
