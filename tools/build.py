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
:root{--fg:#141821;--muted:#5f6878;--faint:#9aa1ad;--accent:#3b5bdb;--accent2:#7048e8;--bg:#f6f7fb;--card:#ffffff;--soft:#eef1f7;--line:#e5e8ef;
--ink:#0b1020;--max:780px;--yt:#e62117;
--sans:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;--serif:Charter,"Bitstream Charter","Iowan Old Style","Sitka Text",Cambria,Georgia,serif}
@media (prefers-color-scheme:dark){:root{--fg:#e7e9ee;--muted:#a0a8b6;--faint:#6f7785;--accent:#91a7ff;--accent2:#b197fc;--bg:#0d1017;--card:#151922;--soft:#1c212c;--line:#262c38}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.7 var(--sans);-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-decoration:none}
.col{max-width:var(--max);margin:0 auto;padding:0 24px}
/* header band */
.band{background:radial-gradient(900px 380px at 10% -10%,rgba(112,72,232,.45),transparent 60%),radial-gradient(800px 400px at 100% 0%,rgba(59,91,219,.45),transparent 60%),linear-gradient(180deg,#0b1020,#111833);color:#fff;padding-bottom:56px}
.band.tall{padding-bottom:96px}
.bar{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:22px 0;flex-wrap:wrap;border-bottom:1px solid rgba(255,255,255,.08)}
.brand{color:#fff;font-weight:800;font-size:18px;letter-spacing:-.01em;display:flex;align-items:center;gap:11px}
.logo{width:34px;height:34px;border-radius:10px;background:linear-gradient(135deg,#3b5bdb,#7048e8);color:#fff;display:grid;place-items:center;font-size:15px;font-weight:800;box-shadow:0 4px 14px rgba(112,72,232,.45)}
.bar nav{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.bar nav a{color:rgba(255,255,255,.78);font-size:15px;font-weight:500;padding:6px 12px;border-radius:8px}
.bar nav a:hover{color:#fff;background:rgba(255,255,255,.08)}
.bar nav a.yt{background:var(--yt);color:#fff;font-weight:700;display:inline-flex;align-items:center;gap:7px;margin-left:6px}
.bar nav a.yt:hover{background:#ff2a1f}
.yt svg{width:16px;height:16px;fill:currentColor}
.hero{padding:52px 0 0}
.hero h1{font:800 42px/1.12 var(--sans);letter-spacing:-.03em;margin:0 0 14px}
.hero p{margin:0;color:rgba(255,255,255,.75);font-size:19px;max-width:600px}
.hero .meta{color:rgba(255,255,255,.7);font-size:15px}
.who{display:flex;align-items:center;gap:14px;margin-bottom:22px}
.avatar{width:54px;height:54px;border-radius:50%;background:linear-gradient(135deg,#3b5bdb,#7048e8);color:#fff;display:grid;place-items:center;font-weight:800;font-size:21px;border:2px solid rgba(255,255,255,.25);flex:none}
.who b{display:block;font-size:16px}.who span{color:rgba(255,255,255,.7);font-size:14.5px}
.chips{margin-top:22px}.chip{display:inline-block;border:1px solid rgba(255,255,255,.18);background:rgba(255,255,255,.06);color:#fff;border-radius:999px;padding:4px 13px;margin:0 6px 8px 0;font-size:13.5px}
.crumb{display:inline-block;color:rgba(255,255,255,.7);font-size:14.5px;margin-bottom:18px}.crumb:hover{color:#fff}
.hero-tags{margin-top:16px}
.hero .tag{background:rgba(255,255,255,.1);color:#fff}
/* main */
main{margin-top:-56px;padding-bottom:20px}
.band.tall+main{margin-top:-72px}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;box-shadow:0 10px 30px rgba(15,23,42,.06)}
.tag{display:inline-block;background:var(--soft);color:var(--muted);border-radius:6px;padding:2px 9px;margin:0 6px 6px 0;font-size:13px}
.label{font:700 12.5px/1 var(--sans);letter-spacing:.14em;text-transform:uppercase;color:var(--accent);margin:0 0 14px}
.feature{display:block;padding:34px 36px;color:var(--fg);position:relative;overflow:hidden;transition:transform .15s,box-shadow .15s}
.feature::before{content:"";position:absolute;left:0;top:0;right:0;height:4px;background:linear-gradient(90deg,#3b5bdb,#7048e8)}
.feature:hover{transform:translateY(-2px);box-shadow:0 16px 40px rgba(15,23,42,.10)}
.feature h2{font:800 30px/1.2 var(--sans);letter-spacing:-.02em;margin:6px 0 12px}
.feature p{color:var(--muted);margin:0 0 16px;font-size:17px}
.date{color:var(--faint);font-size:14px}
.more{font-weight:700;color:var(--accent);font-size:15px}
.section{margin-top:56px}
.section>h2{font:800 24px/1.2 var(--sans);letter-spacing:-.02em;margin:0 0 18px;display:flex;align-items:center;gap:12px}
.section>h2::after{content:"";flex:1;height:1px;background:var(--line)}
.recent{padding:6px 30px}
.recent a{display:block;padding:22px 0;border-bottom:1px solid var(--line);color:var(--fg)}
.recent a:last-child{border-bottom:0}
.recent h3{font:700 20px/1.35 var(--sans);margin:4px 0 6px;letter-spacing:-.01em;transition:color .15s}
.recent a:hover h3{color:var(--accent)}
.recent p{margin:0;color:var(--muted);font-size:15.5px;line-height:1.6}
.years{padding:10px 30px 18px}
.years section{padding-top:22px}
.years h3{display:flex;align-items:center;gap:10px;font:800 22px/1 var(--sans);letter-spacing:-.02em;margin:0 0 6px}
.years h3 small{font:600 12px/1 var(--sans);color:var(--muted);background:var(--soft);border-radius:999px;padding:5px 9px}
.years ul{list-style:none;padding:0;margin:0}
.years li{border-bottom:1px solid var(--line)}.years li:last-child{border-bottom:0}
.years li a{display:flex;justify-content:space-between;gap:16px;padding:11px 0;color:var(--fg);font-size:16.5px;line-height:1.45}
.years li a span{color:var(--faint);font-size:13.5px;white-space:nowrap;padding-top:2px}
.years li a:hover{color:var(--accent)}
.cta{margin-top:56px;padding:30px 32px;display:flex;align-items:center;justify-content:space-between;gap:20px;flex-wrap:wrap}
.cta h2{font:800 22px/1.25 var(--sans);margin:0 0 4px;letter-spacing:-.01em}.cta p{margin:0;color:var(--muted);font-size:15.5px}
.btn{display:inline-flex;align-items:center;gap:8px;background:var(--yt);color:#fff;font-weight:700;font-size:15px;padding:11px 18px;border-radius:10px;white-space:nowrap}
.btn:hover{background:#ff2a1f}.btn svg{width:18px;height:18px;fill:#fff}
/* post */
.post-card{padding:44px 48px}
.post{font:19px/1.8 var(--serif)}
.post>:first-child{margin-top:0}
.post h2{font:700 25px/1.3 var(--sans);letter-spacing:-.01em;margin:1.8em 0 .5em}.post h3{font:700 20px/1.35 var(--sans);margin:1.6em 0 .4em}
.post p{margin:0 0 1.2em}.post ul,.post ol{padding-left:1.3em;margin:0 0 1.3em}.post li{margin:.4em 0}
.post strong{font-weight:700}.post a{text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px}
.post img{max-width:100%;height:auto;border-radius:10px}
.post blockquote{margin:1.5em 0;padding:4px 22px;border-left:3px solid var(--accent);color:var(--muted)}
code{background:var(--soft);padding:2px 6px;border-radius:5px;font:.82em "JetBrains Mono",Consolas,Menlo,monospace}
pre{background:#0b1020;color:#e5e7eb;padding:18px 20px;border-radius:10px;overflow:auto;font-size:14.5px;line-height:1.6}pre code{background:none;padding:0;color:inherit}
.author{margin-top:28px;padding:26px 30px;display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.author .avatar{border:0}.author div{flex:1;min-width:220px}
.author b{font-size:16.5px}.author p{margin:4px 0 0;color:var(--muted);font-size:15px;line-height:1.6}
.next-prev{display:grid;grid-template-columns:1fr;gap:12px;margin-top:28px}
.next-prev a{display:block;padding:18px 24px;color:var(--fg);font-weight:700;font-size:16.5px}
.next-prev a:hover{color:var(--accent)}
.next-prev small{display:block;color:var(--faint);font-weight:600;font-size:12px;letter-spacing:.1em;text-transform:uppercase;margin-bottom:3px}
/* footer */
footer{margin-top:72px;background:#0b1020;color:rgba(255,255,255,.65);font-size:14.5px}
footer .col{padding-top:40px;padding-bottom:40px}
.foot{display:flex;justify-content:space-between;gap:28px;flex-wrap:wrap}
.foot b{color:#fff;font-size:16px;display:block;margin-bottom:6px}
.foot p{margin:0;max-width:380px;line-height:1.6}
.foot nav a{display:block;color:rgba(255,255,255,.75);margin-bottom:6px}.foot nav a:hover{color:#fff}
.copy{border-top:1px solid rgba(255,255,255,.08);margin-top:28px;padding-top:18px;color:rgba(255,255,255,.45);font-size:13.5px}
@media (max-width:640px){.hero h1{font-size:31px}.feature{padding:26px 22px}.feature h2{font-size:24px}.recent,.years{padding-left:20px;padding-right:20px}
.post-card{padding:28px 22px}.post{font-size:18px}.bar nav a{padding:6px 9px}.years li a span{display:none}}
"""
FAVICON = ("data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22>"
           "<rect width=%22100%22 height=%22100%22 rx=%2222%22 fill=%22%231e3a8a%22/><text x=%2250%22 y=%2268%22 "
           "font-size=%2256%22 text-anchor=%22middle%22 fill=%22white%22 font-family=%22Arial%22 font-weight=%22bold%22>T</text></svg>")


YOUTUBE = "https://www.youtube.com/@teza3319"
YT_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M23.5 6.2a3 3 0 0 0-2.1-2.1C19.5 3.6 12 3.6 12 3.6s-7.5 0-9.4.5A3 3 0 0 0 .5 6.2 '
           '31 31 0 0 0 0 12a31 31 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.1c1.9.5 9.4.5 9.4.5s7.5 0 9.4-.5a3 3 0 0 0 2.1-2.1A31 31 0 0 0 24 12a31 31 0 0 0-.5-5.8z'
           'M9.6 15.6V8.4l6.3 3.6-6.3 3.6z"/></svg>')
YT_LINK = f'href="{YOUTUBE}" target="_blank" rel="noopener"'
AUTHOR = ('<div class="card author"><div class="avatar">T</div><div><b>Written by Teza Wynn Htut</b>'
          '<p>Cloud and infrastructure engineer in Auckland. I write down the fixes and lessons from things I build, '
          'and make tutorial videos on YouTube.</p></div>'
          f'<a class="btn" {YT_LINK}>{YT_ICON}Watch on YouTube</a></div>')


def page(title, body, desc, hero, canonical, tall=False):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="https://{DOMAIN}{canonical}">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self' data: https:; style-src 'self' 'unsafe-inline'; script-src 'none'; base-uri 'self'; form-action 'none'">
<meta name="referrer" content="strict-origin-when-cross-origin">
<link rel="stylesheet" href="/style.css">
<link rel="icon" href="{FAVICON}">
</head><body>
<header class="band{' tall' if tall else ''}"><div class="col">
<div class="bar"><a class="brand" href="/"><span class="logo">T</span>{TITLE}</a>
<nav><a href="/">Home</a><a href="/archive/#all">Archive</a><a href="/about/">About</a><a class="yt" {YT_LINK}>{YT_ICON}YouTube</a></nav></div>
{hero}
</div></header>
<main><div class="col">{body}</div></main>
<footer><div class="col"><div class="foot">
<div><b>{TITLE}</b><p>Practical notes on cloud, Linux, networking and security, written while building real things.</p></div>
<nav><a href="/">Home</a><a href="/archive/#all">Archive</a><a href="/about/">About</a><a {YT_LINK}>YouTube</a></nav>
</div><div class="copy">&copy; {date.today().year} Teza Wynn Htut &middot; {TAGLINE}</div></div></footer>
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
        hero = (f'<div class="hero"><a class="crumb" href="/archive/#all">&larr; All posts</a><h1>{html.escape(p["title"])}</h1>'
                f'<div class="meta">{fmt(p["date"])} &middot; {minutes(p)} min read</div>'
                f'<div class="hero-tags">{tags_html(p)}</div></div>')
        links = ""
        if newer:
            links += f'<a class="card" href="{url_of(newer)}"><small>Newer post</small>{html.escape(newer["title"])}</a>'
        if older:
            links += f'<a class="card" href="{url_of(older)}"><small>Older post</small>{html.escape(older["title"])}</a>'
        body = f'<div class="card post-card"><article class="post">{p["html"]}</article></div>{AUTHOR}<div class="next-prev">{links}</div>'
        write(url_of(p), page(f'{p["title"]} | {TITLE}', body, excerpt(p, 155), hero, url_of(p), tall=True))

    # home: featured latest, recent with summaries, then years and titles
    def card_tags(q):
        return "".join(f'<span class="tag">#{html.escape(t)}</span>' for t in q["tags"][:3])
    f = posts[0]
    feature = (f'<a class="card feature" href="{url_of(f)}"><div class="label">Latest post</div>'
               f'<div class="date">{fmt(f["date"])} &middot; {minutes(f)} min read</div><h2>{html.escape(f["title"])}</h2>'
               f'<p>{html.escape(excerpt(f, 260))}</p><div>{card_tags(f)}</div><span class="more">Read the post &rarr;</span></a>')
    recent = "".join(f'<a href="{url_of(q)}"><div class="date">{fmt(q["date"])} &middot; {minutes(q)} min read</div>'
                     f'<h3>{html.escape(q["title"])}</h3><p>{html.escape(excerpt(q, 170))}</p></a>' for q in posts[1:6])
    sections, year = [], None
    for p in posts:
        y = p["date"][:4]
        if y != year:
            n_y = sum(1 for q in posts if q["date"][:4] == y)
            sections.append(("</ul></section>" if year else "") + f'<section><h3>{y} <small>{n_y} post{"s" if n_y > 1 else ""}</small></h3><ul>')
            year = y
        d = date(*map(int, p["date"].split("-")))
        sections.append(f'<li><a href="{url_of(p)}">{html.escape(p["title"])}<span>{d:%d %b}</span></a></li>')
    sections.append("</ul></section>")
    archive = f'<div class="section" id="all"><h2>All posts</h2><div class="card years">' + "".join(sections) + "</div></div>"
    cta = (f'<div class="card cta"><div><h2>Prefer video?</h2><p>Tutorials and walkthroughs on my YouTube channel.</p></div>'
           f'<a class="btn" {YT_LINK}>{YT_ICON}Watch on YouTube</a></div>')
    body = (feature + f'<div class="section"><h2>Recent posts</h2><div class="card recent">{recent}</div></div>'
            + archive + cta)
    chips = "".join(f'<span class="chip">{c}</span>' for c in ("Cloud", "Linux", "Networking", "Security", "Automation", "Kubernetes"))
    hero = ('<div class="hero"><div class="who"><div class="avatar">T</div><div><b>Teza Wynn Htut</b>'
            '<span>Cloud &amp; infrastructure engineer &middot; Auckland, NZ</span></div></div>'
            '<h1>Notes from building things in the cloud.</h1>'
            '<p>Practical write-ups of what worked, what broke and what I learned along the way.</p>'
            f'<div class="chips">{chips}</div></div>')
    open(os.path.join(SITE, "index.html"), "w", encoding="utf-8").write(page(TITLE, body, TAGLINE, hero, "/", tall=True))
    write("/archive/", page(f"Archive | {TITLE}", archive + cta,
          TAGLINE, '<div class="hero"><h1>Archive</h1><p>Every post, by year.</p></div>', "/archive/", tall=True))

    about = ("<article class=\"post\"><p>Hi, I'm Teza. I'm a cloud and infrastructure engineer based in Auckland, New Zealand.</p>"
             "<p>I started out in networking and Linux, and these days I spend most of my time on cloud platforms, "
             "infrastructure as code, CI/CD, security and keeping costs under control. Outside of that I build games "
             "and side projects, and run them on Kubernetes so I can learn by doing.</p>"
             "<p>This blog is where I write things down: fixes for errors I hit, how I set things up, and lessons I'd "
             "rather not learn twice. If one of these posts saved you an hour, it did its job.</p></article>")
    write("/about/", page(f"About | {TITLE}", '<div class="card post-card">' + about + "</div>" + AUTHOR, "About Teza", '<div class="hero"><h1>About</h1></div>', "/about/", tall=True))

    open(os.path.join(SITE, "404.html"), "w", encoding="utf-8").write(page(
        f"Not found | {TITLE}", '<div class="card post-card"><article class="post"><p>That page isn\'t here. Try the <a href="/archive/">archive</a>.</p></article></div>',
        "", '<div class="hero"><h1>Page not found</h1></div>', "/404.html", tall=True))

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
