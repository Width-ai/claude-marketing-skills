#!/usr/bin/env python3
"""
Finds the search queries a site gets Google impressions for but has no page about.

Part of the geo-query-gaps skill. Reads 12 months of Google Search Console
performance data (a Performance report export, a Search Console connector's
JSON, or Ahrefs' Search Console keywords), lists the pages the site already
has, groups the queries into topics, and checks each topic against the pages.

Commands (every command prints JSON to stdout):

  init <workdir> --site URL [--brand "name,alias"] [--start YYYY-MM-DD --end YYYY-MM-DD]
      Creates the work folder and saves the run settings.

  load <workdir> FILE [FILE ...] [--append]
      Reads Search Console data. Accepts the Performance export as a .zip of
      CSVs, a single CSV, or an Excel .xlsx, plus JSON from a connector:
      Search Analytics API rows ({"rows": [{"keys": [...], ...}]}), named rows
      ([{"query": ..., "page": ..., "clicks": ...}]), or Ahrefs gsc-keywords
      ({"keywords": [{"keyword": ..., "top_url": ...}]}). Writes queries.json
      and, when the data has them, pages.json.

  inventory <workdir> [--site URL] [--urls FILE] [--titles FILE] [--max 5000]
      Lists the site's pages from its sitemaps (robots.txt, /sitemap.xml and
      sitemap indexes), from a file of URLs, and from the pages in the Search
      Console data. --titles adds titles and H1s from a JSON list of
      {"url", "title", "h1"}. Writes inventory.json.

  analyze <workdir> [--min-impressions 10] [--brand "name,alias"] [--top 40]
      Drops branded and low-impression queries, groups the rest into topics,
      matches each topic with the best page on the site, and classifies it:
      gap, partial, wrong_page, weak_page or covered. Writes clusters.json and
      summary.json, and prints the summary with the top candidates.

  status <workdir>
      Shows what the work folder holds.

Uses only the Python standard library.
"""

import argparse
import csv
import io
import json
import math
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

USER_AGENT = "Mozilla/5.0 (compatible; GEO-query-gaps/1.0)"
FETCH_TIMEOUT = 30
FETCH_DELAY = 1.0
MAX_SITEMAP_FILES = 50

# Coverage thresholds: the share of a topic's words (weighted by how rare each
# word is on the site) found in a page's URL, title and H1.
COVERED = 0.7
PARTIAL = 0.4
# Queries join a topic when they share this share of words with its lead query.
JOIN = 0.6

STOPWORDS = set("""
a an the and or but of for to in on at by with from into onto over under about as
is are was were be been being am do does did doing done have has had having
i me my we our ours you your yours he she it its they them their this that these
those there here what which who whom whose when where why how can could should
would will shall may might must not no nor so than too very just also only own
same such both each few more most other some any all if then else up down out off
again further once vs versus via per s t don isn aren wasn weren
""".split())

# Words that change the wording of a query but not its topic.
MODIFIERS = set("""
best top free online cheap near me list review reviews guide tutorial tutorials
example examples tip tips idea ideas way ways step steps easy simple new latest
good great quick fast complete ultimate full definition meaning explained
use using used get make work works working much many need""".split())

QUESTION_WORDS = {"how", "what", "why", "when", "where", "which", "who", "whom",
                  "whose", "can", "could", "does", "do", "is", "are", "should",
                  "will", "would", "did", "was", "were"}

# Path folders that say where a page sits, not what it's about.
SECTION_SEGMENTS = {"blog", "blogs", "post", "posts", "article", "articles", "news",
                    "resources", "resource", "insights", "learn", "library", "guides",
                    "en", "en-us", "us", "uk", "www", "index", "pages"}

ARCHIVE_SEGMENTS = {"tag", "tags", "category", "categories", "author", "authors",
                    "page", "archive", "archives", "search", "feed"}

QUERY_HEADERS = ["top queries", "query", "queries", "keyword", "keywords",
                 "search query", "search term", "consultas principales",
                 "principales requetes", "requetes les plus frequentes",
                 "haufigste suchanfragen", "suchanfragen"]
PAGE_HEADERS = ["top pages", "page", "pages", "url", "landing page", "top url",
                "top_url", "address", "paginas principales", "pages les plus populaires",
                "haufigste seiten", "seiten"]
