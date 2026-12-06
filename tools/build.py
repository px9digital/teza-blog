"""Build teza.blog into _site/.

Posts: content/posts/YYYY-MM-DD-some-title.md with a small header:
---
title: My post title
date: 2026-12-06
tags: linux, cloud
---
Markdown body...

Old WordPress posts (2020-2023) live in content/archive/posts_old.json.
Run locally:  python tools/build.py   then open _site/index.html via any static server.
"""
import html
import json
import os
import re
import shutil
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_DIR = os.path.join(ROOT, "content", "posts")
OLD_JSON = os.path.join(ROOT, "content", "archive", "posts_old.json")
SITE = os.path.join(ROOT, "_site")
TITLE = "Teza's tech notes"
TAGLINE = "Linux, cloud, security and beyond"
DOMAIN = "teza.blog"


# ------------------------------------------------------------------ Markdown (small, no dependencies)
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*([^*]+)\*(?![*\w])", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*)\)", r'<a href="\2">\1</a>', t)
    return t


def md_to_html(md):
    out = []
    md = md.replace("\r\n", "\n").strip()
    # fenced code blocks first
    parts = re.split(r"^```[a-zA-Z0-9]*\n(.*?)^```\s*$", md, flags=re.S | re.M)
    for i, part in enumerate(parts):
        if i % 2 == 1:
            out.append(f"<pre><code>{html.escape(part.rstrip())}</code></pre>")
            continue
        for block in re.split(r"\n\s*\n", part.strip()):
            if not block.strip():
                continue
            lines = block.strip().split("\n")
            h = re.match(r"^(#{2,4}) (.+)$", lines[0])
            if h and len(lines) == 1:
                lvl = len(h.group(1))
                out.append(f"<h{lvl}>{inline(h.group(2))}</h{lvl}>")
            elif all(re.match(r"^[-*] ", l) for l in lines):
                out.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in lines) + "</ul>")
            elif all(re.match(r"^\d+\. ", l) for l in lines):
                out.append("<ol>" + "".join(f"<li>{inline(re.sub(r'^\d+\. ', '', l))}</li>" for l in lines) + "</ol>")
            elif all(l.startswith(">") for l in lines):
                out.append("<blockquote><p>" + "<br>".join(inline(l.lstrip("> ")) for l in lines) + "</p></blockquote>")
            else:
                out.append("<p>" + "<br>".join(inline(l) for l in lines) + "</p>")
    return "\n".join(out)


def read_post(path):
    text = open(path, encoding="utf-8").read()
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if not m:
        raise SystemExit(f"{path}: missing the --- header block")
    meta = dict(re.findall(r"^(\w+):\s*(.*)$", m.group(1), re.M))
    for key in ("title", "date"):
        if key not in meta:
            raise SystemExit(f"{path}: header needs '{key}:'")
    if meta.get("draft", "").lower() in ("true", "yes"):
        return None
    name = os.path.splitext(os.path.basename(path))[0]
    slug = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", name)
    return {"title": meta["title"].strip(), "date": meta["date"].strip(), "slug": slug,
            "tags": [t.strip() for t in meta.get("tags", "").split(",") if t.strip()],
            "html": md_to_html(m.group(2))}


# ------------------------------------------------------------------ helpers
def fmt(d):
    y, m, dd = map(int, d.split("-"))
    return f"{dd} {date(y, m, dd):%B %Y}"


def url_of(p):
    y, m, d = p["date"].split("-")
    return f"/index.php/{y}/{m}/{d}/{p['slug']}/"


