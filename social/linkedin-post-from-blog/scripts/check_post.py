#!/usr/bin/env python3
"""Check a LinkedIn post draft and its first comment before they are scheduled.

Usage:
  python3 scripts/check_post.py --post post.txt [--comment comment.txt]
      [--source blog.txt] [--link URL] [--link-in comment|post]
      [--allow-emoji] [--json]

Checks:
  - length, counted the way LinkedIn counts (UTF-16 units): post 3,000, comment 1,250
  - what shows before "see more" (about 140 characters on mobile, 210 on desktop)
  - where the link is: only in the comment with --link-in comment (the default),
    only in the post with --link-in post
  - hashtags (more than 3 is a warning), emojis (an error unless --allow-emoji),
    and styled Unicode letters (fake bold or italic, which screen readers can't read)
  - every number in the post and comment against the blog post's text (--source)

Prints a report and exits with 1 when there is an error. Standard library only.
"""
import argparse
import json
import re
import sys

POST_LIMIT = 3000
COMMENT_LIMIT = 1250
FOLD_MOBILE = 140
FOLD_DESKTOP = 210
MAX_HASHTAGS = 3

URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.I)
HASHTAG_RE = re.compile(r"(?<![\w&])#\w+")
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]")
STYLED_RE = re.compile("[\U0001D400-\U0001D7FF]")
NUMBER_RE = re.compile(r"(?<![\w.])(\$?)(\d[\d,]*(?:\.\d+)?)(\s?%|\s?(?:k|m|bn|x)\b|\s(?:thousand|million|billion|percent)\b)?", re.I)


def units(text):
    """Length as LinkedIn counts it: UTF-16 code units."""
    return len(text.encode("utf-16-le")) // 2


def cut(text, n):
    """The first n UTF-16 units of text, without splitting a character."""
    out, used = [], 0
    for ch in text:
        size = 2 if ord(ch) > 0xFFFF else 1
        if used + size > n:
            break
        out.append(ch)
        used += size
    return "".join(out)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n").strip()


def numbers_in(text):
    """Numbers in the text, skipping links and hashtags. Returns (shown, core, kind)."""
    text = HASHTAG_RE.sub(" ", URL_RE.sub(" ", text))
    found = []
    for m in NUMBER_RE.finditer(text):
        dollar, core, unit = m.group(1), m.group(2).rstrip(",."), (m.group(3) or "").strip()
        core_plain = core.replace(",", "")
        if not core_plain:
            continue
        claim = bool(dollar or unit or "." in core_plain or (core_plain.isdigit() and int(core_plain) > 10))
        found.append((m.group(0).strip(), core_plain, "claim" if claim else "small"))
    return found


def in_source(core, source_plain):
    return re.search(r"(?<![\d.])" + re.escape(core) + r"(?!\d|\.\d)", source_plain) is not None


def check(post, comment, source, link, link_in, allow_emoji):
    errors, warnings = [], []
    report = {"post_length": units(post), "post_limit": POST_LIMIT}

    if not post:
        errors.append("The post is empty.")
    if units(post) > POST_LIMIT:
        errors.append(f"The post is {units(post)} characters; LinkedIn allows {POST_LIMIT}.")
    report["before_see_more_mobile"] = cut(post, FOLD_MOBILE)
    report["before_see_more_desktop"] = cut(post, FOLD_DESKTOP)
    report["first_three_lines"] = "\n".join(post.split("\n")[:3])

    post_links = URL_RE.findall(post)
    if link_in == "comment":
        if post_links:
            errors.append("The post has a link, but the link goes in the first comment: " + ", ".join(post_links))
        if comment is None:
            errors.append("No first comment was given, but the link goes in the first comment.")
    elif link and link not in post:
        errors.append(f"The link {link} isn't in the post.")

    if comment is not None:
        report["comment_length"] = units(comment)
        report["comment_limit"] = COMMENT_LIMIT
        if not comment:
            errors.append("The first comment is empty.")
        if units(comment) > COMMENT_LIMIT:
            errors.append(f"The comment is {units(comment)} characters; LinkedIn allows {COMMENT_LIMIT}.")
        if link_in == "comment" and link and link not in comment:
            errors.append(f"The link {link} isn't in the first comment.")

    tags = HASHTAG_RE.findall(post)
    report["hashtags"] = tags
    if len(tags) > MAX_HASHTAGS:
        warnings.append(f"{len(tags)} hashtags; keep it to {MAX_HASHTAGS} or fewer.")

    both = post + "\n" + (comment or "")
    emojis = sorted(set(EMOJI_RE.findall(both)) - {"\uFE0F", "\u200D"})
    if emojis and not allow_emoji:
        errors.append("Emojis found (" + " ".join(emojis) + "). Remove them, or run with --allow-emoji if the person's voice uses them.")
    if STYLED_RE.search(both):
        errors.append("Styled Unicode letters (fake bold or italic) found. Use plain text: screen readers and search can't read them.")

    if source is not None:
        source_plain = re.sub(r"(?<=\d),(?=\d)", "", source)
        missing = []
        for shown, core, kind in numbers_in(both):
            if not in_source(core, source_plain):
                missing.append({"number": shown, "kind": kind})
        report["numbers_not_in_source"] = missing
        claims = [m["number"] for m in missing if m["kind"] == "claim"]
        small = [m["number"] for m in missing if m["kind"] == "small"]
        if claims:
            errors.append("Numbers not found in the blog post: " + ", ".join(claims) + ". Use the post's own figures, or cut them.")
        if small:
            warnings.append("Small numbers not found in the blog post: " + ", ".join(small) + ". Fine if they only count things in this post (such as '3 lessons'); otherwise check them.")
    else:
        warnings.append("No --source given, so numbers weren't checked against the blog post.")

    report["errors"] = errors
    report["warnings"] = warnings
    return report


def main():
    ap = argparse.ArgumentParser(description="Check a LinkedIn post draft.")
    ap.add_argument("--post", required=True, help="Text file with the post")
    ap.add_argument("--comment", help="Text file with the first comment")
    ap.add_argument("--source", help="Text file with the blog post's text")
    ap.add_argument("--link", help="The blog post's URL, as it will be posted")
    ap.add_argument("--link-in", choices=["comment", "post"], default="comment")
    ap.add_argument("--allow-emoji", action="store_true")
    ap.add_argument("--json", action="store_true", help="Print the report as JSON")
    a = ap.parse_args()

    post = read(a.post)
    comment = read(a.comment) if a.comment else None
    source = read(a.source) if a.source else None
    r = check(post, comment, source, a.link, a.link_in, a.allow_emoji)

    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
    else:
        print(f"Post: {r['post_length']} of {r['post_limit']} characters")
        if "comment_length" in r:
            print(f"First comment: {r['comment_length']} of {r['comment_limit']} characters")
        print(f"Hashtags: {len(r['hashtags'])}")
        print("\nShown before 'see more' on mobile (about 140 characters):\n" + r["before_see_more_mobile"])
        print("\nShown before 'see more' on desktop (about 210 characters):\n" + r["before_see_more_desktop"])
        print("\nErrors:" + ("".join("\n- " + e for e in r["errors"]) if r["errors"] else " none"))
        print("Warnings:" + ("".join("\n- " + w for w in r["warnings"]) if r["warnings"] else " none"))
    sys.exit(1 if r["errors"] else 0)


if __name__ == "__main__":
    main()
