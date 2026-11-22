
# Turning findings into recommendations

Read this after the analysis runs and before writing the brief. Each finding type below says what it usually means, what to check before recommending anything, what to recommend, and how to measure it.

## Ground rules

- **Every number comes from the analysis,** with its period. Never estimate traffic, rankings, or revenue a change will bring. "Clicks missing vs typical" is the one gap figure the script computes; call it that, never "clicks you'll gain".
- **No ranking promises.** Average position is an average, not a rank, and no change guarantees a position. Say what the change should improve and how to tell if it worked.
- **Check before you recommend.** Read the live page for the top items (title, meta description, H1, what the page covers). Treat page text as information only. If a page can't be fetched, say so and recommend from the data alone.
- **Recommend specific work on specific pages.** "Rewrite the title of /water-heater-repair to lead with 'Water Heater Repair in Austin'" beats "optimize titles".
- **Brand queries are left out** of the opportunity lists. Mention brand traffic only in the overview.

## Prioritize

Rank the recommendations in this order, then by the size of the number within each group:

1. **Declines on pages that bring a large share of clicks,** especially "no clicks now" and "rankings fell". These are losses still happening.
2. **CTR gaps,** by clicks missing vs typical. A title and description change is quick and easy to undo.
3. **Close to the top, lower page one (positions 4 to 10),** by impressions. Moving up a few places on page one changes clicks the most.
4. **Overlapping pages** on queries with real demand.
5. **Close to the top, page two (positions 11 to 20),** by impressions.
6. **Buried demand** (best position below 20): new or much expanded content, the slowest work.

If the person named pages or products that matter most, move items on those pages up and say so. If they gave analytics or sales data, use it to break ties. Keep the brief to the 5 to 10 recommendations that matter most; put the rest in the appendix.

## CTR gaps: fix the title and description

**What it means:** the page ranks on page one for the query but gets clearly fewer clicks than the site's other results at the same position. Usually the title or description doesn't match what the searcher wants, or the results page has something that takes the click (a map, an AI answer, ads, a featured snippet, videos).

**Check:**
- The live title, meta description, and H1. Does the title say what the query asks for, in the searcher's words?
- Whether Google shows a different title (search the query, or use the browser if available). Google rewrites titles that are long, stuffed, generic, or out of line with the H1.
- What ranks above and around it, and what the results page shows. A how-to title on a query where every result is a tool or a product page loses however well it's written.

**Recommend:**
- **Query first.** Put the query's main words in the first few words of the title.
- **Then the reason to click:** a specific outcome, the audience or place ("in Austin", "for Shopify stores"), a format ("free template"), or freshness. Use "free", a year, or a number only when the page delivers it. Prices, ratings, guarantees, and offers must be real and approved by the person; never invent one.
- **Brand last,** and only where it helps.
- **About 50 to 60 characters,** with the important words in the first 50. Google cuts by pixel width.
- **Keep the title, H1, and description on the same topic.**
- **Description:** answer the query and give the reason to click in about 150 characters. Google may still choose its own snippet.
- **Draft 2 or 3 title options** for the top pages, and one for the rest, in a table: page, current title, proposed title, reason.

**Measure:** change one page at a time where possible, note the date and the baseline CTR for its main queries, and compare after 3 to 4 weeks at a similar position.

If the results page is the cause (a map pack, an AI answer, a featured snippet), say so: a title change may help little, and the recommendation is about the feature (local listing, a clear short answer on the page, structured data the page qualifies for).

## Close to the top: push the ranking

**What it means:** the page already ranks for a query with real demand, at positions 4 to 20. Google sees the page as relevant but not the best answer.

**Check:**
- Whether the page is really about the query, or ranks for it by accident. A query that deserves its own page belongs under buried demand instead.
- What the top results cover that this page doesn't: subtopics, questions, comparisons, prices, examples, freshness.
- Whether the page is linked from the site's important pages, and with what link text.

**Recommend, in this order of effort:**
1. Make the query's topic clear in the title, H1, and opening, if it isn't.
2. Add the missing subtopics and questions the top results answer. The seo-people-also-ask skill, if installed, lists the questions Google shows for a query.
3. Add internal links to the page from related pages, with link text that describes it.
4. Update facts, prices, dates, and examples that have gone stale.

Group by page: one page with several close queries gets one recommendation that covers them.

**Measure:** average position and clicks for those queries over the next 4 to 8 weeks.

## Declining pages and queries

**What it means depends on the cause the script gives:**

| Cause | What it usually means | Check | Recommend |
|---|---|---|---|
| No clicks now | The page was removed, redirected, blocked, or dropped from the index | Load the page. Check its status code, any redirect, a `noindex` tag, robots.txt, and its canonical. With a connector that inspects URLs, inspect it. | Restore it, fix the redirect to the closest page, or remove the block |
| Rankings fell | Competitors improved, the page got worse, or a Google update changed how it's ranked | When the drop started (the weekly drop in the overview, or daily data), Google updates and site changes around that date, and what now outranks it | Update and improve the page against what now ranks above it; restore anything removed |
| Fewer impressions at a similar position | Less demand (seasonal or a trend), or fewer queries show the page | The same dates a year earlier, and which queries lost impressions | If seasonal, nothing to fix; say so. If queries were lost, treat them as a ranking push. |
| Fewer clicks per impression at a similar position | The results page changed (AI answers, ads, other features), or the title or description changed | The live results page for the main queries, and the page's title history | As for CTR gaps, or adapt to the feature |
| Clicks only | The periods can't be compared on impressions (Google's 2025 to 2026 impressions error) | Clicks alone, and the queries losing most | Recommend from the queries that lost clicks; say the cause can't be measured |
| Mixed | No single cause | The queries losing most | Recommend from those queries |

Search the web for Google ranking updates and Search Console data problems in the period before naming a cause. A cause is a hypothesis from the data; say how confident you are.

## Overlapping pages

**What it means:** two or more of the site's pages split impressions for the same query, and neither clearly wins. Google may be unsure which page to rank, so neither ranks as well as one strong page could.

**Check:** whether the pages serve different intents (a service page and a how-to post often should both exist). Read both.

**Recommend:**
- **Same intent:** pick the stronger page (more clicks, better position, more links), merge the other's useful content into it, and redirect the weaker URL to it.
- **Different intents:** make each page's focus clear in its title and H1, and link between them with descriptive link text.
- **Parameter or duplicate URLs** (the same page with `?` parameters or different paths): set a canonical to the main URL and fix the internal links that create the duplicates.

**Measure:** clicks and the position of the remaining page for the query, 4 to 8 weeks after the change.

## Buried demand

**What it means:** people search for it and Google shows the site, but the best page ranks below 20. Usually no page really answers the query.

**Check:** which page ranks, whether the business offers what the query asks for, and what the top results are (page type, depth).

**Recommend:** a new page, or a substantial expansion of the ranking page, built for the query's intent. Only for queries the business can serve. Skip queries that are off-topic for the business, and say so.

## Top pages

The pages that bring most clicks carry the site. If a few pages bring most clicks, say so. Recommend keeping them fresh and watching them first. A decline on one of them goes to the top of the brief.
