#!/usr/bin/env python3
"""Gera o site estático em _site/ a partir de content/ (editado pelo Pages CMS).

Uso:  pip install pyyaml pillow && python3 _build/build.py
Roda automaticamente no GitHub (Actions) a cada mudança no repositório.
"""
import hashlib
import html
import os
import re
import shutil
import urllib.parse

import yaml
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_site")
CACHE = os.path.join(ROOT, ".cache")
SITE_TITLE = "Diego Saldiva - Photography"
INSTAGRAM = "https://www.instagram.com/diego_saldiva/"
MAX_SIDE = 2000      # fotos maiores que isso são reduzidas na publicação
THUMB_SIDE = 700
TAGS = [("personal", "Personal"), ("assignments", "Assignments")]  # ordem e nome dos filtros da home
REDIRECTS = {"contact-form": "contact", "momentos-e-máculas": "momentos-e-maculas", "video": "video-1", "smash": "reveries", "assigments": "commissions"}
STATIC = ["files", "style.css", "site.js", "favicon.svg", "robots.txt", "fonts", "scroll.css", "scroll.js", "scroll-glass.js"]


def load(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


# ------------------------------------------------------------------ imagens
DIMS = {}


def img_file(p):
    """'/img/x.jpg' -> caminho no disco, ou None se não existir."""
    if not p:
        return None
    f = os.path.join(ROOT, urllib.parse.unquote(p).lstrip("/"))
    return f if os.path.isfile(f) else None


def dims(p):
    if p not in DIMS:
        f = img_file(p)
        if not f:
            DIMS[p] = (1000, 1000)
        elif f.endswith(".svg"):
            head = open(f, encoding="utf-8", errors="ignore").read(2000)
            vb = re.search(r'viewBox="[\d.\s-]*?([\d.]+)\s+([\d.]+)"', head)
            w = re.search(r'\swidth="([\d.]+)', head)
            h = re.search(r'\sheight="([\d.]+)', head)
            if vb:
                DIMS[p] = (round(float(vb.group(1))), round(float(vb.group(2))))
            elif w and h:
                DIMS[p] = (round(float(w.group(1))), round(float(h.group(1))))
            else:
                DIMS[p] = (1000, 1000)
        else:
            with Image.open(f) as im:
                im = ImageOps.exif_transpose(im)
                DIMS[p] = im.size
    return DIMS[p]


def ok(p):
    if img_file(p):
        return True
    print(f"  aviso: foto não encontrada: {p}")
    return False


def thumb_url(p):
    return "/img/thumb/" + p.split("/img/", 1)[1] if p.startswith("/img/") else p


def publish_images():
    """Copia img/ para _site/img (reduzindo fotos grandes) e gera miniaturas."""
    src = os.path.join(ROOT, "img")
    os.makedirs(os.path.join(OUT, "img", "thumb"), exist_ok=True)
    os.makedirs(os.path.join(CACHE, "img", "thumb"), exist_ok=True)
    for name in sorted(os.listdir(src)):
        s = os.path.join(src, name)
        if not os.path.isfile(s) or name.startswith("."):
            continue
        stamp = hashlib.md5(open(s, "rb").read()).hexdigest()
        for kind, side in (("full", MAX_SIDE), ("thumb", THUMB_SIDE)):
            rel = name if kind == "full" else os.path.join("thumb", name)
            cached = os.path.join(CACHE, "img", rel)
            mark = cached + ".stamp"
            if not (os.path.exists(cached) and os.path.exists(mark) and open(mark).read() == stamp):
                make_variant(s, cached, side, kind)
                open(mark, "w").write(stamp)
            shutil.copy2(cached, os.path.join(OUT, "img", rel))


def make_variant(src, dst, side, kind):
    if src.lower().endswith((".svg", ".gif")):
        shutil.copy2(src, dst)
        return
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)
        small_enough = max(im.size) <= side and os.path.getsize(src) < 2_500_000
        if kind == "full" and small_enough:
            shutil.copy2(src, dst)
            return
        im.thumbnail((side, side))
        if dst.lower().endswith(".png"):
            im.save(dst, optimize=True)
        else:
            im.convert("RGB").save(dst, quality=82 if kind == "full" else 80, optimize=True, progressive=True)


def img_tag(p, zoom=True, thumb=False, alt="", style=""):
    w, h = dims(p)
    z = f' data-zoom="{p}"' if zoom else ""
    st = f' style="{style}"' if style else ""
    return (f'<img src="{thumb_url(p) if thumb else p}" width="{w}" height="{h}" loading="lazy" '
            f'decoding="async" alt="{html.escape(alt)}"{z}{st}>')


