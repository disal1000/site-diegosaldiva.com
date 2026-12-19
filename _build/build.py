#!/usr/bin/env python3
"""Converte o conteúdo exportado do Cargo (content.json) em páginas HTML estáticas.

Uso:  python3 _build/build.py
Lê _build/content.json e escreve as páginas na raiz do site.
Para editar textos, mude content.json (ou o HTML gerado) e rode de novo.
"""
import html
import json
import os
import re
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, "_build", "content.json"), encoding="utf-8"))
PAGES = DATA["pages"]
STRUCT = DATA["struct"]
SITE_TITLE = "Diego Saldiva - Photography"
INSTAGRAM = "https://www.instagram.com/diego_saldiva/"
EMAIL = "mail@diegosaldiva.com"

# ---------------------------------------------------------------- media
MEDIA = {}
for p in PAGES.values():
    for m in p.get("media") or []:
        MEDIA[m["hash"]] = m
    if p.get("thumbnail"):
        MEDIA[p["thumbnail"]["hash"]] = p["thumbnail"]
IMG_DIR = os.path.join(ROOT, "img")
FILES = {os.path.splitext(f)[0]: f for f in os.listdir(IMG_DIR) if "." in f}


def img_src(h, thumb=False):
    f = FILES[h]
    if thumb and os.path.exists(os.path.join(IMG_DIR, "thumb", f)):
        return "/img/thumb/" + f
    return "/img/" + f


def dims(h):
    m = MEDIA.get(h) or {}
    return m.get("width") or 1000, m.get("height") or 1000


def attrs(s):
    return {k: html.unescape(v) for k, v in re.findall(r'([\w-]+)="([^"]*)"', s)}


def scale_css(v):
    if not v:
        return ""
    v = v.strip()
    if re.fullmatch(r"[\d.]+", v):
        v += "%"
    if v in ("100%",):
        return ""
    return f"width:{v};"


def img_tag(h, extra_cls="", style="", zoom=True, thumb=False, alt=""):
    w, hh = dims(h)
    big = img_src(h)
    z = f' data-zoom="{big}"' if zoom else ""
    return (f'<img src="{img_src(h, thumb)}" width="{w}" height="{hh}" loading="lazy" '
            f'decoding="async" alt="{html.escape(alt)}"{z}'
            f'{" class=" + chr(34) + extra_cls + chr(34) if extra_cls else ""}'
            f'{" style=" + chr(34) + style + chr(34) if style else ""}>')


def media_item(a, in_gallery=False):
    h = a.get("hash")
    if not h or h not in FILES:
        return ""
    style = "" if in_gallery else scale_css(a.get("scale"))
    zoom = "zoomable" in a.get("class", "") and not a.get("href")
    tag = img_tag(h, zoom=zoom)
    if a.get("href"):
        tag = f'<a href="{html.escape(a["href"])}" target="_blank" rel="noopener">{tag}</a>'
    drag = " data-drag" if a.get("uses") == "drag" else ""
    return f'<figure class="mi"{" style=" + chr(34) + style + chr(34) if style else ""}{drag}>{tag}{a.get("_cap", "")}</figure>'


ITEM_RE = re.compile(r"<media-item([^>]*)>(.*?)</media-item>", re.S)


def cap_of(inner):
    m = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", inner or "", re.S)
    if not m:
        return ""
    t = re.sub(r"^(\s|<br\s*/?>)+|(\s|<br\s*/?>)+$", "", m.group(1))
    return f'<figcaption class="caption">{t}</figcaption>' if t else ""


def items_of(inner):
    out = []
    for m in ITEM_RE.finditer(inner):
        a = attrs(m.group(1))
        a["_cap"] = cap_of(m.group(2))
        out.append(a)
    return out


