#!/usr/bin/env python3
"""
Track an AI Overview gap analysis: the pages, the queries written for each page,
the AI Overview captured for each query, and Claude's analysis of each page.

Claude does the searching (in Chrome) and the analysis. This script keeps the
run resumable and does the counting, so a 250-search run can stop and pick up
where it left off, and the numbers in the report are computed, not estimated.

Work folder layout:
    plan.json             site, location, pages and their queries
    results/<qid>.json    one AI Overview capture per query
    analysis/<pid>.json   Claude's comparison of the AI Overviews with the page
    analysis/site.json    optional site-wide priorities
    rankings/<qid>.json   optional: Google rankings for a query (pumice_research.py)
    sources.json          optional: the pages each AI Overview links to (pumice_research.py)
    scraped/<key>.json    optional: content of a ranking or cited page (pumice_research.py)
    stats.json            written by the report command

Usage:
    aio_tracker.py init <workdir> --site <url> [--location us] [--language en]
    aio_tracker.py validate <workdir>
    aio_tracker.py next <workdir> [--count 5] [--json]
    aio_tracker.py status <workdir>
    aio_tracker.py report <workdir> [--out GEO-AI-OVERVIEWS.md]
"""

import argparse
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, quote_plus, urlencode, urlparse, urlunparse

MAX_PAGES = 50
QUERIES_PER_PAGE = 5
STATUSES = {"found", "none", "error", "blocked"}
AIO_KEYS = ("missing", "covered", "conflicts", "format_notes")
RANKING_KEYS = ("ranking_gaps", "ranking_format")
SOURCE_KEYS = ("source_gaps", "source_format")
RETRY_STATUSES = {"error", "blocked"}
TRACKING_PARAMS = ("utm_", "srsltid", "gclid", "fbclid")


# ---------- helpers ----------

def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except json.JSONDecodeError as exc:
        sys.exit(f"ERROR: {path} is not valid JSON ({exc})")


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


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
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path,
                       "", urlencode(flat), ""))


def same_page(a: str, b: str) -> bool:
    pa, pb = urlparse(clean_url(a)), urlparse(clean_url(b))
    return (host_of(a) == host_of(b)
            and (pa.path.rstrip("/") or "/") == (pb.path.rstrip("/") or "/"))


def on_domain(url: str, domain: str) -> bool:
    host = host_of(url)
    return host == domain or host.endswith("." + domain)


def search_url(query: str, plan: dict) -> str:
    url = "https://www.google.com/search?q=" + quote_plus(query)
    if plan.get("language"):
        url += "&hl=" + plan["language"]
    if plan.get("location"):
        url += "&gl=" + plan["location"]
    return url


def plural(n: int, one: str, many: str = "") -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def pct(part: int, whole: int) -> str:
    return f"{round(100 * part / whole)}%" if whole else "n/a"


def paths(workdir: str):
    root = Path(workdir).expanduser()
    return root, root / "plan.json", root / "results", root / "analysis"


def load(workdir: str):
    root, plan_path, results_dir, analysis_dir = paths(workdir)
    plan = read_json(plan_path)
    if plan is None:
        sys.exit(f"ERROR: no plan.json in {root}. Run init first.")
    return root, plan_path, results_dir, analysis_dir, plan


def all_queries(plan: dict):
    for page in plan.get("pages", []):
        for q in page.get("queries", []):
            yield page, q


def load_result(results_dir: Path, qid: str):
    data = read_json(results_dir / f"{qid}.json")
    if data is None:
        return None
    status = data.get("status")
    if status not in STATUSES:
        sys.exit(f"ERROR: results/{qid}.json has status {status!r}; use one of {sorted(STATUSES)}")
    return data


# ---------- commands ----------

