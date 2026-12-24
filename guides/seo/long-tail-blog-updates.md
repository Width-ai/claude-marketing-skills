# Long-Tail Blog Updates | Find Search Console Queries Your Blog Posts Don't Answer and Draft the Sections to Add

**Skill folder:** [`seo/long-tail-blog-updates/`](../../seo/long-tail-blog-updates/)

Google often shows a blog post for long, specific searches the post never really answers, so the post gets the impression but not the click. Ask Claude something like *"find long-tail queries our blog gets impressions for but no clicks, and draft updates for the posts"*, and it pulls your Google Search Console data, keeps the queries of 5 or more words with plenty of impressions and few clicks, matches each one to the post Google already shows, and writes the section to add to each post, ready to paste.

It gets the data through a Search Console connector, Ahrefs with Search Console connected, the Search Console report in your browser, or an export you attach. A bundled script does the filtering, so every number in the report comes straight from your data.

---

## What it's used for

- **Refreshing old posts.** Find the questions your existing posts already show up for, and add the answers that turn impressions into clicks.
- **Raising clicks on posts that rank.** Spot posts that rank on page one or two for long searches but rarely get clicked, and fix the section, the title or the snippet.
- **Finding new post ideas.** Long-tail searches that no existing post fits are listed as ideas for new posts.
- **Planning a content update sprint.** Get the top 5 posts to update, ranked by the impressions at stake, with the copy already written.

## At a glance

| | |
|---|---|
| **Area** | [SEO](../../seo/) |
| **Works in** | Claude (web and desktop apps), Claude Code, the Claude API, and other agents that support Agent Skills |
| **Use it by** | Asking in plain English, such as *"which long questions do our blog posts show up for but not answer?"*, or naming the skill |
| **You provide** | Your site, plus Search Console access through a connector or your browser, or a Performance report export |
| **You get** | A report in an editable document or a Markdown file: a priority table, finished copy for each post, title and snippet fixes, and new post ideas |
| **Tools it uses** | A Search Console connector, Ahrefs with Search Console connected, or Claude in Chrome; code execution for the filter script; web search to find the matching post when an export doesn't name it |
| **Version** | 1.0.0 |

---

## How it works

```mermaid
flowchart TD
    A["Your site"] --> B["Search Console data:<br/>connector, browser or export"]
    B --> C["Filter script:<br/>5+ words, impressions, low CTR, position"]
    C --> D["Group the queries and match<br/>each group to a post"]
    D --> E["Label: add section, strengthen,<br/>title fix, wrong page, new post"]
    E --> F["Rank posts and draft<br/>the copy to paste"]
    F --> G["Report with the top 5 updates"]
```

### Step 1: Get the data

Claude uses the first source that works:

| Source | How |
|---|---|
| A Search Console connector | Pulls queries with the page each one shows, for the last 3 months |
| Ahrefs | Uses the project's Search Console data, if Search Console is connected to the Ahrefs project |
| Your browser | Opens Search Console's Performance report and filters long queries with a regex. You're signed in already; Claude never types a password |
| An export | You click **Export** in the Performance report and attach the zip. Filtering first helps, because the export stops at 1,000 queries |

It starts with the last 3 months and widens to 16 months if there are fewer than 10 candidates.

### Step 2: Filter the queries

A script keeps the queries that are worth an update:

| Filter | Default |
|---|---|
| Query length | 5 or more words |
| Impressions | At least 20 (higher on large sites, as low as 5 on small ones) |
| Click-through rate | 2% or lower |
| Average position | 30 or better |

Claude then drops branded searches, job seekers, topics the business doesn't cover, and queries that look automated.

### Step 3: Match each query to a post

Queries that ask the same thing are grouped, and each group is matched to the post Google already shows for it. With an export, which doesn't link queries to pages, Claude checks the top 20 groups in Search Console or finds the best matching post with a web search, and marks those matches as "likely". Then it reads the post and labels the group:

| What the post does | Label | Fix |
|---|---|---|
| Doesn't answer it, but fits the topic | Add section | A new H2 or H3, or an FAQ entry |
| Answers it vaguely or far down the page | Strengthen | A direct answer under a clear heading |
| Answers it clearly already | Title or snippet | A title or meta description change, not a duplicate section |
| Is the wrong post, and a better one exists | Wrong page | Improve the better post and link to it |
| Doesn't fit, and no post does | New post idea | Listed only |

### Step 4: Prioritize and draft

