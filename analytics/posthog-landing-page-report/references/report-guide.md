# Writing the report

Read this after the script runs. The report states what happened on the site's landing pages; it doesn't recommend changes unless the person asks.

## Rules

- **Every number comes from the script,** with its period. Don't add, average, or estimate anything by hand.
- **Say "beyond normal variation" only when the script does.** It uses a 95% test, and for traffic it also needs a change of 20% or more, because daily traffic swings more than a simple count test assumes.
- **Describe, don't diagnose.** "Traffic to /lp/google-ads-demo rose from 600 to 1,500 sessions, 85% of it from paid search" is a finding. "The new ad campaign worked" is a guess unless the person told you a campaign started. If they did, say the dates line up.
- **Conversions belong to the landing page,** not the page where the conversion happened. Say so once.
- **Small pages are noisy.** The script lists pages with at least 30 sessions (`--min-sessions`). Don't call out a page with few sessions as a winner or loser.

## Structure

Save the report as `landing-page-reports/<YYYY-MM-DD>-landing-pages.md`, dated the day it's written.

```markdown
# Landing page report: <site>

**Period:** <start> to <end>  **Compared with:** <start> to <end>
**Conversion:** <what counts, such as the demo_requested event>  **Source:** PostHog project <name>, <connector or SQL editor export>

## Summary

3 to 5 bullets with numbers: total sessions and conversion rate against before, and the biggest movements from "What stands out".

## Overview

The overview table from the script: sessions, visitors, bounce rate, time per session, pages per session, converted sessions, and conversion rate, current against previous.

## Landing pages

The landing page table from the script, top pages by sessions, and the top channels for each.

## Channels

The channel table: sessions, share, change, and conversion rate by channel.

## What stands out

The script's lists, in plain words, most important first:
- tracking problems (no conversions, days with none, busy pages with none)
- traffic up and down
- conversion rate up and down
- pages converting clearly above or below the rest
- bounce rate up and down
- new and gone landing pages

For each item: the page, the numbers before and after, and anything in the data that explains it (a channel that grew, a campaign that started). Leave out lists the script left empty.

## Notes

Definitions that matter for reading the numbers (from the "What the numbers mean" table in posthog-queries.md), the time zone, whether internal traffic is included, and every data note from the script.
```

## When something looks broken

Put these first in "What stands out", because they make the rest of the report unreliable:

- **No conversions at all:** the event name may be wrong, or the event stopped firing. Check the event list for a renamed event.
- **Days with no conversions after steady conversions:** tracking likely broke on the first of those days. Name the dates.
- **A busy page with no conversions:** the page may have no way to convert, or its form may send a different event.
- **Many sessions with no landing page:** sessions without a pageview, often from server-side events or a mobile app in the same project.
- **Gone pages:** the page may have moved without a redirect. Check whether a new page with similar traffic appeared.
