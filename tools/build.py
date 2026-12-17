#!/usr/bin/env python3
"""Build the VIVIDAD blog-style site from content/posts/*.md.

Generates:
  /index.html                     blog home
  /about/ /services/ /contact/ /privacy/ /family/   fixed pages
  /<category>/index.html          category list (insights, dev, travel, food)
  /<category>/<slug>/index.html   posts
  /404.html, /sitemap.xml, /llms.txt, /feed.xml
  images/og/<name>.jpg            1200x630 link-preview images

Not generated (hand-edited): /ko/, robots.txt, ads.txt.

Usage:
  python tools/build.py
  python tools/build.py --photos <path to feelsphoto repo>   # copy new photos into images/blog/

Post front matter (between --- lines):
  title, description, date (YYYY-MM-DD), category, cover (photo id), tags (comma separated)
Body: Markdown subset — ## / ### headings, paragraphs, - and 1. lists, > notes,
  **bold**, `code`, [text](url), tables (| a | b |), and photo lines:
  ![alt text](photo-id "caption")
English: content/posts-en/<same file name>.md holds the English version of a post
  (front matter: title, optional seo_title for a shorter <title>, description, tags;
  date, category and cover come from the Korean file).
  It builds to /en/<category>/<slug>/. The build prints which posts still lack an English version.
Requires Pillow (pip install pillow).
"""
import argparse
import datetime as dt
import html
import json
import re
import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content" / "posts"
CONTENT_EN = ROOT / "content" / "posts-en"  # English versions: same file name, front matter title/description/tags
BLOG_IMG = ROOT / "images" / "blog"
OG_DIR = ROOT / "images" / "og"

SITE = "https://vividad.net"
SITE_NAME = "VIVIDAD 비비다드"
COMPANY = "VIVIDAD Co., Ltd."
COMPANY_KO = "비비다드"
GTM_ID = "GTM-WR3G9X2Z"
ADSENSE = "ca-pub-6427444964110240"
FORM_ACTION = "https://formspree.io/f/mvkgrpbe"
VERSION = "20261216-4"  # bump when assets/css/site.css changes
YEAR = 2026
OFFICES = [
    ("제주도 본사", "제주특별자치도 제주시 한림읍 귀덕로 82, 2층", "2F, 82, Gwideok-ro, Hallim-eup, Jeju-si, Jeju-do, Republic of Korea"),
    ("서울 사무소", "서울특별시 구로구 디지털로31길 12, 2층", "2F-37, 12, Digital-ro 31-gil, Guro-gu, Seoul, Republic of Korea"),
]

CATEGORIES = {
    "insights": ("인사이트", "퍼포먼스 마케팅 실무에서 쓰는 지표, 매체, 운영 방법을 정리합니다."),
    "dev": ("개발노트", "웹과 앱 서비스를 직접 만들고 운영하며 배운 것을 기록합니다."),
    "travel": ("여행", "VIVIDAD가 직접 걷고 찍은 풍경을 사진과 함께 기록합니다."),
    "food": ("맛집기록", "길 위에서 만난 한 끼를 사진으로 기록합니다."),
}

NAV = [
    ("/about/", "회사소개"),
    ("/services/", "서비스"),
    ("/insights/", "인사이트"),
    ("/dev/", "개발노트"),
    ("/travel/", "여행"),
    ("/food/", "맛집기록"),
    ("/gallery/", "갤러리"),
    ("/contact/", "문의"),
]

CATEGORIES_EN = {
    "insights": ("Insights", "Practical notes on the metrics, media and methods we use in performance marketing."),
    "dev": ("Dev Notes", "What we learned building and running web and app services ourselves."),
    "travel": ("Travel", "Places VIVIDAD has walked and photographed, recorded with pictures."),
    "food": ("Food", "Meals we found along the way, recorded with photographs."),
}
NAV_EN = [
    ("/en/about/", "About"),
    ("/en/services/", "Services"),
    ("/en/insights/", "Insights"),
    ("/en/dev/", "Dev Notes"),
    ("/en/travel/", "Travel"),
    ("/en/food/", "Food"),
    ("/en/gallery/", "Gallery"),
    ("/en/contact/", "Contact"),
]
# Korean page -> English counterpart (hreflang pairs)
LANG_PAIRS = {"/": "/en/", "/about/": "/en/about/", "/services/": "/en/services/",
              "/contact/": "/en/contact/", "/gallery/": "/en/gallery/", "/privacy/": "/en/privacy/"}
LANG_PAIRS.update({f"/{c}/": f"/en/{c}/" for c in CATEGORIES_EN})
LANG_PAIRS_REV = {v: k for k, v in LANG_PAIRS.items()}  # posts are added in main()

ORG_ID = f"{SITE}/#organization"
ORG = {
    "@type": "Organization",
    "@id": ORG_ID,
    "name": COMPANY,
    "alternateName": ["VIVIDAD", "비비다드", "비비다드(VIVIDAD)"],
    "url": f"{SITE}/",
    "logo": f"{SITE}/images/vividad_CI_r.png",
    "slogan": "OUR EXPERIENCE YOUR SUCCESS",
    "description": "비비다드(VIVIDAD)는 디지털 퍼포먼스 마케팅, 애드테크, 웹·앱 서비스 개발을 하는 회사입니다.",
    "address": [
        {"@type": "PostalAddress", "name": "Seoul Office (서울 사무소)", "streetAddress": "디지털로31길 12, 2층",
         "addressLocality": "구로구", "addressRegion": "서울특별시", "addressCountry": "KR"},
        {"@type": "PostalAddress", "name": "Jeju Headquarters (제주도 본사)", "streetAddress": "한림읍 귀덕로 82, 2층",
         "addressLocality": "제주시", "addressRegion": "제주특별자치도", "addressCountry": "KR"},
    ],
    "contactPoint": {"@type": "ContactPoint", "contactType": "customer support", "url": f"{SITE}/contact/",
                     "availableLanguage": ["Korean", "English"]},
    "knowsAbout": ["디지털 퍼포먼스 마케팅", "앱 이용자 확보(UA)", "검색광고", "배너광고", "애드테크",
                   "웹 개발", "앱 개발", "검색엔진 최적화"],
    "brand": {"@type": "Brand", "name": "AD Safari", "url": "https://ad-safari.co.kr/"},
}


# ---------------------------------------------------------------- helpers
def esc(s):
    return html.escape(s, quote=True)


def photo_info(pid):
    """Return (width, height, sm_width, sm_height) for images/blog/<pid>.webp."""
    big = Image.open(BLOG_IMG / f"{pid}.webp")
    sm = Image.open(BLOG_IMG / f"{pid}-sm.webp")
    return big.size + sm.size


def img_tag(pid, alt, sizes="(min-width: 760px) 720px, 100vw", lazy=True, cls=""):
    w, h, sw, sh = photo_info(pid)
    attrs = 'loading="lazy" decoding="async"' if lazy else 'fetchpriority="high"'
    c = f' class="{cls}"' if cls else ""
    return (f'<img{c} src="/images/blog/{pid}-sm.webp" '
            f'srcset="/images/blog/{pid}-sm.webp {sw}w, /images/blog/{pid}.webp {w}w" '
            f'sizes="{sizes}" width="{w}" height="{h}" alt="{esc(alt)}" {attrs}>')


def inline(s):
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)

    def link(m):
        text, url = m.group(1), html.unescape(m.group(2))
        ext = url.startswith("http") and not url.startswith(SITE)
        extra = ' target="_blank" rel="noopener"' if ext else ""
        return f'<a href="{esc(url)}"{extra}>{text}</a>'

    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, s)


def slugify(text):
    t = re.sub(r"[^\w가-힣\s-]", "", text).strip().lower()
    return re.sub(r"\s+", "-", t)[:40]


def markdown(md, used_photos):
    """Tiny Markdown subset converter. Returns (html, toc list)."""
    out, toc = [], []
    lines = md.strip("\n").split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        m = re.match(r'^!\[(.*?)\]\(([\w-]+)(?:\s+"(.*)")?\)\s*$', line)
        if m:
            alt, pid, cap = m.group(1), m.group(2), m.group(3)
            used_photos.append(pid)
            fig = img_tag(pid, alt)
            capt = f"<figcaption>{inline(cap)}</figcaption>" if cap else ""
            out.append(f"<figure>{fig}{capt}</figure>")
            i += 1
            continue
        m = re.match(r"^(#{2,3})\s+(.*)$", line)
        if m:
            lvl, text = len(m.group(1)), m.group(2)
            hid = slugify(text)
            if lvl == 2:
                toc.append((hid, text))
            out.append(f'<h{lvl} id="{hid}">{inline(text)}</h{lvl}>')
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not re.match(r"^:?-+:?$", r[0])]
            t = "<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead>"
            t += "<tbody>" + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body) + "</tbody>"
            out.append(f'<div class="table-wrap"><table>{t}</table></div>')
            continue
        if re.match(r"^(-|\d+\.)\s", line):
            ordered = bool(re.match(r"^\d+\.", line))
            items = []
            while i < len(lines) and re.match(r"^(-|\d+\.)\s", lines[i]):
                items.append(re.sub(r"^(-|\d+\.)\s+", "", lines[i]))
                i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        if line.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(lines[i].lstrip("> ").rstrip())
                i += 1
            out.append('<aside class="note">' + "<br>".join(inline(b) for b in buf) + "</aside>")
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{2,3}\s|!\[|\||-\s|\d+\.\s|>)", lines[i]):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>" + inline(" ".join(buf)) + "</p>")
    return "\n".join(out), toc


