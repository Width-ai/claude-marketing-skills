# GEO Report PDF | Turn a GEO Audit into a Styled PDF Report, with Claude Code

**Skill folder:** [`geo/skills/geo-report-pdf/`](../../geo/skills/geo-report-pdf/)

`/geo report-pdf` turns `GEO-AUDIT-REPORT.md` into a styled PDF: a dark cover page with the GEO Score, color-coded score tables, findings tagged by severity, and the roadmap. It uses pandoc to build an HTML page from the report, then Chrome to print it to PDF.

---

## What it's used for

- **Client deliverables.** A polished PDF to send after an audit.
- **Agency branding.** Edit the CSS and HTML templates to match your brand.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo report-pdf` in a folder with an audit |
| **You provide** | A `GEO-AUDIT-REPORT.md` in the current folder (run `/geo audit` first) |
| **You get** | `GEO-REPORT.html` and `GEO-REPORT.pdf` |
| **Tools it uses** | Bash (pandoc and Chrome headless) and file writing |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Find the audit

Looks for `GEO-AUDIT-REPORT.md` in the current folder, and asks you to run `/geo audit` if it isn't there.

### Step 2: Read the cover details

Pulls the brand name, domain, GEO Score, date, and locations from the top of the report.

### Step 3: Build the HTML

Runs pandoc with the toolkit's HTML template and CSS to make a self-contained `GEO-REPORT.html`.

### Step 4: Print to PDF

Runs Chrome headless to print `GEO-REPORT.pdf`. A script in the template colors score cells and tags findings by severity before printing.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-report-pdf/SKILL.md` | The pipeline and the pandoc and Chrome commands |
| `templates/geo-report-template.html` | The pandoc template: cover, layout, and coloring script |
| `templates/geo-report-style.css` | Colors and typography |

---

## Setup

### 1. Install the GEO toolkit

This skill is part of the GEO toolkit, which installs as one piece into Claude Code. On macOS or Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/Width-ai/claude-marketing-skills/main/geo/install.sh | bash
```

Or from a clone of this repo: `cd claude-marketing-skills/geo` and run `./install.sh`. On Windows, use `install-win.sh` from Git Bash. The installer needs Python 3.10 or later and Git, and sets up its own Python environment in `~/.claude/skills/geo/.venv/`. See [Install](../../geo/README.md#install) for details.

Restart Claude Code after installing so it loads the new skills and agents.

### 2. Install pandoc and Chrome

The PDF needs pandoc (`brew install pandoc` on a Mac) and Google Chrome. The skill expects Chrome at `/Applications/Google Chrome.app/`, the macOS location; on other systems, tell Claude where Chrome is.

### 3. Add a line to your AGENTS.md (optional)

If your project has an AGENTS.md or CLAUDE.md, add this line so your agent follows the rule even before the skill loads:

```markdown
- Make GEO PDF reports with the geo-report-pdf skill after `/geo audit`, in the client's folder.
```

### 4. Test it

1. In a folder where you've run `/geo audit`, send `/geo report-pdf`.
2. Open `GEO-REPORT.pdf` and check the cover score matches the audit.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo report-pdf"* | The PDF of the audit in the current folder |
| *"Make the PDF with our brand colors"* | Claude edits the CSS template, then rebuilds the PDF |

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| pandoc: command not found | pandoc isn't installed. Install it (`brew install pandoc` on a Mac). |
| Chrome isn't found | Chrome isn't at the macOS path the skill uses. Tell Claude the path to Chrome or Chromium on your system. |
| No audit report found | Run `/geo audit <url>` in the same folder first. |
