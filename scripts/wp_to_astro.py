#!/usr/bin/env python3
"""Convert a WordPress WXR export into Astro content for this site.

Usage:  python3 scripts/wp_to_astro.py path/to/export.xml

Writes:
  src/content/posts/<slug>.md     published posts (Markdown + raw HTML for embeds)
  src/content/pages/<path>.md     published pages (nested paths kept, e.g. about/faqs)
  src/data/taxonomy.json          categories, tags
  src/data/redirects.json         old slugs and short aliases -> new URL
  scripts/media-manifest.txt      every /wp-content/uploads/... file referenced

Re-running overwrites generated files. Requires: pip install markdownify
"""
import html
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from markdownify import markdownify as md

NS = {
    "wp": "http://wordpress.org/export/1.2/",
    "content": "http://purl.org/rss/1.0/modules/content/",
    "excerpt": "http://wordpress.org/export/1.2/excerpt/",
    "dc": "http://purl.org/dc/elements/1.1/",
}
ROOT = Path(__file__).resolve().parent.parent
SITE_RE = re.compile(r"(?:https?:)?//(?:www\.)?erasingshame\.com(?=/|\"|'|\s|$)", re.I)
UPLOAD_RE = re.compile(r"/wp-content/uploads/[^\s\"'<>()?#]+", re.I)

media = set()
raw_store = []


def t(it, path):
    return it.findtext(path, namespaces=NS) or ""


def meta(it):
    d = {}
    for pm in it.findall("wp:postmeta", NS):
        d[t(pm, "wp:meta_key")] = t(pm, "wp:meta_value")
    return d


# ---------------------------------------------------------------- embeds
def yt_id(url):
    m = re.search(r"(?:youtu\.be/|v=|/embed/|/shorts/|/live/)([\w-]{11})", url)
    return m.group(1) if m else None


def embed_html(url):
    url = html.unescape(url.strip())
    u = url.lower()
    if "youtu" in u:
        list_m = re.search(r"[?&]list=([\w-]+)", url)
        vid = yt_id(url)
        start = re.search(r"[?&]t=(\d+)", url)
        if vid:
            src = f"https://www.youtube-nocookie.com/embed/{vid}"
            q = []
            if list_m:
                q.append(f"list={list_m.group(1)}")
            if start:
                q.append(f"start={start.group(1)}")
            if q:
                src += "?" + "&amp;".join(q)
        elif list_m:
            src = f"https://www.youtube-nocookie.com/embed/videoseries?list={list_m.group(1)}"
        else:
            return f'<p><a href="{html.escape(url)}">{html.escape(url)}</a></p>'
        return (f'<figure class="embed embed-video"><iframe src="{src}" title="YouTube video" loading="lazy" '
                f'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" '
                f'allowfullscreen></iframe></figure>')
    if "open.spotify.com" in u:
        m = re.search(r"open\.spotify\.com/(episode|show|playlist)/(\w+)", url)
        if m:
            kind, sid = m.groups()
            h = 152 if kind == "episode" else 232
            return (f'<figure class="embed embed-audio"><iframe src="https://open.spotify.com/embed/{kind}/{sid}" '
                    f'title="Spotify player" height="{h}" loading="lazy" '
                    f'allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture"></iframe></figure>')
    if "podcasters.spotify.com" in u or "anchor.fm" in u:
        m = re.search(r"(?:podcasters\.spotify\.com|anchor\.fm)/pod/show/([\w-]+)/episodes/([\w-]+)", url)
        if m:
            return (f'<figure class="embed embed-audio"><iframe src="https://creators.spotify.com/pod/show/{m.group(1)}/embed/episodes/{m.group(2)}" '
                    f'title="Podcast episode" height="152" loading="lazy"></iframe></figure>')
    if re.search(r"\.(mp3|m4a|ogg|wav)(\?|$)", u):
        return f'<figure class="embed embed-file"><audio controls preload="none" src="{html.escape(url)}"></audio></figure>'
    if re.search(r"\.(mp4|webm|mov)(\?|$)", u):
        return f'<figure class="embed embed-video-file"><video controls preload="none" src="{html.escape(url)}"></video></figure>'
    return f'<p><a href="{html.escape(rewrite_urls(url))}">{html.escape(url)}</a></p>'


