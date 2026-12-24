#!/usr/bin/env python3
"""Turn a saved blog post page into plain text for check_post.py.

Usage:
  python3 scripts/html_to_text.py post.html > blog.txt

Prints the title, the canonical URL (if the page has one) and the article text,
one paragraph or list item per line. Reads the <article> element if there is
one, then <main>, then the whole body, and skips scripts, styles, navigation,
headers, footers, forms and asides. Standard library only.
"""
import re
import sys
from html.parser import HTMLParser

SKIP = {"script", "style", "noscript", "template", "svg", "nav", "header", "footer", "form", "aside", "iframe", "button", "select"}
SKIP_ROLES = {"navigation", "banner", "contentinfo", "complementary", "search"}
BLOCK = {"p", "div", "section", "article", "main", "li", "ul", "ol", "table", "tr", "br", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "figcaption", "pre", "dd", "dt"}
VOID = {"br", "img", "hr", "meta", "link", "input", "source", "wbr", "area", "base", "col", "embed", "track"}


class Extractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # (tag, skipping) for open elements
        self.parts = {"article": [], "main": [], "body": []}
        self.inside = {"article": 0, "main": 0}
        self.title, self.canonical, self.in_title = "", "", False

    def skipping(self):
        return any(s for _, s in self.stack)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical = a.get("href") or ""
        if tag in VOID:
            if tag == "br":
                self.text("\n")
            return
        skip = tag in SKIP or (a.get("role") or "").lower() in SKIP_ROLES or a.get("aria-hidden") == "true"
        self.stack.append((tag, skip))
        if tag in self.inside:
            self.inside[tag] += 1
        if tag in BLOCK:
            self.text("\n")
        if tag == "li" and not self.skipping():
            self.text("- ")
        if tag in ("td", "th"):
            self.text(" | ")

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag in VOID:
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break
        if tag in self.inside and self.inside[tag]:
            self.inside[tag] -= 1
        if tag in BLOCK:
            self.text("\n")

    def handle_data(self, data):
        if self.in_title:
            self.title += data
            return
        self.text(data)

    def text(self, s):
        if self.skipping():
            return
        self.parts["body"].append(s)
        for k in ("article", "main"):
            if self.inside[k]:
                self.parts[k].append(s)


def tidy(chunks):
    lines = []
    for line in "".join(chunks).replace("\u200b", "").replace("\u200d", "").split("\n"):
        line = re.sub(r"[ \t\xa0]+", " ", line).strip()
        if line and line not in ("-", "|"):
            lines.append(line)
    return "\n".join(lines)


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 scripts/html_to_text.py post.html")
    with open(sys.argv[1], encoding="utf-8", errors="replace") as f:
        html = f.read()
    p = Extractor()
    p.feed(html)
    body = ""
    for k in ("article", "main", "body"):
        body = tidy(p.parts[k])
        if len(body.split()) >= 150:
            break
    out = []
    if p.title.strip():
        out.append("Title: " + re.sub(r"\s+", " ", p.title).strip())
    if p.canonical:
        out.append("URL: " + p.canonical)
    out.append("")
    out.append(body)
    print("\n".join(out))


if __name__ == "__main__":
    main()
