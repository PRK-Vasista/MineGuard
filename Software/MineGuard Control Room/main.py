"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

Application entry point for the MineGuard control room.
"""

from Config.settings import settings
from Utils.logging_setup import setup_logging
from Web.app_factory import create_app, start_background_services, stop_background_services


def main() -> None:
    """
    Purpose: Bootstrap logging, start ingest services, and run the Flask server.

    Inputs:
        None (configuration from .env via Config.settings).

    Outputs:
        None. Blocks until Flask server stops; stops background services on exit.
    """
    setup_logging()
    settings.ensure_directories()
    start_background_services()

    app = create_app()
    try:
        print(f"MineGuard control room running at http://{settings.flask_host}:{settings.flask_port}")
        app.run(
            host=settings.flask_host,
            port=settings.flask_port,
            debug=settings.flask_debug,
            use_reloader=False,
        )
    finally:
        stop_background_services()


if __name__ == "__main__":
    main()
