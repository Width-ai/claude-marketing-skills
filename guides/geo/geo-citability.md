# GEO Citability | Score How Likely AI Search Is to Quote Your Content, with Claude Code

**Skill folder:** [`geo/skills/geo-citability/`](../../geo/skills/geo-citability/)

`/geo citability https://example.com/page` scores every content block on a page for how likely an AI system is to lift it into an answer and cite it. You get a 0 to 100 score per passage, the page's most quotable passages, and rewrites for the weakest ones.

AI answers quote passages that stand on their own: they answer a question in their first sentence or two, carry specific facts, and don't depend on the paragraph before them.

---

## What it's used for

- **Rewriting key pages for AI answers.** Find the passages AI is least likely to quote, and fix them.
- **Checking new content before it's published.** Score a draft page for how quotable it is.
- **Explaining citability to a client.** A per-passage table makes the idea concrete.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code, after installing the GEO toolkit |
| **Use it by** | `/geo citability <url>` |
| **You provide** | A page URL |
| **You get** | `GEO-CITABILITY-SCORE.md`: scores per section, the top citation-ready passages, the weakest blocks with rewrites, and the share of the page that's citation-ready |
| **Tools it uses** | Web fetch, Bash (for `citability_scorer.py`), and file writing |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

### Step 1: Fetch the page

Reads the page and splits it into content blocks under their headings.

### Step 2: Score each passage

Rates each block on five things: how well it answers a question (30%), whether it makes sense on its own (25%), structure and readability (20%), specific facts and numbers (15%), and original information (10%).

### Step 3: Write the report

Ranks the passages, lists the most citable ones, and rewrites the weakest. The skill treats passages of about 134 to 167 words that answer a question up front as the most quotable.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-citability/SKILL.md` | The scoring rubric and report format |
| `scripts/citability_scorer.py` | The passage scoring engine |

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
- Score pages for AI citation readiness with the geo-citability skill before rewriting them for AI search.
```

### 3. Test it

1. Start Claude Code in an empty folder and send `/geo citability https://example.com/blog/post` with a long article.
2. Open `GEO-CITABILITY-SCORE.md` and check that each section has a score and the weakest have rewrites.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo citability https://example.com/guide"* | Passage scores and rewrites for that page |
| *"Which parts of this page would ChatGPT quote?"* | The top citation-ready passages |

Tips for better results:

- Run it on pages that already rank or get traffic; they're the ones AI answers most often draw from.
- Keep the facts in a rewrite true. The rewrites restructure your content; check any number they add.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| A page scores low but reads well | Long passages that build up to the point score lower than ones that answer first. Move the answer to the first sentence. |
| The page comes back empty | The content loads with JavaScript. AI crawlers don't run JavaScript either; see geo-technical. |
