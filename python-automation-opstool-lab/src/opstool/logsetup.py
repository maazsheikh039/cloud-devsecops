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
