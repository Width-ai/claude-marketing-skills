# GEO Compare | Monthly GEO Progress Reports from Two Audits, with Claude Code

**Skill folder:** [`geo/skills/geo-compare/`](../../geo/skills/geo-compare/)

`/geo compare acme.com` compares a client's baseline audit with the latest one and writes a monthly progress report: the score change, before-and-after breakdowns by category, platform, and crawler, which action items are done, wins to highlight, new issues, and the trend over six months.

---

## What it's used for

- **Monthly client check-ins.** A "here's your progress" report from two audits.
- **Showing the value of GEO work.** Score changes tied to the actions taken.
- **Catching regressions.** New issues since the last audit.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo compare <domain>`, or `/geo compare <baseline file> <current file>` |
| **You provide** | A domain with two or more saved audits, or two audit files |
| **You get** | `~/.geo-prospects/reports/<domain>-monthly-<YYYY-MM>.md` |
| **Tools it uses** | File reading and writing, and Bash |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Find the audits

Takes the earliest and latest audits for the domain from `~/.geo-prospects/audits/`, or the two files you name.

### Step 2: Compare

Calculates the change in the GEO Score and every category, platform, and crawler status.

### Step 3: Track actions

Marks which items from the baseline's action plan are done.

### Step 4: Write the report

Score progress, before and after tables, wins, new issues, and the trend.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-compare/SKILL.md` | The comparison steps and the report template |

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
- Write monthly GEO progress reports with the geo-compare skill from saved audits of the same site.
```

### 3. Test it

1. Save two audits of the same site (for example with `/geo prospect audit`, a few weeks apart).
2. Send `/geo compare <domain>` and check the report's before and after scores match the two audits.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo compare acme.com"* | This month's progress report |
| *"/geo compare old-audit.md new-audit.md"* | A comparison of those two files |

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| It finds only one audit | There's one saved audit for the domain. Run another, then compare. |
