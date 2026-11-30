# GEO | Optimize a Website for AI Search with One /geo Command in Claude Code

**Skill folder:** [`geo/geo/`](../../geo/geo/)

Type `/geo audit https://example.com` in Claude Code and the toolkit runs a full generative engine optimization (GEO) audit: how easily ChatGPT, Claude, Perplexity, Gemini, and Google AI Overviews can find, read, and cite the site, on top of its SEO basics. The `geo` skill is the front door. It reads the command, works out what kind of business the site is, and hands the work to the right sub-skill, or, for a full audit, to 5 agents running at the same time.

Every other GEO command goes through it too, from a quick visibility check to a client proposal.

To automate the content side of GEO, read our free [Automated Content Generation Ebook](https://www.width.ai/automated-content-generation-ebook). It explains how an AI system that writes long-form content built to rank works, and how to plug it into the marketing tools you already use.

---

## What it's used for

- **Full audits.** One command for a scored audit of a site's AI search readiness, with an action plan.
- **Single checks.** Citability, AI crawler access, llms.txt, brand mentions, platforms, schema, technical SEO, or content, one at a time.
- **Client work.** Reports, PDFs, proposals, monthly progress reports, and a prospect pipeline for agencies.
- **A quick look.** A short visibility snapshot in the chat before deciding on a full audit.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | Typing `/geo <command> <url>`, such as `/geo audit https://example.com`, or asking about a site's AI search visibility |
| **You provide** | A URL (or a domain, for the agency commands) |
| **You get** | The report file for the command you ran, in the folder you started Claude Code from |
| **Tools it uses** | Web fetch, Bash (for the toolkit's Python scripts), file writing, and agents for full audits |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

```mermaid
flowchart TD
    A["/geo command"] --> B{"Which command?"}
    B -- "audit" --> C["Discovery: homepage,<br/>business type, sitemap"]
    C --> D["5 agents in parallel"]
    D --> E["GEO Score and<br/>GEO-AUDIT-REPORT.md"]
    B -- "any other" --> F["Matching sub-skill"]
    F --> G["That command's report"]
```

### Step 1: Read the command

The skill matches the first word after `/geo` to a sub-skill: `audit`, `quick`, `page`, `citability`, `crawlers`, `llmstxt`, `brands`, `platforms`, `schema`, `technical`, `content`, `report`, `report-pdf`, `prospect`, `proposal`, `compare`, or `update`.

### Step 2: Detect the business type

It reads the homepage and classifies the site as SaaS, local business, ecommerce, publisher, agency, or other. The type changes which schema, platforms, and fixes the recommendations focus on.

### Step 3: Run the audit or the single check

For `/geo audit`, it launches 5 agents at once: AI visibility, platform analysis, technical, content, and schema. Each scores its slice. For any other command, the matching sub-skill does the work.

### Step 4: Combine and write

For a full audit, it weights the agents' scores into a GEO Score from 0 to 100 (AI citability and visibility 25%, brand authority 20%, content and E-E-A-T 20%, technical 15%, structured data 10%, platforms 10%) and writes `GEO-AUDIT-REPORT.md`.

It keeps crawling polite: at most 50 pages per audit, a 30-second timeout, a 1-second pause between requests, at most 5 at once, and it always respects robots.txt.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `geo/SKILL.md` | The command list, routing, business type rules, scoring, and output files |
| `skills/` | The 15 sub-skills it routes to |
| `agents/` | The 5 agents a full audit launches |
| `docs/` | Architecture, commands, scoring method, FAQ, and getting started |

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
- Use the GEO toolkit's `/geo` commands for AI search visibility work, and keep its crawl limits: 50 pages per audit, one request per second, robots.txt respected.
```

### 3. Test it

1. Start Claude Code in an empty folder and send: `/geo quick https://example.com` with a site you know.
2. Claude fetches the homepage and shows a short visibility snapshot in the chat. Allow a minute.
3. Then run `/geo audit` on the same site and check that `GEO-AUDIT-REPORT.md` appears in the folder, with a GEO Score and an action plan.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo audit https://example.com"* | The full audit report with the GEO Score, findings by severity, and an action plan |
| *"/geo quick https://example.com"* | A short visibility snapshot in the chat, no file |
| *"/geo page https://example.com/pricing"* | A deep analysis of one page, in `GEO-PAGE-ANALYSIS.md` |
| *"/geo crawlers https://example.com"* | Which AI crawlers can reach the site |
| *"/geo report https://example.com"* | A client-ready report |

Tips for better results:

- Run Claude Code from a folder per client or site, because every report lands in the current folder.
- Start with `/geo quick` to decide whether a full audit is worth it.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| A full audit takes a long time | It fetches up to 50 pages with a pause between requests, and runs 5 agents. Use `/geo quick` or a single command for a faster answer. |
| The business type is wrong | Tell Claude the right type before the audit, such as "this is a local business"; recommendations depend on it. |
