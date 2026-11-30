# GEO Platform Optimizer | Optimize for Google AI Overviews, ChatGPT, Perplexity, Gemini, and Copilot with Claude Code

**Skill folder:** [`geo/skills/geo-platform-optimizer/`](../../geo/skills/geo-platform-optimizer/)

`/geo platforms https://example.com` scores the site's readiness for each AI search platform separately: Google AI Overviews, ChatGPT web search, Perplexity, Google Gemini, and Bing Copilot. Each one draws on different signals, so a site can do well in one and be missing from another. You get a score per platform, its gaps, and an action plan that starts with fixes that help on several platforms at once.

---

## What it's used for

- **Deciding where to focus.** The platform your customers use most, and what it needs.
- **Explaining uneven visibility.** Why a brand shows up in one AI answer and not another.
- **Building a cross-platform plan.** Fixes that pay off on several platforms first.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo platforms <url>` |
| **You provide** | The site's URL and its main topic or industry |
| **You get** | `GEO-PLATFORM-OPTIMIZATION.md`: scores and gaps for each of the 5 platforms, and a cross-platform action plan |
| **Tools it uses** | Web search and fetch, Bash, and file writing |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Check each platform's signals

Google AI Overviews leans on top-10 rankings and question-and-answer structure; ChatGPT on entity presence such as Wikipedia; Perplexity on Reddit presence and original research; Gemini on YouTube and a Knowledge Panel; Bing Copilot on Bing indexing, IndexNow, and Bing Webmaster Tools.

### Step 2: Score each platform

Rates readiness from 0 to 100 per platform.

### Step 3: Plan

Lists each platform's gaps, then a combined plan with the fixes that help the most platforms first.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-platform-optimizer/SKILL.md` | Each platform's signals, scoring, and report format |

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
- Plan AI search work platform by platform with the geo-platform-optimizer skill.
```

### 3. Test it

1. Send `/geo platforms https://example.com` and name the industry.
2. Open `GEO-PLATFORM-OPTIMIZATION.md` and check there's a score and gap list for each platform.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo platforms https://example.com"* | Scores and gaps for all 5 platforms |
| *"How do we get cited in Perplexity?"* | The Perplexity section and its fixes |

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| Bing Copilot scores low on a site that ranks well in Google | Bing is a separate index. Check that the site is verified in Bing Webmaster Tools and submits URLs. |
