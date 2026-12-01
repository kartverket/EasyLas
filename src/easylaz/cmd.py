"""
easylaz/cmd.py  –  Entry point for `python -m easylaz` and the `easylaz-cli` console script.

Adding a new subcommand:
  1. Create easylaz/commands/my_command.py with:
       def register(subparsers): ...   # adds the subparser + sets func=run
       def run(args): ...              # receives the parsed Namespace
  2. Import and call register() here in _build_parser().
"""

import argparse
# from pathlib import Path
# import sys

from easylaz import __version__
from easylaz.commands import info, vertical_shift
# from easylaz.core.resources import LOG_DIR
# from easylaz.core.logger import setup_logging


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="easylaz-cli",
        description="A toolkit for LAS/LAZ point cloud processing.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )

    subparsers = parser.add_subparsers(
        title="commands",
        dest="command",
        metavar="<command>",
    )
    # no command opens the GUI (e.g. double-clicking the exe)

    # ── register subcommands ──────────────────────────────────────────────────
    info.register(subparsers)
    vertical_shift.register(subparsers)
    subparsers.add_parser("gui", help="Open the graphical interface.").set_defaults(func=_run_gui)
    # future: clip.register(subparsers)
    # future: thin.register(subparsers)

    return parser


def _run_gui(args: argparse.Namespace) -> None:
    from easylaz import gui  # imported here so the CLI doesn't load Qt
    gui.main()


def main():

    # setup_logging(LOG_DIR.as_posix())


    parser = _build_parser()
    args = parser.parse_args()
    if args.command is None:
        _run_gui(args)
        return
    args.func(args)  # each subcommand sets args.func = its own run()


if __name__ == "__main__":
    main()