CLICK_HEADERS = ["clicks", "url clicks", "clics", "klicks"]
IMPRESSION_HEADERS = ["impressions", "impresiones", "impressionen"]
CTR_HEADERS = ["ctr", "url ctr"]
POSITION_HEADERS = ["position", "avg position", "average position", "posicion",
                    "posicion media", "position moyenne", "durchschnittliche position"]


# ---------------------------------------------------------------- helpers

def out(data):
    print(json.dumps(data, indent=2, ensure_ascii=False))


def fail(message, **extra):
    out({"ok": False, "error": message, **extra})
    sys.exit(1)


def read_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def fold(text):
    """Lowercase and strip accents, for matching header names."""
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text.strip().lower())


def is_url(value):
    return isinstance(value, str) and value.strip().lower().startswith(("http://", "https://"))


def to_number(value, kind="float"):
    """Parses numbers as Search Console writes them: 1,234 / 1.234 / 3.5% / 3,5 %."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip().replace(" ", "").replace(" ", "").replace("%", "")
    if s in ("", "-", "--"):
        return None
    if kind == "int" and re.fullmatch(r"\d{1,3}([.,]\d{3})+", s):
        s = re.sub(r"[.,]", "", s)
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        if kind == "int":
            s = s.replace(",", "")
        else:
            s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


SUFFIXES = [("izations", "ize"), ("ization", "ize"), ("isations", "ize"), ("isation", "ize"),
            ("izers", "ize"), ("izer", "ize"), ("isers", "ize"), ("iser", "ize"),
            ("izing", "ize"), ("ising", "ize"), ("ized", "ize"), ("ised", "ize"),
            ("izes", "ize"), ("ises", "ize"), ("ating", "ate"), ("ated", "ate")]


def stem(word):
    if word.isdigit() or len(word) <= 3:
        return word
    for suffix, repl in SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)] + repl
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith(("sses", "xes", "zes", "ches", "shes")):
        return word[:-2]
    if word.endswith("s") and not word.endswith(("ss", "us", "is", "os")):
        return word[:-1]
    if word.endswith("ing") and len(word) > 5:
        base = word[:-3]
        if len(base) > 2 and base[-1] == base[-2] and base[-1] not in "lsz":
            base = base[:-1]
        return base
    return word


def words(text):
    text = fold(text)
    return [w for w in re.split(r"[^0-9a-z]+", text) if w]


def is_year(word):
    return bool(re.fullmatch(r"(19|20)\d\d", word))


def core_tokens(text):
    """The topic words of a query or page: no stopwords, modifiers or years, stemmed."""
    toks = []
    for w in words(text):
        if w in STOPWORDS or w in MODIFIERS or is_year(w):
            continue
        if len(w) < 2 and not w.isdigit():
            continue
        toks.append(stem(w))
    return toks


def compact(text):
    return re.sub(r"[^0-9a-z]+", "", fold(text))


def is_question(query):
    ws = words(query)
    return bool(ws) and (ws[0] in QUESTION_WORDS or "vs" in ws or "versus" in ws)


def norm_url(url):
    """Normalizes a URL for matching: scheme and host lowercased, no fragment, no trailing slash."""
    try:
        p = urllib.parse.urlsplit(url.strip())
    except ValueError:
        return url.strip()
    host = p.netloc.lower()
    path = p.path or "/"
    if len(path) > 1 and path.endswith("/"):
        path = path[:-1]
    return urllib.parse.urlunsplit((p.scheme.lower() or "https", host, path, p.query, ""))


def bare_host(url):
    host = urllib.parse.urlsplit(url if "://" in url else "https://" + url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


# ---------------------------------------------------------------- reading files

def map_columns(header):
    """Finds the query/page/clicks/impressions/ctr/position columns by name."""
    names = [fold(h) for h in header]
    found = {}
    for key, options in (("query", QUERY_HEADERS), ("page", PAGE_HEADERS),
                         ("clicks", CLICK_HEADERS), ("impressions", IMPRESSION_HEADERS),
                         ("ctr", CTR_HEADERS), ("position", POSITION_HEADERS)):
        for i, n in enumerate(names):
            if n in options and i not in found.values():
                found[key] = i
                break
    return found


def rows_from_table(header, body, hint=None):
    """Turns one table (header + rows) into normalized rows."""
    cols = map_columns(header)
    if "impressions" not in cols and len(header) >= 5:
        # Search Console's own column order, in any language:
        # first column, clicks, impressions, CTR, position.
        cols = {"clicks": 1, "impressions": 2, "ctr": 3, "position": 4}
        first = [r[0] for r in body[:20] if r]
        if hint == "pages" or (first and sum(is_url(v) for v in first) > len(first) / 2):
            cols["page"] = 0
        else:
            cols["query"] = 0
    if "impressions" not in cols or ("query" not in cols and "page" not in cols):
        return []
    rows = []
    for r in body:
        if not r or all(str(c).strip() == "" for c in r):
            continue

        def cell(key):
            i = cols.get(key)
            return r[i] if i is not None and i < len(r) else None
        q = cell("query")
        pg = cell("page")
        imp = to_number(cell("impressions"), "int")
        if imp is None:
            continue
        rows.append({
            "query": str(q).strip() if q not in (None, "") else None,
            "page": str(pg).strip() if pg not in (None, "") else None,
            "clicks": to_number(cell("clicks"), "int") or 0.0,
            "impressions": imp,
            "position": to_number(cell("position")),
        })
    return rows


def classify_table_name(name):
    n = fold(Path(name).stem)
    if re.search(r"countr|pais|pays|land|device|dispositi|gerat|date|fecha|datum|appearance|aspecto|apparence|darstellung|filter|filtro|filtre", n):
        return "skip"
    if re.search(r"quer|consult|requet|anfrag|keyword", n):
        return "queries"
    if re.search(r"page|pagin|seite", n):
        return "pages"
    return None


def read_csv_text(text):
    text = text.lstrip("﻿")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    return [row for row in csv.reader(io.StringIO(text), dialect)]


def decode(data):
    for enc in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def read_filters(table):
    """Reads the date range from the export's Filters table, if present."""
    for r in table:
        if len(r) >= 2 and fold(r[0]) in ("date", "fecha", "date range", "datum", "plage de dates"):
            return str(r[1]).strip()
    return None


