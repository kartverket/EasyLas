"""
EasyLaz/commands/vertical_shift.py
-----------------------------------
Subcommand: EasyLaz vertical_shift

Applies a vertical datum shift to a LAS/LAZ point cloud using a grid file
(.tif or .gtx) via pyproj. The grid file defines the offset surface (e.g.
a geoid model) applied to each point's Z value.

The grid file must be locatable by PROJ — either place it in your PROJ
data directory, or provide a full path and set PROJ_DATA accordingly.

Common use cases:
  - Applying a geoid model (e.g. NN2000, GEOID18, EGM2008)
  - Converting ellipsoidal heights to orthometric heights
  - Any vertial datum shift expressible as a grid

Example:
  EasyLaz vertical_shift input.las output.las \\
      --grid nn2000g.gtx
"""

import argparse
from pathlib import Path

from pyproj import Transformer

import laspy
import numpy as np

import logging

log = logging.getLogger(__name__)


# ── argparse registration ─────────────────────────────────────────────────────

def register(subparsers: argparse._SubParsersAction) -> None:
    p = subparsers.add_parser(
        "vertical_shift",
        help="Apply a vertical grid shift (.tif/.gtx) to a LAS/LAZ file.",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    p.add_argument("input_las",  help="Input LAS or LAZ file")
    p.add_argument("output_las", help="Output LAS or LAZ file")

    p.add_argument("--grid",    required=False, metavar="FILE",
                   help="Grid file to use for the vertical shift (.tif or .gtx)")

    p.add_argument("--subtract", required=False, action="store_true",
                   help="Subtracts the grid instead of adding.")

    p.add_argument("--chunk-size", type=int, default=500_000, metavar="N",
                   help="Points transformed per chunk (default: 500000)")

    p.set_defaults(func=run)


# ── implementation ────────────────────────────────────────────────────────────


def _build_transformer(grid: str, subtract: bool) -> Transformer:

    multiplier = -1 if subtract else 1

    proj_pipeline = f"+proj=vgridshift +grids={grid} +multiplier={multiplier}"

    transformer = Transformer.from_pipeline(proj_pipeline)

    return transformer


def run(args: argparse.Namespace) -> None:

    # FIXME: This should not be hardcoded
    grid  = Path.home() / "Dev/EasyLas/grids/ChartDatum_above_Ellipsoid_EUREF89_v2025a.tif"
    args.grid = grid.as_posix()
    print(f"Input LAS:  {args.input_las}")
    print(f"Output LAS: {args.output_las}")
    print(f"Grid file:  {args.grid}")

    # -- read input ------------------------------------------------------------
    las = laspy.read(args.input_las)
    n_points = len(las.points)
    print(f"\nTotal points: {n_points:,}")
 
    xs = np.asarray(las.x, dtype=np.float64)
    ys = np.asarray(las.y, dtype=np.float64)
    zs = np.asarray(las.z, dtype=np.float64)


    # -- build transformer -----------------------------------------------------
    transformer = _build_transformer(args.grid, args.subtract)

    # -- transform in chunks ---------------------------------------------------
    xs_out = np.empty(n_points, dtype=np.float64)
    ys_out = np.empty(n_points, dtype=np.float64)
    zs_out = np.empty(n_points, dtype=np.float64)
    chunk = args.chunk_size

    print(f"Transforming in chunks of {chunk:,} ...")
    for start in range(0, n_points, chunk):
        end = min(start + chunk, n_points)
        xs_out[start:end], ys_out[start:end], zs_out[start:end] = transformer.transform(
            xs[start:end],
            ys[start:end],
            zs[start:end],
        )
        print(f"  {end:,} / {n_points:,}", end="\r")
    print()

    # -- write output ----------------------------------------------------------

    las.z = zs_out

    las.write(args.output_las)

    print(f"Saved → {args.output_las}")
    print(f"Original mean Z : {zs.mean():.4f}")
    print(f"Output   mean Z : {zs_out.mean():.4f}")
    print(f"Mean shift      : {zs_out.mean() - zs.mean():+.4f}")

