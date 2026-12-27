"""CLI entry point for `python -m kuhp_assistant.web`."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import uvicorn

from .app import create_app
from .config import DEFAULT_MODEL_DIR, WebConfig


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m kuhp_assistant.web",
        description="Menjalankan server web lokal Asisten KUHP pada 127.0.0.1.",
    )
    parser.add_argument("--dev", action="store_true", help="Izinkan origin dev Vite http://127.0.0.1:5173.")
    parser.add_argument("--source-only", action="store_true", help="Jalankan tanpa memuat model LLM.")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL_DIR, help="Path lokal model dasar.")
    parser.add_argument("--adapter", type=Path, default=None, help="Path lokal adapter LoRA opsional.")
    parser.add_argument("--port", type=int, default=8000, help="Port loopback (default 8000).")
    parser.add_argument(
        "--turn-timeout",
        type=int,
        default=180,
        metavar="SECONDS",
        help="Batas pemrosesan satu pertanyaan dalam detik (default 180; harus positif).",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.turn_timeout <= 0:
        parser.error("--turn-timeout harus lebih dari 0 detik.")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    config = WebConfig(
        dev_mode=args.dev,
        source_only=args.source_only,
        auto_load_runtime=True,
        model_path=args.model,
        adapter_path=args.adapter,
        port=args.port,
        turn_timeout_seconds=args.turn_timeout,
    )
    app = create_app(config)
    uvicorn.run(
        app,
        host=config.host,
        port=config.port,
        workers=1,
        reload=False,
        access_log=False,
    )


if __name__ == "__main__":
    main()
