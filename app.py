import logging
from flask import Flask, render_template, request

from database import init_db
from ml_model.model_utils import ensure_model
from routes.admin import admin_bp
from routes.hirer import hirer_bp
from routes.main import main_bp
from routes.worker import worker_bp

LOGGER = logging.getLogger("kriyora")


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "kriyora-dev-secret"

    init_db()
    ensure_model()

    app.register_blueprint(main_bp)
    app.register_blueprint(worker_bp, url_prefix="/worker")
    app.register_blueprint(hirer_bp, url_prefix="/hirer")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @app.before_request
    def log_request():
        LOGGER.info("%s %s", request.method, request.path)

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", page_title="Not Found", error_message="Page not found."), 404

    @app.errorhandler(500)
    def server_error(_error):
        return (
            render_template(
                "error.html",
                page_title="Server Error",
                error_message="Something went wrong. Please try again.",
            ),
            500,
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
