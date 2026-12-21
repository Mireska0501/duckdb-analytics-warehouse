"""Tests for each analytical query against the known 12-book fixture.

Fixture totals (hand-computed):
- 12 books, prices sum to 271.60, avg 22.63, min 5.49, max 55.00
- Categories: Fiction 4, Technology 3, History 2, Science 2, Philosophy 1
- Price bands: under_10: 4, 10_to_20: 3, 20_to_50: 4, 50_plus: 1
"""

import pytest

from duckdb_analytics_warehouse import queries


def _by(rows, key):
    return {r[key]: r for r in rows}


def test_price_distribution_bands(con):
    dist = _by(queries.price_distribution(con), "price_band")
    assert dist["under_10"]["book_count"] == 4
    assert dist["10_to_20"]["book_count"] == 3
    assert dist["20_to_50"]["book_count"] == 4
    assert dist["50_plus"]["book_count"] == 1


def test_price_distribution_band_stats(con):
    dist = _by(queries.price_distribution(con), "price_band")
    assert dist["under_10"]["min_price"] == 5.49
    assert dist["under_10"]["max_price"] == 9.95
    assert dist["50_plus"]["avg_price"] == 55.00
    assert dist["50_plus"]["min_price"] == 55.00


def test_price_distribution_covers_all_books(con):
    total = sum(r["book_count"] for r in queries.price_distribution(con))
    assert total == 12


def test_rating_vs_price_counts(con):
    by_rating = _by(queries.rating_vs_price(con), "rating")
    assert by_rating[5]["book_count"] == 4
    assert by_rating[4]["book_count"] == 4
    assert by_rating[3]["book_count"] == 2
    assert by_rating[2]["book_count"] == 1
    assert by_rating[1]["book_count"] == 1


def test_rating_vs_price_averages(con):
    by_rating = _by(queries.rating_vs_price(con), "rating")
    assert by_rating[5]["avg_price"] == pytest.approx(30.99, abs=0.01)
    assert by_rating[4]["avg_price"] == pytest.approx(24.35, abs=0.01)
    assert by_rating[5]["min_price"] == 8.99
    assert by_rating[5]["max_price"] == 55.00
    assert by_rating[1]["avg_price"] == 7.25


def test_rating_vs_price_ordered(con):
    ratings = [r["rating"] for r in queries.rating_vs_price(con)]
    assert ratings == sorted(ratings) == [1, 2, 3, 4, 5]


def test_stock_by_category_totals(con):
    by_cat = _by(queries.stock_by_category(con), "category")
    assert by_cat["Fiction"]["total"] == 4
    assert by_cat["Technology"]["total"] == 3
    assert by_cat["History"]["total"] == 2
    assert by_cat["Science"]["total"] == 2
    assert by_cat["Philosophy"]["total"] == 1


def test_stock_by_category_in_out(con):
    by_cat = _by(queries.stock_by_category(con), "category")
    assert by_cat["Fiction"]["in_stock"] == 3
    assert by_cat["Fiction"]["out_of_stock"] == 1
    assert by_cat["Technology"]["in_stock"] == 3
    assert by_cat["Technology"]["out_of_stock"] == 0
    assert by_cat["History"]["in_stock"] == 1
    assert by_cat["History"]["out_of_stock"] == 1


def test_top_categories_by_avg_price_order(con):
    top = queries.top_categories_by_avg_price(con)
    assert top[0]["category"] == "Technology"
    assert top[0]["avg_price"] == pytest.approx(38.31, abs=0.01)
    assert top[1]["category"] == "Science"
    assert top[1]["avg_price"] == 35.00
    assert top[-1]["category"] == "Philosophy"


def test_top_categories_limit(con):
    top = queries.top_categories_by_avg_price(con, limit=2)
    assert len(top) == 2
    assert [r["category"] for r in top] == ["Technology", "Science"]


def test_summary_totals(con):
    s = queries.summary(con)
    assert s["total_books"] == 12
    assert s["categories"] == 5
    assert s["min_price"] == 5.49
    assert s["max_price"] == 55.00
    assert s["avg_price"] == pytest.approx(22.63, abs=0.01)


def test_queries_on_empty_db(empty_con):
    assert queries.price_distribution(empty_con) == []
    assert queries.rating_vs_price(empty_con) == []
    assert queries.stock_by_category(empty_con) == []
    assert queries.top_categories_by_avg_price(empty_con) == []
    s = queries.summary(empty_con)
    assert s["total_books"] == 0
    assert s["categories"] == 0


def test_queries_registry_has_all_names():
    assert set(queries.QUERIES) == {
        "price_distribution", "rating_vs_price", "stock_by_category",
        "top_categories_by_avg_price", "summary",
    }
