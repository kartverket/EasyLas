"""
"""

import argparse
import sys

from pathlib import Path

from pyproj import Transformer, CRS
from pyproj.exceptions import CRSError

import laspy
import numpy as np

import logging

log = logging.getLogger(__name__)


def register(subparsers: argparse._SubParsersAction) -> None:

    p = subparsers.add_parser(
        "transform",
        help="Apply a coordinate transformation and/or a vertical grid shift (.tif/gtx) to a LAS/LAZ file.",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    p.add_argument("input_las", help="Input LAS or LAZ file")
    p.add_argument("output_las", help="Output LAS or LAZ file")
    
    p.add_argument("--in-crs",  required=False, metavar="CRS", default="EPSG:4326",
                   help="Source CRS as EPSG code or PROJ string (e.g. EPSG:4326)",
                   )
    p.add_argument("--out-crs", required=False, metavar="CRS", default="EPSG:4326",
                   help="Target CRS as EPSG code or PROJ string (e.g. EPSG:4326)")

    p.add_argument("--grid",    required=False, metavar="FILE",
                   help="Grid file to use for the vertical shift (.tif or .gtx)")

    p.add_argument("--chunk-size", type=int, default=500_000, metavar="N",
                   help="Points transformed per chunk (default: 500000)")

    p.set_defaults(func=run)


def run():
    pass


    
