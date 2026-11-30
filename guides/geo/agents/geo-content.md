# GEO Content Agent | E-E-A-T and Content Quality Checks in One Audit Step

**Agent file:** [`geo/agents/geo-content.md`](../../../geo/agents/geo-content.md)

The geo-content agent runs during a full `/geo audit` alongside 4 others. It rates the site's content on E-E-A-T (experience, expertise, authoritativeness, and trustworthiness), and measures word count, readability, headings, internal links, signs of generic AI-written text, topical authority, and freshness. It returns the content section of the audit and a Content Score.

---

## What it's used for

- **The content part of a full audit.** One of the three highest-weighted categories.
- **Spotting trust gaps across key pages.** Missing authors, sources, and first-hand detail.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../../geo/) |
| **Part of** | The GEO toolkit, installed together; launched by `/geo audit` |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Runs when** | During `/geo audit`, launched by the orchestrator |
| **You provide** | Nothing directly; the orchestrator passes the URL and the discovery results |
| **You get** | A Content Score from 0 to 100, the E-E-A-T breakdown, and an AI-content assessment |
| **Tools it uses** | Web fetch, Bash, and the geo-content skill |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Read the key pages

Fetches the content, author details, and dates.

### Step 2: Score E-E-A-T

25 points for each of the four parts.

### Step 3: Measure

Depth, readability, structure, links, AI-content signals, topical authority, and freshness.

### Step 4: Score

Returns the score and its breakdown.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `agents/geo-content.md` | The agent's instructions |
| `skills/geo-content/` | The E-E-A-T rubric and metrics |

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
- Let `/geo audit` launch the geo-content agent; for one page, run `/geo content`.
```

### 3. Test it

1. Run `/geo audit https://example.com`.
2. In `GEO-AUDIT-REPORT.md`, find the content section and its E-E-A-T scores.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo audit https://example.com"* | The full audit, including this agent's section |
| *"/geo content https://example.com/page"* | The content analysis for one page |

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| The section is missing from the audit | The agent failed or timed out. Re-run the audit, or run `/geo content` on key pages. |
