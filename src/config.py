from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM via OpenRouter
    openrouter_api_key: str = ""
    openrouter_model: str = "google/gemini-2.5-flash-lite"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    # Langfuse
    langfuse_enabled: bool = False
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    # Jogo e Hotkeys
    game_window_title: str = "Don't Sleep With The Fishes"
    overlay_enabled: bool = True
    hotkey_day: str = "f8"
    hotkey_night: str = "f9"
    hotkey_stop: str = "f10"

    # Caminhos
    base_dir: Path = Path(__file__).resolve().parent.parent
    screenshots_dir: Path = base_dir / "screenshots"
    logs_dir: Path = base_dir / "logs"
    templates_dir: Path = base_dir / "assets" / "templates"


settings = Settings()
settings.screenshots_dir.mkdir(parents=True, exist_ok=True)
settings.logs_dir.mkdir(parents=True, exist_ok=True)
settings.templates_dir.mkdir(parents=True, exist_ok=True)
