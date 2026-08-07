#!/usr/bin/env python3
"""Load/save sysmon panel configuration."""

import json
import os

CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")

DEFAULT_CONFIG = {
    "panel_width": 300,
    "panel_x": -1,
    "panel_y": 60,
    "refresh_seconds": 2,
    "graph_samples": 60,
    "net_interface": "wlp4s0",
    "ping_interval_seconds": 60,
    "ping_hosts": ["hqbsh.com", "hqbsh.net", "google.com"],
    "ping_proxies": {
        "google.com": "192.168.0.31:7890",
        "www.google.com": "192.168.0.31:7890",
    },
    "top5_count": 5,
    "show_cpu": True,
    "show_mem": True,
    "show_disk": True,
    "show_net": True,
    "show_gpu": True,
    "show_ping": True,
    "show_top5": True,
    "show_misc": True,
    "show_clock": True,
    "show_tray": True,
    "disk_refresh_seconds": 30,
    "disk_root_path": "/",
    "title": "系统监控",
}


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, encoding="utf-8") as fh:
                cfg.update(json.load(fh))
        except (OSError, json.JSONDecodeError):
            pass
    return cfg


def save_config(cfg):
    merged = dict(DEFAULT_CONFIG)
    merged.update(cfg)
    with open(CONFIG_PATH, "w", encoding="utf-8") as fh:
        json.dump(merged, fh, ensure_ascii=False, indent=2)
    return merged


def panel_position(cfg, screen_w=1920):
    w = int(cfg.get("panel_width", 300))
    x = int(cfg.get("panel_x", -1))
    y = int(cfg.get("panel_y", 60))
    if x < 0:
        x = screen_w - w - 20
    return x, y, w