Posts are ranked by the impressions of their matched queries, adjusted for position (5 to 20 is the best range for a content update) and business value. For each of the top 5 posts, Claude writes copy ready to paste: a heading close to how people search, a direct answer in the first sentence or two, 80 to 200 words of detail (or a short list or table), where it goes in the post, and an internal link where one helps. It matches the post's voice and uses only facts from the post, your site or a cited source. Anything it can't confirm is marked `[confirm: ...]` for you to fill in.

### Step 5: Deliver

The report goes into an editable document if your Claude offers one, otherwise a Markdown file:

1. Summary: site, date range, source, filters and number of candidates
2. Priority table: post, main query, impressions, clicks, position and label
3. Updates by post: the queries each one targets, the placement and the finished copy
4. Title and snippet fixes
5. New post ideas

Claude doesn't change your live site or Search Console. If you ask it to publish and a CMS connector is connected, it saves the changes as drafts and waits for your yes.

### What's in the skill folder

| File | What it holds | When Claude reads it |
|---|---|---|
| `SKILL.md` | The defaults, the steps, the labels, the drafting rules and the report layout | Every time the skill runs |
| `scripts/longtail.py` | The filter script. Reads an export zip, its Queries.csv, or connector JSON | When filtering the queries |

---

## Setup

Plan on about 10 minutes.

### 1. Install the skill

**Claude (web and desktop apps):** Download this repo (**Code → Download ZIP**), unzip it, and zip the `seo/long-tail-blog-updates` folder on its own. In Claude, go to **Customize → Skills**, click **+**, choose **Create skill → Upload a skill**, and upload the zip. Code execution must be on in **Settings → Capabilities**.

**Claude Code:** Copy the `long-tail-blog-updates` folder into `~/.claude/skills/` for all your projects, or into `.claude/skills/` in one project.

**Skills CLI (Claude Code, Codex, Cursor, and other agents):**

```bash
npx skills add Width-ai/claude-marketing-skills --skill long-tail-blog-updates --global
```

See [Installing a skill](../../README.md#installing-a-skill) for the Claude API and more options.

### 2. Connect Search Console

Pick one:

- **A Search Console connector** in Claude. This is the best option, because the data links each query to its page.
- **Ahrefs**, with Search Console connected to the Ahrefs project for your site. If Claude reports "No GSC data available", Search Console isn't connected to that project yet.
- **Claude in Chrome**, signed in to Search Console.
- **No connection:** export the Performance report as CSV and attach the zip when you ask.

### 3. Test it

1. Start a new chat and send: *"Find long-tail queries for yourdomain.com that get impressions but few clicks, and draft updates for the top posts."*
2. Claude gets the data, runs the filter, and returns a report with the priority table and the copy for up to 5 posts. Plan on 5 to 15 minutes, depending on the data source.
3. Check that the summary states the date range, the source and the filters, and that each number in the priority table matches Search Console.

### 4. Make it yours

- **Change the filters:** ask in your request, such as *"use 8+ words and at least 50 impressions"*, or edit the Defaults table in `SKILL.md`.
- **Change how many posts it updates:** edit "Posts to update per run" in the Defaults table.
- **Change the report layout:** edit "Step 6: Deliver" in `SKILL.md`.

---

## Using it

| Ask for | What you get |
|---|---|
| *"Find long-tail questions our blog posts show up for but don't answer"* | The full report with the top 5 posts |
| *"Update our pricing guide post with the long searches it gets impressions for"* | Sections and fixes for that one post |
| *"Long-tail blog updates for the last 16 months, 8+ word queries only"* | A wider date range and a stricter length filter |
| *"Here's my Search Console export. Which posts should I update first?"* (with the zip attached) | The report from the export, with post matches marked "likely" |

- Give the site in your first message to skip a question.
- Exports don't link queries to pages. A connector gives better matches.
- Search Console hides rare queries for privacy, so the list is never complete.
- Check the same queries 4 to 6 weeks after you publish the updates, against the numbers in the report.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Claude doesn't use the skill | The skill is turned off in **Customize → Skills**, or the request doesn't match its description. Name it directly: *"Use the long-tail-blog-updates skill for example.com"* |
| "No GSC data available" from Ahrefs | Search Console isn't connected to that Ahrefs project. Connect it in Ahrefs, or use another source |
| The regex filter in Search Console returns nothing | Some patterns come up empty when pasted into the box. Use the plain patterns in `SKILL.md`, and test with a single `.` first |
| Very few candidates | The site is small or the date range is short. Lower the impressions filter to 5, or use 16 months |
| A suggested section repeats what the post already says | The post answers it already. Ask Claude to relabel it as a title or snippet fix |
| The export has columns in another language | Rename the headers to Query, Clicks, Impressions, CTR and Position, then run it again |