# ---------------------------------------------------------------- galleries
def g_freeform(a, inner):
    its = items_of(inner)
    if not its:
        return ""
    total_h = 0.0
    out = []
    for it in its:
        h = it.get("hash")
        if h not in FILES:
            continue
        w, hh = dims(h)
        s = float(it.get("freeform-scale") or 20)
        x = float(it.get("freeform-x") or 0)
        y = float(it.get("freeform-y") or 0)
        total_h = max(total_h, y + s * hh / w)
        out.append((it, s, x, y))
    total_h = total_h or 1
    parts = []
    for it, s, x, y in out:
        z = it.get("freeform-z") or "1"
        st = f"left:{x:.3f}%;top:{y / total_h * 100:.4f}%;width:{s:.3f}%;z-index:{z}"
        tag = img_tag(it["hash"], zoom="zoomable" in it.get("class", ""))
        drag = " data-drag" if it.get("uses") == "drag" else ""
        parts.append(f'<figure class="ff-i" style="{st}"{drag}>{tag}{it.get("_cap", "")}</figure>')
    return f'<div class="g-freeform" style="padding-bottom:{total_h:.4f}%">{"".join(parts)}</div>'


def g_justify(a, inner):
    rh = float(re.sub(r"[^\d.]", "", a.get("row-height", "20")) or 20)
    parts = []
    for it in items_of(inner):
        h = it.get("hash")
        if h not in FILES:
            continue
        w, hh = dims(h)
        r = w / hh
        parts.append(f'<figure class="j-i" style="flex:{r:.4f} 1 {r * rh:.2f}rem">'
                     f'{img_tag(h, zoom="zoomable" in it.get("class", ""))}{it.get("_cap", "")}</figure>')
    return f'<div class="g-justify">{"".join(parts)}<span class="j-fill"></span></div>'


def g_columns(a, inner, cols=None):
    cols = cols or a.get("columns") or "3"
    parts = [f'<figure class="c-i">{img_tag(it["hash"], zoom="zoomable" in it.get("class", ""))}{it.get("_cap", "")}</figure>'
             for it in items_of(inner) if it.get("hash") in FILES]
    return f'<div class="g-columns" style="--cols:{cols}">{"".join(parts)}</div>'


def g_grid(a, inner):
    cols = a.get("columns") or "3"
    parts = [f'<figure class="gr-i">{img_tag(it["hash"], zoom="zoomable" in it.get("class", ""))}{it.get("_cap", "")}</figure>'
             for it in items_of(inner) if it.get("hash") in FILES]
    return f'<div class="g-grid" style="--cols:{cols}">{"".join(parts)}</div>'


def g_slideshow(a, inner):
    its = [it for it in items_of(inner) if it.get("hash") in FILES]
    if not its:
        return ""
    slides = "".join(
        f'<figure class="s-i{" on" if i == 0 else ""}">{img_tag(it["hash"], zoom=False)}</figure>'
        for i, it in enumerate(its))
    auto = ' data-auto="4000"' if a.get("autoplay") not in (None, "false") or "autoplay-delay" in a else ""
    return (f'<div class="g-slideshow"{auto}>{slides}'
            f'<button class="s-prev" aria-label="Anterior"></button>'
            f'<button class="s-next" aria-label="Próxima"></button>'
            f'<div class="s-count">1 / {len(its)}</div></div>')


def thumb_index(a):
    set_id = a["thumbnail-index"].split(":", 1)[1]
    meta = json.loads(urllib.parse.unquote(a.get("thumbnail-index-metadata", "%7B%7D")))
    kids = [k for k in STRUCT.get(set_id, []) if PAGES.get(k, {}).get("thumbnail")]
    kids.sort(key=lambda k: meta.get(k, {}).get("sort", 999))
    cols = a.get("columns") or "7"
    mcols = a.get("mobile-columns") or "2"
    cells = []
    for k in kids:
        p = PAGES[k]
        cells.append(
            f'<a class="t-i" href="/{p["purl"]}/">'
            f'<span class="t-img">{img_tag(p["thumbnail"]["hash"], zoom=False, thumb=True, alt=p["title"])}</span>'
            f'<span class="t-title">{html.escape(p["title"])}</span></a>')
    return f'<div class="g-thumbs" style="--cols:{cols};--mcols:{mcols}">{"".join(cells)}</div>'


