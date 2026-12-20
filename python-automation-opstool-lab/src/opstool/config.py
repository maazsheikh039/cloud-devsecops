"""Load and validate the YAML configuration file."""
import os
from pathlib import Path
import yaml

REQUIRED_SECTIONS = ("logging", "logs", "api", "ssh", "docker")

class ConfigError(Exception):
    """Raised when the configuration file is missing or invalid."""

def load_config(path: str | os.PathLike | None = None) -> dict:
    cfg_path = Path(path or os.environ.get("OPSTOOL_CONFIG", "config.yaml")).expanduser()
    if not cfg_path.is_file():
        raise ConfigError(f"config file not found: {cfg_path}")
    try:
        with cfg_path.open(encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
    except yaml.YAMLError as exc:
        raise ConfigError(f"invalid YAML in {cfg_path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{cfg_path}: top level must be a mapping")
    missing = [s for s in REQUIRED_SECTIONS if s not in data]
    if missing:
        raise ConfigError(f"{cfg_path}: missing section(s): {', '.join(missing)}")
    return data
