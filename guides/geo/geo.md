![GEO skills](images/geo-skills-banner.png)

# Our Generative Engine Optimization Framework | Optimize a Website for AI Search with One /geo Command in Claude Code

**Skill folder:** [`geo/geo/`](../../geo/geo/)

People now ask ChatGPT, Claude, Perplexity, Gemini, and Google AI Overviews the questions they used to type into a search box. When those tools answer, they quote and link a handful of sources. Generative engine optimization (GEO) is the work of becoming one of those sources.

This claude framework turns that work into one command. Type *"/geo audit https://example.com"* in Claude Code or Claude Cowork and you get a scored report on how easily AI search can find, read, trust, and cite the site, plus a prioritized plan to fix what's holding it back. Behind that one command sit 15 specialist skills, 5 agents that work at the same time, and a set of Python tools that do the measuring. The `/geo` skill on this page is the front door to all of it.

To automate the content side of GEO, read our free [Automated Content Generation Ebook](https://www.width.ai/automated-content-generation-ebook). It explains how an AI system that writes long-form content built to rank works, and how to plug it into the marketing tools you already use.

We used this skill framework to go from 0 to 209 AI citations in 90 days.

<p align="center">
  <img src="images/ai-citations-209.png" alt="AI responses report showing 209 AI citations across all platforms" width="430">
</p>

### Built by www.width.ai
---

## What it's used for

- **See where you stand in AI search.** One audit scores the site from 0 to 100 across the six things that decide whether AI tools cite you, and ranks the fixes by impact.
- **Check what Google's AI Overviews actually say.** Search the questions each page should answer, see whether the AI Overview cites you or someone else, and get a list of what each page is missing. Add `--rankings` or `--sources` to also compare each page with the pages that rank in Google's top 3, or with the pages the AI Overviews link to.
- **Fix one problem at a time.** Run a single check (AI crawler access, citability, llms.txt, schema, technical SEO, content quality, brand mentions, or platform readiness) when you already know where to look.
- **Ship the fixes, not just the findings.** The toolkit writes a ready-to-deploy llms.txt, paste-in JSON-LD structured data, a recommended robots.txt, and rewrites for passages AI tools skip over.
- **Run GEO as a service.** Agencies get client reports and PDFs, a prospect pipeline, proposals with packages and pricing, and monthly progress reports that show score changes over time.

Who it's for: business owners and in-house marketers who want to show up in AI answers, SEO teams adding GEO to their work, and agencies selling GEO to clients.

## At a glance - our Generative Engine Optimization Platform

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **What's included** | 1 orchestrator, 17 sub-skills, 5 audit agents, 8 Python tools, a CRM web app, schema templates, and PDF report templates |
| **Works in** | Claude Code, after installing the GEO toolkit. The optional AI Overview check also needs Claude Code connected to Chrome, and its `--rankings` and `--sources` options a Pumice.ai API key |
| **Use it by** | Typing `/geo <command> <url>`, such as `/geo audit https://example.com`, or asking about a site's AI search visibility |
| **You provide** | A URL (or a domain, for the agency commands) |
| **You get** | A Markdown report for the command you ran, plus deploy-ready files where a fix calls for them |
| **Tools it uses** | Web fetch, Bash (for the toolkit's Python scripts), file writing, and agents for full audits |
| **Version** | From geo-seo-claude, commit 989cae0 |

---

## How it works

The framework has three layers. You only ever talk to the top one.

```mermaid
flowchart TD
    A["You: /geo command + URL"] --> B["/geo orchestrator<br/>reads the command,<br/>detects business type"]
    B -- "audit" --> C["5 agents in parallel"]
    C --> C1["AI visibility"]
    C --> C2["Platforms"]
    C --> C3["Technical"]
    C --> C4["Content"]
    C --> C5["Schema"]
    C1 & C2 & C3 & C4 & C5 --> D["GEO Score 0 to 100<br/>and action plan"]
    B -- "single check" --> E["One sub-skill"]
    E --> F["Focused report<br/>and fix files"]
    D --> G["Agency layer: report, PDF,<br/>proposal, monthly compare"]
    D -.->|"optional: --overviews"| H["AI Overview check in Chrome:<br/>5 Google searches per page"]
    H --> G
```

### Layer 1: The orchestrator

The `/geo` skill reads your command and routes it. Before it does any analysis, it reads the homepage and works out what kind of business the site is: SaaS, local business, ecommerce, publisher, agency, or other. That choice shapes every recommendation. A local business is pointed at LocalBusiness schema and its Google Business Profile, a SaaS company at SoftwareApplication schema and comparison pages, a store at Product schema and reviews.

### Layer 2: Five agents that audit at the same time

For a full audit, the orchestrator reads the sitemap, picks up to 50 key pages, and launches 5 specialist agents at once. Each owns one slice of the audit and returns a scored section.

| Agent | What it looks at |
|---|---|
| [AI visibility](agents/geo-ai-visibility.md) | Whether AI tools can reach the site, quote its passages, read its llms.txt, and find the brand on sites they trust |
| [Platform analysis](agents/geo-platform-analysis.md) | Readiness for Google AI Overviews, ChatGPT, Perplexity, Gemini, and Bing Copilot, one by one |
| [Technical](agents/geo-technical.md) | Rendering, crawlability, indexability, speed risks, mobile, and security |
| [Content](agents/geo-content.md) | E-E-A-T (experience, expertise, authoritativeness, trust), depth, readability, and freshness |
| [Schema](agents/geo-schema.md) | Structured data that's present, broken, or missing, with code to fix it |

The orchestrator then combines the five sections into one GEO Score:

| Category | Weight |
|---|---|
| AI citability and visibility | 25% |
| Brand authority signals | 20% |
| Content quality and E-E-A-T | 20% |
| Technical foundations | 15% |
| Structured data | 10% |
| Platform optimization | 10% |

Add `--overviews` to the audit command (`/geo audit https://example.com --overviews`) and it then measures real results. With Claude Code connected to Chrome, it runs [geo-ai-overviews](geo-ai-overviews.md) on the same pages: 5 Google searches per page, with each AI Overview compared to its page. Use `--rankings` instead to also compare each page with Google's top 3 results for those searches, or `--sources` to compare it with the pages the AI Overviews link to, both through Pumice.ai. Those results are measured rather than judged, so they get their own section of the report and don't change the score.

### Layer 3: Seventeen sub-skills

The sub-skills are the specialists. The agents call them during an audit, and you can call any of them on its own.

**Audit and score**

| Command | Skill | What you get |
|---|---|---|
| `/geo audit` | [geo-audit](geo-audit.md) | The full scored audit, findings by severity, quick wins, and an action plan |
| `/geo quick` | (orchestrator) | A short visibility snapshot in the chat, to decide whether a full audit is worth it |
| `/geo page` | (orchestrator) | A deep look at one page |

**Get cited by AI**

| Command | Skill | What you get |
|---|---|---|
| `/geo citability` | [geo-citability](geo-citability.md) | A score for how quotable each passage is, with rewrites for the weakest |
| `/geo crawlers` | [geo-crawlers](geo-crawlers.md) | A map of which AI crawlers can reach the site, and a recommended robots.txt |
| `/geo llmstxt` | [geo-llmstxt](geo-llmstxt.md) | A check of your llms.txt, or a new one ready to deploy |
| `/geo brands` | [geo-brand-mentions](geo-brand-mentions.md) | Your presence on YouTube, Reddit, Wikipedia, LinkedIn, and other sources AI tools lean on |
| `/geo platforms` | [geo-platform-optimizer](geo-platform-optimizer.md) | A readiness score and fixes for each AI search platform |
| `/geo gaps` | [geo-query-gaps](geo-query-gaps.md) | The searches you get Google impressions for but have no page about, from 12 months of Search Console data, with the pages and sections to write |
| `/geo overviews` | [geo-ai-overviews](geo-ai-overviews.md) | The real Google AI Overviews for 5 queries per page, the sites they cite, and what each page is missing. With `--rankings` or `--sources`, also what the pages ranking in Google's top 3, or the pages the AI Overviews link to, have that yours don't |

**Strengthen the foundations**

| Command | Skill | What you get |
|---|---|---|
| `/geo schema` | [geo-schema](geo-schema.md) | A structured data report and ready-to-paste JSON-LD |
| `/geo technical` | [geo-technical](geo-technical.md) | A technical SEO audit with AI-specific checks such as server-side rendering |
| `/geo content` | [geo-content](geo-content.md) | An E-E-A-T and content quality review |

**Deliver to clients**

| Command | Skill | What you get |
|---|---|---|
| `/geo report` | [geo-report](geo-report.md) | One client-ready report written for business owners |
| `/geo report-pdf` | [geo-report-pdf](geo-report-pdf.md) | A styled PDF with a cover page, score badge, and color-coded findings |
| `/geo prospect` | [geo-prospect](geo-prospect.md) | A small CRM that tracks prospects from lead to won or lost |
| `/geo proposal` | [geo-proposal](geo-proposal.md) | A service proposal built from the audit, with three packages, pricing, and a timeline |
| `/geo compare` | [geo-compare](geo-compare.md) | A monthly progress report comparing two audits of the same site |

**Keep it current**

| Command | Skill | What you get |
|---|---|---|
| `/geo update` | [geo-update](geo-update.md) | The latest version of the toolkit installed |

### Under the hood

The skills don't guess at measurements. They run the toolkit's own tools and read the results.

| Tool | What it does |
|---|---|
| Page fetcher | Loads pages the way a crawler sees them, including a check for content that only appears after JavaScript runs |
| Citability scorer | Scores each passage on a page for how likely an AI tool is to quote it |
| Brand scanner | Looks for the brand across the platforms AI models cite most |
| llms.txt generator | Builds an llms.txt file from a crawl of the site |
| AI Overview tracker | Keeps a long AI Overview run resumable and computes its numbers: how often Google shows an AI Overview, how often it cites you, and who it cites instead |
| Pumice.ai research | With `--rankings`: gets Google's results for each search from Pumice.ai Universal Search and reads the top 3 pages with the Pumice.ai Smart Scraper. With `--sources`: reads the pages the AI Overviews link to |
| CRM dashboard and web app | Shows the agency pipeline in the terminal or in a browser at `localhost:5050` |
| Schema templates | JSON-LD starting points for each business type |
| Report templates | The HTML and CSS that control how the PDF looks; edit them to match your brand |
| White-label settings | One config file for an agency's name, contact details, and colors, ready to feed into your own report generator |

It also crawls politely: at most 50 pages per audit, one request per second, no more than 5 at once, and robots.txt always respected. AI Overview searches run one at a time in your own Chrome, 10 to 20 seconds apart.

### Where your files go

Audit reports and fix files land in the folder you start Claude Code from, so one folder per client keeps things tidy. The agency data (prospects, saved audits, proposals, and monthly reports) lives in `~/.geo-prospects/` so it carries across projects.

---

## Setup

Plan on about 5 minutes.

### 1. Install the GEO toolkit

The toolkit installs as one piece into Claude Code. On macOS or Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/Width-ai/claude-marketing-skills/main/geo/install.sh | bash
```

Or from a clone of this repo: `cd claude-marketing-skills/geo` and run `./install.sh`. On Windows, use `install-win.sh` from Git Bash. The installer needs Python 3.10 or later and Git, and sets up its own Python environment in `~/.claude/skills/geo/.venv/`, so your system Python isn't touched. PDF reports also need pandoc and Google Chrome. See [Install](../../geo/README.md#install) for details.

Restart Claude Code after installing so it loads the new skills and agents.

To run the audit commands in Claude on the web or desktop instead, use the [Claude app version](geo-app.md). It's one skill you upload, and it reads sites through a browser.

### 2. Get Pumice.ai access (optional)

Only the `--rankings` and `--sources` options of the AI Overview check need this. They read pages through Pumice.ai, which needs an API key. To get access, email [matt@width.ai](mailto:matt@width.ai). Once you have the key, add `export PUMICE_API_KEY=your-key` to your shell profile (such as `~/.zshrc`), open a new terminal, and start Claude Code again. Everything else in the toolkit works without it.

### 3. Add a line to your AGENTS.md (optional)

If your project has an AGENTS.md or CLAUDE.md, add this line so your agent follows the rule even before the skill loads:

```markdown
- Use the GEO toolkit's `/geo` commands for AI search visibility work, and keep its crawl limits: 50 pages per audit, one request per second, robots.txt respected.
```

### 4. Test it

1. Start Claude Code in an empty folder and send: `/geo quick https://example.com` with a site you know.
2. Claude fetches the homepage and shows a short visibility snapshot in the chat. Allow a minute.
3. Then run `/geo audit` on the same site and check that `GEO-AUDIT-REPORT.md` appears in the folder, with a GEO Score and an action plan.

---

## Using it

### A typical first month

1. **Take a quick look.** *"/geo quick https://example.com"* tells you in a minute whether there's a real problem.
2. **Run the full audit.** *"/geo audit https://example.com"* gives you the GEO Score and the ranked action plan.
3. **Fix the biggest gaps.** Run the single checks the audit flagged, such as *"/geo crawlers https://example.com"* or *"/geo schema https://example.com"*, and deploy the files they write.
4. **Measure again.** A month later, run the audit again and *"/geo compare example.com"* to see what moved.

### For agencies

1. Add a lead with *"/geo prospect new example.com"*, then *"/geo prospect audit example.com"* to save a quick audit to their record.
2. Run the full audit, then *"/geo proposal example.com"* to turn it into a priced proposal.
3. Once they sign, mark the deal with `/geo prospect won` and deliver *"/geo report https://example.com"* and *"/geo report-pdf"*.
4. Each month, run the audit again and send the *"/geo compare example.com"* progress report.

Tips for better results:

- Run Claude Code from one folder per client or site, because every report lands in the current folder.
- If the business type is obvious to you, say it up front (*"this is a local plumbing business"*). It changes which fixes come first.
- Start with `/geo quick` before committing to a full audit on a large site.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| A script fails with "Required packages not installed" | The toolkit's Python environment is missing or broken. Run the installer again; it rebuilds `~/.claude/skills/geo/.venv/`. |
| A full audit takes a long time | It fetches up to 50 pages with a pause between requests and runs 5 agents. With `--overviews`, it then searches up to 250 queries for the AI Overview check, which can take a couple of hours. Use `/geo quick` or a single command for a faster answer. |
| The AI Overview section says the check didn't run | Claude Code isn't connected to Chrome. Restart it with `claude --chrome` or run `/chrome`, then run `/geo overviews <url>`. |
| The business type is wrong | Tell Claude the right type before the audit, such as "this is a local business"; recommendations depend on it. |
| `/geo report-pdf` fails | pandoc or Google Chrome isn't installed. Install both, then run it again. |