GALLERY_RE = re.compile(r"<(gallery-[a-z]+)([^>]*)>(.*?)</\1>", re.S)


def convert_galleries(c):
    def rep(m):
        kind, a, inner = m.group(1), attrs(m.group(2)), m.group(3)
        if "thumbnail-index" in a:
            return thumb_index(a)
        return {
            "gallery-freeform": g_freeform,
            "gallery-justify": g_justify,
            "gallery-columnized": g_columns,
            "gallery-grid": g_grid,
            "gallery-slideshow": g_slideshow,
        }[kind](a, inner)
    return GALLERY_RE.sub(rep, c)


# ---------------------------------------------------------------- general cleanup
def convert(c):
    # imagens antigas (<img> inline do Cargo 2)
    def legacy(m):
        a = attrs(m.group(1))
        u = a.get("data-src") or a.get("src", "")
        h = u.split("/i/")[1].split("/")[0] if "/i/" in u else None
        if h and h in FILES:
            sc = a.get("data-scale")
            st = f' style="width:{sc}%"' if sc and sc != "100" else ""
            return f'<figure class="mi"{st}><img src="/img/{FILES[h]}" loading="lazy" alt="" data-zoom="/img/{FILES[h]}"></figure>'
        return ""
    c = re.sub(r"<img([^>]*)/?>", legacy, c)
    c = convert_galleries(c)
    c = ITEM_RE.sub(lambda m: media_item({**attrs(m.group(1)), "_cap": cap_of(m.group(2))}), c)
    # colunas
    c = re.sub(r'<column-set([^>]*)>', lambda m: '<div class="cols">', c)
    c = c.replace("</column-set>", "</div>")

    def unit(m):
        a = attrs(m.group(1))
        span = a.get("span")
        st = f' style="flex:{span} 1 0"' if span else ""
        return f'<div class="col"{st}>'
    c = re.sub(r"<column-unit([^>]*)>", unit, c)
    c = c.replace("</column-unit>", "</div>")
    # remove wrappers vazios do Cargo
    c = re.sub(r'<div class="gradient">', "<div>", c)
    c = re.sub(r'\s(grid-[a-z]+)="[^"]*"', "", c)
    c = re.sub(r'\s(grid-responsive|grid-row)=""', "", c)
    c = re.sub(r'<span uses="fit-text">', "<span>", c)
    # iframes responsivos
    c = re.sub(r'<iframe([^>]*?)\sstyle="[^"]*"', r"<iframe\1", c)
    c = re.sub(r"(<iframe[^>]*>\s*</iframe>)", r'<div class="embed">\1</div>', c)
    # links internos
    c = re.sub(r'href="(?!https?:|mailto:|#|/)([^"]+)"', lambda m: f'href="/{m.group(1)}/"', c)
    c = c.replace('href="/contact-form/"', 'href="/contact/"')
    c = c.replace("https://www.instagram.com/cargoworld/", INSTAGRAM)
    # links externos abrem nova aba
    c = re.sub(r'<a href="(https?://[^"]+)"(?![^>]*target=)', r'<a href="\1" target="_blank" rel="noopener"', c)
    return c


# ---------------------------------------------------------------- layout
HEADER = f"""<header class="site-header">
  <a class="brand" href="/">Diego Saldiva</a>
  <nav><a href="/about/">About</a><a href="/contact/">Contact</a><a href="{INSTAGRAM}" target="_blank" rel="noopener">Instagram</a></nav>
</header>"""


