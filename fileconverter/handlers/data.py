import csv
import json
from functools import partial
from pathlib import Path

from openpyxl import Workbook, load_workbook

from fileconverter.registry import Registry, Route


def read_csv_rows(src: Path) -> list[dict]:
    with open(src, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh, restkey="extra_values", restval=""))


def read_json_rows(src: Path) -> list[dict]:
    data = json.loads(Path(src).read_text(encoding="utf-8-sig"))
    if not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
        raise ValueError("JSON must be a list of objects, for example [{...}, {...}].")
    return data


def read_xlsx_rows(src: Path) -> list[dict]:
    workbook = load_workbook(src, read_only=True, data_only=True)
    try:
        sheet = workbook.active
        values = list(sheet.iter_rows(values_only=True))
    finally:
        workbook.close()
    if not values:
        return []
    headers = [str(h) if h is not None else f"column_{i + 1}" for i, h in enumerate(values[0])]
    return [dict(zip(headers, row)) for row in values[1:]]


def collect_headers(rows: list[dict]) -> list[str]:
    headers: list[str] = []
    for row in rows:
        for key in row:
            if key not in headers:
                headers.append(key)
    return headers


def cell_value(value):
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value


def write_csv_rows(rows: list[dict], dst: Path) -> None:
    headers = collect_headers(rows)
    cleaned = [{key: cell_value(row.get(key)) for key in headers} for row in rows]
    with open(dst, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=headers)
        writer.writeheader()
        writer.writerows(cleaned)


def write_json_rows(rows: list[dict], dst: Path) -> None:
    Path(dst).write_text(
        json.dumps(rows, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )


def write_xlsx_rows(rows: list[dict], dst: Path) -> None:
    headers = collect_headers(rows)
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(headers)
    for row in rows:
        sheet.append([cell_value(row.get(key)) for key in headers])
    workbook.save(dst)
    workbook.close()


READERS = {"csv": read_csv_rows, "json": read_json_rows, "xlsx": read_xlsx_rows}
WRITERS = {"csv": write_csv_rows, "json": write_json_rows, "xlsx": write_xlsx_rows}


def convert_data(src: Path, dst: Path, read, write) -> None:
    write(read(src), dst)


def register(registry: Registry) -> None:
    for src_ext, read in READERS.items():
        for dst_ext, write in WRITERS.items():
            if src_ext == dst_ext:
                continue
            registry.register(
                Route(
                    src_ext=src_ext,
                    dst_ext=dst_ext,
                    category="data",
                    convert=partial(convert_data, read=read, write=write),
                )
            )
