# teza.blog

Static blog for https://teza.blog. GitHub Actions builds it on every push to `main` and publishes it to GitHub Pages.

## Add a new post

1. Create a file in `content/posts/` named `YYYY-MM-DD-short-title.md`, for example `2026-12-20-my-new-post.md`.
2. Start it with this header, then write the post in Markdown:

```
---
title: My new post
date: 2026-12-20
tags: linux, cloud
---

First paragraph.

## A heading

- a bullet
- another bullet

Some `inline code`, **bold** and a [link](https://example.com).
```

3. Commit and push (or use GitHub's **Add file > Create new file** in the browser). It is live in about a minute.

## Projects and skills

The home page and `/projects/` are built from the `PROJECTS`, `PROOF`, `LOOP` and `SKILLS` lists in `tools/build.py`. Each claim links to the post that backs it, so write the post first, then add the line.

Tips:
- Add `draft: true` to the header to keep a post unpublished.
- Writing now about earlier work? Keep the real `date:` and add `period: 2022–2025`. The post is listed under "Looking back".
- Images: put them in `content/images/` and use `<img src="/images/name.png" alt="...">` in the post.
- Preview locally: `python tools/build.py` then `python -m http.server -d _site 8000` and open http://localhost:8000.

Old posts (2020-2023) were recovered from the Internet Archive after the WordPress hosting expired; they live in `content/archive/posts_old.json`.
