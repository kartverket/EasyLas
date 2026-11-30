
import numpy as np
from pyproj import CRS, Transformer, transformer
from pyproj.crs import CompoundCRS
import laspy
from pathlib import Path
import time

import logging


log = logging.getLogger(__name__)

# Horizontal output CRS the function supports.
# Geographic = ETRS89 (4258); UTM = ETRS89 / UTM zones used in Norway.
_HORIZONTAL_OUT = {
    "geographic": 4258,   # ETRS89 lon/lat
    "utm32": 25832,       # ETRS89 / UTM zone 32N
    "utm33": 25833,       # ETRS89 / UTM zone 33N
    "utm35": 25835,       # ETRS89 / UTM zone 35N
}

_CD_NORWAY_DEPTH = 9672   # vertical CRS: CD Norway depth (axis points down)


def create_cd_transformer(source_epsg: str, horizontal_out: str) -> Transformer:
    """
    Build a transformer from any source CRS to a Norwegian Chart Datum
    (sjøkartnull / CD Norway depth) compound CRS.

    Parameters
    ----------
    source_epsg : str
        EPSG code of the source data, e.g. "4979" for WGS84 3D GNSS data.
        Must be a 3D CRS (carry ellipsoidal height) for the vertical
        shift to be applied.
    horizontal_out : str
        One of: "geographic", "utm32", "utm33", "utm35".

    Returns
    -------
    pyproj.Transformer
        A 4D transformer. Call transform(x, y, z, epoch).

    Notes
    -----
    - Output Z is a DEPTH (positive downward) relative to chart datum.
    - only_best=True makes PROJ refuse a low-accuracy/noop fallback, so a
      missing exact path raises rather than silently losing ~1 m.
    - Requires the CD grid: enable the PROJ network or install it locally.
    """
    if horizontal_out not in _HORIZONTAL_OUT:
        raise ValueError(
            f"horizontal_out must be one of {list(_HORIZONTAL_OUT)}, "
            f"got {horizontal_out!r}"
        )

    source = CRS.from_user_input(source_epsg)
    horiz = CRS.from_epsg(_HORIZONTAL_OUT[horizontal_out])
    target = CompoundCRS(
        name=f"{horiz.name} + CD Norway depth",
        components=[horiz, CRS.from_epsg(_CD_NORWAY_DEPTH)],
    )

    return Transformer.from_crs(source, target, always_xy=True, only_best=True)



def las_transform(las_input: str, las_output: str, transformer: Transformer):

    las = laspy.read(las_input)
    n_points = len(las.points)
    log.info(f"Total Points: {n_points}")

    xs = np.asarray(las.x, dtype=np.float64)
    ys = np.asarray(las.y, dtype=np.float64)
    zs = np.asarray(las.z, dtype=np.float64)
 
    # start_time = time.time()
    # xs_out, ys_out, zs_out = transformer.transform(
    #     xs, ys, zs
    # )
    xs_out, ys_out, zs_out = xs, ys, zs

    # ------ Construct Las file ------
    out_header = laspy.LasHeader(point_format=las.header.point_format, version=las.header.version)
    out_header.offsets = np.array([xs_out.min(), ys_out.min(), zs_out.min()])
    out_header.scales = las.header.scales

    out_las = laspy.LasData(out_header)

    # Copy all data from Original las file
    for dim in las.point_format.dimension_names:
        print(dim)
        out_las[dim] = las[dim]

    # Overwrite points:
    out_las.x = xs_out
    out_las.y = ys_out
    out_las.z = zs_out

    out_las.update_header()
    out_las.write(las_output)
    # used_time = time.time() - start_time


def las_transform_v(las_input: str, las_output: str, grid: str, multiplier: int=-1):

    las = laspy.read(las_input)
    n_points = len(las.points)
    log.info(f"Total Points: {n_points}")

    xs = np.asarray(las.x, dtype=np.float64)
    ys = np.asarray(las.y, dtype=np.float64)
    zs = np.asarray(las.z, dtype=np.float64)
 
    transformer = Transformer.from_pipeline(f"+proj=vgridshift +grids={grid} +multiplier={multiplier}")

    start_time = time.time()
    _, _, zs_out = transformer.transform(
        xs, ys, zs
    )

    las.z = zs_out

    las.write(las_output)
    used_time = time.time() - start_time


if __name__ == "__main__":
    las_input = "C:/Users/karveg/Tokt/Tromsø_april_2026/AutoClean/Tromsøysundet/Export/nerstrandkaia_lat_lon/test/0009_20260423_094329_NoLine.0001.laz"
    las_output = "C:/Users/karveg/Tokt/Tromsø_april_2026/AutoClean/Tromsøysundet/Export/nerstrandkaia_lat_lon/test/test_out.laz"


    grid = Path.home() / "Dev/EasyLas/grids/ChartDatum_above_Ellipsoid_EUREF89_v2025a.tif"
    multiplier = -1
    # transformer = create_transformer(grid.as_posix(), -1, from_crs="4326", to_crs="25833")
    # transformer = create_cd_transformer("4979", "25833")

    las = laspy.read(las_input)
    print(type(las))

    # print( transformer.definition )
    # transformer = Transformer.from_pipeline(f"+proj=vgridshift +grids={grid} +multiplier={multiplier}")

    # las_transform(las_input, las_output, transformer)

