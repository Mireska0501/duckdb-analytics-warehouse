"""Tests for loading CSV / SQLite into DuckDB and idempotent reload."""

import pytest

from duckdb_analytics_warehouse import warehouse


def test_load_csv_returns_row_count(csv_path, empty_con):
    assert warehouse.load_csv(empty_con, csv_path) == 12


def test_load_csv_row_count(csv_path, empty_con):
    warehouse.load_csv(empty_con, csv_path)
    assert warehouse.row_count(empty_con) == 12


def test_load_csv_missing_file_raises(empty_con, tmp_path):
    with pytest.raises(FileNotFoundError):
        warehouse.load_csv(empty_con, tmp_path / "nope.csv")


def test_load_sqlite_returns_row_count(sqlite_path, empty_con):
    assert warehouse.load_sqlite(empty_con, sqlite_path) == 12


def test_load_sqlite_row_count(sqlite_path, empty_con):
    warehouse.load_sqlite(empty_con, sqlite_path)
    assert warehouse.row_count(empty_con) == 12


def test_load_sqlite_missing_file_raises(empty_con, tmp_path):
    with pytest.raises(FileNotFoundError):
        warehouse.load_sqlite(empty_con, tmp_path / "nope.sqlite")


def test_load_csv_then_sqlite_same_books_no_duplicates(csv_path, sqlite_path,
                                                       empty_con):
    warehouse.load_csv(empty_con, csv_path)
    added = warehouse.load_sqlite(empty_con, sqlite_path)
    assert added == 0
    assert warehouse.row_count(empty_con) == 12


def test_idempotent_reload_csv(csv_path, con):
    assert warehouse.row_count(con) == 12
    added = warehouse.load_csv(con, csv_path)
    assert added == 0
    assert warehouse.row_count(con) == 12


def test_idempotent_reload_sqlite(sqlite_path, empty_con):
    warehouse.load_sqlite(empty_con, sqlite_path)
    added = warehouse.load_sqlite(empty_con, sqlite_path)
    assert added == 0
    assert warehouse.row_count(empty_con) == 12


def test_idempotent_reload_twice_csv(csv_path, con):
    for _ in range(2):
        assert warehouse.load_csv(con, csv_path) == 0
    assert warehouse.row_count(con) == 12


def test_partial_reload_adds_only_new_rows(csv_path, empty_con, tmp_path):
    warehouse.load_csv(empty_con, csv_path)
    extra = tmp_path / "extra.csv"
    extra.write_text(
        "title,price,rating,availability,url,category\n"
        "The Clockwork Garden,8.99,5,In stock,"
        "https://example.com/books/clockwork-garden,Fiction\n"
        "A Brand New Book,11.00,4,In stock,"
        "https://example.com/books/brand-new,History\n"
    )
    assert warehouse.load_csv(empty_con, extra) == 1
    assert warehouse.row_count(empty_con) == 13


def test_connect_creates_books_table(empty_con):
    tables = [r[0] for r in empty_con.execute(
        "SELECT table_name FROM information_schema.tables").fetchall()]
    assert "books" in tables


def test_loaded_row_content(con):
    row = con.execute(
        "SELECT title, price, rating, availability, category FROM books "
        "WHERE url = 'https://example.com/books/quantum-baking'"
    ).fetchone()
    assert row == ("Quantum Baking", 2406.80, 5, "In stock", "Science")


def test_rating_constraint_rejects_out_of_range(empty_con, tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text(
        "title,price,rating,availability,url,category\n"
        "Bad Rating,10.00,9,In stock,https://example.com/books/bad,Science\n"
    )
    with pytest.raises(Exception):
        warehouse.load_csv(empty_con, bad)
