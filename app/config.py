"""
Configuration management for FitBot.

Loads settings from config.yaml and environment variables.
"""

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Configuration manager for FitBot."""

    _instance = None
    _config: dict = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_config()
        return cls._instance

    def _load_config(self) -> None:
        """Load configuration from YAML file."""
        config_path = Path(__file__).parent.parent / "config" / "config.yaml"

        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(config_path, "r", encoding="utf-8") as f:
            self._config = yaml.safe_load(f)

        # Resolve environment variables in config
        self._resolve_env_vars(self._config)

    def _resolve_env_vars(self, config: dict) -> None:
        """Recursively resolve environment variables in config values."""
        for key, value in config.items():
            if isinstance(value, dict):
                self._resolve_env_vars(value)
            elif isinstance(value, str) and value.startswith("${") and value.endswith("}"):
                env_var = value[2:-1]
                config[key] = os.getenv(env_var, "")

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by dot-notation key.

        Args:
            key: Dot-notation key (e.g., 'app.name', 'email.poll_interval_minutes')
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        keys = key.split(".")
        value = self._config

        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default

    @property
    def app_name(self) -> str:
        return self.get("app.name", "FitBot")

    @property
    def environment(self) -> str:
        return os.getenv("ENVIRONMENT", self.get("app.environment", "development"))

    @property
    def log_level(self) -> str:
        return self.get("app.log_level", "INFO")

    @property
    def email_address(self) -> str:
        return self.get("email.address", "")

    @property
    def poll_interval_minutes(self) -> int:
        return self.get("email.poll_interval_minutes", 5)

    @property
    def max_emails_per_poll(self) -> int:
        return self.get("email.max_emails_per_poll", 20)

    @property
    def ai_model(self) -> str:
        return self.get("ai.model", "gemini-1.5-flash")

    @property
    def ai_temperature(self) -> float:
        return self.get("ai.temperature", 0.7)

    @property
    def ai_max_tokens(self) -> int:
        return self.get("ai.max_tokens", 2048)

    @property
    def gemini_api_key(self) -> str:
        return os.getenv("GEMINI_API_KEY", "")

    @property
    def gmail_credentials_path(self) -> str:
        return os.getenv("GMAIL_CREDENTIALS_PATH", "config/credentials.json")

    @property
    def trainer_name(self) -> str:
        return self.get("trainer_personality.name", "Trainer")

    @property
    def trainer_tone(self) -> str:
        return self.get("trainer_personality.tone", "friendly_professional")

    @property
    def emoji_usage(self) -> str:
        return self.get("trainer_personality.emoji_usage", "moderate")

    @property
    def max_response_words(self) -> int:
        return self.get("trainer_personality.max_response_words", 300)

    @property
    def language(self) -> str:
        return self.get("trainer_personality.language", "sk")

    @property
    def delay_rules(self) -> dict:
        return self.get("delay_rules", {})

    @property
    def urgent_keywords(self) -> list:
        return self.get("delay_rules.urgent_keywords", [])

    @property
    def database_type(self) -> str:
        return self.get("database.type", "sqlite")

    @property
    def database_path(self) -> str:
        return self.get("database.path", "data/database/fitbot.db")

    @property
    def programs_storage_path(self) -> str:
        return self.get("programs.storage_path", "data/programs/")

    @property
    def trainer_notification_email(self) -> str:
        return self.get("notifications.trainer_email", "")

    @property
    def enable_sms_notifications(self) -> bool:
        return self.get("notifications.enable_sms", False)


# Global config instance
config = Config()
