#!/usr/bin/env python3
"""Build the Walkin24 Interview Question Bank site.

Reads Markdown pages from content/, writes a static site to docs/.
GitHub Pages serves docs/ (Settings > Pages > Deploy from a branch > main /docs).

Usage: pip install markdown && python build.py
"""
import datetime
import html
import json
import re
from pathlib import Path
from urllib.parse import urlparse

import markdown

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
ASSETS = ROOT / "assets"
OUT = ROOT / "docs"
CONFIG = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
TODAY = datetime.date.today().isoformat()

# Words used for the count on each section card.
COUNT_UNIT = {
    "hr-interview-questions": "questions",
    "behavioural-interview-questions-star-method": "questions",
    "technical-interview-questions-for-freshers": "questions",
    "group-discussion-tips-and-topics": "topics",
    "questions-to-ask-the-interviewer": "questions",
    "interview-prep-checklist": "steps",
    "tell-me-about-yourself": None,
}
# Pages whose numbered questions add up to the headline total.
TOTAL_PAGES = [
    "hr-interview-questions",
    "behavioural-interview-questions-star-method",
    "technical-interview-questions-for-freshers",
]


def parse_page(path):
    raw = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    if not match:
        raise SystemExit(f"{path.name}: missing front matter")
    meta = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    meta["order"] = int(meta.get("order", 99))
    body = match.group(2)
    if "- [ ]" in body:
        meta["count"] = len(re.findall(r"^- \[ \] ", body, re.M))
    else:
        meta["count"] = len(re.findall(r"^### \d+\. ", body, re.M))
    meta["body"] = body
    return meta


def page_url(slug):
    return "index.html" if slug == "index" else f"{slug}.html"


def canonical(slug):
    base = CONFIG["site_url"].rstrip("/")
    return f"{base}/" if slug == "index" else f"{base}/{slug}.html"


def slugify(value, separator="-"):
    value = re.sub(r"^\d+\.\s*", "", value)
    value = re.sub(r"[^\w\s-]", "", value.lower())
    return re.sub(r"[\s_-]+", separator, value).strip(separator)[:80]


def render_markdown(text):
    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "toc", "attr_list", "sane_lists"],
        extension_configs={"toc": {"slugify": slugify, "toc_depth": "2-3"}},
    )
    out = md.convert(text)
    return out, md.toc_tokens


def tasks_to_checkboxes(body_html, slug):
    counter = {"n": 0}

    def repl(match):
        counter["n"] += 1
        item_id = f"{slug}-{counter['n']}"
        return (
            f'<li class="task"><label><input type="checkbox" data-task="{item_id}"> '
            f"<span>{match.group(1)}</span></label></li>"
        )

    body_html = re.sub(r"<li>\[ \] (.*?)</li>", repl, body_html, flags=re.S)
    body_html = re.sub(r"<ul>(\s*<li class=\"task\">)", r'<ul class="tasks">\1', body_html)
    return body_html


def external_links(body_html):
    # Open links to other sites in a new tab; keep them followed.
    return re.sub(
        r'<a href="(https?://[^"]+)">',
        r'<a href="\1" target="_blank" rel="noopener">',
        body_html,
    )


def toc_html(tokens, slug):
    if slug == "index":
        return ""
    items = []
    for h2 in tokens:
        if h2["level"] != 2:
            continue
        items.append(
            f'<li><a href="#{h2["id"]}">{h2["name"]}</a></li>'
        )
    if len(items) < 3:
        return ""
    return (
        '<nav class="toc" aria-label="On this page"><p class="toc-title">On this page</p><ol>'
        + "".join(items)
        + "</ol></nav>"
    )


def section_cards(pages):
    cards = []
    for page in pages:
        if page["slug"] == "index":
            continue
        unit = COUNT_UNIT.get(page["slug"])
        badge = f'<span class="badge">{page["count"]} {unit}</span>' if unit else '<span class="badge">Guide</span>'
        cards.append(
            f'<a class="card" href="{page_url(page["slug"])}">'
            f"{badge}<h3>{html.escape(page['nav'])}</h3>"
            f"<p>{html.escape(page['description_plain'])}</p></a>"
        )
    return '<div class="cards">' + "".join(cards) + "</div>"


def json_ld(page, pages):
    brand = {"@type": "Organization", "name": CONFIG["brand_name"], "url": CONFIG["brand_url"]}
    website = {
        "@type": "WebSite",
        "@id": canonical("index") + "#website",
        "name": CONFIG["site_name"],
        "url": canonical("index"),
        "inLanguage": CONFIG["language"],
        "publisher": brand,
    }
    if page["slug"] == "index":
        graph = [website]
    else:
        graph = [
            website,
            {
                "@type": "WebPage",
                "name": page["title"],
                "description": page["description"],
                "url": canonical(page["slug"]),
                "inLanguage": CONFIG["language"],
                "isPartOf": {"@id": canonical("index") + "#website"},
                "publisher": brand,
                "dateModified": TODAY,
                "license": "https://creativecommons.org/licenses/by/4.0/",
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": canonical("index")},
                    {"@type": "ListItem", "position": 2, "name": page["nav"], "item": canonical(page["slug"])},
                ],
            },
        ]
    data = {"@context": "https://schema.org", "@graph": graph}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + "</script>"


