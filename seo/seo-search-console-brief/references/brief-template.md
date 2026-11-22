# Brief template

Write the brief in this structure. Save it as `seo-briefs/<YYYY-MM-DD>-search-console-brief.md`, where the date is the day it's written. Keep it plain: short sentences, numbers with their periods, no ranking promises. Leave out a section when the data for it is MISSING, and say so under "Data and limits".

```markdown
# Search Console brief: <site>

**Property:** <exact property>  **Current period:** <start> to <end>  **Compared with:** <start> to <end>
**Prepared:** <date>  **Data:** <connector name, API, Ahrefs, or Performance report export>

## Summary

3 to 5 bullets: what happened to search traffic, and the biggest opportunities, each with its number.

- Clicks: <current> vs <previous> (<change>). <One line on why, if the analysis shows it.>
- <Biggest decline, with page and cause>
- <Biggest CTR gap or close-to-top opportunity, with page>

## Recommendations

| # | Do this | Page | Evidence | Effort |
|---|---|---|---|---|
| 1 | <specific action> | <path> | <numbers from the analysis, with period> | Small, Medium, or Large |

Then one short section per recommendation, in the same order:

### 1. <Action, as a verb phrase>

- **Page:** <full URL>
- **What we found:** <the finding in plain words, with the numbers>
- **What to do:** <specific steps. For titles, a table of current and proposed titles.>
- **How to measure:** <which queries or page, which metric, when to check>

## Traffic overview

The overview table (clicks, impressions, CTR, average position, current vs previous), the brand share, and the share of clicks with no query.

## Top pages

The top pages table, and whether a few pages carry most of the clicks.

## Data and limits

- Where the data came from, the periods, and anything missing (no previous period, no query-and-page rows, a capped pull).
- Every note from the analysis, in plain words: Google's 2025 to 2026 impressions error if it applies, hidden queries, AI features mixed into the totals.
- Pages that couldn't be checked live.
- That priorities are by search traffic only, unless analytics or sales data was used.

## Appendix

The full tables from the analysis for anything not covered above: remaining CTR gaps, close-to-top queries, declines, overlapping pages, and buried queries.
```

## Effort

- **Small:** a title, description, redirect, canonical, or internal links. Under an hour per page.
- **Medium:** adding sections to an existing page, or merging two pages.
- **Large:** a new page, or rewriting most of a page.
