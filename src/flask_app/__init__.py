from __future__ import annotations

from datetime import datetime

from flask import Flask, jsonify

from .config import load_config
from .exceptions import APIError
from .logging_config import get_logger, setup_logging
from .routes import bp

logger = get_logger(__name__)


def create_app() -> Flask:
    config = load_config()
    
    setup_logging(level=config.log_level)
    
    logger.info(f"Creating Flask app in {config.environment} mode")
    
    app = Flask(__name__)
    
    app.config.update(
        ENV=config.environment,
        DEBUG=config.debug,
        MAX_CONTENT_LENGTH=config.max_content_length,
        JSON_SORT_KEYS=False,
        JSONIFY_PRETTYPRINT_REGULAR=config.debug,
    )
    
    app.register_blueprint(bp)
    
    register_error_handlers(app)
    
    logger.info(
        f"Flask app created successfully - "
        f"Debug={config.debug}, LogLevel={config.log_level}"
    )
    
    return app


def _create_error_response(error_message: str, details: dict = None) -> dict:
    """Standardized error response with timestamp"""
    response = {
        "error": error_message,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }

    if details:
        response["details"] = details

    return response


def register_error_handlers(app: Flask) -> None:    
    @app.errorhandler(APIError)
    def handle_api_error(error: APIError):
        response = _create_error_response(error.message, error.details)

        if error.status_code >= 500:
            logger.error(f"{type(error).__name__}: {error.message}")
        else:
            logger.warning(f"{type(error).__name__}: {error.message}")

        return jsonify(response), error.status_code

    @app.errorhandler(404)
    def handle_not_found(_error):
        return jsonify(_create_error_response("Not found")), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(_error):
        return jsonify(_create_error_response("Method not allowed")), 405

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception):
        logger.exception(f"Unhandled exception: {error}")

        config = load_config()
        details = {"detail": str(error)} if config.debug else None
        response = _create_error_response("Internal server error", details)

        return jsonify(response), 500


__all__ = ["create_app"]
