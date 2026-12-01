from pathlib import Path


def resource_path(relative):
    # Nuitka sets __compiled__ in compiled modules; __file__ is then
    # <dist>/easylaz/core/resources.py and the resources sit in <dist>/resources.
    if "__compiled__" in globals():
        base = Path(__file__).parents[2]
    else:
        base = Path(__file__).parents[3]

    return base / relative

GRID_DIR = resource_path("resources/grids")
ICON_PATH = resource_path("resources/icons/easylaz-logo.png.ico")
LOG_DIR = resource_path("log")
