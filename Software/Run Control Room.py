#!/usr/bin/env python3
"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

Start the MineGuard control room (web UI + MQTT/serial ingest).
"""

import sys
from pathlib import Path

SOFTWARE_DIR = Path(__file__).resolve().parent
MINEGUARD_DIR = SOFTWARE_DIR / "MineGuard Control Room"

if str(MINEGUARD_DIR) not in sys.path:
    sys.path.insert(0, str(MINEGUARD_DIR))

from main import main  # noqa: E402

if __name__ == "__main__":
    main()
