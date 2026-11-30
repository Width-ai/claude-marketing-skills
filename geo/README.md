# GEO Skills

Skills, agents, and Python scripts for generative engine optimization (GEO): making a website easy for AI search (ChatGPT, Claude, Perplexity, Gemini, and Google AI Overviews) to find, read, and cite, on top of solid SEO foundations.

**Belongs here:** skills about visibility in AI search and AI answers: citability, AI crawler access, llms.txt, brand mentions on the sites AI models cite, and structured data. Classic search research and Search Console work go in [seo](../seo/).

This area works differently from the others. It's one connected toolkit, installed together by its own installer, with an orchestrator skill (`/geo`) that routes commands to 15 sub-skills and runs 5 agents in parallel for a full audit. It follows the layout of [geo-seo-claude](https://github.com/zubair-trabzada/geo-seo-claude) by Zubair Trabzada, used under the MIT License (see [LICENSE](LICENSE)).

## Skills

| Skill | What it does | Guide |
|---|---|---|
| [geo](geo/) | The `/geo` orchestrator: routes every command, detects the business type, and runs the full audit with 5 parallel agents. | [Guide](../guides/geo/geo.md) |
| [geo-audit](skills/geo-audit/) | Full GEO and SEO audit that combines the 5 agents' findings into a GEO Score from 0 to 100 and a prioritized action plan. | [Guide](../guides/geo/geo-audit.md) |
| [geo-citability](skills/geo-citability/) | Scores how likely AI systems are to quote each passage on a page, with rewrite suggestions for the weakest blocks. | [Guide](../guides/geo/geo-citability.md) |
| [geo-crawlers](skills/geo-crawlers/) | Maps which AI crawlers can reach the site through robots.txt, meta tags, and headers, and recommends a robots.txt. | [Guide](../guides/geo/geo-crawlers.md) |
| [geo-llmstxt](skills/geo-llmstxt/) | Checks an existing llms.txt file, or writes a new one from a crawl of the site. | [Guide](../guides/geo/geo-llmstxt.md) |
| [geo-brand-mentions](skills/geo-brand-mentions/) | Scans the brand's presence on YouTube, Reddit, Wikipedia, LinkedIn, and other sites AI models rely on, and scores brand authority. | [Guide](../guides/geo/geo-brand-mentions.md) |
| [geo-platform-optimizer](skills/geo-platform-optimizer/) | Scores readiness for Google AI Overviews, ChatGPT, Perplexity, Gemini, and Bing Copilot one by one. | [Guide](../guides/geo/geo-platform-optimizer.md) |
| [geo-schema](skills/geo-schema/) | Finds, checks, and writes Schema.org structured data (JSON-LD), with ready-to-paste code. | [Guide](../guides/geo/geo-schema.md) |
| [geo-technical](skills/geo-technical/) | Technical SEO audit with AI-specific checks such as server-side rendering and AI crawler access. | [Guide](../guides/geo/geo-technical.md) |
| [geo-content](skills/geo-content/) | Rates content quality on E-E-A-T (experience, expertise, authoritativeness, trust), depth, readability, and freshness. | [Guide](../guides/geo/geo-content.md) |
| [geo-report](skills/geo-report/) | Turns the audit files into one client-ready report written for business owners. | [Guide](../guides/geo/geo-report.md) |
| [geo-report-pdf](skills/geo-report-pdf/) | Converts the audit report into a styled PDF with pandoc and Chrome. | [Guide](../guides/geo/geo-report-pdf.md) |
| [geo-prospect](skills/geo-prospect/) | A small CRM for GEO agency prospects, from lead to won or lost, with audit history and notes. | [Guide](../guides/geo/geo-prospect.md) |
| [geo-proposal](skills/geo-proposal/) | Writes a GEO service proposal from an audit, with three packages, pricing, and a timeline. | [Guide](../guides/geo/geo-proposal.md) |
| [geo-compare](skills/geo-compare/) | Compares two audits of the same site and writes a monthly progress report. | [Guide](../guides/geo/geo-compare.md) |
| [geo-update](skills/geo-update/) | Updates an installed copy of the toolkit from this repo. | [Guide](../guides/geo/geo-update.md) |

## Agents

The orchestrator launches these 5 agents at the same time during `/geo audit`. Each writes one section of the audit and a score for it.

| Agent | What it does | Guide |
|---|---|---|
| [geo-ai-visibility](agents/geo-ai-visibility.md) | Citability, AI crawler access, llms.txt, and brand mentions. | [Guide](../guides/geo/agents/geo-ai-visibility.md) |
| [geo-platform-analysis](agents/geo-platform-analysis.md) | Readiness for each AI search platform. | [Guide](../guides/geo/agents/geo-platform-analysis.md) |
| [geo-technical](agents/geo-technical.md) | Technical SEO, rendering, Core Web Vitals risk, and security. | [Guide](../guides/geo/agents/geo-technical.md) |
| [geo-content](agents/geo-content.md) | E-E-A-T, readability, AI-written content signals, and topical authority. | [Guide](../guides/geo/agents/geo-content.md) |
| [geo-schema](agents/geo-schema.md) | Structured data detection, validation, and generation. | [Guide](../guides/geo/agents/geo-schema.md) |

