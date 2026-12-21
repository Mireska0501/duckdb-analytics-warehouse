"""End-to-end CLI tests (via cli.main, no subprocess needed)."""

import csv
import json

import pytest

from duckdb_analytics_warehouse import cli


def test_cli_load_csv(tmp_path, csv_path):
    db = tmp_path / "wh.duckdb"
    assert cli.main(["--db", str(db), "load", str(csv_path)]) == 0
    assert db.exists()


def test_cli_load_twice_is_idempotent(tmp_path, csv_path):
    db = tmp_path / "wh.duckdb"
    assert cli.main(["--db", str(db), "load", str(csv_path)]) == 0
    assert cli.main(["--db", str(db), "load", str(csv_path)]) == 0
    # query summary to confirm still 12 rows
    assert cli.main(["--db", str(db), "query", "summary"]) == 0


def test_cli_load_sqlite(tmp_path, sqlite_path):
    db = tmp_path / "wh.duckdb"
    assert cli.main(["--db", str(db), "load", str(sqlite_path)]) == 0
    assert cli.main(["--db", str(db), "query", "summary"]) == 0


def test_cli_load_missing_file_returns_2(tmp_path):
    assert cli.main(["--db", str(tmp_path / "wh.duckdb"),
                     "load", str(tmp_path / "nope.csv")]) == 2


def test_cli_load_unsupported_format_returns_2(tmp_path):
    bad = tmp_path / "data.txt"
    bad.write_text("hello")
    assert cli.main(["--db", str(tmp_path / "wh.duckdb"),
                     "load", str(bad)]) == 2


def test_cli_query_summary_json_output(tmp_path, csv_path, capsys):
    db = tmp_path / "wh.duckdb"
    cli.main(["--db", str(db), "load", str(csv_path)])
    capsys.readouterr()  # discard the load confirmation line
    assert cli.main(["--db", str(db), "query", "summary"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["total_books"] == 12
    assert out["categories"] == 5


def test_cli_query_each_name(tmp_path, csv_path):
    db = tmp_path / "wh.duckdb"
    cli.main(["--db", str(db), "load", str(csv_path)])
    for name in ("price_distribution", "rating_vs_price",
                 "stock_by_category", "top_categories_by_avg_price",
                 "summary"):
        assert cli.main(["--db", str(db), "query", name]) == 0


def test_cli_query_unknown_name_exits(tmp_path):
    with pytest.raises(SystemExit):
        cli.main(["--db", str(tmp_path / "wh.duckdb"),
                  "query", "not_a_query"])


def test_cli_export_csv(tmp_path, csv_path):
    db = tmp_path / "wh.duckdb"
    out = tmp_path / "stock.csv"
    cli.main(["--db", str(db), "load", str(csv_path)])
    assert cli.main(["--db", str(db), "export", "stock_by_category",
                     str(out)]) == 0
    with out.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 5
    assert rows[0]["category"] == "Fiction"


def test_cli_export_json(tmp_path, csv_path):
    db = tmp_path / "wh.duckdb"
    out = tmp_path / "rating.json"
    cli.main(["--db", str(db), "load", str(csv_path)])
    assert cli.main(["--db", str(db), "export", "rating_vs_price",
                     str(out)]) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert len(data) == 5
    assert data[-1]["rating"] == 5


def test_cli_export_bad_extension_returns_2(tmp_path, csv_path):
    db = tmp_path / "wh.duckdb"
    cli.main(["--db", str(db), "load", str(csv_path)])
    assert cli.main(["--db", str(db), "export", "summary",
                     str(tmp_path / "out.txt")]) == 2


def test_cli_full_pipeline_fresh_db(tmp_path, csv_path):
    """load -> query -> export, end to end on a fresh database file."""
    db = tmp_path / "wh.duckdb"
    out = tmp_path / "top.json"
    assert cli.main(["--db", str(db), "load", str(csv_path)]) == 0
    assert cli.main(["--db", str(db), "query", "top_categories_by_avg_price",
                     "--limit", "2"]) == 0
    assert cli.main(["--db", str(db), "export",
                     "top_categories_by_avg_price", str(out),
                     "--limit", "2"]) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert [r["category"] for r in data] == ["Technology", "Science"]
