import logging
import logging.handlers
from pathlib import Path
import sys

def setup_logging(log_dir: str = "log", level: int = logging.DEBUG):
    """Configure the logging module. 

    Call once at startup in main.py before anything else is created.
    All modules then just call logging.getLogger(__name__).
    """
    Path(log_dir).mkdir(exist_ok=True)

    root = logging.getLogger()
    root.setLevel(level)

    # --- Formatter ---
    fmt = logging.Formatter(
        # fmt   = "%(asctime)s.%(msecs)03d | %(levelname)-8s | %(threadName)-14s | %(name)-10s | %(message)s",
        fmt   = "%(asctime)s.%(msecs)03d %(name)-10s | %(message)s",
        datefmt = "%Y-%m-%d %H:%M:%S"
    )

    # --- Console handler — INFO and above only ---
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.INFO)
    console.setLevel(level)
    console.setFormatter(fmt)

    # --- Rotating file handler — full DEBUG log ---
    file_handler = logging.handlers.RotatingFileHandler(
        filename    = f"{log_dir}/app.log",
        maxBytes    = 10 * 1024 * 1024,   # 10 MB per file
        backupCount = 5,                   # keep 5 rotated files
        encoding    = "utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(fmt)

    root.addHandler(console)
    root.addHandler(file_handler)


def setup_logging_dev():
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