def cmd_init(args) -> None:
    root, plan_path, results_dir, analysis_dir = paths(args.workdir)
    results_dir.mkdir(parents=True, exist_ok=True)
    analysis_dir.mkdir(parents=True, exist_ok=True)
    if plan_path.exists():
        plan = read_json(plan_path)
        print(f"Resuming the run in {root} ({len(plan.get('pages', []))} pages planned).")
        return
    plan = {
        "site": args.site,
        "domain": host_of(args.site),
        "created": date.today().isoformat(),
        "location": args.location or "",
        "language": args.language or "",
        "pages": [],
    }
    write_json(plan_path, plan)
    print(f"Created {plan_path}. Add pages and queries to it, then run validate.")


def cmd_validate(args) -> None:
    root, plan_path, results_dir, analysis_dir, plan = load(args.workdir)
    pages = plan.get("pages", [])
    problems, warnings = [], []
    if not pages:
        problems.append("plan.json has no pages")
    if len(pages) > MAX_PAGES:
        problems.append(f"{len(pages)} pages planned; the limit is {MAX_PAGES}")
    seen_urls, seen_queries = set(), {}
    for i, page in enumerate(pages, 1):
        page.setdefault("id", f"p{i:02d}")
        if not page.get("url"):
            problems.append(f"page {page['id']} has no url")
            continue
        key = clean_url(page["url"]).rstrip("/")
        if key in seen_urls:
            warnings.append(f"{page['url']} is listed twice")
        seen_urls.add(key)
        if not on_domain(page["url"], plan.get("domain", "")):
            warnings.append(f"{page['url']} is not on {plan.get('domain')}")
        queries = []
        for j, q in enumerate(page.get("queries", []), 1):
            text = (q.get("text") if isinstance(q, dict) else str(q)).strip()
            if not text:
                continue
            queries.append({"id": f"{page['id']}-q{j}", "text": text})
            norm = " ".join(text.lower().split())
            if norm in seen_queries:
                warnings.append(f"query {text!r} repeats {seen_queries[norm]}")
            else:
                seen_queries[norm] = f"{page['id']}-q{j}"
        page["queries"] = queries
        if len(queries) != QUERIES_PER_PAGE:
            warnings.append(f"page {page['id']} has {len(queries)} queries, not {QUERIES_PER_PAGE}")
    write_json(plan_path, plan)
    total = sum(len(p.get("queries", [])) for p in pages)
    print(f"{plural(len(pages), 'page')}, {plural(total, 'query', 'queries')}.")
    for w in warnings:
        print(f"WARNING: {w}")
    for p in problems:
        print(f"ERROR: {p}")
    if problems:
        sys.exit(1)


def pending(plan: dict, results_dir: Path):
    for page, q in all_queries(plan):
        result = load_result(results_dir, q["id"])
        if result is None or result["status"] in RETRY_STATUSES:
            yield page, q, result


def cmd_next(args) -> None:
    root, plan_path, results_dir, analysis_dir, plan = load(args.workdir)
    batch = []
    for page, q, result in pending(plan, results_dir):
        batch.append({
            "query_id": q["id"],
            "query": q["text"],
            "page": page["url"],
            "search_url": search_url(q["text"], plan),
            "retry": result["status"] if result else None,
        })
        if len(batch) >= args.count:
            break
    if args.json:
        print(json.dumps(batch, indent=2, ensure_ascii=False))
        return
    if not batch:
        print("No queries left to search.")
        return
    for item in batch:
        retry = f"  (retry after {item['retry']})" if item["retry"] else ""
        print(f"{item['query_id']}  {item['query']}{retry}\n    {item['search_url']}")


def cmd_status(args) -> None:
    root, plan_path, results_dir, analysis_dir, plan = load(args.workdir)
    counts = Counter()
    for page, q in all_queries(plan):
        result = load_result(results_dir, q["id"])
        counts[result["status"] if result else "pending"] += 1
    total = sum(counts.values())
    searched = counts["found"] + counts["none"]
    analyzed = sum(1 for p in plan.get("pages", []) if (analysis_dir / f"{p['id']}.json").exists())
    print(f"Queries: {total}  searched: {searched}  pending: {counts['pending']}  "
          f"blocked: {counts['blocked']}  errors: {counts['error']}")
    print(f"AI Overviews found: {counts['found']} of {searched} searched ({pct(counts['found'], searched)})")
    print(f"Pages analyzed: {analyzed} of {len(plan.get('pages', []))}")


