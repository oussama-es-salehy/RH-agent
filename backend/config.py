from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openrouter_api_key: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    
    gemma_model: str = "google/gemma-4-31b-it:free"
    gemma_api_endpoint: str = "https://openrouter.ai/api/v1/chat/completions"
    qwen_model: str = "qwen/qwen3-coder:free"
    qwen_api_endpoint: str = "https://openrouter.ai/api/v1/chat/completions"

    # ─── Supabase ────────────────────────────────────────────────
    supabase_url: str = ""
    supabase_key: str = ""

    @property
    def supabase_enabled(self) -> bool:
        return bool(self.supabase_url and self.supabase_key)

    # ─── PostgreSQL local (repli si Supabase absent) ─────────────
    use_memory_only: bool = False
    database_url: str = ""
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"
    postgres_db: str = "cv_analyzer"

    @property
    def resolved_database_url(self) -> str:
        if self.use_memory_only:
            return ""
        if self.database_url:
            return self.database_url
        if self.postgres_host and self.postgres_db:
            return (
                f"postgresql://{self.postgres_user}:{self.postgres_password}"
                f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
            )
        return ""

    max_cvs_per_batch: int = 50
    document_to_image_dpi: int = 300
    enable_image_extraction: bool = False
    max_file_size_mb: int = 10
    max_concurrent_cvs: int = 1
    openrouter_retry_max: int = 4
    openrouter_retry_delay: float = 5.0
    openrouter_request_delay: float = 2.0
    openrouter_single_shot: bool = True


settings = Settings()