# ---------------------------------------------------------------- helpers
def rewrite_urls(s):
    s = SITE_RE.sub("", s)
    # LiteSpeed sometimes stored .webp copies; reference the original
    for m in UPLOAD_RE.findall(s):
        media.add(m)
    return s


def keep_raw(h):
    """Stash raw HTML so markdownify leaves it alone; return a placeholder."""
    h = rewrite_urls(h)
    h = re.sub(r"<!-- /?wp:[^>]*?-->", "", h)
    lines = [ln.strip() for ln in h.splitlines()]
    h = "\n".join(ln for ln in lines if ln)
    raw_store.append(h)
    return f"\n\nZZRAW{len(raw_store) - 1}ZZ\n\n"


SUBSCRIBE = [
    ("Spotify", "https://open.spotify.com/show/25POs60z8i5rgQ0DzCB8kd"),
    ("Apple Podcasts", "https://podcasts.apple.com/us/podcast/erasing-shame/id1343617731?ls=1"),
    ("YouTube", "https://www.youtube.com/erasingshame/"),
    ("Amazon Music", "https://music.amazon.com/podcasts/e2029be6-d330-4ad0-ac1c-f88446ec3d62/erasing-shame"),
    ("RSS", "https://anchor.fm/s/dd1d1fb8/podcast/rss"),
]


def shortcodes(h):
    def sub_subscribe(_m):
        links = "".join(f'<li><a href="{u}" rel="noopener" target="_blank">{n}</a></li>' for n, u in SUBSCRIBE)
        return keep_raw(f'<ul class="subscribe-links">{links}</ul>')

    h = re.sub(r"\[podcast_subscribe[^\]]*\]", sub_subscribe, h)
    h = re.sub(r"\[formidable[^\]]*\]", lambda m: keep_raw(
        '<p class="notice">Send us a note at <a href="mailto:hello@erasingshame.com">hello@erasingshame.com</a>.</p>'), h)
    h = re.sub(r"\[qsm[^\]]*\]", lambda m: keep_raw(
        '<p class="notice">The interactive quiz from the old site is not available on this version of the site. '
        'Please <a href="/contact/">contact us</a> if you would like to take the assessment.</p>'), h)
    h = re.sub(r"\[embed[^\]]*\](.*?)\[/embed\]", lambda m: keep_raw(embed_html(m.group(1))), h, flags=re.S)
    h = re.sub(r"\[(audio|video)[^\]]*?(?:src|mp3|m4a|mp4)=\"([^\"]+)\"[^\]]*\](?:\s*\[/\1\])?",
               lambda m: keep_raw(embed_html(m.group(2))), h)
    # bare embeddable URL on its own line (classic-editor oEmbed)
    h = re.sub(r"(?m)^\s*(https?://(?:www\.)?(?:youtube\.com|youtu\.be|open\.spotify\.com)/\S+)\s*$",
               lambda m: keep_raw(embed_html(m.group(1))), h)
    return h


def wpautop(h):
    blocks = re.split(r"\n\s*\n", h.replace("\r\n", "\n"))
    out = []
    for b in blocks:
        b = b.strip()
        if not b:
            continue
        if re.match(r"<(p|div|h\d|ul|ol|li|blockquote|figure|iframe|table|pre|hr|form|script|style)\b", b, re.I) or b.startswith("ZZRAW"):
            out.append(b)
        else:
            out.append("<p>" + b.replace("\n", "<br>\n") + "</p>")
    return "\n\n".join(out)


# ---------------------------------------------------------------- block parsing
BLOCK_RE = re.compile(r"<!--\s+(/)?wp:([a-z0-9/-]+)(\s+(\{.*?\}))?\s+(/)?-->", re.S)


