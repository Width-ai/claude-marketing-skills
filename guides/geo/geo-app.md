# GEO for the Claude App | Run the /geo Audit Commands in Claude on the Web and Desktop

**Skill folder:** [`geo/app/geo/`](../../geo/app/geo/)

This is the GEO toolkit as one skill you upload to Claude, for the web and desktop apps. Type *"/geo audit https://example.com"* in a chat and you get the same scored audit the [Claude Code toolkit](geo.md) writes: a GEO Score from 0 to 100, findings by severity, quick wins, and a 30-day plan, with the report in a Claude doc you can edit, share, or download as a PDF or Word file. The commands, scoring, and output files are the toolkit's.

The toolkit reads sites with Python scripts that need open internet access, which the Claude app's code environment doesn't have. This version reads sites through a browser instead (Claude in Chrome or the Claude desktop app's built-in browser), with two small scripts that run inside the site's own page. They read what the toolkit reads (the HTML AI crawlers get, headers, structured data, robots.txt, llms.txt, and the sitemap) and add two checks the toolkit doesn't have: what the page looks like after JavaScript runs, and a speed reading.

---

## What it's used for

- **Audit a site for AI search from a chat.** Run the full audit in Claude on the web or desktop, without installing Claude Code, and share the report as a Claude doc.
- **Get a quick read on any site.** `/geo quick` gives a snapshot in the chat in a few minutes: AI crawler access, llms.txt, rendering, structured data, citability, and the top 3 fixes.
- **Fix one problem at a time.** Run a single check (citability, crawlers, llms.txt, schema, technical, content, brands, or platforms) and get the deploy-ready files it writes.
- **Check Google's AI Overviews and Search Console gaps.** `/geo overviews` searches each page's questions in Google in your browser, and `/geo gaps` finds the queries you get impressions for but have no page about.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Works in** | Claude (web and desktop apps). For Claude Code, install the [GEO toolkit](geo.md) instead |
| **Use it by** | Typing `/geo <command> <url>`, such as `/geo audit https://example.com`, or asking about a site's AI search visibility |
| **You provide** | A URL. For `/geo gaps`, a Search Console connection or a Performance report export |
| **You get** | A Markdown report for the command you ran, the audit and client report as a Claude doc, and deploy-ready files (llms.txt, robots.txt changes, JSON-LD) |
| **Tools it uses** | A browser (Claude in Chrome or the desktop app's built-in browser), web fetch, web search, code execution, and Claude docs |
| **Version** | 1.0.0 |

---

## How it works

```mermaid
flowchart TD
    A["You: /geo command + URL"] --> B["Read the site in the browser<br/>geo_site.js and geo_page.js"]
    B --> C["Read page text<br/>with web fetch"]
    C -- "audit" --> D["5 analysis passes:<br/>AI visibility, platforms,<br/>technical, content, schema"]
    C -- "single command" --> E["That command's check"]
    D --> F["GEO Score 0 to 100<br/>report as a Claude doc"]
    E --> G["Report file and<br/>deploy-ready files"]
```

### Step 1: Read the site in the browser

Claude opens the site in a browser tab and runs two scripts from the skill folder in that page.

| Script | What it reads |
|---|---|
| `geo_site.js` | robots.txt with the status of 14 AI crawlers (GPTBot, ClaudeBot, PerplexityBot, Google-Extended, and others), Cloudflare's managed block, llms.txt, llms-full.txt, ai.txt, and the sitemap |
| `geo_page.js` | The page's HTML as AI crawlers get it: title, meta tags, headings, structured data, links, images, authorship, and headers. Plus a citability score for every passage, the page before and after JavaScript, and a speed reading. It can also read up to 50 pages of the site, one a second |

The scripts only read, and they don't use your cookies. The citability scores and crawler statuses use the toolkit's own rules, so they match what the toolkit reports.

### Step 2: Run the command's checks

Each command follows the matching toolkit skill's steps, kept in the skill's `references/` folder. A full audit runs the toolkit's five agents as five analysis passes over the pages read in Step 1 (at the same time, where Claude can start subagents). Web fetch reads page text, and web search handles brand mentions.

### Step 3: Write the report

The audit and the client report go into a Claude doc when your account offers one, and every command's Markdown file and deploy-ready files are sent to you in the chat. Files in a chat don't carry over to a new chat, so to run `/geo report` later, attach the audit files or run the audit in the same chat.

### What's not in the app version yet

The agency commands (`/geo prospect`, `/geo proposal`, `/geo compare`), `/geo report-pdf` (download the report doc as a PDF instead), and `/geo update` run only in the [Claude Code toolkit](geo.md). So do the `--rankings` and `--sources` options, which need a Pumice.ai API key.

### What's in the skill folder

| File | What it holds | When Claude reads it |
|---|---|---|
| `SKILL.md` | The commands, scoring, business types, output files, and quality rules | Every time the skill runs |
| `references/reading-pages.md` | How to run the two browser scripts, what they return, and what to do without a browser | Before the first read of a site |
| `references/audit.md` and `references/agent-*.md` | The full audit and its five analysis passes | `/geo audit` |
| `references/citability.md`, `crawlers.md`, `llmstxt.md`, `brands.md`, `platforms.md`, `schema.md`, `technical.md`, `content.md`, `overviews.md`, `gaps.md`, `report.md` | One command each, from the toolkit's skills | When you run that command |
| `scripts/geo_site.js`, `scripts/geo_page.js` | The browser scripts | Step 1 of every command |
| `scripts/aio_tracker.py`, `scripts/gsc_gaps.py` | The toolkit's AI Overview tracker and Search Console gap finder | `/geo overviews` and `/geo gaps` |
| `LICENSE.txt` | The toolkit's license | Never, it's for people |

---

## Setup

Plan on about 10 minutes.

### 1. Install the skill

**Claude (web and desktop apps):** Download this repo (**Code → Download ZIP**), unzip it, and zip the `geo/app/geo` folder on its own. In Claude, go to **Customize → Skills**, click **+**, choose **Create skill → Upload a skill**, and upload the zip. Code execution must be on in **Settings → Capabilities**.

**Claude Code:** Use the [GEO toolkit](geo.md) instead. It has every command, runs its Python scripts directly, and doesn't need a browser for most checks.

### 2. Connect a browser

Install the Claude in Chrome extension and connect it, or use the Claude desktop app, which has a built-in browser. Without a browser, the skill still runs from web fetch, but it can't check structured data, headers, rendering, or speed, and it marks those as not checked. `/geo overviews` needs a browser.

### 3. Connect Search Console (optional)

For `/geo gaps`, connect a Search Console connector (or Ahrefs with Search Console connected), sign in to Search Console in the browser, or attach a Performance report export.

### 4. Test it

1. Start a new chat and send: *"/geo quick https://www.example.com"* with your own site.
2. Claude opens the site in the browser, runs the two scripts, and replies in a few minutes with crawler access, llms.txt, rendering, structured data, citability, and the top 3 fixes.
3. Check that the crawler list names robots.txt rules you recognize from your site.

### 5. Make it yours

- **Change the scoring weights:** edit the Scoring table in `SKILL.md` and the matching weights in `references/audit.md`.
- **Change the report layout:** edit the report template in `references/audit.md` or `references/report.md`.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo audit https://example.com"* | The full audit as a Claude doc and `GEO-AUDIT-REPORT.md` |
| *"/geo quick https://example.com"* | A snapshot in the chat with the top 3 fixes |
| *"/geo llmstxt https://example.com"* | A check of your llms.txt, or a ready-to-deploy one |
| *"/geo schema https://example.com/pricing"* | Structured data found on the page, its errors, and JSON-LD to add |
| *"/geo overviews https://example.com"* | What Google's AI Overviews say for each page's questions, who they cite, and what each page is missing |
| *"/geo report https://example.com"* | A client-ready report as a Claude doc, from the audit in the same chat |

- Keep the Claude desktop app or Chrome open while a command runs. The browser does the reading.
- If a site shows a CAPTCHA or a sign-in, solve it yourself in the browser and tell Claude to carry on.
- For a long `/geo overviews` run that stops early, Claude sends its work folder as a zip. Attach it to a new chat to pick up where it left off.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Claude doesn't use the skill | The skill is turned off in **Customize → Skills**, or the request doesn't match its description. Name it directly: *"Use the geo skill to audit https://example.com"* |
| The report says structured data, headers, or speed were not checked | No browser was connected. Connect Claude in Chrome or use the Claude desktop app, then run the command again |
| A page shows up under skipped | It's on another host, such as a blog subdomain. Ask Claude to open that host and read it there |
| `/geo report` can't find the audit | The audit ran in another chat. Attach its files, or run the audit in this chat first |
| `--rankings` or `--sources` is ignored | Those options need Pumice.ai and run only in the Claude Code toolkit |
