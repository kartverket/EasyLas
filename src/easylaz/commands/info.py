"""
easylaz/commands/info.py
------------------------
Subcommand: easylaz-cli info

Shows the header of LAS/LAZ files: version, point format, point count, extent,
coordinate system, point dimensions and VLRs. Only the header is read, so it
is fast even for large files.

Examples:
  easylaz-cli info input.laz
  easylaz-cli info input_folder --json > headers.json
"""

import argparse
import json
import sys

from laspy.errors import LaspyException

from easylaz.core import io
from easylaz.core.info import format_lines, header_info


# ── argparse registration ─────────────────────────────────────────────────────

def register(subparsers: argparse._SubParsersAction) -> None:
    p = subparsers.add_parser(
        "info",
        help="Show the header of LAS/LAZ files.",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    p.add_argument("input_las", nargs="+", help="Input LAS/LAZ files and/or folders of them")
    p.add_argument("--json", action="store_true",
                   help="Write a JSON list with one object per file")

    p.set_defaults(func=run)


# ── implementation ────────────────────────────────────────────────────────────

def run(args: argparse.Namespace) -> None:
    try:
        files = io.find_las_files(args.input_las)
    except FileNotFoundError as e:
        sys.exit(f"Error: {e}")

    infos = []
    for file in files:
        try:
            infos.append(header_info(file))
        except LaspyException as e:
            sys.exit(f"Error: {file.name}: {e}")

    if args.json:
        print(json.dumps(infos, indent=2, ensure_ascii=False))
        return

    for i, info in enumerate(infos):
        if i:
            print("\n" + "─" * 60 + "\n")
        print("\n".join(format_lines(info)))
