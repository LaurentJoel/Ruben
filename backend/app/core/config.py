from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str

    # Cloud APIs — empty string means "not configured" → graceful fallback
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "mistralai/mistral-7b-instruct:free"
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"

    HUGGINGFACE_API_TOKEN: str = ""
    HUGGINGFACE_MODEL: str = "BioMistral/BioMistral-7B"
    HUGGINGFACE_INFERENCE_URL: str = "https://api-inference.huggingface.co/models/"

    GEMINI_API_KEY: str = ""
    GEMINI_EMBEDDING_MODEL: str = "models/text-embedding-004"

    GOOGLE_TRANSLATE_API_KEY: str = ""
    USE_LIBRETRANSLATE: bool = False
    LIBRETRANSLATE_URL: str = "http://libretranslate:5000"

    APP_ENV: str = "development"
    JWT_SECRET: str = "change-me"
    JWT_EXPIRY_MINUTES: int = 120
    KOBO_WEBHOOK_SECRET: str = ""
    ETS_DEFAULT_PASSWORD: str = "ruben2025"
    EPIDEMIC_ALERT_THRESHOLD: int = 25

    # Upload de dataset RAG (admin) — plafond de taille, 10 Mo par défaut
    MAX_DATASET_BYTES: int = 10 * 1024 * 1024


settings = Settings()
