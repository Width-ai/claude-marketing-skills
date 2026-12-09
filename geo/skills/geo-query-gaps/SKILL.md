---
name: geo-query-gaps
description: >
  Finds the searches a site already gets Google impressions for but has no page
  about, from 12 months of Google Search Console data. Gets the Performance
  report through a Search Console connector (or Ahrefs' Search Console data),
  exports it in the user's own Chrome through Claude in Chrome, or reads an
  export the user provides (CSV zip, Excel, or a Google Sheets download). A
  bundled script groups the queries into topics, matches each topic with the
  site's pages from its sitemap, and flags gaps, topics a page only touches, and
  topics where Google shows the wrong page. Claude checks the top candidates and
  recommends new pages or sections, with working titles and the questions to
  answer. Writes GEO-QUERY-GAPS.md. Use when the user says "content gaps from
  Search Console", "queries we rank for but have no content for", "what should
  we write next", "keyword gaps in GSC", "find topics from Search Console", or
  runs /geo gaps.
version: 1.0.0
tags: [geo, search-console, content-gaps, keyword-research]
allowed-tools: Read, Write, Bash, Glob, Grep, WebFetch
---

# GEO Query Gaps from Search Console

## What this skill does

Google already shows the site for thousands of searches. Many of them land on a page that isn't about the search, or on no good page at all: the site gets the impression but rarely the click, and AI answers cite someone else. This skill finds those searches and turns them into a list of pages and sections to write.

It automates a manual routine: open Search Console, go to Performance, pick the last 12 months, export the data, and ask an AI which queries have no content behind them. The script does the counting and matching, and Claude does the judging: whether a topic really has no page, whether it fits the business, and what to write.

It matters for AI search too. The long, question-style queries in Search Console are the same questions people ask AI assistants, and Google's AI Overviews and other assistants cite pages that answer them directly.

**Outputs**

| File | What it holds |
|---|---|
| `GEO-QUERY-GAPS.md` | The report: the numbers, the ranked gaps with what to write for each, quick fixes for pages Google already shows, and the topics left out and why |
| `geo-query-gaps/<domain>/` | The work folder: the raw export, the loaded queries, the page list, every topic with its numbers (`clusters.json`), and `summary.json` |

Both go in the folder Claude Code is running from.

---

## Requirements

One way to get the Search Console data, in this order of preference:

1. **A connector.** Any Search Console MCP server with a Search Analytics tool (often named `search_analytics`), or Ahrefs with a project that has Search Console connected (`gsc-keywords`), or a marketing data connector that includes Search Console (such as Supermetrics or Windsor.ai). A connector returns up to 50,000 queries and the page Google showed for each one.
2. **Claude in Chrome.** Claude Code started with `claude --chrome` (or `/chrome`), with the user signed in to Search Console in that Chrome. The browser tools are named `mcp__claude-in-chrome__*`. The export it downloads stops at 1,000 queries and doesn't say which page showed for each query.
3. **A file from the user.** The Performance report export as a CSV zip, an Excel file, or a Google Sheets export downloaded as Excel or CSV. Same limits as the Chrome export.

**Read only.** Never change anything in Search Console: no settings, users, sitemaps, URL removals, or indexing requests. Never type a password or ask for one in the chat. If Search Console asks the user to sign in, they do it themselves in Chrome.

---

## Commands and options

| Command | What it does |
|---|---|
| `/geo gaps <url>` | Gets the last 12 months of data, finds the gaps, and writes the report |
| `/geo gaps <url> --file <path>` | Uses an export the user already has |
| `--brand "name,alias"` | Brand names to leave out (branded searches are never content gaps). Without it, Claude proposes names from the site and confirms them |
| `--months 16` | Uses up to 16 months, the most Search Console keeps. Default 12 |
| `--min-impressions 10` | Ignores queries with fewer impressions over the period. Default 10 |
| `--top 30` | How many candidates Claude reviews in depth. Default 30 |

---

## Workflow

The script is `python3 ~/.claude/skills/geo/scripts/gsc_gaps.py`. Every command prints JSON. The work folder is `geo-query-gaps/<domain>/`, using the bare domain (no `www.`).

### Step 0: Set up

1. Settle the Search Console property (a domain property such as `sc-domain:example.com`, or a URL-prefix property such as `https://www.example.com/`). With a connector, list the properties and pick the one for the site; ask the user if several match.
2. Settle the brand names: the business name, the domain without its extension, and common spellings. Confirm them with the user in one line.
3. Work out the dates: the end date is 3 days before today (Search Console data arrives late), the start date 12 months earlier (or the `--months` value).
4. Create the work folder:

```bash
python3 ~/.claude/skills/geo/scripts/gsc_gaps.py init geo-query-gaps/<domain> --site <url> --brand "name,alias" --start <YYYY-MM-DD> --end <YYYY-MM-DD>
```

If it says it's resuming and `queries.json` exists, ask whether to reuse the loaded data or get fresh data.

### Step 1: Get 12 months of data

Use the first path that's available. Save everything you get in the work folder before loading it.

**Path A: a connector.**

- **Search Console server.** Call its Search Analytics tool with the property, the start and end dates, dimensions `query` and `page` (in that order), search type `web`, and the largest row limit it accepts (the API allows 25,000). If it returns exactly the row limit, call again with `startRow` moved on by the limit, and stop at 50,000 rows. Save each response as `raw/gsc-1.json`, `raw/gsc-2.json` and so on. If the tool returns a text table, save it as CSV with the columns `query,page,clicks,impressions,ctr,position`.
- **Ahrefs.** Find the site's project with the projects tool, then call `gsc-keywords` with the project ID, `date_from`, `date_to`, and the highest `limit` it allows. Save the response as `raw/ahrefs-gsc-keywords.json`. It gives one top page per query. If it says there's no Search Console data, the project isn't connected to Search Console; use another path.
- **Other connectors.** Ask for query, page, clicks, impressions and average position for the period, and save the result as CSV with those column names.

**Path B: Claude in Chrome.**

1. Call `tabs_context_mcp`, then open one new tab with `tabs_create_mcp`.
2. Open `https://search.google.com/search-console/performance/search-analytics`. If it shows a sign-in page, ask the user to sign in in Chrome and tell you when they're done.
3. Pick the property in the selector at the top left. If several look right, ask the user.
4. Click the date filter, choose **Last 12 months** (or the `--months` option), and apply it. Leave the search type on **Web** and add no other filters.
5. Click **Export** at the top right and choose **Download CSV** (or **Download Excel**). Chrome saves a zip of CSV files (or an Excel file) to the Downloads folder, named like `<property>-Performance-on-Search-<date>`.
6. Find the newest matching file with `ls -t ~/Downloads | head`, confirm it with the user if more than one could be it, and copy it to `geo-query-gaps/<domain>/raw/`.

If Claude can't reach the Downloads folder, ask the user to attach the file or give its path.

**Path C: a file from the user.** Copy it to `raw/`. A Google Sheets export should be downloaded as Excel or CSV first.

### Step 2: Load the data

```bash
python3 ~/.claude/skills/geo/scripts/gsc_gaps.py load geo-query-gaps/<domain> geo-query-gaps/<domain>/raw/<file> [more files]
```

It reads the Queries and Pages tables from an export (in any language Search Console uses), or the rows from connector JSON, and writes `queries.json`. Report the query count, impressions, clicks and the date range it found. Pass its warnings on to the user:

- **Exactly 1,000 queries:** the export's row limit; less common queries are missing.
- **No page for each query:** the export doesn't link queries to pages, so the script can't tell which page Google showed and matches topics with pages by their words only.

If the date range isn't 12 months (the export's Filters table says which range it used), say so and offer to get the right range.

