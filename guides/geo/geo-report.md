# GEO Report | Turn a GEO Audit into a Client-Ready Report, with Claude Code

**Skill folder:** [`geo/skills/geo-report/`](../../geo/skills/geo-report/)

`/geo report https://example.com` combines the toolkit's audit files into one report for business owners, not developers. Technical findings are translated into business impact, with a readiness score, a visibility dashboard, and an action plan sorted by effort. Expect 3,000 to 6,000 words.

---

## What it's used for

- **Client deliverables.** One document to send after an audit.
- **Explaining GEO to non-technical owners.** Plain language and a glossary.
- **The source for the PDF.** geo-report-pdf styles the audit report for print.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo report <url>` |
| **You provide** | The URL. It reads the audit files already in the folder, and runs what's missing. |
| **You get** | `GEO-CLIENT-REPORT.md`: executive summary, GEO readiness score, AI visibility dashboard, crawler access, brand authority, citability, technical health, schema status, an action plan with effort and impact, and a glossary. If `GEO-AI-OVERVIEWS.md` is in the folder, also what Google's AI Overviews say about your topics and, from a `--sources` or `--rankings` run, what the pages Google draws on or ranks have that yours don't |
| **Tools it uses** | Web fetch, Bash, and file writing |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Collect the findings

Reads the platform, schema, technical, and content reports, and the llms.txt, brand mention, and AI Overview reports if present. The AI Overview numbers, including the top 3 rankings from a `--rankings` run, are copied exactly as measured, and gaps from `--sources` and `--rankings` runs are added to the content gaps.

### Step 2: Translate

Rewrites each finding as its effect on the business, in plain words.

### Step 3: Write

Builds the report from the summary down to the action plan and glossary.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-report/SKILL.md` | The report structure and writing rules |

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
- Write client GEO reports with the geo-report skill from audit files in the client's folder, and check every number against the audit before sending.
```

### 3. Test it

1. In a folder where you've run `/geo audit`, send `/geo report https://example.com`.
2. Open `GEO-CLIENT-REPORT.md` and check the scores match the audit.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo report https://example.com"* | The client report |
| *"Write the audit up for the client's CEO"* | The client report, with the summary up front |

Tips for better results:

- Check any business-impact or dollar framing before sending; it's the report's estimate, not a measurement.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| The report misses a section | That audit file isn't in the folder. Run the matching command, such as `/geo brands`, then the report again. |
