# PostHog Page Optimization | Analyze One Page and Get Conversion Recommendations from PostHog with Claude

**Skill folder:** [`analytics/posthog-page-optimization/`](../../analytics/posthog-page-optimization/)

Ask Claude to *"analyze www.example.com/pricing in PostHog and tell me what to change"*. It runs a set of SQL queries against your PostHog project for that one page, and a script turns the results into a report: who arrives and from where, how far they read (section by section), what they click, where they get stuck, where they go next, and how the page compares with your other landing pages and with the month before. Then Claude reads the page itself and recommends a short, ranked list of changes to the page, each written out as a draft and tied to the numbers behind it.

Every recommendation names the evidence (for example, rage clicks on the plan toggle in 25 sessions) and what on the page explains it, plus the metric to watch afterwards. The script also works out whether your traffic is enough for an A/B test, so Claude tells you whether to test a change or ship it and compare before and after.

---

## What it's used for

- **Fixing a page that underperforms.** Find out why a landing, pricing, or product page converts worse than the rest of the site, and what to change first.
- **Finding what's broken.** Rage clicks, clicks on things that aren't links, forms people start but don't submit, and slow loading on mobile.
- **Checking a campaign's landing page.** See whether visitors from a channel or campaign bounce more than the rest, and whether the page matches what the ads promise.
- **Measuring a redesign.** Run it again after a change, for the same number of days before and after, and compare.

## At a glance

| | |
|---|---|
| **Area** | [Analytics](../../analytics/) |
| **Works in** | Claude (web and desktop apps), Claude Code, the Claude API, and other agents that support Agent Skills |
| **Use it by** | Asking in plain English, such as *"why isn't our pricing page converting?"*, or naming the skill |
| **You provide** | The page's URL, access to your PostHog project (through the PostHog connector or SQL editor exports), and what counts as a conversion |
| **You get** | A page report with ranked recommendations, the script's full output, and the raw query results |
| **Tools it uses** | Code execution, web fetch (to read the page), and the PostHog connector (optional) |
| **Version** | 1.1.0 |

---

## How it works

```mermaid
flowchart TD
    A["Your request and the page URL"] --> B["Confirm the project, the conversion,<br/>and what PostHog captures on the page"]
    B --> C["Run SQL in PostHog for both periods:<br/>entries, channels, devices, time and scroll,<br/>clicks, next pages, speed"]
    C --> D["analyze_page.py<br/>numbers, comparisons, signals,<br/>A/B test length"]
    D --> E["Read the page itself"]
    E --> F["Ranked recommendations<br/>with evidence and a metric to watch"]
    F --> G["Report"]
```

### Step 1: Check the page and what PostHog captures

Claude finds the page's path and checks which events PostHog records on it: pageviews, page leaves (for time on page and scroll), autocaptured clicks, rage clicks, dead clicks, and web vitals. It asks what the page is for and confirms the exact name of your conversion event. By default it compares the last 28 days with the 28 days before.

### Step 2: Pull the data

Claude runs the queries in the skill's reference file through the PostHog connector. They cover two groups of visits: those that start on the page (compared with every other landing page on the site) and every visit that views the page at some point. Without the connector, you run the same queries in PostHog's SQL editor and attach the CSV files. If the connector has heatmaps, Claude also reads how many clicks happen below the first screen.

### Step 3: Build the numbers

`analyze_page.py` computes:

| Section | What's in it |
|---|---|
| **Visits that start on the page** | Sessions, bounce rate, time per session, and conversion rate, against the period before and against your other landing pages |
| **Visits that view the page** | Exit rate and conversion after viewing the page |
| **How people arrive** | Channels with their bounce and conversion rates, and the pages people come from |
| **What people do** | Time on page and scroll depth by device, the most clicked elements, rage clicks, dead clicks, and form starts against submissions |
| **Sections** | The share of views that reach each section, call to action, and form, and the section where most views end |
| **Where they go next** | The next pages, and the share who leave the site |
| **Devices and speed** | Exit and conversion rates by device, and Core Web Vitals against Google's bands |
| **Signals** | The findings to act on, most important first, from tracking problems to frustration, conversion gaps, engagement, speed, and changes |
| **Testing a change** | How many weeks an A/B test would need at your traffic |

### Step 4: Review the page and recommend

