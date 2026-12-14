"""Compare how a page is built with the pages that rank above and around it for a keyword.

Reads captures made with scripts/page_structure.js (one for the page, one per
competitor) and, optionally, the search results captured with
scripts/serp_results.js or written in the same shape, and reports:

  search results       the organic results, which were compared, which is this
                       page, and which were skipped and why
  structure compared   per page: words, section headings, H1s, length, calls to
                       action and where the first one sits, forms, proof, prices,
                       FAQ, video, and whether the keyword's words are in the
                       title and H1, with the median of the compared pages
  sections by topic    which kinds of section each page has (pricing, how hiring
                       works, FAQ, reviews, case studies, and so on), how many of
                       the compared pages have each, and where they put it
  signals              what the compared pages share that this page lacks or
                       places differently; facts to check against the page, not
                       verdicts
  headings             each page's headings with their positions

Positions are shares of the page's height (0 = top, 1 = bottom), measured in a
browser about 1,440 pixels wide. Captures made without a browser carry
"method": "fetch" and no positions; those pages count for topics but not for
placement.

Topics come from heading wording, so a section with an unusual heading can be
missed. Read the headings list before acting on a "doesn't have" signal.

Usage:
  python3 compare_structure.py --page page.json --competitors c1.json c2.json ...
      [--serp serp.json] [--keyword "hire prompt engineer"]
      [--skip "kore1.com=article, not a service page" ...]
      [--markdown competitors-report.md] [--json]

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from urllib.parse import urlparse

# Kinds of section, matched against heading text (h1 to h3). A heading can
# match more than one. Order is the order of the topics table.
TOPICS = [
    ("Pricing or rates", r"\b(prices?|pricing|how much|cost to|costs? of|the (real )?cost|hourly rates?|rates|fees?|salar(y|ies)|budget)\b|\$\s?\d"),
    ("How hiring works (steps)", r"\b(how it works|how we work|how to hire|hiring process|our process|the process|\d+ (simple |easy )?steps|step \d|steps to|plan your hire|what to expect|get started in)\b"),
    ("Services or use cases", r"\b(what (do|does|can|will) .{0,60}\b(do|work on|build|help)|can do for you|build for you|services|use cases|what we (do|build)|specialt(y|ies)|expertise)\b"),
    ("Definition (what is it)", r"\bwhat (is|are) (an? )?\w+|\bwhat does an? .{0,40}\bdo\b"),
    ("Why choose us", r"\b(why (hire|choose|work with|use|us)|not just another|what makes|sets us apart|the difference)\b|\bwhy\b.{0,40}\bthrough\b"),
    ("Reviews or testimonials", r"\b(reviews?|testimonials?|what (our )?(clients|customers) say|take our word|trust(ed|s)?|rated|ratings?)\b"),
    ("Case studies or past work", r"\b(case stud(y|ies)|success stor(y|ies)|portfolio|results|have built|we've built|our work|projects we)\b"),
    ("Talent profiles", r"\b(ready to start|available (now|this week|for)|meet (our|the)|profiles?|top talent)\b"),
    ("Guarantee or fit", r"\b(guarantee|replacement|risk[- ]free|money[- ]back|free trial|pay only|right fit|good fit|not a fit)\b"),
    ("Hiring advice", r"\b(questions to ask|interview questions|how to interview|job description|hiring guide|what to look for|skills to look|tips)\b"),
    ("Industries", r"\b(industr(y|ies)|sectors?|verticals?)\b"),
    ("FAQ", None),  # detected separately
    ("Closing call to action", r"\b(ready to|get started|let'?s talk|book a call|talk to|contact us|looking for|see who is available|find your|hire anyone|start (hiring|today))\b"),
]
TOPIC_RE = {name: re.compile(rx, re.I) for name, rx in TOPICS if rx}
NAME_HEADING = re.compile(r"^[A-Z][a-z]+( [A-Z][a-z]+)? [A-Z]\.?$")  # "Shahnawaz K."
FAQ_HEADING = re.compile(r"\b(faqs?|frequently asked|common questions|your questions)\b", re.I)
NOT_CTA = re.compile(r"^(how|why|what|when|where|who|which|interview questions)\b|\?$", re.I)
STOP = {"a", "an", "the", "for", "to", "of", "in", "on", "and", "or", "with", "near", "me", "best", "top"}
PROOF_KINDS = ["testimonial", "rating", "logos", "case study"]
SCREEN_PX = 900


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, str):  # the JS tools sometimes hand back the JSON as a string
        data = json.loads(data)
    return data


def domain_of(url: str) -> str:
    try:
        host = urlparse(url).hostname or ""
    except ValueError:
        host = ""
    return host.lower().removeprefix("www.")


def clamp(p):
    if p is None:
        return None
    return max(0.0, min(1.0, float(p)))


def pct(p) -> str:
    return "n/a" if p is None else f"{round(clamp(p) * 100)}%"


def norm_word(w: str) -> str:
    w = w.lower()
    return w[:-1] if len(w) > 3 and w.endswith("s") else w


def keyword_words(keyword: str) -> list[str]:
    return [norm_word(w) for w in re.findall(r"[a-z0-9]+", keyword.lower()) if w not in STOP]


def has_all_words(text: str, words: list[str]) -> bool:
    have = {norm_word(w) for w in re.findall(r"[a-z0-9]+", (text or "").lower())}
    return bool(words) and all(w in have for w in words)


def faq_info(cap: dict) -> tuple[bool, float | None, str]:
    """Whether the page has a visible FAQ, where it starts, and how it was found."""
    heads = cap.get("headings") or []
    for h in heads:
        if FAQ_HEADING.search(h.get("text", "")):
            return True, clamp(h.get("position")), "heading"
    # Three or more question headings close together read as an FAQ list.
    qs = [h for h in heads if h.get("text", "").strip().endswith("?") and h.get("position") is not None]
    run = []
    for h in qs:
        if run and h["position"] - run[-1]["position"] > 0.03:
            if len(run) >= 3:
                break
            run = []
        run.append(h)
    if len(run) >= 3:
        return True, clamp(run[0]["position"]), "question headings"
    faq = cap.get("faq") or {}
    if (faq.get("details_count") or 0) >= 3:
        return True, clamp(faq.get("position")), "expandable questions"
    return False, None, ""


def topics_of(cap: dict) -> dict[str, float | None]:
    """Topic -> first position (None if found without a position). Missing topics are absent."""
    found: dict[str, float | None] = {}

    def add(name, pos):
        pos = clamp(pos)
        if name not in found or (pos is not None and (found[name] is None or pos < found[name])):
            found[name] = pos

    for h in cap.get("headings") or []:
        text = h.get("text", "")
        for name, rx in TOPIC_RE.items():
            if name == "Closing call to action" and (h.get("position") is None or h["position"] < 0.6):
                continue
            if rx.search(text):
                add(name, h.get("position"))
        if NAME_HEADING.match(text.strip()):
            add("Talent profiles", h.get("position"))
    has_faq, faq_pos, _ = faq_info(cap)
    if has_faq:
        add("FAQ", faq_pos)
    for p in cap.get("proof") or []:
        kind = p.get("kind")
        if kind in ("testimonial", "rating"):
            add("Reviews or testimonials", p.get("position"))
        elif kind == "case study":
            add("Case studies or past work", p.get("position"))
        if re.match(r"^[A-Z][a-z]+ [A-Z]\.\s+\d", p.get("text", "")):  # "Lena R. 4.9 (78 reviews)"
            add("Talent profiles", p.get("position"))
    if (cap.get("pricing") or {}).get("mentions", 0) >= 2 and "Pricing or rates" not in found:
        found["Pricing or rates"] = None
    return found


def topic_name(name: str) -> str:
    """A topic's name for use mid-sentence."""
    return name if name.isupper() else name[0].lower() + name[1:]


