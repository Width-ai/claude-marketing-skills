#!/usr/bin/env python3
"""
Competitor research for an AI Overview run, using two Pumice.ai APIs:

    Universal Search  POST https://app.pumice.ai/api/scraper/universal     {"query": ...}
    Smart Scraper     POST https://app.pumice.ai/api/scraper/smart-scrape  {"prompt": ..., "source_url": ...}

It reads plan.json (and, for `sources`, the AI Overview captures in results/) from
an aio_tracker.py work folder.

    rankings   For each query, gets Google's results with Universal Search and reads
               the top 3 results that aren't on the site being analyzed (a site that
               ranks #2 is compared with the pages at #1 and #3).
    sources    Reads every page the captured AI Overviews link to, other than the
               site's own pages and Google's own search and map links.

It adds to the work folder:
    rankings/<qid>.json   the ranking results for one query and the top pages picked
    sources.json          the pages each query's AI Overview links to
    scraped/<key>.json    the content of one page. Each URL is read once, even when it
                          both ranks and is cited, or shows up for several queries

The API key is read from the PUMICE_API_KEY environment variable. It is never
written to a file or printed.

Each call to `rankings` or `sources` stops starting new work after --minutes
(default 6), so it fits inside a 10-minute command. Run it again until it reports
that nothing is left.

Usage:
    pumice_research.py check
    pumice_research.py rankings <workdir> [--workers 4] [--minutes 6]
    pumice_research.py sources <workdir> [--workers 4] [--minutes 6] [--count]
    pumice_research.py status <workdir>
"""

import argparse
import hashlib
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

try:
    import requests
except ImportError:
    print("ERROR: Required packages not installed. Run: pip install -r requirements.txt")
    sys.exit(1)

BASE_URL = "https://app.pumice.ai"
SEARCH_PATH = "/api/scraper/universal"
SCRAPE_PATH = "/api/scraper/smart-scrape"
KEY_VAR = "PUMICE_API_KEY"
TOP_N = 3
SEARCH_TIMEOUT = 60
SCRAPE_TIMEOUT = 90
MAX_SEARCH_ATTEMPTS = 3
MAX_SCRAPE_ATTEMPTS = 2
TRACKING_PARAMS = ("utm_", "srsltid", "gclid", "fbclid")

SCRAPE_PROMPT = (
    "Return JSON describing the main content of this web page, with these keys: "
    "title (the page title), h1, meta_description, "
    "headings (every H2 and H3 heading in page order, as a list of strings), "
    "main_text (the full text of the main content, without navigation, menus, footer, "
    "cookie notices, ads or related-post lists), "
    "faqs (a list of objects with question and answer for each question answered on the page), "
    "lists_and_tables (a short description of each list or table in the main content and what it covers), "
    "facts (the specific numbers, prices, dates, statistics and named sources the page states), "
    "media (images, videos, calculators or other tools in the main content, briefly described), "
    "author, date_published, date_updated, "
    "word_count (the approximate number of words in main_text). "
    "Use N/A for anything the page does not have."
)


class AuthError(Exception):
    pass


class ApiError(Exception):
    pass


# ---------- helpers ----------

def plural(n: int, one: str, many: str = "") -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        return default


def write_json(path: Path, data) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def host_of(url: str) -> str:
    host = urlparse(url if "//" in url else "//" + url).netloc.lower()
    host = host.split("@")[-1].split(":")[0]
    return host[4:] if host.startswith("www.") else host


def clean_url(url: str) -> str:
    """Unwrap Google redirect links, drop fragments and tracking parameters."""
    url = (url or "").strip()
    if not url:
        return ""
    parsed = urlparse(url)
    if parsed.path == "/url" and ("google." in parsed.netloc or not parsed.netloc):
        target = parse_qs(parsed.query).get("q") or parse_qs(parsed.query).get("url")
        if target:
            url = target[0]
            parsed = urlparse(url)
    query = [(k, v) for k, v in parse_qs(parsed.query, keep_blank_values=True).items()
             if not k.lower().startswith(TRACKING_PARAMS)]
    flat = [(k, item) for k, values in query for item in values]
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path, "", urlencode(flat), ""))


def same_page(a: str, b: str) -> bool:
    pa, pb = urlparse(clean_url(a)), urlparse(clean_url(b))
    return host_of(a) == host_of(b) and (pa.path.rstrip("/") or "/") == (pb.path.rstrip("/") or "/")


def on_domain(url: str, domain: str) -> bool:
    host = host_of(url)
    return bool(domain) and (host == domain or host.endswith("." + domain))


def is_google_link(url: str) -> bool:
    """Google's own search, map and redirect links, which aren't pages to compare with."""
    host = host_of(url)
    if not re.search(r"(^|\.)google\.[a-z.]+$", host):
        return False
    return urlparse(url).path.startswith(("/search", "/maps", "/url", "/aclk", "/sorry"))