def load_ranking(rankings_dir: Path, qid: str):
    return read_json(rankings_dir / f"{qid}.json")


def rank_text(r) -> str:
    if r is None:
        return "Not searched"
    if r.get("status") != "ok":
        return "Failed"
    if r.get("page_position"):
        return f"#{r['page_position']}"
    if r.get("site_position"):
        return f"Other page #{r['site_position']}"
    return f"Not in top {r.get('results_returned') or 10}"


def sources_counts(root: Path):
    """How many cited pages pumice_research.py found and read, or None if it didn't run."""
    index = read_json(root / "sources.json")
    if index is None:
        return None
    keys = {i["scrape_key"] for items in index.get("by_query", {}).values() for i in items}
    read = sum(1 for k in keys if (read_json(root / "scraped" / f"{k}.json") or {}).get("status") == "ok")
    return {"pages": len(keys), "read": read}


def compute(plan: dict, results_dir: Path, analysis_dir: Path) -> dict:
    domain = plan.get("domain", "")
    rankings_dir = results_dir.parent / "rankings"
    status_counts = Counter()
    domain_counts = Counter()
    rank_domain_counts = Counter()
    pages_out = []
    found_total = site_cited_total = page_cited_total = 0
    covered_total = missing_total = 0
    ranked_total = site_top3 = site_top10 = page_top10 = 0
    times = []
    for page in plan.get("pages", []):
        rows = []
        found = site_cited = page_cited = 0
        ranked = page_ranked_top10 = 0
        for q in page.get("queries", []):
            raw_ranking = load_ranking(rankings_dir, q["id"])
            ranking = raw_ranking if raw_ranking and raw_ranking.get("status") == "ok" else None
            if ranking:
                ranked += 1
                pos, ppos = ranking.get("site_position"), ranking.get("page_position")
                site_top3 += bool(pos and pos <= 3)
                site_top10 += bool(pos and pos <= 10)
                page_ranked_top10 += bool(ppos and ppos <= 10)
                for d in {t.get("domain") or host_of(t["url"]) for t in ranking.get("top", [])}:
                    rank_domain_counts[d] += 1
            result = load_result(results_dir, q["id"])
            status = result["status"] if result else "pending"
            status_counts[status] += 1
            if result and result.get("searched_at"):
                times.append(result["searched_at"])
            sources = []
            for s in (result or {}).get("sources", []) or []:
                url = clean_url(s.get("url", "") if isinstance(s, dict) else str(s))
                if url:
                    sources.append({"title": (s.get("title") if isinstance(s, dict) else "") or "", "url": url})
            cites_site = any(on_domain(s["url"], domain) for s in sources)
            cites_page = any(same_page(s["url"], page["url"]) for s in sources)
            if status == "found":
                found += 1
                site_cited += cites_site
                page_cited += cites_page
                for d in {host_of(s["url"]) for s in sources}:
                    if d and not on_domain("https://" + d, domain):
                        domain_counts[d] += 1
            rows.append({
                "id": q["id"], "query": q["text"], "status": status,
                "cites_site": cites_site, "cites_page": cites_page,
                "top_sources": list(dict.fromkeys(host_of(s["url"]) for s in sources))[:3],
                "rank": rank_text(raw_ranking),
                "top_ranking": [t.get("domain") or host_of(t["url"]) for t in (ranking or {}).get("top", [])],
            })
        analysis = read_json(analysis_dir / f"{page['id']}.json", {}) or {}
        covered = len(analysis.get("covered", []))
        missing = len(analysis.get("missing", []))
        found_total += found
        site_cited_total += site_cited
        page_cited_total += page_cited
        covered_total += covered
        missing_total += missing
        ranked_total += ranked
        page_top10 += page_ranked_top10
        pages_out.append({
            "id": page["id"], "url": page["url"], "title": page.get("title") or page["url"],
            "queries": rows, "aio_count": found, "site_cited": site_cited, "page_cited": page_cited,
            "covered": covered, "missing": missing,
            "coverage": round(100 * covered / (covered + missing)) if covered + missing else None,
            "ranked": ranked, "page_top10": page_ranked_top10,
            "analysis": analysis,
        })
    searched = status_counts["found"] + status_counts["none"]
    return {
        "site": plan.get("site"), "domain": domain,
        "location": plan.get("location", ""), "language": plan.get("language", ""),
        "first_search": min(times) if times else None, "last_search": max(times) if times else None,
        "queries_total": sum(status_counts.values()), "searched": searched,
        "found": status_counts["found"], "none": status_counts["none"],
        "blocked": status_counts["blocked"], "errors": status_counts["error"],
        "pending": status_counts["pending"],
        "site_cited": site_cited_total, "page_cited": page_cited_total,
        "pages_cited": sum(1 for p in pages_out if p["page_cited"]),
        "covered_points": covered_total, "missing_points": missing_total,
        "coverage": round(100 * covered_total / (covered_total + missing_total)) if covered_total + missing_total else None,
        "top_domains": domain_counts.most_common(15),
        "ranked": ranked_total, "site_top3": site_top3, "site_top10": site_top10, "page_top10": page_top10,
        "top_ranking_domains": rank_domain_counts.most_common(15),
        "sources": sources_counts(results_dir.parent),
        "pages": pages_out,
    }


