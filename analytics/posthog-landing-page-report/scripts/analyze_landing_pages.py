"""Build a landing page report from PostHog session and conversion data.

Reads the results of the queries in references/posthog-queries.md, for a
current period and (optionally) the period before, and reports:

  overview        sessions, visitors, bounce rate, time per session, pages per
                  session, and conversions, against the previous period
  landing pages   the same per landing page, with the change from before, how
                  far people scroll (if captured), and how each page's
                  conversion rate compares with the site's other landing pages
  channels        sessions and conversions by channel, site-wide and per page
  stands out      pages whose traffic, conversion rate, or bounce rate changed
                  beyond normal variation; pages converting clearly above or below
                  the rest; busy pages with no conversions; new and gone pages
  checks          signs of broken tracking: no conversions, days with none after
                  steady conversions, sessions with no landing page

Every number is computed here. "Clearly" and "beyond normal variation" mean a
95% test: a Wilson interval for a page against the other pages, a two-proportion
z test for rate changes, and a conditional binomial test for session counts.

Inputs: query results saved as files, in any of these shapes. The script
tells the tables apart by their column names (the names the reference queries
use):
  - PostHog query JSON: {"columns": [...], "results": [[...], ...]}
  - a list of rows as objects
  - CSV, as the PostHog SQL editor downloads it

  landing_page, sessions, ...              per landing page
  landing_page, channel, sessions, ...     per landing page and channel
  landing_page, converted_sessions         conversions per landing page (channel optional)
  day, sessions / day, converted_sessions  per day
  landing_page, avg_max_scroll             scroll depth per page
  sessions, visitors, ... (no page)        site totals

Usage:
  python3 analyze_landing_pages.py --current FILE [FILE ...] [--previous FILE ...]
      [--start YYYY-MM-DD --end YYYY-MM-DD]
      [--previous-start YYYY-MM-DD --previous-end YYYY-MM-DD]
      [--conversion "signup form submitted"] [--min-sessions 30] [--top 25]
      [--markdown REPORT.md] [--json]

Exit code 2 when no landing page rows were found.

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
import sys
from pathlib import Path

Z = 1.96
MIN_SESSIONS = 30          # a page needs this many sessions to be listed or judged
MIN_CHANGE = 0.20          # traffic changes smaller than this aren't listed, even when significant
EXPECTED_FLOOR = 5         # "no conversions" is flagged when the site's rate predicts at least this many
ZERO_DAYS = 3              # this many days in a row with no conversions, after steady conversions, is flagged

ALIASES = {
    "landing_page": ["landing_page", "$entry_pathname", "entry_pathname", "entry path", "landing page", "path", "page"],
    "channel": ["channel", "$channel_type", "channel_type", "channel type"],
    "day": ["day", "date"],
    "sessions": ["sessions", "session_count", "count()", "count"],
    "visitors": ["visitors", "uniq(distinct_id)", "unique_visitors"],
    "bounces": ["bounces", "bounced_sessions"],
    "duration_sum": ["duration_sum", "total_duration", "sum_duration"],
    "pageviews": ["pageviews", "pageview_count", "sum_pageviews"],
    "converted_sessions": ["converted_sessions", "conversions", "converted"],
    "avg_max_scroll": ["avg_max_scroll", "scroll", "avg_scroll"],
    "scroll_views": ["scroll_views", "pageleaves"],
}
METRICS = ["sessions", "visitors", "bounces", "duration_sum", "pageviews", "converted_sessions", "avg_max_scroll",
           "scroll_views"]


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


def num(v) -> float | None:
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        return float(v)
    if isinstance(v, (int, float)):
        return float(v)
    s = re.sub(r"[^\d.\-eE]", "", str(v))
    try:
        return float(s) if s not in ("", "-", ".") else None
    except ValueError:
        return None


def canonical(col: str) -> str | None:
    c = str(col).strip().lower()
    for key, names in ALIASES.items():
        if c in names:
            return key
    return None


def records_from(path: str) -> list[dict]:
    text = decode(Path(path).read_bytes())
    if text.lstrip().startswith(("{", "[")):
        data = json.loads(text)
        if isinstance(data, dict):
            for key in ("results", "result", "rows", "data"):
                if key in data:
                    rows = data[key]
                    break
            else:
                rows = [data]
            cols = data.get("columns")
            if cols and rows and isinstance(rows[0], list):
                return [dict(zip(cols, r)) for r in rows]
            return [r for r in rows if isinstance(r, dict)]
        if data and isinstance(data[0], dict):
            return data
        return []
    table = list(csv.reader(io.StringIO(text), delimiter=max((",", "\t", ";"), key=text[:2000].count)))
    if not table:
        return []
    header = table[0]
    return [{header[i]: (r[i] if i < len(r) else "") for i in range(len(header))} for r in table[1:] if any(r)]


def classify(recs: list[dict]) -> tuple[str, list[dict]] | tuple[None, list]:
    if not recs:
        return None, []
    mapping = {col: canonical(col) for col in recs[0]}
    keys = set(v for v in mapping.values() if v)
    rows = []
    for r in recs:
        row = {}
        for col, key in mapping.items():
            if not key:
                continue
            row[key] = num(r[col]) if key in METRICS else ("" if r[col] is None else str(r[col]).strip())
        rows.append(row)
    if "landing_page" in keys and "avg_max_scroll" in keys:
        return "scroll", rows
    if "landing_page" in keys and "converted_sessions" in keys and "sessions" not in keys:
        return ("conv_channels" if "channel" in keys else "conversions"), rows
    if "landing_page" in keys and "channel" in keys and "sessions" in keys:
        return "channels", rows
    if "landing_page" in keys and "sessions" in keys:
        return "pages", rows
    if "day" in keys and ("sessions" in keys or "converted_sessions" in keys):
        return "daily", rows
    if "channel" in keys and "sessions" in keys:
        return "site_channels", rows
    if "sessions" in keys or "visitors" in keys:
        return "totals", rows
    return None, rows


def norm_page(p: str) -> str:
    p = (p or "").strip()
    if not p or p.lower() in ("null", "none", "(none)"):
        return "(unknown)"
    p = p.split("?")[0].split("#")[0]
    if len(p) > 1 and p.endswith("/"):
        p = p.rstrip("/") or "/"
    return p


def load(files: list[str], notes: list[str]) -> dict:
    tables: dict = {}
    for f in files or []:
        kind, rows = classify(records_from(f))
        if not kind:
            notes.append(f"couldn't tell what {Path(f).name} holds; check its column names against the reference")
            continue
        tables.setdefault(kind, []).extend(rows)
    return tables


def by_page(rows: list[dict], merged: set) -> dict:
    out: dict = {}
    for r in rows:
        raw = r.get("landing_page", "")
        p = norm_page(raw)
        if raw and p != raw.strip() and p != "(unknown)":
            merged.add(p)
        e = out.setdefault(p, {m: 0.0 for m in METRICS})
        for m in METRICS:
            if r.get(m) is not None and m != "avg_max_scroll":
                e[m] += r[m]
                e["_has_" + m] = True
    return out


def add_conversions(tables: dict, page_map: dict) -> None:
    """Conversions per page: the per-page table if there is one, else the per-page-and-channel table summed."""
    rows = tables.get("conversions") or tables.get("conv_channels") or []
    for r in rows:
        e = page_map.setdefault(norm_page(r.get("landing_page", "")), {m: 0.0 for m in METRICS})
        e["converted_sessions"] += r.get("converted_sessions") or 0.0


# ---------------------------------------------------------------- statistics

def wilson(k, n):
    if not n:
        return None, None
    k = min(max(k, 0.0), n)
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def two_prop_z(k1, n1, k2, n2) -> float:
    if not n1 or not n2:
        return 0.0
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return ((k1 / n1) - (k2 / n2)) / se if se else 0.0


def count_z(cur, prev, ratio) -> float:
    n = cur + prev
    if n <= 0:
        return 0.0
    p0 = ratio / (1 + ratio)
    sd = math.sqrt(n * p0 * (1 - p0))
    return (cur - n * p0) / sd if sd else 0.0


def rate(k, n):
    return k / n if n else None


# ---------------------------------------------------------------- analysis

def summarize(e: dict) -> dict:
    s = e.get("sessions", 0.0)
    out = {"sessions": s, "visitors": e.get("visitors") or None, "converted": e.get("converted_sessions", 0.0),
           "bounce_rate": rate(e.get("bounces", 0.0), s) if e.get("_has_bounces") else None,
           "avg_duration": rate(e.get("duration_sum", 0.0), s) if e.get("_has_duration_sum") else None,
           "pages_per_session": rate(e.get("pageviews", 0.0), s) if e.get("_has_pageviews") else None,
           "bounces": e.get("bounces", 0.0)}
    out["cr"] = rate(out["converted"], s)
    if e.get("_scroll_w"):
        sc = e["_scroll_sum"] / e["_scroll_w"]
        out["scroll"] = sc / 100 if sc > 1.5 else sc
    else:
        out["scroll"] = None
    return out


def analyze(args) -> dict:
    notes = []
    cur = load(args.current, notes)
    prev = load(args.previous, notes) if args.previous else {}
    if "pages" not in cur:
        return {"error": "no landing page rows (landing_page and sessions columns) in the current files"}
    merged: set = set()
    pages = by_page(cur["pages"], merged)
    pages_prev = by_page(prev.get("pages", []), merged)
    have_conv = "conversions" in cur or "conv_channels" in cur
    add_conversions(cur, pages)
    add_conversions(prev, pages_prev)
    for r in cur.get("scroll", []):
        e = pages.setdefault(norm_page(r.get("landing_page", "")), {m: 0.0 for m in METRICS})
        w = r.get("scroll_views") or 1.0
        e["_scroll_sum"] = e.get("_scroll_sum", 0.0) + (r.get("avg_max_scroll") or 0.0) * w
        e["_scroll_w"] = e.get("_scroll_w", 0.0) + w
    if merged:
        notes.append(f"{len(merged)} landing page(s) were merged across trailing slashes or query strings, such as "
                     f"{sorted(merged)[0]}")
    if not have_conv:
        notes.append("no conversion rows, so conversion rates are MISSING")

    # Periods.
    def span(a, b):
        return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days + 1 if a and b else None
    cur_days, prev_days = span(args.start, args.end), span(args.previous_start, args.previous_end)
    ratio = cur_days / prev_days if cur_days and prev_days else 1.0
    if prev and not (cur_days and prev_days):
        notes.append("period dates not given; changes assume the two periods are the same length")
    elif prev and abs(ratio - 1) > 0.05:
        notes.append(f"the periods differ in length ({cur_days} vs {prev_days} days); changes are judged against that")

    # Totals: the totals table if given (visitors are only right there), else summed pages.
    def total_of(tables, page_map):
        sums = {m: sum(e.get(m, 0.0) for e in page_map.values()) for m in METRICS}
        for m in ("bounces", "duration_sum", "pageviews"):
            sums["_has_" + m] = any(e.get("_has_" + m) for e in page_map.values())
        sums["visitors"] = None
        if tables.get("totals"):
            t = tables["totals"][0]
            for m in ("sessions", "visitors", "bounces", "duration_sum", "pageviews"):
                if t.get(m) is not None:
                    sums[m] = t[m]
                    sums["_has_" + m] = True
        if not any(page_map.values()):
            return None
        return summarize(sums)
    t_cur, t_prev = total_of(cur, pages), total_of(prev, pages_prev) if prev else None
    unknown = pages.get("(unknown)", {}).get("sessions", 0.0)
    if t_cur and t_cur["sessions"] and unknown / t_cur["sessions"] > 0.05:
        notes.append(f"{unknown / t_cur['sessions']:.0%} of sessions have no landing page (sessions without a "
                     "pageview, such as server-side or mobile events)")

    # Per page.
    site_conv = sum(e.get("converted_sessions", 0.0) for e in pages.values())
    site_sess = sum(e.get("sessions", 0.0) for e in pages.values())
    rows = []
    for p, e in pages.items():
        s = summarize(e)
        pe = pages_prev.get(p)
        ps = summarize(pe) if pe else None
        item = {"page": p, **s, "share": rate(s["sessions"], site_sess)}
        if ps:
            item.update({"prev_sessions": ps["sessions"], "prev_cr": ps["cr"], "prev_bounce_rate": ps["bounce_rate"],
                         "prev_converted": ps["converted"]})
            item["sessions_change"] = rate(s["sessions"] - ps["sessions"] * ratio, ps["sessions"] * ratio)
            item["sessions_z"] = count_z(s["sessions"], ps["sessions"], ratio)
            if have_conv and min(s["sessions"], ps["sessions"]) >= args.min_sessions:
                item["cr_z"] = two_prop_z(s["converted"], s["sessions"], ps["converted"], ps["sessions"])
            if s["bounce_rate"] is not None and ps["bounce_rate"] is not None and \
                    min(s["sessions"], ps["sessions"]) >= args.min_sessions:
                item["bounce_z"] = two_prop_z(e.get("bounces", 0.0), s["sessions"], pe.get("bounces", 0.0), ps["sessions"])
        else:
            item["prev_sessions"] = 0.0 if prev else None
        if have_conv and s["sessions"] >= args.min_sessions and site_sess > s["sessions"]:
            others = (site_conv - s["converted"]) / (site_sess - s["sessions"])
            lo, hi = wilson(s["converted"], s["sessions"])
            item["cr_low"], item["cr_high"], item["others_cr"] = lo, hi, others
            item["vs_others"] = "above" if lo > others else "below" if hi < others else "similar"
        rows.append(item)
    rows.sort(key=lambda r: -r["sessions"])

    # What stands out.
    big = [r for r in rows if r["page"] != "(unknown)"]
    stand = {"traffic_up": [], "traffic_down": [], "cr_up": [], "cr_down": [], "converts_above": [],
             "converts_below": [], "bounce_up": [], "bounce_down": [], "no_conversions": [], "new_pages": [],
             "gone_pages": []}
    for r in big:
        if prev and "sessions_z" in r and max(r["sessions"], r["prev_sessions"]) >= args.min_sessions \
                and abs(r["sessions_z"]) >= Z and r["sessions_change"] is not None and abs(r["sessions_change"]) >= MIN_CHANGE:
            stand["traffic_up" if r["sessions_change"] > 0 else "traffic_down"].append(r)
        if abs(r.get("cr_z", 0)) >= Z:
            stand["cr_up" if r["cr_z"] > 0 else "cr_down"].append(r)
        if r.get("vs_others") == "above":
            stand["converts_above"].append(r)
        elif r.get("vs_others") == "below":
            stand["converts_below"].append(r)
        if abs(r.get("bounce_z", 0)) >= Z:
            stand["bounce_up" if r["bounce_z"] > 0 else "bounce_down"].append(r)
        if have_conv and site_sess and r["converted"] == 0 and r["sessions"] * site_conv / site_sess >= EXPECTED_FLOOR:
            r["expected_at_site_rate"] = r["sessions"] * site_conv / site_sess
            stand["no_conversions"].append(r)
        if prev and not r.get("prev_sessions") and r["sessions"] >= args.min_sessions:
            stand["new_pages"].append(r)
    if prev:
        for p, e in pages_prev.items():
            if p != "(unknown)" and e.get("sessions", 0) >= args.min_sessions and pages.get(p, {}).get("sessions", 0) == 0:
                stand["gone_pages"].append({"page": p, "prev_sessions": e["sessions"]})
    stand["traffic_up"].sort(key=lambda r: -(r["sessions"] - r["prev_sessions"] * ratio))
    stand["traffic_down"].sort(key=lambda r: r["sessions"] - r["prev_sessions"] * ratio)
    for k in ("cr_up", "cr_down", "bounce_up", "bounce_down", "converts_above", "converts_below", "no_conversions",
              "new_pages"):
        stand[k].sort(key=lambda r: -r["sessions"])
    stand["gone_pages"].sort(key=lambda r: -r["prev_sessions"])

    # Channels.
    channels = channel_report(cur, prev, ratio, have_conv)
    page_channels = {}
    for r in cur.get("channels", []):
        p = norm_page(r.get("landing_page", ""))
        page_channels.setdefault(p, {}).setdefault(r.get("channel") or "(none)", 0.0)
        page_channels[p][r.get("channel") or "(none)"] += r.get("sessions") or 0.0
    top_mix = {}
    for r in rows[:args.top]:
        mix = page_channels.get(r["page"])
        if mix:
            tot = sum(mix.values())
            top_mix[r["page"]] = [(c, v / tot) for c, v in sorted(mix.items(), key=lambda kv: -kv[1])[:3]]

    # Checks.
    checks = []
    if have_conv and site_conv == 0:
        checks.append(f"no conversions at all for {args.conversion or 'the conversion event'} in this period: check "
                      "the event name and that it still fires")
    daily = {}
    for r in cur.get("daily", []):
        d = (r.get("day") or "")[:10]
        e = daily.setdefault(d, {"sessions": None, "converted": None})
        if r.get("sessions") is not None:
            e["sessions"] = (e["sessions"] or 0.0) + r["sessions"]
        if r.get("converted_sessions") is not None:
            e["converted"] = (e["converted"] or 0.0) + r["converted_sessions"]
    streak = longest_zero_streak(daily)
    if streak:
        checks.append(f"no conversions from {streak[0]} to {streak[1]} ({streak[2]} days), after conversions on most "
                      "days before: tracking may have broken")
    weekly = weekly_drop(daily)

    return {"windows": {"current": [args.start, args.end], "previous": [args.previous_start, args.previous_end]},
            "conversion": args.conversion, "have_conversions": have_conv, "have_previous": bool(prev),
            "totals": {"current": t_cur, "previous": t_prev, "sessions_z": count_z(t_cur["sessions"], t_prev["sessions"], ratio)
                       if t_prev else None,
                       "cr_z": two_prop_z(t_cur["converted"], t_cur["sessions"], t_prev["converted"], t_prev["sessions"])
                       if t_prev and have_conv else None},
            "pages": [r for r in rows if r["sessions"] >= args.min_sessions][:args.top],
            "pages_listed_min_sessions": args.min_sessions, "page_count": len(rows),
            "stands_out": {k: v[:10] for k, v in stand.items()},
            "channels": channels, "top_page_channels": top_mix, "checks": checks, "weekly_drop": weekly,
            "notes": notes}


def channel_report(cur, prev, ratio, have_conv) -> list[dict]:
    def sums(tables):
        out: dict = {}
        src = tables.get("channels") or tables.get("site_channels") or []
        for r in src:
            c = r.get("channel") or "(none)"
            e = out.setdefault(c, {"sessions": 0.0, "converted": 0.0})
            e["sessions"] += r.get("sessions") or 0.0
        for r in tables.get("conv_channels", []):
            c = r.get("channel") or "(none)"
            out.setdefault(c, {"sessions": 0.0, "converted": 0.0})["converted"] += r.get("converted_sessions") or 0.0
        return out
    c, p = sums(cur), sums(prev) if prev else {}
    total = sum(e["sessions"] for e in c.values())
    rows = []
    for ch, e in c.items():
        pe = p.get(ch)
        row = {"channel": ch, "sessions": e["sessions"], "share": rate(e["sessions"], total),
               "converted": e["converted"] if "conv_channels" in cur else None,
               "cr": rate(e["converted"], e["sessions"]) if "conv_channels" in cur else None}
        if pe:
            row["prev_sessions"] = pe["sessions"]
            row["sessions_change"] = rate(e["sessions"] - pe["sessions"] * ratio, pe["sessions"] * ratio)
            row["sessions_z"] = count_z(e["sessions"], pe["sessions"], ratio)
        rows.append(row)
    return sorted(rows, key=lambda r: -r["sessions"])


def longest_zero_streak(daily: dict):
    days = sorted(d for d in daily if daily[d]["converted"] is not None)
    if len(days) < 14:
        return None
    vals = [daily[d]["converted"] for d in days]
    best, start = None, None
    for i, v in enumerate(vals):
        if v == 0:
            start = i if start is None else start
            length = i - start + 1
            before = vals[:start]
            if length >= ZERO_DAYS and before and sum(1 for x in before if x > 0) / len(before) >= 0.8:
                if not best or length > best[2]:
                    best = (days[start], days[i], length)
        else:
            start = None
    return best


def weekly_drop(daily: dict):
    days = sorted(d for d in daily if daily[d]["sessions"] is not None)
    if len(days) < 14:
        return None
    vals = [daily[d]["sessions"] for d in days]
    sums = [(days[i], sum(vals[i - 6:i + 1])) for i in range(6, len(vals))]
    worst = None
    for i in range(7, len(sums)):
        a, b = sums[i - 7][1], sums[i][1]
        if a:
            ch = (b - a) / a
            if worst is None or ch < worst["change"]:
                worst = {"week_ending": sums[i][0], "sessions": b, "prior_week_sessions": a, "change": ch}
    return worst


# ---------------------------------------------------------------- output

def f0(x):
    return "MISSING" if x is None else f"{x:,.0f}"


def fp(x, d=1):
    return "MISSING" if x is None else f"{x * 100:.{d}f}%"


def fchg(x):
    return "" if x is None else f"{x:+.0%}"


def fpts(a, b):
    return "" if a is None or b is None else f"{(a - b) * 100:+.1f} pts"


def fdur(sec):
    if sec is None:
        return "MISSING"
    return f"{int(sec // 60)}m {int(sec % 60):02d}s"


def markdown(res: dict) -> str:
    w = res["windows"]
    out = ["# Landing page report", ""]
    out.append(f"**Current period:** {w['current'][0] or 'MISSING'} to {w['current'][1] or 'MISSING'}"
               + (f". **Previous period:** {w['previous'][0] or 'MISSING'} to {w['previous'][1] or 'MISSING'}"
                  if res["have_previous"] else ". No previous period given.")
               + (f" **Conversion:** {res['conversion']}" if res["conversion"] else ""))
    out.append("")
    t, tp = res["totals"]["current"], res["totals"]["previous"]
    out += ["## Overview", "", "| Metric | Current | Previous | Change |", "|---|---|---|---|"]
    def line(label, key, fmt, pts=False):
        pv = tp.get(key) if tp else None
        chg = (fpts(t.get(key), pv) if pts else fchg(rate(t.get(key) - pv, pv) if pv else None)) if tp and t.get(key) is not None and pv is not None else ""
        out.append(f"| {label} | {fmt(t.get(key))} | {fmt(pv) if tp else ''} | {chg} |")
    line("Sessions", "sessions", f0)
    line("Visitors", "visitors", f0)
    line("Bounce rate", "bounce_rate", fp, pts=True)
    line("Time per session", "avg_duration", fdur)
    line("Pages per session", "pages_per_session", lambda x: "MISSING" if x is None else f"{x:.2f}")
    if res["have_conversions"]:
        line("Converted sessions", "converted", f0)
        line("Conversion rate", "cr", lambda x: fp(x, 2), pts=True)
    out.append("")
    tz = res["totals"]
    if tz["cr_z"] is not None:
        out.append(f"The conversion rate change is {'beyond' if abs(tz['cr_z']) >= Z else 'within'} normal variation.")
    if res["weekly_drop"] and res["weekly_drop"]["change"] < -0.15:
        wd = res["weekly_drop"]
        out.append(f"Biggest week-over-week drop: week ending {wd['week_ending']}, {f0(wd['sessions'])} sessions vs "
                   f"{f0(wd['prior_week_sessions'])} ({fchg(wd['change'])}).")
    out.append("")
    if res["checks"]:
        out += ["## Tracking checks", ""] + [f"- {c}" for c in res["checks"]] + [""]

    out += ["## Landing pages", "",
            f"Pages with at least {res['pages_listed_min_sessions']} sessions, by sessions "
            f"({len(res['pages'])} of {res['page_count']} pages).", ""]
    head = "| Page | Sessions | Change | Share | Bounce rate | Time per session |"
    sep = "|---|---|---|---|---|---|"
    if res["have_conversions"]:
        head += " Conv. | Conv. rate | Change | Vs other pages |"
        sep += "---|---|---|---|"
    if any(r.get("scroll") is not None for r in res["pages"]):
        head += " Scroll |"
        sep += "---|"
    out += [head, sep]
    scroll = any(r.get("scroll") is not None for r in res["pages"])
    for r in res["pages"]:
        cells = [r["page"], f0(r["sessions"]), fchg(r.get("sessions_change")), fp(r["share"], 0),
                 fp(r["bounce_rate"], 0) + (f" ({fpts(r['bounce_rate'], r.get('prev_bounce_rate'))})"
                                            if r.get("prev_bounce_rate") is not None else ""),
                 fdur(r["avg_duration"])]
        if res["have_conversions"]:
            cells += [f0(r["converted"]), fp(r["cr"], 2), fpts(r["cr"], r.get("prev_cr")),
                      r.get("vs_others", "")]
        if scroll:
            cells.append(fp(r.get("scroll"), 0) if r.get("scroll") is not None else "")
        out.append("| " + " | ".join(cells) + " |")
    out.append("")
    if res["top_page_channels"]:
        out += ["**Top channels per page:**", ""]
        for p, mix in res["top_page_channels"].items():
            out.append(f"- {p}: " + ", ".join(f"{c} {s:.0%}" for c, s in mix))
        out.append("")

    if res["channels"]:
        out += ["## Channels", "", "| Channel | Sessions | Share | Change | Conv. rate |", "|---|---|---|---|---|"]
        for c in res["channels"]:
            out.append(f"| {c['channel']} | {f0(c['sessions'])} | {fp(c['share'], 0)} | {fchg(c.get('sessions_change'))} | "
                       f"{fp(c['cr'], 2) if c.get('cr') is not None else ''} |")
        out.append("")

    so = res["stands_out"]
    out += ["## What stands out", "",
            "Changes beyond normal variation (95% test), and pages that clearly differ from the rest.", ""]
    def section(title, items, fmt):
        if items:
            out.append(f"**{title}**")
            out.extend(f"- {fmt(r)}" for r in items)
            out.append("")
    section("Traffic up", so["traffic_up"], lambda r: f"{r['page']}: {f0(r['prev_sessions'])} to {f0(r['sessions'])} sessions ({fchg(r['sessions_change'])})")
    section("Traffic down", so["traffic_down"], lambda r: f"{r['page']}: {f0(r['prev_sessions'])} to {f0(r['sessions'])} sessions ({fchg(r['sessions_change'])})")
    section("Conversion rate up", so["cr_up"], lambda r: f"{r['page']}: {fp(r['prev_cr'], 2)} to {fp(r['cr'], 2)} ({f0(r['sessions'])} sessions)")
    section("Conversion rate down", so["cr_down"], lambda r: f"{r['page']}: {fp(r['prev_cr'], 2)} to {fp(r['cr'], 2)} ({f0(r['sessions'])} sessions)")
    section("Converts above the other pages", so["converts_above"], lambda r: f"{r['page']}: {fp(r['cr'], 2)} ({fp(r['cr_low'], 1)} to {fp(r['cr_high'], 1)}) vs {fp(r['others_cr'], 2)}")
    section("Converts below the other pages", so["converts_below"], lambda r: f"{r['page']}: {fp(r['cr'], 2)} ({fp(r['cr_low'], 1)} to {fp(r['cr_high'], 1)}) vs {fp(r['others_cr'], 2)}")
    section("Bounce rate up", so["bounce_up"], lambda r: f"{r['page']}: {fp(r['prev_bounce_rate'], 0)} to {fp(r['bounce_rate'], 0)}")
    section("Bounce rate down", so["bounce_down"], lambda r: f"{r['page']}: {fp(r['prev_bounce_rate'], 0)} to {fp(r['bounce_rate'], 0)}")
    section("No conversions on a busy page", so["no_conversions"], lambda r: f"{r['page']}: {f0(r['sessions'])} sessions, none converted; the site's rate would give about {r['expected_at_site_rate']:.0f}")
    section("New landing pages", so["new_pages"], lambda r: f"{r['page']}: {f0(r['sessions'])} sessions")
    section("Gone", so["gone_pages"], lambda r: f"{r['page']}: {f0(r['prev_sessions'])} sessions before, none now")
    if not any(so.values()):
        out += ["Nothing changed beyond normal variation.", ""]

    if res["notes"]:
        out += ["## Data notes", ""] + [f"- {n}" for n in res["notes"]] + [""]
    return "\n".join(out)


def summary(res: dict) -> None:
    t = res["totals"]["current"]
    print(f"Sessions {f0(t['sessions'])}, bounce {fp(t['bounce_rate'], 0)}, conv. rate "
          f"{fp(t['cr'], 2) if res['have_conversions'] else 'MISSING'}; {res['page_count']} landing pages")
    for c in res["checks"]:
        print(f"  check: {c}")
    for n in res["notes"]:
        print(f"  note: {n}")
    so = res["stands_out"]
    found = ", ".join(f"{k.replace('_', ' ')} {len(v)}" for k, v in so.items() if v)
    print("Stands out: " + (found or "nothing"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--current", nargs="+", required=True)
    ap.add_argument("--previous", nargs="+")
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--previous-start")
    ap.add_argument("--previous-end")
    ap.add_argument("--conversion", default="")
    ap.add_argument("--min-sessions", type=int, default=MIN_SESSIONS)
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--markdown")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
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
