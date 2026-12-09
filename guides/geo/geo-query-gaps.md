# GEO Query Gaps | Find the Searches You Rank For but Have No Page About, from Google Search Console, with Claude Code

**Skill folder:** [`geo/skills/geo-query-gaps/`](../../geo/skills/geo-query-gaps/)

`/geo gaps https://example.com` turns a year of Google Search Console data into a list of pages to write. Claude gets the last 12 months of search queries for your site, finds the ones Google already shows you for but that no page on your site is really about, and tells you what to write for each one: a new page or a new section, a working title, and the questions to answer.

It does what you'd otherwise do by hand: open Search Console, go to Performance, pick 12 months, export the data, upload it to an AI tool, and ask which queries have no content behind them. Claude can get the data three ways: through a Search Console connector, by doing the export itself in your Chrome with Claude in Chrome, or from a file you download.

The rest of the GEO toolkit checks the pages you have. This skill finds the pages you're missing.

---

## What it's used for

- **Deciding what to write next.** A ranked list of topics where Google already shows your site but you have no page that answers the search, so the demand is proven before you write.
- **Answering the questions people ask AI tools.** The long, question-style searches in Search Console are the same questions people put to ChatGPT and Google's AI Overviews. A page that answers them directly is the kind those tools cite.
- **Finding quick fixes.** Topics where you do have the right page, but Google shows a different one, or shows it beyond the first page. These usually need better internal links or a stronger page, not new content.
- **Turning a Search Console export into a plan.** Already have an export? Point Claude at the file and get the same analysis.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo gaps <url>`, or `/geo gaps <url> --file <path>` with an export you already have |
| **You provide** | Your site URL and access to its Search Console data: a connector, Search Console open in your Chrome, or an export file. Optionally, your brand names |
| **You get** | `GEO-QUERY-GAPS.md`: the pages to write, ranked, each with its queries, impressions, a working title, the questions to answer, and the pages that should link to it; quick fixes for pages Google already shows; and the topics left out and why. Plus a work folder, `geo-query-gaps/<domain>/`, with the data and every topic's numbers |
| **Tools it uses** | A Google Search Console connector (or Ahrefs' Search Console data), or Claude in Chrome; Bash (for `gsc_gaps.py` and `fetch_page.py`); web search; and file writing |
| **Version** | 1.0.0 |

---

## How it works

```mermaid
flowchart TD
    A["Site URL"] --> B{"Search Console data"}
    B -->|"connector"| C["12 months of queries,<br/>with the page Google showed"]
    B -->|"Claude in Chrome"| D["Performance report, last 12 months,<br/>exported in your Chrome"]
    B -->|"your file"| E["CSV zip or Excel export"]
    C --> F["Load and leave out<br/>branded queries"]
    D --> F
    E --> F
    F --> G["List your pages<br/>from the sitemap"]
    G --> H["Group queries into topics<br/>and match each with a page"]
    H --> I["Check the top candidates:<br/>site: search, read the pages"]
    I --> J["GEO-QUERY-GAPS.md"]
```

### Step 1: Get 12 months of Search Console data

Claude uses the first source that's available:

- **A connector.** With a Search Console connector, Claude asks for 12 months of queries together with the page Google showed for each one, up to 50,000 rows. With Ahrefs connected to your Search Console, it uses Ahrefs' Search Console keywords, which include the top page for each query.
- **Claude in Chrome.** Claude opens Search Console in your Chrome, goes to Performance, picks the last 12 months, and downloads the export, then picks up the file from your Downloads folder. You stay signed in yourself; Claude never sees or types your password.
- **Your file.** You download the export yourself (or export to Google Sheets and download that as Excel) and give Claude the file.

Exports from the Search Console screen stop at 1,000 queries and don't say which page showed for each query. A connector has neither limit, so it gives a more complete and more exact result.

### Step 2: Load the data and leave out branded searches

A script reads the export, in whatever language your Search Console uses, or the connector's data. It leaves out searches for your brand (people looking for you by name aren't a content gap) and searches with very few impressions.

### Step 3: List your pages

The script reads your sitemaps and adds every page that appears in the Search Console data. Tag, category, and author archive pages are listed but never count as covering a topic.

### Step 4: Group the queries and match them with your pages

Queries that share their main words become one topic, such as "claude seo skill" and "claude skills for seo". For each topic, the script finds the page whose URL and title best match it, giving more weight to rare words, and gives the topic a status:

| Status | What it means | Usual fix |
|---|---|---|
| Gap | No page is about it | A new page, or a new section where it fits |
| Partial | A page touches it but isn't about it | A new section on that page, or a new page |
| Wrong page | You have a page about it, but Google shows a different one | Internal links to the right page, a clearer title, or merging the two |
| Weak page | You have the right page and Google shows it, but beyond position 10 | Improve that page |
| Covered | The right page shows on the first page | Nothing |

### Step 5: Check the top candidates

Word matching can't read intent, so Claude checks the top 30 candidates by hand. It searches your site with `site:` for a page the match missed, reads the closest pages, and drops topics your business wouldn't want, such as job searches, other meanings of a word, or other companies' brand searches. If it isn't sure a topic fits your business, it asks you once.

### Step 6: Write the recommendations and the report

For each real gap, Claude writes the fix (new page or new section), a working title, the questions to answer as headings (each answered in its first sentence, the way AI answers quote pages), the page type, two or three existing pages that should link to it, and a priority. Every number in the report comes from the script.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-query-gaps/SKILL.md` | The three data paths, the review rules, the recommendation format, and the report layout |
| `scripts/gsc_gaps.py` | Reads exports and connector data, lists your pages, groups the queries into topics, matches them with pages, and computes every number |
| `scripts/fetch_page.py` | Reads the pages Claude checks, and lists pages when a site has no sitemap |

