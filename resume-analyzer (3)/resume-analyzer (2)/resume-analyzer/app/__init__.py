import os
import logging
from flask import Flask, render_template

from config import config_map
from app.extensions import db, login_manager, bcrypt, csrf, limiter


def create_app(config_name=None):
    config_name = config_name or os.environ.get("FLASK_ENV", "development")
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_map.get(config_name, config_map["default"]))

    # Warn (not crash) if Gemini key is missing, so the app still boots for
    # browsing/login, but AI analysis routes will raise a clear error.
    if not app.config.get("GEMINI_API_KEY"):
        app.logger.warning(
            "GEMINI_API_KEY is not set. Add it to your .env file before using the analyzer."
        )

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["REPORT_FOLDER"], exist_ok=True)
    os.makedirs(app.instance_path, exist_ok=True)

    _init_extensions(app)
    _register_blueprints(app)
    _register_error_handlers(app)
    _register_cli(app)

    @app.context_processor
    def inject_globals():
        return {"app_name": "AI Resume Analyzer"}

    return app


def _init_extensions(app):
    db.init_app(app)
    bcrypt.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "error"

    from app.models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))


def _register_blueprints(app):
    from app.blueprints.auth.routes import auth_bp
    from app.blueprints.dashboard.routes import dashboard_bp
    from app.blueprints.analysis.routes import analysis_bp
    from app.blueprints.profile.routes import profile_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(profile_bp)


def _register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(413)
    def too_large(e):
        return render_template("errors/413.html"), 413

    @app.errorhandler(500)
    def server_error(e):
        app.logger.exception("Internal server error")
        return render_template("errors/500.html"), 500


def _register_cli(app):
    @app.cli.command("init-db")
    def init_db():
        """Initialize the database tables."""
        with app.app_context():
            db.create_all()
        print("Database initialized.")
