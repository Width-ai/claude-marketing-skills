# GEO AI Overviews | See What Google's AI Overviews Say About Each Page, and What the Page Is Missing, with Claude Code

**Skill folder:** [`geo/skills/geo-ai-overviews/`](../../geo/skills/geo-ai-overviews/)

`/geo overviews https://example.com` checks how your site actually shows up in Google's AI Overviews. For every page it finds (up to 50), Claude writes 5 searches the page should answer, runs them in Google in your own Chrome, saves each AI Overview and the sources it cites, and compares the AI Overview with the page. You get a report of what each page already covers, what it's missing, and which other sites Google cites instead.

Two options add competitor analysis through Pumice.ai. Add `--rankings` and it also gets the pages that rank in Google's top 3 for each search, using the Pumice.ai Universal Search and Smart Scraper APIs. Add `--sources` and it reads every page the AI Overviews link to with the Smart Scraper. Either way, you get a list of what those pages have that yours doesn't.

The rest of the GEO toolkit scores how ready a site is to be cited. This skill measures whether it is.

---

## What it's used for

- **Finding the content gaps that cost you citations.** See the facts, steps, and comparisons Google's AI Overview gives for your topics that your page leaves out.
- **Seeing who Google cites instead.** A ranked list of the domains cited in the AI Overviews for your queries: your real competitors in AI search.
- **Checking whether your pages get cited at all.** For each query, whether the AI Overview cites the page, another page on your site, or neither.
- **Adding measured results to an audit.** Run `/geo audit <url> --overviews` and the audit report gets a measured AI Overview section next to its scores.
- **Comparing your pages with the pages that rank top 3 (optional).** With `--rankings`, see where each page ranks for its searches, which sites hold the top 3, and what those pages cover that yours doesn't.
- **Seeing what Google's AI Overviews draw on (optional).** With `--sources`, the pages each AI Overview links to are read and compared with yours, so you see the facts and structure Google is quoting from them.

## At a glance

| | |
|---|---|
| **Area** | [GEO](../../geo/) |
| **Part of** | The GEO toolkit, installed together |
| **Works in** | Claude Code connected to Chrome (`claude --chrome`), after installing the GEO toolkit |
| **Use it by** | `/geo overviews <url>`, or `/geo audit <url> --overviews` to run it after a full audit. Add `--rankings` for the top 3 comparison, `--sources` for the comparison with the pages the AI Overviews link to, or both |
| **You provide** | A site URL, or a page URL with `--page` |
| **You get** | `GEO-AI-OVERVIEWS.md`: the share of queries with an AI Overview, how often they cite you, the sites cited instead, and per-page gaps with recommendations. With `--rankings`, also where each page ranks, the sites in the top 3, and what those pages have that yours doesn't. With `--sources`, also what the pages the AI Overviews link to have that yours doesn't. Plus a work folder, `geo-ai-overviews/<domain>/`, that lets a stopped run resume |
| **Tools it uses** | Claude in Chrome (for the Google searches), Bash (for `aio_tracker.py`, `fetch_page.py`, and `pumice_research.py`), web fetch, and file writing. With `--rankings`, the Pumice.ai Universal Search and Smart Scraper APIs; with `--sources`, the Smart Scraper |
| **Version** | 1.1.0 |

---

## How it works

```mermaid
flowchart TD
    A["Site URL"] --> B["Find up to 50 pages"]
    B --> C["Write 5 searches per page"]
    C --> D["Search each in Google,<br/>in your Chrome"]
    D --> E["Save the AI Overview<br/>and its sources"]
    E --> F["Compare with the page:<br/>covered, missing, conflicts"]
    C -.->|"optional: --rankings"| R["Get Google's top 3 for each search<br/>from Pumice.ai and read those pages"]
    R -.-> F
    E -.->|"optional: --sources"| S["Read the pages each AI Overview<br/>links to, with Pumice.ai"]
    S -.-> F
    F --> G["GEO-AI-OVERVIEWS.md"]
```

### Step 1: Find the pages

Uses the pages a full audit already found, or reads the sitemap. It keeps pages a searcher could land on (services, products, guides, articles, locations, about, pricing) and skips login, cart, legal, and archive pages.

### Step 2: Write 5 searches per page

The searches a real person would type when the page is the best answer: two questions the page answers, a comparison, one built on a specific detail from the page, and the problem a searcher has before they know the answer. At least 4 of the 5 leave out your brand name, so you see how you do against everyone else.

### Optional: Get the pages that rank top 3 (`--rankings`)

With `--rankings`, this runs before the Chrome searches, because it works through Pumice.ai's API and needs nothing from you. For each search, a script:

