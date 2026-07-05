"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

Web dashboard and REST API.
"""

from Web.app_factory import create_app, start_background_services, stop_background_services

__all__ = ["create_app", "start_background_services", "stop_background_services"]
