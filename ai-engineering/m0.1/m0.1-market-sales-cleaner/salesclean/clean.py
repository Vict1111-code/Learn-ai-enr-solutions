"""Pure cleaning functions for market sales records.

Nothing in this module reads or writes files. Each function takes values and
returns new values, so every rule can be tested on its own.
"""

import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from string import capwords
from typing import Any

DATE_FORMAT = "%d/%m/%Y"
INPUT_COLUMNS = ("order_id", "date", "branch", "product", "qty", "price")

RawRow = Mapping[str, str]

# Plain digits, or digits with commas in the thousands positions.
_NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
_CURRENCY = r"(?:₦|#|\$|£|€|NGN|naira|N)"
_PRICE_RE = re.compile(
    rf"{_CURRENCY}?\s*({_NUMBER})\s*{_CURRENCY}?", re.IGNORECASE
)
_QTY_RE = re.compile(rf"[+-]?{_NUMBER}")


@dataclass(frozen=True)
class CleanRow:
    """One trusted order line. None means "unknown", never zero."""

    order_id: str
    date: date
    branch: str
    product: str
    qty: Decimal | None
    price: Decimal | None
    total: Decimal | None
    is_return: bool


@dataclass(frozen=True)
class CleanResult:
    clean: list[CleanRow]
    rejected: list[dict[str, str]]
    report: dict[str, Any]


def parse_date(raw: str) -> date | None:
    """Parse a DD/MM/YYYY date. Any other format returns None."""
    try:
        return datetime.strptime(raw.strip(), DATE_FORMAT).date()
    except ValueError:
        return None


def parse_price(raw: str) -> Decimal | None:
    """Turn '₦1,500.00' into Decimal('1500.00').

    The whole string must be a price: 'about 500' returns None, not 500.
    """
    match = _PRICE_RE.fullmatch(raw.strip())
    return Decimal(match.group(1).replace(",", "")) if match else None


def parse_quantity(raw: str) -> Decimal | None:
    """Parse a quantity, keeping the minus sign that marks a return."""
    text = raw.strip()
    return Decimal(text.replace(",", "")) if _QTY_RE.fullmatch(text) else None


def normalise_name(raw: str) -> str:
    """'  iKEJA   main ' -> 'Ikeja Main'."""
    return capwords(raw)


def line_total(qty: Decimal | None, price: Decimal | None) -> Decimal | None:
    """qty * price to two decimals, or None if either is unknown."""
    if qty is None or price is None:
        return None
    return (qty * price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def date_problem(raw: str) -> str:
    """Explain why a date was rejected, in words the owner can act on."""
    text = raw.strip()
    if not text:
        return "missing date"
    return f"date '{text}' is not a valid DD/MM/YYYY date"


def split_by_date(
    rows: Iterable[RawRow],
) -> tuple[list[RawRow], list[dict[str, str]]]:
    """Separate rows with a valid date from rejected rows with a reason."""
    valid: list[RawRow] = []
    rejected: list[dict[str, str]] = []
    for row in rows:
        if parse_date(row["date"]) is None:
            rejected.append({**row, "reason": date_problem(row["date"])})
        else:
            valid.append(row)
    return valid, rejected


def clean_row(row: RawRow) -> CleanRow:
    """Clean one row. The date must already have been checked."""
    parsed_date = parse_date(row["date"])
    if parsed_date is None:
        raise ValueError(date_problem(row["date"]))
    qty = parse_quantity(row["qty"])
    price = parse_price(row["price"])
    return CleanRow(
        order_id=row["order_id"].strip().upper(),
        date=parsed_date,
        branch=normalise_name(row["branch"]),
        product=normalise_name(row["product"]),
        qty=qty,
        price=price,
        total=line_total(qty, price),
        is_return=qty is not None and qty < 0,
    )


def remove_duplicates(
    rows: Iterable[CleanRow],
) -> tuple[list[CleanRow], list[CleanRow]]:
    """Return (kept, removed), keeping the first copy of each order line.

    A duplicate has the same order_id AND the same cleaned values. Rows with
    no order_id are always kept, because nothing proves they are copies.
    """
    seen: set[CleanRow] = set()
    kept: list[CleanRow] = []
    removed: list[CleanRow] = []
    for row in rows:
        if row.order_id and row in seen:
            removed.append(row)
        else:
            seen.add(row)
            kept.append(row)
    return kept, removed


def repeated_order_ids(rows: Iterable[CleanRow]) -> list[str]:
    """order_ids that appear on more than one row."""
    counts = Counter(row.order_id for row in rows if row.order_id)
    return sorted(order_id for order_id, n in counts.items() if n > 1)


def raw_revenue(rows: Iterable[RawRow]) -> Decimal:
    """Revenue of every row whose qty and price are readable."""
    totals = (
        line_total(parse_quantity(r["qty"]), parse_price(r["price"])) for r in rows
    )
    return sum((t for t in totals if t is not None), Decimal(0))


def clean_revenue(rows: Iterable[CleanRow]) -> Decimal:
    """Net revenue: returns subtract, rows without a total add nothing."""
    return sum((r.total for r in rows if r.total is not None), Decimal(0))


def build_report(
    raw: Sequence[RawRow],
    clean: Sequence[CleanRow],
    removed: Sequence[CleanRow],
    rejected: Sequence[RawRow],
) -> dict[str, Any]:
    """Count every change and reconcile revenue before and after."""
    before = raw_revenue(raw)
    after = clean_revenue(clean)
    from_duplicates = clean_revenue(removed)
    from_rejected = raw_revenue(rejected)
    difference = before - after
    no_price = sum(r.price is None for r in clean)

    return {
        "rows_in": len(raw),
        "rows_out": len(clean),
        "duplicates_removed": len(removed),
        "dates_rejected": len(rejected),
        "prices_unparseable": no_price,
        "quantities_unparseable": sum(r.qty is None for r in clean),
        "returns": sum(r.is_return for r in clean),
        "total_revenue_before": float(before),
        "total_revenue_after": float(after),
        "revenue_difference": float(difference),
        "difference_explained": {
            "duplicates_removed": float(from_duplicates),
            "dates_rejected": float(from_rejected),
            "unexplained": float(difference - from_duplicates - from_rejected),
            "summary": (
                f"Before minus after is {difference:,.2f}: "
                f"{from_duplicates:,.2f} from {len(removed)} duplicate line(s) "
                f"and {from_rejected:,.2f} from {len(rejected)} row(s) with a "
                f"rejected date. {no_price} kept row(s) have no usable price "
                "and add nothing to either total, so true revenue may differ."
            ),
        },
        "duplicate_order_ids": sorted({r.order_id for r in removed}),
        "order_ids_to_review": repeated_order_ids(clean),
    }


def clean_sales(rows: Sequence[RawRow]) -> CleanResult:
    """Run every step: reject bad dates, clean, de-duplicate, report."""
    valid, rejected = split_by_date(rows)
    clean, removed = remove_duplicates(clean_row(row) for row in valid)
    return CleanResult(
        clean=clean,
        rejected=rejected,
        report=build_report(rows, clean, removed, rejected),
    )
