"""Command line for salesclean. All file reading and writing lives here."""

import argparse
import csv
import json
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, fields
from pathlib import Path
from typing import Any

from salesclean.clean import INPUT_COLUMNS, CleanRow, clean_sales

CLEAN_COLUMNS = [field.name for field in fields(CleanRow)]
REJECTED_COLUMNS = [*INPUT_COLUMNS, "reason"]


def read_rows(path: Path) -> list[dict[str, str]]:
    """Read the raw CSV as text. A completely empty file gives no rows."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, restval="")
        if reader.fieldnames is None:
            return []
        reader.fieldnames = [name.strip().lower() for name in reader.fieldnames]
        missing = [c for c in INPUT_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise ValueError(f"{path} is missing column(s): {', '.join(missing)}")

        rows: list[dict[str, str]] = []
        for row in reader:
            if None in row:  # more values than headers
                raise ValueError(
                    f"{path} line {reader.line_num} has too many values. "
                    'Prices with commas must be quoted, like "1,500".'
                )
            rows.append({column: row[column] for column in INPUT_COLUMNS})
        return rows


def write_csv(
    path: Path, columns: Sequence[str], rows: Iterable[Mapping[str, Any]]
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, data: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, ensure_ascii=False)
    path.write_text(text + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="salesclean",
        description="Clean a raw sales CSV and report exactly what changed.",
    )
    parser.add_argument("input", type=Path, help="raw sales CSV")
    parser.add_argument("--out", type=Path, required=True, help="clean CSV to write")
    parser.add_argument("--report", type=Path, required=True, help="JSON report")
    parser.add_argument(
        "--rejected",
        type=Path,
        help="CSV for rejected rows (default: rejected.csv next to --out)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    rejected_path = args.rejected or args.out.with_name("rejected.csv")

    paths = [args.input, args.out, args.report, rejected_path]
    if len({path.resolve() for path in paths}) < len(paths):
        print("error: input and output files must all be different", file=sys.stderr)
        return 2

    try:
        result = clean_sales(read_rows(args.input))
        write_csv(args.out, CLEAN_COLUMNS, (asdict(row) for row in result.clean))
        write_csv(rejected_path, REJECTED_COLUMNS, result.rejected)
        write_json(args.report, result.report)
    except (OSError, ValueError, csv.Error) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    report = result.report
    print(
        f"{report['rows_in']} rows in = {report['rows_out']} clean"
        f" + {report['duplicates_removed']} duplicates"
        f" + {report['dates_rejected']} rejected dates"
    )
    print(report["difference_explained"]["summary"])
    return 0
