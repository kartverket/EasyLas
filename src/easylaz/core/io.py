"""
easylaz/core/io.py
------------------
Shared file handling for the operations: find the input LAS/LAZ files, run
an operation on each one, and write the results to the output folder.
"""

from pathlib import Path

import laspy


LAS_SUFFIXES = (".las", ".laz")
OUTPUT_TAG = "transformed"  # output files are named <stem>.transformed.<las|laz>


def is_las_file(path: Path) -> bool:
    # check the suffix instead of globbing, so .LAZ/.LAS are found on Linux too
    return path.is_file() and path.suffix.lower() in LAS_SUFFIXES


def find_las_files(inputs) -> list[Path]:
    """Return the files to process for one or more inputs: files as given, folders expanded
    to the LAS/LAZ files in them. Duplicates are dropped, the order is kept."""

    if isinstance(inputs, (str, Path)):
        inputs = [inputs]

    files = []
    for input_path in inputs:
        input_path = Path(input_path).resolve()

        if input_path.is_file():
            found = [input_path]
        elif input_path.is_dir():
            found = sorted(file for file in input_path.iterdir() if is_las_file(file))
            if not found:
                raise FileNotFoundError(f"No LAS/LAZ files in {input_path}")
        else:
            raise FileNotFoundError(f"Input not found: {input_path}")

        files += [file for file in found if file not in files]

    return files


def process_files(inputs, output_dir, output_format: str, operation, log=print) -> None:
    """Apply `operation(las, log)` to each input file and write <stem>.transformed.<output_format>.

    `inputs` is a file, a folder, or a list of them. Without an output folder,
    each result is written next to its input file. The operation changes the
    LasData in place, and raises ValueError to stop without writing the file.
    """

    files = find_las_files(inputs)

    if output_dir is not None:
        output_dir = Path(output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=True)

    log(f"{len(files)} input file(s)")
    log(f"Output: {output_dir or 'next to each input file'} ({output_format})")

    for file in files:
        las = laspy.read(file)
        log(f"\n{file}: {len(las.points):,} points")

        try:
            operation(las, log)
        except ValueError as e:
            raise ValueError(f"{file.name}: {e}") from e

        # laspy compresses based on the suffix
        out_file = (output_dir or file.parent) / f"{file.stem}.{OUTPUT_TAG}.{output_format}"
        las.write(out_file)
        log(f"Saved → {out_file}")
