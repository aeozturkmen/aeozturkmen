#!/usr/bin/env python3
"""Pull profile content from ahmeterenozturkmen.com/en/ into README.md.

Only the blocks between <!-- SITE:<NAME>:START --> and <!-- SITE:<NAME>:END -->
are rewritten; everything else in the README is left as-is. Standard library only.
"""
import html
import re
import sys
import urllib.request
from pathlib import Path

SITE = "https://ahmeterenozturkmen.com"
PAGE = f"{SITE}/en/"
README = Path(__file__).resolve().parent.parent / "README.md"


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "github-profile-readme-sync"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def text(fragment: str) -> str:
    fragment = re.sub(r"<!--.*?-->", "", fragment, flags=re.S)
    fragment = re.sub(r"<[^>]+>", "", fragment)
    return re.sub(r"\s+", " ", html.unescape(fragment)).strip()


def section(page: str, sec_id: str) -> str:
    m = re.search(rf'<section[^>]*id="{sec_id}"(.*?)</section>', page, re.S)
    if not m:
        raise ValueError(f"section #{sec_id} not found")
    return m.group(1)


def md(s: str) -> str:
    return s.replace("|", "\\|")


def build(page: str) -> dict:
    role = text(re.search(r'<p class="cover__role">(.*?)</p>', page, re.S).group(1))
    lead = text(re.search(r'<p class="cover__lead">(.*?)</p>', page, re.S).group(1))

    facts = re.findall(r"<dt>(.*?)</dt><dd>(.*?)</dd>", section(page, "biyografi"), re.S)
    about = [f"**{role}**", "", lead, ""]
    about += [f"- **{text(k)}:** {text(v)}" for k, v in facts]
    about += ["", f"→ Full biography: [ahmeterenozturkmen.com]({PAGE})"]

    ms = re.findall(r"<time>(.*?)</time><h3>(.*?)</h3><p>(.*?)</p>", section(page, "kilometre"), re.S)
    milestones = ["| Year | Milestone | Details |", "|---|---|---|"]
    milestones += [f"| **{text(y)}** | {md(text(t))} | {md(text(d))} |" for y, t, d in reversed(ms)]
    milestones += ["", f"→ [Career on ahmeterenozturkmen.com]({SITE}/en/career/)"]

    talks = re.findall(
        r'<article class="talk".*?<time>(.*?)</time><h3>(.*?)</h3><p[^>]*>(.*?)</p>',
        section(page, "sahne"), re.S)
    stage = ["| When | Event | Where |", "|---|---|---|"]
    stage += [f"| {text(w)} | **{md(text(e))}** | {md(text(p))} |" for w, e, p in talks]
    stage += ["", f"→ [All talks and events]({SITE}/en/stage/)"]

    news = re.findall(r'<a class="grid news[^"]*" href="([^"]+)".*?<h3>(.*?)</h3><span>(.*?)</span>',
                      section(page, "basin"), re.S)
    press = [f"- [{text(t)}]({html.unescape(u)}) — {text(d).replace('↗', '').strip()}" for u, t, d in news]
    press += ["", f"→ [Press page]({SITE}/en/press/)"]

    out = {"ABOUT": about, "MILESTONES": milestones, "STAGE": stage, "PRESS": press}
    if len(ms) < 3 or len(talks) < 3 or not news:
        raise ValueError(f"suspiciously little content parsed: {len(ms)} milestones, "
                         f"{len(talks)} talks, {len(news)} press items")
    return {k: "\n".join(v) for k, v in out.items()}


def main() -> int:
    blocks = build(fetch(PAGE))
    readme = README.read_text(encoding="utf-8")
    for name, body in blocks.items():
        pat = re.compile(rf"(<!-- SITE:{name}:START -->\n)(?:.*?\n)?(<!-- SITE:{name}:END -->)", re.S)
        if not pat.search(readme):
            print(f"marker SITE:{name} missing in README", file=sys.stderr)
            return 1
        readme = pat.sub(lambda m: m.group(1) + body + "\n" + m.group(2), readme)
    README.write_text(readme, encoding="utf-8")
    print("README synced from", PAGE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
