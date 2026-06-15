"""
EasyLaz/__main__.py  –  Entry point for `python -m easylaz` and the `EasyLaz` console script.

Adding a new subcommand:
  1. Create easylaz/commands/my_command.py with:
       def register(subparsers): ...   # adds the subparser + sets func=run
       def run(args): ...              # receives the parsed Namespace
  2. Import and call register() here in _build_parser().
"""

import argparse
from pathlib import Path
import sys

from EasyLas.commands import vertical_shift
from EasyLas.logger import setup_logging


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="EasyLaz",
        description="A toolkit for LAS/LAZ point cloud processing.",
    )
    parser.add_argument(
        "--version", action="version", version="%(prog)s 0.1.0"
    )

    subparsers = parser.add_subparsers(
        title="commands",
        dest="command",
        metavar="<command>",
    )
    subparsers.required = True  # print help instead of silent exit when omitted

    # ── register subcommands ──────────────────────────────────────────────────
    vertical_shift.register(subparsers)
    # future: clip.register(subparsers)
    # future: thin.register(subparsers)

    return parser


def main():

    project_root = Path(__file__).parents[3]

    setup_logging(project_root.joinpath("log").as_posix())

    parser = _build_parser()
    args = parser.parse_args()
    args.func(args)  # each subcommand sets args.func = its own run()


if __name__ == "__main__":
    main()