def clean_ctas(cap: dict) -> list[dict]:
    return [c for c in cap.get("ctas") or [] if not NOT_CTA.search(c.get("text", "").strip())]


def summarize(cap: dict, keyword: str) -> dict:
    heads = cap.get("headings") or []
    h2 = [h for h in heads if h.get("level") == 2]
    h3 = [h for h in heads if h.get("level") == 3]
    ctas = clean_ctas(cap)
    ctas_sorted = sorted([c for c in ctas if c.get("top_px") is not None], key=lambda c: c["top_px"])
    first = ctas_sorted[0] if ctas_sorted else (ctas[0] if ctas else None)
    vh = (cap.get("viewport") or {}).get("height") or SCREEN_PX
    first_screen = cap.get("first_screen") or {}
    fs_ctas = [t for t in first_screen.get("ctas") or [] if not NOT_CTA.search(t.strip())]
    embeds = cap.get("embeds") or []
    forms = cap.get("forms") or []
    form_like = len(forms) + sum(1 for e in embeds if e.get("kind") in ("form", "scheduler"))
    proof = cap.get("proof") or []
    kinds = [k for k in PROOF_KINDS if any(p.get("kind") == k for p in proof)]
    proof_pos = [clamp(p.get("position")) for p in proof if p.get("kind") in PROOF_KINDS and p.get("position") is not None]
    has_faq, faq_pos, faq_how = faq_info(cap)
    words = keyword_words(keyword)
    h1s = cap.get("h1") or []
    return {
        "url": cap.get("url", ""),
        "domain": domain_of(cap.get("url", "")),
        "method": cap.get("method", "browser"),
        "captured_at": cap.get("captured_at", ""),
        "title": cap.get("title", ""),
        "words": cap.get("words"),
        "section_headings": len(h2) if h2 else len(h3),
        "section_level": "H2" if h2 else ("H3" if h3 else "none"),
        "h1_count": len(h1s),
        "screens": round((cap.get("page_height") or 0) / vh, 1) if cap.get("page_height") else None,
        "ctas": len(ctas),
        "cta_labels": sorted({c.get("text", "") for c in ctas}),
        "first_cta": first.get("text") if first else None,
        "first_cta_pos": clamp(first.get("position")) if first else None,
        "cta_first_screen": bool(fs_ctas) if cap.get("method", "browser") == "browser" else None,
        "forms": form_like,
        "form_first_screen": bool(first_screen.get("form")) if cap.get("method", "browser") == "browser" else None,
        "form_fields": [len(f.get("fields") or []) for f in forms],
        "proof_kinds": kinds,
        "first_proof_pos": min(proof_pos) if proof_pos else None,
        "price_mentions": (cap.get("pricing") or {}).get("mentions", 0),
        "price_examples": (cap.get("pricing") or {}).get("examples", []),
        "faq": has_faq,
        "faq_pos": faq_pos,
        "faq_found_by": faq_how,
        "faq_schema": bool((cap.get("faq") or {}).get("faq_schema")),
        "video": sum(1 for e in embeds if e.get("kind") == "video"),
        "keyword_in_title": has_all_words(cap.get("title", ""), words) if words else None,
        "keyword_in_h1": has_all_words(h1s[0] if h1s else "", words) if words else None,
        "topics": topics_of(cap),
        "headings": [{"level": h.get("level"), "text": h.get("text", ""), "position": clamp(h.get("position"))} for h in heads],
    }