def caption_html(text):
    if not text:
        return ""
    t = html.unescape(re.sub(r"<[^>]+>", "", text)).replace("\xa0", " ").strip()  # legendas são texto simples
    if not t:
        return ""
    t = html.escape(t).replace("\n", "<br>")
    return f'<figcaption class="caption">{t}</figcaption>'


# ------------------------------------------------------------------ galerias
def auto_positions(photos, start_y=0.0):
    """Layout automático para fotos sem posição: duas faixas, alternando tamanhos."""
    sizes = [38, 28, 33, 24, 42, 30]
    lanes = [[6.0, start_y], [54.0, start_y + 6]]  # x, base de cada faixa
    out = {}
    for i, p in enumerate(photos):
        w, h = dims(p)
        width = sizes[i % len(sizes)]
        lane = min(lanes, key=lambda l: l[1])
        jitter = (i * 7) % 12
        x = min(lane[0] + jitter, 100 - width)
        out[p] = {"x": x, "y": lane[1], "width": width, "z": i + 1}
        lane[1] += width * h / w + 5
    return out


def g_freeform(g):
    photos = [p for p in g.get("photos") or [] if ok(p)]
    if not photos:
        return ""
    pos = {}
    if g.get("layout", "original") != "auto":
        for it in g.get("positions") or []:
            if it.get("image") in photos and it.get("width") is not None:
                pos[it["image"]] = it
    missing = [p for p in photos if p not in pos]
    if missing:
        bottom = max([it.get("y", 0) + it["width"] * dims(p)[1] / dims(p)[0] for p, it in pos.items()] or [0])
        pos.update(auto_positions(missing, bottom + (4 if pos else 0)))
    total = max(it.get("y", 0) + it["width"] * dims(p)[1] / dims(p)[0] for p, it in pos.items()) or 1
    caps = captions(g)
    parts = []
    for p in photos:
        it = pos[p]
        st = (f'left:{float(it.get("x", 0)):.3f}%;top:{float(it.get("y", 0)) / total * 100:.4f}%;'
              f'width:{float(it["width"]):.3f}%;z-index:{int(it.get("z", 1))}')
        parts.append(f'<figure class="ff-i" style="{st}" data-drag>{img_tag(p)}{caption_html(caps.get(p))}</figure>')
    return f'<div class="g-freeform" style="padding-bottom:{total:.4f}%">{"".join(parts)}</div>'


def captions(g):
    return {c.get("image"): c.get("text") for c in g.get("captions") or [] if c.get("image")}


def simple_figs(g, cls, style_fn=None):
    caps = captions(g)
    out = []
    for p in g.get("photos") or []:
        if not ok(p):
            continue
        st = f' style="{style_fn(p)}"' if style_fn else ""
        out.append(f'<figure class="{cls}"{st}>{img_tag(p)}{caption_html(caps.get(p))}</figure>')
    return "".join(out)


def g_justify(g):
    rh = float((g.get("options") or {}).get("row_height") or 20)

    def st(p):
        w, h = dims(p)
        return f"flex:{w / h:.4f} 1 {w / h * rh:.2f}rem"
    return f'<div class="g-justify">{simple_figs(g, "j-i", st)}<span class="j-fill"></span></div>'


def g_columns(g):
    cols = (g.get("options") or {}).get("columns") or 3
    return f'<div class="g-columns" style="--cols:{cols}">{simple_figs(g, "c-i")}</div>'


def g_grid(g):
    cols = (g.get("options") or {}).get("columns") or 3
    return f'<div class="g-grid" style="--cols:{cols}">{simple_figs(g, "gr-i")}</div>'


def g_slideshow(g):
    photos = [p for p in g.get("photos") or [] if ok(p)]
    if not photos:
        return ""
    caps = captions(g)
    slides = "".join(f'<figure class="s-i{" on" if i == 0 else ""}">{img_tag(p, zoom=False)}{caption_html(caps.get(p))}</figure>'
                     for i, p in enumerate(photos))
    auto = ' data-auto="4000"' if (g.get("options") or {}).get("autoplay") else ""
    return (f'<div class="g-slideshow"{auto}>{slides}'
            f'<button class="s-prev" aria-label="Previous"></button>'
            f'<button class="s-next" aria-label="Next"></button>'
            f'<div class="s-count">1 / {len(photos)}</div></div>')


GALLERY = {"freeform": g_freeform, "justify": g_justify, "columns": g_columns,
           "grid": g_grid, "slideshow": g_slideshow}


def thumb_grid(entries, cols=7, mcols=2):
    cells = []
    for slug, page in entries:
        t = page.get("thumbnail") or first_photo(page)
        if not t or not ok(t):
            continue
        cells.append(thumb_tile(f"/{slug}/", t, page.get("title", ""), page.get("tags") or []))
    return thumb_wrap(cells, cols, mcols)


