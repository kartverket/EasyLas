"""
easylaz/core/io.py
------------------
Shared file handling for the operations: find the input LAS/LAZ files, run
an operation on each one, and write the results to the output folder.
"""

from pathlib import Path

import laspy


LAS_SUFFIXES = (".las", ".laz")


def find_las_files(input_path: str | Path) -> list[Path]:
    """Return the input file, or the LAS/LAZ files in the input folder."""

    input_path = Path(input_path).resolve()

    if input_path.is_file():
        return [input_path]

    if not input_path.is_dir():
        raise FileNotFoundError(f"Input not found: {input_path}")

    # check the suffix instead of globbing, so .LAZ/.LAS are found on Linux too
    files = sorted(file for file in input_path.iterdir()
                   if file.is_file() and file.suffix.lower() in LAS_SUFFIXES)
    if not files:
        raise FileNotFoundError(f"No LAS/LAZ files in {input_path}")

    return files


def process_files(input_path, output_dir, tag: str, output_format: str, operation, log=print) -> None:
    """Apply `operation(las, log)` to each input file and write <stem>.<tag>.<output_format>.

    The output folder defaults to the input's folder. The operation changes the
    LasData in place, and raises ValueError to stop without writing the file.
    """

    files = find_las_files(input_path)

    output_dir = files[0].parent if output_dir is None else Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    log(f"Input file(s) in {files[0].parent}:\n{[file.name for file in files]}")
    log(f"Output: {output_dir} ({output_format})")

    for file in files:
        las = laspy.read(file)
        log(f"\n{file.name}: {len(las.points):,} points")

        try:
            operation(las, log)
        except ValueError as e:
            raise ValueError(f"{file.name}: {e}") from e

        # laspy compresses based on the suffix
        out_file = output_dir / f"{file.stem}.{tag}.{output_format}"
        las.write(out_file)
        log(f"Saved → {out_file}")
