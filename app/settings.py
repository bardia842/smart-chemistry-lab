"""Persistent application settings backed by QSettings.

All UI preferences (theme, font size, animations, AI/PubChem endpoints and
the database path) live here so pages never touch QSettings directly.
Environment variables still take precedence at provider level; values saved
here are applied to the process environment on startup (see MainWindow).
"""

from PySide6.QtCore import QSettings

ORG_NAME = "Smart Chemistry Lab"
APP_NAME = "Smart Chemistry Lab"

KEY_THEME = "theme"  # "dark" | "light"
KEY_ANIMATIONS = "animations"  # bool
KEY_FONT_PX = "font_px"  # int
KEY_AI_MODE = "ai/mode"  # "", "guest", "direct"
KEY_AI_URL = "ai/api_url"
KEY_AI_KEY = "ai/api_key"
KEY_AI_MODEL = "ai/model"
KEY_PUBCHEM_BASE_URL = "pubchem/base_url"
KEY_DB_PATH = "database/path"

DEFAULTS = {
    KEY_THEME: "dark",
    KEY_ANIMATIONS: True,
    KEY_FONT_PX: 13,
    KEY_AI_MODE: "",
    KEY_AI_URL: "",
    KEY_AI_KEY: "",
    KEY_AI_MODEL: "",
    KEY_PUBCHEM_BASE_URL: "",
    KEY_DB_PATH: "",
}


class AppSettings:
    def __init__(self, settings: QSettings = None):
        self._settings = settings or QSettings(ORG_NAME, APP_NAME)

    def get(self, key, default=None):
        if default is None:
            default = DEFAULTS.get(key)
        value = self._settings.value(key, default)
        return value

    def set(self, key, value):
        self._settings.setValue(key, value)

    def get_bool(self, key, default=None):
        value = self.get(key, default)
        if isinstance(value, str):
            return value.strip().lower() in ("true", "1", "yes", "on")
        return bool(value)

    def get_int(self, key, default=None):
        try:
            return int(self.get(key, default))
        except (TypeError, ValueError):
            return int(DEFAULTS.get(key, 0))

    def get_str(self, key, default=""):
        value = self.get(key, default)
        return "" if value is None else str(value)

    # --- convenience accessors -------------------------------------------------
    @property
    def theme(self) -> str:
        value = self.get_str(KEY_THEME, "dark").lower()
        return "light" if value == "light" else "dark"

    @theme.setter
    def theme(self, value: str):
        self.set(KEY_THEME, "light" if str(value).lower() == "light" else "dark")

    @property
    def animations(self) -> bool:
        return self.get_bool(KEY_ANIMATIONS, True)

    @animations.setter
    def animations(self, value: bool):
        self.set(KEY_ANIMATIONS, bool(value))

    @property
    def font_px(self) -> int:
        return self.get_int(KEY_FONT_PX, 13)

    @font_px.setter
    def font_px(self, value: int):
        self.set(KEY_FONT_PX, int(value))

    def ai_values(self) -> dict:
        return {
            "ai_mode": self.get_str(KEY_AI_MODE),
            "ai_url": self.get_str(KEY_AI_URL),
            "ai_key": self.get_str(KEY_AI_KEY),
            "ai_model": self.get_str(KEY_AI_MODEL),
        }

    def pubchem_base_url(self) -> str:
        return self.get_str(KEY_PUBCHEM_BASE_URL)

    def database_path(self) -> str:
        return self.get_str(KEY_DB_PATH)
