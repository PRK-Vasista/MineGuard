"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

Custom exceptions for the MineGuard application.
"""

class MineGuardError(Exception):
    """Base exception for all MineGuard errors."""


class ConfigurationError(MineGuardError):
    """Raised when application configuration is invalid or incomplete."""


class DatabaseError(MineGuardError):
    """Raised when a database operation fails."""


class ParseError(MineGuardError):
    """Raised when telemetry data cannot be parsed."""


class IngestError(MineGuardError):
    """Raised when an ingest service encounters a recoverable failure."""
