"""
Configuration loader for Sir-Kit.
Loads default.yaml, overlays local.yaml (gitignored), and validates with Pydantic.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError

from sirkit.config.schema import AppConfig


class ConfigError(Exception):
    """Configuration loading error."""
    pass


def find_config_dir() -> Path:
    """Find the config directory - checks package dir first, then project root."""
    # First check package directory
    pkg_dir = Path(__file__).parent
    if (pkg_dir / "default.yaml").exists():
        return pkg_dir

    # Then check project root (for development)
    project_root = Path(__file__).parent.parent.parent.parent
    if (project_root / "config" / "default.yaml").exists():
        return project_root / "config"

    # Fallback to package dir
    return pkg_dir


def load_raw_config() -> dict[str, Any]:
    """Load and merge default.yaml + local.yaml (if exists)."""
    config_dir = find_config_dir()
    default_path = config_dir / "default.yaml"
    local_path = config_dir / "local.yaml"

    if not default_path.exists():
        raise ConfigError(f"Default config not found at {default_path}")

    with open(default_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}

    if local_path.exists():
        with open(local_path, "r", encoding="utf-8") as f:
            local = yaml.safe_load(f) or {}
        config = deep_merge(config, local)

    return config


def deep_merge(base: dict, override: dict) -> dict:
    """Recursively merge override into base."""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config() -> AppConfig:
    """Load and validate configuration."""
    raw = load_raw_config()
    try:
        return AppConfig(**raw)
    except ValidationError as e:
        raise ConfigError(f"Configuration validation failed: {e}")


# Global config instance (loaded on first import)
_config: AppConfig | None = None


def get_config() -> AppConfig:
    """Get the global config instance, loading if necessary."""
    global _config
    if _config is None:
        _config = load_config()
    return _config


def reload_config() -> AppConfig:
    """Force reload configuration from disk."""
    global _config
    _config = load_config()
    return _config