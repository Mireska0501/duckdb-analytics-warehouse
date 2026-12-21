import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from duckdb_analytics_warehouse import warehouse  # noqa: E402

FIXTURES = Path(__file__).parent.parent / "fixtures"


@pytest.fixture()
def csv_path():
    return FIXTURES / "books.csv"


@pytest.fixture()
def sqlite_path():
    return FIXTURES / "books.sqlite"


@pytest.fixture()
def con(csv_path):
    """In-memory connection pre-loaded with the 12-book fixture."""
    c = warehouse.connect()
    warehouse.load_csv(c, csv_path)
    yield c
    c.close()


@pytest.fixture()
def empty_con():
    c = warehouse.connect()
    yield c
    c.close()