1. Sends it to Pumice.ai Universal Search and saves Google's results, with where your site and the page itself rank.
2. Takes Google's top 3 results, minus any on your own site. If your page is #2, it's compared with #1 and #3.
3. Reads each of those pages with the Pumice.ai Smart Scraper: title, headings, main text, FAQs, lists and tables, facts and numbers, author, and dates. A page that ranks for several searches is read once.

It makes four calls at a time and saves each result as it arrives, so a stopped run picks up where it left off. Failed searches are tried 3 times and failed pages twice.

### Step 3: Search them in Google

Claude opens each search in one tab of your Chrome, waits for the AI Overview, expands it, and saves its full text and every source it links to. It searches one at a time, 10 to 20 seconds apart, with a longer break every 20 searches. Each result is saved the moment it's captured.

### Optional: Read the pages the AI Overviews link to (`--sources`)

With `--sources`, once the Chrome searches are done, a script reads every page the captured AI Overviews link to with the Pumice.ai Smart Scraper, pulling the same title, headings, main text, FAQs, lists and tables, facts, author, and dates. It skips your own pages and Google's own search and map links. Each page is read once, even when several AI Overviews link to it or it also ranks top 3. Claude tells you how many pages there are before it starts, and tries each page twice before leaving it out.

### Step 4: Compare each page with its AI Overviews

Claude breaks the AI Overviews into separate points (facts, steps, numbers, options, warnings) and marks each one as covered by the page, missing, or in conflict with it. It notes the format Google uses, such as a list or a comparison, and writes specific additions built from the page's own facts. It never suggests copying the AI Overview's wording.

With `--rankings`, Claude also compares each page with its top 3 ranking pages, even when none of its searches showed an AI Overview. It lists what those pages have that yours doesn't (topics, questions answered, facts and numbers, FAQs, tables, tools) and how they're built differently (length, headings, FAQs, author details, dates). Gaps that two or more top pages share count for more. It never suggests copying a competitor's wording or claims.

With `--sources`, Claude also compares each page with the pages its AI Overviews link to. It starts with what the AI Overview took from them (the facts, numbers, steps, and lists that appear in both) and then the rest of what they cover that your page doesn't. It also notes how they're built: whether they answer in the first sentence, use question headings, lists, or tables, and show sources, authors, and dates. These are often why Google picks them.

### Step 5: Write the report

A script counts everything from the saved results: how often an AI Overview appeared, how often it cited your site and the page itself, which domains it cited instead, and how much of the AI Overview each page already covers. With `--rankings`, it adds how often your site ranks in the top 3 and top 10, which sites hold the top 3 most often, and the Google rank for each search. With `--sources`, it adds how many of the linked pages were read.

### What it uses in the toolkit

| File | What it holds |
|---|---|
| `skills/geo-ai-overviews/SKILL.md` | The steps, the search rules, the analysis rules, and the report hand-off to `/geo audit` |
| `scripts/aio_tracker.py` | Keeps the run resumable and computes every number in the report |
| `scripts/pumice_research.py` | With `--rankings`: gets the Google results for each search and reads the top 3 pages through Pumice.ai. With `--sources`: reads the pages the AI Overviews link to |
| `scripts/fetch_page.py` | Finds the pages and reads their text |

---

## Setup

### 1. Install the GEO toolkit

This skill is part of the GEO toolkit, which installs as one piece into Claude Code. On macOS or Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/Width-ai/claude-marketing-skills/main/geo/install.sh | bash
```

Or from a clone of this repo: `cd claude-marketing-skills/geo` and run `./install.sh`. On Windows, use `install-win.sh` from Git Bash. The installer needs Python 3.10 or later and Git, and sets up its own Python environment in `~/.claude/skills/geo/.venv/`. See [Install](../../geo/README.md#install) for details.

Restart Claude Code after installing so it loads the new skills and agents.

### 2. Connect Claude Code to Chrome

The searches run in your own Chrome, so Claude needs browser access:

1. Install the [Claude in Chrome extension](https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn) and sign in with the same Claude account and organization you use in Claude Code. It needs a direct Anthropic plan (Pro, Max, Ultra, Team, or Enterprise), and Claude Code must be signed in with `/login`; with an API key, the Chrome connection stays off.
2. Start Claude Code with `claude --chrome`, or run `/chrome` in a session that's already open.
3. When Claude first asks to use google.com, allow it for the session.

See [Use Claude Code with Chrome](https://code.claude.com/docs/en/chrome) for details.

### 3. Add your Pumice.ai API key (only for `--rankings` and `--sources`)

The `--rankings` and `--sources` options call Pumice.ai with your own API key. Claude reads it from an environment variable, so it never goes into a file in your project or into the chat.

1. Add this line to your shell profile (`~/.zshrc` on macOS, `~/.bashrc` on Linux and in Git Bash on Windows), with your Pumice.ai API key:

   ```bash
   export PUMICE_API_KEY="your-pumice-api-key"
   ```

2. Open a new terminal and start Claude Code from it.

Each call uses your Pumice.ai credits, and Claude tells you the counts before each step starts:

- `--rankings`: one Universal Search call per search and one Smart Scraper call per top-ranking page, so a full run of 250 searches makes 250 searches and at most 750 page reads.
- `--sources`: one Smart Scraper call per page the AI Overviews link to. How many depends on how many AI Overviews show up and how many links each has.
- A page is read once, even when it shows up for several searches or both ranks and is cited.

### 4. Add a line to your AGENTS.md (optional)

If your project has an AGENTS.md or CLAUDE.md, add this line so your agent follows the rule even before the skill loads:

```markdown
- Check real Google AI Overviews with the geo-ai-overviews skill (`/geo overviews <url>`) in Chrome; never fetch Google search pages with scripts.
```

### 5. Test it

1. Start Claude Code with `claude --chrome` in an empty folder and send `/geo overviews https://example.com/some-page --page` for one page you know.
2. Watch Chrome run the 5 searches.
3. Open `GEO-AI-OVERVIEWS.md` and check the summary numbers, the sources, and the missing points for the page.
4. To test the Pumice.ai options, run the same command with `--rankings --sources` added and check the "Google rank" column, the top 3 gaps, and the gaps against the linked pages.