def parse_blocks(s):
    """Return list of (name, attrs, inner_html, children) for top-level blocks; freeform text as ('freeform',...)."""
    out, pos, stack = [], 0, []
    for m in BLOCK_RE.finditer(s):
        closing, name, _, attrs, selfclose = m.groups()
        if not stack and m.start() > pos and s[pos:m.start()].strip():
            out.append(("freeform", {}, s[pos:m.start()], None))
        if closing:
            if stack and stack[-1][0] == name:
                n, a, start, depth_out = stack.pop()
                if not stack:
                    inner = s[start:m.start()]
                    out.append((n, a, inner, None))
                    pos = m.end()
            continue
        try:
            a = json.loads(attrs) if attrs else {}
        except Exception:
            a = {}
        if selfclose:
            if not stack:
                out.append((name, a, "", None))
                pos = m.end()
        else:
            stack.append((name, a, m.end(), None))
            if len(stack) == 1:
                pass
    if pos < len(s) and s[pos:].strip() and not stack:
        out.append(("freeform", {}, s[pos:], None))
    return out


reusable = {}


def render_blocks(s, depth=0):
    """Turn WP block markup into an HTML string with raw placeholders for complex parts."""
    if "<!-- wp:" not in s:
        return wpautop(shortcodes(s))
    parts = []
    for name, a, inner, _ in parse_blocks(s):
        if name in ("embed",) or name.startswith("core-embed/"):
            url = a.get("url") or (re.search(r"https?://\S+", re.sub(r"<[^>]+>", " ", inner)) or [None])[0]
            if url:
                cap = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", inner, re.S)
                parts.append(keep_raw(embed_html(url)))
                if cap:
                    parts.append(f"<p class=\"caption\"><em>{cap.group(1)}</em></p>")
        elif name == "block":
            ref = a.get("ref")
            parts.append(render_blocks(reusable.get(str(ref), ""), depth + 1))
        elif name in ("latest-posts", "query"):
            count = a.get("postsToShow") or (a.get("query") or {}).get("perPage") or 10
            layout = a.get("postLayout", "list")
            parts.append(f"\n\n<p>%%EPISODE_LIST:{count}:{layout}%%</p>\n\n")
        elif name in ("html",):
            parts.append(keep_raw(shortcodes_inline_safe(inner)))
        elif name == "shortcode":
            parts.append(shortcodes(inner))
        elif name in ("paragraph", "heading", "list", "separator", "freeform", "list-item", "spacer", "more", "nextpage"):
            parts.append(shortcodes(inner if name != "freeform" else wpautop(inner)))
        elif name in ("audio", "video", "file"):
            src = re.search(r'(?:src|href)="([^"]+)"', inner)
            parts.append(keep_raw(embed_html(src.group(1))) if src else keep_raw(inner))
        else:
            # image, quote, buttons, columns, details, gallery, table, group, cover...
            if "<!-- wp:" in inner and any(k in inner for k in ("wp:embed", "core-embed", "wp:block ", "wp:shortcode")):
                inner = render_blocks(inner, depth + 1)
                inner = re.sub(r"\n*ZZRAW(\d+)ZZ\n*", lambda m: raw_store[int(m.group(1))], inner)
            parts.append(keep_raw(inner))
    return "\n\n".join(p for p in parts if p and p.strip())


def shortcodes_inline_safe(h):
    h = re.sub(r"\[podcast_subscribe[^\]]*\]", lambda m: raw_store[int(re.search(r"\d+", shortcodes(m.group(0))).group())], h)
    return h