def median(vals):
    vals = [v for v in vals if v is not None]
    return statistics.median(vals) if vals else None


def yn(v) -> str:
    return "n/a" if v is None else ("yes" if v else "no")


def analyze(args) -> dict:
    page = summarize(load(args.page), args.keyword)
    comps = [summarize(load(p), args.keyword) for p in args.competitors]
    serp = load(args.serp) if args.serp else {}
    skips = {}
    for s in args.skip or []:
        if "=" in s:
            d, r = s.split("=", 1)
            skips[d.strip().lower().removeprefix("www.")] = r.strip()

    results = []
    for r in serp.get("results") or []:
        if r.get("block") != "organic":
            continue
        dom = (r.get("domain") or domain_of(r.get("url") or "")).removeprefix("www.")
        if dom and dom == page["domain"]:
            status = "this page" if not r.get("url") or domain_of(r["url"]) == page["domain"] else "this site"
        elif dom and any(c["domain"] == dom for c in comps):
            status = "compared"
        elif dom in skips:
            status = "skipped: " + skips[dom]
        elif r.get("looks_like_forum"):
            status = "skipped: forum or discussion"
        else:
            status = "not compared"
        results.append({"rank": r.get("organic_rank") or r.get("rank"), "domain": dom or r.get("source", ""),
                        "title": r.get("title", ""), "status": status})
    rank_of = {r["domain"]: r["rank"] for r in results if r["domain"]}
    for c in comps:
        c["rank"] = rank_of.get(c["domain"])
    page["rank"] = rank_of.get(page["domain"])
    comps.sort(key=lambda c: (c["rank"] is None, c["rank"] or 0))

    n = len(comps)
    need = max(2, math.ceil(n / 2))
    topic_rows = []
    for name, _ in TOPICS:
        with_it = [c for c in comps if name in c["topics"]]
        positions = [c["topics"][name] for c in with_it]
        topic_rows.append({
            "topic": name,
            "page": name in page["topics"],
            "page_pos": page["topics"].get(name),
            "count": len(with_it),
            "of": n,
            "median_pos": median(positions),
            "domains": [c["domain"] for c in with_it],
        })

    signals = []

    def sig(kind, text):
        signals.append({"kind": kind, "text": text})

    # Sections most compared pages have that this page doesn't.
    for row in sorted(topic_rows, key=lambda r: -r["count"]):
        if not row["page"] and row["count"] >= need:
            where = f", typically at {pct(row['median_pos'])} down" if row["median_pos"] is not None else ""
            sig("missing section", f"{row['count']} of {n} compared pages have a {topic_name(row['topic'])} section{where}; this page doesn't ({', '.join(row['domains'])}).")
    # Sections this page has but places much lower.
    for row in topic_rows:
        if row["page"] and row["page_pos"] is not None and row["median_pos"] is not None and row["count"] >= need:
            if row["page_pos"] - row["median_pos"] >= 0.25:
                sig("placement", f"This page's {topic_name(row['topic'])} section starts at {pct(row['page_pos'])} down; the {row['count']} compared pages that have one put it at a median of {pct(row['median_pos'])}.")
    # First screen.
    fs = [c for c in comps if c["cta_first_screen"] is not None]
    fs_yes = sum(1 for c in fs if c["cta_first_screen"])
    if page["cta_first_screen"] is False and fs and fs_yes >= max(2, math.ceil(len(fs) / 2)):
        sig("first screen", f"{fs_yes} of {len(fs)} compared pages show a call to action in the first screen (900 px); this page doesn't.")
    fsf = sum(1 for c in fs if c["form_first_screen"])
    if page["form_first_screen"] is False and fsf >= max(2, math.ceil(len(fs) / 2)):
        sig("first screen", f"{fsf} of {len(fs)} compared pages show a form or scheduler in the first screen; this page doesn't.")
    # Proof types.
    for k in PROOF_KINDS:
        have = [c["domain"] for c in comps if k in c["proof_kinds"]]
        if k not in page["proof_kinds"] and len(have) >= need:
            sig("proof", f"{len(have)} of {n} compared pages show {k} proof; this page doesn't ({', '.join(have)}).")
    proof_med = median([c["first_proof_pos"] for c in comps])
    if page["first_proof_pos"] is not None and proof_med is not None and page["first_proof_pos"] - proof_med >= 0.25:
        sig("placement", f"This page's first proof is at {pct(page['first_proof_pos'])} down; the compared pages' median is {pct(proof_med)}.")
    # Prices.
    priced = [c["domain"] for c in comps if c["price_mentions"]]
    if not page["price_mentions"] and len(priced) >= need:
        sig("prices", f"{len(priced)} of {n} compared pages show prices or rates; this page shows none ({', '.join(priced)}).")
    # FAQ schema.
    schema = [c["domain"] for c in comps if c["faq_schema"]]
    if not page["faq_schema"] and len(schema) >= need:
        sig("markup", f"{len(schema)} of {n} compared pages have FAQPage structured data; this page doesn't.")
    # H1s.
    if page["h1_count"] > 1 and all(c["h1_count"] <= 1 for c in comps):
        sig("markup", f"This page has {page['h1_count']} visible H1 headings; each compared page has at most 1.")
    if page["h1_count"] == 0:
        sig("markup", "This page has no visible H1 heading.")
    # Keyword words.
    if page["keyword_in_title"] is False:
        sig("keyword", "The page title doesn't contain every word of the keyword.")
    if page["keyword_in_h1"] is False:
        hits = sum(1 for c in comps if c["keyword_in_h1"])
        sig("keyword", f"The H1 doesn't contain every word of the keyword; {hits} of {n} compared H1s do.")
    # Length.
    wmed = median([c["words"] for c in comps])
    if page["words"] and wmed:
        ratio = page["words"] / wmed
        if ratio <= 0.5:
            sig("length", f"This page has {page['words']:,} words of body text; the compared pages' median is {wmed:,.0f}.")
        elif ratio >= 2:
            sig("length", f"This page has {page['words']:,} words of body text, about {ratio:.1f} times the compared pages' median of {wmed:,.0f}.")

    notes = []
    for c in [page] + comps:
        if c["method"] != "browser":
            notes.append(f"{c['domain']} was read without a browser ({c['method']}); its positions and first-screen checks are missing.")
    notes.append("Positions are shares of each page's height at about 1,440 px wide, so they compare where things sit, not how far in pixels.")
    notes.append("Topics come from heading wording and the proof the capture found; a section with an unusual heading can be missed. Check the headings below before acting on a \"doesn't have\" signal.")
    notes.append("Competitor copy, claims, and prices are for reading structure only. Drafts for this page use the page's own facts.")

    return {
        "keyword": args.keyword,
        "serp_url": serp.get("page_url", ""),
        "ai_overview_shown": serp.get("ai_overview_shown"),
        "sponsored": sum(1 for r in serp.get("results") or [] if r.get("block") == "Sponsored"),
        "results": results,
        "page": page,
        "competitors": comps,
        "topics": topic_rows,
        "word_median": wmed,
        "signals": signals,
        "notes": notes,
    }


