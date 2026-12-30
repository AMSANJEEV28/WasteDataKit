"""File readers with loss-aware delimited text recovery and local-only paths."""

import csv
import io
import json
import re
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

import pandas as pd

from .config import MARKERS, Input
from .exceptions import (
    DatasetLoadError,
    ExportError,
    InvalidEncodingError,
    UnsupportedFileTypeError,
    WasteDataKitError,
)
from .utils import ID, digest, require


def _archive(path: Path, limit: int) -> zipfile.ZipFile:
    z = zipfile.ZipFile(path)
    if len(z.infolist()) > 2000 or sum(i.file_size for i in z.infolist()) > limit * 1024**2:
        z.close()
        raise DatasetLoadError("Archive exceeds expansion limits. Split the input.")
    for name in z.namelist():
        if (
            PurePosixPath(name).is_absolute()
            or ".." in PurePosixPath(name).parts
            or "\\" in name
            or ":" in name
            or name.lower().endswith("vbaproject.bin")
        ):
            z.close()
            raise DatasetLoadError("Unsafe archive member. Use plain data files.")
    return z


def _geo_read(path: Path, limit: int):
    gpd = require("geopandas", "geo")
    if path.suffix.lower() != ".zip":
        drivers = {".shp": "ESRI Shapefile", ".geojson": "GeoJSON", ".gpkg": "GPKG"}
        info = require("pyogrio", "geo").read_info(path)
        if info["driver"] != drivers[path.suffix.lower()]:
            raise DatasetLoadError("GIS driver mismatch. Export a matching file.")
        return gpd.read_file(path, engine="pyogrio")
    with _archive(path, limit) as z, tempfile.TemporaryDirectory() as d:
        files = [n for n in z.namelist() if not n.endswith("/")]
        if len({Path(n).stem for n in files}) != 1 or not {".shp", ".shx", ".dbf"} <= {
            Path(n).suffix.lower() for n in files
        }:
            raise DatasetLoadError("Supply one matching .shp, .shx and .dbf set.")
        for n in files:
            ext = Path(n).suffix.lower()
            if ext not in {".shp", ".shx", ".dbf", ".prj", ".cpg", ".qix"}:
                raise DatasetLoadError("Remove unrelated or unsafe files.")
            with (Path(d) / ("layer" + ext)).open("xb") as f:
                f.write(z.read(n))
        return _geo_read(Path(d) / "layer.shp", limit)


def sheets(path: str | Path, archive_mb: int = 200) -> list[str]:
    """List workbook sheet names without evaluating cell formulas."""
    with _archive(Path(path), archive_mb):
        book = require("openpyxl", "").load_workbook(path, read_only=True, keep_links=False)
        try:
            return book.sheetnames
        finally:
            book.close()


def load_sheets(path: str | Path, **opts) -> dict[str, pd.DataFrame]:
    """Read each sheet independently to avoid combining observation grains."""
    return {s: load(path, sheet=s, **opts) for s in sheets(path, opts.get("archive_mb", 200))}


def _excel(path, c, meta):
    meta["sheets"] = sheets(path, c.archive_mb)
    book = require("openpyxl", "").load_workbook(
        path, read_only=True, data_only=False, keep_links=False
    )
    rows = []
    try:
        sheet = book[meta["sheets"][c.sheet] if isinstance(c.sheet, int) else c.sheet]
        meta["sheet"] = sheet.title
        meta["formula_cells"] = []
        meta["unsupported_formats"] = set()
        for row in sheet.iter_rows(min_row=c.header_row + 1):
            vals = []
            for cell in row:
                v = cell.value
                if cell.data_type == "f":
                    meta["formula_cells"].append(cell.coordinate)
                if isinstance(v, int) and re.fullmatch(r"0+", cell.number_format or ""):
                    v = str(v).zfill(len(cell.number_format))
                elif cell.number_format not in ("General", None, "@") and not cell.is_date:
                    meta["unsupported_formats"].add(cell.number_format)
                vals.append(v)
            rows.append(vals)
        meta["unsupported_formats"] = sorted(meta["unsupported_formats"])
        return pd.DataFrame(rows[1:], columns=rows[0]) if rows else pd.DataFrame()
    finally:
        book.close()


