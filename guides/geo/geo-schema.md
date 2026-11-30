# GEO Schema | Audit and Generate JSON-LD Structured Data for AI Search, with Claude Code

**Skill folder:** [`geo/skills/geo-schema/`](../../geo/skills/geo-schema/)

`/geo schema https://example.com` finds the Schema.org structured data on a page, checks it, and writes ready-to-paste JSON-LD for what's missing. Structured data is how AI systems and search engines tell exactly who a business is and what a page is about, so it carries extra weight for AI search.

It reads the raw HTML with a script, because the usual web fetch drops the page's `<head>`, where much of the structured data lives.

---

## What it's used for

- **Fixing broken or missing schema.** Errors flagged, and the right JSON-LD written for the business type.
- **Linking the brand as one entity.** Organization schema with sameAs links to its profiles elsewhere.
- **Removing outdated markup.** Schema types Google has retired or restricted.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo schema <url>` |
| **You provide** | A page URL |
| **You get** | `GEO-SCHEMA-REPORT.md`: the schema found and its problems, a sameAs link check, retired-schema flags, and JSON-LD code blocks ready to paste |
| **Tools it uses** | Bash (for `fetch_page.py`), web fetch, and file writing |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Read the raw HTML

Runs `fetch_page.py` to get the full page, including the `<head>`.

### Step 2: Find and check

Detects JSON-LD, Microdata, and RDFa, and checks each against Schema.org. Flags HowTo (retired by Google in September 2023) and FAQPage (restricted in August 2023), and schema that only appears after JavaScript runs.

### Step 3: Check entity links

Reviews the sameAs links that tie the business to Wikipedia, Wikidata, LinkedIn, and its other profiles.

### Step 4: Generate

Writes JSON-LD for the missing types that matter most for AI search, starting from the toolkit's templates: Organization with sameAs, Article with a Person author, speakable, BreadcrumbList, and WebSite with SearchAction.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-schema/SKILL.md` | Detection, checks, and generation rules |
| `scripts/fetch_page.py` | Fetches raw HTML, headings, meta tags, and JSON-LD |
| `schema/` | JSON-LD templates: organization, local business, article and author, product, SaaS, and website search |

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
- Audit and write structured data with the geo-schema skill, and fill every placeholder in its JSON-LD with real business details before publishing.
```

### 3. Test it

1. Send `/geo schema https://example.com`.
2. Paste one of the generated JSON-LD blocks into Google's Rich Results Test or the Schema.org validator.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo schema https://example.com"* | The schema audit and generated JSON-LD |
| *"Write Organization schema for us with our social profiles"* | An Organization block with sameAs links |

Tips for better results:

- Replace every placeholder in generated JSON-LD (they look like `YOUR_FIELD_NAME`) with real details. Don't publish ratings or reviews that aren't real.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| No schema found, but the page has some | It's added by JavaScript after the page loads, which AI crawlers may not see. The report flags this; move it into the server-rendered HTML. |
