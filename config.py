"""Loads and saves the PostgreSQL connection settings in config.json.

The config.json file stays only on this PC (next to main.py).
It is created automatically the first time the app connects.
"""

import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")

DEFAULTS = {
    "host": "localhost",
    "port": 5432,
    "database": "pureva_cosmetics_db",
    "user": "postgres",
    "password": "",
}


def load_config():
    cfg = dict(DEFAULTS)
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
            for key in DEFAULTS:
                if key in saved:
                    cfg[key] = saved[key]
        except Exception:
            pass  # broken config file -> fall back to defaults
    return cfg


def save_config(cfg):
    data = {key: cfg.get(key, DEFAULTS[key]) for key in DEFAULTS}
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