def _csv(path, c, meta):
    raw = path.read_bytes()
    enc = c.encoding
    if enc == "auto":
        enc = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        content = raw.decode(enc)
    except (UnicodeError, LookupError) as e:
        if not c.fallback:
            raise InvalidEncodingError("Decoding failed. Set encoding or fallback.") from e
        enc = c.fallback
        content = raw.decode(enc)
    stream = io.StringIO(content, newline="")
    for _ in range(c.header_row):
        stream.readline()
    sep = c.delimiter
    if sep == "auto":
        header = stream.readline()
        stream.seek(0)
        for _ in range(c.header_row):
            stream.readline()
        try:
            sep = csv.Sniffer().sniff(header, delimiters=",\t;|").delimiter
        except csv.Error:
            sep = "\t" if path.suffix == ".tsv" else ","
    reader = csv.reader(stream, delimiter=sep, strict=True)
    fields = next(reader, [])
    meta.update(encoding=enc, delimiter=sep, malformed=[])
    chunks = []
    rows = []
    while True:
        pos = stream.tell()
        parts: list[Any] | None
        try:
            parts = next(reader)
        except StopIteration:
            break
        except csv.Error as e:
            if not c.recover:
                raise DatasetLoadError(
                    f"CSV quoting problem at line {reader.line_num + c.header_row}. Fix quoting or set recover=True."
                ) from e
            parts = None
        if parts == []:
            parts = [None] * len(fields)
        if parts is None or len(parts) != len(fields):
            line = reader.line_num + c.header_row
            if not c.recover:
                raise DatasetLoadError(
                    f"Column mismatch at line {line}. Check delimiter or set recover=True."
                )
            meta["malformed"].append({"line": line, "raw": content[pos : stream.tell()]})
            continue
        rows.append([v if v != "" else None for v in parts])
        if c.chunksize and len(rows) >= c.chunksize:
            chunks.append(pd.DataFrame(rows, columns=fields))
            rows = []
    if rows or not chunks:
        chunks.append(pd.DataFrame(rows, columns=fields))
    return pd.concat(chunks, ignore_index=True)


def load(source: str | Path | pd.DataFrame, **options) -> pd.DataFrame:
    """Read a local table without numeric ID inference. Reader diagnostics live in attrs['wdk']."""
    c = Input(**options)
    meta: dict[str, Any] = {}
    if isinstance(source, pd.DataFrame):
        df = source.copy(deep=True)
        meta = dict(df.attrs.get("wdk", {}))
    else:
        path = Path(source)
        if not path.is_file():
            raise DatasetLoadError("Supply an existing local dataset file.")
        if path.stat().st_size > c.max_mb * 1024**2:
            raise DatasetLoadError("File too large. Increase max_mb or split the file.")
        ext = path.suffix.lower()
        meta.update(name=path.name, file_sha256=digest(path.read_bytes()))
        try:
            if ext in {".csv", ".tsv", ".txt"}:
                df = _csv(path, c, meta)
            elif ext == ".xlsx":
                df = _excel(path, c, meta)
            elif ext in {".json", ".jsonl", ".ndjson"}:
                text = path.read_text(encoding="utf-8-sig" if c.encoding == "auto" else c.encoding)
                data = (
                    json.loads(text)
                    if ext == ".json"
                    else [json.loads(line) for line in text.splitlines() if line.strip()]
                )
                df = pd.DataFrame(data)
            elif ext == ".parquet":
                require("pyarrow", "parquet")
                df = pd.read_parquet(path, engine="pyarrow")
            elif ext in {".geojson", ".shp", ".gpkg", ".zip"}:
                df = _geo_read(path, c.archive_mb)
            else:
                raise UnsupportedFileTypeError(
                    "Choose CSV, TSV, XLSX, JSON(L), Parquet or a supported GIS layer."
                )
        except WasteDataKitError:
            raise
        except Exception as e:
            raise DatasetLoadError(f"Cannot parse {ext}. Check file, header or sheet. {e}") from e
    names = []
    original = list(map(str, df.columns))
    for i, n in enumerate(original):
        name = n if n.strip() and n != "None" else f"empty_column_{i + 1}"
        if name in names or name == ID:
            name = f"{name}__source_{i + 1}"
            while name in names or name in original:
                name += "_"
        names.append(name)
    if names != original:
        meta["header_adjustments"] = list(zip(original, names))
    df.columns = names
    meta.setdefault("source_columns", original)
    meta.setdefault("name", "DataFrame")
    df.attrs["wdk"] = meta
    if not isinstance(source, pd.DataFrame):
        df.attrs["_wdk_path"] = str(path.resolve())
    return df


