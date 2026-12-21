"""Analytical SQL queries over the ``books`` table.

Each function takes an open DuckDB connection and returns a list of
dicts (one per result row), so callers never have to know DuckDB's
cursor API. All queries are pure reads.
"""

from __future__ import annotations

from typing import Any

import duckdb


def _fetch_dicts(con: duckdb.DuckDBPyConnection, sql: str,
                 params: list | None = None) -> list[dict[str, Any]]:
    cur = con.execute(sql, params or [])
    columns = [d[0] for d in cur.description]
    return [dict(zip(columns, row)) for row in cur.fetchall()]


def price_distribution(con: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    """Book counts and price stats per price band.

    Bands (THB): under ฿500, ฿500–฿1000, ฿1000–฿2000, ฿2000+.
    """
    return _fetch_dicts(con, """
        SELECT
            CASE
                WHEN price < 500 THEN 'under_500'
                WHEN price < 1000 THEN '500_to_1000'
                WHEN price < 2000 THEN '1000_to_2000'
                ELSE '2000_plus'
            END AS price_band,
            COUNT(*) AS book_count,
            ROUND(MIN(price), 2) AS min_price,
            ROUND(MAX(price), 2) AS max_price,
            ROUND(AVG(price), 2) AS avg_price
        FROM books
        GROUP BY price_band
        ORDER BY MIN(price)
    """)


def rating_vs_price(con: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    """Average / min / max price and book count per star rating (1-5)."""
    return _fetch_dicts(con, """
        SELECT
            rating,
            COUNT(*) AS book_count,
            ROUND(AVG(price), 2) AS avg_price,
            ROUND(MIN(price), 2) AS min_price,
            ROUND(MAX(price), 2) AS max_price
        FROM books
        GROUP BY rating
        ORDER BY rating
    """)


def stock_by_category(con: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    """In-stock vs out-of-stock counts per category."""
    return _fetch_dicts(con, """
        SELECT
            category,
            COUNT(*) AS total,
            SUM(CASE WHEN availability = 'In stock' THEN 1 ELSE 0 END)
                AS in_stock,
            SUM(CASE WHEN availability != 'In stock' THEN 1 ELSE 0 END)
                AS out_of_stock
        FROM books
        GROUP BY category
        ORDER BY total DESC, category
    """)


def top_categories_by_avg_price(
    con: duckdb.DuckDBPyConnection, limit: int = 5
) -> list[dict[str, Any]]:
    """Categories ranked by average price (highest first)."""
    return _fetch_dicts(con, """
        SELECT
            category,
            COUNT(*) AS book_count,
            ROUND(AVG(price), 2) AS avg_price
        FROM books
        GROUP BY category
        ORDER BY avg_price DESC, category
        LIMIT ?
    """, [limit])


def summary(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """One-row warehouse summary: totals and overall price stats."""
    rows = _fetch_dicts(con, """
        SELECT
            COUNT(*) AS total_books,
            COUNT(DISTINCT category) AS categories,
            ROUND(MIN(price), 2) AS min_price,
            ROUND(MAX(price), 2) AS max_price,
            ROUND(AVG(price), 2) AS avg_price
        FROM books
    """)
    return rows[0] if rows else {
        "total_books": 0, "categories": 0,
        "min_price": None, "max_price": None, "avg_price": None,
    }


QUERIES = {
    "price_distribution": price_distribution,
    "rating_vs_price": rating_vs_price,
    "stock_by_category": stock_by_category,
    "top_categories_by_avg_price": top_categories_by_avg_price,
    "summary": summary,
}
