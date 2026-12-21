"""Command-line interface for the DuckDB analytics warehouse.

Usage examples::

    python -m duckdb_analytics_warehouse.cli load fixtures/books.csv
    python -m duckdb_analytics_warehouse.cli query rating_vs_price
    python -m duckdb_analytics_warehouse.cli query summary --db warehouse.duckdb
    python -m duckdb_analytics_warehouse.cli export stock_by_category out.csv
    python -m duckdb_analytics_warehouse.cli export summary out.json --db warehouse.duckdb
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import export as export_mod
from . import queries
from . import warehouse

DEFAULT_DB = "warehouse.duckdb"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="duckdb-warehouse",
        description="DuckDB mini analytics warehouse over scraped book data.",
    )
    parser.add_argument("--db", default=DEFAULT_DB,
                        help=f"DuckDB file (default: {DEFAULT_DB})")
    sub = parser.add_subparsers(dest="command", required=True)

    p_load = sub.add_parser("load", help="Load books into the warehouse.")
    p_load.add_argument("source", help="CSV or SQLite (.db/.sqlite) file")
    p_load.add_argument("--table", default="books",
                        help="SQLite table name (default: books)")

    p_query = sub.add_parser("query", help="Run an analytical query.")
    p_query.add_argument("name", choices=sorted(queries.QUERIES),
                         help="Query to run")
    p_query.add_argument("--limit", type=int, default=5,
                         help="Limit for top_categories_by_avg_price "
                              "(default: 5)")

    p_export = sub.add_parser("export", help="Run a query and export it.")
    p_export.add_argument("name", choices=sorted(queries.QUERIES),
                          help="Query to run")
    p_export.add_argument("output", help="Output file (.csv or .json)")
    p_export.add_argument("--limit", type=int, default=5,
                          help="Limit for top_categories_by_avg_price "
                               "(default: 5)")
    return parser


def _run_query(con, name: str, limit: int):
    fn = queries.QUERIES[name]
    if name == "top_categories_by_avg_price":
        return fn(con, limit=limit)
    return fn(con)


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    source = Path(args.source) if getattr(args, "source", None) else None
    if args.command == "load" and source is not None and not source.is_file():
        print(f"error: file not found: {source}", file=sys.stderr)
        return 2

    con = warehouse.connect(args.db)
    try:
        if args.command == "load":
            suffix = source.suffix.lower()
            if suffix == ".csv":
                added = warehouse.load_csv(con, source)
            elif suffix in {".db", ".sqlite", ".sqlite3"}:
                added = warehouse.load_sqlite(con, source,
                                              table=args.table)
            else:
                print(f"error: unsupported source format: {suffix!r} "
                      "(use .csv or .db/.sqlite)", file=sys.stderr)
                return 2
            print(f"Loaded {added} new row(s) into {args.db} "
                  f"({warehouse.row_count(con)} total).")
            return 0

        result = _run_query(con, args.name, args.limit)
        if args.command == "query":
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0

        # export
        try:
            out = export_mod.export(result, args.output)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(f"Wrote {out}")
        return 0
    finally:
        con.close()


if __name__ == "__main__":
    raise SystemExit(main())
