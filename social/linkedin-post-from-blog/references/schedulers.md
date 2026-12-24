# Scheduling the post

Read this in Step 5 of `SKILL.md`, and again when scheduling in Step 7. Connector tools change their names and fields, so read each tool's own description and input schema before calling it. The notes below say what to look for.

## Pick the scheduler

1. **List what's connected.** Look for a social media scheduler among the session's connectors: Ahrefs (its social media tools), Buffer, Typefully, Ordinal, or another one with a tool to create or schedule posts.
2. **Find a LinkedIn account in it.** Call its tool that lists channels, accounts or profiles, and keep only LinkedIn ones that are connected and whose sign-in hasn't expired. A scheduler with no LinkedIn account doesn't count.
3. **Choose.**
   - One scheduler with one LinkedIn account: use it, and name the account in the approval step.
   - Several accounts (a profile and a company page, or two schedulers): ask which one, in the same message as the drafts.
   - None: use LinkedIn's own scheduler in a browser (below).
   - No scheduler and no browser: give the person the final post and comment to schedule themselves, and stop.
4. **If the person names a scheduler** that isn't connected, say so in one line and use the next option. If a connector exists for it, say they can connect it.

## Time

- Use the time the person gave, in their time zone. If they gave none, use the scheduler's own next queue slot if it has one; otherwise propose the next weekday at 9:00 in their time zone. Either way, the approval step shows the exact date, time and time zone.
- Most APIs take ISO 8601 in UTC (for example `2026-12-22T14:00:00Z`). Convert from the person's time zone and check the date didn't shift.
- The time must be in the future. LinkedIn's own scheduler takes 10 minutes to 3 months ahead.

## Ahrefs

- **Accounts:** `social-media-channels`. Use a channel whose `channel_kind` is LinkedIn, `channel_status` is connected and `token_validity` is valid. If there's no LinkedIn channel, the person connects one in Ahrefs first.
- **Repeats:** `social-media-posts` lists scheduled and published posts. Search their text for the blog post's URL or title.
- **Schedule:** `social-media-post-create` with `channel_ids`, `text_content`, `timing: "scheduled"` and `scheduled_at` (UTC). Put the first comment in `auto_comment`: Ahrefs posts it after the post goes out.
- **Draft instead:** `timing: "draft"`.
- Text only: there's no image field.

## Buffer

- **Accounts:** the tool that lists channels. Use a LinkedIn channel (profile or page).
- **Repeats:** list the channel's scheduled and sent posts, and search for the blog URL.
- **Schedule:** the create-post tool, with the scheduling mode set to a custom date and time, or to the next queue slot.
- **First comment:** Buffer can schedule a LinkedIn first comment on its paid plans. Use the tool's first-comment field if it has one. If it doesn't, or the plan doesn't allow it, follow "When the scheduler can't post the comment" below.
- **Draft instead:** save it as a draft or an idea.
- Images: allowed. Add the post's featured image only if the person asked for it.

## Typefully

- **Accounts:** list the social sets and use one with LinkedIn connected.
- **Repeats:** list drafts, the queue and published posts.
- **Schedule:** create a draft with the LinkedIn content, then set its publish time (`publish_at` or the field the tool names). Scheduling needs publish access on the connection.
- **First comment:** use a first-comment or reply field for LinkedIn if the tool has one; otherwise follow the section below.
- **Draft instead:** create the draft without a publish time.

## Ordinal

- **Accounts:** the workspace context tool lists the LinkedIn profiles and pages.
- **Repeats:** list posts and search for the blog URL.
- **Schedule:** create the post for LinkedIn, then schedule it with the tool that schedules or manages posts. Ordinal may route it through approvals; say so if it does.
- **First comment:** if the comments tool can only comment on published posts, follow the section below.
- **Draft instead:** create the post without scheduling it, or save it as an idea.

## Other schedulers

Read the tool list for: a way to list LinkedIn accounts, a way to create a post with a future time, a first-comment field, and a draft option. Use them the same way. Never guess a field the schema doesn't have.

## LinkedIn's own scheduler, in a browser

Use Claude in Chrome or the Claude desktop app's built-in browser, whichever the session has, in a new tab. The person must already be signed in to LinkedIn there. If LinkedIn asks for a sign-in, they do it themselves. Never type a password.

Labels below are LinkedIn's at the time of writing. Read the page and follow what it shows.

**Personal profile:**

1. Go to `https://www.linkedin.com/feed/` and click **Start a post**.
2. Type the post exactly as approved, keeping the blank lines. Check the composer shows the whole text.
3. Click the **clock** icon next to the Post button.
4. Pick the date and time, then click **Next**. LinkedIn uses the device's time zone for profiles.
5. Check the date and time shown above the post, then click **Schedule**. This is the step that can't be undone from here: only click it after the person approved (Step 6 in `SKILL.md`).

**Company page** (the person must be a super admin or content admin):

1. Open the page's admin view, go to **Page posts**, and click **Start a post**.
2. Same as steps 2 to 5 above. LinkedIn bases a page's scheduled time on the admin's location.

**Check it:** click **Start a post**, then the clock icon, then **View all scheduled posts**, and confirm the post and time are listed. Close the composer without posting anything else.

## When the scheduler can't post the comment

LinkedIn's own scheduler, and some connectors, can't schedule a first comment. Offer these, in one message, and do what the person picks:

1. **Put the link at the end of the post** instead. Rerun the check script with `--link-in post`.
2. **The person adds the comment** when the post goes live. Give them the comment text and the time.
3. **A scheduled task adds it.** Only if this session can create scheduled tasks and the task will be able to reach the browser where LinkedIn is signed in: create one for about 5 minutes after the post time that opens the post on LinkedIn and adds the approved comment. Say that it only works if the computer and browser are on at that time.

## After scheduling

- Confirm it worked from the tool's response (a post ID and a scheduled time) or by listing scheduled posts. Never report a post as scheduled without one of these.
- Report the account, the date and time with time zone, how the first comment will go out, and the post ID or the link to the scheduler's calendar if the tool returned one.
- If the call failed, say what the error was. Don't retry a create call blindly: list the scheduled posts first, so a retry doesn't make a duplicate.