def thumb_wrap(cells, cols=7, mcols=2):
    return f'<div class="g-thumbs" style="--cols:{cols};--mcols:{mcols}">{"".join(cells)}</div>'


def thumb_tile(href, photo, title, tags=()):
    tags = html.escape(" ".join(str(t) for t in tags))
    return (f'<a class="t-i" href="{html.escape(href)}" data-tags="{tags}">'
            f'<span class="t-img"><span class="t-pic">{img_tag(photo, zoom=False, thumb=True, alt=title)}'
            f'<span class="t-title">{html.escape(title)}</span></span></span></a>')


def first_photo(page):
    for g in page.get("galleries") or []:
        for p in g.get("photos") or []:
            return p
    m = re.search(r'<photo[^>]*src="([^"]+)"', page.get("content") or "")
    return m.group(1) if m else None


def all_photos(page):
    """Todas as fotos de uma página, na ordem: as das galerias e as soltas no texto."""
    out = []
    for g in page.get("galleries") or []:
        out += [p for p in g.get("photos") or [] if p]
    out += re.findall(r'<photo[^>]*src="([^"]+)"', page.get("content") or "")
    for _, ph in named_photos(page) if page.get("include") else []:
        out.append(ph)
    return out


PAGES = {}   # todas as páginas, preenchido em main()


def named_photos(page):
    """(nome, foto) de cada foto das páginas reunidas, começando pela foto de capa de cada uma.
    Um grupo dentro de outro (Single Portraits em Portraits) mantém o nome de cada pessoa."""
    out = []
    for s, p in included(page, PAGES):
        out += named_photos(p) if p.get("include") else [
            (p.get("title", s), ph) for ph in dict.fromkeys([p.get("hover_image")] + all_photos(p)) if ph]
    return out


# ------------------------------------------------------------------ conteúdo

def contact_form(page):
    """Formulário de contato (Web3Forms): aparece quando a página tem a chave no painel."""
    key = (page.get("form_key") or "").strip()
    if not key:
        return ""
    return f"""
<form class="contact-form" action="https://api.web3forms.com/submit" method="POST">
  <input type="hidden" name="access_key" value="{html.escape(key)}">
  <input type="hidden" name="subject" value="New message from diegosaldiva.com">
  <input type="hidden" name="from_name" value="diegosaldiva.com">
  <input type="checkbox" name="botcheck" class="cf-hp" tabindex="-1" autocomplete="off" aria-hidden="true">
  <label>Name<input type="text" name="name" required autocomplete="name"></label>
  <label>Email<input type="email" name="email" required autocomplete="email"></label>
  <label>Message<textarea name="message" rows="6" required></textarea></label>
  <button type="submit">Send</button>
  <p class="cf-status" role="status" aria-live="polite"></p>
</form>"""


def included(page, pages):
    """Páginas que esta página reúne (campo "Reunir outras páginas"), na ordem do painel."""
    slugs = [os.path.splitext(os.path.basename(str(r)))[0] for r in page.get("include") or []]
    # páginas ainda sem nenhuma foto (ex.: um trabalho novo em preparação) não aparecem
    return [(s, pages[s]) for s in slugs if s in pages and pages[s] is not page and all_photos(pages[s])]


