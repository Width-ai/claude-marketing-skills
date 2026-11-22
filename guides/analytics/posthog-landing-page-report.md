# PostHog Landing Page Report | Report Landing Page Traffic, Bounce Rate, and Conversions from PostHog with Claude

**Skill folder:** [`analytics/posthog-landing-page-report/`](../../analytics/posthog-landing-page-report/)

Ask Claude for *"a landing page report from PostHog for the last 4 weeks"*. It runs a set of SQL queries against your PostHog project, then a script turns the results into a report. You get every page where visits start, with its sessions, bounce rate, time per session, channels, scroll depth, and conversions, compared with the 4 weeks before, plus a short list of what stands out.

The script only calls something a change when it's beyond normal variation, so a page that went from 40 to 52 sessions doesn't get flagged as a big win. It also checks for broken tracking, such as days with no conversions after weeks of steady ones, and puts those first, because they make everything else unreliable.

---

## What it's used for

- **Monthly landing page reporting.** The same report every month, from the same queries and the same method.
- **Checking a campaign's landing pages.** Traffic, channel mix, and conversion rate for the pages a campaign sends people to, before and during the campaign.
- **Finding the pages that convert.** Which landing pages convert clearly better or worse than the rest of the site.
- **Catching broken tracking.** Conversion events that stopped firing, busy pages with no conversions, and pages that disappeared.

## At a glance

| | |
|---|---|
| **Area** | [Analytics](../../analytics/) |
| **Works in** | Claude (web and desktop apps), Claude Code, the Claude API, and other agents that support Agent Skills |
| **Use it by** | Asking in plain English, such as *"which landing pages brought in demo requests this month?"*, or naming the skill |
| **You provide** | Access to your PostHog project (through the PostHog connector or SQL editor exports), and what counts as a conversion |
| **You get** | A landing page report, the script's full output, and the raw query results |
| **Tools it uses** | Code execution, and the PostHog connector (optional) |
| **Version** | 1.0.0 |

---

## How it works

```mermaid
flowchart TD
    A["Your request"] --> B["Confirm the project, the periods,<br/>and the conversion event"]
    B --> C["Run SQL in PostHog for both periods:<br/>totals, landing pages, channels,<br/>conversions, daily counts, scroll"]
    C --> D["analyze_landing_pages.py<br/>numbers, changes, what stands out,<br/>tracking checks"]
    D --> E["Check tracking problems<br/>and big changes"]
    E --> F["Report"]
```

### Step 1: Confirm the project and the conversion

Claude checks that your PostHog project records pageviews, and asks what counts as a conversion: a custom event such as `demo_requested`, or a view of a thank-you page. It confirms the exact event name and how often it fires. By default it compares the last 28 days with the 28 days before.

### Step 2: Pull the data

Claude runs the queries in the skill's reference file through the PostHog connector, for both periods. They read PostHog's sessions table, where each visit has its landing page, channel, bounce flag, and length. Conversions are linked back to the page the visit started on, so a purchase on the checkout page counts for the landing page that brought the visitor in. Without the connector, you run the same queries in PostHog's SQL editor and attach the CSV files.

### Step 3: Build the report

`analyze_landing_pages.py` computes:

| Section | What's in it |
|---|---|
| **Overview** | Sessions, visitors, bounce rate, time per session, pages per session, conversions, and conversion rate, against before |
| **Landing pages** | The same per page, plus each page's top channels and how far people scroll |
| **Channels** | Sessions and conversion rate by channel, such as Organic Search and Paid Search |
| **What stands out** | Traffic, conversion rate, and bounce rate changes beyond normal variation; pages converting clearly above or below the rest; busy pages with no conversions; new and gone pages |
| **Tracking checks** | No conversions at all, days with none after steady conversions, and visits with no landing page |

### Step 4: Check and write

Claude checks the tracking problems and big changes against the daily counts and channel mix, and asks you about campaigns or site changes in the period. Then it writes the report: a summary, the tables, what stands out, and notes on definitions. It reports what happened; it doesn't recommend changes unless you ask.

### What's in the skill folder

| File | What it holds | When Claude reads it |
|---|---|---|
| `SKILL.md` | The rules, the five steps, and the output format | Every time the skill runs |
| `references/posthog-queries.md` | Checking the project, choosing the conversion, the SQL queries, internal traffic, the export route, and what each metric means | When pulling the data |
| `references/report-guide.md` | The report's structure, how to describe changes, and what to do when tracking looks broken | When writing the report |
| `scripts/analyze_landing_pages.py` | The report numbers and tests | After pulling the data |

---

## Setup

Plan on about 10 minutes.

### 1. Install the skill