def read_post(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    meta = {}
    for ln in m.group(1).split("\n"):
        k, _, v = ln.partition(":")
        meta[k.strip()] = v.strip()
    meta["tags"] = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
    meta["slug"] = path.stem
    meta["body_md"] = m.group(2)
    meta["url"] = f"/{meta['category']}/{meta['slug']}/"
    return meta


def read_post_en(ko):
    """English version of a Korean post; dates, category and cover come from the Korean file."""
    path = CONTENT_EN / f"{ko['slug']}.md"
    if not path.exists():
        return None
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    meta = {k: ko[k] for k in ("date", "category", "cover", "slug") if k in ko}
    if "updated" in ko:
        meta["updated"] = ko["updated"]
    for ln in m.group(1).split("\n"):
        k, _, v = ln.partition(":")
        if k.strip() in ("title", "seo_title", "description", "tags"):
            meta[k.strip()] = v.strip()
    meta["tags"] = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
    meta["body_md"] = m.group(2)
    meta["url"] = f"/en/{meta['category']}/{meta['slug']}/"
    meta["lang"] = "en"
    return meta


def text_len(html_s):
    return len(re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", html_s)))


def make_og(pid, name, title=None):
    """Center-crop a blog photo into a 1200x630 JPG."""
    OG_DIR.mkdir(parents=True, exist_ok=True)
    out = OG_DIR / f"{name}.jpg"
    src = BLOG_IMG / f"{pid}.webp"
    if out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
        return f"/images/og/{name}.jpg"
    im = Image.open(src).convert("RGB")
    tw, th = 1200, 630
    scale = max(tw / im.width, th / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    left, top = (im.width - tw) // 2, (im.height - th) // 2
    im.crop((left, top, left + tw, top + th)).save(out, "JPEG", quality=82, optimize=True, progressive=True)
    return f"/images/og/{name}.jpg"


# ---------------------------------------------------------------- templates
def head(title, desc, path, og_image="/images/og-image.jpg", og_type="website", jsonld=None,
         robots="index, follow, max-image-preview:large", ads=True, extra="", lang="ko"):
    url = SITE + path
    ko_path = LANG_PAIRS_REV.get(path, path if path in LANG_PAIRS else None)
    alt = ""
    if ko_path:
        en_path = LANG_PAIRS[ko_path]
        alt = (f'<link rel="alternate" hreflang="ko" href="{SITE}{ko_path}">\n'
               f'<link rel="alternate" hreflang="en" href="{SITE}{en_path}">\n'
               f'<link rel="alternate" hreflang="x-default" href="{SITE}{ko_path}">\n')
    locale, locale_alt = ("en_US", "ko_KR") if lang == "en" else ("ko_KR", "en_US")
    ld = ""
    if jsonld:
        ld = ('<script type="application/ld+json">'
              + json.dumps({"@context": "https://schema.org", "@graph": jsonld}, ensure_ascii=False)
              + "</script>")
    adsense = (f'<meta name="google-adsense-account" content="{ADSENSE}">\n'
               f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE}" crossorigin="anonymous"></script>'
               if ads else "")
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- Google Tag Manager -->
<script async src="https://www.googletagmanager.com/gtm.js?id={GTM_ID}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
</script>
<!-- End Google Tag Manager -->
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{robots}">
<meta name="author" content="{COMPANY}">
<meta name="theme-color" content="#ffffff">
<link rel="canonical" href="{url}">
{alt}
<link rel="icon" href="/favicon.ico">
<link rel="apple-touch-icon" href="/images/vividad_CI_r.png">
<link rel="alternate" type="application/rss+xml" title="{SITE_NAME}" href="{SITE}/feed.xml">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:locale" content="{locale}">
<meta property="og:locale:alternate" content="{locale_alt}">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}{og_image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE}{og_image}">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="/assets/css/site.css?v={VERSION}">
{extra}{ld}
{adsense}
</head>
"""


def header(active="", lang="ko", path=None):
    cur = ' aria-current="page"'
    path = path or active or "/"
    if lang == "en":
        nav, home, skip, label = NAV_EN, "/en/", "Skip to content", "Main menu"
        switch = f'<a class="lang-switch" href="{LANG_PAIRS_REV.get(path, "/")}" hreflang="ko" lang="ko" title="한국어">KO</a>'
    else:
        nav, home, skip, label = NAV, "/", "본문 바로가기", "주요 메뉴"
        switch = f'<a class="lang-switch" href="{LANG_PAIRS.get(path, "/en/")}" hreflang="en" lang="en" title="English">EN</a>'
    items = "".join(f'<li><a href="{h}"{cur if h == active else ""}>{t}</a></li>' for h, t in nav)
    return f"""<body>
<a class="skip" href="#content">{skip}</a>
<header class="site-header">
  <div class="inner">
    <a class="logo" href="{home}" aria-label="VIVIDAD {'home' if lang == 'en' else '홈'}"><img src="/images/vividad_CI_r.png" alt="VIVIDAD" width="360" height="254"></a>
    <nav class="site-nav" aria-label="{label}"><ul>{items}</ul></nav>
    {switch}
  </div>
</header>
<main id="content">
"""


def footer(ads=True, lang="ko"):
    ad = f'<div class="inner footer-ad">{coupang_block(lang)}</div>\n{COUPANG_JS}\n' if ads else ""
    if lang == "en":
        offices = "".join(f"<li><strong>{n}</strong> {e}</li>" for n, e in (("Jeju HQ", OFFICES[0][2]), ("Seoul Office", OFFICES[1][2])))
        links = "".join(f'<li><a href="{h}">{t}</a></li>' for h, t in NAV_EN) + '<li><a href="/en/privacy/">Privacy</a></li><li><a href="/" lang="ko">한국어</a></li>'
        name_ko, menu = "", "Footer menu"
    else:
        offices = "".join(f"<li><strong>{n}</strong> {a}</li>" for n, a, _ in OFFICES)
        links = "".join(f'<li><a href="{h}">{t}</a></li>' for h, t in NAV) + '<li><a href="/privacy/">개인정보처리방침</a></li><li><a href="/en/" lang="en">English</a></li>'
        name_ko, menu = f" <span>{COMPANY_KO}</span>", "하단 메뉴"
    return f"""{ad}</main>
<footer class="site-footer">
  <div class="inner">
    <div class="footer-top">
      <div class="footer-brand">
        <p class="footer-name">{COMPANY}{name_ko}</p>
        <p class="footer-tag">OUR EXPERIENCE YOUR SUCCESS</p>
        <ul class="footer-office">{offices}</ul>
      </div>
      <nav class="footer-nav" aria-label="{menu}"><ul>{links}</ul></nav>
    </div>
    <p class="photo-copyright">{'All photographs on this site are original works by VIVIDAD. Unauthorized reproduction or use is prohibited.' if lang == 'en' else '이 사이트의 모든 사진은 VIVIDAD가 직접 촬영한 저작물로, 무단 복제 및 사용을 금합니다.<br><span lang="en">All photographs on this site are original works by VIVIDAD. Unauthorized reproduction or use is prohibited.</span>'}</p>
    <div class="footer-meta">
      <p>&copy; {YEAR} by {COMPANY} All rights reserved.</p>
      <details class="family-site">
        <summary>Family Site</summary>
        <ul>
          <li><a href="{SITE}/">VIVIDAD</a></li>
          <li><a href="https://ad-safari.co.kr/" target="_blank" rel="noopener">AD Safari</a></li>
        </ul>
      </details>
    </div>
  </div>
</footer>
</body>
</html>
"""


def fmt_date(d):
    y, m, dd = d.split("-")
    return f"{y}.{m}.{dd}"


def card(p, sizes="(min-width: 960px) 300px, (min-width: 600px) 45vw, 100vw"):
    cat = (CATEGORIES_EN if p.get("lang") == "en" else CATEGORIES)[p["category"]][0]
    return f"""<article class="card">
  <a href="{p['url']}">
    <div class="card-img">{img_tag(p['cover'], p['title'], sizes)}</div>
    <div class="card-body">
      <p class="card-cat">{cat}</p>
      <h3>{esc(p['title'])}</h3>
      <p class="card-desc">{esc(p['description'])}</p>
      <p class="card-date"><time datetime="{p['date']}">{fmt_date(p['date'])}</time></p>
    </div>
  </a>
</article>"""


def breadcrumb_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(items)]}


def breadcrumb_html(items, lang="ko"):
    parts = [f'<a href="{u}">{esc(n)}</a>' for n, u in items[:-1]] + [f'<span aria-current="page">{esc(items[-1][0])}</span>']
    return f'<nav class="breadcrumb" aria-label="{"Breadcrumb" if lang == "en" else "현재 위치"}">' + " <span aria-hidden=\"true\">/</span> ".join(parts) + "</nav>"


def write(path, content):
    f = ROOT / path.lstrip("/")
    if f.suffix != ".html" and not f.suffix:
        f = f / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content, encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- pages
def build_post(p, posts):
    en = p.get("lang") == "en"
    used = []
    body, toc = markdown(p["body_md"], used)
    p["photos"] = [p["cover"]] + [u for u in used if u != p["cover"]]
    p["chars"] = text_len(body)
    cat_name = (CATEGORIES_EN if en else CATEGORIES)[p["category"]][0]
    pre = "/en" if en else ""
    og = make_og(p["cover"], f"{p['category']}-{p['slug']}")
    crumbs = [("Home" if en else "홈", pre + "/"), (cat_name, f"{pre}/{p['category']}/"), (p["title"], p["url"])]
    related = [q for q in posts if q["category"] == p["category"] and q is not p][:3]
    if len(related) < 3:
        related += [q for q in posts if q["category"] != p["category"] and q is not p][: 3 - len(related)]
    ld = [
        {"@type": "BlogPosting", "@id": SITE + p["url"] + "#post", "headline": p["title"],
         "description": p["description"], "datePublished": p["date"],
         "dateModified": p.get("updated", p["date"]), "inLanguage": "en" if en else "ko-KR",
         "mainEntityOfPage": SITE + p["url"], "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID},
         "image": [f"{SITE}/images/blog/{x}.webp" for x in p["photos"][:6]],
         "articleSection": cat_name, "keywords": ", ".join(p["tags"]), "wordCount": p["chars"]},
        breadcrumb_ld(crumbs), ORG,
    ]
    toc_html = ""
    if len(toc) >= 3:
        tl = "Contents" if en else "목차"
        toc_html = (f'<nav class="toc" aria-label="{tl}"><p>{tl}</p><ol>'
                    + "".join(f'<li><a href="#{h}">{esc(t)}</a></li>' for h, t in toc) + "</ol></nav>")
    tags = "".join(f"<li>#{esc(t)}</li>" for t in p["tags"])
    minutes = max(1, round(p["chars"] / (1100 if en else 500)))
    rel = "".join(card(q) for q in related)
    html_s = head(f"{p.get('seo_title') or p['title']} | VIVIDAD", p["description"], p["url"], og, "article", ld,
                  extra=f'<meta property="article:published_time" content="{p["date"]}">\n', lang="en" if en else "ko")
    html_s += header(f"{pre}/{p['category']}/", "en" if en else "ko", p["url"])
    if en:
        author = ('<div><p><strong>VIVIDAD</strong></p><p>A Korean company in digital performance marketing, ad tech, and web and app development. '
                  'The words and photographs are by VIVIDAD.</p><p><a href="/en/about/">About</a> · <a href="/en/contact/">Contact</a></p></div>')
        read_t, rel_t = f"{minutes} min read", "Read next"
    else:
        author = ('<div><p><strong>VIVIDAD 비비다드</strong></p><p>디지털 퍼포먼스 마케팅, 애드테크, 웹·앱 서비스 개발을 하는 회사입니다. 글과 사진은 VIVIDAD가 직접 쓰고 찍었습니다.</p>'
                  '<p><a href="/about/">회사소개</a> · <a href="/contact/">문의하기</a></p></div>')
        read_t, rel_t = f"{minutes}분 읽기", "함께 읽기"
    html_s += f"""<article class="post">
  <header class="post-head">
    {breadcrumb_html(crumbs, "en" if en else "ko")}
    <p class="post-cat"><a href="{pre}/{p['category']}/">{cat_name}</a></p>
    <h1>{esc(p['title'])}</h1>
    <p class="post-lead">{esc(p['description'])}</p>
    <p class="post-meta"><time datetime="{p['date']}">{fmt_date(p['date'])}</time> · VIVIDAD · {read_t}</p>
  </header>
  <figure class="post-cover">{img_tag(p['cover'], p['title'], '(min-width: 1100px) 1040px, 100vw', lazy=False)}</figure>
  <div class="post-body">
    {toc_html}
    {body}
    <ul class="tags">{tags}</ul>
    <aside class="author">
      <img src="/images/vividad_CI_r.png" alt="" width="360" height="254">
      {author}
    </aside>
  </div>
</article>
<section class="section related"><div class="inner"><h2 class="section-title">{rel_t}</h2><div class="cards">{rel}</div></div></section>
"""
    html_s += footer(lang="en" if en else "ko")
    write(p["url"], html_s)


def build_category(cat, posts, lang="ko"):
    en = lang == "en"
    pre = "/en" if en else ""
    name, desc = (CATEGORIES_EN if en else CATEGORIES)[cat]
    items = [p for p in posts if p["category"] == cat]
    crumbs = [("Home" if en else "홈", pre + "/"), (name, f"{pre}/{cat}/")]
    ld = [{"@type": "CollectionPage", "@id": f"{SITE}{pre}/{cat}/", "url": f"{SITE}{pre}/{cat}/", "name": f"{name} | VIVIDAD",
           "description": desc, "inLanguage": "en" if en else "ko-KR", "isPartOf": {"@id": f"{SITE}/#website"},
           "mainEntity": {"@type": "ItemList", "itemListElement": [
               {"@type": "ListItem", "position": i + 1, "url": SITE + p["url"], "name": p["title"]} for i, p in enumerate(items)]}},
          breadcrumb_ld(crumbs)]
    og = make_og(items[0]["cover"], f"cat-{cat}") if items else "/images/og-image.jpg"
    html_s = head(f"{name} | {'VIVIDAD' if en else 'VIVIDAD 비비다드'}", desc, f"{pre}/{cat}/", og, jsonld=ld, lang=lang) + header(f"{pre}/{cat}/", lang)
    html_s += f"""<section class="page-head"><div class="inner">{breadcrumb_html(crumbs, lang)}<h1>{name}</h1><p>{desc}</p></div></section>
<section class="section"><div class="inner"><div class="cards">{''.join(card(p) for p in items)}</div></div></section>
"""
    write(f"{pre}/{cat}/", html_s + footer(lang=lang))


def build_home(posts):
    by_cat = {c: [p for p in posts if p["category"] == c][:3] for c in CATEGORIES}
    hero = "sea-001"
    ld = [ORG,
          {"@type": "WebSite", "@id": f"{SITE}/#website", "url": f"{SITE}/", "name": SITE_NAME,
           "inLanguage": "ko-KR", "publisher": {"@id": ORG_ID}},
          {"@type": "Blog", "@id": f"{SITE}/#blog", "url": f"{SITE}/", "name": "VIVIDAD 블로그",
           "publisher": {"@id": ORG_ID}, "inLanguage": "ko-KR",
           "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": SITE + p["url"],
                         "datePublished": p["date"]} for p in posts[:10]]}]
    sections = ""
    for c, items in by_cat.items():
        if not items:
            continue
        name, desc = CATEGORIES[c]
        sections += f"""<section class="section"><div class="inner">
<div class="section-row"><div><h2 class="section-title">{name}</h2><p class="section-desc">{desc}</p></div><a class="more" href="/{c}/">전체 보기 →</a></div>
<div class="cards">{''.join(card(p) for p in items)}</div></div></section>
"""
    gallery_ids = ["sky-005", "nature-004", "heritage-002", "sea-012", "mountain-007", "sky-002"]
    strip = "".join(f'<a href="/gallery/">{img_tag(g, "VIVIDAD 사진", "(min-width: 960px) 16vw, 33vw")}</a>' for g in gallery_ids)
    html_s = head("비비다드(VIVIDAD) | 퍼포먼스 마케팅, 웹·앱 개발",
                  "비비다드(VIVIDAD)는 디지털 퍼포먼스 마케팅, 애드테크, 웹·앱 서비스 개발을 하는 회사입니다. 실무 인사이트와 여행 기록을 전합니다.",
                  "/", "/images/og-image.jpg", jsonld=ld)
    html_s += header("/")
    html_s += f"""<section class="hero">
  <div class="hero-img">{img_tag(hero, "제주 바다", "100vw", lazy=False)}</div>
  <div class="hero-text inner">
    <p class="eyebrow">OUR EXPERIENCE YOUR SUCCESS</p>
    <h1>경험을 성과로 바꾸는<br>디지털 파트너, 비비다드</h1>
    <p>퍼포먼스 마케팅과 애드테크, 웹·앱 서비스 개발까지. 직접 만들고 운영하며 쌓은 경험을 나눕니다.</p>
    <p class="hero-actions"><a class="btn" href="/services/">서비스 보기</a><a class="btn ghost" href="/contact/">문의하기</a></p>
  </div>
</section>
<section class="section"><div class="inner">
  <h2 class="section-title">VIVIDAD가 하는 일</h2>
  <div class="pillars">
    <a class="pillar" href="/services/#marketing"><span>01</span><h3>퍼포먼스 마케팅</h3><p>KPI 설계부터 캠페인 기획, 매체 운영, 앱 이용자 확보(UA)까지 성과 중심으로 운영합니다.</p></a>
    <a class="pillar" href="/services/#adtech"><span>02</span><h3>애드테크</h3><p>자체 개발한 애드테크 플랫폼과 다양한 마케팅 솔루션으로 광고 효율을 높입니다.</p></a>
    <a class="pillar" href="/services/#development"><span>03</span><h3>웹·앱 서비스 개발</h3><p>웹사이트와 앱을 기획·개발하고, 분석·광고·검색 최적화까지 붙여 운영합니다.</p></a>
  </div>
</div></section>
{sections}
<section class="section gallery-strip"><div class="inner">
<div class="section-row"><div><h2 class="section-title">갤러리</h2><p class="section-desc">VIVIDAD가 직접 촬영한 사진을 모았습니다.</p></div><a class="more" href="/gallery/">갤러리 보기 →</a></div>
<div class="strip">{strip}</div></div></section>
<section class="section cta-band"><div class="inner">
<h2>함께할 프로젝트가 있나요?</h2><p>마케팅 캠페인, 웹·앱 개발, 제휴 문의 모두 환영합니다.</p>
<p><a class="btn" href="/contact/">문의하기</a></p></div></section>
"""
    write("/", html_s + footer())


def simple_page(path, title, desc, h1, lead, body, ld_extra=None, active=None, og="/images/og-image.jpg", ads=True, wide=False, lang="ko"):
    crumbs = [("Home", "/en/"), (h1, path)] if lang == "en" else [("홈", "/"), (h1, path)]
    ld = [{"@type": "WebPage", "@id": SITE + path, "url": SITE + path, "name": title, "description": desc,
           "inLanguage": "en" if lang == "en" else "ko-KR", "isPartOf": {"@id": f"{SITE}/#website"}, "about": {"@id": ORG_ID}},
          breadcrumb_ld(crumbs), ORG] + (ld_extra or [])
    html_s = head(title, desc, path, og, jsonld=ld, ads=ads, lang=lang) + header(active or path, lang, path)
    html_s += f"""<section class="page-head"><div class="inner">{breadcrumb_html(crumbs, lang)}<h1>{h1}</h1><p>{lead}</p></div></section>
<div class="page-body{' wide' if wide else ''}">
{body}
</div>
"""
    write(path, html_s + footer(lang=lang))


def offices_html():
    return "".join(f'<div class="office"><h3>{n}</h3><p>{a}</p><p class="en" lang="en">{e}</p></div>' for n, a, e in OFFICES)


def build_about():
    body = f"""<section class="block">
<h2>회사 개요</h2>
<dl class="info">
<dt>회사명</dt><dd>{COMPANY} (주식회사 비비다드)</dd>
<dt>사업 분야</dt><dd>디지털 퍼포먼스 마케팅, 애드테크, 웹·앱 서비스 개발, 전략적 사업 투자</dd>
<dt>문의</dt><dd><a href="/contact/">문의하기</a></dd>
<dt>본사</dt><dd>제주도 본사</dd>
<dt>사무소</dt><dd>서울 사무소</dd>
</dl>
</section>
<section class="block">
<h2>우리가 일하는 이유</h2>
<p class="quote">OUR EXPERIENCE YOUR SUCCESS</p>
<p>디지털 시장은 빠르게 바뀝니다. 새로운 매체와 광고 상품이 계속 등장하고, 이용자의 행동도 달라집니다. 비비다드는 디지털 마케팅에 대한 깊은 이해와 기술력을 바탕으로, 급변하는 환경에서 목표를 달성하기 위한 가장 현실적인 경로를 함께 찾습니다.</p>
<p>화려한 제안보다 믿을 수 있는 운영을 중요하게 생각합니다. 광고 분야별 실무 경험을 가진 사람들이 브랜드의 상황에 맞춰 캠페인을 설계하고, 직접 만든 기술과 서비스를 운영하며 얻은 경험을 다시 고객의 성과로 연결합니다.</p>
</section>
<section class="block">
<h2>사업 영역</h2>
<div class="grid3">
<div><h3>퍼포먼스 마케팅</h3><p>캠페인 및 미디어 대행, 앱 이용자 확보(UA), 검색광고, 배너광고, 스마트스토어 검색최적화, 바이럴 마케팅, 옥외광고(OOH).</p></div>
<div><h3>애드테크</h3><p>애드테크 기반의 자체 플랫폼을 개발해 운영하며, 다양한 마케팅 솔루션을 캠페인에 활용합니다.</p></div>
<div><h3>웹·앱 서비스 개발</h3><p>웹사이트와 앱을 기획하고 개발합니다. 분석 도구, 광고 연동, 검색 최적화까지 운영에 필요한 것을 함께 구성합니다.</p></div>
</div>
<p><a class="text-link" href="/services/">서비스 자세히 보기 →</a></p>
</section>
<section class="block">
<h2>일하는 방식</h2>
<ol class="steps">
<li><strong>목표 설정</strong> 경험에 기반한 인사이트로 KPI를 정하고, 달성 가능한 계획을 세웁니다.</li>
<li><strong>기획과 제안</strong> 브랜드와 서비스에 맞는 매체, 소재, 일정, 예산을 설계합니다.</li>
<li><strong>운영과 최적화</strong> 업무별 프로세스를 갖추고 데이터를 보며 꾸준히 개선합니다.</li>
<li><strong>리포트와 다음 단계</strong> 결과를 투명하게 공유하고, 다음 캠페인에 배운 것을 반영합니다.</li>
</ol>
</section>
<section class="block">
<h2>직접 운영하는 서비스</h2>
<p>비비다드는 고객의 서비스뿐 아니라 자체 서비스도 직접 기획·개발·운영합니다. 대표적으로 VIVIDAD가 제주와 한국 각지에서 직접 촬영한 사진과 영상을 전시하는 온라인 갤러리 <a href="https://ad-safari.co.kr/" target="_blank" rel="noopener">AD Safari</a>가 있습니다. 서비스를 직접 운영하며 얻은 경험은 <a href="/dev/">개발노트</a>에 기록하고 있습니다.</p>
</section>
<section class="block" id="location">
<h2>오시는 길</h2>
<div class="offices">{offices_html()}</div>
</section>"""
    simple_page("/about/", "회사소개 | VIVIDAD 비비다드",
                "비비다드(VIVIDAD)는 디지털 퍼포먼스 마케팅, 애드테크, 웹·앱 서비스 개발을 하는 회사입니다. 회사 개요와 일하는 방식, 제주도 본사와 서울 사무소 위치를 안내합니다.",
                "회사소개", "디지털 퍼포먼스 마케팅과 기술로 성과를 만드는 회사, 비비다드입니다.", body)


SERVICE_FAQ = [
    ("비비다드는 어떤 서비스를 제공하나요?",
     "디지털 퍼포먼스 마케팅(캠페인 및 미디어 대행, 앱 이용자 확보, 검색광고, 배너광고, 스마트스토어 검색최적화, 바이럴 마케팅, 옥외광고), 애드테크 솔루션, 웹·앱 서비스 개발과 운영을 제공합니다."),
    ("웹사이트나 앱 개발만 따로 맡길 수 있나요?",
     "가능합니다. 웹사이트와 앱의 기획, 디자인, 개발, 배포를 진행하며, 필요하면 분석 도구 설치, 광고 연동, 검색 최적화 같은 운영 작업도 함께 맡을 수 있습니다."),
    ("마케팅과 개발을 함께 진행하면 어떤 점이 좋나요?",
     "서비스를 만드는 단계부터 측정과 광고를 고려해 설계할 수 있습니다. 이벤트 추적, 전환 측정, 랜딩 페이지 개선을 한 팀에서 처리하므로 성과 분석과 개선이 빨라집니다."),
    ("문의는 어떻게 하나요?",
     "문의 페이지의 양식에 회사명, 담당자명, 이메일, 문의 내용을 남겨 주시면 확인 후 연락드립니다."),
]


def build_services():
    faq = "".join(f'<div class="faq-item"><h3>{q}</h3><p>{esc(a)}</p></div>' for q, a in SERVICE_FAQ)
    body = f"""<section class="block" id="marketing">
<p class="eyebrow">01</p>
<h2>디지털 퍼포먼스 마케팅</h2>
<p>광고비가 성과로 이어지도록 목표 설정부터 운영, 분석까지 함께합니다. 브랜드의 상황과 예산에 맞는 매체 조합을 설계하고, 데이터를 보며 꾸준히 최적화합니다.</p>
<div class="grid3">
<div><h3>캠페인 및 미디어 대행</h3><p>KPI 설정, 캠페인 기획과 제안, 매체 구매와 운영, 성과 리포트까지 캠페인 전 과정을 맡습니다.</p></div>
<div><h3>앱 이용자 확보(UA)</h3><p>앱 설치와 가입, 구매 같은 핵심 행동을 목표로 캠페인을 운영하고 설치 단가와 리텐션을 함께 관리합니다.</p></div>
<div><h3>검색광고</h3><p>키워드 구조 설계, 광고 문안, 입찰과 예산 관리로 검색 이용자를 전환으로 연결합니다.</p></div>
<div><h3>배너·디스플레이 광고</h3><p>타깃과 지면을 설계하고 소재를 테스트해 도달과 전환의 균형을 맞춥니다.</p></div>
<div><h3>스마트스토어 검색최적화</h3><p>상품명, 카테고리, 상세 정보를 정비해 쇼핑 검색에서 더 잘 노출되도록 돕습니다.</p></div>
<div><h3>바이럴·옥외광고</h3><p>콘텐츠 기반 바이럴 마케팅과 옥외 매체(OOH)로 온라인 캠페인의 인지도를 보완합니다.</p></div>
</div>
</section>
<section class="block" id="adtech">
<p class="eyebrow">02</p>
<h2>애드테크</h2>
<p>비비다드는 애드테크 기반의 자체 플랫폼을 개발해 운영하고 있습니다. 광고 집행과 측정에 필요한 기술을 직접 다루기 때문에, 매체가 제공하는 기능만으로 부족한 부분을 보완하고 캠페인 운영을 더 정교하게 만들 수 있습니다.</p>
<ul class="checks">
<li>캠페인 성과 측정과 데이터 연동</li>
<li>광고 지면과 매체 운영 자동화</li>
<li>다양한 외부 마케팅 솔루션 연계</li>
</ul>
</section>
<section class="block" id="development">
<p class="eyebrow">03</p>
<h2>웹·앱 서비스 개발</h2>
<p>웹사이트와 모바일 앱을 기획하고 개발합니다. 만드는 데서 끝나지 않고, 운영과 마케팅에 필요한 기능까지 처음부터 함께 설계합니다.</p>
<div class="grid3">
<div><h3>웹사이트</h3><p>회사 홈페이지, 브랜드·캠페인 사이트, 콘텐츠 사이트를 빠르고 가볍게 만듭니다. 모바일 화면과 검색 노출을 기본으로 고려합니다.</p></div>
<div><h3>모바일 앱</h3><p>서비스 기획부터 앱 개발, 스토어 출시, 업데이트 운영까지 진행합니다.</p></div>
<div><h3>운영 도구 연동</h3><p>GA4, Google Tag Manager, Microsoft Clarity 같은 분석 도구와 AdSense, AdMob 광고 연동을 구성합니다.</p></div>
<div><h3>검색·AI 검색 최적화</h3><p>구글과 네이버 검색 등록, 사이트맵, 구조화 데이터, llms.txt로 검색엔진과 AI 검색이 내용을 잘 이해하도록 만듭니다.</p></div>
<div><h3>이미지·성능 최적화</h3><p>사진과 영상을 웹에 맞게 변환하고, 페이지가 빠르게 열리도록 최적화합니다.</p></div>
<div><h3>배포와 유지보수</h3><p>정적 호스팅과 서버리스 환경으로 안정적으로 배포하고, 운영 중 생기는 문제를 함께 해결합니다.</p></div>
</div>
<p>작업 경험은 <a href="/dev/">개발노트</a>에서 자세히 볼 수 있습니다.</p>
</section>
<section class="block">
<h2>진행 과정</h2>
<ol class="steps">
<li><strong>상담</strong> 목표와 일정, 예산, 현재 상황을 듣습니다.</li>
<li><strong>제안</strong> 범위와 방법, 일정, 비용을 정리해 제안합니다.</li>
<li><strong>실행</strong> 캠페인 운영 또는 개발을 진행하며 중간 결과를 공유합니다.</li>
<li><strong>개선</strong> 데이터를 바탕으로 다음 단계를 함께 정합니다.</li>
</ol>
</section>
<section class="block">
<h2>자주 묻는 질문</h2>
{faq}
</section>
<section class="block center">
<p><a class="btn" href="/contact/">프로젝트 문의하기</a></p>
</section>"""
    faq_ld = {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in SERVICE_FAQ]}
    svc_ld = {"@type": "ItemList", "name": "VIVIDAD 서비스", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "item": {"@type": "Service", "name": n, "provider": {"@id": ORG_ID}, "areaServed": "KR"}}
        for i, n in enumerate(["캠페인 및 미디어 대행", "앱 이용자 확보(UA) 마케팅", "검색광고", "배너·디스플레이 광고",
                               "스마트스토어 검색최적화", "바이럴 마케팅", "옥외광고(OOH)", "애드테크 솔루션",
                               "웹사이트 개발", "모바일 앱 개발"])]}
    simple_page("/services/", "서비스 | 퍼포먼스 마케팅·애드테크·웹앱 개발 | VIVIDAD",
                "비비다드(VIVIDAD)의 서비스: 캠페인 대행, 앱 이용자 확보(UA), 검색·배너 광고, 애드테크, 웹사이트와 모바일 앱 개발 및 운영.",
                "서비스", "마케팅과 기술을 함께 다루는 팀이 목표 설정부터 운영까지 함께합니다.", body, [faq_ld, svc_ld])


def build_contact():
    body = f"""<section class="block">
<div class="contact-grid">
<form class="form" action="{FORM_ACTION}" method="post">
  <h2>제휴·프로젝트 문의</h2>
  <label for="f-company">회사명</label><input id="f-company" name="회사명" required>
  <label for="f-name">담당자명</label><input id="f-name" name="담당자명" required>
  <label for="f-email">이메일</label><input id="f-email" type="email" name="이메일" required>
  <label for="f-type">문의 유형</label>
  <select id="f-type" name="문의유형"><option>마케팅·광고 대행</option><option>웹·앱 개발</option><option>애드테크·제휴</option><option>기타</option></select>
  <label for="f-msg">문의 내용</label><textarea id="f-msg" name="문의내용" rows="6" required></textarea>
  <p class="form-note">보내 주신 정보는 문의 답변에만 사용합니다. 자세한 내용은 <a href="/privacy/">개인정보처리방침</a>을 확인해 주세요.</p>
  <button class="btn" type="submit">문의 보내기</button>
</form>
<div class="contact-info">
  <h2>연락처</h2>
  <div class="offices">{offices_html()}</div>
</div>
</div>
</section>"""
    simple_page("/contact/", "문의 | VIVIDAD 비비다드",
                "비비다드(VIVIDAD)에 마케팅·광고 대행, 웹·앱 개발, 제휴를 문의하세요. 제주도 본사와 서울 사무소 주소를 안내합니다.",
                "문의", "마케팅 캠페인, 웹·앱 개발, 제휴에 대해 편하게 문의해 주세요.", body,
                [{"@type": "ContactPage", "url": f"{SITE}/contact/", "name": "VIVIDAD 문의"}])


PRIVACY_UPDATED = "2026-12-16"


def build_privacy():
    body = f"""<section class="block prose">
<p>{COMPANY}(이하 "회사")는 vividad.net(이하 "사이트")을 이용하는 분의 개인정보를 소중히 다루며, 「개인정보 보호법」 등 관련 법령을 지킵니다. 이 방침은 사이트에서 어떤 정보를 어떻게 처리하는지 알려 드립니다.</p>
<h2>1. 수집하는 정보와 목적</h2>
<ul>
<li><strong>문의 양식</strong>: 회사명, 담당자명, 이메일, 문의 유형, 문의 내용. 문의 확인과 답변을 위해서만 사용합니다.</li>
<li><strong>자동 수집 정보</strong>: 방문 페이지, 이용 시간, 브라우저와 기기 정보, 쿠키 등 서비스 이용 기록. 사이트 이용 통계와 개선, 광고 제공에 사용합니다.</li>
</ul>
<h2>2. 보유 및 이용 기간</h2>
<p>문의 정보는 답변이 끝난 뒤 1년간 보관한 후 파기합니다. 법령에 따라 보관해야 하는 정보는 해당 기간 동안 보관합니다.</p>
<h2>3. 처리 위탁 및 외부 서비스</h2>
<p>회사는 사이트 운영을 위해 아래 외부 서비스를 이용합니다. 각 서비스는 자체 개인정보처리방침에 따라 정보를 처리합니다.</p>
<ul>
<li><strong>Formspree</strong>: 문의 양식 전송과 전달</li>
<li><strong>Google Tag Manager, Google Analytics 4</strong>: 방문 통계 분석</li>
<li><strong>Microsoft Clarity</strong>: 페이지 이용 흐름 분석(클릭, 스크롤 등)</li>
<li><strong>Google AdSense</strong>: 광고 게재</li>
<li><strong>쿠팡 파트너스</strong>: 상품 광고 게재</li>
<li><strong>GitHub Pages</strong>: 사이트 호스팅</li>
</ul>
<h2>4. 쿠키와 광고</h2>
<p>사이트는 이용 통계와 광고를 위해 쿠키를 사용합니다. Google을 포함한 제3자 공급업체는 쿠키를 사용하여 이용자의 이 사이트 또는 다른 웹사이트 방문 기록을 바탕으로 광고를 게재합니다. Google은 광고 쿠키를 사용하여 이용자의 이 사이트 및 인터넷의 다른 사이트 방문 기록을 바탕으로 Google과 파트너가 광고를 게재할 수 있도록 합니다.</p>
<p>이용자는 <a href="https://adssettings.google.com/" target="_blank" rel="noopener">Google 광고 설정</a>에서 맞춤 광고를 해제할 수 있으며, <a href="https://www.aboutads.info/choices/" target="_blank" rel="noopener">aboutads.info</a>에서 제3자 공급업체의 맞춤 광고 쿠키 사용을 해제할 수 있습니다. 또한 브라우저 설정에서 쿠키 저장을 거부할 수 있으며, 이 경우 일부 기능 이용이 제한될 수 있습니다.</p>
<p>Google의 데이터 사용 방식은 <a href="https://policies.google.com/technologies/partner-sites" target="_blank" rel="noopener">Google 파트너 사이트 데이터 사용</a>에서 확인할 수 있습니다. Microsoft Clarity의 데이터 처리는 <a href="https://privacy.microsoft.com/privacystatement" target="_blank" rel="noopener">Microsoft 개인정보처리방침</a>을 따릅니다.</p>
<h2>5. 이용자의 권리</h2>
<p>이용자는 언제든지 자신의 개인정보 열람, 정정, 삭제, 처리 정지를 요청할 수 있습니다. 아래 연락처로 요청하시면 지체 없이 처리합니다.</p>
<h2>6. 개인정보의 파기</h2>
<p>보유 기간이 끝나거나 처리 목적을 달성한 정보는 복구할 수 없는 방법으로 지체 없이 파기합니다.</p>
<h2>7. 문의처</h2>
<p>개인정보 관련 문의: <a href="/contact/">문의 페이지</a></p>
<h2>8. 방침의 변경</h2>
<p>이 방침은 {fmt_date(PRIVACY_UPDATED)}부터 적용됩니다. 내용이 바뀌면 이 페이지에 공지합니다.</p>
</section>"""
    simple_page("/privacy/", "개인정보처리방침 | VIVIDAD 비비다드",
                "비비다드(VIVIDAD) 웹사이트의 개인정보처리방침. 수집 정보, 이용 목적, 쿠키와 광고(Google AdSense), 분석 도구 사용을 안내합니다.",
                "개인정보처리방침", f"시행일 {fmt_date(PRIVACY_UPDATED)}", body, active="/privacy/")


def build_family():
    # Exists for reference only: not linked from vividad.net pages (footer Family Site links go to the sites directly).
    body = f"""<section class="block">
<div class="family-card">
  <div class="family-img">{img_tag("mountain-007", "AD Safari 대표 사진", "(min-width: 760px) 360px, 100vw")}</div>
  <div>
    <p class="eyebrow">AD Safari</p>
    <h2>Light &amp; Distance — 제주와 한국의 풍경 사진 갤러리</h2>
    <p>AD Safari는 VIVIDAD가 운영하는 온라인 사진·영상 갤러리입니다. 2016년부터 2026년까지 제주와 한국 각지에서 직접 촬영한 사진과 짧은 영상을 산, 바다, 숲과 물, 하늘, 유산, 도시, 식탁의 일곱 개 전시실로 나누어 보여 줍니다.</p>
    <p>작품마다 미술관처럼 번호, 제목, 장소와 연도를 적은 라벨이 붙어 있고, 작품을 누르면 전체 화면으로 감상할 수 있습니다. 사이트는 영어로 운영됩니다.</p>
    <p><a class="btn" href="https://ad-safari.co.kr/" target="_blank" rel="noopener">AD Safari 방문하기</a></p>
    <p class="url">ad-safari.co.kr</p>
  </div>
</div>
</section>
<section class="block">
<h2>운영 정보</h2>
<dl class="info">
<dt>운영사</dt><dd>{COMPANY}</dd>
<dt>문의</dt><dd><a href="https://vividad.net/contact/">vividad.net/contact</a></dd>
<dt>저작권</dt><dd>모든 사진과 영상은 VIVIDAD가 직접 촬영한 저작물입니다.</dd>
</dl>
</section>"""
    ld = [{"@type": "CollectionPage", "@id": f"{SITE}/family/", "name": "VIVIDAD 패밀리 사이트",
           "mainEntity": {"@type": "ItemList", "itemListElement": [
               {"@type": "ListItem", "position": 1, "name": "AD Safari - Light & Distance", "url": "https://ad-safari.co.kr/"}]}}]
    simple_page("/family/", "VIVIDAD 패밀리 사이트 | AD Safari",
                "비비다드(VIVIDAD)가 운영하는 패밀리 사이트 AD Safari를 소개합니다. 제주와 한국의 풍경을 담은 온라인 사진·영상 갤러리입니다.",
                "패밀리 사이트", "VIVIDAD가 직접 만들고 운영하는 서비스를 소개합니다.", body, ld, active="")


# Original gallery selection (images/fulls + images/thumbs, kept as they are)
SELECTION = [
    ("01", "억새", "제주 산굼부리"),
    ("02", "'HELLO JEJU' 포토존", "제주국제공항"),
    ("03", "전통 건축의 처마와 단청", "제주 관덕정"),
    ("04", "신풍루", "수원 화성행궁"),
    ("05", "복사꽃", "제주 남원읍"),
    ("06", "노을", "제주 신창 풍차해안"),
    ("07", "어진박물관", "전주 경기전"),
    ("08", "곽지해수욕장", "제주 곽지해수욕장"),
    ("09", "반가사유상", "국립중앙박물관 사유의 방"),
    ("10", "황남대총 북분 금관", "국립중앙박물관 신라실"),
    ("11", "부산역", "부산역 광장"),
    ("12", "광안대교", "부산 광안리해수욕장"),
]
GALLERY_ROOMS = [
    ("sea", "바다", ("sea",)),
    ("mountain", "산", ("mountain",)),
    ("forest-sky", "숲과 하늘", ("nature", "sky")),
    ("heritage", "유산과 도시", ("heritage", "city")),
    ("table", "식탁", ("food", "cafe-drink")),
]
COUPANG = ("https://ads-partners.coupang.com/widgets.html?id=581548&template=carousel"
           "&trackingCode=AF2928715&subId=ADSafariDSP")


def coupang_block(lang="ko"):
    # The widget renders at whatever width/height is in its URL, so the script sizes it to the column.
    return f"""<aside class="coupang" aria-label="{'Advertisement' if lang == 'en' else '광고'}">
<p class="ad-label">{'AD' if lang == 'en' else '광고'}</p>
<div class="coupang-frame" data-src="{COUPANG}"></div>
<p class="ad-note">{'This area is part of the Coupang Partners program, and we may earn a commission from it.' if lang == 'en' else '이 영역은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.'}</p>
</aside>"""


COUPANG_JS = """<script>
(function(){
  var boxes=document.querySelectorAll('.coupang-frame');
  function size(w){ return w>=720 ? [w,160] : (w>=480 ? [w,220] : [w,300]); }
  function render(box){
    var w=Math.min(Math.floor(box.clientWidth),1000); if(w<200) return;
    var s=size(w); if(box.dataset.w==s[0]+'x'+s[1]) return;
    box.dataset.w=s[0]+'x'+s[1];
    box.innerHTML='<iframe src="'+box.dataset.src+'&width='+s[0]+'&height='+s[1]+'&tsource=" width="'+s[0]+'" height="'+s[1]+'" frameborder="0" scrolling="no" referrerpolicy="unsafe-url" loading="lazy" title="쿠팡 추천 상품"></iframe>';
  }
  var t; function all(){ boxes.forEach(render); }
  all(); window.addEventListener('resize',function(){ clearTimeout(t); t=setTimeout(all,300); });
})();
</script>"""

LIGHTBOX_JS = """<dialog class="lightbox" aria-label="사진 크게 보기">
<button class="lb-close" type="button" aria-label="닫기">×</button>
<button class="lb-prev" type="button" aria-label="이전 사진">‹</button>
<figure><img alt=""><figcaption></figcaption></figure>
<button class="lb-next" type="button" aria-label="다음 사진">›</button>
</dialog>
<script>
(function(){
  var links=[].slice.call(document.querySelectorAll('a.lb')), d=document.querySelector('.lightbox');
  if(!d||!d.showModal) return;
  var img=d.querySelector('img'), cap=d.querySelector('figcaption'), cur=0, x0=null;
  function show(i){ cur=(i+links.length)%links.length; var a=links[cur];
    img.src=a.getAttribute('href'); img.alt=a.querySelector('img').alt; cap.textContent=a.dataset.caption||''; }
  links.forEach(function(a,i){ a.addEventListener('click',function(e){ e.preventDefault(); show(i); d.showModal(); }); });
  d.querySelector('.lb-close').onclick=function(){ d.close(); };
  d.querySelector('.lb-prev').onclick=function(){ show(cur-1); };
  d.querySelector('.lb-next').onclick=function(){ show(cur+1); };
  d.addEventListener('click',function(e){ if(e.target===d) d.close(); });
  d.addEventListener('keydown',function(e){ if(e.key==='ArrowLeft') show(cur-1); if(e.key==='ArrowRight') show(cur+1); });
  d.addEventListener('touchstart',function(e){ x0=e.touches[0].clientX; },{passive:true});
  d.addEventListener('touchend',function(e){ if(x0===null) return; var dx=e.changedTouches[0].clientX-x0; if(Math.abs(dx)>50) show(cur+(dx<0?1:-1)); x0=null; });
  d.addEventListener('close',function(){ img.removeAttribute('src'); });
})();
</script>"""


def gallery_photos(posts):
    """Photos used in posts, with their caption and the post they belong to (first use wins)."""
    seen, out = set(), []
    for p in sorted(posts, key=lambda p: p["date"], reverse=True):
        body = p["body_md"]
        for alt, pid, cap in re.findall(r'^!\[(.*?)\]\(([\w-]+)(?:\s+"(.*)")?\)\s*$', body, re.M):
            if pid in seen:
                continue
            seen.add(pid)
            out.append((pid, cap or alt, alt, p))
    return out


def build_gallery(posts, lang="ko"):
    en = lang == "en"
    pre = "/en" if en else ""
    room_names = {"sea": "Sea", "mountain": "Mountains", "forest-sky": "Forest & Sky", "heritage": "Heritage & City", "table": "Table"}
    sel = selection_html(SELECTION_EN, "photograph by VIVIDAD") if en else selection_html(SELECTION, "VIVIDAD 사진")
    photos = gallery_photos(posts)
    rooms, chips = [], []
    for key, name, prefixes in GALLERY_ROOMS:
        name = room_names[key] if en else name
        items = [x for x in photos if x[0].split("-")[0] in prefixes]
        if not items:
            continue
        chips.append(f'<a href="#{key}">{name}</a>')
        tiles = "".join(
            f'<figure class="m-item"><a class="lb" href="/images/blog/{pid}.webp" data-caption="{esc(cap)}">'
            f'{img_tag(pid, alt, "(min-width: 960px) 360px, (min-width: 600px) 45vw, 100vw")}</a>'
            f'<figcaption>{esc(cap)}<a href="{p["url"]}">{esc(p["title"].split(":")[0])} →</a></figcaption></figure>'
            for pid, cap, alt, p in items)
        rooms.append(f'<section class="block g-room" id="{key}"><h2>{name}</h2><div class="masonry">{tiles}</div></section>')
    sel_items = SELECTION_EN if en else SELECTION
    images = [{"@type": "ImageObject", "contentUrl": f"{SITE}/images/fulls/{n}.jpg",
               "thumbnailUrl": f"{SITE}/images/thumbs/{n}.jpg", "name": t,
               "contentLocation": {"@type": "Place", "name": pl}, "creator": {"@id": ORG_ID},
               "copyrightNotice": f"© {COMPANY} All rights reserved."} for n, t, pl in sel_items]
    ld = [{"@type": "ImageGallery", "@id": f"{SITE}{pre}/gallery/#gallery", "name": "VIVIDAD Gallery" if en else "VIVIDAD 갤러리",
           "description": "Photographs taken by VIVIDAD in Jeju and across Korea" if en else "VIVIDAD가 제주와 한국 각지에서 직접 촬영한 사진",
           "creator": {"@id": ORG_ID}, "associatedMedia": images}]
    if en:
        intro = ('<h2>Selection</h2><p class="section-desc">Twelve photographs chosen by VIVIDAD. Tap a photo to see it larger.</p>')
        more = ('<p>More photographs and short films are in <a href="https://ad-safari.co.kr/" target="_blank" rel="noopener">AD Safari</a>, '
                'VIVIDAD\'s online gallery.</p>')
        lb = (LIGHTBOX_JS.replace('사진 크게 보기', 'Photo viewer').replace('"닫기"', '"Close"')
              .replace('"이전 사진"', '"Previous photo"').replace('"다음 사진"', '"Next photo"'))
        chips_label = "Gallery topics"
    else:
        intro = '<h2>셀렉션</h2><p class="section-desc">VIVIDAD가 고른 열두 장의 사진입니다. 사진을 누르면 크게 볼 수 있습니다.</p>'
        more = ('<p>더 많은 사진과 짧은 영상은 VIVIDAD가 운영하는 온라인 갤러리 '
                '<a href="https://ad-safari.co.kr/" target="_blank" rel="noopener">AD Safari</a>에서 볼 수 있습니다.</p>')
        lb = LIGHTBOX_JS
        chips_label = "갤러리 주제"
    body = f"""<section class="block">
<div class="section-row"><div>{intro}</div></div>
<div class="g-grid">{sel}</div>
</section>
<nav class="g-chips" aria-label="{chips_label}">{"".join(chips)}</nav>
{"".join(rooms)}
<section class="block g-more">
{more}
</section>
{lb}"""
    if en:
        simple_page("/en/gallery/", "Gallery | VIVIDAD",
                    "Photographs of the sea, mountains, forest and sky, heritage and food, taken by VIVIDAD in Jeju, Seoul, Busan and across Korea.",
                    "Gallery", "Photographs taken by VIVIDAD in Jeju and across Korea, grouped by theme. The link under each photo opens the story it appears in.",
                    body, ld_extra=ld, wide=True, lang="en")
    else:
        simple_page("/gallery/", f"갤러리 | {SITE_NAME}",
                    "VIVIDAD가 제주와 서울, 부산 등 한국 각지에서 직접 촬영한 바다, 산, 숲과 하늘, 유산, 식탁 사진을 모았습니다.",
                    "갤러리", "VIVIDAD가 제주와 한국 각지에서 직접 촬영한 사진을 주제별로 모았습니다. 사진 아래의 링크를 누르면 사진이 실린 글로 이동합니다.",
                    body, ld_extra=ld, wide=True)


# ---------------------------------------------------------------- English pages
SELECTION_EN = [
    ("01", "Silver Grass", "Sangumburi Crater, Jeju"),
    ("02", "'HELLO JEJU' Photo Zone", "Jeju International Airport"),
    ("03", "Eaves and Dancheong", "Gwandeokjeong Pavilion, Jeju"),
    ("04", "Sinpungru Gate", "Hwaseong Haenggung Palace, Suwon"),
    ("05", "Peach Blossom", "Namwon-eup, Jeju"),
    ("06", "Sunset", "Sinchang Windmill Coast, Jeju"),
    ("07", "Royal Portrait Museum", "Gyeonggijeon, Jeonju"),
    ("08", "Gwakji Beach", "Aewol, Jeju"),
    ("09", "Pensive Bodhisattvas", "Room of Quiet Contemplation, National Museum of Korea"),
    ("10", "Gold Crown of Hwangnamdaechong", "Silla Gallery, National Museum of Korea"),
    ("11", "Busan Station", "Busan Station Plaza, Busan"),
    ("12", "Gwangan Bridge", "Gwangalli Beach, Busan"),
]


def selection_html(items, alt_suffix):
    return "".join(
        f'<a class="g-item lb" href="/images/fulls/{n}.jpg" data-caption="{esc(t)} · {esc(pl)}">'
        f'<img src="/images/thumbs/{n}.jpg" srcset="/images/thumbs/{n}.jpg 360w, /images/fulls/{n}.jpg 1200w" '
        f'sizes="(min-width: 960px) 270px, (min-width: 600px) 30vw, 50vw" width="360" height="225" '
        f'alt="{esc(t)}, {esc(pl)} - {alt_suffix}" loading="lazy" decoding="async">'
        f'<span class="g-cap"><strong>{esc(t)}</strong>{esc(pl)}</span></a>'
        for n, t, pl in items)


def offices_html_en():
    return ('<div class="office"><h3>Jeju Headquarters</h3><p>' + OFFICES[0][2] + '</p></div>'
            '<div class="office"><h3>Seoul Office</h3><p>' + OFFICES[1][2] + '</p></div>')


SERVICE_FAQ_EN = [
    ("What does VIVIDAD do?",
     "VIVIDAD provides digital performance marketing (campaign and media management, mobile app user acquisition, search ads, display ads, shopping search optimization, viral marketing and out-of-home advertising), ad tech solutions, and web and app development and operation."),
    ("Can we hire you only for a website or an app?",
     "Yes. We plan, design, build and launch websites and mobile apps. If needed, we also set up analytics, ad integrations and search optimization so the service is ready to operate."),
    ("Why combine marketing and development?",
     "Measurement and advertising can be designed in from the start. Event tracking, conversion measurement and landing page improvements are handled by one team, so analysis and improvement move faster."),
    ("Do you work with clients outside Korea?",
     "Yes. We are headquartered in Jeju with an office in Seoul, and we can communicate in Korean and English. We are especially helpful to companies that want to reach users in Korea."),
    ("How do we get in touch?",
     "Send us the inquiry form on the contact page with your company, name, email and message. We will get back to you."),
]


def build_en(posts):
    # Home
    hero = "sea-001"
    sections = ""
    for c, (name, desc) in CATEGORIES_EN.items():
        items = [p for p in posts if p["category"] == c][:3]
        if not items:
            continue
        sections += f"""<section class="section"><div class="inner">
<div class="section-row"><div><h2 class="section-title">{name}</h2><p class="section-desc">{desc}</p></div><a class="more" href="/en/{c}/">View all →</a></div>
<div class="cards">{''.join(card(p) for p in items)}</div></div></section>
"""
    strip_ids = ["sky-005", "nature-004", "heritage-002", "sea-012", "mountain-007", "sky-002"]
    strip = "".join(f'<a href="/en/gallery/">{img_tag(g, "Photograph by VIVIDAD", "(min-width: 960px) 16vw, 33vw")}</a>' for g in strip_ids)
    ld = [ORG,
          {"@type": "WebSite", "@id": f"{SITE}/en/#website", "url": f"{SITE}/en/", "name": "VIVIDAD",
           "inLanguage": "en", "publisher": {"@id": ORG_ID}},
          {"@type": "WebPage", "@id": f"{SITE}/en/", "url": f"{SITE}/en/", "name": "VIVIDAD | Performance marketing, ad tech, web & app development",
           "inLanguage": "en", "about": {"@id": ORG_ID}}]
    html_s = head("VIVIDAD | Performance Marketing, Ad Tech, Web & App Development",
                  "VIVIDAD is a Korean digital company working in performance marketing, ad tech, and web and app development, headquartered in Jeju with an office in Seoul.",
                  "/en/", "/images/og-image.jpg", jsonld=ld, lang="en")
    html_s += header("/en/", "en", "/en/")
    html_s += f"""<section class="hero">
  <div class="hero-img">{img_tag(hero, "The sea of Jeju", "100vw", lazy=False)}</div>
  <div class="hero-text inner">
    <p class="eyebrow">OUR EXPERIENCE YOUR SUCCESS</p>
    <h1>Your digital partner<br>for growth in Korea</h1>
    <p>Performance marketing, ad tech, and web and app development. We build and run our own services, and bring that experience to yours.</p>
    <p class="hero-actions"><a class="btn" href="/en/services/">Our services</a><a class="btn ghost" href="/en/contact/">Contact us</a></p>
  </div>
</section>
<section class="section"><div class="inner">
  <h2 class="section-title">What we do</h2>
  <div class="pillars">
    <a class="pillar" href="/en/services/#marketing"><span>01</span><h3>Performance marketing</h3><p>From KPI planning to campaign management and mobile app user acquisition, we run campaigns focused on results.</p></a>
    <a class="pillar" href="/en/services/#adtech"><span>02</span><h3>Ad tech</h3><p>Our own ad tech platform and a range of marketing solutions help campaigns perform better.</p></a>
    <a class="pillar" href="/en/services/#development"><span>03</span><h3>Web &amp; app development</h3><p>We plan and build websites and apps, then connect analytics, ads and search optimization to run them.</p></a>
  </div>
</div></section>
{sections}<section class="section gallery-strip"><div class="inner">
<div class="section-row"><div><h2 class="section-title">Gallery</h2><p class="section-desc">Photographs taken by VIVIDAD in Jeju and across Korea.</p></div><a class="more" href="/en/gallery/">View the gallery →</a></div>
<div class="strip">{strip}</div></div></section>
<section class="section cta-band"><div class="inner">
<h2>Have a project in mind?</h2><p>Marketing campaigns, web and app development, and partnerships are all welcome.</p>
<p><a class="btn" href="/en/contact/">Contact us</a></p></div></section>
"""
    write("/en/", html_s + footer(lang="en"))

    # About
    body = f"""<section class="block">
<h2>Company overview</h2>
<dl class="info">
<dt>Company</dt><dd>{COMPANY}</dd>
<dt>Business</dt><dd>Digital performance marketing, ad tech, web and app development, strategic investment</dd>
<dt>Offices</dt><dd>Headquarters in Jeju, office in Seoul, Republic of Korea</dd>
<dt>Contact</dt><dd><a href="/en/contact/">Inquiry form</a></dd>
</dl>
</section>
<section class="block">
<h2>Why we work</h2>
<p class="quote">OUR EXPERIENCE YOUR SUCCESS</p>
<p>The digital market changes quickly. New media and ad products keep appearing, and the way people use services keeps shifting. With a deep understanding of digital marketing and the technology behind it, VIVIDAD helps find the most realistic path to your goals.</p>
<p>We value dependable execution over flashy proposals. People with hands-on experience in each area of advertising design campaigns around your situation, and the lessons we learn from running our own technology and services go back into your results.</p>
</section>
<section class="block">
<h2>What we do</h2>
<div class="grid3">
<div><h3>Performance marketing</h3><p>Campaign and media management, mobile app user acquisition (UA), search ads, display ads, shopping search optimization, viral marketing and out-of-home (OOH) advertising.</p></div>
<div><h3>Ad tech</h3><p>We develop and operate our own ad tech platform and use a range of marketing solutions in our campaigns.</p></div>
<div><h3>Web &amp; app development</h3><p>We plan and build websites and apps, and set up the analytics, ad integrations and search optimization they need to operate.</p></div>
</div>
<p><a class="text-link" href="/en/services/">See our services →</a></p>
</section>
<section class="block">
<h2>How we work</h2>
<ol class="steps">
<li><strong>Set goals</strong> We define KPIs based on experience and make a plan that can be achieved.</li>
<li><strong>Plan and propose</strong> We design media, creatives, schedule and budget to fit your brand and service.</li>
<li><strong>Run and optimize</strong> We follow clear processes for each task and keep improving with data.</li>
<li><strong>Report and next steps</strong> We share results openly and apply what we learned to the next campaign.</li>
</ol>
</section>
<section class="block">
<h2>Services we run ourselves</h2>
<p>Besides client work, VIVIDAD plans, builds and runs its own services. One of them is <a href="https://ad-safari.co.kr/" target="_blank" rel="noopener">AD Safari</a>, an online gallery of photographs and short films that VIVIDAD has taken in Jeju and across Korea.</p>
</section>
<section class="block" id="location">
<h2>Offices</h2>
<div class="offices">{offices_html_en()}</div>
</section>"""
    simple_page("/en/about/", "About | VIVIDAD",
                "VIVIDAD is a Korean company in performance marketing, ad tech, and web and app development. Our overview, way of working, and offices in Jeju and Seoul.",
                "About VIVIDAD", "A company that creates results with digital performance marketing and technology.", body, lang="en")

    # Services
    faq = "".join(f'<div class="faq-item"><h3>{q}</h3><p>{esc(a)}</p></div>' for q, a in SERVICE_FAQ_EN)
    body = f"""<section class="block" id="marketing">
<p class="eyebrow">01</p>
<h2>Digital performance marketing</h2>
<p>We work with you from goal setting to operation and analysis so that ad spend turns into results. We design a media mix that fits your situation and budget, and keep optimizing with data.</p>
<div class="grid3">
<div><h3>Campaign &amp; media management</h3><p>KPI setting, campaign planning, media buying and operation, and performance reports across the whole campaign.</p></div>
<div><h3>App user acquisition</h3><p>Campaigns aimed at installs, sign-ups and purchases, managing cost per install together with retention.</p></div>
<div><h3>Search ads</h3><p>Keyword structure, ad copy, bidding and budget management that turn searchers into customers.</p></div>
<div><h3>Display ads</h3><p>Targeting, placements and creative testing to balance reach and conversion.</p></div>
<div><h3>Shopping search optimization</h3><p>Product names, categories and details organized to show up better in Korean shopping search, including Naver Smart Store.</p></div>
<div><h3>Viral &amp; out-of-home</h3><p>Content-driven viral marketing and out-of-home media that support awareness for online campaigns.</p></div>
</div>
</section>
<section class="block" id="adtech">
<p class="eyebrow">02</p>
<h2>Ad tech</h2>
<p>VIVIDAD develops and operates its own ad tech platform. Because we work directly with the technology behind ad delivery and measurement, we can fill the gaps that media platforms leave and run campaigns more precisely.</p>
<ul class="checks">
<li>Campaign measurement and data integration</li>
<li>Automation of ad placements and media operation</li>
<li>Integration with external marketing solutions</li>
</ul>
</section>
<section class="block" id="development">
<p class="eyebrow">03</p>
<h2>Web &amp; app development</h2>
<p>We plan and build websites and mobile apps. We don't stop at launch: the features you need for operation and marketing are designed in from the start.</p>
<div class="grid3">
<div><h3>Websites</h3><p>Company sites, brand and campaign sites, and content sites that are fast and light, built mobile-first and ready for search.</p></div>
<div><h3>Mobile apps</h3><p>From service planning to app development, store release and ongoing updates.</p></div>
<div><h3>Analytics &amp; ads setup</h3><p>GA4, Google Tag Manager and Microsoft Clarity for analytics, and AdSense and AdMob for monetization.</p></div>
<div><h3>Search &amp; AI search</h3><p>Google and Naver search registration, sitemaps, structured data and llms.txt, so search engines and AI search understand your content.</p></div>
<div><h3>Image &amp; performance</h3><p>Photos and video converted for the web, and pages tuned to open quickly.</p></div>
<div><h3>Deployment &amp; maintenance</h3><p>Reliable deployment on static hosting and serverless platforms, and help with issues that come up in operation.</p></div>
</div>
</section>
<section class="block">
<h2>Process</h2>
<ol class="steps">
<li><strong>Consultation</strong> We listen to your goals, schedule, budget and current situation.</li>
<li><strong>Proposal</strong> We propose the scope, approach, schedule and cost.</li>
<li><strong>Execution</strong> We run the campaign or build the product and share progress along the way.</li>
<li><strong>Improvement</strong> We decide the next steps together based on data.</li>
</ol>
</section>
<section class="block">
<h2>Frequently asked questions</h2>
{faq}
</section>
<section class="block center">
<p><a class="btn" href="/en/contact/">Start a project</a></p>
</section>"""
    faq_ld = {"@type": "FAQPage", "inLanguage": "en", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in SERVICE_FAQ_EN]}
    simple_page("/en/services/", "Services: Marketing, Ad Tech, Web & App | VIVIDAD",
                "VIVIDAD services: campaign management, mobile app user acquisition, search and display ads, ad tech, and website and mobile app development in Korea.",
                "Services", "One team that handles both marketing and technology, from goal setting to operation.", body, [faq_ld], lang="en")

    # Contact
    body = f"""<section class="block">
<div class="contact-grid">
<form class="form" action="{FORM_ACTION}" method="post">
  <h2>Partnership &amp; project inquiry</h2>
  <input type="hidden" name="language" value="English">
  <label for="f-company">Company</label><input id="f-company" name="company" required>
  <label for="f-name">Name</label><input id="f-name" name="name" required>
  <label for="f-email">Email</label><input id="f-email" type="email" name="email" required>
  <label for="f-type">Inquiry type</label>
  <select id="f-type" name="type"><option>Marketing &amp; advertising</option><option>Web &amp; app development</option><option>Ad tech &amp; partnership</option><option>Other</option></select>
  <label for="f-msg">Message</label><textarea id="f-msg" name="message" rows="6" required></textarea>
  <p class="form-note">We use your information only to reply to your inquiry. See our <a href="/en/privacy/">privacy policy</a>.</p>
  <button class="btn" type="submit">Send</button>
</form>
<div class="contact-info">
  <h2>Offices</h2>
  <div class="offices">{offices_html_en()}</div>
  <p class="form-note">We reply in Korean or English.</p>
</div>
</div>
</section>"""
    simple_page("/en/contact/", "Contact | VIVIDAD",
                "Contact VIVIDAD about marketing and advertising, web and app development, or partnerships. Headquarters in Jeju and an office in Seoul, Korea.",
                "Contact", "Tell us about your marketing campaign, web or app project, or partnership idea.", body,
                [{"@type": "ContactPage", "url": f"{SITE}/en/contact/", "name": "Contact VIVIDAD", "inLanguage": "en"}], lang="en")

    # Privacy
    body = f"""<section class="block prose">
<p>{COMPANY} ("the Company") values the personal information of people who use vividad.net ("the Site") and complies with the Personal Information Protection Act of Korea and related laws. This policy explains what information the Site processes and how.</p>
<h2>1. Information we collect and why</h2>
<ul>
<li><strong>Inquiry form</strong>: company, name, email, inquiry type and message. Used only to review and reply to your inquiry.</li>
<li><strong>Automatically collected information</strong>: pages visited, time of visit, browser and device information, cookies and other usage records. Used for statistics, improving the Site, and showing ads.</li>
</ul>
<h2>2. Retention</h2>
<p>Inquiry information is kept for one year after we reply and then deleted. Information that the law requires us to keep is kept for the required period.</p>
<h2>3. Third-party services</h2>
<p>We use the following services to run the Site. Each service processes information under its own privacy policy.</p>
<ul>
<li><strong>Formspree</strong>: sending and delivering the inquiry form</li>
<li><strong>Google Tag Manager, Google Analytics 4</strong>: visitor statistics</li>
<li><strong>Microsoft Clarity</strong>: usage analysis such as clicks and scrolling</li>
<li><strong>Google AdSense</strong>: advertising</li>
<li><strong>Coupang Partners</strong>: product advertising</li>
<li><strong>GitHub Pages</strong>: hosting</li>
</ul>
<h2>4. Cookies and advertising</h2>
<p>The Site uses cookies for statistics and advertising. Third-party vendors, including Google, use cookies to serve ads based on a user's prior visits to this website or other websites. Google's use of advertising cookies enables it and its partners to serve ads to users based on their visit to this site and/or other sites on the Internet.</p>
<p>You may opt out of personalized advertising in <a href="https://adssettings.google.com/" target="_blank" rel="noopener">Google Ads Settings</a>, and opt out of third-party vendors' use of cookies for personalized advertising at <a href="https://www.aboutads.info/choices/" target="_blank" rel="noopener">aboutads.info</a>. You can also refuse cookies in your browser settings, though some features may not work.</p>
<p>See <a href="https://policies.google.com/technologies/partner-sites" target="_blank" rel="noopener">how Google uses data from partner sites</a>. Microsoft Clarity processes data under the <a href="https://privacy.microsoft.com/privacystatement" target="_blank" rel="noopener">Microsoft Privacy Statement</a>.</p>
<h2>5. Your rights</h2>
<p>You may ask to access, correct, delete or stop the processing of your personal information at any time. Contact us and we will handle your request without delay.</p>
<h2>6. Deletion</h2>
<p>Information whose retention period has ended or whose purpose has been fulfilled is deleted without delay in a way that cannot be recovered.</p>
<h2>7. Contact</h2>
<p>Privacy inquiries: <a href="/en/contact/">contact page</a></p>
<h2>8. Changes</h2>
<p>This policy is effective from {PRIVACY_UPDATED}. If it changes, we will post the update on this page. The <a href="/privacy/" lang="ko">Korean version</a> prevails if the two differ.</p>
</section>"""
    simple_page("/en/privacy/", "Privacy Policy | VIVIDAD",
                "Privacy policy of the VIVIDAD website: information collected, purposes, cookies and advertising (Google AdSense), and analytics tools.",
                "Privacy Policy", f"Effective {PRIVACY_UPDATED}", body, active="/en/privacy/", lang="en")


def build_404():
    html_s = head("페이지를 찾을 수 없습니다 | VIVIDAD 비비다드", "요청하신 페이지를 찾을 수 없습니다.", "/404.html",
                  robots="noindex, follow", ads=False) + header()
    html_s += """<section class="page-head"><div class="inner"><h1>페이지를 찾을 수 없습니다</h1>
<p>요청하신 페이지가 없거나 주소가 바뀌었습니다.</p>
<p><a class="btn" href="/">홈으로</a></p></div></section>
"""
    (ROOT / "404.html").write_text(html_s + footer(ads=False), encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- feeds
def build_sitemap(posts, today):
    urls = [("/", today), ("/about/", today), ("/services/", today), ("/contact/", today), ("/privacy/", PRIVACY_UPDATED),
            ("/gallery/", today), ("/family/", today)]
    urls += [(f"/{c}/", today) for c in CATEGORIES]
    urls += [(f"/en{u}", PRIVACY_UPDATED if u == "/privacy/" else today)
             for u in ("/", "/about/", "/services/", "/contact/", "/privacy/", "/gallery/")]
    urls += [(f"/en/{c}/", today) for c in CATEGORIES_EN]
    urls += [(p["url"], p.get("updated", p["date"])) for p in posts]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    xml += [f"  <url>\n    <loc>{SITE}{u}</loc>\n    <lastmod>{d}</lastmod>\n  </url>" for u, d in urls]
    xml.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(xml) + "\n", encoding="utf-8", newline="\n")


def build_feed(posts):
    def rfc(d):
        return dt.datetime.strptime(d, "%Y-%m-%d").strftime("%a, %d %b %Y 09:00:00 +0900")

    items = "".join(f"""
  <item>
    <title>{esc(p['title'])}</title>
    <link>{SITE}{p['url']}</link>
    <guid>{SITE}{p['url']}</guid>
    <pubDate>{rfc(p['date'])}</pubDate>
    <category>{CATEGORIES[p['category']][0]}</category>
    <description>{esc(p['description'])}</description>
  </item>""" for p in posts[:20])
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>{SITE_NAME}</title>
  <link>{SITE}/</link>
  <description>퍼포먼스 마케팅, 웹·앱 개발, 여행과 맛집 기록</description>
  <language>ko</language>{items}
</channel>
</rss>
"""
    (ROOT / "feed.xml").write_text(feed, encoding="utf-8", newline="\n")


def build_llms(posts, today, posts_en=()):
    lines = [
        "# VIVIDAD (비비다드)",
        "",
        "> VIVIDAD Co., Ltd. (비비다드) is a Korean company working in digital performance marketing, ad tech, and web and app service development. Slogan: OUR EXPERIENCE YOUR SUCCESS. The site also publishes a blog (Korean, with English versions under /en/) with marketing insights, development notes, travel photo essays and food records. All photographs are original works by VIVIDAD.",
        "",
        "## Key facts",
        f"- Company: {COMPANY} (비비다드)",
        f"- Website: {SITE}/",
        f"- Contact: {SITE}/contact/",
        "- Jeju Headquarters (제주도 본사): 제주특별자치도 제주시 한림읍 귀덕로 82, 2층 (2F, 82, Gwideok-ro, Hallim-eup, Jeju-si, Jeju-do)",
        "- Seoul Office (서울 사무소): 서울특별시 구로구 디지털로31길 12, 2층 (2F-37, 12, Digital-ro 31-gil, Guro-gu, Seoul)",
        "- Languages: Korean (main), English (/en/)",
        "",
        "## Business",
        "- Digital performance marketing: media and campaign agency, app user acquisition (UA), search ads, banner/display ads, smart store SEO, viral marketing, out-of-home (OOH).",
        "- Ad tech: VIVIDAD develops and operates its own ad-tech based platform.",
        "- Web and app development: websites and mobile apps, plus analytics (GA4, GTM, Clarity), ad integration (AdSense, AdMob), search and AI-search optimization.",
        "- Strategic business investment.",
        "",
        "## Pages",
        f"- [About]({SITE}/about/): company overview, way of working, office locations",
        f"- [Services]({SITE}/services/): marketing, ad tech, web and app development, FAQ",
        f"- [Contact]({SITE}/contact/): inquiry form",
        f"- [Gallery]({SITE}/gallery/): photographs by VIVIDAD",
        f"- [English site]({SITE}/en/): the whole site in English (company pages, blog posts, gallery)",
        f"- [Privacy Policy]({SITE}/privacy/)",
        "",
        "## Services operated by VIVIDAD",
        "- [AD Safari — Light & Distance](https://ad-safari.co.kr/): an online gallery of photographs and short films from Jeju and across Korea (2016–2026), in seven themed rooms. English.",
        "",
    ]
    for c, (name, desc) in CATEGORIES.items():
        items = [p for p in posts if p["category"] == c]
        if not items:
            continue
        lines += [f"## {name} ({SITE}/{c}/)", ""]
        lines += [f"- [{p['title']}]({SITE}{p['url']}): {p['description']}" for p in items]
        lines.append("")
    for c, (name, desc) in CATEGORIES_EN.items():
        items = [p for p in posts_en if p["category"] == c]
        if items:
            lines += [f"## {name}, English ({SITE}/en/{c}/)", ""]
            lines += [f"- [{p['title']}]({SITE}{p['url']}): {p['description']}" for p in items]
            lines.append("")
    lines += [f"_Last updated: {today}_", ""]
    (ROOT / "llms.txt").write_text("\n".join(lines), encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- main
def copy_photos(src, needed):
    BLOG_IMG.mkdir(parents=True, exist_ok=True)
    for pid in sorted(needed):
        genre = pid.rsplit("-", 1)[0]
        for suffix in ("", "-sm"):
            dst = BLOG_IMG / f"{pid}{suffix}.webp"
            if not dst.exists():
                shutil.copy2(Path(src) / "photos" / genre / f"{pid}{suffix}.webp", dst)


def scan_photo_ids(posts):
    ids = {"sea-001", "sky-005", "nature-004", "heritage-002", "sea-012", "mountain-007", "sky-002"}
    for p in posts:
        ids.add(p["cover"])
        ids.update(re.findall(r'^!\[.*?\]\(([\w-]+)', p["body_md"], re.M))
    return ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--photos", help="path to the feelsphoto repository (copies missing photos into images/blog)")
    args = ap.parse_args()
    posts = sorted((read_post(f) for f in CONTENT.glob("*.md")), key=lambda p: (p["date"], p["slug"]), reverse=True)
    if args.photos:
        copy_photos(args.photos, scan_photo_ids(posts))
    today = max([p.get("updated", p["date"]) for p in posts] + [PRIVACY_UPDATED])
    posts_en = [e for e in (read_post_en(p) for p in posts) if e]
    for e in posts_en:
        LANG_PAIRS[f"/{e['category']}/{e['slug']}/"] = e["url"]
        LANG_PAIRS_REV[e["url"]] = f"/{e['category']}/{e['slug']}/"
    for p in posts:
        build_post(p, posts)
    for e in posts_en:
        build_post(e, posts_en)
    for c in CATEGORIES:
        build_category(c, posts)
        build_category(c, posts_en, "en")
    build_home(posts)
    build_about()
    build_services()
    build_contact()
    build_privacy()
    build_family()
    build_gallery(posts)
    build_gallery(posts_en, "en")
    build_en(posts_en)
    build_404()
    build_sitemap(posts + posts_en, today)
    build_feed(posts)
    build_llms(posts, today, posts_en)
    for p in posts:
        print(f"{p['url']:<45} {p['chars']:>5} chars  {len(p['photos'])} photos")
    missing = [p["slug"] for p in posts if not (CONTENT_EN / f"{p['slug']}.md").exists()]
    print(f"English posts: {len(posts_en)}/{len(posts)}" + (f"  missing: {', '.join(missing)}" if missing else ""))


if __name__ == "__main__":
    main()
