#!/usr/bin/env python3
"""Find long-tail Search Console queries with impressions but few clicks.

Usage:
  python3 scripts/longtail.py FILE [FILE ...] [--min-words 5] [--min-impressions 20]
                              [--max-ctr 2] [--max-position 30]

FILE is a Search Console Performance export (the zip, or its Queries.csv), or
JSON saved from a connector: Search Console API rows (keys = [query, page]) or
Ahrefs gsc-keywords results (keyword, top_url). Give several JSON files when the
connector returned the data in pages.

Prints the number of rows read and one tab-separated line per candidate, sorted
by impressions: impressions, clicks, CTR %, position, query, page. CTR is worked
out from clicks and impressions. Standard library only.
"""
import argparse
import csv
import io
import json
import sys
import zipfile


def num(v):
    v = str(v if v is not None else "").replace(",", "").replace("%", "").strip()
    try:
        return float(v) if v else 0.0
    except ValueError:
        return 0.0


def load(path):
    if path.lower().endswith(".zip"):
        z = zipfile.ZipFile(path)
        names = [n for n in z.namelist() if n.lower().endswith("queries.csv")]
        if not names:
            sys.exit(f"{path}: no Queries.csv inside. Export the Performance report again with the Queries tab.")
        text = z.read(names[0]).decode("utf-8-sig")
    else:
        with open(path, encoding="utf-8-sig") as f:
            text = f.read()
    if path.lower().endswith(".json"):
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("keywords") or data.get("rows") or []
        return data
    return list(csv.DictReader(io.StringIO(text)))


def main():
    ap = argparse.ArgumentParser(description="Long-tail Search Console queries with impressions but few clicks.")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--min-words", type=int, default=5)
    ap.add_argument("--min-impressions", type=float, default=20)
    ap.add_argument("--max-ctr", type=float, default=2.0, help="Percent, for example 2 for 2%%")
    ap.add_argument("--max-position", type=float, default=30)
    a = ap.parse_args()

    rows = []
    for path in a.files:
        rows += load(path)

    out = []
    for r in rows:
        r = {str(k).lower().strip(): v for k, v in r.items() if k}
        keys = r.get("keys") or []
        q = str(r.get("top queries") or r.get("query") or r.get("keyword") or (keys[0] if keys else "")).strip()
        page = r.get("page") or r.get("top_url") or (keys[1] if len(keys) > 1 else "") or ""
        clicks, impr, pos = num(r.get("clicks")), num(r.get("impressions")), num(r.get("position"))
        ctr = 100 * clicks / impr if impr else 0.0
        if len(q.split()) >= a.min_words and impr >= a.min_impressions and ctr <= a.max_ctr and 0 < pos <= a.max_position:
            out.append((impr, clicks, ctr, pos, q, page))

    out.sort(key=lambda x: (-x[0], x[1], x[4]))
    print(f"{len(rows)} rows read, {len(out)} candidates "
          f"(at least {a.min_words} words, {a.min_impressions:g} impressions, CTR at most {a.max_ctr:g}%, position {a.max_position:g} or better)")
    print("impressions\tclicks\tctr%\tposition\tquery\tpage")
    for i, c, t, p, q, u in out:
        print(f"{i:.0f}\t{c:.0f}\t{t:.2f}\t{p:.1f}\t{q}\t{u}")


if __name__ == "__main__":
    main()