**Claude (web and desktop apps):** Download this repo (**Code → Download ZIP**), unzip it, and zip the `analytics/posthog-landing-page-report` folder on its own. In Claude, go to **Customize → Skills**, click **+**, choose **Create skill → Upload a skill**, and upload the zip. Code execution must be on in **Settings → Capabilities**, because the skill runs a Python script.

**Claude Code:** Copy the `posthog-landing-page-report` folder into `~/.claude/skills/` for all your projects, or into `.claude/skills/` in one project.

**Skills CLI (Claude Code, Codex, Cursor, and other agents):**

```bash
npx skills add Width-ai/claude-marketing-skills --skill posthog-landing-page-report --global
```

See [Installing a skill](../../README.md#installing-a-skill) for the Claude API and more options.

### 2. Connect PostHog (optional)

PostHog publishes an official connector. In Claude, add it from the connector directory and sign in to PostHog. In Claude Code and other agents, add PostHog's MCP server (`https://mcp.posthog.com/mcp`, or `https://mcp-eu.posthog.com/mcp` for EU cloud) with PostHog's setup wizard or a personal API key. The skill only reads data, so a read-only key or login is enough, and safer.

Without the connector, Claude gives you the queries to paste into PostHog's SQL editor, and you attach the downloaded CSV files.

### 3. Check your tracking

The report needs PostHog's web snippet or JavaScript SDK on your site, which records pageviews and sessions. For the best report:

- **Send a conversion event,** such as `demo_requested` or `signup_completed`, when someone converts. A thank-you page works too.
- **Keep autocapture on.** PostHog uses it for bounce rate and scroll depth.
- **Filter internal traffic** if your team visits the site often. SQL doesn't apply PostHog's internal user filter, so tell Claude which hosts or pages to leave out.

### 4. Add a line to your AGENTS.md (optional)

If your project has an AGENTS.md or CLAUDE.md, add this line so your agent follows the rule even before the skill loads:

```markdown
- Report landing page performance from PostHog with the posthog-landing-page-report skill: our conversion event is `<event name>`, every number comes from its script, and queries are read-only.
```

### 5. Test it

1. Start a new chat and send: *"Build a landing page report from PostHog for the last 28 days vs the 28 days before. A conversion is the `demo_requested` event."*
2. Claude confirms the project and event, runs the queries, and builds the report. Allow a few minutes.
3. Check the report: the overview is close to PostHog's web analytics dashboard for the same dates (filters and settings cause small differences), every page in the table has at least 30 sessions, and the notes say what counts as a conversion.

### 6. Make it yours

- **Your conversion:** name your event in your AGENTS.md so you don't have to repeat it.
- **Campaigns:** ask for a campaign breakdown, and the channel tables show UTM source and campaign instead.
- **Your thresholds:** the defaults (30 sessions to be listed, a 20% minimum for traffic changes) sit at the top of `scripts/analyze_landing_pages.py`.

---

## Using it

| Ask for | What you get |
|---|---|
| *"Landing page report for last month"* | The full report, for the last 28 days vs the 28 days before |
| *"How are the /lp/ pages doing since the campaign started?"* | The report for those pages, with the campaign dates against the same number of days before |
| *"Which landing pages convert best?"* | The pages converting clearly above and below the rest |
| *"Break it down by campaign"* | Channel tables by UTM source and campaign |
| *"Did our demo tracking break?"* | The tracking checks, with daily conversions |
| *"What should we change on our landing pages?"* | The report, plus recommendations, since you asked |

Tips for better results:

- Use a custom conversion event. It's more reliable than counting views of a thank-you page.
- Compare whole weeks, such as 28 days against 28 days, so weekends balance out.
- Mention campaigns, launches, and site changes in the period. Claude can line them up with the changes it finds.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Claude doesn't use the skill | The skill is turned off in **Customize → Skills**, or the request doesn't match its description. Name it directly: *"Use the posthog-landing-page-report skill to ..."* |
| Conversion rates show as MISSING | No conversion event was given, or its query returned nothing. Check the event's exact name in PostHog's event list. |
| The report says there were days with no conversions | The conversion event may have stopped firing on those dates. Check recent site releases and the event list. |
| Numbers differ from PostHog's web analytics dashboard | Different filters: the dashboard can filter internal users and uses its own settings, and SQL doesn't. Small differences in time zone and bounce settings also show up. |
| Most conversions have no landing page | The conversion event is sent from a server without the browser's session ID, so PostHog can't link it to a visit. |
| Scroll depth is missing | Autocapture or scroll tracking is off in your PostHog setup, or the SDK is old. |
| Scripts don't run in Claude | Code execution is off. Turn it on in **Settings → Capabilities**. |
