# GEO Audit | Run a Full AI Search Visibility Audit of Any Website with Claude Code

**Skill folder:** [`geo/skills/geo-audit/`](../../geo/skills/geo-audit/)

`/geo audit https://example.com` runs the toolkit's full audit. It checks how well a site can be found, read, and cited by AI search across six areas, gives it a GEO Score from 0 to 100, and writes a report with every issue sorted by severity and a 30-day action plan.

The work runs in parallel: 5 agents each take one area at the same time, and this skill combines their scores and findings. Add `--overviews` and it then checks Google's real AI Overviews for each page and adds the measured results. Add `--rankings` or `--sources` to also compare each page with the pages that rank in Google's top 3, or with the pages the AI Overviews link to.

---

## What it's used for

- **A baseline before GEO work.** One score and a list of what to fix first.
- **Client audits.** The starting point for the report, PDF, proposal, and monthly comparisons.
- **Re-checks after changes.** Run it again and compare with geo-compare.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo audit <url>`, `/geo audit <url> --overviews` to add the AI Overview check, `--rankings` to add the AI Overview check and the top 3 comparison, or `--sources` to add it with the comparison against the pages the AI Overviews link to |
| **You provide** | The site's URL |
| **You get** | `GEO-AUDIT-REPORT.md`: the GEO Score, scores by category, issues by severity (critical, high, medium, low), quick wins, a 30-day action plan, the pages analyzed, and measured AI Overview gaps with `--overviews` |
| **Tools it uses** | Web fetch, Bash (for the toolkit's scripts), file writing, the 5 audit agents, and Claude in Chrome for the optional AI Overview check |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

```mermaid
flowchart TD
    A["URL"] --> B["Discovery:<br/>homepage, business type, sitemap"]
    B --> C1["geo-ai-visibility"]
    B --> C2["geo-platform-analysis"]
    B --> C3["geo-technical"]
    B --> C4["geo-content"]
    B --> C5["geo-schema"]
    C1 & C2 & C3 & C4 & C5 --> D["Weighted GEO Score"]
    D --> E["GEO-AUDIT-REPORT.md"]
    E -.->|"optional: --overviews"| F["AI Overview check in Chrome<br/>(geo-ai-overviews)"]
    F --> G["Measured AI Overview<br/>section added"]
```

### Step 1: Discovery

Fetches the homepage, detects the business type, and reads the sitemap to pick the pages to analyze, up to 50.

### Step 2: Parallel analysis

Launches the 5 agents at the same time. Each writes a section and a score: AI visibility (citability, crawlers, llms.txt, brand mentions), platform readiness, technical SEO, content and E-E-A-T, and structured data.

### Step 3: Score

Weights the category scores into one GEO Score: AI citability and visibility 25%, brand authority 20%, content and E-E-A-T 20%, technical 15%, structured data 10%, platform optimization 10%.

### Step 4: Write the report

Collects every issue, sorts them by severity, picks the quick wins, and lays out a 30-day action plan.

### Step 5 (optional): Check real AI Overviews

With `--overviews` and Claude Code connected to Chrome, runs [geo-ai-overviews](geo-ai-overviews.md) on the same pages: 5 Google searches per page, with each AI Overview compared to its page. It adds the results to the report in their own section, without changing the score. Without Chrome, the section says how to run the check later. With `--rankings`, this step also gets Google's top 3 results for each search from Pumice.ai and lists what those pages have that yours don't. With `--sources`, it reads the pages the AI Overviews link to and does the same. Both need your Pumice.ai API key in `PUMICE_API_KEY`; see the [geo-ai-overviews setup](geo-ai-overviews.md#3-add-your-pumiceai-api-key-only-for---rankings-and---sources).

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-audit/SKILL.md` | The audit steps, scoring, and report format |
| `agents/` | The 5 agents it launches |
| `skills/geo-ai-overviews/SKILL.md` | The optional AI Overview check it runs last |
| `docs/scoring-methodology.md` | How each score is calculated |

---

## Setup

### 1. Install the GEO toolkit

This skill is part of the GEO toolkit, which installs as one piece into Claude Code. On macOS or Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/Width-ai/claude-marketing-skills/main/geo/install.sh | bash
```

Or from a clone of this repo: `cd claude-marketing-skills/geo` and run `./install.sh`. On Windows, use `install-win.sh` from Git Bash. The installer needs Python 3.10 or later and Git, and sets up its own Python environment in `~/.claude/skills/geo/.venv/`. See [Install](../../geo/README.md#install) for details.

Restart Claude Code after installing so it loads the new skills and agents.

### 2. Add a line to your AGENTS.md (optional)

If your project has an AGENTS.md or CLAUDE.md, add this line so your agent follows the rule even before the skill loads:

```markdown
- Run GEO audits with the geo-audit skill (`/geo audit <url>`) and keep each client's reports in its own folder.
```

### 3. Test it

1. Start Claude Code in an empty folder and send `/geo audit https://example.com` with a site you know.
2. Watch the 5 agents start. A full audit can take several minutes.
3. Open `GEO-AUDIT-REPORT.md` and check the score, the category breakdown, and the action plan.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo audit https://example.com"* | The full audit report |
| *"/geo audit https://example.com --overviews"* | The full audit, then the measured AI Overview check for each page |
| *"/geo audit https://example.com --rankings"* | The same, plus where each page ranks and what the top 3 ranking pages have that it doesn't |
| *"/geo audit https://example.com --sources"* | The same, plus what the pages the AI Overviews link to have that each page doesn't |
| *"Audit example.com for AI search and tell me the top 5 fixes"* | The audit, with the top fixes from its action plan in the chat |
| *"/geo report-pdf"* | A PDF of the audit you just ran |

Tips for better results:

- Keep each audit's folder. geo-compare needs two audits of the same site to show progress.
- Read the critical and high issues first; those usually block AI crawlers or hide content from them.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| The audit keeps running after the report appears | You added `--overviews`, so it's doing the AI Overview check: up to 250 Google searches in Chrome. Let it finish, or stop it and run `/geo overviews <url>` later to resume where it stopped. |
| Some agents report missing data | A page blocked fetching or timed out. The audit continues without it; re-run later or check the site's robots.txt. |
| The score seems low for a strong SEO site | GEO weighs things classic SEO doesn't, such as brand mentions on YouTube and Reddit, AI crawler access, and passage citability. The category scores show where the points went. |
