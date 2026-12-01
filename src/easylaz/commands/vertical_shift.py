"""
easylaz/commands/vertical_shift.py
-----------------------------------
Subcommand: easylaz-cli vertical_shift

Applies a vertical datum shift to a LAS/LAZ point cloud using a grid file
(.tif or .gtx) via pyproj. The grid file defines the offset surface (e.g.
a geoid model) applied to each point's Z value.

The grid file must be locatable by PROJ — either place it in your PROJ
data directory, or provide a full path and set PROJ_DATA accordingly.

Common use cases:
  - Applying a geoid model (e.g. NN2000, GEOID18, EGM2008)
  - Converting ellipsoidal heights to orthometric heights
  - Any vertial datum shift expressible as a grid

Examples:
  easylaz-cli vertical_shift input.laz
  easylaz-cli vertical_shift a.laz b.laz input_folder -o output_folder --grid nn2000g.gtx
"""

import argparse
import sys
from pathlib import Path

from pyproj import Transformer

import laspy
import numpy as np

import logging

from easylaz.core import io, resources


log = logging.getLogger(__name__)

DEFAULT_GRID = resources.GRID_DIR / "ChartDatum_above_Ellipsoid_EUREF89_v2025a.tif"


# ── argparse registration ─────────────────────────────────────────────────────

def register(subparsers: argparse._SubParsersAction) -> None:
    p = subparsers.add_parser(
        "vertical_shift",
        help="Apply a vertical grid shift (.tif/.gtx) to a LAS/LAZ file.",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    p.add_argument("input_las", nargs="+", help="Input LAS/LAZ files and/or folders of them")
    # p.add_argument("output_las", help="Output LAS or LAZ file")
    p.add_argument("-o" , "--output", required=False,
                   help="output dir")

    p.add_argument("--format", required=False, choices=("laz", "las"), default="laz",
                   help="Output format (default: laz)")

    p.add_argument("--grid", required=False, metavar="FILE", default=DEFAULT_GRID,
                   help="Grid file to use for the vertical shift (.tif or .gtx)")

    p.add_argument("--add", required=False, action="store_true",
                   help="Add the grid instead of subtracting.")

    # p.add_argument("--chunk-size", type=int, default=500_000, metavar="N",
    #                help="Points transformed per chunk (default: 500000)")

    p.set_defaults(func=run)


# ── implementation ────────────────────────────────────────────────────────────


def _build_transformer(grid: str | Path, add: bool) -> Transformer:

    multiplier = 1 if add else -1

    # PROJ only finds the grid by absolute path, and the quotes allow spaces in it
    grid = Path(grid).resolve()
    if not grid.is_file():
        raise FileNotFoundError(f"Grid file not found: {grid}")

    proj_pipeline = f'+proj=vgridshift +grids="{grid.as_posix()}" +multiplier={multiplier}'

    transformer = Transformer.from_pipeline(proj_pipeline)

    return transformer

def shift(las: laspy.LasData, transformer: Transformer, log=print) -> None:

    xs = np.asarray(las.x, dtype=np.float64)
    ys = np.asarray(las.y, dtype=np.float64)
    zs = np.asarray(las.z, dtype=np.float64)

    _, _, zs_out = transformer.transform(xs, ys, zs)

    # vgridshift returns inf for points it can't shift; don't write a file with those
    n_bad = np.count_nonzero(~np.isfinite(zs_out))
    if n_bad:
        msg = f"{n_bad:,} of {len(zs):,} points fall outside the grid."
        if np.abs(xs).max() > 180 or np.abs(ys).max() > 90:
            msg += " The coordinates are not longitude/latitude (projected data, e.g. UTM?)."
        raise ValueError(msg + " No output written.")

    las.z = zs_out

    log(f"Original mean Z : {zs.mean():.4f}")
    log(f"Output   mean Z : {zs_out.mean():.4f}")
    log(f"Mean shift      : {zs_out.mean() - zs.mean():+.4f}")


def vertical_shift(input_las, output=None, grid=DEFAULT_GRID, add=False, output_format="laz",
                   log=print) -> None:
    """Shift LAS/LAZ files: `input_las` is a file, a folder, or a list of them.
    Used by both the CLI and the GUI."""

    log(f"Grid file:  {grid}")
    log(f"Operation: {"add" if add else "Subtract"} grid")

    transformer = _build_transformer(grid, add)

    io.process_files(input_las, output, "k0", output_format,
                     lambda las, log: shift(las, transformer, log), log)


def run(args: argparse.Namespace) -> None:
    try:
        vertical_shift(args.input_las, args.output, args.grid, args.add, args.format)
    except (FileNotFoundError, ValueError) as e:
        sys.exit(f"Error: {e}")



