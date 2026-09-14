import laspy

from pathlib import Path

def read_las_file(las_file: str | Path) -> laspy.LasData:

    las_file = Path(las_file)
    las = laspy.read(las_file)

    return las



