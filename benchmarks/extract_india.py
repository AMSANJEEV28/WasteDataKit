"""Reproduce the state rate extract from the identified parliamentary annexure."""

import argparse
import csv
import hashlib
import re
from pathlib import Path

from pypdf import PdfReader

SOURCE_HASH = "373df38b27aede3e02074369669645b9a74432d157c66d74071915ee31e007cb"


def extract(path: Path) -> list[dict]:
    """Parse pages 3 and 4 of the pinned 2021–22 table. Refuse changed layouts."""
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE_HASH:
        raise ValueError("PDF differs from the reviewed source. Check it before extracting.")
    book = PdfReader(path)
    text = "\n".join(book.pages[j].extract_text(extraction_mode="layout") for j in (2, 3))
    text = text.split("2021-22", 1)[1].split("TOTAL", 1)[0]
    merged = " ".join(text.split())
    if not re.search(r"1,283 and 2,691 1,048 decentralized processing", merged):
        raise ValueError("Review the line wrapping of the Kerala footnote.")
    names = {
        1: "Andhra Pradesh",
        2: "Andaman and Nicobar",
        3: "Arunachal Pradesh",
        13: "Himachal Pradesh",
        14: "Jammu & Kashmir",
        20: "Madhya Pradesh",
    }
    rows = []
    for line in text.splitlines():
        m = re.match(r"^\s*(\d{1,2})\s+([^0-9]+?)\s+([\d,]+)\s+(.+)$", line)
        if not m:
            continue
        number = int(m[1])
        if number != len(rows) + 1:
            raise ValueError("Unexpected index or missing entry.")
        name = names.get(number, m[2].strip())
        if number == 5 and "Not provided" in m[4]:
            collected = processed = "Not provided"
        elif number == 17:
            # Rejoin the wrapped note without adding two different reported flows.
            first, _, processed = m[4].split()
            collected = first + " and 1,048 decentralized processing"
        else:
            collected, processed = m[4].split()
        rows.append(
            dict(
                source_row=number,
                state=name,
                financial_year="2021-22",
                generated_tpd=m[3],
                collected_tpd=collected,
                processed_tpd=processed,
            )
        )
    if len(rows) != 36:
        raise ValueError("The annexure must have 36 separate state/UT entries.")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    records = extract(args.pdf)
    with args.output.open("x", newline="", encoding="utf8") as out:
        writer = csv.DictWriter(out, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
