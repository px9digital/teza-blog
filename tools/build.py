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
import hashlib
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
TAGLINE = "DevOps, cloud, Linux and security"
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
            elif len(lines) == 1 and re.match(r"^!\[[^\]]*\]\(/images/[\w.-]+\)$", lines[0]):
                alt, src = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", lines[0]).groups()
                out.append(f'<p><a href="{src}"><img src="{src}" alt="{html.escape(alt)}"></a></p>')
            elif len(lines) > 2 and all(l.startswith("|") for l in lines) and re.match(r"^[|\s:-]+$", lines[1]):
                rows = [[inline(c.strip()) for c in l.strip().strip("|").split("|")] for l in lines]
                out.append('<div class="table"><table><thead><tr>' + "".join(f"<th>{c}</th>" for c in rows[0]) + "</tr></thead><tbody>"
                           + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows[2:]) + "</tbody></table></div>")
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
    return {"title": meta["title"].strip(), "date": meta["date"].strip(), "slug": slug, "period": meta.get("period", "").strip(), "studied": meta.get("studied", "").strip(),
            "moved_from": meta.get("moved_from", "").strip(),
            "tags": [t.strip() for t in meta.get("tags", "").split(",") if t.strip()],
            "html": md_to_html(m.group(2))}


# ------------------------------------------------------------------ helpers
def fmt(d):
    y, m, dd = map(int, d.split("-"))
    return f"{dd} {date(y, m, dd):%B %Y}"


