"""Date parsing never relies on the system clock."""

import re
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd


def parse_date(
    v,
    dayfirst: bool | None = None,
    excel_serial: bool = False,
    timezone: str | None = None,
    time_only: bool = False,
) -> tuple:
    """Return ISO value and diagnostic. Leave invalid or ambiguous values unresolved."""
    if pd.isna(v) or not str(v).strip():
        return None, "missing"
    s = str(v).strip()
    try:
        if time_only and re.fullmatch(r"\d{1,2}:\d{2}(:\d{2}(\.\d+)?)?([+-]\d\d:\d\d|Z)?", s):
            return time.fromisoformat("0" + s if s[1] == ":" else s).isoformat(), "ok"
        if excel_serial and re.fullmatch(r"\d{1,5}(\.\d+)?", s):
            n = float(s)
            if 60 <= n < 61:
                return None, "invalid"
            dt = datetime(1899, 12, 30) + timedelta(days=n + (n < 60))
        elif re.match(r"^\d{4}[-/]\d{1,2}[-/]", s):
            dt = datetime.fromisoformat(s.replace("/", "-"))
        else:
            parts = re.fullmatch(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})([T ].*)?", s)
            if parts:
                a, b, y = map(int, parts.groups()[:3])
                if dayfirst is None and 0 < a <= 12 and 0 < b <= 12 and a != b:
                    datetime(y, a, b)
                    return None, "ambiguous"
                day, month = (a, b) if dayfirst is True or (dayfirst is None and a > 12) else (b, a)
                dt = datetime.fromisoformat(f"{y:04d}-{month:02d}-{day:02d}" + (parts[4] or ""))
            else:
                try:
                    dt = datetime.strptime(s, "%d %b %Y")
                except ValueError:
                    dt = datetime.strptime(s, "%d %B %Y")
        if ":" in s or dt.time() != time():
            if timezone:
                z = ZoneInfo(timezone)
                if dt.tzinfo is None:
                    if (
                        dt.replace(tzinfo=z, fold=0).utcoffset()
                        != dt.replace(tzinfo=z, fold=1).utcoffset()
                    ):
                        return None, "ambiguous"
                    dt = dt.replace(tzinfo=z)
                else:
                    dt = dt.astimezone(z)
            return dt.isoformat(), "ok"
        return dt.date().isoformat(), "ok"
    except (ValueError, OverflowError):
        return None, "invalid"
