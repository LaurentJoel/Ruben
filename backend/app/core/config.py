from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str
    OLLAMA_BASE_URL: str = "http://host.docker.internal:11434"
    JWT_SECRET: str
    JWT_EXPIRY_MINUTES: int = 60
    MAX_LOGIN_ATTEMPTS: int = 5
    KOBO_WEBHOOK_SECRET: str = ""


settings = Settings()