## Install

The toolkit runs in Claude Code. It installs into `~/.claude/` with its own Python environment, so your system Python isn't touched.

### One command (macOS and Linux)

```bash
curl -fsSL https://raw.githubusercontent.com/Width-ai/claude-marketing-skills/main/geo/install.sh | bash
```

### From a clone

```bash
git clone https://github.com/Width-ai/claude-marketing-skills.git
cd claude-marketing-skills/geo
./install.sh
```

### Windows (Git Bash)

Use Git Bash from [Git for Windows](https://git-scm.com/downloads), not PowerShell or Command Prompt.

```bash
curl -fsSL https://raw.githubusercontent.com/Width-ai/claude-marketing-skills/main/geo/install-win.sh | bash
```

Or from a clone: `cd claude-marketing-skills/geo` and run `./install-win.sh`.

### Requirements

- Python 3.10 or later (on Debian and Ubuntu, also `python3-venv`)
- Claude Code
- Git
- Optional: [uv](https://docs.astral.sh/uv/), which makes the install faster
- Optional: Playwright, for screenshots and rendering checks
- For PDF reports: pandoc and Google Chrome

The installer copies `geo/` to `~/.claude/skills/geo/`, each sub-skill to `~/.claude/skills/<name>/`, the agents to `~/.claude/agents/`, and the scripts, schema templates, and report templates into `~/.claude/skills/geo/`. It creates a virtual environment at `~/.claude/skills/geo/.venv/`, installs `requirements.txt` into it, and points the scripts at it.

### Uninstall

```bash
./uninstall.sh
```

Or by hand: `rm -rf ~/.claude/skills/geo ~/.claude/skills/geo-* ~/.claude/agents/geo-*.md`. Prospect data in `~/.geo-prospects/` stays; delete it yourself if you don't need it.

## Commands

Run these in Claude Code:

| Command | What it does |
|---|---|
| `/geo audit <url>` | Full GEO and SEO audit with parallel agents |
| `/geo quick <url>` | Quick GEO visibility snapshot, shown in the chat |
| `/geo page <url>` | Deep analysis of one page |
| `/geo citability <url>` | Score content for AI citation readiness |
| `/geo crawlers <url>` | Check AI crawler access |
| `/geo llmstxt <url>` | Check or write llms.txt |
| `/geo brands <url>` | Scan brand mentions on AI-cited platforms |
| `/geo platforms <url>` | Platform-by-platform optimization |
| `/geo schema <url>` | Structured data check and generation |
| `/geo technical <url>` | Technical SEO audit |
| `/geo content <url>` | Content quality and E-E-A-T assessment |
| `/geo report <url>` | Client-ready GEO report |
| `/geo report-pdf` | PDF version of the audit report |
| `/geo prospect <command>` | Manage prospects in the CRM |
| `/geo proposal <domain>` | Write a proposal from an audit |
| `/geo compare <domain>` | Monthly progress report |
| `/geo update` | Update the installed toolkit |

## How a full audit works

1. **Discovery:** fetches the homepage, detects the business type (SaaS, local, ecommerce, publisher, agency, or other), and reads the sitemap.
2. **Parallel analysis:** launches the 5 agents at once: AI visibility, platform analysis, technical, content, and schema.
3. **Synthesis:** combines their scores into a GEO Score from 0 to 100.
4. **Report:** writes `GEO-AUDIT-REPORT.md` with the score, findings by severity, quick wins, and an action plan.

| Category | Weight |
|---|---|
| AI citability and visibility | 25% |
| Brand authority signals | 20% |
| Content quality and E-E-A-T | 20% |
| Technical foundations | 15% |
| Structured data | 10% |
| Platform optimization | 10% |

The full method is in [docs/scoring-methodology.md](docs/scoring-methodology.md).

## How the folder is organized

```
geo/
├── geo/SKILL.md          The /geo orchestrator
├── skills/               15 sub-skills, one SKILL.md each
├── agents/               5 agents for the full audit
├── scripts/              Python scripts (page fetching, citability scoring, brand scanning,
│                         llms.txt, CRM dashboard) and a Flask CRM web app
├── schema/               JSON-LD templates by business type
├── templates/            HTML and CSS for the PDF report
├── white-label/          Agency branding settings
├── docs/                 Architecture, commands, scoring, FAQ, and getting started
├── examples/             A sample audit, quick audit, proposal, PDF report, and CRM data
├── tests/                Script tests (run with pytest)
├── install.sh            Installer (macOS and Linux)
├── install-win.sh        Installer (Windows, Git Bash)
├── uninstall.sh          Uninstaller
└── requirements.txt      Python dependencies
```

Audits write their files to the folder you run Claude Code from. The CRM, proposal, and comparison skills keep their data in `~/.geo-prospects/`.
