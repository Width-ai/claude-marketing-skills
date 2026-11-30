# GEO Technical | Technical SEO Audit with AI Crawler Checks, with Claude Code

**Skill folder:** [`geo/skills/geo-technical/`](../../geo/skills/geo-technical/)

`/geo technical https://example.com` audits the technical health of a site, with extra weight on what AI crawlers need. The biggest check: AI crawlers don't run JavaScript, so a site that builds its pages in the browser can look empty to GPTBot, ClaudeBot, and PerplexityBot even when people see it fine.

---

## What it's used for

- **Finding pages AI crawlers see as empty.** Client-side rendering without server-side rendering.
- **A technical baseline.** Crawlability, indexability, security, mobile, speed, and URL structure in one scored audit.
- **Briefing developers.** A list of technical fixes by severity.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo technical <url>` |
| **You provide** | The homepage URL; it also checks 2 or 3 key inner pages |
| **You get** | `GEO-TECHNICAL-AUDIT.md`: category scores, AI crawler access, a rendering assessment, Core Web Vitals risk (LCP, INP, CLS), security headers, and mobile status |
| **Tools it uses** | Web fetch, Bash (for `fetch_page.py`), and file writing |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Fetch raw pages and headers

Reads the homepage and a few inner pages as a crawler would, with their response headers.

### Step 2: Score 8 categories

Server-side rendering (15 points), Core Web Vitals (15), crawlability (15), indexability (12), security (10), mobile (10), page speed (15), and URL structure (8).

### Step 3: Write the audit

Gives the rendering check its own severity rating, and lists fixes by category.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-technical/SKILL.md` | The categories, checks, and scoring |
| `scripts/fetch_page.py` | Fetches raw HTML and headers |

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
- Check rendering and AI crawler access with the geo-technical skill before judging a site's content for AI search.
```

### 3. Test it

1. Send `/geo technical https://example.com`.
2. Open `GEO-TECHNICAL-AUDIT.md` and check the rendering assessment and the category scores.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo technical https://example.com"* | The scored technical audit |
| *"Can AI crawlers see our React site?"* | The rendering assessment for its key pages |

Tips for better results:

- Core Web Vitals here are risk indicators from the page itself, not field data. Check real numbers in Search Console or PageSpeed Insights.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| The audit says pages are empty | The site renders in the browser. Ask your developer about server-side rendering or prerendering. |
