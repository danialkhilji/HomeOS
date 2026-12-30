from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    APP_NAME: str = "HomeOS"
    DEBUG: bool = True
    VERSION: str = "1.8"

    DATABASE_URL: str = f"sqlite+aiosqlite:///{BASE_DIR / 'homeos.db'}"

    CORS_ORIGINS: list[str] = ["http://localhost:5173"]

    API_V1_PREFIX: str = "/api/v1"

    WEATHER_LATITUDE: float = 51.5074
    WEATHER_LONGITUDE: float = -0.1278
    WEATHER_CACHE_MINUTES: int = 30

    # Docker Compose passes this to the container as TZ. Declared here so a copied
    # .env.example is accepted; the app itself uses the process time zone.
    TIMEZONE: str | None = None

    # Optional shift schedule card: a calendar link (ICS or webcal), for example from a rota
    # app's calendar sync settings. Kept secret because the link alone gives access to the
    # calendar; the card stays hidden while it's unset.
    SHIFT_CALENDAR_URL: SecretStr | None = None
    SHIFT_CALENDAR_TITLE: str = "Shifts"

    @field_validator("SHIFT_CALENDAR_URL", mode="before")
    @classmethod
    def blank_link_means_unset(cls, value):
        # Docker Compose passes an empty string when the setting is left out
        return None if value is None or not str(value).strip() else value


settings = Settings()
