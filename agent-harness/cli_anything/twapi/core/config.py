"""Configuration management for twapi CLI."""
import json
import os
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "twapi"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG = {
    "api_key": "",
    "login_cookie": "",
    "proxy": "",
    "default_output": "text",
}


def ensure_config_dir():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def load_config() -> dict:
    ensure_config_dir()
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            stored = json.load(f)
        merged = {**DEFAULT_CONFIG, **stored}
        return merged
    return dict(DEFAULT_CONFIG)


def save_config(config: dict):
    ensure_config_dir()
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def get_api_key() -> str:
    """Get API key from env var or config file."""
    key = os.environ.get("TWAPI_API_KEY", "")
    if not key:
        key = load_config().get("api_key", "")
    return key


def get_login_cookie() -> str:
    """Get login cookie from env var or config file."""
    cookie = os.environ.get("TWAPI_LOGIN_COOKIE", "")
    if not cookie:
        cookie = load_config().get("login_cookie", "")
    return cookie


def get_proxy() -> str:
    """Get proxy from env var or config file."""
    proxy = os.environ.get("TWAPI_PROXY", "")
    if not proxy:
        proxy = load_config().get("proxy", "")
    return proxy
