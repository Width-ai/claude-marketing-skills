# GEO Content | Assess Content Quality and E-E-A-T for AI Search, with Claude Code

**Skill folder:** [`geo/skills/geo-content/`](../../geo/skills/geo-content/)

`/geo content https://example.com/page` rates a page's content the way search engines and AI systems judge trust: on E-E-A-T (experience, expertise, authoritativeness, and trustworthiness), plus depth, readability, freshness, signs of thin AI-written text, and topical authority. You get scores and specific rewrite recommendations.

---

## What it's used for

- **Improving pages AI answers skip.** Missing author credentials, sources, or first-hand detail.
- **Reviewing content before publishing.** A trust and depth check on a draft.
- **Prioritizing a content refresh.** Stale pages and thin sections first.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo content <url>` |
| **You provide** | A page URL |
| **You get** | `GEO-CONTENT-ANALYSIS.md`: E-E-A-T scores (25 points each), content metrics, an AI-content assessment, topical authority, freshness, and rewrite recommendations |
| **Tools it uses** | Web fetch, Bash, and file writing |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Read the page

Fetches the content, author information, dates, headings, and links.

### Step 2: Score E-E-A-T

Rates experience, expertise, authoritativeness, and trustworthiness, 25 points each, then adjusts by up to 10 points up or 5 down for topical authority.

### Step 3: Measure

Word count, readability, heading structure, internal links, freshness, and signals of generic AI-written text.

### Step 4: Recommend

Specific rewrites and additions, most important first.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-content/SKILL.md` | The E-E-A-T rubric, metrics, and report format |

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
- Assess content quality with the geo-content skill, and add only real author credentials, sources, and experience when acting on it.
```

### 3. Test it

1. Send `/geo content https://example.com/blog/post`.
2. Open `GEO-CONTENT-ANALYSIS.md` and check the four E-E-A-T scores and the recommendations.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo content https://example.com/guide"* | The content and E-E-A-T analysis |
| *"Why isn't this article cited by AI search?"* | The content gaps that matter most |

Tips for better results:

- Act on experience and trust gaps with real details: named authors, real credentials, first-hand examples, and sources. Don't invent them.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| A strong page scores low on experience | The page doesn't show first-hand experience, such as original photos, data, or examples. Add what the business really has. |
