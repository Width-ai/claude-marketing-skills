# GEO Proposal | Generate a GEO Service Proposal from an Audit, with Claude Code

**Skill folder:** [`geo/skills/geo-proposal/`](../../geo/skills/geo-proposal/)

`/geo proposal acme.com` writes a client-ready GEO service proposal from the prospect's audit: an executive summary, the findings, three service packages with pricing, an ROI projection, a timeline, and terms. It recommends a package based on the GEO Score and marks the prospect as "proposal" in the CRM.

---

## What it's used for

- **Turning audits into proposals fast.** The audit's findings become the case for the work.
- **Consistent packaging.** The same three tiers every time, recommended by score.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo proposal <domain>` |
| **You provide** | A domain with an audit (or the path to an audit file); the prospect's CRM record if there is one |
| **You get** | `~/.geo-prospects/proposals/<domain>-proposal-<date>.md`, and the prospect's status set to proposal |
| **Tools it uses** | File reading and writing, Bash, and web fetch |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Load the audit

Reads the latest audit for the domain from `~/.geo-prospects/audits/`, or the file you name, and the CRM record.

### Step 2: Pick a package

Recommends by GEO Score: 0 to 40 Premium, 41 to 60 Standard, 61 to 75 Basic.

### Step 3: Write the proposal

Executive summary, findings, the three packages (as written upstream: Basic at 2,500 euros a month, Standard at 5,000, Premium at 9,500), an ROI projection, a timeline, and terms.

### Step 4: Update the CRM

Sets the prospect's status to proposal.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-proposal/SKILL.md` | The proposal template, packages, pricing, and tier rules |
| `examples/electron-srl.com-proposal.md` | A sample proposal |

---

## Setup

### 1. Install the GEO toolkit

This skill is part of the GEO toolkit, which installs as one piece into Claude Code. On macOS or Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/Width-ai/claude-marketing-skills/main/geo/install.sh | bash
```

Or from a clone of this repo: `cd claude-marketing-skills/geo` and run `./install.sh`. On Windows, use `install-win.sh` from Git Bash. The installer needs Python 3.10 or later and Git, and sets up its own Python environment in `~/.claude/skills/geo/.venv/`. See [Install](../../geo/README.md#install) for details.

Restart Claude Code after installing so it loads the new skills and agents.

### 2. Set your own packages and prices

The packages, euro prices, and ROI projections come from the upstream template. Edit them in `~/.claude/skills/geo-proposal/SKILL.md` (and in this repo's copy, so updates keep them) before sending a proposal.

### 3. Add a line to your AGENTS.md (optional)

If your project has an AGENTS.md or CLAUDE.md, add this line so your agent follows the rule even before the skill loads:

```markdown
- Write GEO proposals with the geo-proposal skill using our own packages and prices, and review every projection before sending.
```

### 4. Test it

1. Run `/geo prospect audit example.com` for a test prospect, then `/geo proposal example.com`.
2. Open the proposal in `~/.geo-prospects/proposals/` and check the package and prices are yours.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo proposal acme.com"* | A full proposal for that prospect |
| *"Write a proposal for acme.com using the Standard package"* | A proposal with that package recommended |

Tips for better results:

- Treat the ROI projection as a sales estimate, and say so in the proposal. It isn't a forecast from the client's data.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| No audit found for the domain | Run `/geo prospect audit <domain>` or `/geo audit <url>` first, or pass the audit file's path. |
