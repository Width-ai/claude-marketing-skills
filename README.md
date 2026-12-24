# Our Claude Marketing Skills | Get real value out of your claude subscription

Claude skills for the marketing work businesses do every week.

Each skill is a folder of instructions and reference files that Claude loads when a request calls for it, so you get the same process and the same quality checks every time instead of re-explaining the job in every chat.

Every skill comes with a guide that explains what it does, how it works, how to install it, how to use it, and how to fix common problems.

Built by [Width.ai](https://width.ai). Also see our [n8n workflow templates](https://github.com/Width-ai/n8n-workflows).

## Marketing areas

| Area | What's in it |
|---|---|
| [Google Ads](google-ads/) | Building, managing, and optimizing Google Ads accounts: campaign builds, ad copy, search terms, AI Max and Performance Max, recommendations, safe changes, change history |
| [SEO](seo/) | Search engine optimization research and reporting: People also ask questions and related searches, Search Console recommendations briefs, and long-tail updates for existing blog posts |
| [GEO](geo/) | Generative engine optimization: a Claude Code toolkit of skills, agents, and scripts for visibility in AI search, covering citability, AI crawler access, llms.txt, brand mentions, structured data, audits, and client reports |
| [Analytics](analytics/) | Website analytics reporting from PostHog: landing page performance, and single-page reports with recommendations |
| [Social](social/) | Organic social media: LinkedIn posts written from your blog posts, checked, and scheduled |

More areas will be added as their first skills are ready.

## Skills

### Google Ads

- **[google-ads-account-context](google-ads/google-ads-account-context/)**: Builds the account context file the other Google Ads skills read first, covering approved offers and proof points, target and break-even CPA or ROAS, what each conversion action really measures, protected terms that negatives must never block, and what Claude may change without approval. Prefills from a connector and your website, then interviews for the rest. ([Guide](guides/google-ads/google-ads-account-context.md))
- **[google-ads-data-pull](google-ads/google-ads-data-pull/)**: Pulls Google Ads data through a connector that runs GAQL or through CSV exports, cleans it into standard tables, and computes every metric and period-over-period comparison in code, with the search terms report's hidden-traffic share and small-sample limits stated up front. ([Guide](guides/google-ads/google-ads-data-pull.md))
- **[google-ads-campaign-builder](google-ads/google-ads-campaign-builder/)**: Turns a brief into a complete new Search campaign (themed ad groups, keywords, starting negatives, ads, sitelinks, callouts, and settings) from your context file, landing pages, and keyword research. It checks every claim, limit, and setting in code, and returns a build plan to approve plus Google Ads Editor import files that create the campaign paused, with no paid connector needed. ([Guide](guides/google-ads/google-ads-campaign-builder.md))
- **[google-ads-rsa-asset-writer](google-ads/google-ads-rsa-asset-writer/)**: Writes responsive search ad headlines and descriptions, sitelinks, callouts, and structured snippets from the approved offers and proof in your context file, the landing page, and your keywords. A script checks Google's character limits, editorial rules, and every claim in the copy, so nothing like "20% off" gets in unless you approved it. New ads go in paused. ([Guide](guides/google-ads/google-ads-rsa-asset-writer.md))
- **[google-ads-headline-optimizer](google-ads/google-ads-headline-optimizer/)**: Improves the headlines of a live responsive search ad from its real performance data and your competitors' ads. A script compares each headline's CTR and conversions with the rest of the ad, keeps the lines that work exactly as they are, and picks at most three to replace. New lines come from converting searches, gaps against competitor ads, and your approved claims, and you get a plan to test the change. ([Guide](guides/google-ads/google-ads-headline-optimizer.md))
- **[google-ads-search-terms-to-negatives](google-ads/google-ads-search-terms-to-negatives/)**: Reviews your search terms report (Search, AI Max, and Performance Max) with break-even statistics and word-pattern analysis, calling a search wasted only when its clicks prove it. Every proposed negative is checked against live keywords, converting searches, and protected terms, and you get a review table plus a batch of negatives and paused keywords ready to apply. ([Guide](guides/google-ads/google-ads-search-terms-to-negatives.md))
- **[google-ads-ai-max-pmax-review](google-ads/google-ads-ai-max-pmax-review/)**: Reviews AI Max and Performance Max campaigns from the advertiser's side: where spend went by channel, how much search traffic is brand, competitor, irrelevant, or a repeat of your exact keywords, whether brand exclusions are set, which landing pages Google picked and how they convert, and which placements are apps or junk sites. It respects Google's waiting periods and returns findings with evidence, a change set, and step-by-step fixes. ([Guide](guides/google-ads/google-ads-ai-max-pmax-review.md))
- **[google-ads-recommendations-triage](google-ads/google-ads-recommendations-triage/)**: Sorts every open Google Ads recommendation into accept, reject, or test, judged against the campaign's own numbers and your target and break-even CPA or ROAS, and flags the ones that mainly raise spend. You get a reason for each that names the numbers, a change set for accepted items, experiment plans for tests, and a check of whether auto-apply is on. ([Guide](guides/google-ads/google-ads-recommendations-triage.md))
- **[google-ads-apply-changes](google-ads/google-ads-apply-changes/)**: Checks proposed changes against the live account (misspelled campaign names, stale values, budget moves over your limits, negatives that would block converting searches, ad text over Google's limits), shows a before and after preview, gets approval, and applies the batch through a connector or as Google Ads Editor import files with rollback files. ([Guide](guides/google-ads/google-ads-apply-changes.md))
- **[google-ads-change-log](google-ads/google-ads-change-log/)**: Logs every change with its reason, evidence, and a review date set by Google's waiting periods, lists reviews that are due, and reconciles the log against the account's change history to catch changes made by other people, scripts, and auto-applied recommendations. ([Guide](guides/google-ads/google-ads-change-log.md))

### SEO

- **[seo-people-also-ask](seo/seo-people-also-ask/)**: Searches Google for a term in your own Chrome through Claude in Chrome and returns the "People also ask" questions and "People also search for" terms, in Google's order and wording. It opens a few questions first so Google loads more, and stops for you if Google shows a CAPTCHA. ([Guide](guides/seo/seo-people-also-ask.md))
- **[seo-search-console-brief](seo/seo-search-console-brief/)**: Pulls your Google Search Console data through a connector or the Performance report export and turns it into a ranked SEO recommendations brief. A script compares two periods to find page-one results that get fewer clicks than they should, searches close to the top, pages losing clicks with the likely cause, and pages competing for the same search, with every number tied to its dates. ([Guide](guides/seo/seo-search-console-brief.md))

- **[long-tail-blog-updates](seo/long-tail-blog-updates/)**: Pulls your Google Search Console queries through a Search Console or Ahrefs connector, your browser, or an export, and a script keeps the long searches (5 or more words) your blog posts get impressions for but few clicks. Each query is matched to the post Google shows and labeled (add a section, strengthen an answer, fix the title or snippet, wrong page, or new post idea), and you get a priority table plus ready-to-paste copy for the top 5 posts. ([Guide](guides/seo/long-tail-blog-updates.md))

### GEO

One connected toolkit for Claude Code, installed together with its own installer. See [geo/README.md](geo/README.md#install) to install it.

- **[geo](geo/geo/)**: The `/geo` orchestrator. Routes every GEO command, detects the business type, and runs a full audit by launching 5 agents in parallel and combining their scores into a GEO Score from 0 to 100. ([Guide](guides/geo/geo.md))
- **[geo-audit](geo/skills/geo-audit/)**: Runs a full GEO and SEO audit of a site and writes a report with the GEO Score, findings by severity, quick wins, and a 30-day action plan. ([Guide](guides/geo/geo-audit.md))
- **[geo-citability](geo/skills/geo-citability/)**: Scores each passage on a page for how likely AI systems are to quote it, and suggests rewrites for the weakest ones. ([Guide](guides/geo/geo-citability.md))
- **[geo-crawlers](geo/skills/geo-crawlers/)**: Checks which AI crawlers (GPTBot, ClaudeBot, PerplexityBot, and others) can reach the site through robots.txt, meta tags, and headers, and recommends a robots.txt. ([Guide](guides/geo/geo-crawlers.md))
- **[geo-llmstxt](geo/skills/geo-llmstxt/)**: Checks an existing llms.txt file against the standard, or writes a new one from a crawl of the site. ([Guide](guides/geo/geo-llmstxt.md))
- **[geo-brand-mentions](geo/skills/geo-brand-mentions/)**: Scans a brand's presence on YouTube, Reddit, Wikipedia, LinkedIn, and other sites AI models cite, and scores its brand authority. ([Guide](guides/geo/geo-brand-mentions.md))
- **[geo-platform-optimizer](geo/skills/geo-platform-optimizer/)**: Scores readiness for Google AI Overviews, ChatGPT, Perplexity, Gemini, and Bing Copilot one by one, with a fix list for each. ([Guide](guides/geo/geo-platform-optimizer.md))
- **[geo-schema](geo/skills/geo-schema/)**: Finds and checks Schema.org structured data, and writes ready-to-paste JSON-LD for what's missing. ([Guide](guides/geo/geo-schema.md))
- **[geo-technical](geo/skills/geo-technical/)**: Audits technical SEO with AI-specific checks, such as whether AI crawlers, which don't run JavaScript, can see the page content. ([Guide](guides/geo/geo-technical.md))
- **[geo-content](geo/skills/geo-content/)**: Rates content on E-E-A-T, depth, readability, freshness, and topical authority, with rewrite suggestions. ([Guide](guides/geo/geo-content.md))
- **[geo-ai-overviews](geo/skills/geo-ai-overviews/)**: Searches 5 queries per page in Google through Claude in Chrome, captures each AI Overview and the sites it cites, and lists what each page is missing compared with the AI Overview. Add `--rankings` to also compare each page with Google's top 3 results, or `--sources` to compare it with the pages the AI Overviews link to, both through Pumice.ai. Run it on its own with `/geo overviews`, or add `--overviews` to `/geo audit`. ([Guide](guides/geo/geo-ai-overviews.md))
- **[geo-query-gaps](geo/skills/geo-query-gaps/)**: Pulls 12 months of Google Search Console queries through a Search Console connector, Claude in Chrome, or an export file, groups them into topics, matches each topic with the site's pages from its sitemap, and returns the searches you get impressions for but have no page about, with the pages and sections to write for each. Run it with `/geo gaps`. ([Guide](guides/geo/geo-query-gaps.md))
- **[geo-report](geo/skills/geo-report/)**: Combines the audit files into one client-ready report written for business owners. ([Guide](guides/geo/geo-report.md))
- **[geo-report-pdf](geo/skills/geo-report-pdf/)**: Turns the audit report into a styled PDF with a cover page and color-coded scores, using pandoc and Chrome. ([Guide](guides/geo/geo-report-pdf.md))
- **[geo-prospect](geo/skills/geo-prospect/)**: Tracks GEO agency prospects from lead to won or lost, with audit history, notes, and a pipeline summary. ([Guide](guides/geo/geo-prospect.md))
- **[geo-proposal](geo/skills/geo-proposal/)**: Writes a GEO service proposal from an audit, with three packages, pricing, and a timeline. ([Guide](guides/geo/geo-proposal.md))
- **[geo-compare](geo/skills/geo-compare/)**: Compares two audits of the same site and writes a monthly progress report for the client. ([Guide](guides/geo/geo-compare.md))
- **[geo-update](geo/skills/geo-update/)**: Updates an installed copy of the GEO toolkit from this repo, showing what changed first. ([Guide](guides/geo/geo-update.md))
- **[geo for the Claude app](geo/app/geo/)**: The `/geo` audit commands as one skill for Claude on the web and desktop. Reads sites through Claude in Chrome or the desktop app's built-in browser, and puts the audit in a Claude doc. ([Guide](guides/geo/geo-app.md))

Agents that run in parallel during a full audit:

- **[geo-ai-visibility](geo/agents/geo-ai-visibility.md)**: Citability, AI crawler access, llms.txt, and brand mentions. ([Guide](guides/geo/agents/geo-ai-visibility.md))
- **[geo-platform-analysis](geo/agents/geo-platform-analysis.md)**: Readiness for each AI search platform. ([Guide](guides/geo/agents/geo-platform-analysis.md))
- **[geo-technical](geo/agents/geo-technical.md)**: Technical SEO, rendering, Core Web Vitals risk, and security. ([Guide](guides/geo/agents/geo-technical.md))
- **[geo-content](geo/agents/geo-content.md)**: E-E-A-T, readability, AI-written content signals, and topical authority. ([Guide](guides/geo/agents/geo-content.md))
- **[geo-schema](geo/agents/geo-schema.md)**: Structured data detection, validation, and generation. ([Guide](guides/geo/agents/geo-schema.md))

### Analytics

- **[posthog-landing-page-report](analytics/posthog-landing-page-report/)**: Pulls landing page data from PostHog through its connector or SQL editor exports and builds a landing page report: sessions, bounce rate, time per session, channels, scroll depth, and conversions per landing page against the period before. A script computes every number and lists only the changes beyond normal variation, plus pages converting clearly above or below the rest and signs of broken conversion tracking. ([Guide](guides/analytics/posthog-landing-page-report.md))
- **[posthog-page-optimization](analytics/posthog-page-optimization/)**: Pulls PostHog data for one page through its connector or SQL editor exports: visits that start on it against the site's other landing pages, channels, devices, time on page, scroll depth, how far readers get section by section, clicks, rage and dead clicks, form starts against submissions, next pages, and Core Web Vitals. A script computes every number and the signals to act on, then Claude reads the page and writes ranked changes to the page, each with a draft, its evidence, a metric to watch, and whether to A/B test it. With `--competitors` and a target keyword, it also reads the top Google results for that keyword and compares how they're built with the page. ([Guide](guides/analytics/posthog-page-optimization.md))

### Social

- **[linkedin-post-from-blog](social/linkedin-post-from-blog/)**: Reads a blog post from a URL, pasted text, or a file and writes three LinkedIn drafts from different angles, using only facts from the post, with the link in the first comment. A script checks the length, what shows before "see more", and every number against the post, and after you pick a draft and approve the time, it schedules the post through a connected scheduler (Ahrefs, Buffer, Typefully, or Ordinal) or LinkedIn's own scheduler in your browser. ([Guide](guides/social/linkedin-post-from-blog.md))

## How the repo is organized

```
claude-marketing-skills/
├── <area>/                     one folder per marketing area
│   ├── README.md               what the area covers, and its skills
│   └── <skill-name>/           one folder per skill, ready to install as-is
│       ├── SKILL.md            the instructions Claude follows
│       └── references/         detail Claude reads only when a step needs it
├── guides/
│   └── <area>/
│       └── <skill-name>.md     the guide for that skill
├── templates/                  starting points for new skills and guides
└── scripts/validate.py         checks names, metadata, guides, and the indexes
```

Skill folders hold only what Claude needs, so you can install one exactly as it is. Guides live in `guides/` for people to read.

## Installing a skill

### Claude (web and desktop apps)

1. Download this repo (**Code → Download ZIP**) and unzip it.
2. Zip the skill's folder on its own, for example `seo/<skill-name>`. On a Mac, right-click the folder and choose **Compress**. The zip must contain the folder, and the folder name must match the skill name.
3. In Claude, go to **Customize → Skills**, click **+**, then **Create skill → Upload a skill**, and upload the zip.
4. Make sure code execution is on: **Settings → Capabilities** on Free, Pro, and Max plans, or **Organization settings → Skills** on Team and Enterprise plans.

Skills you upload are private to your account until you share them. Skills turned on in your Claude settings also load in Claude Code when you sign in with the same account.

### Claude Code

Copy the skill folder into `~/.claude/skills/` to use it in every project, or into `.claude/skills/` inside a project to share it with everyone who works on that project:

```bash
git clone https://github.com/Width-ai/claude-marketing-skills.git
cp -R claude-marketing-skills/<area>/<skill-name> ~/.claude/skills/
```

### Skills CLI (Claude Code, Codex, Cursor, and other agents)

```bash
# See every skill in the repo
npx skills add Width-ai/claude-marketing-skills --list

# Install one skill for all your projects
npx skills add Width-ai/claude-marketing-skills --skill <skill-name> --global
```

Leave off `--global` to install into the current project only.

### The GEO toolkit

The skills in [geo/](geo/) are one toolkit that runs in Claude Code. Install them together with the toolkit's installer, as described in [geo/README.md](geo/README.md#install), rather than one by one. To run the audit commands in the Claude app instead, upload the single skill in [geo/app/geo/](geo/app/geo/), as its [guide](guides/geo/geo-app.md) describes.

### Claude API

Upload the skill folder through the Skills API (`/v1/skills`), then pass its `skill_id` in the `container` parameter along with the code execution tool. See Anthropic's [Agent Skills docs](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview).

## About Width.ai

Width.ai builds custom AI agents and automation for marketing, sales, and ecommerce teams, and is a member of the Claude Partner Network. Need a skill built around your own process? [Talk to us](https://width.ai).

## FAQ

### How to add marketing skills to Claude

Each skill in this repo is a folder you install on its own:

- **Claude (web and desktop apps):** zip the skill's folder, then go to **Customize → Skills**, click **+**, choose **Create skill → Upload a skill**, and upload the zip. Code execution needs to be on in **Settings → Capabilities**.
- **Claude Code:** copy the folder into `~/.claude/skills/` to use it in every project, or into `.claude/skills/` in one project.
- **Any agent that supports skills:** run `npx skills add Width-ai/claude-marketing-skills --skill <skill-name> --global`.

Once a skill is installed, Claude uses it automatically when a request matches what it does. You can also ask for it by name. See [Installing a skill](#installing-a-skill) for every option, including the Claude API.

### How can you use Claude for marketing?

Claude handles the research, writing, and analysis behind most marketing work: drafting ad copy and content, analyzing campaign data, reviewing competitors, and turning raw exports into clear answers. Three things make it reliable for real work:

- **Skills** give Claude a tested process for one job, including the rules, checks, and scripts that do the math, so results stay consistent instead of depending on how you phrase each request.
- **Connectors** let Claude read your own data, such as your Google Ads account, instead of working from numbers pasted into the chat.
- **Approval before changes:** the skills here only prepare changes. You review a preview and approve it before anything in your accounts changes.

With the Google Ads skills in this repo, for example, Claude can record your targets and approved offers once, build a new Search campaign from a brief, write ad copy that only uses claims you've approved, turn the search terms report into negative keywords backed by real numbers, review AI Max and Performance Max spend, and sort Google's recommendations into accept, reject, or test. Every change waits for your approval of a checked preview, and a log records what changed and why.
