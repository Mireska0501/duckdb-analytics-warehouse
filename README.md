# duckdb-analytics-warehouse

A small DuckDB-based analytics warehouse over scraped book data. Load a
CSV or SQLite export (same shape as the ETL pipeline output), run a handful
of analytical SQL queries, and export the results to CSV or JSON — all
offline, no services, no credentials.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Load the invented-books fixture (12 books, fully offline)
python -m duckdb_analytics_warehouse.cli --db warehouse.duckdb load fixtures/books.csv

# Run a query (JSON to stdout)
python -m duckdb_analytics_warehouse.cli --db warehouse.duckdb query rating_vs_price
python -m duckdb_analytics_warehouse.cli --db warehouse.duckdb query summary

# Export a query result
python -m duckdb_analytics_warehouse.cli --db warehouse.duckdb export stock_by_category out.csv
python -m duckdb_analytics_warehouse.cli --db warehouse.duckdb export top_categories_by_avg_price out.json --limit 3
```

Or use it as a library:

```python
from duckdb_analytics_warehouse import warehouse, queries, export

con = warehouse.connect("warehouse.duckdb")
warehouse.load_csv(con, "fixtures/books.csv")   # or load_sqlite(con, "fixtures/books.sqlite")
print(queries.summary(con))
export.export(queries.rating_vs_price(con), "rating_vs_price.csv")
```

## Data shape

Every source must have these six columns (same as the ETL pipeline output):

| column | type | notes |
|---|---|---|
| `title` | text | book title |
| `price` | number | in **THB** — source prices are GBP, converted on load (see Currency) |
| `rating` | integer 1–5 | star rating |
| `availability` | text | e.g. `In stock` / `Out of stock` |
| `url` | text | unique per book — used for dedup |
| `category` | text | e.g. Fiction, Technology |

## Queries

| query | what it answers |
|---|---|
| `price_distribution` | book counts + min/max/avg price per price band (under ฿500, ฿500–฿1000, ฿1000–฿2000, ฿2000+) |
| `rating_vs_price` | avg/min/max price and count per star rating |
| `stock_by_category` | in-stock vs out-of-stock counts per category |
| `top_categories_by_avg_price` | categories ranked by average price (`--limit N`, default 5) |
| `summary` | total books, category count, overall min/max/avg price |

## Currency — prices are stored in THB

books.toscrape.com quotes prices in GBP, but the warehouse stores prices
in **Thai Baht (THB)**. Every load converts GBP → THB at a fixed rate of
**1 GBP = 43.76 THB** (mid-market rate, Dec 21, 2026), rounded to 2
decimals — see `GBP_TO_THB` in `warehouse.py`. Fixture totals in THB:
12 books, sum ฿11,885.20, avg ฿990.43, min ฿240.24, max ฿2,406.80;
Technology has the highest average price (฿1,676.44).

## Reloads are idempotent

`url` is the unique key. Re-running `load` on the same file adds 0 new
rows — reloads never duplicate data. Loading a file that mixes already-seen
and new books adds only the new ones.

## Tests

```bash
python -m pytest -q
```

47 tests covering CSV/SQLite loading, every query against a hand-computed
12-book fixture, CSV/JSON export round-trips, CLI end-to-end, and idempotent
reloads.

## Honest limits

- **Single file, single machine.** DuckDB here is an embedded file database;
  there is no server, no concurrency story, and no multi-user access. Two
  processes writing the same `.duckdb` file will conflict.
- **Invented fixture data.** `fixtures/books.csv` / `fixtures/books.sqlite`
  contain 12 made-up books with `example.com` URLs. They exist so the repo
  runs fully offline; they are not real scraped data and say nothing about
  any real bookstore.
- **No live scraping.** This repo consumes ETL output (CSV/SQLite). It does
  not scrape anything itself and has no network code.
- **Fixed exchange rate, not live.** The GBP → THB rate (43.76,
  Dec 21, 2026) is a constant in `warehouse.py`; it does not track
  the market. To refresh it, change `GBP_TO_THB` and re-run the tests
  (expected THB totals in the tests are hand-computed from that rate).
- **Hard-coded price bands and stock wording.** Price bands
  (under ฿500 / ฿500–฿1000 / ฿1000–฿2000 / ฿2000+) are fixed in SQL, and
  `stock_by_category` treats exactly the string `In stock` as in stock —
  any other wording (`Available`, `in stock`, …) counts as out of stock.
- **No schema migration.** The `books` table is created once with
  `CREATE TABLE IF NOT EXISTS`; if the schema ever changes, old
  `.duckdb` files must be deleted and rebuilt from source.
- **Ratings are trusted, not validated beyond 1–5.** A row with a rating
  outside 1–5 is rejected by a CHECK constraint, but nothing validates
  prices, categories, or URLs beyond their types.
- **CSV parsing is DuckDB's `read_csv` with an explicit schema** — a
  malformed file fails the whole load rather than skipping bad rows.
- **Exports are snapshots.** CSV/JSON output is a point-in-time dump; it
  does not update when the warehouse changes.

## License

MIT — see [LICENSE](LICENSE). Copyright 2026 Ye Khaung.
