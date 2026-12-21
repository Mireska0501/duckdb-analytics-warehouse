"""Tests for CSV / JSON export round-trips."""

import csv
import json

import pytest

from duckdb_analytics_warehouse import export, queries


def test_export_csv_round_trip(con, tmp_path):
    out = tmp_path / "rating.csv"
    export.export_csv(queries.rating_vs_price(con), out)
    with out.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 5
    assert rows[0]["rating"] == "1"
    assert rows[4]["rating"] == "5"
    assert rows[4]["book_count"] == "4"
    assert rows[4]["avg_price"] == "1356.23"


def test_export_json_round_trip(con, tmp_path):
    out = tmp_path / "stock.json"
    export.export_json(queries.stock_by_category(con), out)
    data = json.loads(out.read_text(encoding="utf-8"))
    assert isinstance(data, list)
    assert len(data) == 5
    fiction = next(r for r in data if r["category"] == "Fiction")
    assert fiction["total"] == 4
    assert fiction["in_stock"] == 3


def test_export_dispatch_csv(con, tmp_path):
    out = tmp_path / "dist.csv"
    export.export(queries.price_distribution(con), out)
    assert out.exists()
    assert out.read_text(encoding="utf-8").startswith("price_band,")


def test_export_dispatch_json(con, tmp_path):
    out = tmp_path / "summary.json"
    export.export(queries.summary(con), out)
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data[0]["total_books"] == 12


def test_export_single_dict_as_one_row(con, tmp_path):
    out = tmp_path / "summary.csv"
    export.export_csv(queries.summary(con), out)
    with out.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1
    assert rows[0]["total_books"] == "12"


def test_export_unsupported_format_raises(con, tmp_path):
    with pytest.raises(ValueError, match="Unsupported export format"):
        export.export(queries.summary(con), tmp_path / "out.txt")


def test_export_empty_result_csv(tmp_path):
    out = tmp_path / "empty.csv"
    export.export_csv([], out)
    assert out.read_text(encoding="utf-8") == ""


def test_export_empty_result_json(tmp_path):
    out = tmp_path / "empty.json"
    export.export_json([], out)
    assert json.loads(out.read_text(encoding="utf-8")) == []
