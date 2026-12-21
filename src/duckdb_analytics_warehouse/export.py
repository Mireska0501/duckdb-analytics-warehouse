"""Export query results to CSV or JSON."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Union

PathLike = Union[str, Path]


def _as_rows(result: Any) -> list[dict[str, Any]]:
    if isinstance(result, dict):
        return [result]
    return list(result)


def export_csv(result: Any, path: PathLike) -> Path:
    """Write query results to ``path`` as CSV. Returns the path."""
    path = Path(path)
    rows = _as_rows(result)
    if not rows:
        path.write_text("", encoding="utf-8")
        return path
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return path


def export_json(result: Any, path: PathLike) -> Path:
    """Write query results to ``path`` as JSON. Returns the path."""
    path = Path(path)
    rows = _as_rows(result)
    path.write_text(json.dumps(rows, indent=2, ensure_ascii=False),
                    encoding="utf-8")
    return path


def export(result: Any, path: PathLike) -> Path:
    """Export to CSV or JSON based on the file extension (``.csv``/``.json``)."""
    path = Path(path)
    if path.suffix.lower() == ".csv":
        return export_csv(result, path)
    if path.suffix.lower() == ".json":
        return export_json(result, path)
    raise ValueError(f"Unsupported export format: {path.suffix!r} "
                     "(use .csv or .json)")
