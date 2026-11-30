# GEO Update | Update the Installed GEO Toolkit from This Repo, with Claude Code

**Skill folder:** [`geo/skills/geo-update/`](../../geo/skills/geo-update/)

`/geo update` updates an installed GEO toolkit to the latest version in this repo. It downloads the latest copy, shows what's new, changed, or removed, then copies the new files over the installed skills, agents, scripts, and templates, and updates the Python packages if the requirements changed.

---

## What it's used for

- **Staying current.** New checks and fixes without reinstalling.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo update` |
| **You provide** | Nothing |
| **You get** | An updated toolkit, and a summary of what changed |
| **Tools it uses** | Bash, file reading and writing, and Git |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Check the install

Confirms the toolkit is installed at `~/.claude/skills/geo/`.

### Step 2: Download the latest

Clones this repo to a temporary folder and uses its `geo/` folder.

### Step 3: Show the changes

Compares installed and new files: new, changed, and removed.

### Step 4: Apply

Copies the new files over the installed ones. Files removed upstream are listed but not deleted.

### Step 5: Update packages and clean up

Reinstalls the Python requirements if they changed, deletes the temporary folder, and reports what changed.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-update/SKILL.md` | The update steps |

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
- Update the GEO toolkit with `/geo update`, and re-apply any local edits (such as proposal prices) afterward.
```

### 3. Test it

1. Send `/geo update`.
2. Check the summary of changes, then restart Claude Code.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo update"* | The latest toolkit, with a list of changes |

Tips for better results:

- The update overwrites installed files. Keep your own edits (such as proposal prices) in a copy of this repo too, or re-apply them after updating.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| The clone fails | No network access to GitHub, or Git isn't installed. Nothing is changed when the clone fails. |
