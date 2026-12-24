"""End-to-end tests: real files in, real files out."""

import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

from salesclean.cli import main

PROJECT = Path(__file__).resolve().parent.parent
RAW_SALES = PROJECT / "data" / "raw_sales.csv"
HEADER = "order_id,date,branch,product,qty,price\n"
CLEAN_HEADER = [
    "order_id", "date", "branch", "product", "qty", "price", "total", "is_return",
]  # fmt: skip


def run(source: Path, out_dir: Path) -> int:
    return main(
        [
            str(source),
            "--out", str(out_dir / "clean_sales.csv"),
            "--report", str(out_dir / "report.json"),
        ]
    )  # fmt: skip


def read_csv(path: Path) -> list[list[str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.reader(handle))


@pytest.mark.parametrize("content", ["", HEADER])
def test_empty_file_gives_headers_and_zero_counts(tmp_path: Path, content: str) -> None:
    source = tmp_path / "raw.csv"
    source.write_text(content, encoding="utf-8")
    assert run(source, tmp_path) == 0
    assert read_csv(tmp_path / "clean_sales.csv") == [CLEAN_HEADER]
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["rows_in"] == report["rows_out"] == 0


def test_generated_file_runs_end_to_end(tmp_path: Path) -> None:
    assert run(RAW_SALES, tmp_path) == 0
    raw = read_csv(RAW_SALES)[1:]
    clean = read_csv(tmp_path / "clean_sales.csv")
    rejected = read_csv(tmp_path / "rejected.csv")
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))

    assert clean[0] == CLEAN_HEADER
    assert rejected[0][-1] == "reason"
    assert all(row[-1] for row in rejected[1:])

    # Compare the report with the files themselves, not with its own numbers.
    assert report["rows_in"] == len(raw) >= 500
    assert report["rows_out"] == len(clean) - 1
    assert report["dates_rejected"] == len(rejected) - 1
    assert len(raw) == (
        len(clean) - 1 + len(rejected) - 1 + report["duplicates_removed"]
    )
    assert report["returns"] == sum(row[7] == "True" for row in clean[1:])
    totals = sum(float(row[6]) for row in clean[1:] if row[6])
    assert report["total_revenue_after"] == pytest.approx(totals)
    assert report["difference_explained"]["unexplained"] == 0


def test_generator_is_reproducible(tmp_path: Path) -> None:
    script = PROJECT / "data" / "make_raw_sales.py"
    fresh = tmp_path / "fresh.csv"
    subprocess.run([sys.executable, str(script), str(fresh)], check=True)
    assert read_csv(fresh) == read_csv(RAW_SALES)


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("order_id,date\nORD-1,05/11/2026\n", "missing column"),
        (HEADER + "ORD-1,05/11/2026,Ikeja,Rice,2,1,500\n", "line 2"),
    ],
)
def test_broken_file_stops_with_a_clear_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str, message: str
) -> None:
    source = tmp_path / "raw.csv"
    source.write_text(content, encoding="utf-8")
    assert run(source, tmp_path) == 2
    assert message in capsys.readouterr().err


def test_input_file_is_never_overwritten(tmp_path: Path) -> None:
    source = tmp_path / "clean_sales.csv"
    source.write_text(HEADER, encoding="utf-8")
    assert run(source, tmp_path) == 2
    assert source.read_text(encoding="utf-8") == HEADER
