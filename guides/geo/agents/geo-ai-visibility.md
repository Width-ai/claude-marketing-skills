# GEO AI Visibility Agent | Citability, AI Crawlers, llms.txt, and Brand Mentions in One Audit Step

**Agent file:** [`geo/agents/geo-ai-visibility.md`](../../../geo/agents/geo-ai-visibility.md)

The geo-ai-visibility agent is one of the 5 agents a full `/geo audit` runs at the same time. It covers the parts of the audit most specific to AI search: how quotable the content is, whether AI crawlers can reach the site, the state of llms.txt, and the brand's presence on the sites AI models cite. It returns a section of the audit and an AI Visibility Score.

---

## What it's used for

- **The AI visibility part of a full audit.** The highest-weighted category of the GEO Score.
- **Running the four checks together.** Citability, crawlers, llms.txt, and brand mentions in one pass.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../../geo/) |
| **Part of** | The GEO toolkit, installed together; launched by `/geo audit` |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Runs when** | During `/geo audit`, launched by the orchestrator |
| **You provide** | Nothing directly; the orchestrator passes the URL and the discovery results |
| **You get** | The audit's AI visibility section and an AI Visibility Score from 0 to 100 |
| **Tools it uses** | Web fetch, Bash, and the geo-citability, geo-crawlers, geo-llmstxt, and geo-brand-mentions skills |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Score citability

Rates the content blocks on the key pages for AI citation readiness.

### Step 2: Check crawler access

Reads robots.txt for the AI crawlers that matter.

### Step 3: Check llms.txt

Validates the file, or notes it's missing.

### Step 4: Scan brand mentions

Checks YouTube, Reddit, Wikipedia, and LinkedIn.

### Step 5: Score

Citability 35%, brand mentions 30%, crawler access 25%, llms.txt 10%.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `agents/geo-ai-visibility.md` | The agent's instructions |
| `skills/geo-citability/` | Citability scoring |
| `skills/geo-crawlers/` | Crawler access |
| `skills/geo-llmstxt/` | llms.txt checks |
| `skills/geo-brand-mentions/` | Brand mention scanning |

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
- Let `/geo audit` launch the geo-ai-visibility agent; for one check, run its skill directly, such as `/geo crawlers`.
```

### 3. Test it

1. Run `/geo audit https://example.com`.
2. In `GEO-AUDIT-REPORT.md`, find the AI visibility section and its score.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo audit https://example.com"* | The full audit, including this agent's section |
| *"Just check AI visibility for example.com"* | Claude runs the four checks this agent covers |

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| The section is missing from the audit | The agent failed or timed out. Re-run the audit, or run the four commands one by one. |