---

## Setup

### 1. Install the GEO toolkit

This skill is part of the GEO toolkit, which installs as one piece into Claude Code. On macOS or Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/Width-ai/claude-marketing-skills/main/geo/install.sh | bash
```

Or from a clone of this repo: `cd claude-marketing-skills/geo` and run `./install.sh`. On Windows, use `install-win.sh` from Git Bash. See [Install](../../geo/README.md#install) for details. Restart Claude Code after installing.

### 2. Connect Search Console (pick one)

- **A Search Console connector (best).** Add a Google Search Console MCP server to Claude Code and sign it in to the Google account that can see your property. Several open-source servers exist; any one with a search analytics tool works. If you use Ahrefs and have connected it to your Search Console, the Ahrefs connector works too.
- **Claude in Chrome.** Install the [Claude in Chrome extension](https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn), sign in to Search Console in that Chrome, and start Claude Code with `claude --chrome` (or run `/chrome`). See [Use Claude Code with Chrome](https://code.claude.com/docs/en/chrome).
- **No connection.** In Search Console, open Performance, set the date to the last 12 months, click Export, and choose Download CSV or Download Excel. Then run `/geo gaps https://example.com --file <path to the file>`.

### 3. Have your brand names ready

Claude leaves branded searches out of the analysis. It suggests names from your site and asks you to confirm them, or you can pass them with `--brand "Your Brand,yourbrand"`.

### 4. Add a line to your AGENTS.md (optional)

If your project has an AGENTS.md or CLAUDE.md, add this line so your agent follows the rule even before the skill loads:

```markdown
- Find content gaps from Search Console with the geo-query-gaps skill (`/geo gaps <url>`); it only reads Search Console and never changes settings.
```

### 5. Test it

1. In an empty folder, start Claude Code (with `--chrome` if you're using Chrome) and send `/geo gaps https://yoursite.com`.
2. Check that Claude found the right Search Console property and the last 12 months.
3. Open `GEO-QUERY-GAPS.md` and look at the top three pages to write. Search your site for each one to confirm you really don't have that page.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo gaps https://example.com"* | The full analysis from the last 12 months of Search Console data |
| *"/geo gaps https://example.com --file ~/Downloads/example.com-Performance-on-Search-2026-12-09.zip"* | The same, from an export you already downloaded |
| *"/geo gaps https://example.com --brand "Example,Example Co""* | The analysis with your brand searches left out by name |
| *"/geo gaps https://example.com --months 16"* | The analysis over 16 months, the most Search Console keeps |
| *"Which queries do we get impressions for but have no content for?"* | The same analysis, started from plain words |
| *"What should we write next, based on Search Console?"* | The ranked pages to write |

Tips for better results:

- Use a connector if you can. The Search Console screen exports at most 1,000 queries and doesn't link queries to pages, so a large site's long-tail questions get cut off.
- Read "Quick fixes" first. Pointing internal links at a page you already have is faster than writing a new one.
- Question-style topics ("how to", "what is", "vs") are the best fit for AI answers. Claude marks how many of each topic's queries are questions.
- A topic with high impressions and almost no clicks is a strong sign the page Google shows isn't what searchers want.
- Run it again a few months after publishing to see which gaps closed.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| It says there's no Search Console data | The connector is signed in to a Google account without access to the property, or (for Ahrefs) the project isn't connected to Search Console. Check access in Search Console under Settings, Users and permissions. |
| It found exactly 1,000 queries | That's the export limit of the Search Console screen. Use a connector for up to 50,000. |
| Search Console asks Chrome to sign in | Sign in yourself in Chrome and tell Claude to continue. It never types passwords. |
| Claude can't find the downloaded file | Chrome saved it somewhere other than your Downloads folder. Give Claude the file's path, or attach it. |
| A "gap" already has a page | The page's URL and title don't use the searchers' words. Claude's `site:` check usually catches this, but if one slips through, the fix is often a clearer title and H1 on that page. |
| Very few topics found | The site gets few impressions, or most of them are branded. Lower the minimum with `--min-impressions 5`, or use 16 months with `--months 16`. |
| It says the sitemap couldn't be read | The site has no sitemap at `/sitemap.xml` or in robots.txt. Claude falls back to the links on your homepage and main pages. |
