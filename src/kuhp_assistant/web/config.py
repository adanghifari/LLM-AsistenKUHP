"""Runtime configuration for the local Asisten KUHP web server."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DIST_DIR = PROJECT_ROOT / "web" / "dist"
DEFAULT_MODEL_DIR = PROJECT_ROOT / ".models" / "Qwen3-4B"
DEFAULT_DB_PATH = PROJECT_ROOT / "var" / "chat.sqlite3"


def resolve_project_path(raw: str | Path, default: Path) -> Path:
    """Resolve a configured local path relative to PROJECT_ROOT rather than terminal CWD."""
    if not raw:
        return default.resolve()
    candidate = Path(raw).expanduser()
    if not candidate.is_absolute():
        return (PROJECT_ROOT / candidate).resolve()
    return candidate.resolve()


def default_db_path() -> Path:
    env_value = os.environ.get("KUHP_CHAT_DB", "").strip()
    return resolve_project_path(env_value, DEFAULT_DB_PATH) if env_value else DEFAULT_DB_PATH


@dataclass(frozen=True)
class WebConfig:
    """Immutable server configuration restricted to local loopback demo/dev boundaries."""

    dev_mode: bool = False
    source_only: bool = False
    auto_load_runtime: bool = False
    model_path: Path = DEFAULT_MODEL_DIR
    adapter_path: Path | None = None
    dist_dir: Path = DEFAULT_DIST_DIR
    db_path: Path = field(default_factory=default_db_path)
    host: str = "127.0.0.1"
    port: int = 8000
    turn_timeout_seconds: float = 180.0
    shutdown_grace_seconds: float = 30.0
    allowed_hosts: frozenset[str] = field(init=False)
    allowed_origins: frozenset[str] = field(init=False)

    def __post_init__(self) -> None:
        if self.host != "127.0.0.1":
            raise ValueError("Server host must remain local loopback (127.0.0.1)")
        hosts = {f"127.0.0.1:{self.port}"}
        origins = {f"http://127.0.0.1:{self.port}"}
        if self.dev_mode:
            origins.add("http://127.0.0.1:5173")
        object.__setattr__(self, "allowed_hosts", frozenset(hosts))
        object.__setattr__(self, "allowed_origins", frozenset(origins))