def bullet_items(items) -> list:
    out = []
    for item in items or []:
        if isinstance(item, dict):
            text = item.get("point") or item.get("text") or ""
            extra = []
            if item.get("seen_in"):
                extra.append("seen in " + ", ".join(item["seen_in"]))
            line = f"- {text}"
            if extra:
                line += f" ({'; '.join(extra)})"
            if item.get("suggestion"):
                line += f". Add: {item['suggestion']}"
            out.append(line)
        elif str(item).strip():
            out.append(f"- {item}")
    return out


def render(stats: dict, site_notes: dict) -> str:
    d = stats["domain"]
    lines = [f"# AI Overview Gap Analysis: {d}", ""]
    when = ""
    if stats["first_search"]:
        first, last = stats["first_search"][:10], stats["last_search"][:10]
        when = first if first == last else f"{first} to {last}"
    where = ", ".join(x for x in (stats["location"].upper(), stats["language"]) if x) or "your browser's default"
    lines += [f"Searched {when or 'not yet'} in Google ({where}). "
              f"{plural(len(stats['pages']), 'page')}, {plural(stats['queries_total'], 'query', 'queries')}.", ""]

    if site_notes.get("priorities"):
        lines += ["## Top priorities", ""]
        lines += [f"{i}. {p}" for i, p in enumerate(site_notes["priorities"], 1)]
        lines.append("")

    lines += ["## Summary", "", "| Measure | Result |", "|---|---|",
              f"| Queries searched | {stats['searched']} of {stats['queries_total']} |",
              f"| Queries that showed an AI Overview | {stats['found']} ({pct(stats['found'], stats['searched'])}) |",
              f"| AI Overviews citing {d} | {stats['site_cited']} ({pct(stats['site_cited'], stats['found'])} of AI Overviews) |",
              f"| AI Overviews citing the page the query was written for | {stats['page_cited']} ({pct(stats['page_cited'], stats['found'])}) |",
              f"| Pages cited at least once | {stats['pages_cited']} of {len(stats['pages'])} |",
              f"| AI Overview points the pages already cover | "
              + (f"{stats['coverage']}% ({stats['covered_points']} of {stats['covered_points'] + stats['missing_points']})"
                 if stats["coverage"] is not None else "not analyzed yet") + " |"]
    if stats["blocked"] or stats["errors"] or stats["pending"]:
        lines.append(f"| Not searched yet, blocked or failed | {stats['pending'] + stats['blocked'] + stats['errors']} |")
    if stats["sources"]:
        lines.append(f"| Pages the AI Overviews link to on other sites, read for comparison | "
                     f"{stats['sources']['read']} of {stats['sources']['pages']} |")
    if stats["ranked"]:
        lines += [f"| Queries where {d} ranks in Google's top 3 | {stats['site_top3']} "
                  f"({pct(stats['site_top3'], stats['ranked'])} of {plural(stats['ranked'], 'ranking search', 'ranking searches')}) |",
                  f"| Queries where {d} ranks in Google's top 10 | {stats['site_top10']} "
                  f"({pct(stats['site_top10'], stats['ranked'])}) |",
                  f"| Queries where the page itself ranks in the top 10 | {stats['page_top10']} "
                  f"({pct(stats['page_top10'], stats['ranked'])}) |"]
    lines.append("")

    if stats["top_domains"]:
        lines += ["## Sites Google cites instead", "",
                  f"Domains cited in the AI Overviews for these queries, other than {d}, by how many AI Overviews cite them.", "",
                  "| Domain | AI Overviews citing it | Share of AI Overviews |", "|---|---|---|"]
        lines += [f"| {cell(dom)} | {n} | {pct(n, stats['found'])} |" for dom, n in stats["top_domains"]]
        lines.append("")

    if stats["top_ranking_domains"]:
        lines += ["## Sites that rank in the top 3", "",
                  f"Domains in Google's top 3 results for these queries, other than {d}, "
                  "by how many queries they rank for.", "",
                  "| Domain | Queries where it ranks top 3 | Share of ranking searches |", "|---|---|---|"]
        lines += [f"| {cell(dom)} | {n} | {pct(n, stats['ranked'])} |" for dom, n in stats["top_ranking_domains"]]
        lines.append("")

    ranked = bool(stats["ranked"])
    lines += ["## Pages", "",
              "| Page | AI Overviews (of 5) | Cite this site | Cite this page | Coverage | Missing points |"
              + (" Page ranks top 10 |" if ranked else ""),
              "|---|---|---|---|---|---|" + ("---|" if ranked else "")]
    for p in stats["pages"]:
        cov = f"{p['coverage']}%" if p["coverage"] is not None else "n/a"
        lines.append(f"| [{cell(p['title'])}]({p['url']}) | {p['aio_count']} of {len(p['queries'])} | "
                     f"{p['site_cited']} | {p['page_cited']} | {cov} | {p['missing']} |"
                     + (f" {p['page_top10']} of {p['ranked']} |" if ranked else ""))
    lines.append("")

    lines += ["## Page details", ""]
    for p in stats["pages"]:
        lines += [f"### {p['title']}", "", p["url"], "",
                  "| Query | AI Overview | Cites this page | Top sources |"
                  + (" Google rank | Top 3 from other sites |" if ranked else ""),
                  "|---|---|---|---|" + ("---|---|" if ranked else "")]
        for q in p["queries"]:
            shown = {"found": "Yes", "none": "No", "pending": "Not searched",
                     "blocked": "Blocked", "error": "Failed"}[q["status"]]
            cites = ("Yes" if q["cites_page"] else ("Other page on site" if q["cites_site"] else "No")) \
                if q["status"] == "found" else ""
            lines.append(f"| {cell(q['query'])} | {shown} | {cites} | {cell(', '.join(q['top_sources']))} |"
                         + (f" {cell(q['rank'])} | {cell(', '.join(q['top_ranking']))} |"
                            if ranked else ""))
        lines.append("")
        a = p["analysis"]
        if not p["aio_count"]:
            if any(q["status"] in ("pending", "blocked", "error") for q in p["queries"]):
                lines += ["No AI Overview captured yet; some of this page's queries still need searching.", ""]
            else:
                lines += ["None of this page's queries showed an AI Overview, so there is no AI Overview to compare.", ""]
        elif not any(a.get(k) for k in AIO_KEYS):
            lines += ["AI Overviews not analyzed yet.", ""]
        else:
            for heading, key in (("Missing from this page", "missing"), ("Already covered", "covered"),
                                 ("Where the page and the AI Overviews disagree", "conflicts"),
                                 ("Format", "format_notes")):
                items = bullet_items(a.get(key))
                if items:
                    lines += [f"**{heading}**", ""] + items + [""]
            if stats["sources"]:
                if not any(a.get(k) for k in SOURCE_KEYS):
                    lines += ["Pages the AI Overviews link to not analyzed yet.", ""]
                for heading, key in (("What the pages the AI Overviews link to have that this page doesn't", "source_gaps"),
                                     ("How the linked pages are built differently", "source_format")):
                    items = bullet_items(a.get(key))
                    if items:
                        lines += [f"**{heading}**", ""] + items + [""]
        if p["ranked"]:
            if not any(a.get(k) for k in RANKING_KEYS):
                lines += ["Top-ranking pages not analyzed yet.", ""]
            for heading, key in (("What the top 3 ranking pages have that this page doesn't", "ranking_gaps"),
                                 ("How the top-ranking pages are built differently", "ranking_format")):
                items = bullet_items(a.get(key))
                if items:
                    lines += [f"**{heading}**", ""] + items + [""]
        items = bullet_items(a.get("recommendations"))
        if items:
            lines += ["**Recommendations**", ""] + items + [""]

    lines += ["## How this was measured", "",
              "- Claude wrote 5 search queries for each page, searched them in Google in your Chrome browser, "
              "and saved the AI Overview text and its cited sources.",
              "- Results reflect that browser's location, language and account on the dates above. "
              "AI Overviews change often and differ between people, so treat this as a snapshot.",
              "- Coverage is the share of distinct points in a page's AI Overviews that the page already states, "
              "as judged by Claude."]
    if stats["sources"]:
        lines += ["- The pages each AI Overview links to, other than this site's own, were read with the "
                  "Pumice.ai Smart Scraper, and Claude compared them with the page the query was written for."]
    if ranked:
        lines += ["- Google rankings came from Pumice.ai Universal Search, and the top 3 results from other sites "
                  "were read with the Pumice.ai Smart Scraper. Claude compared that content with each page. "
                  "These searches don't run in your browser, so positions can differ from what you see in Google."]
    lines.append("")
    return "\n".join(lines)


