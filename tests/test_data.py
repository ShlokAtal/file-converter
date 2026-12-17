import json

import pytest

from fileconverter.handlers.data import read_json_rows
from fileconverter.jobs import convert_file
from fileconverter.registry import default_registry
from fileconverter.store import LocalStore


def convert(base, src, dst_ext):
    return convert_file(default_registry(), LocalStore(base / "store"), src, dst_ext, base / "out", private=False)


def test_csv_to_json(tmp_path):
    src = tmp_path / "people.csv"
    src.write_text("name,age\nAna,30\nBen,25\n", encoding="utf-8")
    out = convert(tmp_path, src, "json")
    assert json.loads(out.read_text(encoding="utf-8")) == [
        {"name": "Ana", "age": "30"},
        {"name": "Ben", "age": "25"},
    ]


def test_json_to_csv(tmp_path):
    src = tmp_path / "people.json"
    src.write_text(json.dumps([{"name": "Ana", "age": 30}]), encoding="utf-8")
    out = convert(tmp_path, src, "csv")
    assert out.read_text(encoding="utf-8-sig").splitlines() == ["name,age", "Ana,30"]


def test_csv_to_xlsx_and_back(tmp_path):
    src = tmp_path / "people.csv"
    src.write_text("name,age\nAna,30\n", encoding="utf-8")
    xlsx = convert(tmp_path, src, "xlsx")
    back = convert(tmp_path / "again", xlsx, "csv")
    assert back.read_text(encoding="utf-8-sig").splitlines() == ["name,age", "Ana,30"]


def test_invalid_json_is_rejected(tmp_path):
    src = tmp_path / "bad.json"
    src.write_text('{"name": "Ana"}', encoding="utf-8")
    with pytest.raises(ValueError):
        read_json_rows(src)


def test_csv_offers_json_and_xlsx():
    outputs = default_registry().outputs_for("csv")
    assert "json" in outputs
    assert "xlsx" in outputs


def test_csv_output_has_bom_for_excel(tmp_path):
    src = tmp_path / "people.json"
    src.write_text(json.dumps([{"name": "Zoe", "age": 30}]), encoding="utf-8")
    out = convert(tmp_path, src, "csv")
    assert out.read_bytes().startswith(b"\xef\xbb\xbf")


def test_ragged_csv_rows_keep_extra_values_and_no_null_keys(tmp_path):
    from fileconverter.handlers.data import read_csv_rows

    src = tmp_path / "ragged.csv"
    src.write_text("name,age\nAna,30,extra\nBen\n", encoding="utf-8")
    rows = read_csv_rows(src)
    assert rows[0]["extra_values"] == ["extra"]
    assert rows[1]["age"] == ""
    assert None not in rows[0]
