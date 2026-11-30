# GEO llms.txt | Check or Generate an llms.txt File for Your Website, with Claude Code

**Skill folder:** [`geo/skills/geo-llmstxt/`](../../geo/skills/geo-llmstxt/)

`/geo llmstxt https://example.com` works with llms.txt, a proposed standard file that gives AI systems a short, structured map of a site's most important pages. If the site has one, the skill checks its format and completeness. If not, it crawls the site and writes one ready to upload.

---

## What it's used for

- **Creating an llms.txt.** A ready-to-deploy file built from the site's real pages.
- **Checking an existing one.** Format errors, missing key pages, and weak descriptions.
- **Keeping it current.** Re-run after adding major pages.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo llmstxt <url>` |
| **You provide** | The site's URL |
| **You get** | With a file: `GEO-LLMSTXT-ANALYSIS.md` with format checks, missing pages, and a score. Without one: a new `llms.txt` and `GEO-LLMSTXT-GENERATION.md` explaining the pages chosen. |
| **Tools it uses** | Web fetch, Bash (for `llmstxt_generator.py`), and file writing |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Look for the file

Fetches `/llms.txt`. If it exists, the skill checks it; if not, it writes one.

### Step 2: Check mode

Validates the format (an H1 title, a short summary in a blockquote, H2 sections, absolute links with descriptions) and scores it on completeness (40%), accuracy (35%), and usefulness (25%).

### Step 3: Generate mode

Crawls the site, picks the pages that matter most, groups them into sections, and writes each link with a one-line description.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-llmstxt/SKILL.md` | The llms.txt format, checks, and generation steps |
| `scripts/llmstxt_generator.py` | Validation and generation helpers |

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
- Create and check llms.txt files with the geo-llmstxt skill, and review the pages it picks before uploading.
```

### 3. Test it

1. Send `/geo llmstxt https://example.com` for a site without an llms.txt.
2. Check the new `llms.txt`: every link works and every description is accurate.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo llmstxt https://example.com"* | A check of the existing file, or a new one |
| *"Write an llms.txt for our docs site"* | A generated file focused on the docs |

Tips for better results:

- Upload the file to the site root, so it's at `https://yoursite.com/llms.txt`.
- llms.txt is a proposal, not something every AI platform reads yet. Treat it as low effort, possible upside.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| The generated file misses key pages | They aren't in the sitemap or linked from the pages it crawled. Name them and ask Claude to add them. |