XLSX_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
           "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
           "rel": "http://schemas.openxmlformats.org/package/2006/relationships"}


def col_index(ref):
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


def read_xlsx(data):
    """Reads every sheet of an .xlsx file as {sheet name: rows}, standard library only."""
    z = zipfile.ZipFile(io.BytesIO(data))
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in root.findall("m:si", XLSX_NS):
            shared.append("".join(t.text or "" for t in si.iter("{%s}t" % XLSX_NS["m"])))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    targets = {r.get("Id"): r.get("Target") for r in rels.findall("rel:Relationship", XLSX_NS)}
    sheets = {}
    for s in wb.find("m:sheets", XLSX_NS).findall("m:sheet", XLSX_NS):
        target = targets.get(s.get("{%s}id" % XLSX_NS["r"]), "")
        target = target.lstrip("/")
        path = target if target.startswith("xl/") else "xl/" + target
        if path not in z.namelist():
            continue
        root = ET.fromstring(z.read(path))
        rows = []
        for row in root.iter("{%s}row" % XLSX_NS["m"]):
            values = {}
            for c in row.findall("m:c", XLSX_NS):
                ref, t = c.get("r", ""), c.get("t")
                v = c.find("m:v", XLSX_NS)
                if t == "s" and v is not None:
                    val = shared[int(v.text)]
                elif t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter("{%s}t" % XLSX_NS["m"]))
                else:
                    val = v.text if v is not None else ""
                if ref:
                    values[col_index(ref)] = val
            if values:
                width = max(values) + 1
                rows.append([values.get(i, "") for i in range(width)])
        sheets[s.get("name")] = rows
    return sheets


def tables_from_file(path):
    """Yields (table name, rows) for every table in a file."""
    p = Path(path)
    data = p.read_bytes()
    suffix = p.suffix.lower()
    if suffix == ".zip":
        z = zipfile.ZipFile(io.BytesIO(data))
        for name in z.namelist():
            if name.lower().endswith(".csv"):
                yield name, read_csv_text(decode(z.read(name)))
            elif name.lower().endswith(".xlsx"):
                for sheet, rows in read_xlsx(z.read(name)).items():
                    yield sheet, rows
    elif suffix in (".xlsx", ".xlsm"):
        for sheet, rows in read_xlsx(data).items():
            yield sheet, rows
    elif suffix in (".csv", ".tsv", ".txt"):
        yield p.name, read_csv_text(decode(data))
    else:
        raise ValueError(f"unsupported file type: {p.name}")