def render_group(page, pages):
    """Página que reúne outras: as fotos continuam sendo editadas só nas páginas de origem."""
    subs = included(page, pages)
    if not subs:
        return render(page)
    if page.get("include_style") != "gallery":   # uma página embaixo da outra
        links, secs = [], []
        for s, p in subs:   # filtro com o nome curto: "Mey x MAR", dentro de MAR, vira "Mey"
            name = re.sub(r"\s+x\s+" + re.escape(page.get("title") or "") + r"\s*$", "", p.get("title", s), flags=re.I)
            key = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or s
            links.append(f'<a href="#{key}" data-filter="{key}"{"" if secs else ' class="on"'} data-name="{html.escape(name)}">{html.escape(name)}</a>')
            # o nome já está na barra: aqui sai o título de mesmo nome (na página própria ele continua)
            body = re.sub(r"<h2>\s*(?:<b>)?\s*" + re.escape(html.escape(name)) + r"\s*(?:</b>)?\s*(?:<br>\s*)?(</h2>\s*(?:<br>)?)?",
                          lambda m: "" if m.group(1) else "<h2>", render(p), count=1) if len(subs) > 1 else render(p)
            secs.append(f'<section class="inc{" t-hidden" if secs else ""}" data-tags="{key}">{body}</section>')
        # barra fixa: título, um nome por trabalho (abre no primeiro) e o site do cliente
        site = (page.get("include_link") or "").strip()
        site = (f'<a class="inc-site" href="{html.escape(site)}" target="_blank" rel="noopener">'
                f'{html.escape(re.sub(r"^https?://|/$", "", site))}</a>') if site else ""
        nav = f'<nav class="filters" aria-label="Filter">{"".join(links)}</nav>' if len(subs) > 1 else ""
        own = render({**page, "content": re.sub(r"<h1>.*?</h1>", "", page.get("content") or "", count=1, flags=re.S)})
        return f'<div class="inc-bar"><h1>{html.escape(page.get("title", ""))}</h1>{nav}{site}</div>{own}{"".join(secs)}'
    # uma galeria só, com o nome de cada trabalho na legenda
    skip = page.get("include_skip") or []
    photos, caps, own = [], [], [p for g in page.get("galleries") or [] for p in g.get("photos") or []]
    for title, ph in [("", p) for p in own] + named_photos(page):
        if ph not in photos and ph not in skip and ok(ph) and not ph.endswith(".svg"):
            photos.append(ph)
            caps.append({"image": ph, "text": title})
    head = re.sub(r'<div data-gallery="\d+">\s*</div>', "", page.get("content") or "")
    gallery = {"photos": photos, "captions": caps, "options": {"row_height": 34}}
    return render({**page, "content": head, "galleries": []}) + f'<div class="inc-gallery">{g_justify(gallery)}</div>'


def render(page):
    c = page.get("content") or ""
    gals = page.get("galleries") or []
    used = set()

    def gal(m):
        i = int(m.group(1)) - 1
        used.add(i)
        if 0 <= i < len(gals):
            return GALLERY.get(gals[i].get("type", "freeform"), g_freeform)(gals[i])
        return ""
    c = re.sub(r'<div data-gallery="(\d+)">\s*</div>', gal, c)
    # galerias novas que ainda não estão no texto entram no fim da página
    for i, g in enumerate(gals):
        if i not in used:
            c += "\n<br>" + GALLERY.get(g.get("type", "freeform"), g_freeform)(g)

    def photo(m):
        a = {k: html.unescape(v) for k, v in re.findall(r'([\w-]+)="([^"]*)"', m.group(1))}
        flags = set(re.findall(r'\s(zoom|drag)(?=[\s>]|$)', " " + m.group(1)))
        p = a.get("src")
        if not p or not ok(p):
            return ""
        st = f' style="width:{a["width"]}"' if a.get("width") else ""
        tag = img_tag(p, zoom="zoom" in flags and not a.get("href"))
        if a.get("href"):
            tag = f'<a href="{html.escape(a["href"])}">{tag}</a>'
        drag = " data-drag" if "drag" in flags else ""
        return f'<figure class="mi"{st}{drag}>{tag}{caption_html(html.unescape(m.group(2)))}</figure>'
    c = re.sub(r"<photo([^>]*)>(.*?)</photo>", photo, c, flags=re.S)
    c = c.replace("<columns>", '<div class="cols">').replace("</columns>", "</div>")
    c = re.sub(r'<column span="(\d+)">', r'<div class="col" style="flex:\1 1 0">', c)
    c = c.replace("<column>", '<div class="col">').replace("</column>", "</div>")
    c = re.sub(r'<iframe([^>]*?)\sstyle="[^"]*"', r"<iframe\1", c)
    c = re.sub(r"(<iframe[^>]*>\s*</iframe>)", r'<div class="embed">\1</div>', c)
    c = re.sub(r'<a href="(https?://[^"]+)"(?![^>]*target=)', r'<a href="\1" target="_blank" rel="noopener"', c)
    return c + contact_form(page)


def hover_link(slug, page, cls="", big=False):
    """Link de um projeto no índice da home; data-img é a foto que aparece ao passar o mouse."""
    img = page.get("hover_image") or page.get("thumbnail") or first_photo(page)
    data = f' data-img="{img}"' if img and img_file(img) else ""
    title = html.escape(page.get("title", slug))
    if big:  # nomes longos quebram depois do "&", como no protótipo
        title = title.replace(" &amp; ", " &amp;<br>")
        # slideshow na própria home: todas as fotos do trabalho, começando pela do mouse.
        # Caminhos sem a barra inicial; o script completa com o mesmo prefixo de data-img.
        photos = []
        for ph in [img] + all_photos(page):
            if ph and ph.startswith("/") and ph not in photos and img_file(ph):
                photos.append(ph)
        if photos:
            rel = " ".join(urllib.parse.quote(ph.lstrip("/")) for ph in photos)
            data += f' data-photos="{html.escape(rel)}" data-title="{html.escape(page.get("title", slug))}"'
    return f'<li><a href="/{slug}/"{data}{cls}>{title}</a></li>'


