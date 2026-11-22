# SEO Search Console Brief | Turn Google Search Console Data into an SEO Recommendations Brief with Claude

**Skill folder:** [`seo/seo-search-console-brief/`](../../seo/seo-search-console-brief/)

Ask Claude to *"pull our Search Console data and tell me what to fix"*. It pulls your Google Search Console performance data for the last 90 days and the 90 days before, runs it through a script, checks the top pages live, and writes a short brief: the 5 to 10 changes that matter most, each tied to a specific page, with the numbers behind it and how to tell if it worked.

The script does the math, so the brief doesn't guess. A page is called under-clicked only when its CTR is clearly below your own site's typical CTR at the same position, and a page is called declining only when it lost more clicks than normal variation explains. Search Console's known data problems, such as Google's 2025 to 2026 impressions error, are flagged in the brief instead of read as real changes.

---

## What it's used for

- **Quick wins on page one.** Pages that rank well but get fewer clicks than they should, with new title options to fix them.
- **Explaining a traffic drop.** Which pages and searches lost clicks, and whether rankings fell, demand fell, or fewer people clicked at the same position.
- **Finding what to work on next.** Searches where you're close to the top, pages competing with each other, and searches you show up for but barely rank.
- **Regular SEO reviews.** The same brief each month or quarter, from the same method, so the numbers compare.

## At a glance

| | |
|---|---|
| **Area** | [SEO](../../seo/) |
| **Works in** | Claude (web and desktop apps), Claude Code, the Claude API, and other agents that support Agent Skills |
| **Use it by** | Asking in plain English, such as *"why did our Google traffic drop?"*, or naming the skill |
| **You provide** | Search Console data (through a connector or the Performance report export), your brand terms, and (optional) the pages that matter most and any recent site changes |
| **You get** | A recommendations brief, the full analysis, and the raw data |
| **Tools it uses** | Code execution, a Search Console connector (optional), and web fetch or a browser to check pages |
| **Version** | 1.0.0 |

---

## How it works

```mermaid
flowchart TD
    A["Your request"] --> B["Pick the property and periods;<br/>ask for brand terms and priorities"]
    B --> C["Pull query, page, and daily data<br/>for both periods, or read the export"]
    C --> D["analyze_gsc.py<br/>CTR gaps, close to the top, declines,<br/>overlapping pages, buried searches"]
    D --> E["Check the top pages live,<br/>and Google updates in the period"]
    E --> F["Rank the recommendations"]
    F --> G["Brief: summary, ranked actions,<br/>data and limits"]
```

### Step 1: Pick the property and periods

Claude confirms the Search Console property and compares the last 90 days (ending 3 days ago, because Search Console data lags) with the 90 days before. For a recent drop it uses 28 days; for a seasonal business, the same dates a year earlier. It avoids comparing across May 13, 2025 to April 27, 2026, when Google over-reported impressions.

### Step 2: Pull the data

With a Search Console connector, Claude pulls three things for each period: queries with the page that ranks for each, page totals, and daily totals. Without one, it asks for the Performance report export, which you download from Search Console in a few clicks.

### Step 3: Analyze

`analyze_gsc.py` finds:

| Finding | What it means | Usual fix |
|---|---|---|
| **CTR gaps** | A page-one result gets clearly fewer clicks than your other results at the same position | Rewrite the title and description |
| **Close to the top** | Searches with real demand where you rank 4 to 20 | Strengthen the page and link to it |
| **Declines** | Pages and searches that lost clicks, with the likely cause | Depends on the cause: fix, update, or nothing if it's seasonal |
| **Overlapping pages** | Two of your pages split the same search and neither wins | Merge them, or give each a clear focus |
| **Buried searches** | People search for it and see you, but your best page ranks below 20 | A new or much expanded page |

Brand searches are kept out of these lists, because they behave differently.

### Step 4: Check the top pages

Claude reads the live pages behind the top findings (title, description, headings), checks that declining pages still load and aren't redirected or blocked, and searches for Google updates around when a drop started.

### Step 5: Write the brief

The brief opens with a summary and a ranked table of actions: page, evidence, and effort. Each action then gets a short section with what to do and how to measure it. Big declines on important pages come first, then title fixes, then ranking pushes, overlapping pages, and new content. A "Data and limits" section says where the data came from and what it can't show.

### What's in the skill folder

| File | What it holds | When Claude reads it |
|---|---|---|
| `SKILL.md` | The rules, the six steps, and the output format | Every time the skill runs |
| `references/search-console-data.md` | Picking periods, the connector pulls, the export steps, options for large sites, and what Search Console data can't show | When pulling the data |
| `references/recommendation-playbook.md` | What each finding means, what to check, what to recommend, title and description rules, and the priority order | Before writing recommendations |
| `references/brief-template.md` | The brief's structure | When writing the brief |
| `scripts/analyze_gsc.py` | The analysis | After pulling the data |

