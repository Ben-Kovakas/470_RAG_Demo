"""Load searchable menu text from a CSV with stable IDs."""

import csv
from pathlib import Path

from .models import Document

ID_COLUMNS = ("id", "item_id")
NAME_COLUMNS = ("name", "item_name")


def load_menu(path: Path) -> list[Document]:
    documents = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, strict=True)
        headers = rows.fieldnames or []
        if len(headers) != len(set(headers)):
            raise ValueError("Menu CSV column names must be unique.")
        id_columns = [column for column in ID_COLUMNS if column in headers]
        name_columns = [column for column in NAME_COLUMNS if column in headers]
        if len(id_columns) != 1 or len(name_columns) != 1:
            raise ValueError("Menu CSV needs one ID column (id or item_id) and one name column (name or item_name).")
        id_column, name_column = id_columns[0], name_columns[0]

        for row in rows:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Wrong number of columns on CSV line {rows.line_num}.")
            item_id = row[id_column].strip()
            name = row[name_column].strip()
            if not item_id or not name:
                raise ValueError(f"Missing ID or name on CSV line {rows.line_num}.")
            if item_id in seen:
                raise ValueError(f"Duplicate ID {item_id!r} on CSV line {rows.line_num}.")
            seen.add(item_id)
            description = row.get("description", "").strip()
            text = f"{name}\n{description}".strip()
            documents.append(Document(item_id, text, name=name))
    return documents
