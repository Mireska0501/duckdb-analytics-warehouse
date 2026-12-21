"""Load CSV / SQLite book data into DuckDB.

The canonical book record shape (same as the ETL pipeline output):

    title, price, rating (1-5), availability, url, category

Source prices are in GBP (books.toscrape.com quotes GBP). The warehouse
stores prices in **THB**: every load converts GBP -> THB at the fixed
mid-market rate below, rounded to 2 decimals. The rate is a constant,
not a live lookup — change GBP_TO_THB to refresh it.

Loading is idempotent: the ``books`` table has a UNIQUE constraint on
``url`` and loads use ``INSERT OR IGNORE`` / ``ON CONFLICT DO NOTHING``,
so re-running a load never duplicates rows.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Union

import duckdb

PathLike = Union[str, Path]

# Mid-market GBP -> THB rate, Dec 21, 2026 (sources: 43.66-43.77 across
# RateMorph / Finnhub / CalculatorCafe that day; 43.76 used here).
GBP_TO_THB = 43.76
GBP_TO_THB_AS_OF = "2026-12-21"


def gbp_to_thb(price_gbp: float) -> float:
    """Convert a GBP price to THB at the fixed warehouse rate."""
    return round(price_gbp * GBP_TO_THB, 2)


BOOKS_SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    title VARCHAR NOT NULL,
    price DOUBLE NOT NULL,  -- THB (converted from GBP on load)
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    availability VARCHAR NOT NULL,
    url VARCHAR NOT NULL UNIQUE,
    category VARCHAR NOT NULL
)
"""


def connect(db_path: PathLike = ":memory:") -> duckdb.DuckDBPyConnection:
    """Open a DuckDB connection and ensure the ``books`` table exists."""
    con = duckdb.connect(str(db_path))
    con.execute(BOOKS_SCHEMA)
    return con


def load_csv(con: duckdb.DuckDBPyConnection, csv_path: PathLike) -> int:
    """Load books from a CSV file. Returns the number of *new* rows added."""
    csv_path = Path(csv_path)
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    before = con.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    con.execute(
        """
        INSERT OR IGNORE INTO books
        SELECT title, ROUND(price * ?, 2), rating, availability, url, category
        FROM read_csv(?, header = true, columns = {
            'title': 'VARCHAR', 'price': 'DOUBLE', 'rating': 'INTEGER',
            'availability': 'VARCHAR', 'url': 'VARCHAR', 'category': 'VARCHAR'
        })
        """,
        [GBP_TO_THB, str(csv_path)],
    )
    after = con.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    return after - before


def load_sqlite(con: duckdb.DuckDBPyConnection, sqlite_path: PathLike,
                table: str = "books") -> int:
    """Load books from a SQLite database file. Returns new rows added.

    The SQLite table must have the same six columns as the CSV shape.
    Reads via Python's sqlite3 (no DuckDB sqlite extension needed), so
    this works fully offline with a stock DuckDB install.
    """
    sqlite_path = Path(sqlite_path)
    if not sqlite_path.is_file():
        raise FileNotFoundError(f"SQLite file not found: {sqlite_path}")
    src = sqlite3.connect(str(sqlite_path))
    try:
        rows = src.execute(
            f"SELECT title, price, rating, availability, url, category "
            f"FROM {table}"
        ).fetchall()
    finally:
        src.close()
    rows = [(t, gbp_to_thb(p), r, a, u, c) for (t, p, r, a, u, c) in rows]
    before = con.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    con.executemany(
        "INSERT OR IGNORE INTO books VALUES (?, ?, ?, ?, ?, ?)", rows
    )
    after = con.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    return after - before


def row_count(con: duckdb.DuckDBPyConnection) -> int:
    """Return the number of rows in ``books``."""
    return con.execute("SELECT COUNT(*) FROM books").fetchone()[0]
