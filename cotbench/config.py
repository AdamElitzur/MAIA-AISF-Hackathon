"""Paths, settings and secret discovery. Nothing in this module prints or returns a secret value."""
from __future__ import annotations

import os
import pathlib
import subprocess

PKG = pathlib.Path(__file__).resolve().parent
ROOT = PKG.parent
WEB = PKG / "web"
HOME = pathlib.Path(os.environ.get("COTBENCH_HOME") or ROOT / ".runs" / "cotbench")  # .runs/ is git-ignored
DB_PATH = pathlib.Path(os.environ.get("COTBENCH_DB") or HOME / "cotbench.db")
DEFAULT_PORT = int(os.environ.get("COTBENCH_PORT", "8899"))
MAX_INFLIGHT = int(os.environ.get("COTBENCH_MAX_INFLIGHT", "24"))  # model calls in flight, all runs together


def _main_checkout() -> pathlib.Path | None:
    """The primary checkout when this code runs from a git worktree (its .env lives there)."""
    try:
        out = subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=ROOT, capture_output=True,
                             text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0 or not out.stdout.strip():
        return None
    common = pathlib.Path(out.stdout.strip())
    common = common if common.is_absolute() else (ROOT / common)
    return common.resolve().parent


def _from_env_file(path: pathlib.Path, name: str) -> str | None:
    if not path.is_file():
        return None
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    for line in lines:
        key, sep, value = line.partition("=")
        if sep and key.strip().removeprefix("export ").strip().lower() == name.lower():
            value = value.strip().strip("\"'")
            if value:
                return value
    return None


def load_secret(name: str = "OPENROUTER_API_KEY") -> bool:
    """Put `name` into this process's environment from .env.local/.env (here or in the main checkout)."""
    if os.environ.get(name):
        return True
    places = [ROOT / ".env.local", ROOT / ".env"]
    main = _main_checkout()
    if main and main != ROOT:
        places += [main / ".env.local", main / ".env"]
    for path in places:
        value = _from_env_file(path, name)
        if value:
            os.environ[name] = value
            return True
    return False


def has_secret(name: str = "OPENROUTER_API_KEY") -> bool:
    return bool(os.environ.get(name)) or load_secret(name)


def repo_url() -> str | None:
    """https URL of the origin remote (used to link repo files from the dashboard), or None."""
    try:
        out = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT, capture_output=True, text=True,
                             timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    url = out.stdout.strip() if out.returncode == 0 else ""
    if url.startswith("git@"):
        url = "https://" + url[4:].replace(":", "/", 1)
    url = url.removesuffix(".git")
    if "@" in url.split("//", 1)[-1].split("/", 1)[0]:  # drop any credentials embedded in the remote
        scheme, rest = url.split("//", 1)
        url = scheme + "//" + rest.split("@", 1)[1]
    return url if url.startswith("https://") else None
