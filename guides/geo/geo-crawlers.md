# GEO Crawlers | Check Which AI Crawlers Can Access Your Website, with Claude Code

**Skill folder:** [`geo/skills/geo-crawlers/`](../../geo/skills/geo-crawlers/)

`/geo crawlers https://example.com` checks whether the bots behind AI search can reach the site: GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, PerplexityBot, Google-Extended, and others. It reads robots.txt, meta robots tags, and X-Robots-Tag headers, flags Cloudflare's managed robots.txt when it blocks AI crawlers without the owner knowing, and recommends a robots.txt.

A site that blocks these crawlers can't be cited by the AI search products they feed, however good its content is.

---

## What it's used for

- **Finding accidental blocks.** A CDN setting or an old robots.txt rule that shuts out AI search.
- **Choosing what to allow.** Allow AI search bots while blocking training-only crawlers, on purpose.
- **A first check for any GEO client.** If the crawlers can't get in, nothing else matters.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo crawlers <url>` |
| **You provide** | The site's URL |
| **You get** | `GEO-CRAWLER-ACCESS.md`: allowed, blocked, or not mentioned for each of 14 crawlers, an AI visibility score, a recommended robots.txt, and a JavaScript rendering check |
| **Tools it uses** | Web fetch, Bash, and file writing |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Read the rules

Fetches robots.txt, and checks meta robots tags and X-Robots-Tag headers on key pages.

### Step 2: Map each crawler

Sorts 14 crawlers into three tiers: AI search (GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, PerplexityBot), the wider AI ecosystem (Google-Extended, GoogleOther, Applebot-Extended, Amazonbot, FacebookBot), and training only (CCBot, anthropic-ai, Bytespider, cohere-ai).

### Step 3: Recommend

Writes a robots.txt that lets AI search crawlers in, with the choice about training crawlers left to you, and notes whether pages need JavaScript to show their content.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-crawlers/SKILL.md` | The crawler list, tiers, checks, and recommended robots.txt |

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
- Check AI crawler access with the geo-crawlers skill before any other GEO work, and never block AI search crawlers without the site owner's say.
```

### 3. Test it

1. Send `/geo crawlers https://example.com` with a site you know.
2. Open `GEO-CRAWLER-ACCESS.md` and compare it with the site's robots.txt.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo crawlers https://example.com"* | The crawler access map and a recommended robots.txt |
| *"Is our site blocking ChatGPT?"* | The status of OpenAI's crawlers, with the rule that applies |

Tips for better results:

- Ask your developer or host about Cloudflare's bot settings if the report flags them; the managed robots.txt is set in Cloudflare, not in your site's files.
- Decide on training crawlers as a business choice. Blocking them doesn't stop AI search crawlers.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| robots.txt looks fine but bots are still blocked | The block may sit in a firewall, CDN bot setting, or header the skill can't see from outside. Check your host's bot protection. |
