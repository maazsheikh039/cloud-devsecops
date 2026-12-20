#!/usr/bin/env bash
set -euo pipefail
cd ~/opstool

if [ ! -d .git ]; then
  git init -b main
  git config user.name "Maaz Ghufran"
  git config user.email "maazsheikh039@gmail.com"
fi

cat <<'GITIGNORE' > .gitignore
.venv/
venv/
__pycache__/
*.egg-info/
.pytest_cache/
logs/
reports/
data/
image-pins.txt
requirements.lock
GITIGNORE

cat <<'PYPROJECT' > pyproject.toml
[build-system]
requires = ["setuptools>=64", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "opstool"
version = "0.1.0"
description = "Automation toolkit: logs, APIs, SSH and Docker"
requires-python = ">=3.12"
dependencies = [
  "click==8.1.7",
  "requests==2.32.3",
  "urllib3==2.2.2",
  "paramiko==3.4.0",
  "cryptography==42.0.8",
  "fabric==3.2.2",
  "PyYAML==6.0.1",
  "Jinja2==3.1.4",
  "docker==7.1.0",
]

[project.optional-dependencies]
dev = ["pytest==8.2.2"]

[project.scripts]
opstool = "opstool.cli:cli"

[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
opstool = ["templates/*.j2"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra"
markers = ["integration: requires the local httpbin container"]
PYPROJECT

mkdir -p src/opstool

cat <<'INIT' > src/opstool/__init__.py
"""opstool - automation toolkit."""
__version__ = "0.1.0"
INIT

cat <<'LOGSETUP' > src/opstool/logsetup.py
"""Central logging configuration: human-readable stderr plus a rotating file."""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

FMT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"

def setup_logging(level: str = "INFO", logfile: str | None = None) -> None:
    root = logging.getLogger()
    root.setLevel(level.upper())
    root.handlers.clear()

    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter(FMT))
    root.addHandler(console)

    if logfile:
        path = Path(logfile).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        fh = RotatingFileHandler(path, maxBytes=1_000_000, backupCount=3)
        fh.setFormatter(logging.Formatter(FMT))
        root.addHandler(fh)

    for noisy in ("urllib3", "paramiko", "docker", "invoke", "fabric"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
LOGSETUP

cat <<'CONFIGPY' > src/opstool/config.py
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
CONFIGPY

cat <<'CONFIGYAML' > config.yaml
logging:
  level: INFO
  file: logs/opstool.log
logs:
  default_file: data/access.log
  top: 3
  report_dir: reports
  alert_threshold: 5.0
api:
  base_url: http://127.0.0.1:8080
  timeout: 2
  retries: 3
  backoff: 0.3
ssh:
  hosts:
    - name: target1
      host: 127.0.0.1
      port: 2222
      user: ops
      key: ~/.ssh/opstool_ed25519
docker:
  label: opstool.managed=true
CONFIGYAML