def scrape_key(url: str) -> str:
    return hashlib.sha1(clean_url(url).encode("utf-8")).hexdigest()[:16]


def api_key() -> str:
    key = os.environ.get(KEY_VAR, "").strip()
    if not key:
        sys.exit(f"ERROR: {KEY_VAR} is not set. Add your Pumice.ai API key to your shell profile "
                 f"(for example: export {KEY_VAR}=...), open a new terminal, and start Claude Code again.")
    return key


def post(path: str, payload: dict, timeout: int, attempts: int):
    headers = {"x-api-key": api_key(), "Content-Type": "application/json", "Accept": "application/json"}
    last = "unknown error"
    for attempt in range(1, attempts + 1):
        try:
            resp = requests.post(BASE_URL + path, headers=headers, json=payload, timeout=timeout)
        except requests.exceptions.Timeout:
            last = f"no response from Pumice.ai within {timeout} seconds"
        except requests.exceptions.RequestException as exc:
            last = f"could not reach Pumice.ai ({type(exc).__name__})"
        else:
            if resp.status_code in (401, 403):
                raise AuthError(f"Pumice.ai rejected the API key (HTTP {resp.status_code}). "
                                f"Check the value of {KEY_VAR}.")
            if resp.status_code == 200:
                try:
                    return resp.json()
                except ValueError:
                    raise ApiError("Pumice.ai returned a response that is not JSON")
            last = f"HTTP {resp.status_code}: {resp.text[:200].strip()}"
            if resp.status_code != 429 and resp.status_code < 500:
                raise ApiError(last)
        if attempt < attempts:
            time.sleep(5 * attempt)
    raise ApiError(last)


def parse_results(data) -> list:
    if isinstance(data, dict):
        if data.get("error") and not (data.get("results") or data.get("organic_results")):
            raise ApiError(str(data["error"])[:200])
        items = data.get("results") or data.get("organic_results") or []
    elif isinstance(data, list):
        items = data
    else:
        items = []
    out, seen = [], set()
    for i, r in enumerate(items, 1):
        if not isinstance(r, dict) or not r.get("link"):
            continue
        key = clean_url(r["link"]).rstrip("/")
        if key in seen:
            continue
        seen.add(key)
        position = r.get("position") if isinstance(r.get("position"), int) else i
        out.append({"position": position, "title": r.get("title") or "", "url": r["link"],
                    "domain": host_of(r["link"]), "snippet": r.get("snippet") or ""})
    out.sort(key=lambda r: r["position"])
    return out


def scrape_failed(data) -> bool:
    if not data:
        return True
    if isinstance(data, dict) and data.get("error") and len(data) <= 2:
        return True
    return False


def workdir_paths(workdir: str):
    root = Path(workdir).expanduser()
    plan = read_json(root / "plan.json")
    if plan is None:
        sys.exit(f"ERROR: no plan.json in {root}. Run aio_tracker.py init and validate first.")
    rankings, scraped = root / "rankings", root / "scraped"
    scraped.mkdir(exist_ok=True)
    return root, plan, rankings, scraped


def queries(plan: dict):
    for page in plan.get("pages", []):
        for q in page.get("queries", []):
            if q.get("id"):
                yield page, q


def search_todo(plan: dict, rankings: Path):
    for page, q in queries(plan):
        data = read_json(rankings / f"{q['id']}.json")
        if data is None or (data.get("status") == "error" and data.get("attempts", 0) < MAX_SEARCH_ATTEMPTS):
            yield page, q, data


def ranking_pages(plan: dict, rankings: Path) -> dict:
    """{scrape_key: url} for the top pages picked for every searched query."""
    pages = {}
    for page, q in queries(plan):
        data = read_json(rankings / f"{q['id']}.json") or {}
        if data.get("status") == "ok":
            for t in data.get("top", []):
                pages.setdefault(t["scrape_key"], t["url"])
    return pages


def build_sources(plan: dict, results_dir: Path) -> dict:
    """The pages each captured AI Overview links to, minus the site's own and Google's links."""
    domain = plan.get("domain", "")
    by_query = {}
    for page, q in queries(plan):
        data = read_json(results_dir / f"{q['id']}.json")
        if not data or data.get("status") != "found":
            continue
        items, seen = [], set()
        for src in data.get("sources") or []:
            raw = src.get("url", "") if isinstance(src, dict) else str(src)
            url = clean_url(raw)
            if not url.startswith(("http://", "https://")) or on_domain(url, domain) or is_google_link(url):
                continue
            key = scrape_key(url)
            if key in seen:
                continue
            seen.add(key)
            items.append({"url": url, "domain": host_of(url), "scrape_key": key,
                          "title": (src.get("title") if isinstance(src, dict) else "") or ""})
        by_query[q["id"]] = items
    return {"updated": now(), "by_query": by_query}


