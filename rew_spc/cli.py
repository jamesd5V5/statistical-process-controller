"""Argument parsing and program entry."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from rew_spc.commands import cmd_capture, cmd_check
from rew_spc.constants import DEFAULT_HOST, DEFAULT_PORT


def _configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="REW SPC: magnitude vs reference JSON")
    p.add_argument("--host", default=DEFAULT_HOST, help="REW API host")
    p.add_argument("--port", type=int, default=DEFAULT_PORT, help="REW API port")

    sub = p.add_subparsers(dest="command", required=True)

    cap = sub.add_parser("capture-reference", help="Save current REW FR as reference JSON")
    cap.add_argument("--output", "-o", required=True, help="Output JSON path")
    cap.add_argument("--measurement", "-m", default=None, help="Index or UUID (default: selected)")
    cap.add_argument("--smoothing", default="1/12")
    cap.add_argument("--ppo", type=int, default=48)
    cap.add_argument("--unit", default="SPL")
    cap.add_argument("--tolerance-db", type=float, default=3.0)
    cap.add_argument("--name", default=None)
    cap.set_defaults(func=cmd_capture)

    chk = sub.add_parser("check", help="Compare live measurement to reference")
    chk.add_argument("--reference", "-r", required=True, type=Path, help="Reference JSON path")
    chk.add_argument("--measurement", "-m", default=None, help="Index or UUID (default: selected)")
    chk.add_argument(
        "--tolerance-db",
        type=float,
        default=None,
        help="Override tolerance (default: value in reference JSON)",
    )
    chk.set_defaults(func=cmd_check)

    return p


def main(argv: list[str] | None = None) -> int:
    _configure_logging()
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