def shown_date(p):
    # "period:" = looking back at earlier work, "studied:" = when I learned it. Both replace the writing date.
    if p.get("period"):
        return "Looking back at " + p["period"]
    if p.get("studied"):
        return "Studied in " + p["studied"]
    return fmt(p["date"])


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
:root{--fg:#141821;--muted:#5f6878;--faint:#6b7382;--accent:#0b6e8a;--accent2:#1098ad;--bg:#f6f7fb;--card:#ffffff;--soft:#eef1f7;--line:#e5e8ef;
--ink:#0a1119;--max:780px;--yt:#e62117;
--sans:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;--serif:Charter,"Bitstream Charter","Iowan Old Style","Sitka Text",Cambria,Georgia,serif}
@media (prefers-color-scheme:dark){:root{--fg:#e7e9ee;--muted:#a0a8b6;--faint:#8b93a1;--accent:#66d9e8;--accent2:#3bc9db;--bg:#0d1017;--card:#151922;--soft:#1c212c;--line:#262c38}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.7 var(--sans);-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-decoration:none}
.col{max-width:var(--max);margin:0 auto;padding:0 24px}
/* header band */
.band{background:radial-gradient(900px 420px at 100% 0%,rgba(34,139,170,.38),transparent 62%),radial-gradient(700px 320px at 0% 100%,rgba(214,140,70,.13),transparent 60%),linear-gradient(180deg,#0a1119,#0e1a26);color:#fff;padding-bottom:56px}
.band.tall{padding-bottom:96px}
.bar{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:22px 0;flex-wrap:wrap;border-bottom:1px solid rgba(255,255,255,.08)}
.brand{color:#fff;font-weight:800;font-size:18px;letter-spacing:-.01em;display:flex;align-items:center;gap:11px}
.logo{width:34px;height:34px;border-radius:10px;background:linear-gradient(135deg,#0b7285,#22b8cf);color:#fff;display:grid;place-items:center;font-size:15px;font-weight:800;box-shadow:0 4px 14px rgba(34,184,207,.35)}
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
.avatar{width:54px;height:54px;border-radius:50%;background:linear-gradient(135deg,#0b7285,#22b8cf);color:#fff;display:grid;place-items:center;font-weight:800;font-size:21px;border:2px solid rgba(255,255,255,.25);flex:none}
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
.feature::before{content:"";position:absolute;left:0;top:0;right:0;height:4px;background:linear-gradient(90deg,#22b8cf,#f0a35e)}
.feature:hover{transform:translateY(-2px);box-shadow:0 16px 40px rgba(15,23,42,.10)}
.feature h2{font:800 30px/1.2 var(--sans);letter-spacing:-.02em;margin:6px 0 12px}
.feature p{color:var(--muted);margin:0 0 16px;font-size:17px}
.date{color:var(--faint);font-size:14px}
.more{font-weight:700;color:var(--accent);font-size:15px}
.section{margin-top:56px}.section.first{margin-top:0}.section.first>h2{color:#fff}.section.first>h2::after{background:rgba(255,255,255,.15)}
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
.post a.btn{text-decoration:none;font-family:var(--sans)}.post a.mail{background:var(--accent)}@media (prefers-color-scheme:dark){.post a.mail{color:#06222b}}
.btn:hover{background:#ff2a1f}.btn svg{width:18px;height:18px;fill:#fff}
/* post */
.post-card{padding:44px 48px}
.post{font:19px/1.8 var(--serif)}
.post>:first-child{margin-top:0}
.post h2{font:700 25px/1.3 var(--sans);letter-spacing:-.01em;margin:1.8em 0 .5em}.post h3{font:700 20px/1.35 var(--sans);margin:1.6em 0 .4em}
.post p{margin:0 0 1.2em}.post ul,.post ol{padding-left:1.3em;margin:0 0 1.3em}.post li{margin:.4em 0}
.post strong{font-weight:700}.post a{text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px}
.post img{max-width:100%;height:auto;border-radius:10px}
.post .table{overflow-x:auto;margin:1.2em 0}.post .table table{border-collapse:collapse;width:100%;min-width:560px;font-size:.92em}.post .table th,.post .table td{text-align:left;vertical-align:top;padding:9px 12px;border-bottom:1px solid #dfe5ec}
.post blockquote{margin:1.5em 0;padding:4px 22px;border-left:3px solid var(--accent);color:var(--muted)}
code{background:var(--soft);padding:2px 6px;border-radius:5px;font:.82em "JetBrains Mono",Consolas,Menlo,monospace}
pre{background:#0a1119;color:#e5e7eb;padding:18px 20px;border-radius:10px;overflow:auto;font-size:14.5px;line-height:1.6}pre code{background:none;padding:0;color:inherit}
.author{margin-top:28px;padding:26px 30px;display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.author div{flex:1;min-width:220px}.author .avatar{border:0;flex:none;min-width:0}
.author b{font-size:16.5px}.author p{margin:4px 0 0;color:var(--muted);font-size:15px;line-height:1.6}
.next-prev{display:grid;grid-template-columns:1fr;gap:12px;margin-top:28px}
.next-prev a{display:block;padding:18px 24px;color:var(--fg);font-weight:700;font-size:16.5px}
.next-prev a:hover{color:var(--accent)}
.next-prev small{display:block;color:var(--faint);font-weight:600;font-size:12px;letter-spacing:.1em;text-transform:uppercase;margin-bottom:3px}
/* footer */
footer{margin-top:72px;background:#0a1119;color:rgba(255,255,255,.65);font-size:14.5px}
footer .col{padding-top:40px;padding-bottom:40px}
.foot{display:flex;justify-content:space-between;gap:28px;flex-wrap:wrap}
.foot b{color:#fff;font-size:16px;display:block;margin-bottom:6px}
.foot p{margin:0;max-width:380px;line-height:1.6}
.foot nav a{display:block;color:rgba(255,255,255,.75);margin-bottom:6px}.foot nav a:hover{color:#fff}
.copy{border-top:1px solid rgba(255,255,255,.08);margin-top:28px;padding-top:18px;color:rgba(255,255,255,.45);font-size:13.5px}
@media (max-width:640px){.hero h1{font-size:31px}.feature{padding:26px 22px}.feature h2{font-size:24px}.recent,.years{padding-left:20px;padding-right:20px}
.post-card{padding:28px 22px}.post{font-size:18px}.bar nav a{padding:6px 9px}.years li a span{display:none}}
/* wide pages: home and projects */
.wide .col{max-width:1160px}
.band.home{position:relative;overflow:hidden;padding-bottom:0;background:#0a1119}
.band.home .col{position:relative;z-index:2}
.shot{position:absolute;z-index:1;right:0;top:0;height:100%;width:60%;margin:0;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 24%);mask-image:linear-gradient(90deg,transparent 0,#000 24%)}
.shot img{width:100%;height:100%;object-fit:cover;object-position:26% 40%;display:block}
.shot::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(10,17,25,.78) 0,rgba(10,17,25,0) 24%),linear-gradient(0deg,rgba(10,17,25,.55),rgba(10,17,25,0) 22%)}
.home .hero{max-width:510px;padding:58px 0 64px}
.home .hero .cert{display:inline-block;margin:0 0 20px;padding:6px 14px;border:1px solid rgba(240,163,94,.6);border-radius:8px;color:#ffd2a3;font-size:15px;font-weight:600;line-height:1.45}
.home .hero h1{font-size:45px;line-height:1.08;text-wrap:balance}
.home .hero p{color:rgba(255,255,255,.82);font-size:19px;max-width:500px}
.acts{display:flex;gap:12px;flex-wrap:wrap;margin-top:28px}
.act{display:inline-block;font-weight:700;font-size:16px;padding:12px 20px;border-radius:10px;background:#5fd3e6;color:#06222b}
.act:hover{background:#8be3f1}.act.alt{background:rgba(10,17,25,.6);color:#fff;border:1px solid rgba(255,255,255,.32)}.act.alt:hover{background:rgba(255,255,255,.12)}
a:focus-visible{outline:3px solid #f0a35e;outline-offset:3px;border-radius:6px}
.proof{background:#0e1a26;color:#fff;border-top:1px solid rgba(255,255,255,.08)}
.proof .col{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0 32px;padding-top:26px;padding-bottom:28px}
.proof a{color:#fff;display:block}.proof b{display:block;font:800 30px/1.15 var(--sans);letter-spacing:-.02em;color:#7fdcec}
.proof span{display:block;color:rgba(255,255,255,.76);font-size:15px;line-height:1.45;margin-top:5px}.proof a:hover span{color:#fff;text-decoration:underline;text-underline-offset:3px}
.wide main{margin-top:0;padding-top:64px}
.wide .section{margin-top:76px}.wide .section.first{margin-top:0}.wide .section.first>h2{color:var(--fg)}.wide .section.first>h2::after{background:var(--line)}
.section>h2+.lead{margin:-6px 0 24px;color:var(--muted);max-width:680px}
.proj{padding:34px 36px;margin-bottom:22px;display:grid;grid-template-columns:minmax(0,1fr);gap:20px}
.proj h3{font:800 26px/1.22 var(--sans);letter-spacing:-.02em;margin:0 0 10px}.proj h3 a{color:var(--fg)}.proj h3 a:hover{color:var(--accent)}
.proj p{margin:0;color:var(--muted);font-size:16.5px;line-height:1.65}
.proj ul{margin:0;padding-left:1.15em;font-size:16px;line-height:1.6}.proj li{margin:.35em 0}
.proj .tag{margin-bottom:0}.tags{display:flex;flex-wrap:wrap;gap:7px}.tags .tag{margin:0}
.proj .more{display:inline-block;margin-right:20px}
.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px}.two .proj{margin:0;align-content:start}
.two .proj h3{font-size:21px}
.flow{display:flex;flex-wrap:wrap;align-items:center;gap:8px 0;background:#0a1119;color:#e8f1f5;border-radius:12px;padding:20px 22px;font-size:14.5px;line-height:1.35}
.flow span{border:1px solid rgba(127,220,236,.45);border-radius:8px;padding:8px 12px;background:rgba(127,220,236,.07)}
.flow span.hot{border-color:#f0a35e;background:rgba(240,163,94,.12)}
.flow i{font-style:normal;color:#7fdcec;padding:0 9px}
.flow small{flex-basis:100%;color:rgba(255,255,255,.66);font-size:14px;margin-top:4px}
.loop{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0;overflow:hidden;list-style:none;margin:0;padding:0}
.loop li{padding:26px 28px;border-right:1px solid var(--line);border-bottom:1px solid var(--line)}
.loop li:nth-child(3n){border-right:0}.loop li:nth-last-child(-n+3){border-bottom:0}
.loop h3{font:800 19px/1.2 var(--sans);margin:0 0 8px}
.loop p{margin:0 0 10px;color:var(--muted);font-size:15.5px;line-height:1.6}.loop a{font-size:15px;font-weight:600}
.skills{padding:8px 32px}
.skills div{display:grid;grid-template-columns:210px minmax(0,1fr) 250px;gap:26px;padding:19px 0;border-bottom:1px solid var(--line);align-items:baseline}
.skills div:last-child{border-bottom:0}.skills dt{font-weight:800;font-size:16.5px}.skills dd{margin:0;color:var(--muted);font-size:16px;line-height:1.55}.skills dd+dd{font-size:15px}
.skills{margin:0}
.partof{margin:0 0 28px;padding:14px 18px;background:var(--soft);border-radius:10px;font:15px/1.5 var(--sans);color:var(--muted)}
.post .partof a{font-weight:700}
@media (min-width:1200px) and (max-width:1480px){.home .hero{max-width:430px}.home .hero h1{font-size:39px}.home .hero p{font-size:18px}}
@media (max-width:1199px){.home .hero{max-width:none;padding:38px 0 30px}.shot{position:static;display:block;width:100%;height:auto;-webkit-mask-image:none;mask-image:none}.shot img{height:auto;max-width:680px;margin:0 auto;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 6%,#000 94%,transparent 100%);mask-image:linear-gradient(90deg,transparent 0,#000 6%,#000 94%,transparent 100%)}.shot::after{display:none}
.home .hero h1{font-size:37px}.proof .col{grid-template-columns:repeat(2,minmax(0,1fr));gap:24px 24px}.two{grid-template-columns:minmax(0,1fr)}
.loop{grid-template-columns:minmax(0,1fr)}.loop li,.loop li:nth-last-child(-n+3){border-right:0;border-bottom:1px solid var(--line)}.loop li:last-child{border-bottom:0}
.skills div{grid-template-columns:minmax(0,1fr);gap:5px}.proj{padding:26px 22px}.skills{padding:6px 22px}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}.feature{transition:none}}
"""
CSS_VER = hashlib.sha1(CSS.encode()).hexdigest()[:8]
FAVICON = ("data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22>"
           "<rect width=%22100%22 height=%22100%22 rx=%2222%22 fill=%22%231e3a8a%22/><text x=%2250%22 y=%2268%22 "
           "font-size=%2256%22 text-anchor=%22middle%22 fill=%22white%22 font-family=%22Arial%22 font-weight=%22bold%22>T</text></svg>")


YOUTUBE = "https://www.youtube.com/@teza3319"
YT_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M23.5 6.2a3 3 0 0 0-2.1-2.1C19.5 3.6 12 3.6 12 3.6s-7.5 0-9.4.5A3 3 0 0 0 .5 6.2 '
           '31 31 0 0 0 0 12a31 31 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.1c1.9.5 9.4.5 9.4.5s7.5 0 9.4-.5a3 3 0 0 0 2.1-2.1A31 31 0 0 0 24 12a31 31 0 0 0-.5-5.8z'
           'M9.6 15.6V8.4l6.3 3.6-6.3 3.6z"/></svg>')
YT_LINK = f'href="{YOUTUBE}" target="_blank" rel="noopener"'
AUTHOR = ('<div class="card author"><div class="avatar">T</div><div><b>Written by Teza Wynn Htut</b>'
          '<p>Cloud and DevOps engineer in Auckland. I write down the fixes and lessons from things I build, '
          'and make tutorial videos on YouTube.</p></div>'
          f'<a class="btn" {YT_LINK}>{YT_ICON}Watch on YouTube</a></div>')


def page(title, body, desc, hero, canonical, tall=False, kind="", under=""):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="https://{DOMAIN}{canonical}">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="https://{DOMAIN}{canonical}">
<meta property="og:image" content="https://{DOMAIN}/images/teza-blog-devops.jpg?v=2"><meta name="twitter:card" content="summary_large_image">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self' data: https:; style-src 'self' 'unsafe-inline'; script-src 'none'; base-uri 'self'; form-action 'none'">
<meta name="referrer" content="strict-origin-when-cross-origin">
<link rel="stylesheet" href="/style.css?v={CSS_VER}">
<link rel="icon" href="{FAVICON}">
</head><body{' class="wide"' if kind else ''}>
<header class="band{' tall' if tall else ''}{' home' if kind == 'home' else ''}"><div class="col">
<div class="bar"><a class="brand" href="/"><span class="logo">T</span>{TITLE}</a>
<nav><a href="/projects/">Projects</a><a href="/#skills">Skills</a><a href="/archive/#all">Writing</a><a href="/about/">About</a><a class="yt" {YT_LINK}>{YT_ICON}YouTube</a></nav></div>
{hero}
</div>{under}</header>
<main><div class="col">{body}</div></main>
<footer><div class="col"><div class="foot">
<div><b>{TITLE}</b><p>Practical notes on DevOps, cloud, Linux and security, written while building real things.</p></div>
<nav><a href="/">Home</a><a href="/projects/">Projects</a><a href="/archive/#all">Writing</a><a href="/about/">About</a><a href="/contact/">Contact</a><a {YT_LINK}>YouTube</a></nav>
</div><div class="copy">&copy; {date.today().year} Teza Wynn Htut &middot; {TAGLINE}</div></div></footer>
</body></html>"""


# ------------------------------------------------------------------ portfolio (home + /projects/)
# Every claim here comes from a post on this site. Keep it that way: add the post first, then the line.
def post_url(name):
    return "/index.php/" + name[:10].replace("-", "/") + "/" + name[11:] + "/"


BILLING = "2026-08-20-automating-aws-billing-transfer-dashboard-finops-and-flexera"
RELATIONS = "2026-02-26-knowing-the-moment-a-billing-relationship-changes"
SLEEPS = "2026-11-10-a-kubernetes-cluster-that-sleeps-with-lambda-as-the-safety-net"
MOVING = "2026-10-27-moving-a-serverless-dashboard-to-kubernetes"
HTTPS = "2026-12-06-https-on-kubernetes-with-traefik-and-cert-manager"
BUGS = "2026-12-05-three-bugs-from-my-kubernetes-build-and-what-they-taught-me"
AKS = "2026-11-29-building-a-kubernetes-platform-on-azure-step-by-step"
TRIVY = "2026-10-18-scanning-container-images-with-trivy"
ALERTS = "2026-09-05-alerts-as-code-watching-latency-errors-and-ai-spend"
K3S = "2026-07-16-moving-my-game-onto-kubernetes-with-k3s-and-helm"
KEYLESS = "2026-04-23-keyless-deploys-from-github-actions"
TALE = "2026-02-11-building-talewalkers-a-multiplayer-story-game-with-an-ai-narrator"
INCIDENT = "2025-12-09-writing-the-incident-timeline-while-it-happens"
PIPELINE = "2025-10-30-what-i-want-from-a-deployment-pipeline"
COST = "2025-08-19-cost-alerts-before-you-need-them"
TWICE = "2025-06-02-scripts-that-are-safe-to-run-twice"
STATE = "2025-04-03-terraform-state-what-it-is-and-why-you-lock-it"
CLICK = "2025-03-14-stop-clicking-why-i-moved-my-cloud-setup-into-terraform"
LEAST = "2022-09-21-least-privilege-without-the-headache"
CIDR = "2023-08-22-subnets-and-cidr-without-the-headache"

# id, title, summary, flow (text, highlighted) + caption, results, stack, posts
PROJECTS = [
    ("billing-transfer", "AWS Billing Transfer automation",
     "AWS Billing Transfer lets one organisation pay the bill for another. I automated what follows across five AWS payer accounts: "
     "noticing each change, telling the right team, creating the cost export and feeding the cost tool.",
     (["Transfer accepted", "CloudTrail", "EventBridge", "*Python Lambda", "SNS email to the right country"],
      "On the first of the month, a second set of jobs finds the transfers that have just started, creates any missing cost export in S3 and records it in DynamoDB."),
     ["Emails cover each step from invitation to withdrawal, with who is involved, when billing starts or ends, and what to do next.",
      "After a duplicate-export bug, I added a mode that creates nothing and a preview. The preview showed zero new exports in all five accounts before I switched creation back on.",
      "Ships through CodeCommit, CodePipeline and CodeBuild, with a manual approval before any account is touched.",
      "The same approach set up Flexera cost reports for well over a hundred accounts."],
     ["CloudFormation", "Lambda", "EventBridge", "CloudTrail", "SNS", "DynamoDB", "S3", "CodePipeline", "Cost and Usage Reports", "Flexera"],
     [(BILLING, "Read how it works"), (RELATIONS, "How the alerts work")]),
    ("sleeping-cluster", "A Kubernetes cluster that sleeps, with Lambda as the safety net",
     "An internal dashboard that runs on Kubernetes while people use it and on Lambda the rest of the time. One URL, one login, "
     "and users never see the hand-over.",
     (["Cognito sign-in", "CloudTrail", "EventBridge", "*Router Lambda", "Kubernetes on EC2"],
      "The router checks health every 5 minutes. An unhealthy cluster hands traffic back to Lambda. After 60 idle minutes the traffic moves first, then the servers stop."),
     ["Signing in wakes the cluster in about 80 seconds, and nobody waits because Lambda answers meanwhile.",
      "I stopped a worker node on purpose. After fixing pod spread and tolerations, the health check stayed at 200 throughout.",
      "Night, 10-hour and budget guards keep it at around US$10&ndash;20 a month."],
     ["AWS", "Kubernetes (kubeadm)", "Lambda", "API Gateway", "EventBridge", "Cognito", "Cloud Map", "DynamoDB"],
     [(SLEEPS, "Read the build"), (MOVING, "Why I moved it")]),
    ("billing-dashboard", "An AWS billing dashboard",
     "One page that shows every billing transfer across five AWS payer accounts, and whether its cost data is arriving. "
     "It replaced a script that someone ran by hand, one account at a time. Everything runs inside AWS.",
     (["CloudFront + S3", "Cognito login", "API Gateway", "*Python Lambda", "5 payer accounts in parallel"],
      "The Lambda takes a short-lived role in each account. A 22-second budget keeps it under API Gateway's limit, so a slow account gives a partial result that says so, not an error page."),
     ["It only reads. Nothing on the page can change a billing account.",
      "One button exports a spreadsheet, behind a link that lasts 10 minutes.",
      "The whole thing is in Terraform."],
     ["Lambda", "API Gateway", "Cognito", "CloudFront", "DynamoDB", "S3", "Terraform"],
     [(BILLING, "Read how it works"), (MOVING, "Moving it to Kubernetes")]),
    ("pod-identity", "Pod identity on Kubernetes, built without EKS",
     "On EKS, giving a pod its own IAM role is a checkbox. On a cluster I built with kubeadm, I put the whole trust chain together by hand.",
     (["Service account token", "Public OIDC issuer", "*IAM trust policy", "Short-lived AWS credentials"],
      "The trust policy accepts exactly one service account. Any other pod gets Access Denied."),
     ["The signing keys are published through CloudFront, so the S3 bucket stays private.",
      "With the metadata hop limit at 1, a test pod could no longer borrow the node's role."],
     ["AWS IAM", "OIDC", "STS", "S3", "CloudFront", "kubeadm"],
     [(MOVING, "Read how it works")]),
    ("talewalkers", "Talewalkers: a multiplayer story game with an AI narrator",
     "Up to five people play a story together, each on their own phone. A rules engine decides what happens and the AI only describes it.",
     (["Players' phones", "WebSockets", "*Python rules engine", "Gemini narrator"],
      "Keeping the rules out of the AI keeps the game fair and testable."),
     ["180+ tests run on every push, most of them about dropped connections and players acting at once.",
      "Runs on k3s with Helm. A release that isn't healthy rolls itself back.",
      "Seven alerts live in Git, including two on AI spend."],
     ["Python", "WebSockets", "Gemini", "Docker", "k3s", "Helm", "Prometheus", "Grafana"],
     [(TALE, "Read the build"), (K3S, "Moving to Kubernetes"), (ALERTS, "Alerts as code")]),
    ("keyless-pipeline", "A deployment pipeline with no stored keys",
     "GitHub Actions logs in to the cloud with a token that only works for one repo and expires quickly. There is no cloud key in GitHub to steal.",
     (["Push", "Tests + lint", "Secret scan", "Build + Trivy", "*OIDC login", "Push image"],
      "A failed scan stops the image from ever reaching the registry."),
     ["The build fails on critical vulnerabilities that have a fix, and reports the rest.",
      "The scanner's own version is pinned, because security tools are supply-chain targets too."],
     ["GitHub Actions", "OIDC", "Docker", "Trivy"],
     [(KEYLESS, "Read how it works"), (TRIVY, "Image scanning")]),
    ("this-site", "This website",
     "A static site generator I keep in one Python file with no dependencies. It parses the posts, builds every page, the feed and the sitemap.",
     (["Markdown in Git", "GitHub Actions", "*build.py", "GitHub Pages"],
      "Every push to main is live in about a minute."),
     ["No JavaScript, no trackers and a strict content security policy.",
      "Posts from the old WordPress site were recovered from the Internet Archive after its hosting expired."],
     ["Python", "GitHub Actions", "GitHub Pages", "HTML + CSS"], []),
]
PART_OF = {}
for _p in PROJECTS:
    for _n, _ in _p[6]:
        PART_OF.setdefault(_n[11:], (_p[0], _p[1]))

# Contact address, stored shuffled because this repo is public. The +blog part makes mail from the site easy to filter.
MAIL = "".join(chr(c - 7) for c in reversed([116, 118, 106, 53, 115, 112, 104, 116, 110, 71, 110, 118, 115, 105, 50, 111, 117, 117, 128, 126, 104, 129, 108, 123]))
MAILTO = "".join(f"&#{ord(c)};" for c in "mailto:" + MAIL)
CERT = "AWS Certified DevOps Engineer &ndash; Professional"

PROOF = [
    ("~80 sec", "from sign-in to a running Kubernetes cluster", SLEEPS),
    ("180+ tests", "on every push, before an image is built", KEYLESS),
    ("0 stored keys", "in the pipeline. It logs in with OIDC", KEYLESS),
    ("US$10&ndash;20", "a month to run that cluster, with automatic shut-offs", SLEEPS),
]
LOOP = [
    ("Plan", "Everything starts as Terraform. I read every line of the plan and apply exactly what I reviewed.", CLICK, "Why I stopped clicking"),
    ("Code", "Scripts get a dry run, a backup and a second run that changes nothing.", TWICE, "Scripts safe to run twice"),
    ("Build", "One image per app, scanned before it is allowed into the registry.", TRIVY, "Scanning with Trivy"),
    ("Test", "Tests aim at the edges: dropped connections, dead nodes, two people clicking at once.", SLEEPS, "Killing a node on purpose"),
    ("Deploy", "Git is the source of truth, releases roll back by themselves, and pipelines hold no keys.", PIPELINE, "What I want from a pipeline"),
    ("Monitor", "Alerts are code, each one is something I'd act on, and cost is watched like latency.", ALERTS, "Alerts as code"),
]
SKILLS = [
    ("Cloud", "AWS: Lambda, EC2, API Gateway, IAM, Cognito, EventBridge, DynamoDB, S3, CloudFront, and work across many accounts", MOVING, "Lambda to Kubernetes"),
    ("Kubernetes", "kubeadm on EC2 and k3s. Helm, Argo CD, Traefik, cert-manager, pod identity", SLEEPS, "The cluster that sleeps"),
    ("Infrastructure as code", "Terraform with remote locked state and reusable modules, and CloudFormation with change sets", STATE, "Terraform state"),
    ("CI/CD", "AWS CodePipeline, CodeBuild and CodeCommit, GitHub Actions, OIDC, approvals and automatic rollback", KEYLESS, "Keyless deploys"),
    ("Security", "Least-privilege IAM, workload identity, image and secret scanning, network policy", LEAST, "Least privilege"),
    ("Observability", "Prometheus, Alertmanager and Grafana. Alert rules in Git, and fire-tested", ALERTS, "Alerts as code"),
    ("Reliability", "Failure testing, health checks, fallbacks, runbooks and incident timelines", INCIDENT, "Incident timelines"),
    ("FinOps", "Cloud cost: AWS billing transfer, Cost and Usage Reports, budgets, anomaly alerts and tagging. Flexera setup and automation", BILLING, "Billing automation"),
    ("AI cost", "Daily AI budgets with alerts before and after the limit, tracked next to latency and errors", ALERTS, "Alerts on AI spend"),
    ("Code", "Python (boto3, WebSockets), Bash and PowerShell", TWICE, "Automation habits"),
    ("Websites", "px9.net, which I built and ran, and this site: HTML, CSS, a Python site generator, DNS and HTTPS", "/projects/#this-site", "How this site is built"),
    ("Linux and networking", "Subnets and CIDR, DNS, TLS, SSH, load balancers and packet capture", CIDR, "Subnets and CIDR"),
]


def flow_html(flow):
    steps, note = flow
    cells = "<i aria-hidden=\"true\">&rarr;</i>".join(
        f'<span{" class=" + chr(34) + "hot" + chr(34) if s[0] == "*" else ""}>{html.escape(s.lstrip("*"), quote=False)}</span>' for s in steps)
    return f'<div class="flow">{cells}<small>{note}</small></div>'


def project_html(p, full):
    pid, title, summary, flow, results, stack, links = p
    head = html.escape(title) if full else f'<a href="/projects/#{pid}">{html.escape(title)}</a>'
    out = f'<article class="card proj"{" id=" + chr(34) + pid + chr(34) if full else ""}><div><h3>{head}</h3><p>{summary}</p></div>'
    if flow:
        out += flow_html(flow)
    if results:
        out += "<ul>" + "".join(f"<li>{r}</li>" for r in results) + "</ul>"
    out += '<div class="tags">' + "".join(f'<span class="tag">{html.escape(t)}</span>' for t in stack) + "</div>"
    if links:
        out += "<div>" + "".join(f'<a class="more" href="{post_url(n)}">{t} &rarr;</a>' for n, t in links) + "</div>"
    return out + "</article>"


def home_body(posts):
    top = "".join(project_html(p, False) for p in PROJECTS[:2])
    small = "".join(project_html((p[0], p[1], p[2], None, None, p[5], p[6][:1]), False) for p in PROJECTS[2:])
    loop = "".join(f'<li><h3>{n}</h3><p>{t}</p><a href="{post_url(u)}">{l} &rarr;</a></li>' for n, t, u, l in LOOP)
    skills = "".join(f'<div><dt>{n}</dt><dd>{t}</dd><dd><a href="{u if u[0] == "/" else post_url(u)}">{l} &rarr;</a></dd></div>' for n, t, u, l in SKILLS)
    recent = "".join(f'<a href="{url_of(p)}"><span class="date">{shown_date(p)}</span><h3>{html.escape(p["title"])}</h3>'
                     f'<p>{html.escape(excerpt(p, 170))}</p></a>' for p in [q for q in posts if not q.get("period")][:5])
    return (f'<div class="section first" id="work"><h2>What I\'ve built</h2>{top}<div class="two">{small}</div></div>'
            f'<div class="section" id="devops"><h2>How I run DevOps</h2><ol class="card loop">{loop}</ol></div>'
            f'<div class="section" id="skills"><h2>Skills, with the work to back them</h2><dl class="card skills">{skills}</dl></div>'
            f'<div class="section"><h2>Latest writing</h2><div class="card recent">{recent}</div>'
            f'<p><a class="more" href="/archive/#all">All {len(posts)} posts &rarr;</a></p></div>')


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
                f'<div class="meta">{shown_date(p)} &middot; {minutes(p)} min read</div>'
                f'<div class="hero-tags">{tags_html(p)}</div></div>')
        links = ""
        if newer:
            links += f'<a class="card" href="{url_of(newer)}"><small>Newer post</small>{html.escape(newer["title"])}</a>'
        if older:
            links += f'<a class="card" href="{url_of(older)}"><small>Older post</small>{html.escape(older["title"])}</a>'
        part = PART_OF.get(p["slug"])
        note = f'<p class="partof">Part of a project: <a href="/projects/#{part[0]}">{html.escape(part[1])}</a></p>' if part else ""
        body = f'<div class="card post-card"><article class="post">{note}{p["html"]}</article></div>{AUTHOR}<div class="next-prev">{links}</div>'
        write(url_of(p), page(f'{p["title"]} | {TITLE}', body, excerpt(p, 155), hero, url_of(p), tall=True))

    # "moved_from:" keeps the old address working after a date change
    for p in posts:
        if p.get("moved_from"):
            write(url_of({**p, "date": p["moved_from"]}),
                  f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(p["title"])}</title>'
                  f'<link rel="canonical" href="https://{DOMAIN}{url_of(p)}"><meta http-equiv="refresh" content="0; url={url_of(p)}">'
                  f'</head><body><p>This post is now <a href="{url_of(p)}">here</a>.</p></body></html>')

    # posts with nothing left in them (lost video embeds) keep their page but are not listed
    listed = [p for p in posts if len(plain(p["html"])) > 20]

    # archive: years and titles
    # posts with a "period:" are written now about earlier work: own group, no date shown
    back = [p for p in listed if p.get("period")]
    dated = [p for p in listed if not p.get("period")]

    def group(title, items, small):
        rows = "".join(f'<li><a href="{url_of(p)}">{html.escape(p["title"])}{"" if p.get("period") else f"<span>{date(*map(int, p['date'].split('-'))):{'%b' if p.get('studied') else '%d %b'}}</span>"}</a></li>' for p in items)
        return f'<section><h3>{title} <small>{small}</small></h3><ul>{rows}</ul></section>'

    sections = []
    for y in sorted({p["date"][:4] for p in dated}, reverse=True):
        items = [p for p in dated if p["date"][:4] == y]
        sections.append(group(y, items, f'{len(items)} post{"s" if len(items) > 1 else ""}'))
        if y == max(p["date"][:4] for p in dated):
            for span in sorted({p["period"] for p in back}, reverse=True):
                items = [p for p in back if p["period"] == span]
                sections.append(group(f"Looking back: {span}", items, f'{len(items)} posts'))
    archive = f'<div class="section first" id="all"><h2>All posts</h2><div class="card years">' + "".join(sections) + "</div></div>"
    cta = (f'<div class="card cta"><div><h2>Prefer video?</h2><p>Tutorials and walkthroughs on my YouTube channel.</p></div>'
           f'<a class="btn" {YT_LINK}>{YT_ICON}Watch on YouTube</a></div>')
    hero = ('<div class="hero"><div class="who"><div class="avatar">T</div><div><b>Teza Wynn Htut</b>'
            '<span>Cloud &amp; DevOps engineer &middot; Auckland, NZ</span></div></div>'
            f'<p class="cert">{CERT}</p>'
            '<h1>I build cloud platforms, break them on purpose, and write down what I learn.</h1>'
            '<p>AWS automation, Kubernetes, Terraform, FinOps and pipelines you can trust. Real builds, with the reasoning and the mistakes left in.</p>'
            '<div class="acts"><a class="act" href="/projects/">See what I\'ve built</a><a class="act alt" href="/#skills">Skills</a><a class="act alt" href="/contact/">Contact</a></div></div>')
    shot = ('<picture class="shot"><source media="(max-width:1199px)" srcset="/images/hero-mobile.webp?v=2">'
            '<img src="/images/hero.webp?v=2" width="933" height="640" alt="Hands on a keyboard under a glowing DevOps loop: plan, code, build, test, deploy, monitor"></picture>')
    proof = '<div class="proof"><div class="col">' + "".join(
        f'<a href="{post_url(u)}"><b>{n}</b><span>{t}</span></a>' for n, t, u in PROOF) + "</div></div>"
    home = page(f"{TITLE} | Teza Wynn Htut, cloud and DevOps engineer", home_body(listed) + cta,
                "Cloud and DevOps engineer in Auckland. AWS automation, Kubernetes, Terraform, FinOps, CI/CD and the posts behind each build.",
                hero, "/", kind="home", under=shot)
    open(os.path.join(SITE, "index.html"), "w", encoding="utf-8").write(home.replace("</header>", "</header>" + proof, 1))
    write("/projects/", page(f"Projects | {TITLE}", "".join(project_html(p, True) for p in PROJECTS),
          "What I've built: AWS Billing Transfer automation, a billing dashboard, Kubernetes on AWS, pod identity, keyless pipelines and an AI game.",
          '<div class="hero"><h1>Projects</h1><p>What I built, how it fits together and how it turned out. Each one links to the full write-up.</p></div>',
          "/projects/", kind="projects"))
    write("/archive/", page(f"Archive | {TITLE}", archive + cta,
          TAGLINE, '<div class="hero"><h1>Archive</h1><p>Every post, by year.</p></div>', "/archive/", tall=True))

    about = ("<article class=\"post\"><p>Hi, I'm Teza. I'm a cloud and DevOps engineer based in Auckland, New Zealand.</p>"
             "<p>I started out in networking and Linux, and these days I spend most of my time on cloud platforms, "
             "infrastructure as code, CI/CD, security and keeping costs under control. Outside of that I build games "
             "and side projects, and run them on Kubernetes. "
             "The <a href=\"/projects/\">projects page</a> shows what I've built and how each one turned out.</p>"
             f"<p>I hold the {CERT} certification.</p>"
             "<p>This blog is where I write things down: fixes for errors I hit, how I set things up, and lessons I'd "
             "rather not learn twice. If one of these posts saved you an hour, it did its job. If you want to talk, "
             "<a href=\"/contact/\">here's how to reach me</a>.</p></article>")
    write("/about/", page(f"About | {TITLE}", '<div class="card post-card">' + about + "</div>" + AUTHOR, "About Teza", '<div class="hero"><h1>About</h1></div>', "/about/", tall=True))

    # contact: no plain address in the page, kept out of search, blocked for well-behaved crawlers
    contact = ('<div class="card post-card"><article class="post"><p>For work, questions about a post, or a fix I got wrong, email is best.</p>'
               f'<p><a class="btn mail" rel="nofollow" href="{MAILTO}">Email me</a></p>'
               '<p>This opens your mail app.</p></article></div>')
    write("/contact/", page(f"Contact | {TITLE}", contact, "Contact Teza", '<div class="hero"><h1>Contact</h1></div>', "/contact/", tall=True)
          .replace('<meta property="og:title"', '<meta name="robots" content="noindex,nofollow"><meta property="og:title"', 1))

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
        f"<url><loc>https://{DOMAIN}/</loc></url><url><loc>https://{DOMAIN}/projects/</loc></url>{sitemap}</urlset>")
    open(os.path.join(SITE, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nDisallow: /contact/\nSitemap: https://{DOMAIN}/sitemap.xml\n")
    open(os.path.join(SITE, "CNAME"), "w").write(DOMAIN + "\n")
    open(os.path.join(SITE, ".nojekyll"), "w").write("")
    print(f"{len(posts)} posts built into {SITE}")


if __name__ == "__main__":
    main()
