# Site CTR curve, the 0.6x CTR-gap rule, scaled minimum impressions, built-in CTR baseline, and position bands
"""Analyze Google Search Console performance data and list what to act on.

Reads Search Console data in the shapes it usually arrives in, for a current
period and (optionally) the period before, and reports:

  overview      clicks, impressions, CTR, and position, with the change from the
                previous period, the brand share, and the share of clicks with no
                query (Google hides rare queries)
  ctr gaps      queries on page one whose CTR is clearly below the site's own
                typical CTR at that position: a title or snippet problem
  close to top  queries at positions 4 to 20 with real demand: a ranking push
  declines      pages and queries that lost clicks beyond normal variation, with
                the likely cause (rankings, demand, or clicks per view)
  overlap       queries where two or more of the site's pages split impressions
  buried        queries with real demand where the best page ranks below 20
  top pages     the pages that bring most clicks, and their change
  caveats       what the data can't show, and known Search Console data problems

Every number is computed here. Brand queries are left out of the opportunity
lists, because they behave differently.

Inputs (each file can be any of these; the script works out which table it is):
  - connector or API JSON: {"rows": [{"keys": [...], "clicks", "impressions",
    "ctr", "position"}]}, or a list of flat rows with query/page/date columns.
    For "keys" rows, give the dimensions with --dimensions, or the script
    guesses (two keys = query, page).
  - a Search Console export: the .zip from the Performance report, or one of
    its CSVs (Queries.csv, Pages.csv, Dates.csv). An export made with
    "Compare" holds both periods; the script splits them.
  - Ahrefs Search Console data ({"keywords": [...]} or {"pages": [...]}).
  - any CSV with query, page, or date columns plus clicks and impressions.

Usage:
  python3 analyze_gsc.py --current FILE [FILE ...] [--previous FILE ...]
      [--brand "acme,acme corp"] [--dimensions query,page]
      [--start YYYY-MM-DD --end YYYY-MM-DD]
      [--previous-start YYYY-MM-DD --previous-end YYYY-MM-DD]
      [--min-impressions N] [--top 20] [--markdown REPORT.md] [--json]

Exit code 2 when no usable rows were found.

Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import math
import re
import statistics
import sys
import zipfile
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

# ---------------------------------------------------------------- settings

Z = 1.96
CTR_GAP_RATIO = 0.6            # flag CTR below 0.6x the expected CTR at that position
CURVE_MIN_ROW_IMPRESSIONS = 30 # a row counts toward the site curve with this many impressions
CURVE_MIN_ROWS = 5             # a position needs this many qualifying rows to use the site's own CTR
CURVE_MIN_IMPRESSIONS = 1000   # and this many impressions
POSITION_MIN = (0.0002, 10, 100)  # share of retained impressions, floor, ceiling: position lists
CTR_MIN = (0.0002, 30, 200)       # the same for CTR lists
DECLINE_MIN_CLICKS = 20        # a page or query needs this many clicks before to be judged
OVERLAP_MIN_SHARE = 0.10       # each page needs this share of a query's impressions to count as overlapping
BUG_START, BUG_END = dt.date(2025, 5, 13), dt.date(2026, 4, 27)  # Google: impressions misreported
AI_MODE_FROM = dt.date(2025, 6, 17)  # AI Mode counted in Search Console totals from this date
# Typical CTR by position when the site has too little data of its own (built-in heuristic).
CTR_BASELINE = {1: 0.27, 2: 0.15, 3: 0.10, 4: 0.07, 5: 0.05, 6: 0.035, 7: 0.025, 8: 0.02, 9: 0.015, 10: 0.012}

DIM_NAMES = {
    "query": ["query", "queries", "top queries", "keyword", "keywords", "search query", "search term"],
    "page": ["page", "pages", "top pages", "url", "landing page", "top_url", "address", "page url"],
    "date": ["date", "dates", "day"],
    "country": ["country", "countries"],
    "device": ["device", "devices"],
}
METRIC_NAMES = {
    "clicks": ["clicks", "url clicks", "url_clicks"],
    "impressions": ["impressions", "impr.", "impr"],
    "ctr": ["ctr", "url ctr"],
    "position": ["position", "average position", "avg. position", "avg position", "pos"],
}
STOP_FOR_BRAND = re.compile(r"[\s\-_.']+")


# ---------------------------------------------------------------- reading

def decode(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def num(value) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip()
    if s in ("--", "-", "n/a", "N/A"):
        return None
    pct = s.endswith("%")
    s = re.sub(r"[^\d.\-]", "", s)
    if s in ("", "-", "."):
        return None
    try:
        v = float(s)
    except ValueError:
        return None
    return v / 100 if pct else v


def snake(key: str) -> str:
    return re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", str(key)).lower()


def flatten(obj, prefix: str = "") -> dict:
    out = {}
    for k, v in obj.items():
        key = f"{prefix}.{snake(k)}" if prefix else snake(k)
        if isinstance(v, dict):
            out.update(flatten(v, key))
        else:
            out[key] = v
    return out


def match_name(header: str, names: list[str]) -> bool:
    h = header.strip().lower()
    leaf = h.split(".")[-1]
    return h in names or leaf in names


def guess_dims(keys: list, given: list[str] | None) -> list[str]:
    if given:
        return given
    if len(keys) == 2:
        return ["query", "page"]
    if len(keys) == 1:
        k = str(keys[0])
        if re.match(r"^https?://", k):
            return ["page"]
        if re.match(r"^\d{4}-\d{2}-\d{2}$", k):
            return ["date"]
        return ["query"]
    return [f"dim{i}" for i in range(len(keys))]


class Table:
    """Rows of one shape (its dimensions) for one period."""

    def __init__(self, dims: tuple, rows: list[dict], source: str):
        self.dims, self.rows, self.source = dims, rows, source


def rows_from_records(records: list[dict], source: str, given_dims: list[str] | None) -> dict:
    """Records -> {period: [Table]}; period is 'current' or 'previous' (compare exports)."""
    out = {"current": [], "previous": []}
    if not records:
        return out
    if isinstance(records[0], dict) and "keys" in records[0]:
        dims = guess_dims(records[0]["keys"], given_dims)
        rows = []
        for r in records:
            row = {d: str(k) for d, k in zip(dims, r.get("keys", []))}
            for m in METRIC_NAMES:
                row[m] = num(r.get(m))
            rows.append(row)
        out["current"].append(Table(tuple(d for d in dims if d in DIM_NAMES), rows, source))
        return out
    headers = list(records[0].keys())
    top_url_only = any(h.strip().lower().split(".")[-1] == "top_url" for h in headers)
    count_col = next((h for h in headers if h.strip().lower().split(".")[-1] == "urls_count"), None)
    dim_cols = {}
    for d, names in DIM_NAMES.items():
        col = next((h for h in headers if match_name(h, names)), None)
        if col:
            dim_cols[d] = col
    # Metric columns, possibly with period prefixes ("Last 28 days Clicks").
    groups: dict = {}
    for h in headers:
        hl = h.strip().lower()
        for m, names in METRIC_NAMES.items():
            for n in names:
                if hl == n or hl.split(".")[-1] == n:
                    groups.setdefault("", {})[m] = h
                elif hl.endswith(" " + n):
                    prefix = h.strip()[: -len(n)].strip()
                    groups.setdefault(prefix, {}).setdefault(m, h)
    prefixes = [p for p in groups if "clicks" in groups[p] or "impressions" in groups[p]]
    if not prefixes:
        return out
    ordered = [p for p in prefixes if p == ""] or prefixes[:2]
    for i, prefix in enumerate(ordered):
        cols = groups[prefix]
        rows = []
        for r in records:
            row = {d: str(r.get(c) or "").strip() for d, c in dim_cols.items()}
            if any(str(v).lower().startswith("total") for v in row.values()):
                continue
            for m in METRIC_NAMES:
                row[m] = num(r.get(cols[m])) if m in cols else None
            if row.get("clicks") is None and row.get("impressions") is None:
                continue
            if count_col:
                row["urls_count"] = num(r.get(count_col)) or 0
            rows.append(row)
        label = f"{source} ({prefix})" if prefix else source
        if top_url_only:
            label += " [top URL only]"
        out["current" if i == 0 else "previous"].append(Table(tuple(dim_cols), rows, label))
    return out


def read_csv_text(text: str, source: str, given_dims) -> dict:
    lines = text.splitlines()
    delim = max((",", "\t", ";"), key="\n".join(lines[:10]).count)
    table = list(csv.reader(io.StringIO(text), delimiter=delim))
    start = 0
    for i, r in enumerate(table[:15]):
        cells = [c.strip().lower() for c in r]
        if any(any(c == n or c.endswith(" " + n) for n in ("clicks", "impressions")) for c in cells):
            start = i
            break
    if not table:
        return {"current": [], "previous": []}
    header = [h.strip() for h in table[start]]
    records = [{header[j]: (r[j] if j < len(r) else "") for j in range(len(header))}
               for r in table[start + 1:] if any(c.strip() for c in r)]
    return rows_from_records(records, source, given_dims)


def read_file(path: str, given_dims) -> dict:
    p = Path(path)
    raw = p.read_bytes()
    if raw[:2] == b"PK":
        out = {"current": [], "previous": []}
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for name in z.namelist():
                base = Path(name).name.lower()
                if not base.endswith(".csv") or base.startswith(("filters", "chart")):
                    continue
                got = read_csv_text(decode(z.read(name)), f"{p.name}/{Path(name).name}", None)
                for k in out:
                    out[k] += got[k]
        return out
    text = decode(raw)
    if text.lstrip().startswith(("{", "[")):
        data = json.loads(text)
        if isinstance(data, dict):
            dims = data.get("dimensions") or given_dims
            if isinstance(dims, str):
                dims = [d.strip() for d in dims.split(",")]
            for key in ("rows", "keywords", "pages", "data", "results"):
                if isinstance(data.get(key), list):
                    recs = data[key]
                    break
            else:
                recs = [data]
        else:
            recs, dims = data, given_dims
        recs = [r if "keys" in r else flatten(r) for r in recs if isinstance(r, dict)]
        return rows_from_records(recs, p.name, dims)
    return read_csv_text(text, p.name, given_dims)


# ---------------------------------------------------------------- cleaning

def clean_url(u: str) -> str:
    try:
        s = urlsplit(u.strip())
    except ValueError:
        return u.strip()
    return urlunsplit((s.scheme, s.netloc, s.path, s.query, "")) if s.scheme else u.strip()


def merge(rows: list[dict], dims: tuple) -> list[dict]:
    """Merge rows with the same keys after dropping URL fragments; position weighted by impressions."""
    out: dict = {}
    for r in rows:
        if "page" in dims and r.get("page"):
            r["page"] = clean_url(r["page"])
        if "query" in dims and r.get("query"):
            r["query"] = " ".join(r["query"].lower().split())
        key = tuple(r.get(d, "") for d in dims)
        clicks, impr = r.get("clicks") or 0.0, r.get("impressions") or 0.0
        if impr <= 0 and clicks <= 0:
            continue
        m = out.setdefault(key, {**{d: r.get(d, "") for d in dims}, "clicks": 0.0, "impressions": 0.0, "_pos": 0.0,
                                 "_posw": 0.0})
        m["clicks"] += clicks
        m["impressions"] += impr
        if r.get("urls_count"):
            m["urls_count"] = max(m.get("urls_count", 0), r["urls_count"])
        if r.get("position") is not None and impr > 0:
            m["_pos"] += r["position"] * impr
            m["_posw"] += impr
    rows_out = []
    for m in out.values():
        m["position"] = m["_pos"] / m["_posw"] if m["_posw"] else None
        m["ctr"] = m["clicks"] / m["impressions"] if m["impressions"] else None
        del m["_pos"], m["_posw"]
        rows_out.append(m)
    return rows_out


def collect(files: list[str], given_dims) -> dict:
    """{period: {dims: (rows, sources)}}"""
    periods = {"current": {}, "previous": {}}
    for f in files:
        got = read_file(f, given_dims)
        for period, tables in got.items():
            for t in tables:
                dims = tuple(d for d in ("query", "page", "date") if d in t.dims)
                if t.dims and not dims:
                    continue  # country or device tables are not used
                bucket = periods[period].setdefault(dims, ([], []))
                bucket[0].extend(t.rows)
                bucket[1].append(t.source)
    for period in periods:
        for dims, (rows, sources) in list(periods[period].items()):
            periods[period][dims] = (merge(rows, dims), sources)
    return periods


def brand_matcher(terms: list[str]):
    keys = [STOP_FOR_BRAND.sub("", t.lower()) for t in terms if t.strip()]
    def is_brand(q: str) -> bool:
        squashed = STOP_FOR_BRAND.sub("", q.lower())
        return any(k and k in squashed for k in keys)
    return is_brand


# ---------------------------------------------------------------- statistics

def wilson(k: float, n: float):
    if not n:
        return None, None
    k = min(max(k, 0.0), n)
    p = k / n
    denom = 1 + Z * Z / n
    centre = (p + Z * Z / (2 * n)) / denom
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def change_z(cur: float, prev: float, ratio: float) -> float:
    """z score for cur vs prev counts, given the ratio of period lengths (cur days / prev days)."""
    n = cur + prev
    if n <= 0:
        return 0.0
    p0 = ratio / (1 + ratio)
    sd = math.sqrt(n * p0 * (1 - p0))
    return (cur - n * p0) / sd if sd else 0.0


def scaled_min(rows: list[dict], scale: tuple, explicit: int | None) -> int:
    if explicit:
        return explicit
    share, floor, ceiling = scale
    total = sum(r["impressions"] for r in rows)
    return int(min(ceiling, max(floor, math.ceil(total * share))))


def pct_change(cur, prev):
    if cur is None or prev in (None, 0):
        return None
    return (cur - prev) / prev


# ---------------------------------------------------------------- analysis

def period_dates(rows_by_dims: dict, start: str | None, end: str | None):
    if start and end:
        return dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    dated = rows_by_dims.get(("date",))
    if dated:
        days = []
        for r in dated[0]:
            try:
                days.append(dt.date.fromisoformat(r["date"][:10]))
            except ValueError:
                pass
        if days:
            return min(days), max(days)
    return None, None


def totals(rows_by_dims: dict):
    for dims, label in ((("date",), "daily totals"), ((), "property totals"), (("page",), "page rows"),
                        (("query",), "query rows"), (("query", "page"), "query and page rows")):
        if dims in rows_by_dims:
            rows = rows_by_dims[dims][0]
            c = sum(r["clicks"] for r in rows)
            i = sum(r["impressions"] for r in rows)
            pw = sum(r["impressions"] for r in rows if r["position"] is not None)
            pos = sum(r["position"] * r["impressions"] for r in rows if r["position"] is not None) / pw if pw else None
            complete = dims in (("date",), ())
            return {"clicks": c, "impressions": i, "ctr": c / i if i else None, "position": pos,
                    "source": label, "complete": complete}
    return None


def site_curve(rows: list[dict]):
    """Median CTR per rounded position 1..10 among non-brand rows with enough impressions."""
    buckets: dict = {}
    for r in rows:
        if r["position"] is None or r["position"] > 10.5 or r["impressions"] < CURVE_MIN_ROW_IMPRESSIONS:
            continue
        b = min(10, max(1, round(r["position"])))
        buckets.setdefault(b, []).append(r)
    return buckets


def expected_ctr(buckets: dict, position: float, page: str):
    b = min(10, max(1, round(position)))
    peers = [r for r in buckets.get(b, []) if r.get("page", "") != page or not page]
    if len(peers) >= CURVE_MIN_ROWS and sum(r["impressions"] for r in peers) >= CURVE_MIN_IMPRESSIONS:
        return statistics.median(r["clicks"] / r["impressions"] for r in peers), "site"
    return CTR_BASELINE[b], "built-in"


def analyze(args) -> dict:
    notes = []
    cur = collect(args.current, args.dimensions)
    prev = collect(args.previous or [], args.dimensions)
    # A compare export passed as --current carries the previous period too.
    cur_tables = cur["current"]
    prev_tables = prev["current"] if args.previous else {}
    for dims, (rows, sources) in cur["previous"].items():
        bucket = prev_tables.setdefault(dims, ([], []))
        bucket[0].extend(rows)
        bucket[1].extend(sources)
    if not cur_tables:
        return {"error": "no usable rows found in the current files"}

    is_brand = brand_matcher(args.brand)
    if not args.brand:
        notes.append("no brand terms given, so brand searches are mixed into the opportunity lists")

    c_start, c_end = period_dates(cur_tables, args.start, args.end)
    p_start, p_end = period_dates(prev_tables, args.previous_start, args.previous_end) if prev_tables else (None, None)
    windows = {"current": [c_start, c_end], "previous": [p_start, p_end]}
    ratio = 1.0
    if c_start and p_start:
        ratio = ((c_end - c_start).days + 1) / ((p_end - p_start).days + 1)
        if abs(ratio - 1) > 0.05:
            notes.append(f"the periods differ in length ({(c_end - c_start).days + 1} vs {(p_end - p_start).days + 1} "
                         "days); changes are judged against that ratio")
    elif prev_tables:
        notes.append("period dates unknown; changes assume the two periods are the same length")

    def overlaps_bug(a, b):
        return bool(a and b and a <= BUG_END and b >= BUG_START)
    cur_bug, prev_bug = overlaps_bug(c_start, c_end), overlaps_bug(p_start, p_end)
    impressions_comparable = True
    if cur_bug or prev_bug:
        notes.append(f"{'the current period' if cur_bug else 'the previous period'}"
                     f"{' and the previous period' if cur_bug and prev_bug else ''} overlaps {BUG_START} to {BUG_END}, "
                     "when Google over-reported impressions (and so CTR and position). Clicks are unaffected.")
        if prev_tables and cur_bug != prev_bug:
            impressions_comparable = False
            notes.append("only one period overlaps that window, so impressions, CTR, and position aren't compared "
                         "between the periods; declines are judged on clicks alone")
    if not c_start:
        notes.append("dates unknown; give --start and --end so the known Search Console data problems can be checked")
    elif p_start and p_start < AI_MODE_FROM <= (c_end or p_end):
        notes.append(f"AI Mode clicks and impressions count toward Search Console totals from {AI_MODE_FROM}, with no "
                     "filter to separate them")

    qp = cur_tables.get(("query", "page"), ([], []))[0]
    top_url_only = any("[top URL only]" in src for src in cur_tables.get(("query", "page"), ([], []))[1])
    if top_url_only:
        notes.append("these rows give one URL per query (the top one), so each query's totals sit on that URL and "
                     "overlapping pages can't be measured; queries with more than one ranking URL are listed as "
                     "possible overlaps")
    qrows = cur_tables.get(("query",), ([], []))[0]
    prows = cur_tables.get(("page",), ([], []))[0]
    qp_prev = prev_tables.get(("query", "page"), ([], []))[0]
    q_prev = prev_tables.get(("query",), ([], []))[0]
    p_prev = prev_tables.get(("page",), ([], []))[0]
    have = {"query_page": bool(qp) and not top_url_only, "query": bool(qrows), "page": bool(prows),
            "date": ("date",) in cur_tables, "previous": bool(prev_tables)}
    if not qp:
        notes.append("no query-and-page rows, so CTR gaps and close-to-top items can't be tied to pages, and "
                     "overlapping pages can't be found. The Search Console export can't give these; a connector "
                     "or the API can.")

    # Rows used for query-level lists: query+page if available, else query rows.
    base_rows = qp or qrows
    nonbrand = [r for r in base_rows if not is_brand(r.get("query", ""))]
    pos_min = scaled_min(base_rows, POSITION_MIN, args.min_impressions)
    ctr_min = scaled_min(base_rows, CTR_MIN, args.min_impressions)

    # Overview.
    t_cur, t_prev = totals(cur_tables), totals(prev_tables) if prev_tables else None
    overview = {"current": t_cur, "previous": t_prev}
    query_clicks_src = qrows or qp
    if t_cur and query_clicks_src:
        qc = sum(r["clicks"] for r in query_clicks_src)
        brand_c = sum(r["clicks"] for r in query_clicks_src if is_brand(r.get("query", "")))
        overview["brand_share_of_query_clicks"] = brand_c / qc if qc and args.brand else None
        overview["query_clicks"] = qc
        if t_cur["complete"] and t_cur["clicks"]:
            overview["clicks_without_query"] = max(0.0, 1 - qc / t_cur["clicks"])
    if t_cur and not t_cur["complete"]:
        notes.append(f"totals are summed from {t_cur['source']}, which leave out hidden queries; add daily totals "
                     "(the Dates tab, or a pull by date) for complete totals")

    # Weekly change in daily data.
    weekly = None
    if ("date",) in cur_tables:
        days = sorted((r["date"][:10], r["clicks"]) for r in cur_tables[("date",)][0])
        if len(days) >= 14:
            sums = [(days[i][0], sum(c for _, c in days[i - 6:i + 1])) for i in range(6, len(days))]
            biggest = None
            for i in range(7, len(sums)):
                a, b = sums[i - 7][1], sums[i][1]
                change = (b - a) / a if a else None
                if change is not None and (biggest is None or change < biggest["change"]):
                    biggest = {"week_ending": sums[i][0], "clicks": b, "prior_week_clicks": a, "change": change}
            weekly = biggest

    # CTR gaps.
    curve = site_curve(nonbrand)
    curve_info = {}
    for b in range(1, 11):
        rows_b = curve.get(b, [])
        own = len(rows_b) >= CURVE_MIN_ROWS and sum(r["impressions"] for r in rows_b) >= CURVE_MIN_IMPRESSIONS
        curve_info[b] = {"rows": len(rows_b),
                         "ctr": statistics.median(r["clicks"] / r["impressions"] for r in rows_b) if own else CTR_BASELINE[b],
                         "source": "site" if own else "built-in"}
    gaps = []
    for r in nonbrand:
        if r["position"] is None or r["position"] > 10.5 or r["impressions"] < ctr_min:
            continue
        exp, src = expected_ctr(curve, r["position"], r.get("page", ""))
        lo, hi = wilson(r["clicks"], r["impressions"])
        if r["ctr"] < exp * CTR_GAP_RATIO and hi < exp:
            gaps.append({**r, "expected_ctr": exp, "expected_source": src, "ctr_low": lo, "ctr_high": hi,
                         "missing_clicks": r["impressions"] * exp - r["clicks"],
                         "band": "top 3" if r["position"] < 3.5 else "page one"})
    gaps.sort(key=lambda g: -g["missing_clicks"])
    gap_pages = group_by_page(gaps, "missing_clicks")

    # Close to the top.
    gap_keys = {(g.get("query"), g.get("page")) for g in gaps}
    close = []
    for r in nonbrand:
        if r["position"] is None or not (3.5 < r["position"] <= 20.5) or r["impressions"] < pos_min:
            continue
        close.append({**r, "band": "lower page one" if r["position"] <= 10.5 else "page two",
                      "also_ctr_gap": (r.get("query"), r.get("page")) in gap_keys})
    close.sort(key=lambda r: -r["impressions"])
    close_pages = group_by_page(close, "impressions")

    # Buried.
    buried = sorted([r for r in nonbrand if r["position"] is not None and r["position"] > 20.5
                     and r["impressions"] >= pos_min], key=lambda r: -r["impressions"])

    # Overlap.
    overlap = []
    if qp:
        by_q: dict = {}
        for r in nonbrand:
            by_q.setdefault(r["query"], []).append(r)
        for q, rows in by_q.items():
            impr = sum(r["impressions"] for r in rows)
            if impr < ctr_min or len(rows) < 2:
                continue
            shares = sorted(rows, key=lambda r: -r["impressions"])
            sharing = [r for r in shares if r["impressions"] / impr >= OVERLAP_MIN_SHARE]
            if len(sharing) < 2:
                continue
            best = min(sharing, key=lambda r: r["position"] if r["position"] is not None else 99)
            top_click_share = max(r["clicks"] for r in rows) / max(1.0, sum(r["clicks"] for r in rows))
            if best["position"] is not None and best["position"] <= 3 and top_click_share >= 0.8:
                continue  # one page clearly wins; the other is a minor extra listing
            overlap.append({"query": q, "impressions": impr, "clicks": sum(r["clicks"] for r in rows),
                            "pages": [{"page": r["page"], "impressions": r["impressions"], "clicks": r["clicks"],
                                       "position": r["position"], "share": r["impressions"] / impr}
                                      for r in sharing]})
    overlap.sort(key=lambda o: -o["impressions"])
    possible_overlap = []
    if top_url_only:
        possible_overlap = sorted([{"query": r["query"], "page": r["page"], "impressions": r["impressions"],
                                    "urls": r["urls_count"]} for r in nonbrand
                                   if r.get("urls_count", 0) >= 2 and r["impressions"] >= ctr_min],
                                  key=lambda o: -o["impressions"])
        overlap = []

    # Declines and gains.
    page_cur = prows or aggregate(qp, "page")
    page_prev = p_prev or aggregate(qp_prev, "page")
    page_changes = compare(page_cur, page_prev, "page", ratio, impressions_comparable) if page_prev else []
    q_cur_rows = [r for r in (qrows or aggregate(qp, "query")) if not is_brand(r.get("query", ""))]
    q_prev_rows = [r for r in (q_prev or aggregate(qp_prev, "query")) if not is_brand(r.get("query", ""))]
    query_changes = compare(q_cur_rows, q_prev_rows, "query", ratio, impressions_comparable) if q_prev_rows else []
    declines = [c for c in page_changes if c["significant"] and c["change"] < 0]
    gains = [c for c in page_changes if c["significant"] and c["change"] > 0]
    declines.sort(key=lambda c: c["change"])
    gains.sort(key=lambda c: -c["change"])
    if qp and qp_prev:
        for d in declines:
            d["queries"] = query_losses(d["page"], qp, qp_prev, ratio)
    q_declines = sorted([c for c in query_changes if c["significant"] and c["change"] < 0], key=lambda c: c["change"])

    # Top pages.
    total_clicks = t_cur["clicks"] if t_cur else None
    prev_by_page = {r["page"]: r for r in page_prev}
    top_pages = []
    for r in sorted(page_cur, key=lambda r: -r["clicks"])[:args.top]:
        pr = prev_by_page.get(r["page"])
        top_pages.append({**r, "share": r["clicks"] / total_clicks if total_clicks else None,
                          "prev_clicks": pr["clicks"] if pr else None})

    return {
        "windows": {k: [d.isoformat() if d else None for d in v] for k, v in windows.items()},
        "have": have, "notes": notes, "overview": overview, "weekly_drop": weekly,
        "thresholds": {"position_list_min_impressions": pos_min, "ctr_list_min_impressions": ctr_min,
                       "ctr_gap_ratio": CTR_GAP_RATIO, "decline_min_clicks": DECLINE_MIN_CLICKS,
                       "overlap_min_share": OVERLAP_MIN_SHARE},
        "ctr_curve": curve_info,
        "ctr_gaps": gaps[:args.top * 2], "ctr_gap_pages": gap_pages[:args.top],
        "close_to_top": close[:args.top * 2], "close_pages": close_pages[:args.top],
        "buried": buried[:args.top],
        "overlap": overlap[:args.top], "possible_overlap": possible_overlap[:args.top],
        "page_declines": declines[:args.top], "page_gains": gains[:args.top], "query_declines": q_declines[:args.top],
        "top_pages": top_pages,
        "counts": {"ctr_gaps": len(gaps), "close_to_top": len(close), "buried": len(buried), "overlap": len(overlap),
                   "page_declines": len(declines), "page_gains": len(gains), "query_declines": len(q_declines),
                   "rows_query_page": len(qp), "rows_query": len(qrows), "rows_page": len(prows)},
    }


def aggregate(rows: list[dict], dim: str) -> list[dict]:
    if not rows:
        return []
    return merge([{dim: r.get(dim, ""), "clicks": r["clicks"], "impressions": r["impressions"],
                   "position": r["position"]} for r in rows if r.get(dim)], (dim,))


def group_by_page(items: list[dict], weight: str) -> list[dict]:
    pages: dict = {}
    for it in items:
        page = it.get("page") or ""
        if not page:
            continue
        p = pages.setdefault(page, {"page": page, "missing_clicks": 0.0, "impressions": 0.0, "queries": []})
        p["impressions"] += it["impressions"]
        p["missing_clicks"] += it.get("missing_clicks", 0.0)
        p["queries"].append(it.get("query", ""))
    return sorted(pages.values(), key=lambda p: -p[weight])


def compare(cur_rows, prev_rows, dim, ratio, impressions_comparable) -> list[dict]:
    cur_by = {r[dim]: r for r in cur_rows}
    prev_by = {r[dim]: r for r in prev_rows}
    out = []
    for key in set(cur_by) | set(prev_by):
        c, p = cur_by.get(key), prev_by.get(key)
        cc, pc = (c["clicks"] if c else 0.0), (p["clicks"] if p else 0.0)
        if max(cc, pc) < DECLINE_MIN_CLICKS:
            continue
        z = change_z(cc, pc, ratio)
        item = {dim: key, "clicks": cc, "prev_clicks": pc, "change": cc - pc * ratio,
                "change_pct": (cc - pc * ratio) / (pc * ratio) if pc else None, "z": z, "significant": abs(z) >= Z,
                "impressions": c["impressions"] if c else 0.0, "prev_impressions": p["impressions"] if p else 0.0,
                "position": c["position"] if c else None, "prev_position": p["position"] if p else None,
                "ctr": c["ctr"] if c else None, "prev_ctr": p["ctr"] if p else None}
        item["cause"] = cause(item, ratio, impressions_comparable)
        out.append(item)
    return out


def cause(item, ratio, impressions_comparable) -> str:
    if item["change"] >= 0:
        return ""
    if not item["clicks"]:
        return "no clicks now: check the page still exists, is indexable, and wasn't redirected"
    if not impressions_comparable:
        return "clicks only (impressions not comparable across these periods)"
    pos, ppos = item["position"], item["prev_position"]
    impr_change = pct_change(item["impressions"], item["prev_impressions"] * ratio if item["prev_impressions"] else None)
    ctr_change = pct_change(item["ctr"], item["prev_ctr"])
    if pos is not None and ppos is not None and pos - ppos >= 1.0:
        return f"rankings fell (position {ppos:.1f} to {pos:.1f})"
    if impr_change is not None and impr_change <= -0.2:
        return f"fewer impressions ({impr_change:+.0%}) at a similar position: less demand, or fewer queries show it"
    if ctr_change is not None and ctr_change <= -0.2:
        return (f"fewer clicks per impression ({ctr_change:+.0%}) at a similar position: results-page changes, "
                "AI answers, or the title and snippet")
    return "mixed: no single cause stands out"


def query_losses(page, qp, qp_prev, ratio, limit=5) -> list[dict]:
    cur = {r["query"]: r for r in qp if r.get("page") == page}
    prev = {r["query"]: r for r in qp_prev if r.get("page") == page}
    rows = []
    for q in set(cur) | set(prev):
        c, p = cur.get(q), prev.get(q)
        change = (c["clicks"] if c else 0.0) - (p["clicks"] if p else 0.0) * ratio
        if change < 0:
            rows.append({"query": q, "clicks": c["clicks"] if c else 0.0, "prev_clicks": p["clicks"] if p else 0.0,
                         "change": change, "position": c["position"] if c else None,
                         "prev_position": p["position"] if p else None})
    return sorted(rows, key=lambda r: r["change"])[:limit]


# ---------------------------------------------------------------- output

def f0(x):
    return "MISSING" if x is None else f"{x:,.0f}"


def fp(x, d=1):
    return "MISSING" if x is None else f"{x * 100:.{d}f}%"


def fpos(x):
    return "" if x is None else f"{x:.1f}"


def fchg(x):
    return "" if x is None else f"{x:+.0%}"


def short(url: str) -> str:
    s = urlsplit(url)
    return (s.path or "/") + (f"?{s.query}" if s.query else "") if s.netloc else url


def markdown(res: dict) -> str:
    w = res["windows"]
    out = ["# Search Console analysis", ""]
    out.append(f"**Current period:** {w['current'][0] or 'MISSING'} to {w['current'][1] or 'MISSING'}"
               + (f". **Previous period:** {w['previous'][0] or 'MISSING'} to {w['previous'][1] or 'MISSING'}"
                  if res["have"]["previous"] else ". No previous period given."))
    out.append("")
    ov = res["overview"]
    c, p = ov.get("current"), ov.get("previous")
    if c:
        out += ["## Overview", "", "| Metric | Current | Previous | Change |", "|---|---|---|---|"]
        for label, key, fmt in (("Clicks", "clicks", f0), ("Impressions", "impressions", f0), ("CTR", "ctr", fp),
                                ("Average position", "position", fpos)):
            pv = p.get(key) if p else None
            chg = ""
            if p and pv:
                chg = f"{c[key] - pv:+.1f}" if key == "position" else fchg(pct_change(c[key], pv))
            out.append(f"| {label} | {fmt(c.get(key))} | {fmt(pv) if p else ''} | {chg} |")
        out.append("")
        out.append(f"Totals from {c['source']}" + ("" if c["complete"] else " (incomplete: hidden queries left out)")
                   + ".")
        if ov.get("brand_share_of_query_clicks") is not None:
            out.append(f"Brand searches: {fp(ov['brand_share_of_query_clicks'], 0)} of clicks that have a query.")
        if ov.get("clicks_without_query") is not None:
            out.append(f"Clicks with no query shown (hidden by Google): {fp(ov['clicks_without_query'], 0)}.")
        if res["weekly_drop"] and res["weekly_drop"]["change"] < -0.15:
            wd = res["weekly_drop"]
            out.append(f"Biggest week-over-week drop: week ending {wd['week_ending']}, {f0(wd['clicks'])} clicks vs "
                       f"{f0(wd['prior_week_clicks'])} the week before ({fchg(wd['change'])}).")
        out.append("")
    if res["notes"]:
        out += ["## Data notes", ""] + [f"- {n}" for n in res["notes"]] + [""]
    th = res["thresholds"]

    out += ["## CTR gaps (titles and snippets)", "",
            f"Non-brand queries on page one with at least {th['ctr_list_min_impressions']} impressions whose CTR is "
            f"under {th['ctr_gap_ratio']}x the site's typical CTR at that position, with the whole 95% range below it. "
            f"{res['counts']['ctr_gaps']} found.", ""]
    if res["ctr_gap_pages"]:
        out += ["| Page | Clicks missing vs typical | Impressions | Queries |", "|---|---|---|---|"]
        for pg in res["ctr_gap_pages"]:
            out.append(f"| {short(pg['page'])} | {f0(pg['missing_clicks'])} | {f0(pg['impressions'])} | "
                       f"{'; '.join(pg['queries'][:4])} |")
        out.append("")
    if res["ctr_gaps"]:
        out += ["| Query | Page | Position | Impr. | CTR (95% range) | Typical at that position |",
                "|---|---|---|---|---|---|"]
        for g in res["ctr_gaps"]:
            out.append(f"| {g.get('query', '')} | {short(g.get('page', ''))} | {fpos(g['position'])} | "
                       f"{f0(g['impressions'])} | {fp(g['ctr'])} ({fp(g['ctr_low'])} to {fp(g['ctr_high'])}) | "
                       f"{fp(g['expected_ctr'])} ({g['expected_source']}) |")
        out.append("")

    out += ["## Close to the top (positions 4 to 20)", "",
            f"Non-brand queries with at least {th['position_list_min_impressions']} impressions, by impressions. "
            f"{res['counts']['close_to_top']} found.", ""]
    if res["close_pages"]:
        out += ["| Page | Impressions in this band | Queries |", "|---|---|---|"]
        for pg in res["close_pages"]:
            out.append(f"| {short(pg['page'])} | {f0(pg['impressions'])} | {'; '.join(pg['queries'][:5])} |")
        out.append("")
    if res["close_to_top"]:
        out += ["| Query | Page | Band | Position | Impr. | Clicks | Also a CTR gap |", "|---|---|---|---|---|---|---|"]
        for r in res["close_to_top"]:
            out.append(f"| {r.get('query', '')} | {short(r.get('page', ''))} | {r['band']} | {fpos(r['position'])} | "
                       f"{f0(r['impressions'])} | {f0(r['clicks'])} | {'yes' if r['also_ctr_gap'] else ''} |")
        out.append("")

    if res["have"]["previous"]:
        out += ["## Declining pages", "",
                f"Pages that had at least {th['decline_min_clicks']} clicks and lost more than normal variation "
                f"explains (z of -1.96 or lower). {res['counts']['page_declines']} found.", ""]
        if res["page_declines"]:
            out += ["| Page | Clicks now | Before | Change | Position now (before) | Likely cause | Queries losing most |",
                    "|---|---|---|---|---|---|---|"]
            for d in res["page_declines"]:
                qs = "; ".join(f"{q['query']} ({q['change']:+.0f})" for q in d.get("queries", [])[:3])
                out.append(f"| {short(d['page'])} | {f0(d['clicks'])} | {f0(d['prev_clicks'])} | {fchg(d['change_pct'])} | "
                           f"{fpos(d['position'])} ({fpos(d['prev_position'])}) | {d['cause']} | {qs} |")
            out.append("")
        if res["query_declines"]:
            out += ["**Declining non-brand queries:**", "", "| Query | Clicks now | Before | Change | Position now (before) | Likely cause |",
                    "|---|---|---|---|---|---|"]
            for d in res["query_declines"]:
                out.append(f"| {d['query']} | {f0(d['clicks'])} | {f0(d['prev_clicks'])} | {fchg(d['change_pct'])} | "
                           f"{fpos(d['position'])} ({fpos(d['prev_position'])}) | {d['cause']} |")
            out.append("")
        if res["page_gains"]:
            out += ["**Growing pages:** " + "; ".join(f"{short(g['page'])} ({f0(g['prev_clicks'])} to {f0(g['clicks'])})"
                                                     for g in res["page_gains"][:8]), ""]

    if res["have"]["query_page"]:
        out += ["## Overlapping pages", "",
                f"Non-brand queries where two or more pages each get at least {th['overlap_min_share']:.0%} of the "
                f"impressions and no page clearly wins. {res['counts']['overlap']} found.", ""]
        for o in res["overlap"]:
            pages = "; ".join(f"{short(pg['page'])} ({pg['share']:.0%} of impr., pos. {fpos(pg['position'])}, "
                              f"{f0(pg['clicks'])} clicks)" for pg in o["pages"])
            out.append(f"- **{o['query']}** ({f0(o['impressions'])} impr., {f0(o['clicks'])} clicks): {pages}")
        out.append("")

    if res.get("possible_overlap"):
        out += ["## Possible overlapping pages", "",
                "Queries where more than one of the site's URLs ranks; only the top URL is in this data.", ""]
        for o in res["possible_overlap"]:
            out.append(f"- **{o['query']}** ({f0(o['impressions'])} impr.): {o['urls']:.0f} URLs, top is {short(o['page'])}")
        out.append("")

    out += ["## Buried (best position below 20)", "",
            f"Non-brand queries with at least {th['position_list_min_impressions']} impressions. "
            f"{res['counts']['buried']} found.", ""]
    if res["buried"]:
        out += ["| Query | Page | Position | Impr. |", "|---|---|---|---|"]
        for r in res["buried"]:
            out.append(f"| {r.get('query', '')} | {short(r.get('page', ''))} | {fpos(r['position'])} | {f0(r['impressions'])} |")
        out.append("")

    if res["top_pages"]:
        out += ["## Top pages", "", "| Page | Clicks | Share of all clicks | Before | Position |", "|---|---|---|---|---|"]
        for r in res["top_pages"]:
            out.append(f"| {short(r['page'])} | {f0(r['clicks'])} | {fp(r['share'], 0) if r['share'] is not None else ''} | "
                       f"{f0(r['prev_clicks']) if r['prev_clicks'] is not None else ''} | {fpos(r['position'])} |")
        out.append("")

    out += ["## Typical CTR by position used", "", "| Position | CTR | Source | Rows |", "|---|---|---|---|"]
    for b, info in res["ctr_curve"].items():
        out.append(f"| {b} | {fp(info['ctr'])} | {info['source']} | {info['rows']} |")
    out += ["", "\"site\" is the median CTR of the site's own non-brand rows at that position; \"built-in\" is a "
            "general benchmark used when the site has too few rows there.", ""]
    return "\n".join(out)


def summary(res: dict) -> None:
    c = res["overview"].get("current") or {}
    w = res["windows"]
    print(f"Current {w['current'][0] or '?'} to {w['current'][1] or '?'}: {f0(c.get('clicks'))} clicks, "
          f"{f0(c.get('impressions'))} impressions, CTR {fp(c.get('ctr'))} ({c.get('source', 'no totals')})")
    for n in res["notes"]:
        print(f"  note: {n}")
    k = res["counts"]
    print(f"Rows: {k['rows_query_page']} query+page, {k['rows_query']} query, {k['rows_page']} page")
    print(f"Found: {k['ctr_gaps']} CTR gaps, {k['close_to_top']} close to the top, {k['page_declines']} declining "
          f"pages, {k['query_declines']} declining queries, {k['overlap']} overlapping queries, {k['buried']} buried")
    for pg in res["ctr_gap_pages"][:5]:
        print(f"  CTR gap: {short(pg['page'])}: {f0(pg['missing_clicks'])} clicks missing vs typical")
    for d in res["page_declines"][:5]:
        print(f"  decline: {short(d['page'])}: {f0(d['prev_clicks'])} to {f0(d['clicks'])}; {d['cause']}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--current", nargs="+", required=True)
    ap.add_argument("--previous", nargs="+")
    ap.add_argument("--brand", default="")
    ap.add_argument("--dimensions")
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--previous-start")
    ap.add_argument("--previous-end")
    ap.add_argument("--min-impressions", type=int)
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--markdown")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    args.brand = [b.strip() for b in args.brand.split(",") if b.strip()]
    args.dimensions = [d.strip() for d in args.dimensions.split(",")] if args.dimensions else None

    res = analyze(args)
    if "error" in res:
        print(json.dumps(res) if args.json else f"error: {res['error']}")
        return 2
    if args.markdown:
        Path(args.markdown).parent.mkdir(parents=True, exist_ok=True)
        Path(args.markdown).write_text(markdown(res), encoding="utf-8")
    if args.json:
        print(json.dumps(res, indent=2, default=str))
    else:
        summary(res)
        if args.markdown:
            print(f"\nwrote {args.markdown}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