def layout(page, pages, body_html, toc):
    title = page["title"] if page["slug"] == "index" else f"{page['title']} | Walkin24"
    nav_links = []
    for p in pages:
        current = ' aria-current="page"' if p["slug"] == page["slug"] else ""
        nav_links.append(f'<a href="{page_url(p["slug"])}"{current}>{html.escape(p["nav"])}</a>')
    nav = "".join(nav_links)
    base_tag = ""
    if page["slug"] == "404":
        base_path = urlparse(CONFIG["site_url"]).path.rstrip("/") + "/"
        base_tag = f'<base href="{base_path}">\n'

    cta = (
        '<aside class="cta"><p>' + html.escape(page["cta_text"]) + "</p>"
        f'<a class="button" href="{page["cta_link"]}" target="_blank" rel="noopener">{html.escape(page["cta_label"])}</a></aside>'
    )
    checklist_tools = ""
    if page["slug"] == "interview-prep-checklist":
        checklist_tools = (
            '<div class="check-tools"><span id="progress" aria-live="polite"></span>'
            '<button type="button" id="print">Print checklist</button>'
            '<button type="button" id="reset">Reset ticks</button></div>'
        )
        body_html = body_html.replace("</h1>", "</h1>" + checklist_tools, 1)
    desc = html.escape(page["description"])
    return f"""<!doctype html>
<html lang="{CONFIG['language']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{base_tag}<title>{html.escape(title)}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical(page['slug'])}">
<meta property="og:type" content="{'website' if page['slug'] == 'index' else 'article'}">
<meta property="og:site_name" content="{html.escape(CONFIG['site_name'])}">
<meta property="og:title" content="{html.escape(page['title'])}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canonical(page['slug'])}">
<meta name="twitter:card" content="summary">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%234338ca'/%3E%3Ctext x='16' y='22' font-family='Arial' font-size='16' font-weight='700' fill='white' text-anchor='middle'%3EW%3C/text%3E%3C/svg%3E">
<link rel="stylesheet" href="assets/style.css">
{json_ld(page, pages)}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="index.html"><span class="logo">W</span><span>Walkin24 <strong>Interview Question Bank</strong></span></a>
    <a class="header-cta" href="{CONFIG['brand_url']}" target="_blank" rel="noopener">Practise free on Walkin24</a>
  </div>
  <nav class="site-nav wrap" aria-label="Sections">{nav}</nav>
</header>
<div class="wrap layout{' has-toc' if toc else ''}">
  <main id="main" class="content">
{body_html}
{cta}
  </main>
  {('<aside class="sidebar">' + toc + '</aside>') if toc else ''}
</div>
<footer class="site-footer">
  <div class="wrap">
    <p><strong>{html.escape(CONFIG['site_name'])}</strong> is a free, open resource by <a href="{CONFIG['brand_url']}">Walkin24</a>, the free AI interview practice and resume builder platform built in India.</p>
    <p>Content is licensed under <a href="https://creativecommons.org/licenses/by/4.0/" rel="license noopener" target="_blank">CC BY 4.0</a>. Suggest a question or fix on <a href="{CONFIG['repo_url']}" target="_blank" rel="noopener">GitHub</a>. Last updated {TODAY}.</p>
  </div>
</footer>
<script src="assets/site.js" defer></script>
</body>
</html>
"""


def main():
    pages = [parse_page(p) for p in sorted(CONTENT.glob("*.md"))]
    pages.sort(key=lambda p: p["order"])
    by_slug = {p["slug"]: p for p in pages}
    total = sum(by_slug[s]["count"] for s in TOTAL_PAGES if s in by_slug)

    for page in pages:
        for key in ("title", "description"):
            page[key] = page[key].replace("{{total}}", str(total)).replace("{{count}}", str(page["count"]))
        page["description_plain"] = page["description"]

    OUT.mkdir(exist_ok=True)
    (OUT / "assets").mkdir(exist_ok=True)
    for asset in ASSETS.iterdir():
        (OUT / "assets" / asset.name).write_bytes(asset.read_bytes())

    for page in pages:
        body = (
            page["body"]
            .replace("{{count}}", str(page["count"]))
            .replace("{{total}}", str(total))
            .replace("{{repo_url}}", CONFIG["repo_url"])
        )
        body_html, tokens = render_markdown(body)
        body_html = body_html.replace("<p>{{sections}}</p>", section_cards(pages))
        body_html = tasks_to_checkboxes(body_html, page["slug"])
        body_html = external_links(body_html)
        toc = toc_html(tokens, page["slug"])
        (OUT / page_url(page["slug"])).write_text(layout(page, pages, body_html, toc), encoding="utf-8")

    urls = "".join(
        f"<url><loc>{canonical(p['slug'])}</loc><lastmod>{TODAY}</lastmod></url>" for p in pages
    )
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n',
        encoding="utf-8",
    )
    (OUT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {CONFIG['site_url'].rstrip('/')}/sitemap.xml\n", encoding="utf-8"
    )
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    not_found = {
        "slug": "404", "nav": "Page not found", "title": "Page not found",
        "description": "This page does not exist. Go back to the Walkin24 Interview Question Bank.",
        "cta_text": "Looking for interview practice? Try a free Walkin24 AI mock interview.",
        "cta_link": "https://walkin24.com/ai-interview", "cta_label": "Start a free mock interview",
    }
    body_404 = '<h1>Page not found</h1><p>This page does not exist. Go to the <a href="index.html">question bank home page</a>.</p>'
    (OUT / "404.html").write_text(layout(not_found, pages, body_404, ""), encoding="utf-8")

    for page in pages:
        print(f"{page_url(page['slug']):55} {page['count']:>3}")
    print(f"Total interview questions: {total}")


if __name__ == "__main__":
    main()
