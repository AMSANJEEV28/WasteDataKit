import zipfile

import pandas as pd
import pytest
from openpyxl import Workbook, load_workbook

import wastedatakit as w
from wastedatakit.exceptions import (
    DatasetLoadError,
    ExportError,
    InvalidEncodingError,
    UnsupportedFileTypeError,
)
from wastedatakit.privacy import privatize


@pytest.mark.parametrize("sep", [",", ";", "\t", "|"])
@pytest.mark.parametrize("enc", ["utf-8", "utf-16", "utf-8-sig"])
def test_delimiters(tmp_path, sep, enc):
    p = tmp_path / "sample.csv"
    p.write_text(
        "preamble\nrecord_id"
        + sep
        + "remarks\n001"
        + sep
        + '"text, here"\n\n002'
        + sep
        + "प्लास्टिक",
        encoding=enc,
    )
    d = w.load(p, header_row=1, chunksize=2)
    assert list(d.record_id) == ["001", None, "002"]
    assert d.remarks.iloc[0] == "text, here"
    assert w.profile(d)["empty_rows"] == 1


def test_invalid_and_recovery(tmp_path):
    p = tmp_path / "malformed.csv"
    p.write_bytes(b"village,weight\nQu\xe9bec,10\nx,9,4\n")
    with pytest.raises(InvalidEncodingError):
        w.load(p)
    with pytest.raises(DatasetLoadError):
        w.load(p, fallback="cp1252")
    d = w.load(p, fallback="cp1252", recover=True)
    assert len(d) == 1 and d.attrs["wdk"]["malformed"][0]["line"] == 3
    p.write_text('village,quantity\nA,"unterminated', encoding="utf8")
    with pytest.raises(DatasetLoadError):
        w.load(p)
    assert len(w.load(p, recover=True).attrs["wdk"]["malformed"]) == 1
    x = tmp_path / "x.exe"
    x.write_text("sample")
    with pytest.raises(UnsupportedFileTypeError):
        w.load(x)
    with pytest.raises(DatasetLoadError):
        w.load(tmp_path / "none.csv")


def test_headers():
    data = pd.DataFrame([["a", "b", "c", "d"]], columns=["", "village", "village", "wdk_row_id"])
    loaded = w.load(data)
    assert loaded.columns.is_unique and loaded.attrs["wdk"]["source_columns"] == list(data.columns)
    assert "wdk_row_id" not in loaded


@pytest.mark.parametrize("ext", ["csv", "tsv", "json", "jsonl", "parquet", "xlsx"])
def test_round_trip(tmp_path, ext):
    d = pd.DataFrame({"record_id": ["001", "002"], "waste_category": ["காகிதம்", "काँच"]})
    f = w.write_table(d, tmp_path / ("raw." + ext))
    result = w.load(f)
    assert result.to_dict("records") == d.to_dict("records")
    with pytest.raises(ExportError):
        w.write_table(result, f, overwrite=True)
    with pytest.raises(ExportError):
        w.write_table(d, f)


def test_workbook(tmp_path):
    f = tmp_path / "survey.xlsx"
    book = Workbook()
    s = book.active
    s.title = "Main"
    s.append(["record_id", "remarks"])
    s.append([7, "=1+1"])
    s["A2"].number_format = "000"
    book.create_sheet("Other").append(["data"])
    book.save(f)
    d = w.load_sheets(f)
    assert list(d) == ["Main", "Other"]
    assert d["Main"].record_id.iloc[0] == "007"
    assert d["Main"].attrs["wdk"]["formula_cells"] == ["B2"]
    assert w.load(f, sheet=1).empty
    with pytest.raises(DatasetLoadError):
        w.load(f, sheet=4)
    r = w.clean(f)
    x = r.export_excel(tmp_path / "protected.xlsx")
    assert load_workbook(x).active["B2"].data_type == "s"
    assert r.export_report(tmp_path / "book.html").stat().st_size > 1000


def test_archive(tmp_path):
    dest = tmp_path / "points.zip"
    for bad in ["../x.shp", "C:\\x.shp", "/x.shp", "points.csv"]:
        with zipfile.ZipFile(dest, "w") as z:
            z.writestr(bad, b"invalid")
        with pytest.raises(DatasetLoadError):
            w.load(dest)
    shape = tmp_path / "points.shp"
    w.load("datasets/geospatial/collection_points.geojson").drop(columns="synthetic").to_file(shape)
    with zipfile.ZipFile(dest, "w") as z:
        for f in tmp_path.glob("points.*"):
            if f != dest:
                z.write(f, f.name)
    assert len(w.load(dest)) == len(w.load(shape)) == 11


def test_spreadsheet_privacy(tmp_path):
    d = pd.DataFrame(
        {
            "worker_id": ["001", "001"],
            "remarks": [" =1+1", "@formula"],
            "phone": ["hidden"] * 2,
            "latitude": [28.432101, 28.4331],
        }
    )
    frame = privatize(d, remove=["phone"], identifiers=["worker_id"], precision=2, key=b"test-only")
    assert (
        "phone" not in frame
        and frame.worker_id.nunique() == 1
        and "001" not in set(frame.worker_id)
    )
    assert frame.latitude.iloc[0] == 28.43
    assert w.load(w.write_table(d, tmp_path / "out.csv")).remarks.str.startswith("'").all()
    assert w.load(w.write_table(d, tmp_path / "out-raw.csv", raw=True)).equals(d.astype(str))
    with pytest.raises(ValueError):
        privatize(d.assign(geometry=1), precision=3)
    with pytest.raises(ExportError):
        w.write_table(d, tmp_path / "x.gpkg")
    with pytest.raises(ExportError):
        w.write_table(d, tmp_path / "x.bad")
