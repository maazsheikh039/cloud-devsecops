import logging
import os
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
from .extensions import db

def create_app(config_object="config.Config"):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object)

    # The instance folder holds the SQLite file; make sure it exists
    os.makedirs(app.instance_path, exist_ok=True)
    app.logger.setLevel(getattr(logging, app.config["LOG_LEVEL"].upper(), logging.INFO))

    db.init_app(app)
    from . import models  # noqa: F401 (register models with SQLAlchemy)
    from .commands import register_commands
    from .routes import api_bp
    from .views import views_bp

    register_commands(app)
    app.register_blueprint(api_bp)
    app.register_blueprint(views_bp)

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc):
        response = jsonify(error=exc.name, message=exc.description, status=exc.code)
        return response, exc.code

    return app