---

## Setup

Plan on about 10 minutes.

### 1. Install the skill

**Claude (web and desktop apps):** Download this repo (**Code → Download ZIP**), unzip it, and zip the `seo/seo-search-console-brief` folder on its own. In Claude, go to **Customize → Skills**, click **+**, choose **Create skill → Upload a skill**, and upload the zip. Code execution must be on in **Settings → Capabilities**, because the skill runs a Python script.

**Claude Code:** Copy the `seo-search-console-brief` folder into `~/.claude/skills/` for all your projects, or into `.claude/skills/` in one project.

**Skills CLI (Claude Code, Codex, Cursor, and other agents):**

```bash
npx skills add Width-ai/claude-marketing-skills --skill seo-search-console-brief --global
```

See [Installing a skill](../../README.md#installing-a-skill) for the Claude API and more options.

### 2. Connect Search Console (optional)

Google doesn't publish its own Search Console connector, so use one of these:

- **A Search Console MCP server.** Several open-source and hosted servers run Search Console's Search Analytics queries. Any that can pull by query, page, and date works.
- **A reporting connector that includes Search Console,** such as the ones in Claude's connector directory.
- **Ahrefs,** if your Ahrefs projects are linked to Search Console. It gives only the top page for each search, so overlapping pages are flagged as possible rather than measured.

Without a connector, export from Search Console: **Performance > Search results**, set **Search type: Web**, open the date filter's **Compare** tab, pick the two periods, then **Export → Download CSV**. Attach the zip. The export holds up to 1,000 rows per table and can't tie searches to pages, so a connector gives a fuller brief.

### 3. Add a line to your AGENTS.md (optional)

If your project has an AGENTS.md or CLAUDE.md, add this line so your agent follows the rule even before the skill loads:

```markdown
- Analyze Google Search Console data with the seo-search-console-brief skill: every number from its script with its dates, brand searches out of the opportunity lists, and no traffic or ranking forecasts.
```

### 4. Test it

1. Start a new chat and send: *"Pull Search Console data for example.com for the last 90 days vs the 90 days before and write a recommendations brief. Our brand terms are Example and Example Co."* Or attach a Performance report export with the same request.
2. Claude confirms the property, pulls the data or reads the export, runs the analysis, checks the top pages, and writes the brief. Allow a few minutes.
3. Check the brief: every recommendation names a page and has numbers with dates, and "Data and limits" says where the data came from.

### 5. Make it yours

- **Your brand terms:** give them every time, or keep them in your project's AGENTS.md, so brand searches stay out of the opportunity lists.
- **Your priorities:** name the pages or products that matter most, and Claude moves them up the list.
- **Your thresholds:** the defaults (0.6 times the typical CTR for a CTR gap, 20 clicks before a decline is judged, 10% of a search's impressions for an overlapping page) sit at the top of `scripts/analyze_gsc.py`.

---

## Using it

| Ask for | What you get |
|---|---|
| *"Write an SEO brief from our Search Console data"* | The full brief, for the last 90 days vs the 90 days before |
| *"Why did our Google traffic drop last month?"* | The declines, with causes, for the last 28 days vs the 28 before, checked against Google updates |
| *"Which pages need better titles?"* | The CTR gaps, with 2 or 3 title options for the top pages |
| *"Where are we close to page one?"* | The close-to-the-top searches, grouped by page |
| *"Do any of our pages compete with each other?"* | The overlapping pages, with what to merge or refocus |
| *"Here's our Search Console export, what should we fix?"* | The brief from the export, with its limits noted |

Tips for better results:

- Give your brand terms. Brand searches have very high CTR and would crowd out real opportunities.
- Mention recent site changes and when they happened. A redesign or URL change explains drops that otherwise look like ranking losses.
- Use a connector when you can. The export can't tie searches to pages, so title fixes and overlapping pages need a connector.
- Run it on the same schedule, such as monthly, and measure each change against the last brief.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Claude doesn't use the skill | The skill is turned off in **Customize → Skills**, or the request doesn't match its description. Name it directly: *"Use the seo-search-console-brief skill to ..."* |
| No CTR gaps or overlapping pages tied to pages | The data came from the export, which doesn't link searches to pages. Use a connector or a Looker Studio export with query and landing page. |
| No declines section | Only one period was given. Ask for a comparison, or export with **Compare** set. |
| The brief says impressions can't be compared | One period overlaps May 13, 2025 to April 27, 2026, when Google over-reported impressions. Pick periods outside that window, or rely on clicks. |
| Totals look lower than Search Console shows | They were summed from query rows, which leave out rare queries. Add daily totals (the Dates tab, or a pull by date). |
| Brand searches show up as opportunities | No brand terms were given. Give them and run it again. |
| Scripts don't run in Claude | Code execution is off. Turn it on in **Settings → Capabilities**. |