def link_item(link):
    """Link solto numa coluna da home (título, imagem do mouse e endereço), ex.: cada vídeo."""
    url = (link.get("url") or "").strip()
    title = html.escape(link.get("title") or url)
    if not url:
        return f"<li>{title}</li>"
    img = link.get("image")
    data = f' data-img="{img}"' if img and img_file(img) else ""
    ext = ' target="_blank" rel="noopener"' if url.startswith("http") else ""
    return f'<li><a href="{html.escape(url)}"{data}{ext}>{title}</a></li>'


def section_cover(sec, photos):
    """Capa da seção no celular: a escolhida no painel ou a primeira foto que existir."""
    return next((p for p in [sec.get("cover")] + photos if p and img_file(p)), None)


def mobile_home(index_cols, big, entries):
    """Home no celular: miniaturas com filtros. As colunas com vários projetos viram grades (e filtros);
    listas grandes e colunas só de links (Video) viram uma miniatura que leva à página da seção."""
    grids, filters, rest = [], [], []
    for sec in index_cols:
        items, links = entries(sec), sec.get("links") or []
        title = sec.get("title", "")
        key = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        cells = []
        for slug, page in items:
            t = page.get("thumbnail") or first_photo(page)
            if t and ok(t):
                cells.append(thumb_tile(f"/{slug}/", t, page.get("title", ""), [key]))
        cover = section_cover(sec, [l.get("image") for l in links])
        if links and cover:
            href = f"/{sec['slug']}/" if sec.get("slug") else links[0].get("url", "/")
            cells.append(thumb_tile(href, cover, title, [key]))
        if len(items) > 1:
            grids.append(thumb_wrap(cells))
            filters.append((key, title))
        else:
            rest += cells
    for sec in big:
        cover = section_cover(sec, [p.get("hover_image") or p.get("thumbnail") for _, p in entries(sec)])
        if cover and sec.get("slug"):
            rest.append(thumb_tile(f"/{sec['slug']}/", cover, sec.get("title", "")))
    if rest:
        grids.append(thumb_wrap(rest))
    links = '<a href="#" data-filter="" class="on">All</a>' + "".join(
        f'<a href="#{k}" data-filter="{k}">{html.escape(t)}</a>' for k, t in filters)
    nav = f'<nav class="filters" aria-label="Filter projects">{links}</nav>' if filters else ""
    return f'<div class="m-home">{nav}{"".join(grids)}</div>\n'


# vídeos cujo dono não deixa tocar fora do YouTube: o clique segue o link normal (na home, o próprio YouTube)
NO_EMBED = {"HSjqH0He5ho"}   # Il Postiglione


def video_embed(url, pages):
    """Endereço para tocar o vídeo dentro da página (YouTube ou Vimeo), ou "" se não houver.
    Aceita o endereço do próprio vídeo ou o de um trecho da página de vídeos (/video-1/#v-3)."""
    text = url
    m = re.fullmatch(r"/([\w-]+)/#([\w-]+)", url)
    if m:
        parts = (pages.get(m.group(1), {}).get("content") or "").split(f'id="{m.group(2)}"', 1)
        text = re.split(r'<span id="', parts[1], maxsplit=1)[0] if len(parts) == 2 else ""
    yt = re.search(r"(?:youtube(?:-nocookie)?\.com/(?:embed/|watch\?(?:[^\s\"']*&(?:amp;)?)?v=)|youtu\.be/)([\w-]{11})", text)
    if yt and yt.group(1) in NO_EMBED:
        return ""
    if yt:
        return f"https://www.youtube-nocookie.com/embed/{yt.group(1)}?autoplay=1&rel=0&playsinline=1"
    vm = re.search(r"vimeo\.com/(?:video/)?(\d+)", text)
    return f"https://player.vimeo.com/video/{vm.group(1)}?autoplay=1&dnt=1" if vm else ""


# capa para vídeos sem imagem: retângulo neutro (o símbolo de play vem do CSS)
NO_COVER = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='1600' height='900'%3E%3Crect width='1600' "
            "height='900' fill='%23cfcbc2'/%3E%3C/svg%3E")


