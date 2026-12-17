"""Reads key=value settings from ``config/db.properties``.

The settings file is the only place where credentials live. Values can also be
overridden with environment variables named ``PRIVACY_<KEY>`` where dots become
underscores, which is handy for CI without editing the file.
"""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "db.properties"


class PropertyReader:
    """Small, dependency-free reader for Java-style ``.properties`` files."""

    def __init__(self, config_path: str | Path | None = None) -> None:
        self._config_path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
        self._values: dict[str, str] = {}
        self._load()

    @classmethod
    def default(cls) -> "PropertyReader":
        return cls(DEFAULT_CONFIG_PATH)

    @property
    def config_path(self) -> Path:
        return self._config_path

    def _load(self) -> None:
        if not self._config_path.exists():
            return
        with self._config_path.open("r", encoding="utf-8") as handle:
            for raw_line in handle:
                line = raw_line.strip()
                if not line or line.startswith("#") or line.startswith(";"):
                    continue
                if line.startswith("[") and line.endswith("]"):
                    continue
                if "=" not in line:
                    continue
                key, value = line.split("=", 1)
                self._values[key.strip()] = value.strip()

    def get(self, key: str, default: str | None = None) -> str | None:
        env_key = "PRIVACY_" + key.replace(".", "_").upper()
        if env_key in os.environ and os.environ[env_key] != "":
            return os.environ[env_key]
        return self._values.get(key, default)

    def get_required(self, key: str) -> str:
        value = self.get(key)
        if value is None or value == "":
            raise KeyError(f"Missing required setting '{key}' in {self._config_path}.")
        return value

    def get_int(self, key: str, default: int = 0) -> int:
        value = self.get(key)
        if value is None or value == "":
            return default
        try:
            return int(value)
        except ValueError as exc:
            raise ValueError(f"Setting '{key}' must be a whole number, got '{value}'.") from exc

    def get_bool(self, key: str, default: bool = False) -> bool:
        value = self.get(key)
        if value is None or value == "":
            return default
        return value.strip().lower() in {"1", "true", "yes", "y", "on"}

    def as_dict(self) -> dict[str, str]:
        return dict(self._values)

    def __str__(self) -> str:
        return f"PropertyReader(path={self._config_path}, keys={sorted(self._values)})"