def rows_from_json(obj):
    """Reads connector output: Search Analytics API rows, named rows, or Ahrefs keywords."""
    if isinstance(obj, dict):
        for key in ("rows", "keywords", "data", "results", "items"):
            if isinstance(obj.get(key), list):
                return rows_from_json(obj[key])
        return []
    if not isinstance(obj, list):
        return []
    rows = []
    for item in obj:
        if not isinstance(item, dict):
            continue
        low = {fold(k): v for k, v in item.items()}
        q = pg = None
        if isinstance(item.get("keys"), list):
            for k in item["keys"]:
                if is_url(k):
                    pg = k
                elif q is None:
                    q = k
        q = q or low.get("query") or low.get("keyword") or low.get("search query")
        pg = pg or low.get("page") or low.get("top_url") or low.get("url") or low.get("landing page")
        imp = to_number(low.get("impressions"), "int")
        if imp is None or (not q and not pg):
            continue
        rows.append({
            "query": str(q).strip() if q else None,
            "page": str(pg).strip() if pg else None,
            "clicks": to_number(low.get("clicks"), "int") or 0.0,
            "impressions": imp,
            "position": to_number(low.get("position")),
        })
    return rows


def load_file(path):
    """Returns (query rows, page rows, notes) from one file."""
    notes = []
    p = Path(path)
    if p.suffix.lower() == ".json":
        rows = rows_from_json(json.loads(p.read_text(encoding="utf-8")))
        qrows = [r for r in rows if r["query"]]
        prow = [r for r in rows if not r["query"] and r["page"]]
        return qrows, prow, notes, None
    qrows, prows, date_range = [], [], None
    for name, table in tables_from_file(path):
        if not table:
            continue
        kind = classify_table_name(name)
        if fold(Path(name).stem).startswith(("filter", "filtro", "filtre")):
            date_range = read_filters(table) or date_range
            continue
        if kind == "skip":
            continue
        rows = rows_from_table(table[0], table[1:], hint=kind)
        if not rows:
            continue
        if any(r["query"] for r in rows):
            qrows.extend(r for r in rows if r["query"])
            notes.append(f"{name}: {len(rows)} query rows")
        else:
            prows.extend(rows)
            notes.append(f"{name}: {len(rows)} page rows")
    return qrows, prows, notes, date_range


# ---------------------------------------------------------------- commands

