"""
easylaz/commands/vertical_shift.py
-----------------------------------
Subcommand: EasyLaz vertical_shift

Shifts the Z values of a LAS/LAZ point cloud by sampling a GeoTIFF raster
at each point's XY location and adding (or subtracting) the raster value.

Common use cases:
  - Applying a geoid model to convert ellipsoidal → orthometric heights
  - Vertical datum transformations
  - Terrain-referenced height adjustments
"""

import argparse
import sys

import numpy as np

try:
    import laspy
except ImportError:
    sys.exit("Missing dependency: pip install laspy[lazrs]")

try:
    import rasterio
    from rasterio.sample import sample_gen
except ImportError:
    sys.exit("Missing dependency: pip install rasterio")


# ── argparse registration ─────────────────────────────────────────────────────

def register(subparsers: argparse._SubParsersAction) -> None:
    """Attach the vertical_shift subparser to the top-level subparsers group."""
    p = subparsers.add_parser(
        "vertical_shift",
        help="Shift LAS/LAZ Z values using a GeoTIFF offset raster.",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    p.add_argument("input_las",  help="Input LAS or LAZ file")
    p.add_argument("offset_tif", help="GeoTIFF raster with height offset values")
    p.add_argument("output_las", help="Output LAS or LAZ file")

    p.add_argument(
        "--mode",
        choices=["add", "subtract"],
        default="add",
        help="Add or subtract raster values from Z (default: add)",
    )
    p.add_argument(
        "--nodata-action",
        choices=["skip", "zero", "error"],
        default="zero",
        help=(
            "How to handle points outside the raster or on nodata pixels: "
            "'skip' removes them, 'zero' applies no shift, 'error' aborts "
            "(default: zero)"
        ),
    )
    p.add_argument(
        "--chunk-size",
        type=int,
        default=500_000,
        metavar="N",
        help="Points processed per chunk; controls peak memory use (default: 500000)",
    )

    p.set_defaults(func=run)


# ── implementation ────────────────────────────────────────────────────────────

def _sample_raster(src: rasterio.DatasetReader, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    """
    Sample band-1 values of *src* at the given XY coordinates.
    Returns a float64 array of the same length; nodata positions become NaN.
    """
    coords = list(zip(xs.tolist(), ys.tolist()))
    values = np.array(list(sample_gen(src, coords, indexes=1)), dtype=np.float64)

    if src.nodata is not None:
        values[values == src.nodata] = np.nan

    return values


def run(args: argparse.Namespace) -> None:
    """Entry point called by the CLI dispatcher."""
    print(f"Input LAS:    {args.input_las}")
    print(f"Offset TIF:   {args.offset_tif}")
    print(f"Output LAS:   {args.output_las}")
    print(f"Mode:         {args.mode}")
    print(f"Nodata action:{args.nodata_action}")

    # -- open inputs -----------------------------------------------------------
    las = laspy.read(args.input_las)
    n_points = len(las.points)
    print(f"\nTotal points: {n_points:,}")

    src_raster = rasterio.open(args.offset_tif)
    print(
        f"Raster CRS:   {src_raster.crs}  |  "
        f"Resolution: {src_raster.res}  |  "
        f"Nodata: {src_raster.nodata}"
    )

    xs = las.x
    ys = las.y
    zs = las.z.copy()

    # -- sample raster in chunks -----------------------------------------------
    offsets = np.full(n_points, np.nan, dtype=np.float64)
    chunk = args.chunk_size

    print(f"\nSampling raster (chunk size {chunk:,}) …")
    for start in range(0, n_points, chunk):
        end = min(start + chunk, n_points)
        offsets[start:end] = _sample_raster(src_raster, xs[start:end], ys[start:end])
        print(f"  {end:,} / {n_points:,}", end="\r")

    src_raster.close()
    print()

    # -- handle nodata points --------------------------------------------------
    nodata_mask = np.isnan(offsets)
    n_nodata = int(nodata_mask.sum())

    if n_nodata:
        print(f"Nodata/out-of-bounds points: {n_nodata:,}")
        if args.nodata_action == "error":
            sys.exit(
                "Aborting: points fall outside the raster or on nodata pixels. "
                "Use --nodata-action skip or zero to handle them."
            )
        elif args.nodata_action == "zero":
            offsets[nodata_mask] = 0.0
            print("  → Zero shift applied to those points.")
        # "skip" is handled below when writing

    # -- apply shift -----------------------------------------------------------
    if args.mode == "add":
        zs += offsets
    else:
        zs -= offsets

    # -- write output ----------------------------------------------------------
    if args.nodata_action == "skip" and n_nodata:
        keep = ~nodata_mask
        out_las = laspy.LasData(header=las.header)
        out_las.points = las.points[keep]
        out_las.z = zs[keep]
        print(f"Points written: {int(keep.sum()):,}  ({n_nodata:,} removed)")
    else:
        out_las = laspy.LasData(header=las.header)
        out_las.points = las.points
        out_las.z = zs
        print(f"Points written: {n_points:,}")

    out_las.write(args.output_las)
    print(f"\nSaved → {args.output_las}")

    # sanity check
    print(f"Original mean Z : {float(las.z.mean()):.4f}")
    print(f"Output   mean Z : {float(out_las.z.mean()):.4f}")
    print(f"Mean shift      : {float(out_las.z.mean()) - float(las.z.mean()):+.4f}")

