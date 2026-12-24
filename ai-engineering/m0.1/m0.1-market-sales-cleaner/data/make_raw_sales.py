"""Generate data/raw_sales.csv: synthetic, messy on purpose, reproducible.

Usage: python data/make_raw_sales.py [output.csv]
"""

import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

SEED = 42
UNIQUE_ORDERS = 570
DUPLICATES = 40
BAD_DATE_ROWS = 14
BAD_PRICE_ROWS = 18
RETURN_ROWS = 25

COLUMNS = ["order_id", "date", "branch", "product", "qty", "price"]
FIRST_DAY = date(2026, 9, 1)
DAYS = 91  # September to November 2026

BRANCHES = ["Ikeja", "Yaba", "Wuse Market", "Otukpo Main"]
PRODUCTS = {  # typical unit price in naira
    "Rice 5kg": 9500,
    "Palm Oil 1l": 2200,
    "Garri 2kg": 1800,
    "Beans 2kg": 3400,
    "Tomato Paste": 450,
    "Indomie Carton": 8700,
}
BAD_DATES = ["", "31/02/2026", "2026-10-14", "10/25/2026", "yesterday", "12 Oct"]
BAD_PRICES = ["", "", "N/A", "ask oga", "-"]


def messy_name(rng: random.Random, name: str) -> str:
    """Mixed case and stray spaces, as typed on a phone."""
    text = rng.choice([name, name, name.upper(), name.lower(), name.swapcase()])
    return rng.choice(["", "", " ", "  "]) + text + rng.choice(["", "", " ", "   "])


def messy_price(rng: random.Random, price: int) -> str:
    return rng.choice(
        [
            f"{price}",
            f"{price:,}",
            f"₦{price:,}",
            f"₦ {price:,}.00",
            f"NGN {price}",
            f"N{price:,}",
        ]
    )


def make_rows(seed: int = SEED) -> list[dict[str, str]]:
    rng = random.Random(seed)
    rows: list[dict[str, str]] = []
    for number in range(1, UNIQUE_ORDERS + 1):
        product = rng.choice(list(PRODUCTS))
        price = PRODUCTS[product] + rng.choice([-50, 0, 0, 0, 50, 100])
        day = FIRST_DAY + timedelta(days=rng.randrange(DAYS))
        rows.append(
            {
                "order_id": f"ORD-{number:04d}",
                "date": day.strftime("%d/%m/%Y"),
                "branch": messy_name(rng, rng.choice(BRANCHES)),
                "product": messy_name(rng, product),
                "qty": str(rng.randint(1, 12)),
                "price": messy_price(rng, price),
            }
        )

    # The groups are sampled separately, so one row can have several problems.
    for row in rng.sample(rows, BAD_DATE_ROWS):
        row["date"] = rng.choice(BAD_DATES)
    for row in rng.sample(rows, BAD_PRICE_ROWS):
        row["price"] = rng.choice(BAD_PRICES)
    for row in rng.sample(rows, RETURN_ROWS):
        row["qty"] = str(-rng.randint(1, 3))

    # Copies: half identical, half with the names typed differently.
    copies = [dict(row) for row in rng.sample(rows, DUPLICATES)]
    for copy in copies[: DUPLICATES // 2]:
        copy["branch"] = messy_name(rng, copy["branch"].strip())
        copy["product"] = messy_name(rng, copy["product"].strip())
    rows.extend(copies)
    rng.shuffle(rows)
    return rows


def main() -> None:
    default = Path(__file__).with_name("raw_sales.csv")
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    rows = make_rows()
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {path}")


if __name__ == "__main__":
    main()
