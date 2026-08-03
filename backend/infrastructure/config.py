from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str = "postgresql+psycopg://ticketmaster:ticketmaster@localhost:5432/ticketmaster"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    hold_duration_minutes: int = 10
    sweep_interval_seconds: int = 60
    stripe_api_key: str = "sk_test_localstripe"
    stripe_api_base: str = "http://localhost:8420"
    stripe_webhook_secret: str = ""
    payment_currency: str = "usd"
    payment_simulate_dev: bool = False


settings = Settings()
