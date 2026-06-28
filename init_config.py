#!/usr/bin/env python3
"""Write default config if missing."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import CONFIG_PATH, save_config, DEFAULT_CONFIG

if not os.path.isfile(CONFIG_PATH):
    save_config(DEFAULT_CONFIG)