def source_pages(index: dict) -> dict:
    pages = {}
    for items in (index or {}).get("by_query", {}).values():
        for item in items:
            pages.setdefault(item["scrape_key"], item["url"])
    return pages


def scrape_todo(pages: dict, scraped: Path) -> dict:
    todo = {}
    for key, url in pages.items():
        existing = read_json(scraped / f"{key}.json")
        if existing is None or (existing.get("status") == "error"
                                and existing.get("attempts", 0) < MAX_SCRAPE_ATTEMPTS):
            todo[key] = (url, existing)
    return todo


def scrape_counts(pages: dict, scraped: Path):
    ok = failed = 0
    for key in pages:
        data = read_json(scraped / f"{key}.json")
        if data and data.get("status") == "ok":
            ok += 1
        elif data and data.get("attempts", 0) >= MAX_SCRAPE_ATTEMPTS:
            failed += 1
    return ok, failed, len(pages) - ok - failed


# ---------- work ----------

def do_search(plan: dict, page: dict, q: dict, previous, rankings: Path, top: int) -> str:
    attempts = (previous or {}).get("attempts", 0) + 1
    record = {"query_id": q["id"], "query": q["text"], "page": page["url"],
              "searched_at": now(), "attempts": attempts}
    try:
        results = parse_results(post(SEARCH_PATH, {"query": q["text"]}, SEARCH_TIMEOUT, 2))
    except ApiError as exc:
        record.update(status="error", error=str(exc))
        write_json(rankings / f"{q['id']}.json", record)
        return "error"
    domain = plan.get("domain", "")
    site_pos = next((r["position"] for r in results if on_domain(r["url"], domain)), None)
    page_pos = next((r["position"] for r in results if same_page(r["url"], page["url"])), None)
    picked = [r for r in results[:top] if not on_domain(r["url"], domain)]
    record.update(status="ok", results_returned=len(results), site_position=site_pos,
                  page_position=page_pos, top_n=top,
                  top=[{"position": r["position"], "url": r["url"], "domain": r["domain"],
                        "title": r["title"], "scrape_key": scrape_key(r["url"])} for r in picked],
                  results=results)
    write_json(rankings / f"{q['id']}.json", record)
    return "ok"


def do_scrape(key: str, url: str, previous, scraped: Path) -> str:
    attempts = (previous or {}).get("attempts", 0) + 1
    record = {"url": url, "scraped_at": now(), "attempts": attempts}
    try:
        data = post(SCRAPE_PATH, {"prompt": SCRAPE_PROMPT, "source_url": url}, SCRAPE_TIMEOUT, 2)
    except ApiError as exc:
        record.update(status="error", error=str(exc))
        write_json(scraped / f"{key}.json", record)
        return "error"
    if scrape_failed(data):
        record.update(status="error", error="Pumice.ai returned no content for this page",
                      data=data)
    else:
        record.update(status="ok", data=data)
    write_json(scraped / f"{key}.json", record)
    return record["status"]


def run_pool(jobs, workers: int, deadline: float, label: str):
    """Run (callable, args) jobs, starting none after the deadline. Returns status counts."""
    counts = {"ok": 0, "error": 0, "not_started": 0}
    jobs = list(jobs)
    if not jobs:
        return counts
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures, queue = set(), iter(jobs)
        done_count = 0

        def submit_next() -> bool:
            if time.monotonic() >= deadline:
                return False
            job = next(queue, None)
            if job is None:
                return False
            futures.add(pool.submit(job[0], *job[1]))
            return True

        for _ in range(workers):
            if not submit_next():
                break
        while futures:
            finished = next(as_completed(futures))
            futures.discard(finished)
            try:
                counts[finished.result()] += 1
            except AuthError as exc:
                for f in futures:
                    f.cancel()
                sys.exit(f"ERROR: {exc}")
            done_count += 1
            if done_count % 10 == 0:
                print(f"  {label}: {done_count} of {len(jobs)} done", flush=True)
            submit_next()
        counts["not_started"] = len(jobs) - done_count
    return counts


def cmd_check(args) -> None:
    api_key()
    print(f"{KEY_VAR} is set.")


def scrape_all(pages: dict, scraped: Path, workers: int, deadline: float, label: str) -> dict:
    todo = scrape_todo(pages, scraped)
    jobs = [(do_scrape, (key, url, prev, scraped)) for key, (url, prev) in todo.items()]
    if jobs and time.monotonic() < deadline:
        print(f"Reading {plural(len(jobs), label)} with the Pumice.ai Smart Scraper...", flush=True)
    return run_pool(jobs, workers, deadline, "pages")


