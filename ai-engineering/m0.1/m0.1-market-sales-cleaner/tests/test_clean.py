"""Tests for the pure cleaning rules."""

from datetime import date
from decimal import Decimal

import pytest

from salesclean.clean import (
    clean_sales,
    normalise_name,
    parse_date,
    parse_price,
    parse_quantity,
)


def make_row(**changes: str) -> dict[str, str]:
    row = {
        "order_id": "ORD-1",
        "date": "05/11/2026",
        "branch": "Ikeja",
        "product": "Rice 5kg",
        "qty": "2",
        "price": "1000",
    }
    return {**row, **changes}


def assert_counts_add_up(report: dict) -> None:
    assert report["rows_in"] == (
        report["rows_out"] + report["duplicates_removed"] + report["dates_rejected"]
    )


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("₦1,500.00", "1500.00"),
        ("NGN 2500", "2500"),
        ("N9,500", "9500"),
        ("$12.50", "12.50"),
        (" 450 ", "450"),
        ("1,250,000", "1250000"),
    ],
)
def test_price_with_currency_symbol_and_commas(raw: str, expected: str) -> None:
    assert parse_price(raw) == Decimal(expected)


@pytest.mark.parametrize("raw", ["", "  ", "N/A", "-", "about 500", "1,50", "-500"])
def test_unreadable_price_is_none_not_a_guess(raw: str) -> None:
    assert parse_price(raw) is None


def test_date_is_read_day_first() -> None:
    assert parse_date("05/11/2026") == date(2026, 11, 5)


@pytest.mark.parametrize("raw", ["", "31/02/2026", "2026-11-05", "10/25/2026"])
def test_date_in_any_other_format_is_none(raw: str) -> None:
    assert parse_date(raw) is None


def test_quantity_keeps_its_sign() -> None:
    assert parse_quantity(" -3 ") == Decimal(-3)
    assert parse_quantity("two") is None


def test_names_lose_padding_and_mixed_case() -> None:
    assert normalise_name("  wUSE   market ") == "Wuse Market"


def test_duplicate_order_line_is_removed_once() -> None:
    result = clean_sales([make_row(), make_row(branch=" IKEJA ", price="₦1,000")])
    assert len(result.clean) == 1
    assert result.report["duplicates_removed"] == 1
    assert result.report["duplicate_order_ids"] == ["ORD-1"]


def test_same_order_id_with_different_values_is_kept_and_flagged() -> None:
    result = clean_sales([make_row(qty="2"), make_row(qty="5")])
    assert len(result.clean) == 2
    assert result.report["duplicates_removed"] == 0
    assert result.report["order_ids_to_review"] == ["ORD-1"]


def test_rows_without_order_id_are_never_treated_as_duplicates() -> None:
    result = clean_sales([make_row(order_id=""), make_row(order_id="")])
    assert len(result.clean) == 2


def test_return_is_kept_and_reduces_revenue() -> None:
    result = clean_sales([make_row(), make_row(order_id="ORD-2", qty="-1")])
    assert [row.is_return for row in result.clean] == [False, True]
    assert result.clean[1].total == Decimal(-1000)
    assert result.report["returns"] == 1
    assert result.report["total_revenue_after"] == 1000


def test_missing_price_is_kept_blank_and_counted() -> None:
    result = clean_sales([make_row(price="")])
    assert result.clean[0].price is None
    assert result.clean[0].total is None
    assert result.report["prices_unparseable"] == 1


def test_only_bad_rows_are_all_rejected_with_a_reason() -> None:
    result = clean_sales([make_row(date=""), make_row(date="yesterday")])
    assert result.clean == []
    assert result.rejected[0]["reason"] == "missing date"
    assert "yesterday" in result.rejected[1]["reason"]
    assert_counts_add_up(result.report)


def test_report_counts_and_revenue_add_up() -> None:
    rows = [
        make_row(),  # kept, 2000
        make_row(),  # duplicate, 2000
        make_row(order_id="ORD-2", date="bad", qty="3"),  # rejected, 3000
        make_row(order_id="ORD-3", qty="-1"),  # return, -1000
        make_row(order_id="ORD-4", price=""),  # no price
    ]
    report = clean_sales(rows).report
    assert_counts_add_up(report)
    assert (report["rows_in"], report["rows_out"]) == (5, 3)
    assert report["total_revenue_before"] == 6000
    assert report["total_revenue_after"] == 1000
    explained = report["difference_explained"]
    assert explained["duplicates_removed"] == 2000
    assert explained["dates_rejected"] == 3000
    assert explained["unexplained"] == 0
