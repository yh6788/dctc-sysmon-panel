#!/usr/bin/env python3
"""Package version for DCTC sysmon panel."""

import os

_VERSION_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "VERSION")


def _read_version():
    try:
        with open(_VERSION_FILE, encoding="utf-8") as fh:
            return fh.read().strip() or "0.0.0"
    except OSError:
        return "0.0.0"


__version__ = _read_version()
APP_NAME = "DCTC系统监控"
