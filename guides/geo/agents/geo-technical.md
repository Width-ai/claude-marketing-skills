# GEO Technical Agent | Technical SEO and AI Crawler Rendering Checks in One Audit Step

**Agent file:** [`geo/agents/geo-technical.md`](../../../geo/agents/geo-technical.md)

The geo-technical agent runs during a full `/geo audit` alongside 4 others. It fetches raw HTML and response headers and checks the technical basics, with the most weight on whether pages render on the server, since AI crawlers don't run JavaScript. It returns the technical section of the audit and a Technical Score.

---

## What it's used for

- **The technical part of a full audit.** Rendering, crawlability, meta tags, security, Core Web Vitals risk, mobile, and URLs.
- **Flagging the rendering risk early.** A severity rating for pages AI crawlers may see as empty.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../../geo/) |
| **Part of** | The GEO toolkit, installed together; launched by `/geo audit` |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Runs when** | During `/geo audit`, launched by the orchestrator |
| **You provide** | Nothing directly; the orchestrator passes the URL and the discovery results |
| **You get** | A Technical Score from 0 to 100 with a breakdown by category, and a rendering severity rating (critical, high, medium, or low) |
| **Tools it uses** | Bash (for `fetch_page.py`), web fetch, and the geo-technical skill |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Fetch raw pages

Reads the HTML and headers as a crawler would.

### Step 2: Check rendering

Compares server-rendered content with what the page needs JavaScript to show.

### Step 3: Check the rest

Crawlability, meta tags, security headers, Core Web Vitals risk, mobile, and URL structure.

### Step 4: Score

Returns the score and its breakdown.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `agents/geo-technical.md` | The agent's instructions |
| `skills/geo-technical/` | The technical checks and scoring |
| `scripts/fetch_page.py` | Raw HTML and header fetching |

---

## Setup

### 1. Install the GEO toolkit

This agent is part of the GEO toolkit, which installs as one piece into Claude Code. On macOS or Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/Width-ai/claude-marketing-skills/main/geo/install.sh | bash
```

Or from a clone of this repo: `cd claude-marketing-skills/geo` and run `./install.sh`. On Windows, use `install-win.sh` from Git Bash. The installer needs Python 3.10 or later and Git, and sets up its own Python environment in `~/.claude/skills/geo/.venv/`. See [Install](../../../geo/README.md#install) for details.

Restart Claude Code after installing so it loads the new skills and agents.

### 2. Add a line to your AGENTS.md (optional)

If your project has an AGENTS.md or CLAUDE.md, add this line so your agent follows the rule even before the skill loads:

```markdown
- Let `/geo audit` launch the geo-technical agent; for the technical audit alone, run `/geo technical`.
```

### 3. Test it

1. Run `/geo audit https://example.com`.
2. In `GEO-AUDIT-REPORT.md`, find the technical section and the rendering rating.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo audit https://example.com"* | The full audit, including this agent's section |
| *"/geo technical https://example.com"* | The technical audit on its own |

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| The section is missing from the audit | The agent failed or timed out. Re-run the audit, or run `/geo technical`. |
