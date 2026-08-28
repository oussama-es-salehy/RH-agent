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
    
    # Gemma via OpenRouter — extraction par image uniquement
    gemma_model: str = "google/gemma-4-31b-it:free"
    gemma_api_endpoint: str = "https://openrouter.ai/api/v1/chat/completions"

    # ─── Supabase ────────────────────────────────────────────────
    supabase_url: str = ""
    supabase_key: str = ""

    @property
    def supabase_enabled(self) -> bool:
        return bool(self.supabase_url and self.supabase_key)

    # ─── Traitement des lots ─────────────────────────────────────
    max_cvs_per_batch: int = 50
    document_to_image_dpi: int = 300
    enable_image_extraction: bool = False
    max_file_size_mb: int = 10
    openrouter_retry_max: int = 4
    openrouter_retry_delay: float = 5.0
    openrouter_request_delay: float = 2.0


settings = Settings()
