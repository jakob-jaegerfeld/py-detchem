import numpy as np
import re
from typing import TypedDict, NotRequired, Unpack

# Define function parameters as reusable TypedDict
class ParseCSVParams(TypedDict):
    delimiter: NotRequired[str]
    skiprows: NotRequired[list[int]]
    header: NotRequired[int | None]

class ParseCSVParamsWithPath(ParseCSVParams):
    file_path: str

type IParsedCSV = np.ndarray

def parse_csv(
        **kwargs: Unpack[ParseCSVParamsWithPath]
) -> IParsedCSV:
    """
    Parses a CSV file into a structured numpy array.
    Columns are inferred from the header line, and data types are assumed to be float64.

    The columns can be accessed by name, e.g., parsed_csv['column_name'].
    Rows are accessed by index, e.g., parsed_csv[0] for the first row.
    """
    file_path: str = kwargs["file_path"]
    delimiter: str = kwargs.get("delimiter", "\t")
    skiprows: list[int] = kwargs.get("skiprows", [])
    header: int | None = kwargs.get("header", None)

    skip_rows_set = set(skiprows) if skiprows else set()
    delimiter_pattern = re.compile(delimiter)

    if header is None:
        header = 0
        while header in skip_rows_set:
            header += 1

    with open(file_path, "r") as file:
        # Consume lines up to the header index
        for _ in range(header):
            file.readline()

        header_line = file.readline().rstrip("\r\n").strip()
        raw_cols = delimiter_pattern.split(header_line)
        columns = [col.strip() for col in raw_cols if col.strip()]
        dtype = np.dtype([(col, np.float64) for col in columns])

        capacity = 10_000
        parsed_csv =  np.empty(
            shape = capacity,
            dtype = dtype
        )
        row_count = 0 # keep track of how many data rows are stored in the parsed_csv var
        line_idx = header + 1

        for line in file:
            if line_idx in skip_rows_set:
                line_idx += 1
                continue
            line_idx += 1

            line = line.rstrip("\r\n").strip()
            # Skip blank lines
            if not line:
                continue

            tokens = [float(x) for x in delimiter_pattern.split(line) if x]
            if not tokens:
                continue

            # Increase mem size of parsed_csv if capacity is reached
            if row_count >= capacity:
                capacity *= 2
                parsed_csv.resize(capacity, refcheck=False)

            parsed_csv[row_count] = tuple(tokens)
            row_count += 1

    return parsed_csv[:row_count]