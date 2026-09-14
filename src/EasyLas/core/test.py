
from datetime import datetime, timedelta
import pyproj
from pyproj import CRS, Transformer
from pyproj.crs import CompoundCRS

import numpy as np

import laspy


def get_gps_epoch_from_gps_seconds(las: laspy.LasData):
    GPS_EPOCH = datetime(1980, 1, 6)

    gps_type = las.header.global_encoding.gps_time_type

    standard_gps = np.asarray(las.gps_time) + 1e9
    gps_seconds = np.median(standard_gps)
    collection_date = GPS_EPOCH + timedelta(seconds=gps_seconds)

    year_start = datetime(collection_date.year, 1, 1)
    next_year = datetime(collection_date.year + 1, 1, 1)
    decimal_year = collection_date.year + (collection_date - year_start) / (next_year - year_start)

    print(decimal_year)





las_input = "C:/Users/karveg/Tokt/Tromsø_april_2026/AutoClean/Tromsøysundet/Export/nerstrandkaia_lat_lon/test/0009_20260423_094329_NoLine.0001.laz"
las_output = "C:/Users/karveg/Tokt/Tromsø_april_2026/AutoClean/Tromsøysundet/Export/nerstrandkaia_lat_lon/test/test_out.laz"
las = laspy.read(las_input)

epoch = get_gps_epoch_from_gps_seconds(las)


source = CRS.from_epsg(4979)
target = CompoundCRS(
    name=f"{source.name}",
    components=[CRS.from_epsg(4258), CRS.from_epsg(9672)]

)
transformer = Transformer.from_crs(source, target)

xs = np.asarray(las.x, dtype=np.float64)
ys = np.asarray(las.y, dtype=np.float64)
zs = np.asarray(las.z, dtype=np.float64)
#
x, y, z = transformer.transform(xs, ys, zs)

# diff = np.abs(x - xs)
# print(diff, np.sum(diff))


# out_header = laspy.LasHeader(point_format=las.header.point_format, version=las.header.version)
# # out_header.offsets = np.array([x.min(), y.min(), z.min()])
# out_header.scales = las.header.scales
#
# out_las = laspy.LasData(out_header)
#
# # Copy all data from Original las file
# for dim in las.point_format.dimension_names:
#     print(dim)
#     out_las[dim] = las[dim]
#
# # Overwrite points:
# out_las.x = x
# out_las.y = y
# out_las.z = z
#
# out_las.update_header()
# out_las.write(las_output)
# # used_time = time.time() - start_time
