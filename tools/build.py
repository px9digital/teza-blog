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
:root{--fg:#16191f;--muted:#6b7280;--faint:#9ca3af;--accent:#2952cc;--bg:#ffffff;--soft:#f3f5f9;--line:#eceef2;--code:#0f172a;--max:700px;
--sans:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;--serif:Charter,"Bitstream Charter","Iowan Old Style","Sitka Text",Cambria,Georgia,serif}
@media (prefers-color-scheme:dark){:root{--fg:#e8eaee;--muted:#9aa3b0;--faint:#6b7480;--accent:#8fb0ff;--bg:#111318;--soft:#1a1d24;--line:#23272f;--code:#0a0c10}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.7 var(--sans);-webkit-font-smoothing:antialiased;border-top:4px solid;border-image:linear-gradient(90deg,#1e3a8a,#2952cc,#7c3aed) 1}
a{color:var(--accent);text-decoration:none}
.col{max-width:var(--max);margin:0 auto;padding:0 24px}
.bar{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:26px 0 0;flex-wrap:wrap}
.brand{color:var(--fg);font-weight:700;font-size:17px;letter-spacing:-.01em;display:flex;align-items:center;gap:10px}
.logo{width:30px;height:30px;border-radius:8px;background:linear-gradient(135deg,#1e3a8a,#7c3aed);color:#fff;display:grid;place-items:center;font-size:14px;font-weight:800}
.bar nav a{color:var(--muted);margin-left:22px;font-size:15px}.bar nav a:hover{color:var(--fg)}
.hero{padding:64px 0 10px}.hero h1{font:700 38px/1.15 var(--sans);letter-spacing:-.025em;margin:0 0 14px}
.hero p{margin:0;color:var(--muted);font-size:18.5px;max-width:560px}
.hero .meta{color:var(--muted);font-size:15px}
.hero-tags{margin-top:14px}
main{padding:28px 0 10px}
.tag{display:inline-block;background:var(--soft);color:var(--muted);border-radius:6px;padding:1px 9px;margin:0 6px 6px 0;font-size:13px}
.years section{margin-top:44px}
.years h2{font:700 15px/1 var(--sans);color:var(--faint);letter-spacing:.12em;margin:0 0 6px}
.years ul{list-style:none;padding:0;margin:0}
.years li{border-bottom:1px solid var(--line)}
.years li a{display:block;padding:13px 0;color:var(--fg);font-size:18px;line-height:1.45;transition:color .15s,padding-left .15s}
.years li a:hover{color:var(--accent);padding-left:6px}
.count{color:var(--faint);font-size:14.5px;margin-top:10px}
.post{font:19px/1.8 var(--serif)}
.post h2{font:700 25px/1.3 var(--sans);letter-spacing:-.01em;margin:1.8em 0 .5em}.post h3{font:700 20px/1.35 var(--sans);margin:1.6em 0 .4em}
.post p{margin:0 0 1.2em}.post ul,.post ol{padding-left:1.3em;margin:0 0 1.3em}.post li{margin:.4em 0}
.post strong{font-weight:700}.post a{text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px}
.post img{max-width:100%;height:auto;border-radius:10px}
.post blockquote{margin:1.5em 0;padding:4px 22px;border-left:3px solid var(--accent);color:var(--muted)}
code{background:var(--soft);padding:2px 6px;border-radius:5px;font:.82em "JetBrains Mono",Consolas,Menlo,monospace}
pre{background:var(--code);color:#e5e7eb;padding:18px 20px;border-radius:10px;overflow:auto;font-size:14.5px;line-height:1.6}pre code{background:none;padding:0;color:inherit}
.next-prev{margin:56px 0 0;border-top:1px solid var(--line)}
.next-prev a{display:block;padding:18px 0;border-bottom:1px solid var(--line);color:var(--fg);font-weight:600;font-size:17px}
.next-prev a:hover{color:var(--accent)}
.next-prev small{display:block;color:var(--faint);font-weight:500;font-size:13px;letter-spacing:.06em;text-transform:uppercase;margin-bottom:3px}
footer{margin:72px 0 0}footer .col{border-top:1px solid var(--line);padding-top:24px;padding-bottom:48px;color:var(--faint);font-size:14px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px}
footer a{color:var(--muted)}
@media (max-width:600px){.hero{padding-top:40px}.hero h1{font-size:30px}.post{font-size:18px}.bar nav a{margin:0 18px 0 0}.years li a{font-size:17px}}
.intro{margin:40px 0 6px;padding:34px 34px 30px;border-radius:18px;background:radial-gradient(1200px 300px at 0% 0%,rgba(41,82,204,.10),transparent 60%),radial-gradient(900px 300px at 100% 100%,rgba(124,58,237,.10),transparent 60%),var(--soft);border:1px solid var(--line)}
.intro .who{display:flex;align-items:center;gap:14px;margin-bottom:18px}
.avatar{width:52px;height:52px;border-radius:50%;background:linear-gradient(135deg,#1e3a8a,#7c3aed);color:#fff;display:grid;place-items:center;font-weight:800;font-size:20px;box-shadow:0 6px 18px rgba(41,82,204,.25)}
.who b{display:block;font-size:16px}.who span{color:var(--muted);font-size:14.5px}
.intro h1{font:700 34px/1.18 var(--sans);letter-spacing:-.025em;margin:0 0 10px}
.intro p{margin:0;color:var(--muted);font-size:17.5px}
.chips{margin-top:18px}.chip{display:inline-block;border:1px solid var(--line);background:var(--bg);color:var(--fg);border-radius:999px;padding:3px 12px;margin:0 6px 6px 0;font-size:13.5px}
.years h2{display:flex;align-items:center;gap:10px;font:800 26px/1 var(--sans);color:var(--fg);letter-spacing:-.02em;margin:0 0 8px}
.years h2 small{font:600 12px/1 var(--sans);color:var(--muted);background:var(--soft);border-radius:999px;padding:5px 9px;letter-spacing:.02em}
.years li a{position:relative;padding:13px 28px 13px 18px}
.years li a::before{content:"";position:absolute;left:2px;top:50%;width:6px;height:6px;margin-top:-3px;border-radius:50%;background:linear-gradient(135deg,#2952cc,#7c3aed);opacity:.55}
.years li a::after{content:"\2192";position:absolute;right:4px;color:var(--accent);opacity:0;transition:opacity .15s,right .15s}
.years li a:hover::after{opacity:1;right:0}
.post-head{margin:40px 0 0;padding:30px 0 6px}
.post-head h1{font:800 38px/1.15 var(--sans);letter-spacing:-.025em;margin:0 0 14px;background:linear-gradient(90deg,var(--fg),var(--fg));-webkit-background-clip:text}
.post-head .meta{color:var(--muted);font-size:15px}
.rule{height:3px;width:64px;border-radius:3px;background:linear-gradient(90deg,#2952cc,#7c3aed);margin:22px 0 6px}
@media (max-width:600px){.intro{padding:24px 20px}.intro h1{font-size:27px}.post-head h1{font-size:29px}}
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
<header class="col">
<div class="bar"><a class="brand" href="/"><span class="logo">T</span>{TITLE}</a>
<nav><a href="/">Writing</a><a href="/about/">About</a><a href="/feed.xml">RSS</a></nav></div>
{hero}
</header>
<main><div class="col">{body}</div></main>
<footer><div class="col"><span>&copy; {date.today().year} Teza Wynn Htut</span><span>{TAGLINE}</span></div></footer>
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
        hero = (f'<div class="post-head"><h1>{html.escape(p["title"])}</h1>'
                f'<div class="meta">{fmt(p["date"])} &middot; {minutes(p)} min read</div>'
                f'<div class="hero-tags">{tags_html(p)}</div><div class="rule"></div></div>')
        links = ""
        if newer:
            links += f'<a href="{url_of(newer)}"><small>Newer post</small>{html.escape(newer["title"])}</a>'
        if older:
            links += f'<a href="{url_of(older)}"><small>Older post</small>{html.escape(older["title"])}</a>'
        body = f'<article class="post">{p["html"]}</article><div class="next-prev">{links}</div>'
        write(url_of(p), page(f'{p["title"]} | {TITLE}', body, excerpt(p, 155), hero, url_of(p)))

    # home: years and titles only (also served at /archive/ for old links)
    sections, year = [], None
    for p in posts:
        y = p["date"][:4]
        if y != year:
            n_y = sum(1 for q in posts if q["date"][:4] == y)
            sections.append(("</ul></section>" if year else "") + f'<section><h2>{y} <small>{n_y} post{"s" if n_y > 1 else ""}</small></h2><ul>')
            year = y
        sections.append(f'<li><a href="{url_of(p)}">{html.escape(p["title"])}</a></li>')
    sections.append("</ul></section>")
    body = '<div class="years">' + "".join(sections) + "</div>"
    chips = "".join(f'<span class="chip">{c}</span>' for c in ("Cloud", "Linux", "Networking", "Security", "Automation", "Kubernetes"))
    hero = ('<div class="intro"><div class="who"><div class="avatar">T</div><div><b>Teza Wynn Htut</b>'
            '<span>Cloud &amp; infrastructure engineer &middot; Auckland, NZ</span></div></div>'
            '<h1>Notes from building things in the cloud.</h1>'
            '<p>Practical write-ups of what worked, what broke and what I learned along the way.</p>'
            f'<div class="chips">{chips}</div></div>')
    open(os.path.join(SITE, "index.html"), "w", encoding="utf-8").write(page(TITLE, body, TAGLINE, hero, "/"))
    write("/archive/", page(f"Archive | {TITLE}", body, TAGLINE, hero, "/"))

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
