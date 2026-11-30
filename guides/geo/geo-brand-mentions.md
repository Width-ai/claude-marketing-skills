# GEO Brand Mentions | Measure Your Brand's Presence Where AI Models Look, with Claude Code

**Skill folder:** [`geo/skills/geo-brand-mentions/`](../../geo/skills/geo-brand-mentions/)

`/geo brands https://example.com` checks how visible a brand is on the sites AI models lean on to recognize and recommend companies: YouTube, Reddit, Wikipedia and Wikidata, LinkedIn, and others. It scores each platform, combines them into a Brand Authority Score from 0 to 100, and lists what to do on each.

---

## What it's used for

- **Explaining why AI answers skip a brand.** Thin presence on the sites AI models draw from.
- **Planning off-site work.** Which platform to invest in first.
- **Benchmarking clients.** One score to track over time.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo brands <url>` |
| **You provide** | The site's URL; the brand name and industry if they aren't clear from the site |
| **You get** | `GEO-BRAND-MENTIONS.md`: scores per platform, sentiment, the Brand Authority Score, and recommendations |
| **Tools it uses** | Web search and fetch, Bash (for `brand_scanner.py` and the Wikipedia API), and file writing |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Identify the brand

Reads the site for the brand name and industry, or uses what you give.

### Step 2: Check each platform

Looks for the brand on YouTube, Reddit, Wikipedia and Wikidata (through Wikipedia's API, since web search alone misses entries), LinkedIn, and other platforms.

### Step 3: Score

Weights the platforms: YouTube 25%, Reddit 25%, Wikipedia and Wikidata 20%, LinkedIn 15%, others 15%.

### Step 4: Recommend

Lists the gaps platform by platform, most valuable first.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-brand-mentions/SKILL.md` | Platforms, weights, checks, and report format |
| `scripts/brand_scanner.py` | The platform checks |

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
- Check brand presence on AI-cited platforms with the geo-brand-mentions skill, and confirm every mention it reports before quoting it.
```

### 3. Test it

1. Send `/geo brands https://example.com` for a brand you know.
2. Check a few of the mentions it reports against the platforms themselves.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo brands https://example.com"* | The Brand Authority Score and platform breakdown |
| *"Is our brand on Wikipedia or Wikidata?"* | The Wikipedia and Wikidata check |

Tips for better results:

- Give the exact brand name if it's a common word, so the search doesn't pick up unrelated mentions.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| Mentions of a different company show up | The brand name is ambiguous. Give the name with the industry or domain. |
| A platform shows nothing though the brand is there | Search results vary and some platforms limit access. Check that platform by hand. |
