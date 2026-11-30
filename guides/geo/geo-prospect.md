# GEO Prospect | Track GEO Agency Prospects from Lead to Client, with Claude Code

**Skill folder:** [`geo/skills/geo-prospect/`](../../geo/skills/geo-prospect/)

`/geo prospect` is a small CRM for agencies selling GEO services. It tracks each prospect through five stages (lead, qualified, proposal, won, lost) with contact details, notes, deal values, and audit history, and shows a pipeline summary with a revenue forecast. Everything is stored in one file on your computer: `~/.geo-prospects/prospects.json`.

---

## What it's used for

- **Running a GEO agency pipeline.** Leads, audits, proposals, and won deals in one place.
- **Keeping audit history per prospect.** Quick audits saved to the prospect's record.
- **Revenue forecasting.** Monthly value of won and pipeline deals.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo prospect <command>` |
| **You provide** | Domains, contact details, notes, status changes, and deal values |
| **You get** | Updates to `~/.geo-prospects/prospects.json`, audit snapshots in `~/.geo-prospects/audits/`, and pipeline summaries in the chat |
| **Tools it uses** | Bash, file reading and writing, and the toolkit's CRM scripts |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Add prospects

`/geo prospect new <domain>` asks for the details and creates a record.

### Step 2: Work the pipeline

`list` (optionally by status), `show`, `audit` (runs a quick GEO audit and saves it to the record), `note`, and `status` move prospects along.

### Step 3: Close

`won <domain> <monthly value>` records the contract value; `lost <domain> "<reason>"` records why.

### Step 4: Review

`pipeline` shows the stages with a revenue forecast. For a dashboard, run `crm_dashboard.py` in a terminal, or the web app at http://localhost:5050.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-prospect/SKILL.md` | Commands, data structure, and stage definitions |
| `scripts/crm_dashboard.py` | A terminal dashboard of the pipeline |
| `scripts/webapp/app.py` | A Flask web app for the CRM, at http://localhost:5050 |
| `examples/prospects-demo.json` | Sample CRM data |

---

## Setup

### 1. Install the GEO toolkit

This skill is part of the GEO toolkit, which installs as one piece into Claude Code. On macOS or Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/Width-ai/claude-marketing-skills/main/geo/install.sh | bash
```

Or from a clone of this repo: `cd claude-marketing-skills/geo` and run `./install.sh`. On Windows, use `install-win.sh` from Git Bash. The installer needs Python 3.10 or later and Git, and sets up its own Python environment in `~/.claude/skills/geo/.venv/`. See [Install](../../geo/README.md#install) for details.

Restart Claude Code after installing so it loads the new skills and agents.

### 2. Open the dashboards (optional)

The terminal dashboard: `~/.claude/skills/geo/.venv/bin/python3 ~/.claude/skills/geo/scripts/crm_dashboard.py`. The web app: `~/.claude/skills/geo/.venv/bin/python3 ~/.claude/skills/geo/scripts/webapp/app.py`, then open http://localhost:5050. Both read `~/.geo-prospects/`.

### 3. Add a line to your AGENTS.md (optional)

If your project has an AGENTS.md or CLAUDE.md, add this line so your agent follows the rule even before the skill loads:

```markdown
- Track GEO prospects with the geo-prospect skill; the data lives in `~/.geo-prospects/prospects.json`, so back it up.
```

### 4. Test it

1. Send `/geo prospect new example.com` and answer the prompts.
2. Send `/geo prospect list` and check the new prospect shows as a lead.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo prospect new acme.com"* | A new lead record |
| *"/geo prospect audit acme.com"* | A quick audit saved to the prospect |
| *"/geo prospect won acme.com 5000"* | The prospect marked won at 5,000 a month |
| *"/geo prospect pipeline"* | The pipeline by stage, with a revenue forecast |

Tips for better results:

- Back up `~/.geo-prospects/`. It's the only copy of your CRM data, and the uninstaller leaves it in place.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| The web app won't start | Port 5050 is in use, or the toolkit's Python environment is missing. Close the other app or run the installer again. |