def cmd_report(args) -> None:
    root, plan_path, results_dir, analysis_dir, plan = load(args.workdir)
    stats = compute(plan, results_dir, analysis_dir)
    write_json(root / "stats.json", {k: v for k, v in stats.items() if k != "pages"} |
               {"pages": [{k: v for k, v in p.items() if k != "analysis"} for p in stats["pages"]]})
    site_notes = read_json(analysis_dir / "site.json", {}) or {}
    out = Path(args.out).expanduser()
    out.write_text(render(stats, site_notes), encoding="utf-8")
    print(f"Wrote {out} ({stats['found']} AI Overviews from {stats['searched']} searches; "
          f"{stats['site_cited']} cite {stats['domain']}).")


def main() -> None:
    parser = argparse.ArgumentParser(description="Track an AI Overview gap analysis run.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="create the work folder and plan.json")
    p.add_argument("workdir")
    p.add_argument("--site", required=True)
    p.add_argument("--location", default="", help="Google gl code, such as us")
    p.add_argument("--language", default="", help="Google hl code, such as en")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("validate", help="check plan.json and assign query ids")
    p.add_argument("workdir")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("next", help="list the next queries to search")
    p.add_argument("workdir")
    p.add_argument("--count", type=int, default=5)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_next)

    p = sub.add_parser("status", help="show progress")
    p.add_argument("workdir")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("report", help="compute the numbers and write the report")
    p.add_argument("workdir")
    p.add_argument("--out", default="GEO-AI-OVERVIEWS.md")
    p.set_defaults(func=cmd_report)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
