# GEO Schema Agent | Structured Data Checks and JSON-LD Generation in One Audit Step

**Agent file:** [`geo/agents/geo-schema.md`](../../../geo/agents/geo-schema.md)

The geo-schema agent runs during a full `/geo audit` alongside 4 others. It reads raw HTML with the toolkit's fetch script, finds every JSON-LD, Microdata, and RDFa block, checks them against Schema.org, reviews sameAs entity links, flags retired schema and schema added only by JavaScript, and writes JSON-LD for what's missing. It returns the schema section of the audit and a Schema Score.

---

## What it's used for

- **The structured data part of a full audit.** What's there, what's wrong, and what to add.
- **Ready-to-paste fixes.** JSON-LD blocks in the audit itself.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../../geo/) |
| **Part of** | The GEO toolkit, installed together; launched by `/geo audit` |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Runs when** | During `/geo audit`, launched by the orchestrator |
| **You provide** | Nothing directly; the orchestrator passes the URL and the discovery results |
| **You get** | A Schema Score from 0 to 100, the schema found and checked, and generated JSON-LD |
| **Tools it uses** | Bash (for `fetch_page.py`), web fetch, and the geo-schema skill |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Fetch raw HTML

Runs `fetch_page.py` so the page's `<head>` is included.

### Step 2: Find and check

Detects every structured data block and checks it against Schema.org.

### Step 3: Check entity links

Reviews sameAs links to the brand's other profiles.

### Step 4: Generate

Writes JSON-LD for missing types from the toolkit's templates.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `agents/geo-schema.md` | The agent's instructions |
| `skills/geo-schema/` | Detection, checks, and generation rules |
| `scripts/fetch_page.py` | Raw HTML fetching |
| `schema/` | JSON-LD templates |

---

## Setup

### 1. Install the GEO toolkit

This agent is part of the GEO toolkit, which installs as one piece into Claude Code. On macOS or Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/Width-ai/claude-marketing-skills/main/geo/install.sh | bash
```

Or from a clone of this repo: `cd claude-marketing-skills/geo` and run `./install.sh`. On Windows, use `install-win.sh` from Git Bash. The installer needs Python 3.10 or later and Git, and sets up its own Python environment in `~/.claude/skills/geo/.venv/`. See [Install](../../../geo/README.md#install) for details.

Restart Claude Code after installing so it loads the new skills and agents.

### 2. Add a line to your AGENTS.md (optional)

If your project has an AGENTS.md or CLAUDE.md, add this line so your agent follows the rule even before the skill loads:

```markdown
- Let `/geo audit` launch the geo-schema agent; for schema alone, run `/geo schema`.
```

### 3. Test it

1. Run `/geo audit https://example.com`.
2. In `GEO-AUDIT-REPORT.md`, find the schema section and its JSON-LD blocks.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo audit https://example.com"* | The full audit, including this agent's section |
| *"/geo schema https://example.com"* | The schema audit on its own |

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| The section is missing from the audit | The agent failed or timed out. Re-run the audit, or run `/geo schema`. |