def scroll_page(index_cols, big, entries, pages, featured=(), counts=None):
    """Home "Rolagem": uma foto grande por vez, com a lista de projetos e filtros.
    Links soltos (Video) e listas grandes (Portraits) não entram na lista principal: aparecem apenas
    pelo próprio filtro. Se a lista grande tiver uma página com o mesmo endereço (/portraits/),
    essa página a representa em All. "featured" (painel) escolhe os primeiros da lista."""
    rows, filters, main_count, solo_counts = [], [], 0, [0]
    first = [f"/{os.path.splitext(os.path.basename(str(r)))[0]}/" for r in featured]

    def add(href, title, img, cat, tag, solo, embed="", mark="", see_all="", slides=()):
        w, h = (1600, 900) if img == NO_COVER else dims(img)
        off = " hidden" if solo else ""
        title = html.escape(title)
        play = f' data-embed="{html.escape(embed)}"' if embed else ""
        blank = ' target="_blank" rel="noopener"' if href.startswith("http") else ""   # links externos abrem em outra aba
        if slides:   # abre as fotos aqui mesmo, sem sair da home (caminhos sem a barra inicial: a home fica na raiz)
            play = f' data-slides="{html.escape(" ".join(urllib.parse.quote(p.lstrip("/")) for p in slides))}"'
            names = dict((ph, t) for t, ph in named_photos(PAGES.get(href.strip("/"), {})))
            if names:   # grupo: a legenda muda com a foto
                play += f' data-names="{html.escape("|".join(names.get(p, "") for p in slides))}"'
        photo = (f'<a class="sc-photo" href="{html.escape(href)}" aria-hidden="true"{off}{play}{blank}><img data-img="{img}" width="{w}" height="{h}" alt=""></a>')
        # linha sob o título: categoria e número de fotos (só a categoria quando há uma foto só, e nos vídeos)
        n = (counts or {}).get(href.strip("/"), 0)
        sub = html.escape(" — ".join(x for x in [cat, f"{n} photos" if n > 1 else ""] if x))
        row = (f'<li{off}><a href="{html.escape(href)}" data-title="{title}" data-sub="{sub}" data-tag="{tag}"{" data-solo" if solo else ""}{mark}{blank}>'
               f'<span></span><span>{title}</span></a></li>')   # o número vem do scroll.js
        if see_all:
            row = row.replace(' data-tag=', f' data-all="{see_all}" data-tag=', 1)
        rank = first.index(href) if href in first and not solo else len(first)
        rows.append((rank, photo, row))

    for sec in index_cols[:1] + big + index_cols[1:]:
        solo, before = sec in big, len(rows)
        cat, items, links = sec.get("title", ""), entries(sec), sec.get("links") or []
        tag = re.sub(r"[^a-z0-9]+", "-", cat.lower()).strip("-")
        if len(items) > 1 or len(links) > 1:
            filters.append(f'<a href="#{tag}" data-filter="{tag}">{html.escape(cat)}</a>')
        cover = pages.get(sec.get("slug")) if solo else None
        if cover:
            img = cover.get("hover_image") or cover.get("thumbnail") or first_photo(cover)
            if img and img_file(img):
                add(f"/{sec['slug']}/", cover.get("title", cat), img, "", tag, False, mark=" data-cover", see_all=f"/{sec['slug']}/")
                main_count += 1
                before += 1
        for slug, page in items:
            img = page.get("hover_image") or page.get("thumbnail") or first_photo(page)
            if img and img_file(img):
                add(f"/{slug}/", page.get("title", slug), img, cat, tag, solo, see_all=f"/{sec['slug']}/" if cover else "",
                    slides=[p for p in dict.fromkeys([img] + all_photos(page)) if p.startswith("/") and img_file(p)] if solo else ())
                main_count += not solo
        for l in links:
            if l.get("url"):
                img = l.get("image")
                add(l["url"], l.get("title") or l["url"], img if img and img_file(img) else NO_COVER, cat, tag, True,
                    video_embed(l["url"], pages))
        solo_counts.append(len(rows) - before)
    rows.sort(key=lambda r: r[0])   # estável: depois dos destaques, vale a ordem das seções
    photos, rows = [r[1] for r in rows], [r[2] for r in rows]
    steps = max(main_count, *solo_counts)   # a maior lista que pode aparecer de uma vez
    return (f'<link rel="stylesheet" href="/scroll.css?v={asset_version("scroll.css")}">'
            + '<div class="sc-step"></div>' * (steps - 1) + '<div class="sc-step last"></div>'
            + f'<div class="sc-stage">{"".join(photos)}<div class="sc-side" style="--count:{steps}">'
              f'<nav class="filters" aria-label="Filter projects"><a href="#" data-filter="" class="on">All</a>{"".join(filters)}</nav>'
              f'<div class="sc-wrap"><span class="sc-mark" aria-hidden="true"></span><ul class="sc-list">{"".join(rows)}</ul></div></div>'
              '<div class="sc-now" aria-live="polite"><h1></h1><p><span></span><a class="sc-all" hidden></a></p></div></div>'
            + f'<script src="/scroll-glass.js?v={asset_version("scroll-glass.js")}" defer></script>'
              f'<script src="/scroll.js?v={asset_version("scroll.js")}" defer></script>')