def plain(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def excerpt(p, n=220):
    t = plain(p["html"])
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def tags_html(p):
    return "".join(f'<span class="tag">#{html.escape(t)}</span>' for t in p["tags"])


def minutes(p):
    return max(1, round(len(plain(p["html"]).split()) / 220))


CSS = """
:root{--fg:#1b2130;--muted:#5d6878;--accent:#2f5bea;--bg:#fafbfd;--card:#fff;--soft:#eef2f8;--line:#e5e9f0;--code:#0f172a;--max:720px}
@media (prefers-color-scheme:dark){:root{--fg:#e7eaf0;--muted:#9ba5b4;--accent:#7aa2ff;--bg:#0e1218;--card:#141a22;--soft:#1b232e;--line:#252e3a;--code:#0a0e14}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--fg);font:18px/1.75 Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline;text-underline-offset:3px}
.col{max-width:var(--max);margin:0 auto;padding:0 22px}
.top{background:linear-gradient(135deg,#0f172a 0%,#1e3a8a 60%,#4c1d95 100%);color:#fff}
.bar{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:20px 0;flex-wrap:wrap}
.brand{color:#fff;font-weight:800;font-size:20px;display:flex;align-items:center;gap:10px}.brand:hover{text-decoration:none}
.logo{width:32px;height:32px;border-radius:9px;background:rgba(255,255,255,.16);display:grid;place-items:center;font-size:15px}
.bar nav a{color:rgba(255,255,255,.82);margin-left:18px;font-size:15px;font-weight:500}.bar nav a:hover{color:#fff;text-decoration:none}
.hero{padding:30px 0 46px}.hero h1{font-size:38px;line-height:1.15;margin:0 0 12px;letter-spacing:-.02em}
.hero p{margin:0;color:rgba(255,255,255,.8);font-size:18px}
.hero-tags{margin-top:12px}
.hero .meta{color:rgba(255,255,255,.75);font-size:15px}.hero .tag{background:rgba(255,255,255,.14);color:#fff}
main{padding:40px 0 10px}
.feed article{padding:30px 0;border-bottom:1px solid var(--line)}.feed article:first-child{padding-top:6px}
.feed time{color:var(--muted);font-size:14px;letter-spacing:.02em}
.feed h2{font-size:26px;line-height:1.3;margin:6px 0 10px;letter-spacing:-.01em}.feed h2 a{color:var(--fg)}.feed h2 a:hover{color:var(--accent);text-decoration:none}
.feed p{margin:0 0 12px;color:var(--muted);font-size:17px}
.more{font-weight:600;font-size:15.5px}
.tag{display:inline-block;background:var(--soft);color:var(--muted);border-radius:999px;padding:1px 11px;margin:0 6px 6px 0;font-size:13px;font-weight:500}
.post{font-size:18.5px}.post h2{font-size:25px;line-height:1.3;margin:1.8em 0 .5em}.post h3{font-size:21px;margin:1.6em 0 .4em}
.post p{margin:0 0 1.15em}.post ul,.post ol{padding-left:1.3em;margin:0 0 1.2em}.post li{margin:.35em 0}
.post img{max-width:100%;height:auto;border-radius:10px}
.post blockquote{margin:1.4em 0;padding:6px 20px;border-left:4px solid var(--accent);background:var(--soft);border-radius:0 10px 10px 0}
code{background:var(--soft);padding:2px 6px;border-radius:5px;font-size:.86em;font-family:"JetBrains Mono",Consolas,Menlo,monospace}
pre{background:var(--code);color:#e5e7eb;padding:18px 20px;border-radius:12px;overflow:auto;font-size:14.5px;line-height:1.6}pre code{background:none;padding:0;color:inherit}
.next-prev{margin:46px 0 0;border-top:1px solid var(--line)}
.next-prev a{display:block;padding:18px 0;border-bottom:1px solid var(--line);color:var(--fg);font-weight:600}
.next-prev small{display:block;color:var(--muted);font-weight:500;font-size:13.5px;margin-bottom:2px}
.year{margin:38px 0 6px;font-size:14px;color:var(--muted);text-transform:uppercase;letter-spacing:.1em;font-weight:700}
.list{list-style:none;padding:0;margin:0}.list li{padding:10px 0;border-bottom:1px solid var(--line)}
.list time{display:block;color:var(--muted);font-size:13.5px}.list a{color:var(--fg);font-weight:500}
.pager{display:flex;justify-content:space-between;margin:34px 0 0;font-weight:600}
footer{margin:56px 0 0;border-top:1px solid var(--line)}footer .col{padding-top:24px;padding-bottom:44px;color:var(--muted);font-size:14px}
@media (max-width:600px){body{font-size:17px}.hero h1{font-size:29px}.feed h2{font-size:22px}.bar nav a{margin:0 16px 0 0}}
"""

FAVICON = ("data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22>"
           "<rect width=%22100%22 height=%22100%22 rx=%2222%22 fill=%22%231e3a8a%22/><text x=%2250%22 y=%2268%22 "
           "font-size=%2256%22 text-anchor=%22middle%22 fill=%22white%22 font-family=%22Arial%22 font-weight=%22bold%22>T</text></svg>")


def page(title, body, desc, hero, canonical):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="https://{DOMAIN}{canonical}">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self' data: https:; style-src 'self' 'unsafe-inline'; script-src 'none'; base-uri 'self'; form-action 'none'">
<meta name="referrer" content="strict-origin-when-cross-origin">
<link rel="stylesheet" href="/style.css"><link rel="alternate" type="application/rss+xml" title="{TITLE}" href="/feed.xml">
<link rel="icon" href="{FAVICON}">
</head><body>
<div class="top"><div class="col">
<div class="bar"><a class="brand" href="/"><span class="logo">T</span>{TITLE}</a>
<nav><a href="/">Home</a><a href="/archive/">Archive</a><a href="/about/">About</a></nav></div>
{hero}
</div></div>
<main><div class="col">{body}</div></main>
<footer><div class="col">&copy; {date.today().year} Teza Wynn Htut &middot; {TAGLINE} &middot; <a href="/feed.xml">RSS</a></div></footer>
</body></html>"""


def write(rel, content):
    d = os.path.join(SITE, rel.strip("/"))
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(content)


def main():
    posts = []
    for p in json.load(open(OLD_JSON, encoding="utf-8")):
        p["title"] = html.unescape(p["title"])
        p["html"] = re.sub(r"<img(?![^>]*\ssrc=)[^>]*>", "", p["html"])
        p["html"] = re.sub(r"<figure[^>]*>\s*</figure>", "", p["html"])
        posts.append(p)
    for name in sorted(os.listdir(POSTS_DIR)):
        if name.endswith(".md"):
            p = read_post(os.path.join(POSTS_DIR, name))
            if p:
                posts.append(p)
    posts.sort(key=lambda p: p["date"], reverse=True)

    shutil.rmtree(SITE, ignore_errors=True)
    os.makedirs(SITE)
    open(os.path.join(SITE, "style.css"), "w", encoding="utf-8").write(CSS.strip() + "\n")
    if os.path.isdir(os.path.join(ROOT, "content", "images")):
        shutil.copytree(os.path.join(ROOT, "content", "images"), os.path.join(SITE, "images"))

    # post pages
    for i, p in enumerate(posts):
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        hero = (f'<div class="hero"><h1>{html.escape(p["title"])}</h1>'
                f'<div class="meta">{fmt(p["date"])} &middot; {minutes(p)} min read</div>'
                f'<div class="hero-tags">{tags_html(p)}</div></div>')
        links = ""
        if newer:
            links += f'<a href="{url_of(newer)}"><small>Newer post</small>{html.escape(newer["title"])}</a>'
        if older:
            links += f'<a href="{url_of(older)}"><small>Older post</small>{html.escape(older["title"])}</a>'
        body = f'<article class="post">{p["html"]}</article><div class="next-prev">{links}</div>'
        write(url_of(p), page(f'{p["title"]} | {TITLE}', body, excerpt(p, 155), hero, url_of(p)))

    # home: single-column feed, 10 per page
    per = 10
    pages = [posts[i:i + per] for i in range(0, len(posts), per)]
    for n, chunk in enumerate(pages, 1):
        items = "".join(
            f'<article><time>{fmt(p["date"])} &middot; {minutes(p)} min read</time>'
            f'<h2><a href="{url_of(p)}">{html.escape(p["title"])}</a></h2>'
            f'<p>{html.escape(excerpt(p))}</p><div>{tags_html(p)}</div>'
            f'<a class="more" href="{url_of(p)}">Read more &rarr;</a></article>' for p in chunk)
        prev_link = "" if n == 1 else f'<a href="{"/" if n == 2 else f"/page/{n - 1}/"}">&larr; Newer posts</a>'
        next_link = "" if n == len(pages) else f'<a href="/page/{n + 1}/">Older posts &rarr;</a>'
        body = f'<div class="feed">{items}</div><div class="pager"><span>{prev_link}</span><span>{next_link}</span></div>'
        hero = ('<div class="hero"><h1>Notes from building things in the cloud.</h1>'
                '<p>Linux, networking, cloud, security and automation. Practical write-ups of what worked, '
                'what broke and what I learned.</p></div>')
        content = page(TITLE if n == 1 else f"{TITLE} - page {n}", body, TAGLINE, hero, "/" if n == 1 else f"/page/{n}/")
        if n == 1:
            open(os.path.join(SITE, "index.html"), "w", encoding="utf-8").write(content)
        else:
            write(f"/page/{n}/", content)

    # archive
    items, year = [], None
    for p in posts:
        y = p["date"][:4]
        if y != year:
            items.append(("</ul>" if year else "") + f'<div class="year">{y}</div><ul class="list">')
            year = y
        items.append(f'<li><time>{fmt(p["date"])}</time><a href="{url_of(p)}">{html.escape(p["title"])}</a></li>')
    items.append("</ul>")
    write("/archive/", page(f"Archive | {TITLE}", "".join(items), "All posts",
                            f'<div class="hero"><h1>Archive</h1><p>{len(posts)} posts since 2020</p></div>', "/archive/"))

    about = ("<article class=\"post\"><p>Hi, I'm Teza. I'm a cloud and infrastructure engineer based in Auckland, New Zealand.</p>"
             "<p>I started out in networking and Linux, and these days I spend most of my time on cloud platforms, "
             "infrastructure as code, CI/CD, security and keeping costs under control. Outside of that I build games "
             "and side projects, and run them on Kubernetes so I can learn by doing.</p>"
             "<p>This blog is where I write things down: fixes for errors I hit, how I set things up, and lessons I'd "
             "rather not learn twice. If one of these posts saved you an hour, it did its job.</p></article>")
    write("/about/", page(f"About | {TITLE}", about, "About Teza", '<div class="hero"><h1>About</h1></div>', "/about/"))

    open(os.path.join(SITE, "404.html"), "w", encoding="utf-8").write(page(
        f"Not found | {TITLE}", '<article class="post"><p>That page isn\'t here. Try the <a href="/archive/">archive</a>.</p></article>',
        "", '<div class="hero"><h1>Page not found</h1></div>', "/404.html"))

    rss = "".join(f"<item><title>{html.escape(p['title'])}</title><link>https://{DOMAIN}{url_of(p)}</link>"
                  f"<guid>https://{DOMAIN}{url_of(p)}</guid><description>{html.escape(excerpt(p))}</description></item>"
                  for p in posts[:20])
    open(os.path.join(SITE, "feed.xml"), "w", encoding="utf-8").write(
        f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{TITLE}</title>'
        f"<link>https://{DOMAIN}/</link><description>{TAGLINE}</description>{rss}</channel></rss>")
    sitemap = "".join(f"<url><loc>https://{DOMAIN}{url_of(p)}</loc></url>" for p in posts)
    open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8").write(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"<url><loc>https://{DOMAIN}/</loc></url>{sitemap}</urlset>")
    open(os.path.join(SITE, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: https://{DOMAIN}/sitemap.xml\n")
    open(os.path.join(SITE, "CNAME"), "w").write(DOMAIN + "\n")
    open(os.path.join(SITE, ".nojekyll"), "w").write("")
    print(f"{len(posts)} posts built into {SITE}")


if __name__ == "__main__":
    main()
