import os

from flask import Flask, jsonify, render_template
from werkzeug.exceptions import HTTPException
from flask_wtf.csrf import CSRFProtect

from app.extensions import db, migrate

csrf = CSRFProtect()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "local-development-key-change-me"),
        GEMINI_API_KEY=os.environ.get("GEMINI_API_KEY"),
        SQLALCHEMY_DATABASE_URI="sqlite:///sports_booking.db",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    from app import models
    from app.commands import register_commands
    from app.admin import admin
    from app.routes import main

    register_commands(app)
    app.register_blueprint(main)
    app.register_blueprint(admin, url_prefix="/admin")

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return render_template(
            "error.html",
            status=error.code,
            title=error.name,
            description=error.description,
        ), error.code

    @app.errorhandler(500)
    def handle_server_error(_error):
        return render_template(
            "error.html",
            status=500,
            title="Something went wrong",
            description="The request could not be completed. Please try again.",
        ), 500

    @app.get("/health")
    def health():
        return jsonify(status="ok", service="sports-booking")

    return app