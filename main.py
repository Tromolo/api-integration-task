from __future__ import annotations

import sys

from src.flask_app import create_app
from src.flask_app.logging_config import get_logger

logger = get_logger(__name__)


def main() -> int:
    try:
        app = create_app()

        from src.flask_app.config import load_config
        config = load_config()
        
        host = "0.0.0.0"
        port = 8000
        
        logger.info(f"Starting server on {host}:{port}")
        logger.info(f"Environment: {config.environment}")
        logger.info(f"Auth enabled: {config.auth_enabled}")
        
        app.run(
            host=host,
            port=port,
            debug=config.debug,
            use_reloader=config.debug,
        )
        
        return 0
        
    except Exception as exc:
        logger.exception(f"Failed to start application: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())