def to_markdown(content):
    global raw_store
    raw_store = []
    h = render_blocks(content)
    h = rewrite_urls(h)
    text = md(h, heading_style="ATX", bullets="-", escape_underscores=False, escape_asterisks=False,
              strip=["span"], keep_inline_images_in=["a", "li", "p", "td"])
    text = re.sub(r"ZZRAW(\d+)ZZ", lambda m: "\n\n" + raw_store[int(m.group(1))] + "\n\n", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"
    return text


def plain_excerpt(content, n=220):
    x = re.sub(r"<!--.*?-->", "", content, flags=re.S)
    x = re.sub(r"<(figure|iframe|script|style)[^>]*>.*?</\1>", "", x, flags=re.S | re.I)
    x = re.sub(r"\[[^\]]+\]", "", x)
    x = re.sub(r"https?://\S+", "", x)
    x = html.unescape(re.sub(r"<[^>]+>", " ", x))
    x = re.sub(r"\s+", " ", x).strip()
    if len(x) > n:
        x = x[:n].rsplit(" ", 1)[0] + "…"
    return x


def yaml_str(v):
    return json.dumps(v, ensure_ascii=False)


def frontmatter(d):
    lines = ["---"]
    for k, v in d.items():
        if v is None or v == [] or (v == "" and k != "path"):
            continue
        lines.append(f"{k}: {yaml_str(v)}")
    lines.append("---")
    return "\n".join(lines) + "\n\n"


def clean_seo(s, title):
    s = (s or "").strip()
    if not s or "#" in s:
        return None
    return html.unescape(s)


# ---------------------------------------------------------------- main
def main(xml_path):
    ch = ET.parse(xml_path).getroot().find("channel")
    items = ch.findall("item")

    cats = {}
    for c in ch.findall("wp:category", NS):
        slug = t(c, "wp:category_nicename")
        cats[slug] = {"slug": slug, "name": html.unescape(t(c, "wp:cat_name")),
                      "parent": t(c, "wp:category_parent") or None,
                      "description": t(c, "wp:category_description")}
    tags = {}
    for tg in ch.findall("wp:tag", NS):
        slug = t(tg, "wp:tag_slug")
        tags[slug] = {"slug": slug, "name": html.unescape(t(tg, "wp:tag_name"))}

    attachments = {}
    for it in items:
        pt = t(it, "wp:post_type")
        if pt == "attachment":
            attachments[t(it, "wp:post_id")] = rewrite_urls(t(it, "wp:attachment_url"))
        if pt == "wp_block":
            reusable[t(it, "wp:post_id")] = t(it, "content:encoded")

    pages_by_id = {}
    for it in items:
        if t(it, "wp:post_type") == "page":
            pages_by_id[t(it, "wp:post_id")] = it

    posts_dir = ROOT / "src/content/posts"
    pages_dir = ROOT / "src/content/pages"
    for d in (posts_dir, pages_dir):
        d.mkdir(parents=True, exist_ok=True)
        for f in d.rglob("*.md"):
            f.unlink()

    redirects = {}
    used_tags = set()
    n_posts = n_pages = 0
    for it in items:
        pt, status = t(it, "wp:post_type"), t(it, "wp:status")
        if pt not in ("post", "page") or status != "publish":
            continue
        m = meta(it)
        link = rewrite_urls(t(it, "link"))
        path = link.strip("/")
        title = html.unescape(t(it, "title")).strip()
        content = t(it, "content:encoded")
        body = to_markdown(content)
        seo_title = clean_seo(m.get("_aioseo_title"), title)
        desc = clean_seo(m.get("_aioseo_description"), title) or plain_excerpt(t(it, "excerpt:encoded")) or plain_excerpt(content)
        thumb = attachments.get(m.get("_thumbnail_id", ""))
        yid = None
        for u in re.findall(r"(https?://(?:www\.)?(?:youtube\.com|youtu\.be)/[^\s\"<\\]+)", content):
            yid = yt_id(u)
            if yid:
                break
        audio = None
        if m.get("enclosure"):
            audio = m["enclosure"].split("\n")[0].strip()
            if "<audio" not in body and "embed-audio" not in body and "embed-video" not in body:
                body = f'<figure class="embed embed-file"><audio controls preload="none" src="{audio}"></audio></figure>\n\n' + body
        comments = []
        for c in it.findall("wp:comment", NS):
            if t(c, "wp:comment_approved") == "1" and t(c, "wp:comment_type") in ("", "comment"):
                comments.append({"author": html.unescape(t(c, "wp:comment_author")),
                                 "date": t(c, "wp:comment_date"),
                                 "content": html.escape(html.unescape(re.sub(r"<[^>]+>", "", t(c, "wp:comment_content"))))})
        fm = {
            "title": title,
            "wpId": int(t(it, "wp:post_id")),
            "date": t(it, "wp:post_date").replace(" ", "T"),
            "modified": t(it, "wp:post_modified").replace(" ", "T"),
            "seoTitle": seo_title,
            "description": desc,
            "thumbnail": thumb,
            "youtube": yid,
            "audio": audio,
        }
        if pt == "post":
            cs = [x.get("nicename") for x in it.findall("category") if x.get("domain") == "category"]
            ts = [x.get("nicename") for x in it.findall("category") if x.get("domain") == "post_tag"]
            used_tags.update(ts)
            fm.update({"slug": path, "categories": cs, "tags": ts})
            if comments:
                fm["comments"] = comments
            (posts_dir / f"{path}.md").write_text(frontmatter(fm) + body, encoding="utf-8")
            n_posts += 1
            if m.get("_wp_old_slug") and m["_wp_old_slug"] != path:
                redirects[m["_wp_old_slug"]] = f"/{path}/"
            for pm in it.findall("wp:postmeta", NS):
                if t(pm, "wp:meta_key") == "_wp_old_slug" and t(pm, "wp:meta_value") != path:
                    redirects[t(pm, "wp:meta_value")] = f"/{path}/"
        else:
            fm.update({"path": path, "menuOrder": int(t(it, "wp:menu_order") or 0)})
            if t(it, "wp:post_id") == "10":  # "Episodes" page lists recent episodes below its intro
                body += "\n<p>%%EPISODE_LIST:24:grid%%</p>\n\n<p class=\"center\"><a class=\"button\" href=\"/latest-episodes/\">Browse all episodes</a></p>\n"
            fname = (path or "home") + ".md"
            out = pages_dir / fname
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(frontmatter(fm) + body, encoding="utf-8")
            n_pages += 1

    # Short aliases that the old site resolved (WordPress redirects / plugin rules)
    redirects.update({
        "all-episodes": "/latest-episodes/",
        "faqs": "/about/faqs/",
        "history": "/about/history/",
        "survey": "/mental-health-asian-americans/",
        "slides": "https://docs.google.com/presentation/d/e/2PACX-1vTCvy6MjeUw8cW9C-r8_pF8OJoSclrwlPIYxK8HCSsdxlxdsBFESzCLHHKIPVr3ZmODMosS8nsce401/pub?start=false&loop=false&delayms=30000",
        "iheartradio": "https://www.iheart.com/podcast/269-erasing-shame-54156786/",
        "youtube": "https://www.youtube.com/erasingshame/",
        "itunes": "https://podcasts.apple.com/us/podcast/erasing-shame/id1343617731",
        "apple-podcasts": "https://podcasts.apple.com/us/podcast/erasing-shame/id1343617731",
        "spotify": "https://open.spotify.com/show/25POs60z8i5rgQ0DzCB8kd",
        "donate": "https://camh.network/donation",
        "faq": "/about/faqs/",
        "2018-summer-series": "/mental-health-asian-americans/",
        "season6": "/category/episodes/season6/",
        "season8": "/category/episodes/season8/",
        "byvincentmo": "https://drive.google.com/file/d/1rHuFcD6t3HLy6CLQkvrkoh_1v8vp0c9b/view",
    })

    data = ROOT / "src/data"
    data.mkdir(parents=True, exist_ok=True)
    (data / "taxonomy.json").write_text(json.dumps({
        "categories": list(cats.values()),
        "tags": [v for k, v in tags.items() if k in used_tags],
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    (data / "redirects.json").write_text(json.dumps(redirects, indent=2), encoding="utf-8")

    # media: everything referenced + all attachment originals
    for u in attachments.values():
        if u.startswith("/wp-content/uploads/"):
            media.add(u)
    media.add("/wp-content/uploads/2018/06/erasing-shame-250px-white.png")
    media.add("/wp-content/uploads/2018/06/erasing-shame-250px-white-150x150.png")
    clean = sorted({re.sub(r"\.webp$", "", m) if re.search(r"\.(jpe?g|png|gif)\.webp$", m, re.I) else m for m in media})
    (ROOT / "scripts/media-manifest.txt").write_text("\n".join(clean) + "\n", encoding="utf-8")
    print(f"posts={n_posts} pages={n_pages} media={len(clean)} redirects={len(redirects)}")


if __name__ == "__main__":
    main(sys.argv[1])