### Step 3: List the site's pages

```bash
python3 ~/.claude/skills/geo/scripts/gsc_gaps.py inventory geo-query-gaps/<domain> --site <url>
```

It reads the sitemaps listed in robots.txt (or `/sitemap.xml`), follows sitemap indexes, and adds the pages from the Search Console data. Tag, category, author and paged archive pages are kept but never count as covering a topic.

- If it finds no sitemap, list pages with `python3 ~/.claude/skills/geo/scripts/fetch_page.py <url> page` (its `internal_links`) and one more level of the main navigation pages, write the URLs to `urls.txt` in the work folder, and run `inventory` with `--urls`.
- If many URLs have no words in them (IDs or codes), read the titles of up to 50 of the pages that matter most with `fetch_page.py <page> page`, save them as a JSON list of `{"url", "title", "h1"}`, and run `inventory` again with `--titles <file>`.

### Step 4: Find the candidates

```bash
python3 ~/.claude/skills/geo/scripts/gsc_gaps.py analyze geo-query-gaps/<domain> --min-impressions 10 --top 40
```

It drops branded queries, queries under the impression minimum, and queries with no topic words. It groups the rest into topics, finds the page whose URL and title best match each topic, and gives each topic a status:

| Status | What it means | Usual fix |
|---|---|---|
| `gap` | No page has the topic's words, including its most distinctive one | A new page, or a new section where it fits |
| `partial` | A page shares some of the topic's words but isn't about the topic | A new section on that page, or a new page if the topic is big enough |
| `wrong_page` | A page about the topic exists, but Google mostly shows a different page | Internal links to the right page with the topic in the anchor text, a clearer title, or merging the two |
| `weak_page` | A page about the topic exists and shows, but averages beyond position 10 | Improve that page; don't write a new one |
| `covered` | A page about the topic shows in the top 10 | Nothing |

