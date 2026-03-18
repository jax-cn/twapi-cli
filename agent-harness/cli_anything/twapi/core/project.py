"""Project management for twapi CLI.

Since twapi wraps a remote API (not local files), "project" here means
a saved configuration context: API key, login cookie, proxy, and
default query parameters bundled into a named profile.
"""
import json
from pathlib import Path
from typing import Optional

from .config import CONFIG_DIR, ensure_config_dir

PROJECTS_DIR = CONFIG_DIR / "projects"


def _projects_dir() -> Path:
    d = PROJECTS_DIR
    d.mkdir(parents=True, exist_ok=True)
    return d


def create(name: str, api_key: str = "", login_cookie: str = "",
           proxy: str = "", defaults: Optional[dict] = None) -> dict:
    """Create a new project profile."""
    proj = {
        "name": name,
        "api_key": api_key,
        "login_cookie": login_cookie,
        "proxy": proxy,
        "defaults": defaults or {},
    }
    path = _projects_dir() / f"{name}.json"
    with open(path, "w") as f:
        json.dump(proj, f, indent=2)
    return proj


def open(name: str) -> dict:
    """Open/load an existing project profile."""
    path = _projects_dir() / f"{name}.json"
    if not path.exists():
        raise FileNotFoundError(f"Project '{name}' not found")
    with open(path) as f:
        return json.load(f)


def save(name: str, data: dict) -> None:
    """Save/update a project profile."""
    path = _projects_dir() / f"{name}.json"
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def info(name: str) -> dict:
    """Get project info (sanitized - hides secrets)."""
    proj = open(name)
    return {
        "name": proj["name"],
        "has_api_key": bool(proj.get("api_key")),
        "has_login_cookie": bool(proj.get("login_cookie")),
        "has_proxy": bool(proj.get("proxy")),
        "defaults": proj.get("defaults", {}),
    }


def list_profiles() -> list[str]:
    """List all saved project profiles."""
    d = _projects_dir()
    return [p.stem for p in d.glob("*.json")]