def cmd_init(args):
    wd = Path(args.workdir)
    wd.mkdir(parents=True, exist_ok=True)
    cfg = read_json(wd / "config.json", {}) or {}
    resumed = bool(cfg)
    cfg.update({k: v for k, v in {
        "site": args.site, "brand": args.brand, "start": args.start, "end": args.end,
    }.items() if v})
    cfg.setdefault("created", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    write_json(wd / "config.json", cfg)
    out({"ok": True, "workdir": str(wd), "resumed": resumed, "config": cfg,
         "has_queries": (wd / "queries.json").exists(),
         "has_inventory": (wd / "inventory.json").exists()})


def aggregate_queries(rows):
    """Combines rows into one record per query, keeping the pages that showed for it."""
    by_q = {}
    for r in rows:
        key = fold(r["query"])
        rec = by_q.setdefault(key, {"query": r["query"], "clicks": 0.0, "impressions": 0.0,
                                    "_pos_weight": 0.0, "_pos_imp": 0.0, "pages": defaultdict(float)})
        rec["clicks"] += r["clicks"] or 0
        rec["impressions"] += r["impressions"] or 0
        if r["position"] is not None and r["impressions"]:
            rec["_pos_weight"] += r["position"] * r["impressions"]
            rec["_pos_imp"] += r["impressions"]
        if r.get("page"):
            rec["pages"][norm_url(r["page"])] += r["impressions"] or 0
    result = []
    for rec in by_q.values():
        pages = sorted(rec["pages"].items(), key=lambda kv: -kv[1])
        total = sum(v for _, v in pages) or 1
        result.append({
            "query": rec["query"],
            "clicks": int(round(rec["clicks"])),
            "impressions": int(round(rec["impressions"])),
            "position": round(rec["_pos_weight"] / rec["_pos_imp"], 1) if rec["_pos_imp"] else None,
            "pages": [{"page": p, "share": round(v / total, 3)} for p, v in pages[:5]],
        })
    result.sort(key=lambda r: -r["impressions"])
    return result


def cmd_load(args):
    wd = Path(args.workdir)
    if not (wd / "config.json").exists():
        fail("run init first", workdir=str(wd))
    all_q, all_p, notes, date_range = [], [], [], None
    for f in args.files:
        if not Path(f).exists():
            fail(f"file not found: {f}")
        try:
            q, p, n, dr = load_file(f)
        except (ValueError, zipfile.BadZipFile, ET.ParseError, json.JSONDecodeError) as e:
            fail(f"could not read {f}: {e}")
        all_q.extend(q)
        all_p.extend(p)
        notes.extend(n or [f"{Path(f).name}: {len(q)} query rows, {len(p)} page rows"])
        date_range = dr or date_range
    if args.append and (wd / "rows.json").exists():
        prev = read_json(wd / "rows.json", {})
        all_q = prev.get("queries", []) + all_q
        all_p = prev.get("pages", []) + all_p
    if not all_q:
        fail("no query rows found. Check that the file is a Search Console Performance export "
             "with a Queries table, or connector output with query, clicks and impressions.",
             notes=notes)
    write_json(wd / "rows.json", {"queries": all_q, "pages": all_p})
    queries = aggregate_queries(all_q)
    with_pages = sum(1 for r in queries if r["pages"])
    write_json(wd / "queries.json", queries)
    page_totals = defaultdict(lambda: {"clicks": 0.0, "impressions": 0.0})
    for r in all_p:
        t = page_totals[norm_url(r["page"])]
        t["clicks"] += r["clicks"] or 0
        t["impressions"] += r["impressions"] or 0
    if not page_totals:
        for r in all_q:
            if r.get("page"):
                t = page_totals[norm_url(r["page"])]
                t["clicks"] += r["clicks"] or 0
                t["impressions"] += r["impressions"] or 0
    pages = sorted(({"page": k, "clicks": int(v["clicks"]), "impressions": int(v["impressions"])}
                    for k, v in page_totals.items()), key=lambda r: -r["impressions"])
    write_json(wd / "pages.json", pages)
    cfg = read_json(wd / "config.json", {})
    if date_range:
        cfg["export_date_range"] = date_range
    cfg["loaded"] = {"files": [str(f) for f in args.files], "query_rows": len(all_q),
                     "queries": len(queries), "queries_with_pages": with_pages,
                     "pages": len(pages)}
    write_json(wd / "config.json", cfg)
    warnings = []
    if len(queries) in (999, 1000) and not with_pages:
        warnings.append("Exactly 1,000 queries: the Search Console export stops at 1,000 rows, "
                        "so less common queries are missing. A connector returns up to 50,000.")
    if not with_pages:
        warnings.append("The data has no page for each query, so the ranking page is unknown. "
                        "Topics are matched with pages by their words only.")
    out({"ok": True, "queries": len(queries), "query_rows": len(all_q),
         "queries_with_pages": with_pages, "pages": len(pages),
         "export_date_range": date_range, "impressions": sum(r["impressions"] for r in queries),
         "clicks": sum(r["clicks"] for r in queries), "notes": notes, "warnings": warnings})


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
        data = resp.read()
    if url.endswith(".gz") or data[:2] == b"\x1f\x8b":
        import gzip
        data = gzip.decompress(data)
    return data


def sitemap_urls(site, limit):
    """Collects page URLs from robots.txt sitemaps, /sitemap.xml and sitemap indexes."""
    base = site if "://" in site else "https://" + site
    root = "{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(base))
    seen, pages, errors, files = set(), [], [], 0
    queue = []
    try:
        robots = decode(fetch(root + "/robots.txt"))
        for line in robots.splitlines():
            if line.lower().startswith("sitemap:"):
                queue.append(line.split(":", 1)[1].strip())
    except Exception as e:  # noqa: BLE001
        errors.append(f"robots.txt: {e}")

    def drain(queue):
        nonlocal files
        while queue and files < MAX_SITEMAP_FILES and len(pages) < limit:
            sm = queue.pop(0)
            if sm in seen:
                continue
            seen.add(sm)
            try:
                data = fetch(sm)
                files += 1
                time.sleep(FETCH_DELAY)
                tree = ET.fromstring(data)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{sm}: {e}")
                continue
            locs = [el.text.strip() for el in tree.iter()
                    if el.tag.split("}")[-1] == "loc" and el.text]
            if tree.tag.split("}")[-1] == "sitemapindex":
                queue.extend(locs)
            else:
                pages.extend(locs)

    drain(queue)
    if not pages:
        drain([root + "/sitemap.xml", root + "/sitemap_index.xml"])
    return pages[:limit], files, errors


def page_record(url, title=None, h1=None):
    path = urllib.parse.urlsplit(url).path
    segs = [s for s in path.split("/") if s]
    low = [fold(s) for s in segs]
    archive = bool(low) and (low[0] in ARCHIVE_SEGMENTS or
                             any(a == "page" and b.isdigit() for a, b in zip(low, low[1:])))
    slug_text = " ".join(re.sub(r"\.(html?|php|aspx?)$", "", s) for s in segs
                         if fold(s) not in SECTION_SEGMENTS)
    tokens = set(core_tokens(slug_text))
    if title:
        tokens |= set(core_tokens(title))
    if h1:
        tokens |= set(core_tokens(h1))
    return {"url": norm_url(url), "title": title, "h1": h1, "home": not segs,
            "archive": archive, "tokens": sorted(tokens)}


def cmd_inventory(args):
    wd = Path(args.workdir)
    cfg = read_json(wd / "config.json")
    if cfg is None:
        fail("run init first", workdir=str(wd))
    site = args.site or cfg.get("site")
    urls, files, errors = [], 0, []
    if args.urls:
        text = Path(args.urls).read_text(encoding="utf-8")
        if args.urls.endswith(".json"):
            obj = json.loads(text)
            items = obj if isinstance(obj, list) else obj.get("pages") or obj.get("urls") or []
            urls = [i if isinstance(i, str) else i.get("url") for i in items]
        else:
            urls = re.findall(r"https?://\S+", text)
    elif site and not args.no_fetch:
        urls, files, errors = sitemap_urls(site, args.max)
    titles = {}
    if args.titles:
        for item in read_json(args.titles, []) or []:
            if isinstance(item, dict) and item.get("url"):
                titles[norm_url(item["url"])] = item
    gsc_pages = [p["page"] for p in read_json(wd / "pages.json", []) or []]
    host = bare_host(site) if site else None
    combined, seen = [], set()
    for u in list(urls) + gsc_pages + list(titles):
        if not u or not is_url(u):
            continue
        n = norm_url(u)
        if host and bare_host(n) != host:
            continue
        if n in seen:
            continue
        seen.add(n)
        t = titles.get(n, {})
        combined.append(page_record(n, t.get("title"), t.get("h1")))
    write_json(wd / "inventory.json", combined)
    no_words = sum(1 for p in combined if not p["tokens"] and not p["home"])
    out({"ok": True, "pages": len(combined), "from_sitemaps": len(urls),
         "sitemap_files": files, "from_search_console": len(gsc_pages),
         "with_titles": sum(1 for p in combined if p["title"] or p["h1"]),
         "archives": sum(1 for p in combined if p["archive"]),
         "pages_without_words_in_url": no_words, "errors": errors[:10],
         "warnings": (["Many URLs have no words in them; add titles with --titles for better matching."]
                      if combined and no_words > len(combined) * 0.3 else [])})


def brand_terms(raw):
    terms = [compact(t) for t in (raw or "").split(",")]
    return [t for t in terms if len(t) >= 3]


def cluster_queries(queries):
    """Groups queries whose topic words overlap (Jaccard JOIN or more with the group's lead query)."""
    df = defaultdict(int)
    for q in queries:
        for t in set(q["core"]):
            df[t] += 1
    common = {t for t, n in df.items() if n > max(50, len(queries) * 0.2)}
    clusters, index = [], defaultdict(list)
    for q in queries:  # sorted by impressions, highest first
        qs = set(q["core"])
        best, best_sim = None, 0.0
        if qs:
            cand = set()
            for t in qs - common or qs:
                cand.update(index[t])
            for ci in cand:
                head = clusters[ci]["head"]
                inter = len(qs & head)
                if not inter:
                    continue
                sim = inter / len(qs | head)
                if sim > best_sim:
                    best, best_sim = ci, sim
        if best is not None and best_sim >= JOIN:
            clusters[best]["members"].append(q)
        else:
            clusters.append({"head": qs, "members": [q]})
            for t in qs:
                index[t].append(len(clusters) - 1)
    return clusters


def page_weights(inventory):
    df = defaultdict(int)
    for p in inventory:
        for t in p["tokens"]:
            df[t] += 1
    n = max(len(inventory), 1)
    return lambda t: math.log(1 + n / (1 + df.get(t, 0)))


def is_full(topic, page_tokens, key_word):
    """True when a page has every topic word (one may be missing from topics of 4 or more words)."""
    missing = [t for t in topic if t not in page_tokens]
    return not missing or (len(topic) >= 4 and len(missing) == 1 and missing[0] != key_word)


def coverage(topic, page_tokens, weight):
    total = sum(w * weight(t) for t, w in topic.items())
    if not total:
        return 0.0
    hit = sum(w * weight(t) for t, w in topic.items() if t in page_tokens)
    return hit / total


def cmd_analyze(args):
    wd = Path(args.workdir)
    cfg = read_json(wd / "config.json")
    if cfg is None:
        fail("run init first", workdir=str(wd))
    queries = read_json(wd / "queries.json")
    if not queries:
        fail("no queries loaded; run load first")
    inventory = read_json(wd / "inventory.json", []) or []
    if not inventory:
        fail("no page list; run inventory first")
    brand = brand_terms(args.brand or cfg.get("brand"))
    if args.brand:
        cfg["brand"] = args.brand
    cfg["min_impressions"] = args.min_impressions
    write_json(wd / "config.json", cfg)

    kept, dropped_brand, dropped_low, no_topic = [], [], 0, 0
    for q in queries:
        c = compact(q["query"])
        if brand and any(b in c for b in brand):
            dropped_brand.append(q)
            continue
        if q["impressions"] < args.min_impressions:
            dropped_low += 1
            continue
        core = core_tokens(q["query"])
        if not core:
            no_topic += 1
            continue
        kept.append({**q, "core": core, "question": is_question(q["query"]),
                     "words": len(words(q["query"]))})

    by_url = {p["url"]: p for p in inventory}
    content_pages = [p for p in inventory if not p["archive"] and not p["home"]]
    weight = page_weights(inventory)
    clusters = []
    for cl in cluster_queries(kept):
        members = cl["members"]
        imp = sum(m["impressions"] for m in members)
        clicks = sum(m["clicks"] for m in members)
        pos_w = sum((m["position"] or 0) * m["impressions"] for m in members if m["position"] is not None)
        pos_i = sum(m["impressions"] for m in members if m["position"] is not None)
        topic = defaultdict(float)
        for m in members:
            for t in set(m["core"]):
                topic[t] += m["impressions"] / (imp or 1)
        topic = {t: w for t, w in topic.items() if w >= 0.5} or {t: 1.0 for t in members[0]["core"]}

        scored = []
        for p in content_pages:
            cov = coverage(topic, set(p["tokens"]), weight)
            if cov > 0:
                extra = len(set(p["tokens"]) - set(topic))
                scored.append((cov, -extra, p["url"]))
        scored.sort(reverse=True)
        best_url, best_cov = (scored[0][2], scored[0][0]) if scored else (None, 0.0)
        # The topic's most distinctive word: a page without it isn't about the topic.
        key_word = max(topic, key=lambda t: topic[t] * weight(t))
        best_tokens = set(by_url[best_url]["tokens"]) if best_url in by_url else set()

        rank = defaultdict(float)
        for m in members:
            for pg in m["pages"]:
                rank[pg["page"]] += pg["share"] * m["impressions"]
        ranking_url, ranking_share, ranking_cov, ranking_tokens = None, None, None, set()
        if rank:
            ranking_url, val = max(rank.items(), key=lambda kv: kv[1])
            ranking_share = round(val / (imp or 1), 2)
            rp = by_url.get(ranking_url) or page_record(ranking_url)
            ranking_cov = 0.0 if rp["home"] or rp["archive"] else coverage(topic, set(rp["tokens"]), weight)
            ranking_tokens = set(rp["tokens"])
        position = round(pos_w / pos_i, 1) if pos_i else None

        best_full = best_cov >= COVERED and is_full(topic, best_tokens, key_word)
        if ranking_url is not None:
            if ranking_cov >= COVERED and is_full(topic, ranking_tokens, key_word):
                status = "covered" if (position or 99) <= 10 else "weak_page"
            elif best_full and best_url != ranking_url:
                status = "wrong_page"
            elif ((best_cov >= PARTIAL and key_word in best_tokens) or
                  (ranking_cov >= PARTIAL and key_word in ranking_tokens)):
                status = "partial"
            else:
                status = "gap"
        else:
            if best_full:
                status = "covered" if (position or 99) <= 10 else "weak_page"
            elif best_cov >= PARTIAL and key_word in best_tokens:
                status = "partial"
            else:
                status = "gap"

        members.sort(key=lambda m: -m["impressions"])
        clusters.append({
            "label": members[0]["query"],
            "status": status,
            "queries_count": len(members),
            "impressions": int(imp),
            "clicks": int(clicks),
            "ctr": round(clicks / imp * 100, 2) if imp else 0.0,
            "position": position,
            "question_share": round(sum(1 for m in members if m["question"]) / len(members), 2),
            "long_tail_share": round(sum(1 for m in members if m["words"] >= 5) / len(members), 2),
            "topic_words": sorted(topic, key=lambda t: -topic[t]),
            "key_word": key_word,
            "best_page": best_url, "best_coverage": round(best_cov, 2),
            "ranking_page": ranking_url, "ranking_share": ranking_share,
            "ranking_coverage": None if ranking_cov is None else round(ranking_cov, 2),
            "queries": [{k: m[k] for k in ("query", "impressions", "clicks", "position")}
                        | {"question": m["question"]} for m in members[:25]],
        })
    clusters.sort(key=lambda c: -c["impressions"])
    for i, c in enumerate(clusters, 1):
        c["id"] = i
    write_json(wd / "clusters.json", clusters)

    total_imp = sum(q["impressions"] for q in queries)
    by_status = defaultdict(lambda: {"topics": 0, "queries": 0, "impressions": 0, "clicks": 0})
    for c in clusters:
        s = by_status[c["status"]]
        s["topics"] += 1
        s["queries"] += c["queries_count"]
        s["impressions"] += c["impressions"]
        s["clicks"] += c["clicks"]
    candidates = [c for c in clusters if c["status"] in ("gap", "partial", "wrong_page")]
    summary = {
        "site": cfg.get("site"),
        "date_range": cfg.get("export_date_range") or (
            f"{cfg['start']} to {cfg['end']}" if cfg.get("start") and cfg.get("end") else None),
        "queries_loaded": len(queries),
        "impressions_loaded": total_imp,
        "clicks_loaded": sum(q["clicks"] for q in queries),
        "ranking_page_known": any(q["pages"] for q in queries),
        "dropped_branded": {"queries": len(dropped_brand),
                            "impressions": sum(q["impressions"] for q in dropped_brand)},
        "dropped_low_impressions": dropped_low,
        "dropped_no_topic_words": no_topic,
        "min_impressions": args.min_impressions,
        "pages_in_inventory": len(inventory),
        "content_pages": len(content_pages),
        "topics": len(clusters),
        "by_status": dict(by_status),
        "candidates": len(candidates),
        "candidate_impressions": sum(c["impressions"] for c in candidates),
        "thresholds": {"covered": COVERED, "partial": PARTIAL, "join": JOIN},
        "generated": date.today().isoformat(),
    }
    write_json(wd / "summary.json", summary)
    top = [{k: c[k] for k in ("id", "label", "status", "queries_count", "impressions", "clicks",
                              "position", "question_share", "best_page", "best_coverage",
                              "ranking_page", "ranking_coverage")}
           for c in candidates[:args.top]]
    out({"ok": True, "summary": summary, "top_candidates": top})


def cmd_status(args):
    wd = Path(args.workdir)
    if not wd.exists():
        fail("work folder not found", workdir=str(wd))
    cfg = read_json(wd / "config.json", {})
    out({"ok": True, "workdir": str(wd), "config": cfg,
         "files": sorted(p.name for p in wd.iterdir() if p.is_file()),
         "summary": read_json(wd / "summary.json")})


def main():
    ap = argparse.ArgumentParser(description="Search Console query gaps")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init")
    p.add_argument("workdir")
    p.add_argument("--site")
    p.add_argument("--brand")
    p.add_argument("--start")
    p.add_argument("--end")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("load")
    p.add_argument("workdir")
    p.add_argument("files", nargs="+")
    p.add_argument("--append", action="store_true")
    p.set_defaults(func=cmd_load)

    p = sub.add_parser("inventory")
    p.add_argument("workdir")
    p.add_argument("--site")
    p.add_argument("--urls")
    p.add_argument("--titles")
    p.add_argument("--max", type=int, default=5000)
    p.add_argument("--no-fetch", action="store_true")
    p.set_defaults(func=cmd_inventory)

    p = sub.add_parser("analyze")
    p.add_argument("workdir")
    p.add_argument("--min-impressions", type=int, default=10)
    p.add_argument("--brand")
    p.add_argument("--top", type=int, default=40)
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser("status")
    p.add_argument("workdir")
    p.set_defaults(func=cmd_status)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