def cell(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def label(c, page=False) -> str:
    if page:
        return "This page" + (f" (#{c['rank']})" if c.get("rank") else "")
    return c["domain"] + (f" (#{c['rank']})" if c.get("rank") else "")


def markdown(res: dict) -> str:
    page, comps = res["page"], res["competitors"]
    out = [f'# How the top results for "{res["keyword"]}" are built', ""]
    out.append(f"Page: {page['url']}  ")
    when = (page.get("captured_at") or "")[:10]
    out.append(f"Pages read on {when}; {len(comps)} compared.")
    out.append("")

    if res["results"]:
        out += ["## Search results", ""]
        extra = []
        if res["ai_overview_shown"]:
            extra.append("an AI Overview")
        if res["sponsored"]:
            extra.append(f"{res['sponsored']} sponsored results among the organic ones (not counted)")
        if extra:
            out += ["Google also showed " + " and ".join(extra) + ".", ""]
        out += ["| Organic rank | Result | Title | Status |", "|---:|---|---|---|"]
        for r in res["results"]:
            out.append(f"| {r['rank']} | {cell(r['domain'])} | {cell(r['title'])} | {cell(r['status'])} |")
        out.append("")

    cols = [page] + comps
    head = "| | " + " | ".join(label(c, i == 0) for i, c in enumerate(cols)) + " | Median of compared |"
    out += ["## Structure compared", "", head, "|---|" + "---|" * (len(cols) + 1)]

    def row(name, fn, med=None):
        out.append(f"| {name} | " + " | ".join(cell(fn(c)) for c in cols) + f" | {cell(med if med is not None else '')} |")

    row("Words of body text", lambda c: f"{c['words']:,}" if c["words"] is not None else "n/a",
        f"{res['word_median']:,.0f}" if res["word_median"] else "")
    row("Section headings", lambda c: f"{c['section_headings']} {c['section_level']}",
        f"{median([c['section_headings'] for c in comps]):g}" if comps else "")
    row("H1 headings", lambda c: c["h1_count"])
    row("Length (screens of 900 px)", lambda c: c["screens"] if c["screens"] is not None else "n/a",
        f"{median([c['screens'] for c in comps]):g}" if comps and median([c['screens'] for c in comps]) is not None else "")
    row("Call to action in first screen", lambda c: yn(c["cta_first_screen"]),
        f"{sum(1 for c in comps if c['cta_first_screen'])} of {len(comps)}")
    row("First call to action", lambda c: f"{c['first_cta']} at {pct(c['first_cta_pos'])}" if c["first_cta"] else "none found")
    row("Calls to action", lambda c: c["ctas"], f"{median([c['ctas'] for c in comps]):g}" if comps else "")
    row("Forms or schedulers on the page", lambda c: c["forms"], f"{sum(1 for c in comps if c['forms'])} of {len(comps)} have one")
    row("Proof shown", lambda c: ", ".join(c["proof_kinds"]) or "none found")
    row("First proof", lambda c: pct(c["first_proof_pos"]) if c["first_proof_pos"] is not None else "none found",
        pct(median([c['first_proof_pos'] for c in comps])) if median([c['first_proof_pos'] for c in comps]) is not None else "")
    row("Prices or rates shown", lambda c: f"yes ({c['price_mentions']})" if c["price_mentions"] else "no",
        f"{sum(1 for c in comps if c['price_mentions'])} of {len(comps)}")
    row("FAQ", lambda c: f"at {pct(c['faq_pos'])}" if c["faq"] and c["faq_pos"] is not None else yn(c["faq"]),
        f"{sum(1 for c in comps if c['faq'])} of {len(comps)}")
    row("FAQPage structured data", lambda c: yn(c["faq_schema"]), f"{sum(1 for c in comps if c['faq_schema'])} of {len(comps)}")
    row("Video", lambda c: c["video"] or "no")
    if res["keyword"]:
        row("Keyword's words in title", lambda c: yn(c["keyword_in_title"]), f"{sum(1 for c in comps if c['keyword_in_title'])} of {len(comps)}")
        row("Keyword's words in H1", lambda c: yn(c["keyword_in_h1"]), f"{sum(1 for c in comps if c['keyword_in_h1'])} of {len(comps)}")
    out.append("")

    out += ["## Sections by topic", "",
            "| Topic | This page | Compared pages with it | Where they put it (median) | Pages |",
            "|---|---|---:|---:|---|"]
    for t in res["topics"]:
        if not t["page"] and not t["count"]:
            continue
        mine = (f"yes, at {pct(t['page_pos'])}" if t["page_pos"] is not None else "yes") if t["page"] else "no"
        out.append(f"| {t['topic']} | {mine} | {t['count']} of {t['of']} | {pct(t['median_pos']) if t['median_pos'] is not None else 'n/a'} | {cell(', '.join(t['domains']))} |")
    out.append("")

    out += ["## Signals", ""]
    if res["signals"]:
        for i, s in enumerate(res["signals"], 1):
            out.append(f"{i}. **{s['kind'].capitalize()}:** {s['text']}")
    else:
        out.append("None. The page's structure matches what most compared pages do.")
    out.append("")

    out += ["## Headings, page by page", ""]
    for i, c in enumerate(cols):
        out += [f"### {label(c, i == 0)}", ""]
        if c["url"]:
            out.append(c["url"])
            out.append("")
        if not c["headings"]:
            out += ["No headings found.", ""]
            continue
        for h in c["headings"][:40]:
            p = pct(h["position"]) if h["position"] is not None else "?"
            out.append(f"- {p} · H{h['level']} {h['text']}")
        if len(c["headings"]) > 40:
            out.append(f"- ... {len(c['headings']) - 40} more")
        out.append("")

    out += ["## Data notes", ""] + [f"- {n}" for n in res["notes"]] + [""]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--page", required=True, help="capture of the page being optimized (page_structure.js output)")
    ap.add_argument("--competitors", nargs="+", required=True, help="captures of the compared pages")
    ap.add_argument("--serp", help="search results (serp_results.js output, or the same shape)")
    ap.add_argument("--keyword", default="")
    ap.add_argument("--skip", nargs="*", help='results left out, as "domain=reason"')
    ap.add_argument("--markdown")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    res = analyze(args)
    md = markdown(res)
    if args.markdown:
        with open(args.markdown, "w", encoding="utf-8") as fh:
            fh.write(md)
    if args.json:
        print(json.dumps(res, indent=2, default=str))
    elif not args.markdown:
        print(md)
    else:
        print(f"Wrote {args.markdown}: {len(res['competitors'])} pages compared, {len(res['signals'])} signals.")
        for s in res["signals"]:
            print(f"- {s['kind']}: {s['text']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
