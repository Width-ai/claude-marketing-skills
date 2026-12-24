# LinkedIn Post from a Blog Post | Turn Blog Posts into Scheduled LinkedIn Posts with Claude

**Skill folder:** [`social/linkedin-post-from-blog/`](../../social/linkedin-post-from-blog/)

Give Claude a blog post, such as *"turn https://example.com/blog/pricing-guide into a LinkedIn post and schedule it for Tuesday at 9am"*, and it writes three LinkedIn drafts from different angles, with the link to the post in the first comment. You pick one, edit it if you like, and approve the time. Claude then schedules it through your social media scheduler (Ahrefs, Buffer, Typefully or Ordinal), or through LinkedIn's own scheduler in your browser.

Every draft uses only facts from the blog post. A script checks each one before you see it: the length, what shows before "see more", the link's place, hashtags, emojis, and every number against the blog post, so a figure that isn't in your post can't slip in. Nothing is scheduled until you say yes.

---

## What it's used for

- **Promoting a new blog post.** Turn each new post into a LinkedIn post the day it's published, or schedule it for the next good slot.
- **Getting more out of older posts.** Pick a post that still matters and give it a new angle on LinkedIn.
- **Keeping a posting schedule.** Fill your scheduler's queue with posts drawn from your blog, each checked against its source.
- **Posting for a person or a company.** Drafts are written as "I" for a personal profile or "we" for a company page.

## At a glance

| | |
|---|---|
| **Area** | [Social](../../social/) |
| **Works in** | Claude (web and desktop apps), Claude Code, the Claude API, and other agents that support Agent Skills. Scheduling needs a scheduler connector or a browser |
| **Use it by** | Asking in plain English, such as *"write a LinkedIn post from this blog post and schedule it"*, or naming the skill |
| **You provide** | The blog post (a URL, pasted text or a file), and when to post. Optionally, a few of your past LinkedIn posts so the drafts sound like you |
| **You get** | Three drafts to pick from, then a scheduled LinkedIn post with the link in the first comment |
| **Tools it uses** | A browser, web fetch or a download to read the post, code execution for the check script, and a scheduler connector (Ahrefs, Buffer, Typefully or Ordinal) or a browser signed in to LinkedIn |
| **Version** | 1.0.0 |

---

## How it works

```mermaid
flowchart TD
    A["Your blog post + when to post"] --> B["Read the full post"]
    B --> C["Write 3 drafts:<br/>the lesson, the sharp take, the takeaways"]
    C --> D["Check script:<br/>length, see more, link, numbers"]
    D --> E["Find your scheduler<br/>and LinkedIn account"]
    E --> F["You pick a draft,<br/>edit it, approve the time"]
    F --> G["Scheduled post +<br/>first comment with the link"]
```

### Step 1: Read the post

Claude gets the post's full text, not a summary: through your browser, by downloading the page and turning it into text with a small script, or through web fetch when it returns the whole article. If none of those work, it asks you to paste the post. It notes the main point, the key points, every number and what it measures, and any first-hand story or result. If your scheduler can list past posts, it also checks whether this post was already shared.

### Step 2: Write three drafts

Each draft takes a different angle, so you choose a direction rather than a wording:

| Angle | Opens with |
|---|---|
| The lesson | A specific moment, problem or result from the post, then what it taught |
| The sharp take | The post's most surprising or contrarian point, stated plainly |
| The takeaways | A one-line promise, then 3 to 5 points the reader can use |

When a post has no material for one of these, Claude swaps in another angle (a number, a question, or a common mistake) instead of stretching the post. Every draft has a hook that works in the first 140 characters, short paragraphs, and up to three hashtags. There are no emojis, no fake bold letters and no "comment YES" bait. The first comment gives one line on what the full post offers, then the link.

### Step 3: Check every draft

A script checks each draft and the first comment before you see them:

| Check | Rule |
|---|---|
| Length | Post up to 3,000 characters, comment up to 1,250, counted the way LinkedIn counts |
| "See more" | Shows what appears before the cut: about 140 characters on mobile, 210 on desktop |
| Link | Not in the post when it goes in the first comment, and the comment has the right URL |
| Numbers | Every number in the post and comment must appear in the blog post |
| Hashtags | Warns at more than three |
| Emojis and styled letters | Flags emojis (unless you want them) and Unicode "bold" text, which screen readers can't read |

### Step 4: You pick and approve

You get the three drafts with their character counts and what shows before "see more", the first comment, and the account, scheduler, date, time and time zone Claude plans to use. Pick a draft, ask for edits, and say yes to the final text and time. Nothing is scheduled without that yes. In a scheduled run with no one to approve, Claude saves a draft in your scheduler instead of scheduling it, unless your request says to schedule without review.

### Step 5: Schedule it

Claude uses the first route that works:

| Route | First comment with the link | Notes |
|---|---|---|
| Ahrefs (social media tools) | Yes, as an automatic comment | Connect your LinkedIn account in Ahrefs first |
| Buffer | Yes, on Buffer's paid plans | Can add an image if you ask |
| Typefully | If the connector offers a first-comment field | Scheduling needs publish access on the connection |
| Ordinal | If the connector offers a first-comment field | May go through your Ordinal approvals |
| LinkedIn's own scheduler, in Claude in Chrome or the desktop app's built-in browser | No | Personal profiles, or company pages you admin |