Claude reads the page: what kind of page it is (a landing page or a blog post), the headline and first screen, the call to action and how far down it sits, whether the copy matches what your top channels promise, proof, form length, links that lead away, and questions the page leaves open. It measures where each section and call to action sits down the page (in a browser if one is available), so the report can show how many readers reach each one. Then it writes three to seven ranked changes to the page itself. Each has the evidence, the change, a draft (the new copy, section order, or element, built from your page's own facts), the metric to watch, and anything you need to confirm first. Tracking and site-wide fixes are listed separately, and signals with no clear cause on the page are listed as questions to check.

### What's in the skill folder

| File | What it holds | When Claude reads it |
|---|---|---|
| `SKILL.md` | The rules, the six steps, and the output format | Every time the skill runs |
| `references/posthog-queries.md` | Checking what's captured, choosing the conversion, the SQL queries, the optional heatmap and replay tools, internal traffic, the export route, and what each metric means | When pulling the data |
| `references/recommendations.md` | How to review the page, which signal points to which change, how to rank changes, and how to check they worked | When writing the recommendations |
| `references/report-guide.md` | The report's structure and what to do when tracking looks broken | When writing the report |
| `scripts/analyze_page.py` | The report numbers, tests, and signals | After pulling the data |

---

## Setup

Plan on about 10 minutes.

### 1. Install the skill

**Claude (web and desktop apps):** Download this repo (**Code → Download ZIP**), unzip it, and zip the `analytics/posthog-page-optimization` folder on its own. In Claude, go to **Customize → Skills**, click **+**, choose **Create skill → Upload a skill**, and upload the zip. Code execution must be on in **Settings → Capabilities**, because the skill runs a Python script.

**Claude Code:** Copy the `posthog-page-optimization` folder into `~/.claude/skills/` for all your projects, or into `.claude/skills/` in one project.

**Skills CLI (Claude Code, Codex, Cursor, and other agents):**

```bash
npx skills add Width-ai/claude-marketing-skills --skill posthog-page-optimization --global
```

See [Installing a skill](../../README.md#installing-a-skill) for the Claude API and more options.

### 2. Connect PostHog (optional)

PostHog publishes an official connector. In Claude, add it from the connector directory and sign in to PostHog. In Claude Code and other agents, add PostHog's MCP server (`https://mcp.posthog.com/mcp`, or `https://mcp-eu.posthog.com/mcp` for EU cloud) with PostHog's setup wizard or a personal API key. The skill only reads data, so a read-only key or login is enough, and safer.

Without the connector, Claude gives you the queries to paste into PostHog's SQL editor, and you attach the downloaded CSV files.

### 3. Check your tracking

The report needs PostHog's web snippet or JavaScript SDK on the page. The more it captures, the more the report can say:

- **Autocapture on:** clicks, rage clicks, form activity, and bounce rate.
- **Page leave capture on** (the default with pageview autocapture): time on page and scroll depth.
- **Web vitals on** (`capture_performance`): page speed.
- **Dead clicks on** (in project settings, optional): clicks where nothing happens.
- **Heatmaps on** (optional): how many clicks happen below the first screen.
- **A conversion event,** such as `demo_requested` or `signup_completed`. A thank-you page works too.
- **Internal traffic filtered:** if your team visits the page often, tell Claude which hosts to leave out, because SQL doesn't apply PostHog's internal user filter.

### 4. Add a line to your AGENTS.md (optional)

If your project has an AGENTS.md or CLAUDE.md, add this line so your agent follows the rule even before the skill loads:

```markdown
- Analyze and optimize single pages from PostHog with the posthog-page-optimization skill: our conversion event is `<event name>`, every number comes from its script, queries are read-only, and recommendations never invent claims.
```

### 5. Test it

1. Start a new chat and send: *"Analyze https://www.example.com/pricing in PostHog for the last 28 days vs the 28 days before and recommend changes. A conversion is the `demo_requested` event."*
2. Claude confirms the project and event, checks what's captured, runs the queries, reads the page, and writes the report. Allow a few minutes.
3. Check the report: the sessions for visits that start on the page are close to PostHog's web analytics for the same page and dates (filters and settings cause small differences), every recommendation cites numbers from the report, and nothing it recommends is already on the page.

### 6. Make it yours

- **Your conversion:** name your event in your AGENTS.md so you don't have to repeat it.
- **Campaigns:** ask for a campaign breakdown, and the channel table shows UTM source and campaign instead.
- **Your brand rules:** tell Claude what can't change (legal copy, brand terms, fixed layouts), and it keeps recommendations inside them.
- **Your thresholds:** the defaults (30 sessions to judge a group, rage clicks in 3 sessions, a 20% lift for test sizing) sit at the top of `scripts/analyze_page.py`.

---

## Using it

| Ask for | What you get |
|---|---|
| *"Why isn't /pricing converting?"* | The full report and ranked recommendations for the pricing page |
| *"Analyze our demo landing page for paid search traffic"* | The report, with the channel and campaign breakdown front and center |
| *"Our homepage redesign went live on Nov 3. How is it doing?"* | The days since the change against the same number of days before |
| *"What's broken on the signup page?"* | Rage clicks, dead clicks, form starts against submissions, and speed, first |
| *"Give me CRO ideas for this product page"* | Recommendations, with the evidence and a metric to watch for each |
| *"Is our traffic big enough to A/B test the pricing page?"* | The test length estimate for the page's conversion rate |

Tips for better results:

- Use a custom conversion event. It's more reliable than counting views of a thank-you page.
- Say what the page is for if it isn't meant to convert directly, such as a blog post whose job is to send readers to a product page.
- Mention campaigns, launches, and page changes in the period. Claude lines them up with what changed.
- For pages behind a login, paste the page copy or a screenshot, since Claude can't sign in to read it.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Claude doesn't use the skill | The skill is turned off in **Customize → Skills**, or the request doesn't match its description. Name it directly: *"Use the posthog-page-optimization skill to ..."* |
| It says the page has no pageviews | The path doesn't match what PostHog records (check for a trailing slash, a different host, or a redirect), or the page doesn't load PostHog. |
| Time on page and scroll are missing | Page leave capture is off, or the SDK is old. |
| No clicks, rage clicks, or form activity | Autocapture is off for the project or the page. Dead clicks need their own setting. |
| Form submissions look too low | The form sends its own event or submits through JavaScript, so autocapture doesn't see a submit. Compare it with your conversion event. |
| Page speed is missing | Web vitals capture is off in your PostHog setup. |
| Conversion rates show as MISSING | No conversion event was given, or its query returned nothing. Check the event's exact name in PostHog's event list. |
| Numbers differ from PostHog's web analytics | Different filters: web analytics can filter internal users and uses its own settings, and SQL doesn't. Time zone and bounce settings cause small differences too. |
| Recommendations seem generic | Claude couldn't read the page (it needs a login, or loads its content with JavaScript). Paste the page copy or a screenshot. |
| Scripts don't run in Claude | Code execution is off. Turn it on in **Settings → Capabilities**. |