def cmd_rankings(args) -> None:
    root, plan, rankings, scraped = workdir_paths(args.workdir)
    api_key()
    rankings.mkdir(exist_ok=True)
    deadline = time.monotonic() + args.minutes * 60

    searches = [(do_search, (plan, page, q, prev, rankings, TOP_N))
                for page, q, prev in search_todo(plan, rankings)]
    if searches:
        print(f"Searching {plural(len(searches), 'query', 'queries')} with Pumice.ai Universal Search...", flush=True)
    s = run_pool(searches, args.workers, deadline, "searches")
    c = scrape_all(ranking_pages(plan, rankings), scraped, args.workers, deadline, "ranking page")

    calls = s["ok"] + s["error"] + c["ok"] + c["error"]
    print(f"This run: {plural(s['ok'] + s['error'], 'search', 'searches')} ({s['error']} failed), "
          f"{plural(c['ok'] + c['error'], 'page scrape')} ({c['error']} failed); "
          f"{plural(calls, 'Pumice.ai call')}.")
    print_rankings_status(plan, rankings, scraped)


def cmd_sources(args) -> None:
    root, plan, rankings, scraped = workdir_paths(args.workdir)
    index = build_sources(plan, root / "results")
    write_json(root / "sources.json", index)
    pages = source_pages(index)
    if args.count:
        ok, failed, left = scrape_counts(pages, scraped)
        print(f"{plural(len(index['by_query']), 'AI Overview')} link to {plural(len(pages), 'page')} on other sites. "
              f"{plural(left, 'page')} still to read ({ok} read, {failed} gave up).")
        return
    api_key()
    deadline = time.monotonic() + args.minutes * 60
    c = scrape_all(pages, scraped, args.workers, deadline, "cited page")
    print(f"This run: {plural(c['ok'] + c['error'], 'page scrape')} ({c['error']} failed).")
    print_sources_status(index, scraped)


def print_rankings_status(plan: dict, rankings: Path, scraped: Path) -> bool:
    total = ok = failed = 0
    for page, q in queries(plan):
        total += 1
        data = read_json(rankings / f"{q['id']}.json")
        if data and data.get("status") == "ok":
            ok += 1
        elif data and data.get("attempts", 0) >= MAX_SEARCH_ATTEMPTS:
            failed += 1
    pages = ranking_pages(plan, rankings)
    p_ok, p_failed, p_left = scrape_counts(pages, scraped)
    left = total - ok - failed
    print(f"Rankings: {ok} of {total} queries searched ({failed} gave up after {MAX_SEARCH_ATTEMPTS} tries); "
          f"{p_ok} of {len(pages)} ranking pages read ({p_failed} gave up after {MAX_SCRAPE_ATTEMPTS} tries)")
    if left or p_left:
        print(f"Rankings not done: {plural(left, 'search', 'searches')} and "
              f"{plural(p_left, 'page scrape')} left. Run again to continue.")
        return False
    print("Rankings done: nothing left to search or read.")
    return True


def print_sources_status(index: dict, scraped: Path) -> bool:
    pages = source_pages(index)
    ok, failed, left = scrape_counts(pages, scraped)
    print(f"Cited pages: {ok} of {len(pages)} read ({failed} gave up after {MAX_SCRAPE_ATTEMPTS} tries)")
    if left:
        print(f"Cited pages not done: {plural(left, 'page scrape')} left. Run again to continue.")
        return False
    print("Cited pages done: nothing left to read.")
    return True


def cmd_status(args) -> None:
    root, plan, rankings, scraped = workdir_paths(args.workdir)
    shown = False
    if rankings.exists() and any(rankings.glob("*.json")):
        print_rankings_status(plan, rankings, scraped)
        shown = True
    index = read_json(root / "sources.json")
    if index is not None:
        print_sources_status(index, scraped)
        shown = True
    if not shown:
        print("Nothing started yet: run rankings or sources.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Competitor research for an AI Overview run, with Pumice.ai.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("check", help=f"confirm {KEY_VAR} is set (does not print it)")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("rankings", help="search each query and read the top-ranking pages")
    p.add_argument("workdir")
    p.add_argument("--workers", type=int, default=4, help="calls to run at the same time (default 4)")
    p.add_argument("--minutes", type=float, default=6, help="stop starting new calls after this long (default 6)")
    p.set_defaults(func=cmd_rankings)

    p = sub.add_parser("sources", help="read the pages the captured AI Overviews link to")
    p.add_argument("workdir")
    p.add_argument("--workers", type=int, default=4, help="calls to run at the same time (default 4)")
    p.add_argument("--minutes", type=float, default=6, help="stop starting new calls after this long (default 6)")
    p.add_argument("--count", action="store_true", help="only count the pages to read; make no calls")
    p.set_defaults(func=cmd_sources)

    p = sub.add_parser("status", help="show progress")
    p.add_argument("workdir")
    p.set_defaults(func=cmd_status)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