`clusters.json` holds every topic with its queries, impressions, clicks, average position, the share of question-style queries, the best matching page and its coverage, and (with connector data) the page Google showed. `summary.json` holds the totals.

### Step 5: Check the candidates

The script matches words; it can't read intent or know the business. Review the top `--top` candidates (`gap`, `partial` and `wrong_page`, highest impressions first) and the top 10 `weak_page` topics. For each:

1. **Read its queries.** What does the searcher want: a definition, steps, a comparison, a price, a tool, a template, a local provider?
2. **Look for a page the word match missed.** Search the web for `site:<domain> <topic>`, and read the best matching page (and the page Google showed, if known) with `fetch_page.py <page> page`. If a page already answers the topic well, record it as covered by a page whose URL doesn't use the topic's words.
3. **Check the business fit.** Leave out topics the business wouldn't want to rank for: job seekers, unrelated meanings of a word, other companies' brand and login searches, and topics outside what it sells or teaches. Competitor names can still justify a comparison page. When fit is unclear, list those topics and ask the user once.
4. **Merge topics one page should answer together**, and add up their numbers from `clusters.json`.
5. **Pick the fix:** a new page, a new section on an existing page, a FAQ entry, or, for `wrong_page` and `weak_page`, work on the existing page.

### Step 6: Write the recommendations

For each confirmed gap, write:

- **Topic** and its top 5 queries with impressions.
- **Numbers:** impressions, clicks and average position over the period, from `clusters.json`.
- **What exists now:** the closest page and the page Google shows, if known.
- **The fix:** new page, new section in a named page, or the change to an existing page.
- **Working title and H1**, using the main query's words naturally.
- **The questions to answer**, taken from the queries, written as H2s or FAQ entries. Answer each one in the first sentence under its heading, the way AI answers quote pages.
- **Page type:** guide, how-to, comparison, definition, template, tool, pricing, or service page, matching what the queries ask for.
- **Links in:** two or three existing pages that should link to it, with suggested anchor text.
- **Priority:** High, Medium or Low, from the impressions, the business fit, how many queries share it, and the effort.

Put the `wrong_page` and `weak_page` fixes in a separate "Quick fixes" list: they improve pages that already exist and usually pay off sooner than new pages.

Never invent search volumes, rankings, statistics, customer results, or claims for the pages. Impressions and clicks come from Search Console through the script, and nothing else is added to them.

### Step 7: Write the report

Write `GEO-QUERY-GAPS.md`:

```markdown
# Query Gaps: <domain>

**Period:** <start> to <end>  **Source:** <connector name, Chrome export, or file>  **Property:** <property>
**Queries analyzed:** <n> (<impressions> impressions, <clicks> clicks), after leaving out <n> branded and <n> low-impression queries

## Summary
3 to 5 bullets: how many topics are gaps, partly covered, or shown on the wrong page; the impressions they hold; and the top 3 pages to write.

## Pages to write
The ranked recommendations from Step 6.

## Quick fixes
wrong_page and weak_page topics, one short entry each: the topic, the numbers, the right page, and the change.

## Topics left out
Topics dropped in Step 5 and why (already covered, outside the business, navigational), one line each.

## How this was measured
The data source and its limits (the 1,000-row export limit, no query-to-page link in exports, anonymized queries missing from every source), the brand terms left out, the impression minimum, and that topics were matched with pages by URL and title words and then checked by hand.
```

In the chat, give the summary bullets, the top 5 pages to write with one line each, and where the report and work folder are.

---

## Quality gates

- **Every number comes from the script's files** (`summary.json`, `clusters.json`) with its period. Don't add, average or estimate anything by hand beyond adding up merged topics.
- **Impressions are a floor.** Search Console leaves out rare queries for privacy, and exports stop at 1,000 rows. Say so in the report.
- **Read only, one tab.** In Chrome, use one tab, open only the Performance report, and change nothing in Search Console.
- **Check before recommending.** Every gap in "Pages to write" has been searched with `site:` and judged for business fit in Step 5.
- **Sitemaps politely.** The script waits a second between sitemap files and reads at most 50. Page reads in Step 5 stay under 50.
