# GEO Platform Analysis Agent | Readiness for Each AI Search Platform in One Audit Step

**Agent file:** [`geo/agents/geo-platform-analysis.md`](../../../geo/agents/geo-platform-analysis.md)

The geo-platform-analysis agent runs during a full `/geo audit` alongside 4 others. It scores the site's readiness for Google AI Overviews, ChatGPT web search, Perplexity, Google Gemini, and Bing Copilot one by one, and returns the platform section of the audit.

---

## What it's used for

- **The platform part of a full audit.** Scores per platform and an average.
- **Cross-platform priorities.** Fixes that help on several platforms at once.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../../geo/) |
| **Part of** | The GEO toolkit, installed together; launched by `/geo audit` |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Runs when** | During `/geo audit`, launched by the orchestrator |
| **You provide** | Nothing directly; the orchestrator passes the URL and the discovery results |
| **You get** | Scores from 0 to 100 for each platform, a platform readiness average, and cross-platform actions |
| **Tools it uses** | Web search and fetch, Bash, and the geo-platform-optimizer skill |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Check each platform's signals

Uses each platform's own scoring rubric and signal checks.

### Step 2: Score

Rates each platform and averages them.

### Step 3: Recommend

Lists the actions that help the most platforms first.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `agents/geo-platform-analysis.md` | The agent's instructions |
| `skills/geo-platform-optimizer/` | The platform rubrics |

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
- Let `/geo audit` launch the geo-platform-analysis agent; for platforms alone, run `/geo platforms`.
```

### 3. Test it

1. Run `/geo audit https://example.com`.
2. In `GEO-AUDIT-REPORT.md`, find the platform section and its five scores.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo audit https://example.com"* | The full audit, including this agent's section |
| *"/geo platforms https://example.com"* | The same analysis on its own, as a separate report |

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| The section is missing from the audit | The agent failed or timed out. Re-run the audit, or run `/geo platforms`. |