def home_index(index_cols, big, entries, coming_next):
    out = mobile_home(index_cols, big, entries)
    if index_cols:
        cols = "".join(
            f'<div><small>{html.escape(sec.get("title", ""))}</small><ul>'
            + "".join(hover_link(slug, page) for slug, page in entries(sec))
            + "".join(link_item(l) for l in sec.get("links") or []) + "</ul></div>"
            for sec in index_cols)
        out += f'<section class="hi-index" style="--n:{len(index_cols)}">{cols}</section>\n'
    for sec in big:
        items = entries(sec)
        half = (len(items) + 1) // 2
        lists = "".join("<ul>" + "".join(hover_link(slug, page, big=True) for slug, page in part) + "</ul>"
                        for part in (items[:half], items[half:]) if part)
        name = html.escape(sec.get("title", ""))
        if sec.get("slug"):
            name = f'<a href="/{sec["slug"]}/">{name} →</a>'
        out += (f'<hr class="hi-rule"><p class="hi-sub">{name}</p>'
                f'<section class="hi-big">{lists}</section>\n')
    note = (coming_next or "").strip()
    if note:
        out += ('<div class="hi-next"><p>COMING NEXT<br>' + html.escape(note).replace("\n", "<br>") + "</p></div>\n")
    out += ('<div class="hi-hover" aria-hidden="true"><div class="hi-frame"><img alt="">'
            '<button class="hi-prev" aria-label="Previous photo"></button>'
            '<button class="hi-next" aria-label="Next photo"></button>'
            '<button class="hi-close" aria-label="Close">×</button>'
            '<p class="hi-info"><span class="hi-title"></span><span class="hi-count"></span></p>'
            '</div></div>\n')
    return out


HEADER = f"""<header class="site-header">
  <a class="h-info" href="/about/">About</a>
  <a class="brand" href="/">Diego Saldiva</a>
  <nav><a href="/contact/">Contact</a><a href="{INSTAGRAM}" target="_blank" rel="noopener">Instagram</a></nav>
  <button class="menu-btn" type="button" aria-label="Menu" aria-expanded="false" aria-controls="menu"><i></i><i></i></button>
</header>"""

MENU = ""   # menu do celular; montado a partir das seções da home (main)


def build_menu(home):
    """Menu de tela cheia do celular: uma linha por seção visível da home, mais About, Contact e Instagram.
    data-tag deixa o menu usar o filtro da própria página, quando ela tem um."""
    rows = []
    for sec in home.get("sections") or []:
        if not sec.get("show_on_home", True) or not sec.get("slug"):
            continue
        title, refs = sec.get("title", ""), sec.get("projects") or []
        tag, href = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"), f"/{sec['slug']}/"
        if len(refs) == 1 and not sec.get("links"):   # seção de um projeto só: vai direto a ele, com o nome dele
            slug = os.path.splitext(os.path.basename(str(refs[0])))[0]
            title, href = load(os.path.join(ROOT, "content", "pages", f"{slug}.yml")).get("title", title), f"/{slug}/"
        elif sec.get("style") != "big":   # as outras abrem a home já filtrada
            href = f"/#{tag}"
        rows.append((sec.get("style") != "big", f'<li><a href="{href}" data-tag="{tag}">{html.escape(title)}</a></li>'))
    if len(rows) > 1:   # Portraits (lista grande) logo depois da primeira seção
        rows = rows[:1] + sorted(rows[1:], key=lambda r: r[0])
    return ('<nav class="menu" id="menu" aria-label="Menu" inert><div class="menu-in"><ul>' + "".join(r[1] for r in rows)
            + '</ul><ul><li><a href="/about/">About</a></li><li><a href="/contact/">Contact</a></li>'
              f'<li><a href="{INSTAGRAM}" target="_blank" rel="noopener">Instagram</a></li></ul></div></nav>')


def text_of(c, n=160):
    t = re.sub(r"<[^>]+>", " ", c or "")
    t = html.unescape(re.sub(r"\s+", " ", t)).strip()
    return (t[:n].rsplit(" ", 1)[0] + "…") if len(t) > n else t


def asset_version(name):
    """Versão curta do arquivo: muda quando o conteúdo muda, para o navegador não usar uma cópia antiga."""
    try:
        return hashlib.md5(open(os.path.join(ROOT, name), "rb").read()).hexdigest()[:8]
    except OSError:
        return "0"


