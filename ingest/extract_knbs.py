"""Pull the forest tables out of KNBS's Kenya Natural Capital Accounts for Forests (2024).

Usage: python -I ingest/extract_knbs.py data/raw/knbs/forest_accounts_2024.pdf data/raw/knbs/tables.csv

The report is a text PDF, so pdftotext -layout keeps each table row on one line. Every row of tables 4 to 9
is written out as text, with the table, the page and the line it came from, and the numbers are left
exactly as printed ("-" for nothing, brackets for negatives). Casting and checking happen in dbt.
"""
import csv
import re
import subprocess
import sys
from pathlib import Path

# Each table: the caption that starts it (it may appear more than once when a table runs over a page),
# and the number of values expected on each row.
TABLES = {
    "4": (r"^\s*Table 4\. Status of forests", 6),
    "5": (r"^\s*Table 5: Forest Area by Forest Strata", 6),
    "6": (r"^\s*Table 6\. Comparison of forest statistics by county", 4),
    "7": (r"^\s*Table 7\. Comparison of forest gains", 4),
    "8": (r"^\s*Table 8: Forest Opening and Closing Stocks", None),
    "9": (r"^\s*Table 9[.:] County [Ss]tatistics of [Oo]pening", 4),
}
STOP = re.compile(r"^\s*(Figure \d|Table \d|3\.\d|KENYA NATURAL CAPITAL)")
VALUE = r"(\(?-?[\d,]+(?:\.\d+)?%?\)?|-)"
ROW = re.compile(r"^\s*([A-Za-z%][A-Za-z’'/ .\-\[\]%()]*?)\s{2,}((?:" + VALUE + r"\s+)*" + VALUE + r")\s*$")


def pdf_lines(pdf):
    text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], check=True, capture_output=True, text=True).stdout
    page = 1
    for n, line in enumerate(text.split("\n"), start=1):
        page += line.count("\f")
        yield page, n, line.replace("\f", "")


def main(pdf, out):
    lines = list(pdf_lines(pdf))
    rows = []
    for table, (caption, width) in TABLES.items():
        starts = [i for i, (_, n, line) in enumerate(lines) if re.search(caption, line) and n > 900]
        if not starts:
            raise SystemExit(f"table {table} not found")
        for start in starts:
            label_prefix = ""
            for page, n, line in lines[start + 1:start + 80]:
                if STOP.match(line):
                    break
                m = ROW.match(line)
                if not m:
                    # Labels that wrap onto a second line, like "Total Forest" / "Area [Ha]" or Table 8's
                    # "Reductions - Deforestation" / "[ha]", are joined to the row they belong to.
                    stripped = line.strip()
                    if stripped and not re.search(r"\d", stripped) and len(stripped) < 40:
                        label_prefix = stripped
                    continue
                label, values = m.group(1).strip(), m.group(2).split()
                if width and len(values) != width:
                    continue
                rows.append({"table_no": table, "page": page, "line": n, "label": label,
                             "label_context": label_prefix, "values": "|".join(values)})
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["table_no", "page", "line", "label", "label_context", "values"])
        w.writeheader()
        w.writerows(rows)
    counts = {}
    for r in rows:
        counts[r["table_no"]] = counts.get(r["table_no"], 0) + 1
    print("rows by table:", counts)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