---

## Using it

| Ask for | What you get |
|---|---|
| *"/geo overviews https://example.com"* | The full run: up to 50 pages and 250 searches |
| *"/geo overviews https://example.com --pages 10"* | The same, limited to the 10 most important pages |
| *"/geo overviews https://example.com/services/repair --page"* | The 5 searches and the gap analysis for one page |
| *"/geo overviews https://example.com --location us --language en"* | Searches set to Google's US English results |
| *"/geo audit https://example.com --overviews"* | The full audit, then this check on the audit's pages, with a measured section added to the audit report |
| *"/geo overviews https://example.com --rankings"* | The full run, plus where each page ranks and what the top 3 ranking pages have that it doesn't |
| *"/geo overviews https://example.com --sources"* | The full run, plus what the pages each AI Overview links to have that your page doesn't |
| *"/geo overviews https://example.com --rankings --sources"* | Both comparisons in one run |
| *"/geo audit https://example.com --rankings"* | The full audit, then the AI Overview check and the top 3 comparison |
| *"Which sites does Google's AI Overview cite instead of us?"* | The ranked list of cited domains from the latest run |

Tips for better results:

- Plan on about 30 seconds per search, so around two hours for 50 pages. Start with `--pages 10` to see the results sooner.
- If you stop partway, run the same command again. It picks up from the last saved search.
- Set `--location` for the country you sell in. Otherwise results follow your browser's location and language.
- Read the "Sites Google cites instead" table before the page gaps. It tells you who you're competing with in AI search.
- A page with no AI Overviews isn't failing. Google shows fewer of them for shopping, local, and brand searches.
- With `--rankings`, Google rank comes from Pumice.ai's search, not your browser, so it can differ a little from what you see in Google.
- With `--rankings`, compare "Sites that rank in the top 3" with "Sites Google cites instead". A site that ranks well but isn't cited, or the other way round, shows where regular search and AI search differ for you.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/geo` isn't recognized | The toolkit isn't installed, or Claude Code was open during the install. Run the installer, then restart Claude Code. |
| It says it needs Claude Code connected to Chrome | Claude Code was started without browser tools. Restart with `claude --chrome` or run `/chrome`, then run the command again. |
| Google shows a CAPTCHA in Chrome | Too many searches in a row from one browser. Solve it in Chrome and tell Claude to continue. If it comes back soon, stop for an hour and run the same command to resume. |
| Browser actions stop working partway through | The Chrome extension's connection went idle. Run `/chrome`, choose "Reconnect extension", and run the command again to resume. |
| Results differ from what a colleague sees | AI Overviews depend on location, language, account, and the day. Each run is a snapshot from your browser. |
| It says `PUMICE_API_KEY` is not set | The key isn't in the environment Claude Code started from. Add the `export` line to your shell profile, open a new terminal, and start Claude Code again. |
| It says Pumice.ai rejected the API key | The key is wrong or expired. Check the value in your shell profile, then open a new terminal and run the command again. The AI Overview check carries on without the Pumice.ai steps. |
| Some ranking or linked pages are marked as failed | Some sites block scrapers, and some results are PDFs or videos. Claude tries each page twice, then leaves it out of the comparison. |
| Very few queries show an AI Overview | Google shows fewer AI Overviews for commercial, local, and branded searches. Check the queries in `geo-ai-overviews/<domain>/plan.json`; question-style searches show them more often. |