def page_html(title, body, desc="", cls="", og_img=None, body_attrs=""):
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
<link rel="preload" href="/fonts/Gambetta-Variable.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/style.css?v={asset_version("style.css")}">
</head>
<body class="{cls}"{body_attrs}>
{HEADER}
{MENU}
<main class="page-content">
{body}
</main>
<footer class="site-footer">© Diego Saldiva</footer>
<script src="/site.js?v={asset_version("site.js")}" defer></script>
</body>
</html>
"""


def relativize(path, content):
    """Links absolutos (/x) viram relativos: funciona no domínio e no endereço de teste."""
    pre = "../" * path.count("/") or "./"
    content = re.sub(r'((?:href|src|data-zoom|data-img|data-all)=")/(?!/)', lambda m: m.group(1) + pre, content)
    return content.replace("url=/", "url=" + pre)


def write(path, content):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(relativize(path, content) if path.endswith(".html") else content)


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    for s in STATIC:
        src = os.path.join(ROOT, s)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(OUT, s))
        elif os.path.exists(src):
            shutil.copy2(src, OUT)
    open(os.path.join(OUT, ".nojekyll"), "w").close()

    pages = {}
    pdir = os.path.join(ROOT, "content", "pages")
    for f in sorted(os.listdir(pdir)):
        if f.endswith((".yml", ".yaml")):
            pages[os.path.splitext(f)[0]] = load(os.path.join(pdir, f))
    PAGES.update(pages)
    home = load(os.path.join(ROOT, "content", "home.yml"))
    global MENU
    MENU = build_menu(home)

    urls, counts = ["/"], {}   # counts: quantas fotos cada página mostra de fato
    for slug, page in pages.items():
        print("página:", slug)
        body = render_group(page, pages)
        counts[slug] = len(set(re.findall(r'<img src="(/img/[^"]+)"', body)) - set(re.findall(r'<img src="(/img/[^"]+\.svg)"', body)))
        thumb = page.get("thumbnail") or first_photo(page)
        write(f"{slug}/index.html", page_html(page.get("title", slug), body,
                                             desc=page.get("description") or text_of(page.get("content")),
                                             cls=("narrow " if page.get("narrow") else "") + f"page-{slug}",
                                             og_img=thumb if thumb and thumb.startswith("/") else None,
                                             body_attrs="" if page.get("collapse_text", True) else " data-no-collapse"))
        urls.append(f"/{slug}/")

    def entries(section):
        out = []
        for ref in section.get("projects") or []:
            slug = os.path.splitext(os.path.basename(str(ref)))[0]
            if slug in pages:
                out.append((slug, pages[slug]))
            else:
                print(f"  aviso: projeto não encontrado na home: {ref}")
        return out

    index_cols, big = [], []
    for sec in home.get("sections") or []:
        if sec.get("slug") and sec["slug"] not in pages:   # uma página com o mesmo endereço tem preferência
            write(f"{sec['slug']}/index.html", page_html(sec.get("title", ""),
                  f"<h1>{html.escape(sec.get('title', ''))}</h1>" + thumb_grid(entries(sec), cols=5)))
            urls.append(f"/{sec['slug']}/")
        if not sec.get("show_on_home", True):
            continue
        (big if sec.get("style") == "big" else index_cols).append(sec)
    home_body = home_index(index_cols, big, entries, home.get("coming_next"))
    # três desenhos de home já testados: Grade (site atual), Índice (texto) e Rolagem, que é a home daqui
    write("index.html", page_html("", scroll_page(index_cols, big, entries, pages, home.get("featured") or [], counts),
                                  cls="page-scroll", body_attrs=" data-no-collapse"))
    write("indice/index.html", page_html("Index", home_body, cls="home home-index"))
    write("scroll/index.html", '<!DOCTYPE html><title>Diego Saldiva</title><link rel="canonical" href="/">'
                               '<script>location.replace("../" + location.hash)</script>'
                               '<noscript><meta http-equiv="refresh" content="0; url=/"></noscript>')

    for old, new in REDIRECTS.items():
        if os.path.exists(os.path.join(OUT, new, "index.html")):
            write(f"{old}/index.html", f'<!DOCTYPE html><meta http-equiv="refresh" content="0; url=/{new}/">'
                                       f'<link rel="canonical" href="/{new}/">')
    # 404 com links absolutos (é servido em qualquer endereço)
    with open(os.path.join(OUT, "404.html"), "w", encoding="utf-8") as f:
        f.write(page_html("Not found", '<div class="contact"><h1>Page not found</h1>'
                                       '<p><a href="/">← Back to the homepage</a></p></div>'))
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"  <url><loc>https://diegosaldiva.com{urllib.parse.quote(u)}</loc></url>\n" for u in urls)
          + "</urlset>\n")
    publish_images()
    print(f"{len(pages)} páginas + home geradas em _site/")


if __name__ == "__main__":
    main()
