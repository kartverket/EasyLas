"""
easylaz/core/info.py
--------------------
Read the header of a LAS/LAZ file (no points) into nested dicts: sections of
fields with plain str/int/float/bool/None/list values. The CLI prints them or
writes them as JSON, the GUI shows them as a tree.
"""

import struct
from pathlib import Path

import laspy
from laspy.vlrs.known import GeoKeyDirectoryVlr, WktCoordinateSystemVlr


GEOKEY_NAMES = {
    1024: "GTModelType",
    1025: "GTRasterType",
    1026: "GTCitation",
    2048: "GeographicType",
    2049: "GeogCitation",
    2050: "GeogGeodeticDatum",
    2054: "GeogAngularUnits",
    3072: "ProjectedCSType",
    3073: "PCSCitation",
    3074: "Projection",
    3075: "ProjCoordTrans",
    3076: "ProjLinearUnits",
    4096: "VerticalCSType",
    4097: "VerticalCitation",
    4098: "VerticalDatum",
    4099: "VerticalUnits",
}

GEO_DOUBLE_PARAMS = 34736
GEO_ASCII_PARAMS = 34737

DIMENSION_TYPES = {"SignedInteger": "int", "UnsignedInteger": "uint", "FloatingPoint": "float"}

# counts and sizes get thousands separators, IDs and codes don't
GROUPED_FIELDS = {"Point count", "Points by return", "Size (bytes)"}


def header_info(path) -> dict:
    path = Path(path)
    with laspy.open(path) as reader:
        header = reader.header
        return {
            "File": {
                "Path": str(path.resolve()),
                "Size (bytes)": path.stat().st_size,
                "Compressed (LAZ)": header.are_points_compressed,
            },
            "Header": _header(header),
            "Coordinate system": _crs(header),
            "Point format": _point_format(header.point_format),
            "VLRs": _vlrs(header.vlrs),
            "EVLRs": _vlrs(header.evlrs or []),
        }


def _xyz(values) -> list[float]:
    return [float(v) for v in values]


def _header(header: laspy.LasHeader) -> dict:
    by_return = [int(n) for n in header.number_of_points_by_return]
    while by_return and by_return[-1] == 0:
        by_return.pop()

    gps_standard = int(header.global_encoding.gps_time_type) == 1

    return {
        "Version": str(header.version),
        "Point format": header.point_format.id,
        "Point count": header.point_count,
        "Points by return": by_return,
        "Scale": _xyz(header.scales),
        "Offset": _xyz(header.offsets),
        "Min": _xyz(header.mins),
        "Max": _xyz(header.maxs),
        "System identifier": header.system_identifier.strip("\0 "),
        "Generating software": header.generating_software.strip("\0 "),
        "Creation date": header.creation_date.isoformat() if header.creation_date else None,
        "File source ID": header.file_source_id,
        "GUID": str(header.uuid),
        "GPS time": "Adjusted standard GPS time" if gps_standard else "GPS week time",
        "WKT flag": header.global_encoding.wkt,
    }


def _crs(header: laspy.LasHeader) -> dict:
    try:
        crs = header.parse_crs()
    except Exception as e:
        return {"Error": f"Could not read the coordinate system: {e}"}

    if crs is None:
        return {"Name": None, "Note": "No coordinate system in the file"}

    if crs.is_compound:
        vertical = next((sub.name for sub in crs.sub_crs_list if sub.is_vertical), None)
    elif len(crs.axis_info) == 3:
        vertical = "Ellipsoidal height"
    else:
        vertical = None

    fields = {
        "Name": crs.name,
        "Type": crs.type_name,
        "EPSG": crs.to_epsg(),
        "Vertical": vertical,
    }
    if crs.is_compound:
        fields["Components"] = {sub.type_name: sub.name for sub in crs.sub_crs_list}
    return fields


def _dimension_type(dim) -> str:
    kind = dim.kind.name
    if kind == "BitField":
        text = f"{dim.num_bits} bit"
    else:
        text = f"{DIMENSION_TYPES.get(kind, kind)}{dim.num_bits // dim.num_elements}"
    if dim.num_elements > 1:
        text += f"[{dim.num_elements}]"
    if not dim.is_standard:
        text += " (extra bytes)"
    if dim.description:
        text += f" – {dim.description}"
    return text


def _point_format(point_format) -> dict:
    return {
        "ID": point_format.id,
        "Point size (bytes)": point_format.size,
        "Extra bytes": point_format.num_extra_bytes,
        "Dimensions": {dim.name: _dimension_type(dim) for dim in point_format.dimensions},
    }


def _geo_keys(vlr: GeoKeyDirectoryVlr, vlrs) -> dict:
    # string and double values live in their own VLRs, at the key's offset
    params = {v.record_id: v.record_data_bytes() for v in vlrs
              if v.user_id == "LASF_Projection" and v.record_id in (GEO_DOUBLE_PARAMS, GEO_ASCII_PARAMS)}

    keys = {}
    for key in vlr.geo_keys:
        if key.tiff_tag_location == GEO_ASCII_PARAMS and GEO_ASCII_PARAMS in params:
            data = params[GEO_ASCII_PARAMS][key.value_offset:key.value_offset + key.count]
            value = data.decode("ascii", errors="replace").strip("|\0 ")
        elif key.tiff_tag_location == GEO_DOUBLE_PARAMS and GEO_DOUBLE_PARAMS in params:
            data = params[GEO_DOUBLE_PARAMS][key.value_offset * 8:(key.value_offset + key.count) * 8]
            values = list(struct.unpack(f"<{len(data) // 8}d", data))
            value = values[0] if len(values) == 1 else values
        else:
            value = key.value_offset
        keys[f"{GEOKEY_NAMES.get(key.id, 'Key')} ({key.id})"] = value
    return keys


def _vlrs(vlrs) -> dict:
    result = {}
    for i, vlr in enumerate(vlrs, 1):
        fields = {
            "Description": vlr.description.strip("\0 "),
            "User ID": vlr.user_id,
            "Record ID": vlr.record_id,
            "Size (bytes)": len(vlr.record_data_bytes()),
        }
        if isinstance(vlr, WktCoordinateSystemVlr):
            fields["WKT"] = vlr.string.strip("\0 ")
        elif isinstance(vlr, GeoKeyDirectoryVlr):
            fields["GeoKeys"] = _geo_keys(vlr, vlrs)
        result[f"{i}. {vlr.user_id} {vlr.record_id}"] = fields
    return result


def format_value(value, key: str = "") -> str:
    if value is None:
        return "–"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, int) and key in GROUPED_FIELDS:
        return f"{value:,}"
    if isinstance(value, list):
        return ", ".join(format_value(v, key) for v in value) or "–"
    return str(value)


def format_lines(info: dict, indent: int = 0):
    """Yield the info as indented text lines, for printing."""
    pad = "  " * indent
    for key, value in info.items():
        if isinstance(value, dict):
            yield f"{pad}{key}:" if value else f"{pad}{key}: –"
            yield from format_lines(value, indent + 1)
        else:
            text = format_value(value, key).replace("\n", "\n" + pad + "    ")
            yield f"{pad}{key}: {text}"