When the route can't schedule the comment, Claude asks whether to put the link at the end of the post, give you the comment to add when it goes live, or set up a scheduled task to add it. Afterwards it confirms the post is in the schedule and reports the account, time and post ID.

### What's in the skill folder

| File | What it holds | When Claude reads it |
|---|---|---|
| `SKILL.md` | The steps, the approval rule and the output | Every time the skill runs |
| `references/writing-the-post.md` | The angles, structure, rules, first comment format and an example | When writing the drafts |
| `references/schedulers.md` | How to pick a scheduler, notes for Ahrefs, Buffer, Typefully and Ordinal, LinkedIn's own scheduler step by step, and what to do about the first comment | When choosing the scheduler and scheduling |
| `scripts/check_post.py` | The check script | On every draft and on the final post |
| `scripts/html_to_text.py` | Turns a downloaded page into plain text | When the post is read by downloading it |

---

## Setup

Plan on about 10 minutes.

### 1. Install the skill

**Claude (web and desktop apps):** Download this repo (**Code → Download ZIP**), unzip it, and zip the `social/linkedin-post-from-blog` folder on its own. In Claude, go to **Customize → Skills**, click **+**, choose **Create skill → Upload a skill**, and upload the zip. Code execution must be on in **Settings → Capabilities**.

**Claude Code:** Copy the `linkedin-post-from-blog` folder into `~/.claude/skills/` for all your projects, or into `.claude/skills/` in one project.

**Skills CLI (Claude Code, Codex, Cursor, and other agents):**

```bash
npx skills add Width-ai/claude-marketing-skills --skill linkedin-post-from-blog --global
```

See [Installing a skill](../../README.md#installing-a-skill) for the Claude API and more options.

### 2. Connect a scheduler or a browser

Pick one:

- **A scheduler connector:** connect Buffer, Typefully, Ordinal or Ahrefs in Claude, then connect your LinkedIn profile or company page inside that tool. A scheduler is the only way to schedule the first comment automatically (Ahrefs, or Buffer on a paid plan).
- **A browser:** use Claude in Chrome, or the built-in browser in the Claude desktop app, signed in to LinkedIn. Claude fills in LinkedIn's own scheduler for you. If LinkedIn asks you to sign in, you do it yourself.

Without either, the skill still writes and checks the drafts, and you schedule the final post yourself.

### 3. Add your voice

The drafts sound like you when Claude has examples. At the start of the chat, or in a project file, give it three to five of your past LinkedIn posts, or a few lines on your style (for example, "short sentences, no hashtags, first person"). If your scheduler can list your past posts, Claude reads the recent ones on its own.

### 4. Test it

1. Start a new chat and send: *"Turn https://yourdomain.com/blog/your-post into a LinkedIn post. Save it as a draft, don't schedule it."*
2. In a minute or two you get three drafts with their character counts, the first comment, and the account and time Claude would use. Pick one.
3. Check that every number in the drafts is in your post, and that the draft shows up in your scheduler as a draft, not as a scheduled post.

### 5. Make it yours

- **Change the angles or the rules:** edit `references/writing-the-post.md`, for example to allow emojis, change the length range, or add an angle you use often.
- **Change the default time:** edit the "Time" section of `references/schedulers.md` (it proposes the next weekday at 9:00 in your time zone when you don't give one).
- **Change the link's place:** tell Claude "put the link in the post" in your request, or change the default in `SKILL.md`.

---

## Using it

| Ask for | What you get |
|---|---|
| *"Write a LinkedIn post from https://example.com/blog/post and schedule it for Thursday at 8am"* | Three drafts, then a scheduled post with the link in the first comment |
| *"Turn this post into a LinkedIn post for our company page"* (with the text pasted) | Drafts written as "we", scheduled on the page |
| *"Share our latest blog post on LinkedIn next week, link in the post"* | The link at the end of the post instead of the first comment |
| *"Just give me three LinkedIn drafts from this post, don't schedule anything"* | The checked drafts and comment in the chat |
| *"Save a LinkedIn draft from this post in Buffer"* | A draft in Buffer for you to finish there |

- Give your time zone and the account in your first message to skip a question.
- Ask for a different angle, a shorter version, or a stronger hook by name: *"make the sharp take shorter and open with the 42% figure"*.
- If a draft needs a fact the post doesn't have, add it to the post first. The skill won't put a number in a LinkedIn post that isn't in the blog post.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Claude doesn't use the skill | The skill is turned off in **Customize → Skills**, or the request doesn't match its description. Name it directly: *"Use the linkedin-post-from-blog skill to post about https://..."* |
| Claude asks you to paste the post | It couldn't read the page through a browser, a download or web fetch. Paste the text or attach the file |
| A number is flagged that you know is right | It isn't written the same way in the post (for example "half" in the post and "50%" in the draft). Use the post's own wording, or add the figure to the post |
| No scheduler is found | Your scheduler has no LinkedIn account connected, or its sign-in expired. Reconnect LinkedIn inside the scheduler |
| The first comment wasn't posted | The route can't schedule comments (LinkedIn's own scheduler, or a plan without the feature). Add the comment yourself, or ask for the link in the post |
| The post went out at the wrong hour | The time zone was wrong. LinkedIn uses your device's time zone for profiles and the admin's location for company pages; say your time zone in the request |
