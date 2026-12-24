---
name: linkedin-post-from-blog
description: >
  Turns a blog post into a LinkedIn post and schedules it. Reads the post from
  a URL, pasted text or a file, writes three drafts from different angles using
  only facts from the post, and puts the link in the first comment. A script
  checks length, what shows before "see more", hashtags, emojis, and every
  number against the blog post. After the person picks a draft and approves
  the time, it schedules the post through a connected scheduler (Ahrefs,
  Buffer, Typefully, Ordinal) or LinkedIn's own scheduler in the browser. Use
  when someone asks to turn a blog post or article into a LinkedIn post, share
  or promote a post on LinkedIn, write a LinkedIn post from a URL, or schedule
  a LinkedIn post about a blog post.
metadata:
  version: "1.0.0"
---

# LinkedIn Post from a Blog Post

Turn one blog post into a LinkedIn post the person approves, then schedule it. A good result has a hook that works in the first 140 characters, uses only facts from the blog post, sounds like the account that posts it, and goes out at the approved time with the link in the first comment.

## Inputs

Use what's in the conversation and attached files first. Ask for anything required that's still missing in one message.

| Input | Required | If missing |
|---|---|---|
| The blog post: a URL, pasted text, or a file | Yes | Ask for it |
| The LinkedIn account: a personal profile or a company page | Yes | Take it from the scheduler's account list (Step 5); ask only if there are several |
| When to post | No | The scheduler's next queue slot, or the next weekday at 9:00 in the person's time zone, shown for approval |
| The person's time zone | Yes, to schedule | Ask with the drafts |
| Voice: past LinkedIn posts, a style guide, or "write it as me" notes | No | Read recent posts from the scheduler if it can list them; otherwise write in a plain, direct voice |
| Link placement | No | The first comment. Put it in the post only if the person asks |
| Hashtags, emojis, UTM tags, an image | No | Up to three hashtags; no emojis, UTM tags or image unless asked |

## Process

### 1. Read the blog post

- Get the article's full text, not a summary: the title, the author, the date, the headings and the body, without the navigation, sign-up boxes and related posts. For a URL, use the first route that works:
  1. **A browser** (Claude in Chrome or the built-in browser): open the page and read its text.
  2. **A shell with internet access:** download the page (`curl -sL "<URL>" -o post.html`) and run `python3 scripts/html_to_text.py post.html > blog.txt`.
  3. **Web fetch,** if it returns the article itself. Some web fetch tools return a summary instead, which isn't enough to check numbers against.
  4. Otherwise, ask the person to paste the text or attach the file.
- Save the article text to `blog.txt` in the working folder. The check script needs it.
- Note the canonical URL to link to (the URL as given, without tracking parameters unless the person wants them).
- Pull out: the main point in one sentence, 3 to 5 key points, every number with what it measures, any first-hand story or result, and the post's own call to action.

### 2. Check for a repeat

If a scheduler is connected and can list scheduled or published posts, search them for the blog post's URL or title. If a post about it already went out or is scheduled, tell the person when and ask whether to continue.

### 3. Write three drafts

Read `references/writing-the-post.md`, then write three drafts from three different angles (by default: the lesson, the sharp take, and the takeaways), or as many as the person asks for. For each draft, write the same first comment: one or two sentences on what the full post gives the reader, then the link.

- Write as the account that will post: "I" for a personal profile in the person's voice, "we" for a company page.
- Every fact comes from the blog post. Never add statistics, results, quotes, names or claims that aren't in it.

### 4. Check every draft

Save each draft and the comment to files, and run:

```bash
python3 scripts/check_post.py --post draft-1.txt --comment comment.txt --source blog.txt --link "<blog URL>"
```

Add `--link-in post` when the link goes in the post, and `--allow-emoji` only when the person wants emojis. Fix every error and run it again. A warning about small numbers is fine when the number only counts things in the post ("3 lessons"). If the session can't run code, do the same checks by hand: length, the first 140 characters, the link's place, and every number against the blog post.

### 5. Find the scheduler and the account

Read `references/schedulers.md` and pick the route:

1. A connected scheduler with a LinkedIn account: Ahrefs, Buffer, Typefully, Ordinal, or another one with a scheduling tool.
2. With no scheduler, LinkedIn's own scheduler in Claude in Chrome or the built-in browser, in a new tab, with the person already signed in to LinkedIn.
3. With neither, the person schedules it themselves from the final text.

Note whether the route can post the first comment. If it can't, list the options from `references/schedulers.md` (link in the post, the person adds the comment, or a scheduled task adds it) in the next step. If there are several LinkedIn accounts, ask which one in the next step.

### 6. Show the drafts and get approval

Reply with:

1. The three drafts, each with its angle name, its character count, and a line saying what shows before "see more" on mobile.
2. The first comment.
3. The account, the scheduler, the date, time and time zone, and how the first comment will go out.
4. One question: which draft, any edits, and whether the time and account are right.

Apply any edits, rerun the check script on the final version, and show the final post if it changed. Then get a clear yes to schedule that exact text at that exact time. Scheduling publishes to LinkedIn as the person or their company, so never schedule without that yes.

**When no one can approve** (a scheduled run, or the person said they'll check back later): save the best-fitting draft as a draft in the scheduler instead of scheduling it (with no scheduler, leave it in the chat), unless the person's request says to schedule without review, and say which angle you picked and why.

### 7. Schedule it

Follow the route's steps in `references/schedulers.md`. Convert the time to the format the tool needs (usually UTC), schedule the post and the first comment, then confirm it from the tool's response or the list of scheduled posts.

## Output

In the chat:

1. **Scheduled:** the account, the date and time with time zone, and the scheduler.
2. **The post** as scheduled, and **the first comment** with how it goes out.
3. The post ID or the scheduler's link, if the tool returned one.

If it was saved as a draft or handed to the person, say so plainly instead of "scheduled".

## Quality checks

Before asking for approval, and again before scheduling, confirm:

- The check script reports no errors for the final post and comment.
- The hook makes sense and pulls on its own within the first 140 characters.
- Every number, name and result is in the blog post, and nothing was invented.
- The post has no link when the link goes in the first comment, and the comment has the right URL.
- The voice fits the account: no "I" for a company page, and no first-hand claims the blog post doesn't support.
- The date, time and time zone are the ones the person approved, and the time is in the future.
- Nothing is reported as scheduled without a post ID or a listing that shows it.

## Reference files

Read each file only when the step that needs it comes up.

| File | Read it when |
|---|---|
| `references/writing-the-post.md` | Writing the drafts (Step 3) |
| `references/schedulers.md` | Choosing the scheduler and scheduling (Steps 5 and 7) |
| `scripts/check_post.py` | Checking each draft and the final post (Steps 4 and 6) |
| `scripts/html_to_text.py` | Turning a downloaded page into `blog.txt` (Step 1) |
