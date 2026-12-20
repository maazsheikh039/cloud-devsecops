import subprocess
import sys
from pathlib import Path
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture
def sample_log(tmp_path):
    out = tmp_path / "access.log"
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "gen_logs.py"), str(out)],
        check=True,
        capture_output=True,
    )
    return out

@pytest.fixture
def cfg_file(tmp_path, sample_log):
    cfg = {
        "logging": {"level": "WARNING", "file": str(tmp_path / "opstool.log")},
        "logs": {
            "default_file": str(sample_log),
            "top": 3,
            "report_dir": str(tmp_path / "reports"),
            "alert_threshold": 5.0,
        },
        "api": {
            "base_url": "http://127.0.0.1:8080",
            "timeout": 2,
            "retries": 0,
            "backoff": 0,
        },
        "ssh": {"hosts": []},
        "docker": {"label": "opstool.managed=true"},
    }
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    return path
