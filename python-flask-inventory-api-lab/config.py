import os

class Config:
    """Base configuration. Values come from environment variables when set."""
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-change-me")
    # Relative SQLite paths are resolved inside the Flask instance folder
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///inventory.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    LOW_STOCK_THRESHOLD = int(os.environ.get("LOW_STOCK_THRESHOLD", "5"))
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
    APP_VERSION = os.environ.get("APP_VERSION", "0.1.0-dev")

class TestConfig(Config):
    """Configuration used by the pytest suite: isolated in-memory database."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
