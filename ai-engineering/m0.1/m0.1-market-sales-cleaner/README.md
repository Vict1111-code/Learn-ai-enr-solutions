# Market Sales Cleaner

`salesclean` turns a messy sales export into a table the owner can trust, plus a report of exactly what it changed.

## Run it

You need Python 3.10 or newer. The tool itself has no other dependencies. Run these from this folder:

```bash
python -m salesclean data/raw_sales.csv --out out/clean_sales.csv --report out/report.json
```

| Output | Contents |
| --- | --- |
| `out/clean_sales.csv` | `order_id, date, branch, product, qty, price, total, is_return` |
| `out/rejected.csv` | Rows with an unusable date, as originally typed, plus a `reason` |
| `out/report.json` | Counts of every change, and revenue before and after |

`rejected.csv` is written next to `--out`. Use `--rejected PATH` to put it elsewhere.

## Run the tests

```bash
python -m pip install pytest
python -m pytest
```

## Sample data

`data/raw_sales.csv` is synthetic: 610 rows, created with a fixed seed. To recreate the same file:

```bash
python data/make_raw_sales.py
```

## What it does

1. Reads dates as DD/MM/YYYY only. Any other date goes to `rejected.csv`. Clean dates are written as YYYY-MM-DD.
2. Turns prices like `₦1,500.00` into `1500.00`. Text that is not clearly a price becomes blank.
3. Trims branch and product names and gives them one style: `" wUSE  market "` becomes `Wuse Market`.
4. Removes repeated order lines, keeping the first.
5. Keeps negative quantities as returns, with `is_return` set to `True`.

## Reading the report

- `rows_in = rows_out + duplicates_removed + dates_rejected`, always. A test checks this.
- `prices_unparseable`, `quantities_unparseable` and `returns` count rows in `clean_sales.csv`.
- `total_revenue_before` adds up every raw row with a readable price and quantity, including copies and rows with bad dates.
- `total_revenue_after` is the sum of `total` in `clean_sales.csv`. Returns subtract from it.
- `difference_explained` splits the gap between duplicates and rejected dates. `unexplained` should be 0.
- `order_ids_to_review` lists ids used on several rows with different values. The tool keeps them all.

## Limits

- All prices are assumed to be in one currency. Symbols are removed, not converted.
- Spelling mistakes are not merged: `Ikeja` and `Ikja` stay separate branches.
- A price with a comma must be quoted in the CSV (`"1,500"`). If not, the tool stops and names the line.

See [DECISIONS.md](DECISIONS.md) for the reasoning.
