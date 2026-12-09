"""Build a single-page report from PostHog data, with the signals to base recommendations on.

Reads the results of the queries in references/posthog-queries.md for one page,
for a current period and (optionally) the period before, and reports:

  at a glance     visits that start on the page (sessions, bounce rate, time per
                  session, conversion rate) against the period before and against
                  the site's other landing pages; visits that view the page at any
                  point (exit rate, conversion after viewing it)
  arrivals        channels for visits that start on the page, and the pages people
                  come from
  on the page     time on page, how far people scroll, what they click, rage and
                  dead clicks, and form starts against form submissions
  sections        with --outline: the share of views that reach each section and
                  element of the page, and where views end, section by section
  next            where people go after the page
  devices         the same numbers by device, with clear gaps between devices
  speed           Core Web Vitals at the 75th percentile, against Google's bands
  signals         the findings recommendations should start from, most important
                  first: tracking problems, frustration, conversion gaps, engagement,
                  speed, and traffic changes
  test sizing     how long an A/B test on the page would need to detect a 20% lift

Every number is computed here. "Clearly" and "beyond normal variation" mean a
95% test: a Wilson interval for the page against the other pages, a two-proportion
z test for rate differences, and a conditional binomial test for session counts.

Inputs: query results saved as files, in any of these shapes. The script tells
the tables apart by their column names (the names the reference queries use):
  - PostHog query JSON: {"columns": [...], "results": [[...], ...]}
  - a list of rows as objects
  - CSV, as the PostHog SQL editor downloads it

  event, events                                   what's captured on the page
  scope, sessions, ...                            visits starting on the page vs other pages
  channel, sessions, ...                          channels for visits starting on the page
  device, sessions, exits, ...                    visits that view the page, by device
  device, measured_views, ...                     time on page and scroll, by device
  previous_page, views / next_page, views         where people come from and go next
  kind, element_text, tag, href, clicks, sessions clicks and other interactions
  kind, sessions, interactions                    sessions per kind of interaction
  day, sessions                                   daily visits that view the page
  device, lcp_p75, ...                            Core Web Vitals, by device
  device, scroll_bucket, views                    how far each view got, in 2% steps

The outline (--outline) is a JSON list of the page's sections and key elements, in
page order, each with its position as a share of the page's height (0 to 1):
  [{"label": "What it does", "desktop": 0.13, "mobile": 0.09, "kind": "section"},
   {"label": "Contact button", "desktop": 0.66, "mobile": 0.57, "kind": "cta"}]
"kind" is section, cta, link, or form. A single "position" works for both devices.

Usage:
  python3 analyze_page.py --page /pricing --current FILE [FILE ...] [--previous FILE ...]
      [--start YYYY-MM-DD --end YYYY-MM-DD]
      [--previous-start YYYY-MM-DD --previous-end YYYY-MM-DD]
      [--conversion "demo_requested event"] [--min-sessions 30] [--outline OUTLINE.json]
      [--markdown REPORT.md] [--json]

Exit code 2 when there are no rows for the page.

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
Z_POWER = 0.84             # 80% power for the test-length estimate
MIN_SESSIONS = 30          # a group needs this many sessions to be judged
MIN_CHANGE = 0.20          # traffic changes smaller than this aren't listed, even when significant
EXPECTED_FLOOR = 5         # "no conversions" is flagged when the other pages' rate predicts at least this many
MIN_EXPECTED = 5           # a rate test needs this many expected events and non-events in each group
ZERO_DAYS = 3              # this many days in a row with no visits, after steady visits, is flagged
TEST_LIFT = 0.20           # relative lift the test-length estimate is for
RAGE_MIN_SESSIONS = 3      # an element with rage clicks in this many sessions is flagged
DEAD_MIN_SESSIONS = 5      # an element with dead clicks in this many sessions is flagged
DEAD_MIN_SHARE = 0.02      # ... or in this share of the sessions that view the page
STATIC_MIN_SHARE = 0.02    # clicks on elements that aren't links or buttons, in this share of sessions, are flagged
STATIC_TAGS = {"img", "div", "span", "p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "svg", "path", "section",
               "picture", "figure", "strong", "em", "td", "th", "article", "header", "main"}
VITALS = {  # metric: (good up to, poor above, unit) at the 75th percentile, Google's bands
    "lcp": (2500, 4000, "ms"), "inp": (200, 500, "ms"), "cls": (0.1, 0.25, ""), "fcp": (1800, 3000, "ms"),
}
VITAL_NAMES = {"lcp": "Largest Contentful Paint", "inp": "Interaction to Next Paint", "cls": "Cumulative Layout Shift",
               "fcp": "First Contentful Paint"}
MIN_VITALS = 20            # a device needs this many measurements of a metric to be judged

ALIASES = {
    "scope": ["scope"],
    "event": ["event", "event_name"],
    "events": ["events", "event_count"],
    "channel": ["channel", "$channel_type", "channel_type", "channel type"],
    "device": ["device", "$device_type", "device_type", "device type"],
    "day": ["day", "date"],
    "kind": ["kind", "interaction"],
    "element_text": ["element_text", "$el_text", "text", "element"],
    "tag": ["tag", "tag_name"],
    "href": ["href", "elements_chain_href", "link"],
    "previous_page": ["previous_page", "prev_page", "from_page"],
    "next_page": ["next_page", "to_page"],
    "sessions": ["sessions", "session_count"],
    "visitors": ["visitors", "uniq(distinct_id)", "unique_visitors"],
    "bounces": ["bounces", "bounced_sessions"],
    "duration_sum": ["duration_sum", "total_duration"],
    "pageviews": ["pageviews", "pageview_count"],
    "converted_sessions": ["converted_sessions", "conversions", "converted"],
    "page_views": ["page_views"],
    "exits": ["exits", "exit_sessions"],
    "views": ["views", "count"],
    "clicks": ["clicks"],
    "interactions": ["interactions"],
    "measured_views": ["measured_views"],
    "duration_views": ["duration_views"],
    "avg_duration": ["avg_duration", "avg_time_on_page"],
    "median_duration": ["median_duration", "median_time_on_page"],
    "scroll_views": ["scroll_views"],
    "avg_scroll": ["avg_scroll", "avg_max_scroll"],
    "reached_25": ["reached_25"],
    "reached_50": ["reached_50"],
    "reached_75": ["reached_75"],
    "reached_90": ["reached_90"],
    "lcp_p75": ["lcp_p75"], "lcp_n": ["lcp_n"],
    "inp_p75": ["inp_p75"], "inp_n": ["inp_n"],
    "cls_p75": ["cls_p75"], "cls_n": ["cls_n"],
    "fcp_p75": ["fcp_p75"], "fcp_n": ["fcp_n"],
    "scroll_bucket": ["scroll_bucket", "bucket"],
}
TEXT_KEYS = {"scope", "event", "channel", "device", "day", "kind", "element_text", "tag", "href", "previous_page",
             "next_page"}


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
        return None if isinstance(v, float) and math.isnan(v) else float(v)
    s = re.sub(r"[^\d.\-eE]", "", str(v))
    try:
        f = float(s) if s not in ("", "-", ".") else None
    except ValueError:
        return None
    return None if f is not None and math.isnan(f) else f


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


def classify(recs: list[dict]):
    if not recs:
        return None, []
    mapping = {col: canonical(col) for col in recs[0]}
    keys = {v for v in mapping.values() if v}
    rows = []
    for r in recs:
        row = {}
        for col, key in mapping.items():
            if key:
                row[key] = ("" if r[col] is None else str(r[col]).strip()) if key in TEXT_KEYS else num(r[col])
        rows.append(row)
    if "event" in keys and "events" in keys:
        return "captured", rows
    if "scope" in keys and "sessions" in keys:
        return "entries", rows
    if "kind" in keys and "clicks" in keys:
        return "clicks", rows
    if "kind" in keys and "sessions" in keys:
        return "interactions", rows
    if "previous_page" in keys and "views" in keys:
        return "previous_pages", rows
    if "next_page" in keys and "views" in keys:
        return "next_pages", rows
    if "lcp_p75" in keys or "inp_p75" in keys or "cls_p75" in keys or "fcp_p75" in keys:
        return "vitals", rows
    if "scroll_bucket" in keys and "views" in keys:
        return "scroll_curve", rows
    if "measured_views" in keys:
        return "engagement", rows
    if "device" in keys and "sessions" in keys:
        return "devices", rows
    if "channel" in keys and "sessions" in keys:
        return "channels", rows
    if "day" in keys and "sessions" in keys:
        return "daily", rows
    return None, rows


def load(files, notes: list[str]) -> dict:
    tables: dict = {}
    for f in files or []:
        try:
            kind, rows = classify(records_from(f))
        except (OSError, ValueError) as exc:
            notes.append(f"couldn't read {Path(f).name}: {exc}")
            continue
        if not kind:
            notes.append(f"couldn't tell what {Path(f).name} holds; check its column names against the reference")
            continue
        tables.setdefault(kind, []).extend(rows)
    return tables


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


def testable(k1, n1, k2, n2) -> bool:
    """A two-proportion test needs about 5 expected events and non-events in each group."""
    if not n1 or not n2:
        return False
    p = (k1 + k2) / (n1 + n2)
    return min(n1 * p, n2 * p, n1 * (1 - p), n2 * (1 - p)) >= MIN_EXPECTED


def count_z(cur, prev, ratio) -> float:
    n = cur + prev
    if n <= 0:
        return 0.0
    p0 = ratio / (1 + ratio)
    sd = math.sqrt(n * p0 * (1 - p0))
    return (cur - n * p0) / sd if sd else 0.0


def rate(k, n):
    return k / n if n else None


def g(row, key, default=0.0):
    v = row.get(key) if row else None
    return default if v is None else v


# ---------------------------------------------------------------- sections

def entries_section(cur, prev, ratio, min_s):
    def side(tables, scope_word):
        rows = [r for r in tables.get("entries", []) if scope_word in (r.get("scope") or "").lower()]
        if not rows:
            return None
        e = {k: sum(g(r, k) for r in rows) for k in ("sessions", "visitors", "bounces", "duration_sum", "pageviews",
                                                    "converted_sessions")}
        has = {k: any(r.get(k) is not None for r in rows) for k in e}
        s = e["sessions"]
        return {"sessions": s, "visitors": e["visitors"] if has["visitors"] else None,
                "bounces": e["bounces"], "bounce_rate": rate(e["bounces"], s) if has["bounces"] else None,
                "avg_duration": rate(e["duration_sum"], s) if has["duration_sum"] else None,
                "pages_per_session": rate(e["pageviews"], s) if has["pageviews"] else None,
                "converted": e["converted_sessions"] if has["converted_sessions"] else None,
                "cr": rate(e["converted_sessions"], s) if has["converted_sessions"] else None}
    page, other = side(cur, "this"), side(cur, "other")
    page_prev = side(prev, "this") if prev else None
    if not page:
        return None
    out = {"current": page, "previous": page_prev, "others": other}
    s = page["sessions"]
    if other and other["sessions"] and s >= min_s:
        if page["bounce_rate"] is not None and other["bounce_rate"] is not None \
                and testable(page["bounces"], s, other["bounces"], other["sessions"]):
            out["bounce_vs_others_z"] = two_prop_z(page["bounces"], s, other["bounces"], other["sessions"])
        if page["cr"] is not None and other["cr"] is not None:
            lo, hi = wilson(page["converted"], s)
            out["cr_low"], out["cr_high"] = lo, hi
            out["cr_vs_others"] = "above" if lo > other["cr"] else "below" if hi < other["cr"] else "similar"
    if page_prev:
        ps = page_prev["sessions"]
        out["sessions_change"] = rate(s - ps * ratio, ps * ratio)
        out["sessions_z"] = count_z(s, ps, ratio)
        if min(s, ps) >= min_s:
            if page["bounce_rate"] is not None and page_prev["bounce_rate"] is not None \
                    and testable(page["bounces"], s, page_prev["bounces"], ps):
                out["bounce_z"] = two_prop_z(page["bounces"], s, page_prev["bounces"], ps)
            if page["cr"] is not None and page_prev["cr"] is not None \
                    and testable(page["converted"], s, page_prev["converted"], ps):
                out["cr_z"] = two_prop_z(page["converted"], s, page_prev["converted"], ps)
    return out


def device_name(d):
    d = (d or "").strip()
    return d if d and d.lower() not in ("null", "none") else "(unknown)"


def devices_section(cur, prev, ratio, min_s):
    def collect(tables):
        out = {}
        for r in tables.get("devices", []):
            e = out.setdefault(device_name(r.get("device")), {"sessions": 0.0, "page_views": 0.0, "exits": 0.0,
                                                              "converted": 0.0, "_conv": False, "_views": False})
            e["sessions"] += g(r, "sessions")
            e["page_views"] += g(r, "page_views")
            e["exits"] += g(r, "exits")
            if r.get("converted_sessions") is not None:
                e["converted"] += r["converted_sessions"]
                e["_conv"] = True
            if r.get("page_views") is not None:
                e["_views"] = True
        return out

    def summarize(e):
        s = e["sessions"]
        return {"sessions": s, "page_views": e["page_views"] if e["_views"] else None,
                "exits": e["exits"], "exit_rate": rate(e["exits"], s),
                "converted": e["converted"] if e["_conv"] else None,
                "cr": rate(e["converted"], s) if e["_conv"] else None}

    c = collect(cur)
    if not c:
        return None
    p = collect(prev) if prev else {}
    tot = {"sessions": sum(e["sessions"] for e in c.values()), "page_views": sum(e["page_views"] for e in c.values()),
           "exits": sum(e["exits"] for e in c.values()), "converted": sum(e["converted"] for e in c.values()),
           "_conv": any(e["_conv"] for e in c.values()), "_views": any(e["_views"] for e in c.values())}
    total = summarize(tot)
    rows = []
    for d, e in sorted(c.items(), key=lambda kv: -kv[1]["sessions"]):
        row = {"device": d, **summarize(e), "share": rate(e["sessions"], tot["sessions"])}
        rest_s = tot["sessions"] - e["sessions"]
        if e["sessions"] >= min_s and rest_s >= min_s and d != "(unknown)":
            if testable(e["exits"], e["sessions"], tot["exits"] - e["exits"], rest_s):
                row["exit_vs_rest_z"] = two_prop_z(e["exits"], e["sessions"], tot["exits"] - e["exits"], rest_s)
            if e["_conv"] and testable(e["converted"], e["sessions"], tot["converted"] - e["converted"], rest_s):
                row["cr_vs_rest_z"] = two_prop_z(e["converted"], e["sessions"], tot["converted"] - e["converted"], rest_s)
            row["rest_cr"] = rate(tot["converted"] - e["converted"], rest_s) if e["_conv"] else None
            row["rest_exit_rate"] = rate(tot["exits"] - e["exits"], rest_s)
        rows.append(row)
    out = {"total": total, "rows": rows}
    if p:
        ptot = {"sessions": sum(e["sessions"] for e in p.values()), "page_views": sum(e["page_views"] for e in p.values()),
                "exits": sum(e["exits"] for e in p.values()), "converted": sum(e["converted"] for e in p.values()),
                "_conv": any(e["_conv"] for e in p.values()), "_views": any(e["_views"] for e in p.values())}
        pt = summarize(ptot)
        out["previous"] = pt
        out["sessions_change"] = rate(total["sessions"] - pt["sessions"] * ratio, pt["sessions"] * ratio)
        out["sessions_z"] = count_z(total["sessions"], pt["sessions"], ratio)
        if min(total["sessions"], pt["sessions"]) >= min_s:
            if testable(total["exits"], total["sessions"], pt["exits"], pt["sessions"]):
                out["exit_z"] = two_prop_z(total["exits"], total["sessions"], pt["exits"], pt["sessions"])
            if total["cr"] is not None and pt["cr"] is not None \
                    and testable(total["converted"], total["sessions"], pt["converted"], pt["sessions"]):
                out["cr_z"] = two_prop_z(total["converted"], total["sessions"], pt["converted"], pt["sessions"])
    return out


def engagement_section(cur, prev, min_s):
    def collect(tables):
        rows = []
        for r in tables.get("engagement", []):
            sv = g(r, "scroll_views")
            rows.append({"device": device_name(r.get("device")), "measured_views": g(r, "measured_views"),
                         "duration_views": g(r, "duration_views", g(r, "measured_views")),
                         "avg_duration": r.get("avg_duration"), "median_duration": r.get("median_duration"),
                         "scroll_views": sv, "avg_scroll": norm_scroll(r.get("avg_scroll")),
                         **{f"reached_{k}": rate(g(r, f"reached_{k}"), sv) if sv and r.get(f"reached_{k}") is not None
                            else None for k in (25, 50, 75, 90)},
                         **{f"_reached_{k}": g(r, f"reached_{k}") for k in (25, 50, 75, 90)}})
        return rows

    def total_of(rows):
        if not rows:
            return None
        dv = sum(r["duration_views"] for r in rows if r["avg_duration"] is not None)
        sv = sum(r["scroll_views"] for r in rows)
        t = {"measured_views": sum(r["measured_views"] for r in rows), "duration_views": dv, "scroll_views": sv,
             "avg_duration": (sum(r["avg_duration"] * r["duration_views"] for r in rows if r["avg_duration"] is not None)
                              / dv) if dv else None,
             "avg_scroll": (sum(r["avg_scroll"] * r["scroll_views"] for r in rows if r["avg_scroll"] is not None)
                            / sv) if sv and any(r["avg_scroll"] is not None for r in rows) else None}
        for k in (25, 50, 75, 90):
            t[f"_reached_{k}"] = sum(r[f"_reached_{k}"] for r in rows)
            t[f"reached_{k}"] = rate(t[f"_reached_{k}"], sv) if sv and any(r[f"reached_{k}"] is not None for r in rows) else None
        # The overall median isn't additive; use the biggest device group's median as a guide only.
        biggest = max(rows, key=lambda r: r["duration_views"])
        t["median_duration_biggest_device"] = (biggest["device"], biggest["median_duration"])
        return t

    c = collect(cur)
    if not c:
        return None
    c.sort(key=lambda r: -r["measured_views"])
    out = {"rows": c, "total": total_of(c)}
    p = collect(prev) if prev else []
    if p:
        pt = total_of(p)
        out["previous"] = pt
        t = out["total"]
        if t["scroll_views"] >= min_s and pt["scroll_views"] >= min_s and t["reached_50"] is not None \
                and pt["reached_50"] is not None \
                and testable(t["_reached_50"], t["scroll_views"], pt["_reached_50"], pt["scroll_views"]):
            out["reached_50_z"] = two_prop_z(t["_reached_50"], t["scroll_views"], pt["_reached_50"], pt["scroll_views"])
    return out


def norm_scroll(v):
    if v is None:
        return None
    return v / 100 if v > 1.5 else v


def paths_section(tables, key, empty_label, page_paths):
    rows = tables.get(key + "s", [])
    if not rows:
        return None
    agg: dict = {}
    for r in rows:
        p = (r.get(key) or "").strip()
        p = p.split("?")[0].split("#")[0]
        if len(p) > 1:
            p = p.rstrip("/") or "/"
        if not p or p.lower() in ("null", "none"):
            p = empty_label
        elif p in page_paths:
            p = "(this page again)"
        agg[p] = agg.get(p, 0.0) + g(r, "views")
    total = sum(agg.values())
    items = [{"page": k, "views": v, "share": rate(v, total)} for k, v in sorted(agg.items(), key=lambda kv: -kv[1])]
    return {"total": total, "rows": items}


def channels_section(cur, prev, ratio, min_s):
    def collect(tables):
        out = {}
        for r in tables.get("channels", []):
            c = (r.get("channel") or "").strip() or "(none)"
            e = out.setdefault(c, {"sessions": 0.0, "bounces": 0.0, "converted": 0.0, "_b": False, "_c": False})
            e["sessions"] += g(r, "sessions")
            if r.get("bounces") is not None:
                e["bounces"] += r["bounces"]
                e["_b"] = True
            if r.get("converted_sessions") is not None:
                e["converted"] += r["converted_sessions"]
                e["_c"] = True
        return out
    c = collect(cur)
    if not c:
        return None
    p = collect(prev) if prev else {}
    tot_s = sum(e["sessions"] for e in c.values())
    tot_b = sum(e["bounces"] for e in c.values())
    tot_c = sum(e["converted"] for e in c.values())
    rows = []
    for ch, e in sorted(c.items(), key=lambda kv: -kv[1]["sessions"]):
        s = e["sessions"]
        row = {"channel": ch, "sessions": s, "share": rate(s, tot_s),
               "bounce_rate": rate(e["bounces"], s) if e["_b"] else None,
               "converted": e["converted"] if e["_c"] else None, "cr": rate(e["converted"], s) if e["_c"] else None}
        rest = tot_s - s
        if s >= min_s and rest >= min_s:
            if e["_b"]:
                row["rest_bounce_rate"] = rate(tot_b - e["bounces"], rest)
                if testable(e["bounces"], s, tot_b - e["bounces"], rest):
                    row["bounce_vs_rest_z"] = two_prop_z(e["bounces"], s, tot_b - e["bounces"], rest)
            if e["_c"]:
                row["rest_cr"] = rate(tot_c - e["converted"], rest)
                if testable(e["converted"], s, tot_c - e["converted"], rest):
                    row["cr_vs_rest_z"] = two_prop_z(e["converted"], s, tot_c - e["converted"], rest)
        pe = p.get(ch)
        if pe:
            row["prev_sessions"] = pe["sessions"]
            row["sessions_change"] = rate(s - pe["sessions"] * ratio, pe["sessions"] * ratio)
            row["sessions_z"] = count_z(s, pe["sessions"], ratio)
        elif p:
            row["prev_sessions"] = 0.0
        rows.append(row)
    return {"total_sessions": tot_s, "rows": rows}


def clicks_section(cur, viewing_sessions):
    rows = cur.get("clicks", [])
    totals = {}
    for r in cur.get("interactions", []):
        k = (r.get("kind") or "").strip().lower()
        e = totals.setdefault(k, {"sessions": 0.0, "interactions": 0.0})
        e["sessions"] += g(r, "sessions")
        e["interactions"] += g(r, "interactions")
    if not rows and not totals:
        return None
    by_kind: dict = {}
    for r in rows:
        k = (r.get("kind") or "click").strip().lower()
        text = (r.get("element_text") or "").strip()
        tag = (r.get("tag") or "").strip().lower()
        href = (r.get("href") or "").strip()
        key = (text, tag, href)
        e = by_kind.setdefault(k, {}).setdefault(key, {"clicks": 0.0, "sessions": 0.0})
        e["clicks"] += g(r, "clicks")
        e["sessions"] += g(r, "sessions")
    out = {"kinds": {}, "totals": totals, "viewing_sessions": viewing_sessions}
    for k, items in by_kind.items():
        lst = []
        for (text, tag, href), e in sorted(items.items(), key=lambda kv: -kv[1]["clicks"]):
            lst.append({"text": text or "(no text)", "tag": tag, "href": href, "clicks": e["clicks"],
                        "sessions": e["sessions"], "session_share": rate(e["sessions"], viewing_sessions),
                        "static": tag in STATIC_TAGS and not href})
        out["kinds"][k] = lst
    change = totals.get("field change", {}).get("sessions")
    submit = totals.get("form submit", {}).get("sessions")
    if change:
        out["form"] = {"started": change, "submitted": submit or 0.0,
                       "completion": min(1.0, (submit or 0.0) / change)}
    return out


def vitals_section(cur):
    rows = cur.get("vitals", [])
    if not rows:
        return None
    out = []
    for r in rows:
        item = {"device": device_name(r.get("device"))}
        for m, (good, poor, _) in VITALS.items():
            v, n = r.get(f"{m}_p75"), r.get(f"{m}_n")
            band = None
            if v is not None and (n is None or n >= MIN_VITALS):
                band = "good" if v <= good else "poor" if v > poor else "needs improvement"
            item[m] = {"p75": v, "n": n, "band": band}
        out.append(item)
    out.sort(key=lambda it: -max((it[m]["n"] or 0) for m in VITALS))
    return out


def daily_section(cur):
    rows = cur.get("daily", [])
    if not rows:
        return None
    days = {}
    for r in rows:
        d = (r.get("day") or "")[:10]
        if d:
            days[d] = days.get(d, 0.0) + g(r, "sessions")
    ordered = sorted(days)
    vals = [days[d] for d in ordered]
    streak = None
    if len(vals) >= 14:
        start = None
        for i, v in enumerate(vals):
            if v == 0:
                start = i if start is None else start
                before = vals[:start]
                if i - start + 1 >= ZERO_DAYS and before and sum(1 for x in before if x > 0) / len(before) >= 0.8:
                    if not streak or i - start + 1 > streak[2]:
                        streak = (ordered[start], ordered[i], i - start + 1)
            else:
                start = None
    return {"days": len(ordered), "first": ordered[0] if ordered else None, "last": ordered[-1] if ordered else None,
            "max": max(vals) if vals else None, "min": min(vals) if vals else None, "zero_streak": streak}


def sections_section(cur, outline_path, notes):
    rows = cur.get("scroll_curve", [])
    if not outline_path:
        return None
    try:
        outline = json.loads(Path(outline_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        notes.append(f"couldn't read the outline: {exc}")
        return None
    if not rows:
        notes.append("an outline was given but no scroll curve rows (query 4b), so section reach is MISSING")
        return None
    curves: dict = {}
    for r in rows:
        d = device_name(r.get("device"))
        b = norm_scroll(r.get("scroll_bucket"))
        if b is None:
            continue
        curves.setdefault(d, {})
        curves[d][round(b, 4)] = curves[d].get(round(b, 4), 0.0) + g(r, "views")
    devices = [d for d, c in sorted(curves.items(), key=lambda kv: -sum(kv[1].values()))
               if sum(c.values()) >= 10][:2]

    def pos_for(item, device):
        key = device.lower()
        v = item.get(key, item.get("position"))
        return None if v is None else float(v)

    out = {"devices": devices, "views": {d: sum(curves[d].values()) for d in devices}, "rows": []}
    for i, item in enumerate(outline):
        row = {"label": str(item.get("label", f"item {i + 1}"))[:80], "kind": item.get("kind", "section")}
        for d in devices:
            p = pos_for(item, d)
            total = out["views"][d]
            if p is None or not total:
                row[d] = None
                continue
            reached = sum(v for b, v in curves[d].items() if b >= p - 1e-9)
            row[d] = {"position": p, "reach": reached / total}
            # Views that end inside this section: from this item to the next section start.
            if row["kind"] == "section":
                nxt = next((pos_for(o, d) for o in outline[i + 1:]
                            if o.get("kind", "section") == "section" and pos_for(o, d) is not None), 1.01)
                row[d]["ends_here"] = sum(v for b, v in curves[d].items() if p - 1e-9 <= b < nxt - 1e-9) / total
        out["rows"].append(row)
    # Views that end before the first section starts.
    for d in devices:
        first = next((pos_for(o, d) for o in outline if pos_for(o, d) is not None), None)
        if first is not None:
            out.setdefault("before_first", {})[d] = sum(v for b, v in curves[d].items() if b < first - 1e-9) / out["views"][d]
    return out


def captured_section(cur):
    rows = cur.get("captured", [])
    if not rows:
        return None
    return {(r.get("event") or ""): g(r, "events") for r in rows}


def test_size(cr, weekly_sessions):
    """Weeks for a 50/50 A/B test to detect a TEST_LIFT relative lift at 95% confidence and 80% power."""
    if not cr or not weekly_sessions or cr >= 1:
        return None
    p2 = min(cr * (1 + TEST_LIFT), 0.999)
    n = (Z + Z_POWER) ** 2 * (cr * (1 - cr) + p2 * (1 - p2)) / (p2 - cr) ** 2
    return {"per_variant": math.ceil(n), "weeks": (2 * n) / weekly_sessions, "lift": TEST_LIFT, "baseline": cr}


# ---------------------------------------------------------------- signals

def build_signals(res, args, min_s) -> list[dict]:
    sig = []

    def add(group, text, strength="flag"):
        sig.append({"group": group, "text": text, "strength": strength})

    cap = res.get("captured")
    if cap is not None:
        if not cap.get("$pageview"):
            add("tracking", "no $pageview events on this page in the period: check the path, or the page isn't tracked")
        if cap.get("$pageview") and not cap.get("$pageleave"):
            add("tracking", "no $pageleave events, so time on page and scroll depth can't be measured: check that "
                            "pageleave capture is on")
        if cap.get("$pageview") and not cap.get("$autocapture"):
            add("tracking", "no autocaptured clicks on this page: autocapture may be off, so clicks and bounce rate "
                            "are incomplete")
        if cap.get("$pageview") and not cap.get("$web_vitals"):
            add("tracking", "no $web_vitals events, so page speed isn't measured: turn on web vitals capture", "note")

    e = res.get("entries")
    conv_label = args.conversion or "the conversion"
    if e and e["current"]["cr"] is not None and e.get("others") and e["others"].get("cr") is not None:
        c, o = e["current"], e["others"]
        expected = c["sessions"] * o["cr"]
        if c["converted"] == 0 and expected >= EXPECTED_FLOOR:
            add("tracking", f"no visits that started on the page converted ({f0(c['sessions'])} sessions), while the "
                            f"other pages' rate would give about {expected:.0f}: check that {conv_label} can happen "
                            "from this page and still fires")
    d = res.get("daily")
    if d and d.get("zero_streak"):
        s = d["zero_streak"]
        add("tracking", f"no visits to the page from {s[0]} to {s[1]} ({s[2]} days) after visits on most days before: "
                        "the page may have moved, broken, or lost its tracking")

    cl = res.get("clicks")
    if cl:
        for it in cl["kinds"].get("rage click", []):
            if it["sessions"] >= RAGE_MIN_SESSIONS:
                add("frustration", f"rage clicks on {describe(it)} in {f0(it['sessions'])} sessions "
                                   f"({fp(it['session_share'], 1)} of visits that view the page)")
        for it in cl["kinds"].get("dead click", []):
            if it["sessions"] >= DEAD_MIN_SESSIONS or (it["session_share"] or 0) >= DEAD_MIN_SHARE:
                add("frustration", f"dead clicks (nothing happened) on {describe(it)} in {f0(it['sessions'])} sessions "
                                   f"({fp(it['session_share'], 1)})")
        for it in cl["kinds"].get("click", []):
            if it["static"] and (it["session_share"] or 0) >= STATIC_MIN_SHARE and it["sessions"] >= 5:
                add("frustration", f"clicks on {describe(it)}, which isn't a link or button, in {f0(it['sessions'])} "
                                   f"sessions ({fp(it['session_share'], 1)}): people expect it to do something")
        if cl.get("form"):
            f = cl["form"]
            add("conversion", f"{sessions(f['started'])} typed in a form field and {f0(f['submitted'])} submitted "
                              f"a form ({fp(f['completion'], 0)})", "fact")

    if e:
        c, o = e["current"], e.get("others")
        if e.get("cr_vs_others") in ("above", "below"):
            add("conversion", f"visits that start here convert {e['cr_vs_others']} the site's other landing pages: "
                              f"{fp(c['cr'], 2)} ({fp(e['cr_low'], 1)} to {fp(e['cr_high'], 1)}) vs {fp(o['cr'], 2)}",
                "flag" if e["cr_vs_others"] == "below" else "fact")
        z = e.get("bounce_vs_others_z", 0)
        if abs(z) >= Z:
            add("engagement", f"bounce rate is {'above' if z > 0 else 'below'} the other landing pages: "
                              f"{fp(c['bounce_rate'], 0)} vs {fp(o['bounce_rate'], 0)}", "flag" if z > 0 else "fact")

    dv = res.get("devices")
    if dv:
        # Only the weaker side of a gap is a signal; the stronger side is the same gap seen from the other end.
        for r in dv["rows"]:
            if r.get("cr_vs_rest_z", 0) <= -Z:
                add("conversion", f"{r['device']} visits convert after viewing the page less often than other "
                                  f"devices: {fp(r['cr'], 2)} vs {fp(r['rest_cr'], 2)} ({f0(r['sessions'])} sessions)")
            if r.get("exit_vs_rest_z", 0) >= Z:
                add("engagement", f"{r['device']} visits leave the site from this page more often than other "
                                  f"devices: {fp(r['exit_rate'], 0)} vs {fp(r['rest_exit_rate'], 0)}")
    ch = res.get("channels")
    if ch:
        for r in ch["rows"]:
            if r.get("bounce_vs_rest_z", 0) >= Z:
                add("engagement", f"{r['channel']} visits bounce more than the page's other channels: "
                                  f"{fp(r['bounce_rate'], 0)} vs {fp(r['rest_bounce_rate'], 0)} ({f0(r['sessions'])} sessions)")
            if r.get("cr_vs_rest_z", 0) <= -Z:
                add("conversion", f"{r['channel']} visits convert less than the page's other channels: "
                                  f"{fp(r['cr'], 2)} vs {fp(r['rest_cr'], 2)} ({f0(r['sessions'])} sessions)")

    en = res.get("engagement")
    if en and en["total"]:
        t = en["total"]
        if t.get("reached_50") is not None and t["scroll_views"] >= min_s:
            add("engagement", f"{fp(t['reached_50'], 0)} of views reach the middle of the page and "
                              f"{fp(t['reached_75'], 0)} reach three quarters", "fact")
        md = t.get("median_duration_biggest_device")
        if md and md[1] is not None:
            add("engagement", f"median time on page for {md[0]} views is {fdur(md[1])}", "fact")

    sc = res.get("sections")
    if sc and sc["devices"]:
        d = sc["devices"][0]
        ends = [(r["label"], r[d]["ends_here"]) for r in sc["rows"]
                if r["kind"] == "section" and r.get(d) and r[d].get("ends_here") is not None]
        if sc.get("before_first", {}).get(d) is not None:
            ends.append(("(before the first section)", sc["before_first"][d]))
        for label, share in sorted(ends, key=lambda x: -x[1])[:2]:
            add("engagement", f"{fp(share, 0)} of {d} views end in {label}", "fact")
        for r in sc["rows"]:
            if r["kind"] in ("cta", "form") and r.get(d):
                add("conversion", f"{fp(r[d]['reach'], 0)} of {d} views reach {r['label']}, "
                                  f"{fp(r[d]['position'], 0)} of the way down the page",
                    "flag" if r[d]["reach"] < 0.5 else "fact")

    vt = res.get("vitals")
    if vt:
        for it in vt:
            for m in VITALS:
                b = it[m]["band"]
                if b in ("poor", "needs improvement"):
                    add("speed", f"{VITAL_NAMES[m]} on {it['device']} {'is poor' if b == 'poor' else 'needs improvement'}: "
                                 f"{fvital(m, it[m]['p75'])} at the 75th percentile ({f0(it[m]['n'])} measurements)",
                        "flag" if b == "poor" else "note")

    if e and e.get("previous"):
        c, p = e["current"], e["previous"]
        if max(c["sessions"], p["sessions"]) >= min_s and abs(e.get("sessions_z", 0)) >= Z \
                and e.get("sessions_change") is not None and abs(e["sessions_change"]) >= MIN_CHANGE:
            add("change", f"visits that start on the page went from {f0(p['sessions'])} to {f0(c['sessions'])} "
                          f"({fchg(e['sessions_change'])})")
        if abs(e.get("cr_z", 0)) >= Z:
            add("change", f"conversion rate for visits that start here went from {fp(p['cr'], 2)} to {fp(c['cr'], 2)}")
        if abs(e.get("bounce_z", 0)) >= Z:
            add("change", f"bounce rate went from {fp(p['bounce_rate'], 0)} to {fp(c['bounce_rate'], 0)}")
    if dv and dv.get("previous"):
        if abs(dv.get("cr_z", 0)) >= Z:
            add("change", f"conversion after viewing the page went from {fp(dv['previous']['cr'], 2)} to "
                          f"{fp(dv['total']['cr'], 2)}")
        if abs(dv.get("exit_z", 0)) >= Z:
            add("change", f"exit rate went from {fp(dv['previous']['exit_rate'], 0)} to {fp(dv['total']['exit_rate'], 0)}")
    if en and abs(en.get("reached_50_z", 0)) >= Z:
        add("change", f"views reaching the middle of the page went from {fp(en['previous']['reached_50'], 0)} to "
                      f"{fp(en['total']['reached_50'], 0)}")
    order = ["tracking", "frustration", "conversion", "engagement", "speed", "change"]
    sig.sort(key=lambda s: (order.index(s["group"]), s["strength"] != "flag"))
    return sig


def describe(it) -> str:
    bits = [f'"{it["text"]}"' if it["text"] != "(no text)" else "an element with no text"]
    if it["tag"]:
        bits.append(f"({it['tag']}")
        bits[-1] += f" to {it['href']})" if it["href"] else ")"
    elif it["href"]:
        bits.append(f"(to {it['href']})")
    return " ".join(bits)


# ---------------------------------------------------------------- analysis

def analyze(args) -> dict:
    notes: list[str] = []
    cur = load(args.current, notes)
    prev = load(args.previous, notes) if args.previous else {}
    page_paths = {args.page.rstrip("/") or "/", (args.page.rstrip("/") or "/") + "/"} if args.page else set()
    useful = {"entries", "devices", "engagement", "clicks", "next_pages", "previous_pages", "channels", "daily"}
    if not useful & set(cur):
        return {"error": "no rows for the page in the current files (check the column names against the reference)"}

    def span(a, b):
        return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days + 1 if a and b else None
    cur_days, prev_days = span(args.start, args.end), span(args.previous_start, args.previous_end)
    ratio = cur_days / prev_days if cur_days and prev_days else 1.0
    if prev and not (cur_days and prev_days):
        notes.append("period dates not given; changes assume the two periods are the same length")
    elif prev and abs(ratio - 1) > 0.05:
        notes.append(f"the periods differ in length ({cur_days} vs {prev_days} days); changes are judged against that")

    min_s = args.min_sessions
    res = {"page": args.page, "url": args.url,
           "windows": {"current": [args.start, args.end], "previous": [args.previous_start, args.previous_end]},
           "conversion": args.conversion, "have_previous": bool(prev), "min_sessions": min_s}
    res["captured"] = captured_section(cur)
    res["entries"] = entries_section(cur, prev, ratio, min_s)
    res["devices"] = devices_section(cur, prev, ratio, min_s)
    res["engagement"] = engagement_section(cur, prev, min_s)
    res["channels"] = channels_section(cur, prev, ratio, min_s)
    res["previous_pages"] = paths_section(cur, "previous_page", "(started the visit here)", page_paths)
    res["next_pages"] = paths_section(cur, "next_page", "(left the site)", page_paths)
    viewing = res["devices"]["total"]["sessions"] if res["devices"] else None
    res["clicks"] = clicks_section(cur, viewing)
    res["vitals"] = vitals_section(cur)
    res["daily"] = daily_section(cur)
    res["sections"] = sections_section(cur, args.outline, notes)

    have_conv = bool((res["entries"] and res["entries"]["current"]["cr"] is not None)
                     or (res["devices"] and res["devices"]["total"]["cr"] is not None))
    res["have_conversions"] = have_conv
    if not have_conv:
        notes.append("no conversion columns, so conversion rates are MISSING")
    if not res["entries"]:
        notes.append("no rows for visits that start on the page (entries query)")
    elif not res["entries"].get("others"):
        notes.append("no 'other pages' row, so the page can't be compared with the rest of the site")
    if not res["devices"]:
        notes.append("no rows for visits that view the page (devices query), so exit rate and conversion after "
                     "viewing are MISSING")
    if not res["engagement"]:
        notes.append("no time on page or scroll rows (engagement query)")
    if not res["clicks"]:
        notes.append("no click rows (clicks query)")
    if res["engagement"]:
        notes.append("time on page averages cap each view at 30 minutes, so a tab left open doesn't skew them")

    # Test sizing on the page's main conversion rate: after viewing it if known, else for visits starting on it.
    res["test_size"] = None
    if res["devices"] and res["devices"]["total"]["cr"]:
        base, sessions, metric = (res["devices"]["total"]["cr"], res["devices"]["total"]["sessions"],
                                  "conversion after viewing the page")
    elif res["entries"] and res["entries"]["current"]["cr"]:
        base, sessions, metric = (res["entries"]["current"]["cr"], res["entries"]["current"]["sessions"],
                                  "conversion rate for visits that start on the page")
    else:
        base = None
    if base:
        ts = test_size(base, sessions / (cur_days or 28) * 7)
        res["test_size"] = {**ts, "metric": metric} if ts else None
    if res["test_size"] and not cur_days:
        notes.append("period dates not given; weekly traffic for the test estimate assumes 28 days")
    res["signals"] = build_signals(res, args, min_s)
    res["notes"] = notes
    return res


# ---------------------------------------------------------------- output

def f0(x):
    return "MISSING" if x is None else f"{x:,.0f}"


def sessions(x):
    return f"{f0(x)} session" + ("" if x == 1 else "s")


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


def fvital(m, v):
    if v is None:
        return "MISSING"
    return f"{v:.2f}" if m == "cls" else f"{v / 1000:.2f}s"


def verdict(z):
    return "" if z is None else ("beyond normal variation" if abs(z) >= Z else "within normal variation")


def markdown(res: dict) -> str:
    w = res["windows"]
    out = [f"# Page report: {res['page'] or res['url'] or 'MISSING'}", ""]
    if res.get("url"):
        out.append(f"**URL:** {res['url']}")
    head = [f"**Current period:** {w['current'][0] or 'MISSING'} to {w['current'][1] or 'MISSING'}",
            f"**Previous period:** {w['previous'][0] or 'MISSING'} to {w['previous'][1] or 'MISSING'}"
            if res["have_previous"] else "No previous period given"]
    if res["conversion"]:
        head.append(f"**Conversion:** {res['conversion']}")
    out.append(". ".join(head) + ".")
    out.append("")

    e = res["entries"]
    if e:
        c, p, o = e["current"], e.get("previous"), e.get("others")
        out += ["## Visits that start on the page", "",
                "| Metric | This page | Previous | Change | Other landing pages |", "|---|---|---|---|---|"]

        def line(label, key, fmt, pts=False):
            pv = p.get(key) if p else None
            cv = c.get(key)
            if pv is not None and cv is not None:
                chg = fpts(cv, pv) if pts else fchg(rate(cv - pv, pv) if pv else None)
            else:
                chg = ""
            ov = fmt(o.get(key)) if o and o.get(key) is not None else ""
            out.append(f"| {label} | {fmt(cv)} | {fmt(pv) if p else ''} | {chg} | {ov} |")
        line("Sessions", "sessions", f0)
        line("Visitors", "visitors", f0)
        line("Bounce rate", "bounce_rate", fp, True)
        line("Time per session", "avg_duration", fdur)
        line("Pages per session", "pages_per_session", lambda x: "MISSING" if x is None else f"{x:.2f}")
        if c["cr"] is not None:
            line("Converted sessions", "converted", f0)
            line("Conversion rate", "cr", lambda x: fp(x, 2), True)
        out.append("")
        bits = []
        if e.get("sessions_z") is not None:
            bits.append(f"Sessions change: {verdict(e['sessions_z'])}.")
        if e.get("cr_z") is not None:
            bits.append(f"Conversion rate change: {verdict(e['cr_z'])}.")
        if e.get("bounce_z") is not None:
            bits.append(f"Bounce rate change: {verdict(e['bounce_z'])}.")
        if e.get("cr_vs_others"):
            bits.append(f"Against the other landing pages, conversion is {e['cr_vs_others']} "
                        f"({fp(e['cr_low'], 1)} to {fp(e['cr_high'], 1)} for this page).")
        if e.get("bounce_vs_others_z") is not None:
            z = e["bounce_vs_others_z"]
            bits.append("Bounce rate against the other landing pages: "
                        + ("clearly higher." if z >= Z else "clearly lower." if z <= -Z else "similar."))
        if bits:
            out += [" ".join(bits), ""]

    dv = res["devices"]
    if dv:
        t, pt = dv["total"], dv.get("previous")
        out += ["## Visits that view the page", "",
                "Every visit that viewed the page at least once, however it started.", "",
                "| Metric | Current | Previous | Change |", "|---|---|---|---|"]
        out.append(f"| Sessions | {f0(t['sessions'])} | {f0(pt['sessions']) if pt else ''} | {fchg(dv.get('sessions_change'))} |")
        if t["page_views"] is not None:
            out.append(f"| Page views | {f0(t['page_views'])} | {f0(pt['page_views']) if pt and pt['page_views'] is not None else ''} | |")
        out.append(f"| Exit rate | {fp(t['exit_rate'], 0)} | {fp(pt['exit_rate'], 0) if pt else ''} | "
                   f"{fpts(t['exit_rate'], pt['exit_rate']) if pt else ''} |")
        if t["cr"] is not None:
            out.append(f"| Converted after viewing | {fp(t['cr'], 2)} | {fp(pt['cr'], 2) if pt and pt['cr'] is not None else ''} | "
                       f"{fpts(t['cr'], pt['cr']) if pt and pt['cr'] is not None else ''} |")
        out.append("")
        bits = [f"{lbl}: {verdict(dv.get(k))}." for lbl, k in (("Sessions change", "sessions_z"),
                                                              ("Exit rate change", "exit_z"),
                                                              ("Conversion change", "cr_z")) if dv.get(k) is not None]
        if bits:
            out += [" ".join(bits), ""]

    ch = res["channels"]
    if ch:
        out += ["## How people arrive", "", "Channels for visits that start on the page.", "",
                "| Channel | Sessions | Share | Change | Bounce rate | Conv. rate |", "|---|---|---|---|---|---|"]
        for r in ch["rows"][:12]:
            chg = fchg(r.get("sessions_change")) if r.get("prev_sessions") else ("new" if "prev_sessions" in r else "")
            out.append(f"| {r['channel']} | {f0(r['sessions'])} | {fp(r['share'], 0)} | {chg} | "
                       f"{fp(r['bounce_rate'], 0) if r['bounce_rate'] is not None else ''} | "
                       f"{fp(r['cr'], 2) if r['cr'] is not None else ''} |")
        out.append("")
    pp = res["previous_pages"]
    if pp:
        out += ["**Where views of the page come from**", ""]
        out += [f"- {r['page']}: {f0(r['views'])} ({fp(r['share'], 0)})" for r in pp["rows"][:10]]
        out.append("")

    en = res["engagement"]
    if en:
        t = en["total"]
        out += ["## What people do on the page", "", "**Time on page and scroll**", "",
                "| Device | Measured views | Avg time | Median time | Avg scroll | Reach 25% | Reach 50% | Reach 75% | Reach 90% |",
                "|---|---|---|---|---|---|---|---|---|"]
        for r in en["rows"]:
            out.append(f"| {r['device']} | {f0(r['measured_views'])} | {fdur(r['avg_duration'])} | {fdur(r['median_duration'])} | "
                       f"{fp(r['avg_scroll'], 0) if r['avg_scroll'] is not None else ''} | "
                       + " | ".join(fp(r[f'reached_{k}'], 0) if r[f'reached_{k}'] is not None else '' for k in (25, 50, 75, 90))
                       + " |")
        out.append(f"| All | {f0(t['measured_views'])} | {fdur(t['avg_duration'])} | | "
                   f"{fp(t['avg_scroll'], 0) if t['avg_scroll'] is not None else ''} | "
                   + " | ".join(fp(t[f'reached_{k}'], 0) if t[f'reached_{k}'] is not None else '' for k in (25, 50, 75, 90))
                   + " |")
        out.append("")
        if en.get("previous"):
            pt = en["previous"]
            out.append(f"Previous period: average time {fdur(pt['avg_duration'])}, reach 50% "
                       f"{fp(pt['reached_50'], 0) if pt['reached_50'] is not None else 'MISSING'}"
                       + (f" ({verdict(en['reached_50_z'])})." if en.get("reached_50_z") is not None else "."))
            out.append("")

    sc = res.get("sections")
    if sc and sc["devices"]:
        devs = sc["devices"]
        out += ["**How far readers get, section by section**", "",
                "Share of views that reach each part of the page, and share that end inside each section.", "",
                "| Part of the page | Kind | " + " | ".join(f"{d}: position | {d}: reach | {d}: end here" for d in devs) + " |",
                "|---|---|" + "---|---|---|" * len(devs)]
        bf = sc.get("before_first", {})
        if any(bf.get(d) is not None for d in devs):
            out.append("| (before the first section) | | " + " | ".join(
                f" |  | {fp(bf[d], 0)}" if bf.get(d) is not None else " |  | " for d in devs) + " |")
        for r in sc["rows"]:
            cells = []
            for d in devs:
                v = r.get(d)
                if not v:
                    cells.append(" | | ")
                    continue
                cells.append(f"{fp(v['position'], 0)} | {fp(v['reach'], 0)} | "
                             + (fp(v["ends_here"], 0) if v.get("ends_here") is not None else ""))
            out.append(f"| {cell(r['label'])} | {r['kind']} | " + " | ".join(cells) + " |")
        out.append("")
        out.append("Based on " + ", ".join(f"{f0(sc['views'][d])} {d} views" for d in devs) + ".")
        out.append("")

    cl = res["clicks"]
    if cl:
        labels = [("click", "Most clicked"), ("rage click", "Rage clicks"), ("dead click", "Dead clicks (nothing happened)")]
        for k, title in labels:
            items = cl["kinds"].get(k, [])
            if items:
                out += [f"**{title}**", "", "| Element | Tag | Goes to | Clicks | Sessions | Share of visits |",
                        "|---|---|---|---|---|---|"]
                for it in items[:15]:
                    out.append(f"| {cell(it['text'])} | {it['tag']} | {cell(it['href'])} | {f0(it['clicks'])} | "
                               f"{f0(it['sessions'])} | {fp(it['session_share'], 1) if it['session_share'] is not None else ''} |")
                out.append("")
        if cl.get("form"):
            f = cl["form"]
            out += [f"**Forms:** {sessions(f['started'])} typed in a field, {f0(f['submitted'])} submitted a form "
                    f"({fp(f['completion'], 0)}).", ""]

    npg = res["next_pages"]
    if npg:
        out += ["## Where people go next", ""]
        out += [f"- {r['page']}: {f0(r['views'])} ({fp(r['share'], 0)})" for r in npg["rows"][:10]]
        out.append("")

    if dv and len(dv["rows"]) > 1:
        out += ["## By device", "", "| Device | Sessions | Share | Exit rate | Converted after viewing |", "|---|---|---|---|---|"]
        for r in dv["rows"]:
            out.append(f"| {r['device']} | {f0(r['sessions'])} | {fp(r['share'], 0)} | {fp(r['exit_rate'], 0)} | "
                       f"{fp(r['cr'], 2) if r['cr'] is not None else ''} |")
        out.append("")

    vt = res["vitals"]
    if vt:
        out += ["## Speed", "", "Core Web Vitals at the 75th percentile, with Google's band.", "",
                "| Device | LCP | INP | CLS | FCP |", "|---|---|---|---|---|"]
        for it in vt:
            out.append(f"| {it['device']} | " + " | ".join(
                (f"{fvital(m, it[m]['p75'])} ({it[m]['band']})" if it[m]["band"] else
                 (f"{fvital(m, it[m]['p75'])} (few measurements)" if it[m]["p75"] is not None else ""))
                for m in ("lcp", "inp", "cls", "fcp")) + " |")
        out.append("")

    out += ["## Signals", "",
            "Findings to base recommendations on, most important first. Flags are tested or use a standard "
            "threshold; facts are context.", ""]
    if res["signals"]:
        out += [f"- **{s['group']}** ({s['strength']}): {s['text']}" for s in res["signals"]]
    else:
        out.append("Nothing stands out beyond normal variation.")
    out.append("")
    ts = res.get("test_size")
    if ts:
        when = (f"about {ts['weeks']:.1f} weeks at the current traffic" if ts["weeks"] <= 104
                else "more than two years at the current traffic, so a test isn't practical; compare before and after instead")
        out += ["## Testing a change", "",
                f"An A/B test on {ts['metric']} (baseline {fp(ts['baseline'], 2)}) needs about "
                f"{f0(ts['per_variant'])} sessions per variant to detect a {ts['lift']:.0%} relative lift: {when}.", ""]
    if res["notes"]:
        out += ["## Data notes", ""] + [f"- {n}" for n in res["notes"]] + [""]
    return "\n".join(out)


def cell(s) -> str:
    return str(s or "").replace("|", "\\|").replace("\n", " ")[:80]


def summary(res: dict) -> None:
    e, dv = res["entries"], res["devices"]
    bits = []
    if e:
        bits.append(f"entries {f0(e['current']['sessions'])}, bounce {fp(e['current']['bounce_rate'], 0)}")
        if e["current"]["cr"] is not None:
            bits.append(f"entry conv. {fp(e['current']['cr'], 2)}")
    if dv:
        bits.append(f"viewing sessions {f0(dv['total']['sessions'])}, exit {fp(dv['total']['exit_rate'], 0)}")
    print(f"{res['page']}: " + "; ".join(bits))
    for s in res["signals"]:
        print(f"  {s['group']} ({s['strength']}): {s['text']}")
    for n in res["notes"]:
        print(f"  note: {n}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--page", required=True, help="the page's path, such as /pricing")
    ap.add_argument("--url", default="", help="the page's full URL, for the report header")
    ap.add_argument("--current", nargs="+", required=True)
    ap.add_argument("--previous", nargs="+")
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--previous-start")
    ap.add_argument("--previous-end")
    ap.add_argument("--conversion", default="")
    ap.add_argument("--min-sessions", type=int, default=MIN_SESSIONS)
    ap.add_argument("--outline", help="JSON list of the page's sections and key elements with their positions")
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
