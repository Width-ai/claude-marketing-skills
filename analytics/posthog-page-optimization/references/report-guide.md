# Writing the report

Read this after the script runs and the recommendations are drafted.

## Rules

- **Every number comes from the script,** with its period, or from a connector tool you name (such as the heatmap fold summary). Don't add, average, or estimate anything by hand.
- **Every report stands on its own.** Write it for someone who has never seen an earlier report on the page. Don't mention earlier reports or runs, what they found, or what has or hasn't changed since them, and avoid words that lean on them, such as "still", "again", "unchanged", "no longer", or "as before". Report this period's numbers and the page as it is today. A change the person tells you about is a fact about the page, with its date ("the headline changed on Dec 10"), and the period comparison measures it.
- **Say "beyond normal variation" or "clearly" only when the script does.** It uses a 95% test, and for traffic it also needs a change of 20% or more.
- **Keep findings and guesses apart.** "Mobile visits convert at 1.38% against 3.94% on other devices" is a finding. "The mobile layout hides the button" is a reason to check, and belongs in a recommendation's "Why" only when the page review shows it.
- **Two conversion rates, named clearly.** "Visits that start on the page" counts conversions in visits that landed here. "Converted after viewing" counts every visit that saw the page and converted afterwards, on any page. Say which one each number is.
- **Thin data gets said.** Under about 100 visits that view the page, or under 30 visits that start on it, say the numbers are thin and lean on the page review.

## Structure

Save the report as `page-reports/<YYYY-MM-DD>-<page-slug>.md`, dated the day it's written, such as `page-reports/2026-12-09-pricing.md`.

```markdown
# Page report: <page path>

**URL:** <full URL>  **Period:** <start> to <end>  **Compared with:** <start> to <end>
**Goal:** <what the page is for>  **Conversion:** <what counts>  **Source:** PostHog project <name>, <connector or SQL editor export>

## Summary

3 to 5 bullets with numbers: how the page performs against the other landing pages and the period before, the biggest problem the data shows, and the top recommendation. With `--competitors`, one of them is the biggest difference from the top results.

## Recommendations

The ranked page changes, in the format from recommendations.md: each with its Data block (the script numbers it rests on), its Why, and its draft. Then, if any:

**Also fix:** tracking and site-wide fixes, one line each with the evidence.

**Worth checking:** signals with no clear reason on the page, as questions (for example, "Paid Search bounces at 70%: which campaigns send this traffic, and what do their ads promise?").

## How the page performs

The script's tables for visits that start on the page and visits that view it, current against previous, with the comparison to other landing pages.

## How people arrive

The channel table and where views come from.

## What people do on the page

Time on page and scroll by device, how far readers get section by section (from the outline), the most clicked elements, rage and dead clicks, and forms. Add the heatmap fold summary if you used it.

## Where people go next

The next pages list, with the share who leave the site.

## By device and speed

The device table and Core Web Vitals.

## How the top results for "<keyword>" are built

Only with `--competitors`. Say where the results came from (the connector, Google in a browser and the location it showed, or web search, which isn't Google's ranking) and this page's rank. Then the comparison's search results table with what was skipped and why, its "Structure compared" and "Sections by topic" tables, and its signals. Quote headings only to show structure; leave out competitors' copy, claims, and prices.

## Notes

The page review's limits (for example, "read from fetched text, so positions on screen are approximate"), definitions that matter (from "What the numbers mean" in posthog-queries.md), the time zone, whether internal traffic is included, and every data note from the script. With `--competitors`, add the comparison script's data notes and any page that couldn't be read.
```

Leave out a section when its query returned nothing, and say why in Notes.

## When something looks broken

Put these first in the Summary and as the first recommendations, because they make the rest unreliable:

- **No time on page or scroll:** `$pageleave` isn't captured.
- **No clicks:** autocapture is off for the page or the project.
- **No conversions on a busy page:** the event name is wrong, the event stopped firing, or the page has no way to convert.
- **Days with no visits after steady visits:** the page moved without a redirect, broke, or lost its tracking. Name the dates.
