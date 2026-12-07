"""Paths and settings. resource_path() works both in dev and inside a PyInstaller build."""
import os
import sys

HOST = "127.0.0.1"  # never bind to anything else


def resource_path(relative):
    """Read-only bundled files (static, data). Uses sys._MEIPASS when frozen."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)


def app_dir():
    """Folder next to the executable (frozen) or next to this file (dev)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def writable_dir():
    """Where hunarsetu.db lives: next to the exe if writable, else %LOCALAPPDATA%\\HunarSetu."""
    folder = app_dir()
    if os.access(folder, os.W_OK):
        return folder
    fallback = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "HunarSetu")
    os.makedirs(fallback, exist_ok=True)
    return fallback


# Matching weights (section 10 of the brief)
W_SKILL, W_TIME, W_AREA = 0.5, 0.3, 0.2
WEAK_MATCH_BELOW = 0.4
MAX_TEXT = 300
AI_TIMEOUT_S = 8


def db_path():
    return os.environ.get("HUNARSETU_DB") or os.path.join(writable_dir(), "hunarsetu.db")


def load_config():
    """config.json next to the app. Missing file is fine (keyword mode)."""
    import json
    try:
        with open(os.path.join(app_dir(), "config.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}