def profile(df: pd.DataFrame, markers: dict | None = None) -> dict:
    """Compute column statistics without coercing source observations."""
    from .preprocessing.columns import match_columns
    from .preprocessing.text import statuses

    fields = {}
    m = match_columns(df)
    aliases = dict(zip(m.original, m.suggested))
    masks = {}
    for col in df:
        s = df[col].astype("string")
        name = aliases.get(col) or col
        miss = statuses(s.rename(name), markers or MARKERS).isin(
            ["missing", "unknown", "not_collected", "below_limit"]
        )
        masks[col] = miss
        values = s[~miss]
        ident = name.endswith("_id") or name in ("administrative_code", "ward_number")
        info = dict(
            dtype=str(df[col].dtype),
            missing=int(miss.sum()),
            missing_pct=float(100 * miss.mean()) if len(s) else None,
            unique=values.nunique(),
            constant=values.nunique() == 1,
            identifier=ident,
            top=values.value_counts().head(15).to_dict(),
        )
        if "date" in name:
            from .preprocessing.dates import parse_date

            dates = sorted(v for v, status in map(parse_date, values.unique()) if status == "ok")
            if dates:
                info["coverage"] = [dates[0], dates[-1]]
        if not ident and name != "geometry":
            num = (
                pd.to_numeric(values, errors="coerce")
                .replace([float("inf"), -float("inf")], float("nan"))
                .dropna()
            )
            if len(num):
                info["numeric"] = num.astype(float).describe().to_dict()
        fields[col] = info
    available = set(aliases.values()) | set(df.columns)
    grain = (
        "possible trip by category"
        if {"trip_id", "waste_category"} <= available
        else "undetermined"
    )
    return dict(
        rows=len(df),
        columns=len(df.columns),
        memory_bytes=int(df.memory_usage(deep=True).sum()),
        fields=fields,
        empty_rows=int(pd.DataFrame(masks).all(axis=1).sum()),
        duplicate_rows=int(df.astype(str).duplicated().sum()) if len(df.columns) else 0,
        geographical=sorted(available & {"latitude", "longitude", "geometry", "opz_id", "crs"}),
        waste=sorted(str(k) for k in available if "waste" in str(k)),
        grain_hint=grain,
    )


def spreadsheet(df: pd.DataFrame) -> pd.DataFrame:
    """Escape untrusted spreadsheet text, including column headers."""

    def protect(x):
        if not isinstance(x, str):
            return x
        x = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", x)
        return "'" + x if re.match(r"^[\s\ufeff]*[=+\-@＝＋－＠]|^[\t\r\n]", x) else x

    out = pd.DataFrame(df).copy()
    for col in out:
        if str(out[col].dtype) == "geometry":
            out[col] = out[col].astype(str)
        if out[col].dtype.kind in "OUS":
            out[col] = out[col].map(protect)
    out.columns = [protect(x) for x in out.columns]
    return out


def write_table(
    df: pd.DataFrame, path: str | Path, raw: bool = False, overwrite: bool = False
) -> Path:
    """Export a table. CSV/XLSX default to protected cells. Existing files are refused."""
    p = Path(path)
    if str(p.resolve()) in [df.attrs.get("_wdk_path"), *df.attrs.get("_wdk_paths", [])]:
        raise ExportError("Choose an export separate from the source.")
    if p.exists() and not overwrite:
        raise ExportError(f"{p.name} already exists. Choose a new name.")
    p.parent.mkdir(parents=True, exist_ok=True)
    ext = p.suffix.lower()
    if ext in (".csv", ".tsv"):
        (df if raw else spreadsheet(df)).to_csv(
            p, index=False, sep="\t" if ext == ".tsv" else ",", encoding="utf-8-sig"
        )
    elif ext == ".xlsx":
        spreadsheet(df).to_excel(p, index=False, engine="openpyxl")
    elif ext in (".json", ".jsonl"):
        pd.DataFrame(df).to_json(
            p,
            orient="records",
            lines=ext == ".jsonl",
            date_format="iso",
            force_ascii=False,
            default_handler=str,
            double_precision=15,
        )
    elif ext == ".parquet":
        require("pyarrow", "parquet")
        public = df.copy(deep=False)
        public.attrs = {}
        public.to_parquet(p, index=False)
    elif ext in (".geojson", ".gpkg"):
        from .geo import embedded_crs

        if embedded_crs(df) is None:
            raise ExportError("Supply a GeoDataFrame with declared CRS.")
        geo = df.to_crs(4326) if ext == ".geojson" else df
        geo.to_file(p, driver="GeoJSON" if ext == ".geojson" else "GPKG", index=False)
    else:
        raise ExportError("Choose CSV, TSV, XLSX, JSON(L), Parquet, GeoJSON or GPKG.")
    return p