def page_html(title, body, desc="", cls="", og_img=None):
    t = SITE_TITLE if not title else f"{title} — Diego Saldiva"
    desc = desc or "Diego Saldiva — photographer living and working between São Paulo, Brazil and Bern, Switzerland."
    og = f'\n<meta property="og:image" content="https://diegosaldiva.com{og_img}">' if og_img else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(t)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta property="og:title" content="{html.escape(t)}">
<meta property="og:description" content="{html.escape(desc)}">{og}
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preload" href="/fonts/Switzer-Variable.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/style.css">
</head>
<body class="{cls}">
{HEADER}
<main class="page-content">
{body}
</main>
<footer class="site-footer">© Diego Saldiva</footer>
<script src="/site.js" defer></script>
</body>
</html>
"""


def relativize(path, content):
    """Troca links absolutos (/x) por relativos, para funcionar também numa subpasta
    (ex.: endereço de teste do GitHub Pages)."""
    if not path.endswith(".html"):
        return content
    pre = "../" * path.count("/") or "./"
    content = re.sub(r'((?:href|src|data-zoom)=")/(?!/)', lambda m: m.group(1) + pre, content)
    return content.replace("url=/", "url=" + pre)


def write(path, content):
    content = relativize(path, content)
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


def text_of(c, n=160):
    t = re.sub(r"<[^>]+>", " ", c)
    t = html.unescape(re.sub(r"\s+", " ", t)).strip()
    return (t[:n].rsplit(" ", 1)[0] + "…") if len(t) > n else t


SKIP = {"header-desktop", "header-mobile", None}
written = []
for pid, p in PAGES.items():
    purl = p.get("purl")
    if purl in SKIP or p.get("page_type") == "set" or not (p.get("content") or p.get("media")):
        continue
    content = p.get("content") or ""
    if not content.strip() and p.get("thumbnail"):  # página só com imagem (ex.: Estelle)
        content = f'<media-item class="zoomable" hash="{p["thumbnail"]["hash"]}"></media-item>'
    body = convert(content)
    og = img_src(p["thumbnail"]["hash"]) if p.get("thumbnail") else None
    if purl == "index":
        write("index.html", page_html("", body, cls="home"))
        written.append("/")
        continue
    cls = "narrow" if purl == "estelle" else ""
    write(f"{purl}/index.html", page_html(p["title"], body, desc=text_of(content), cls=cls, og_img=og))
    written.append(f"/{purl}/")

# páginas das seções (stories, assigments...) => grade de miniaturas
for set_id, kids in STRUCT.items():
    if set_id == "root":
        continue
    sp = PAGES[set_id]
    body = f"<h1>{html.escape(sp['title'])}</h1>" + thumb_index({"thumbnail-index": "set:" + set_id, "columns": "5"})
    write(f"{sp['purl']}/index.html", page_html(sp["title"], body))
    written.append(f"/{sp['purl']}/")

# contato
contact = f"""<div class="contact">
<h1>Contact</h1>
<p>A photographer living and working between<br>São Paulo, Brazil and Bern, Switzerland.</p>
<p><a href="mailto:{EMAIL}">{EMAIL}</a><br>
<a href="tel:+41786969424">+41 (0) 78 696 94 24</a><br>
<a href="{INSTAGRAM}" target="_blank" rel="noopener">Instagram @diego_saldiva</a></p>
</div>"""
write("contact/index.html", page_html("Contact", contact))
write("contact-form/index.html", '<!DOCTYPE html><meta http-equiv="refresh" content="0; url=/contact/"><link rel="canonical" href="/contact/">')
written += ["/contact/"]

write("404.html", page_html("Not found", '<div class="contact"><h1>Page not found</h1><p><a href="/">← Back to the homepage</a></p></div>'))

# sitemap
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + "".join(f"  <url><loc>https://diegosaldiva.com{urllib.parse.quote(u)}</loc></url>\n" for u in written)
      + "</urlset>\n")
write("robots.txt", "User-agent: *\nAllow: /\nSitemap: https://diegosaldiva.com/sitemap.xml\n")
print(len(written), "pages")
