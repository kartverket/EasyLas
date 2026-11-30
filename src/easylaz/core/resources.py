import sys
from pathlib import Path


def resource_path(relative):
    if getattr(sys, "frozen", False):
        base =  Path(getattr(sys, "_MEIPASS"))
    else:
        base = Path(__file__).parents[3]

    # base = Path(getattr(sys, "_MEIPASS", Path.cwd()))
    return base / relative

GRID_DIR = resource_path("resources/grids")
LOG_DIR = resource_path("log")
