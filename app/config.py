from pydantic_settings import BaseSettings,SettingsConfigDict

class Settings(BaseSettings):
    currency_base_url: str = "https://api.open-meteo.com/v1"
    request_timeout: float = 5.0
    max_retries: int = 3

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()