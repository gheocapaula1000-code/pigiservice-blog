#!/usr/bin/env python3
"""
Generatore statico per l'hub blog Pi.Gi Service.
Legge content/site.json, content/articles/*.md e content/qa/*.json
e genera il sito completo in dist/ pronto per il deploy a 0 euro.
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
import sys
from urllib.parse import quote
from urllib.parse import urlparse
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "content"
ARTICLES_DIR = CONTENT_DIR / "articles"
QA_DIR = CONTENT_DIR / "qa"
ASSETS_DIR = ROOT / "assets"
DIST_DIR = ROOT / "dist"


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    text = text.lstrip("\ufeff")
    if not text.startswith("---\n"):
        raise ValueError("Frontmatter mancante")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("Chiusura frontmatter mancante")
    meta_raw = text[4:end].strip()
    body = text[end + 5 :].strip()
    meta: dict[str, str] = {}
    for line in meta_raw.splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        val = v.strip()
        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            val = val[1:-1]
        meta[k.strip()] = val
    return meta, body


def render_inline(text: str) -> str:
    # Links [label](url)
    tokens: list[str] = []

    def stash_link(m: re.Match[str]) -> str:
        label = esc(m.group(1))
        url = m.group(2).strip()
        is_ext = url.startswith("http://") or url.startswith("https://")
        attrs = ' target="_blank" rel="noopener noreferrer"' if is_ext else ""
        idx = len(tokens)
        tokens.append(f'<a href="{esc(url)}"{attrs}>{label}</a>')
        return f"\x00LINK{idx}\x00"

    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", stash_link, text)
    s = esc(s)
    # Bold **text**
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    # Italic *text*
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    for idx, tok in enumerate(tokens):
        s = s.replace(f"\x00LINK{idx}\x00", tok)
    return s


def markdown_to_html(md: str) -> str:
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue
        if line.startswith("### "):
            out.append(f"<h3>{render_inline(line[4:].strip())}</h3>")
            i += 1
            continue
        if line.startswith("## "):
            out.append(f"<h2>{render_inline(line[3:].strip())}</h2>")
            i += 1
            continue
        if line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(f"<li>{render_inline(lines[i][2:].strip())}</li>")
                i += 1
            out.append("<ul>\n" + "\n".join(items) + "\n</ul>")
            continue
        if re.match(r"^\d+\.\s+", line):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i]):
                item_text = re.sub(r"^\d+\.\s+", "", lines[i]).strip()
                items.append(f"<li>{render_inline(item_text)}</li>")
                i += 1
            out.append("<ol>\n" + "\n".join(items) + "\n</ol>")
            continue
        # Paragraph
        para = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "- ")) and not re.match(r"^\d+\.\s+", lines[i]):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{render_inline(' '.join(para))}</p>")
    return "\n".join(out)


def format_date_it(iso_date: str) -> str:
    months = [
        "", "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno",
        "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre",
    ]
    dt = datetime.strptime(iso_date, "%Y-%m-%d")
    return f"{dt.day} {months[dt.month]} {dt.year}"


def generate_og_image(site: dict[str, Any], out_path: Path) -> None:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return

    w, h = 1200, 630
    img = Image.new("RGB", (w, h), "#F8FAFC")
    draw = ImageDraw.Draw(img)

    # Top accent bar
    draw.rectangle([0, 0, w, 14], fill="#0F4C81")
    # Decorative right panel
    draw.rounded_rectangle([760, 86, 1136, 544], radius=24, fill="#EFF6FF", outline="#BFDBFE", width=2)

    def load_font(size: int, bold: bool = False):
        candidates = (
            [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            ]
            if bold
            else [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            ]
        )
        for p in candidates:
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
        return ImageFont.load_default()

    f_badge = load_font(24, True)
    f_title = load_font(54, True)
    f_sub = load_font(28, False)
    f_item = load_font(24, True)
    f_foot = load_font(22, False)

    draw.rounded_rectangle([72, 86, 405, 134], radius=22, fill="#EFF6FF", outline="#BFDBFE", width=2)
    draw.text((96, 97), "ALTRAVÌ · GUIDE PRATICHE", fill="#0F4C81", font=f_badge)

    draw.text((72, 168), "Guide pratiche su", fill="#0F172A", font=f_title)
    draw.text((72, 236), "PMI, casa e viaggi", fill="#0F4C81", font=f_title)

    draw.text((72, 330), "Articoli chiari, fonti ufficiali verificate", fill="#334155", font=f_sub)
    draw.text((72, 372), "e spazio per le domande dei lettori.", fill="#334155", font=f_sub)

    draw.text((72, 505), "blog.altravi.com  ·  info@pigiservice.com", fill="#475569", font=f_foot)

    # Right card items
    cards = [
        ("#0F4C81", "PMI e Ristoranti"),
        ("#166534", "Casa e Diritti"),
        ("#9A3412", "Viaggi e eSIM"),
    ]
    y = 140
    for color, label in cards:
        draw.rounded_rectangle([792, y, 1104, y + 92], radius=16, fill="#FFFFFF", outline="#E2E8F0", width=2)
        draw.ellipse([816, y + 34, 840, y + 58], fill=color)
        draw.text((856, y + 32), label, fill="#0F172A", font=f_item)
        y += 126

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG", optimize=True)


def render_qa_and_form(
    site: dict[str, Any],
    qa_items: list[dict[str, Any]],
    context_label: str,
    form_id_prefix: str,
) -> str:
    qa_html_parts = []
    for item in qa_items:
        qa_html_parts.append(
            f"""<article class="qa-item">
  <span class="qa-origin">{esc(item.get("origin", "Domanda frequente della redazione"))}</span>
  <p class="qa-q">{esc(item["question"])}</p>
  <p class="qa-a">{esc(item["answer"])}</p>
</article>"""
        )
    qa_list_html = "\n".join(qa_html_parts)

    return f"""<section class="qa-section" id="domande-lettori" aria-labelledby="t-qa-{esc(form_id_prefix)}">
  <h2 id="t-qa-{esc(form_id_prefix)}">Domande e commenti dei lettori</h2>
  <p>Le risposte qui sotto raccolgono le domande frequenti preparate dalla redazione e, mano a mano che arrivano, i dubbi reali inviati dai lettori.</p>
  <div class="qa-list">
{qa_list_html}
  </div>
  <form class="qform js-reader-form" action="{esc(site['sendm8_action'])}" method="POST" novalidate>
    <h3>Fai una domanda o lascia un commento</h3>
    <p class="form-note" style="margin-top:0;margin-bottom:1rem;">Scrivici il tuo dubbio: lo leggiamo per iscritto e aggiorniamo la guida con le risposte più utili per tutti.</p>
    <input type="hidden" name="Origine" value="Blog Altravì">
    <input type="hidden" name="Argomento" value="{esc(context_label)}">
    <div class="hp-field" aria-hidden="true">
      <label for="{esc(form_id_prefix)}-hp">Non compilare</label>
      <input id="{esc(form_id_prefix)}-hp" name="website_hp" type="text" tabindex="-1" autocomplete="off">
    </div>
    <div class="f-grid">
      <div class="field">
        <label for="{esc(form_id_prefix)}-nome">Nome *</label>
        <input id="{esc(form_id_prefix)}-nome" name="Nome" type="text" autocomplete="name" required maxlength="80">
        <p class="err-msg" data-err-for="{esc(form_id_prefix)}-nome" hidden>Inserisci il tuo nome.</p>
      </div>
      <div class="field">
        <label for="{esc(form_id_prefix)}-email">Email (per eventuale risposta) *</label>
        <input id="{esc(form_id_prefix)}-email" name="Email" type="email" autocomplete="email" required maxlength="120">
        <p class="err-msg" data-err-for="{esc(form_id_prefix)}-email" hidden>Inserisci un indirizzo email valido.</p>
      </div>
    </div>
    <div class="field">
      <label for="{esc(form_id_prefix)}-domanda">La tua domanda o il tuo commento *</label>
      <textarea id="{esc(form_id_prefix)}-domanda" name="Domanda" required minlength="10" maxlength="1500" placeholder="Scrivi qui il tuo dubbio o l'argomento che vorresti approfondire..."></textarea>
      <p class="err-msg" data-err-for="{esc(form_id_prefix)}-domanda" hidden>Scrivi una domanda di almeno 10 caratteri.</p>
    </div>
    <label class="check-row" for="{esc(form_id_prefix)}-priv">
      <input id="{esc(form_id_prefix)}-priv" name="Privacy" type="checkbox" required>
      <span>Ho letto l'<a href="/servizio-blog/">Blog per il tuo sito</a>
        <a href="/privacy-policy/">Informativa Privacy</a> e accetto che la mia domanda possa ricevere risposta scritta o essere pubblicata in forma anonima nella guida.</span>
    </label>
    <p class="err-msg" data-err-for="{esc(form_id_prefix)}-priv" hidden style="margin-bottom:0.8rem;">Conferma di aver letto l'Informativa Privacy.</p>
    <button type="submit" class="btn btn-primary">Invia domanda o commento</button>
    <div class="form-status js-form-status" hidden role="status" aria-live="polite"></div>
    <p class="form-note">Contatto solo scritto: in alternativa puoi scrivere direttamente a <a class="nw" href="mailto:{esc(site['email'])}">{esc(site['email'])}</a>.</p>
  </form>
</section>"""


def render_page(
    site: dict[str, Any],
    *,
    title: str,
    description: str,
    canonical_path: str,
    body_html: str,
    nav_current: str = "",
    json_ld_list: list[dict[str, Any]] | None = None,
    og_type: str = "website",
) -> str:
    canonical = site["base_url"].rstrip("/") + canonical_path
    og_img = site["base_url"].rstrip("/") + "/assets/og-image.png"

    nav_links = [
        ("/", "Home"),
        ("/pmi-ristoranti/", "PMI e Ristoranti"),
        ("/risparmio-diritti/", "Casa e Diritti"),
        ("/viaggi-esim-assicurazioni/", "Viaggi e eSIM"),
        ("/#strumenti", "Strumenti gratuiti"),
        ("/servizio-blog/", "Blog per il tuo sito"),
    ]
    nav_html = "\n        ".join(
        f'<a href="{href}"{" aria-current=\"page\"" if nav_current == href else ""}>{esc(label)}</a>'
        for href, label in nav_links
    )

    ld_tags = ""
    if json_ld_list:
        ld_tags = "\n  ".join(
            f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
            for obj in json_ld_list
        )

    return f"""<!doctype html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="google-site-verification" content="OY_ax2BUA9IBOO_AhyvhOrnVYTDHSSLXreV3y1R_yz8">
  <meta name="google-site-verification" content="0fFd-RTEPDMavDtKo6JlooCuJC7tpKjek_XSzUtKjxU">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <meta name="format-detection" content="telephone=no, date=no, address=no, email=no">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{esc(canonical)}">
  <link rel="icon" type="image/svg+xml" href="/assets/favicon.svg">
  <link rel="icon" type="image/png" sizes="64x64" href="/favicon.png?v=1">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png?v=1">
  <link rel="manifest" href="/manifest.webmanifest?v=1">
  <meta name="theme-color" content="#0F4C81">
  <meta name="apple-mobile-web-app-capable" content="yes">
  <meta name="mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-title" content="Blog">
  <meta name="apple-mobile-web-app-status-bar-style" content="default">
  <script>window.addEventListener("beforeinstallprompt",function(e){{e.preventDefault();window.__blogDeferredPrompt=e;window.dispatchEvent(new Event("blog:installable"));}});if("serviceWorker" in navigator){{window.addEventListener("load",function(){{navigator.serviceWorker.register("/sw.js").catch(function(){{}});}});}}</script>
  <link rel="alternate" type="application/rss+xml" title="{esc(site['site_name'])}" href="/feed.xml">
  <meta property="og:locale" content="it_IT">
  <meta property="og:type" content="{esc(og_type)}">
  <meta property="og:site_name" content="{esc(site['site_name'])}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{esc(canonical)}">
  <meta property="og:image" content="{esc(og_img)}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(description)}">
  <meta name="twitter:image" content="{esc(og_img)}">
  <link rel="stylesheet" href="/assets/style.css">
  {ld_tags}
</head>
<body>
  <a class="skip-link" href="#contenuto">Vai al contenuto principale</a>
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="brand" href="/">
        <img class="brand-mark" src="/assets/favicon.svg" alt="" width="30" height="30">
        <span>{esc(site['site_name'])}</span>
      </a>
      <nav class="main-nav" aria-label="Sezioni del blog">
        {nav_html}
      </nav>
    </div>
  </header>

  <main id="contenuto">
{body_html}
  </main>

  <footer class="site-footer">
    <div class="wrap">
      <p class="foot-brand">{esc(site['site_name'])}</p>
      <p class="foot-meta">© 2027 Pi.Gi Service. Tutti i diritti riservati.</p>
      <p class="foot-meta">Dati legali e fiscali: Pi.Gi Service di Gheoca Paula · Via Guido Reni 8, 35133 <span class="nw">{esc(site['city'])}</span> (PD) · <span class="nw">P.IVA&nbsp;{esc(site['piva'])}</span> · <a class="nw" href="mailto:{esc(site['email'])}">{esc(site['email'])}</a></p>
      <nav class="foot-links" aria-label="Collegamenti utili e legali">
        
        <a href="https://altravi.com/">Gruppo Altravì</a>
        <a href="https://onequix.com/" target="_blank" rel="noopener noreferrer">OneQuix</a>
        <a href="/privacy-policy/">Informativa Privacy</a>
        <a href="/cookie-policy/">Cookie</a>
        <a href="/note-legali/">Note legali</a>
        <a href="/feed.xml">Feed RSS</a>
      </nav>
    </div>
  </footer>
  <script src="/assets/app.js" defer></script>
  <script src="/assets/install.js" defer></script>
</body>
</html>
"""


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def audit_dist(dist_dir: Path) -> list[str]:
    issues: list[str] = []
    forbidden_word_re = re.compile(r"\b(AI|IA|KI)\b")
    forbidden_phrases = [
        "in arrivo",
        "di gheoca paula",
        "+ iva",
        "iva esclusa",
        "tel:",
        "+39",
        "hreflang",
    ]
    for p in sorted(dist_dir.rglob("*")):
        if not p.is_file() or p.suffix not in {".html", ".xml", ".js", ".txt"}:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        low = txt.lower()
        for phrase in forbidden_phrases:
            hay = low
            # Dal 29/12/2026 la dicitura legale richiesta è solo nella riga
            # «Dati legali e fiscali: Pi.Gi Service di Gheoca Paula».
            if phrase == "di gheoca paula":
                hay = hay.replace("dati legali e fiscali: pi.gi service di gheoca paula", "")
            if phrase in hay:
                issues.append(f"{p.relative_to(dist_dir)}: frase vietata '{phrase}'")
        # Check visible text for standalone AI/IA/KI
        clean_txt = re.sub(r"<script[\s\S]*?</script>", " ", txt)
        clean_txt = re.sub(r"<[^>]+>", " ", clean_txt)
        m = forbidden_word_re.search(clean_txt)
        if m:
            issues.append(f"{p.relative_to(dist_dir)}: sigla vietata '{m.group(0)}'")
        if p.suffix == ".html":
            if 'name="format-detection"' not in txt:
                issues.append(f"{p.relative_to(dist_dir)}: meta format-detection mancante")
            if 'lang="it"' not in txt:
                issues.append(f"{p.relative_to(dist_dir)}: lang='it' mancante")
            if "05770260288" in txt and "P.IVA&nbsp;05770260288" not in txt:
                issues.append(f"{p.relative_to(dist_dir)}: P.IVA non protetta con &nbsp;")
    return issues


def apply_base_path(dist_dir: Path, base_url: str) -> str:
    """Prefix root-relative internal links with the URL path of base_url
    (needed for GitHub Pages project sites such as /pigiservice-blog/)."""
    prefix = urlparse(base_url).path.rstrip("/")
    if not prefix:
        return ""
    pat = re.compile(r'\b(href|src|action)=(["\'])/(?!/)')
    changed = 0
    for p in dist_dir.rglob("*.html"):
        txt = p.read_text(encoding="utf-8")
        new = pat.sub(lambda m: f"{m.group(1)}={m.group(2)}{prefix}/", txt)
        if new != txt:
            p.write_text(new, encoding="utf-8")
            changed += 1
    return prefix


def main() -> None:
    site = json.loads((CONTENT_DIR / "site.json").read_text(encoding="utf-8"))
    if "--base-url" in sys.argv:
        site["base_url"] = sys.argv[sys.argv.index("--base-url") + 1].rstrip("/")
    niches_by_slug = {n["slug"]: n for n in site["niches"]}

    # Clean dist
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    # Generate OG image & copy assets
    generate_og_image(site, ASSETS_DIR / "og-image.png")
    # Copy assets and interactive tools
    shutil.copytree(ASSETS_DIR, DIST_DIR / "assets")
    tools_src = ROOT / "tools"
    if tools_src.exists():
        tools_dst = DIST_DIR / "tools"
        tools_dst.mkdir(parents=True, exist_ok=True)
        for tf in sorted(tools_src.glob("*.html")):
            txt = tf.read_text(encoding="utf-8")
            if 'name="format-detection"' not in txt:
                txt = txt.replace(
                    '<meta name="viewport"',
                    '<meta name="format-detection" content="telephone=no, date=no, address=no, email=no">\n  <meta name="viewport"',
                    1,
                )
            txt = txt.replace("https://pigiservice.com/blog/tools/", site["base_url"].rstrip("/") + "/tools/")
            (tools_dst / tf.name).write_text(txt, encoding="utf-8")

    # Load articles
    articles: list[dict[str, Any]] = []
    for md_path in sorted(ARTICLES_DIR.glob("*.md")):
        meta, body = parse_frontmatter(md_path.read_text(encoding="utf-8"))
        slug = meta["slug"]
        niche_slug = meta["niche"]
        if niche_slug not in niches_by_slug:
            raise ValueError(f"Nicchia sconosciuta '{niche_slug}' in {md_path.name}")
        qa_path = QA_DIR / f"{slug}.json"
        qa_items = json.loads(qa_path.read_text(encoding="utf-8")) if qa_path.exists() else []
        articles.append(
            {
                **meta,
                "tags_list": [t.strip() for t in meta.get("tags", "").split(",") if t.strip()],
                "body_html": markdown_to_html(body),
                "qa": qa_items,
                "url_path": f"/articoli/{slug}/",
            }
        )

    articles.sort(key=lambda a: (a["date"], a["slug"]), reverse=True)
    home_qa = json.loads((QA_DIR / "home.json").read_text(encoding="utf-8"))

    # 1. Home page
    niche_cards = []
    for n in site["niches"]:
        count = sum(1 for a in articles if a["niche"] == n["slug"])
        niche_cards.append(
            f"""<article class="card">
  <span class="badge" style="color:{esc(n['color'])};background:{esc(n['bg'])};">{count} guide pronte</span>
  <h3><a href="/{esc(n['slug'])}/">{esc(n['name'])}</a></h3>
  <p>{esc(n['description'])}</p>
  <a class="card-link" href="/{esc(n['slug'])}/">Esplora la sezione →</a>
</article>"""
        )

    article_cards = []
    for a in articles:
        n = niches_by_slug[a["niche"]]
        article_cards.append(
            f"""<article class="card">
  <span class="badge" style="color:{esc(n['color'])};background:{esc(n['bg'])};">{esc(n['short_name'])}</span>
  <h3><a href="{esc(a['url_path'])}">{esc(a['title'])}</a></h3>
  <p>{esc(a['description'])}</p>
  <div class="card-meta">
    <span>{esc(format_date_it(a['date']))}</span>
    <span>·</span>
    <span>Lettura {esc(a['read_time'])}</span>
  </div>
  <a class="card-link" href="{esc(a['url_path'])}">Leggi la guida →</a>
</article>"""
        )

    free_tools = site.get("free_tools", [])
    tool_cards = []
    for t in free_tools:
        tool_cards.append(
            f"""<article class="card">
  <span class="badge" style="color:{esc(t['color'])};background:{esc(t['bg'])};">{esc(t['badge'])} · Gratuito</span>
  <h3><a href="/tools/{esc(t['file'])}">{esc(t['title'])}</a></h3>
  <p>{esc(t['description'])}</p>
  <a class="card-link" href="/tools/{esc(t['file'])}">Apri il calcolatore →</a>
</article>"""
        )
    tools_home_section = ""
    if tool_cards:
        tools_home_section = f"""
<section class="section" id="strumenti" aria-labelledby="t-strumenti">
  <div class="wrap">
    <div class="section-head">
      <h2 id="t-strumenti">Strumenti gratuiti interattivi</h2>
      <p>Calcolatori rapidi utilizzabili subito dal browser, senza registrazione e senza installazione.</p>
    </div>
    <div class="grid-3">
      {''.join(tool_cards)}
    </div>
  </div>
</section>"""

    home_body = f"""<section class="hero">
  <div class="wrap">
    <span class="eyebrow">Guide indipendenti e verificate</span>
    <h1>Risposte pratiche per imprese, casa e viaggi</h1>
    <p class="hero-lead">Tre sezioni di guide costruite su fonti ufficiali (Google, ARERA, AGCOM, IVASS, MIMIT e Farnesina), senza giri di parole e con uno spazio aperto alle domande reali dei lettori.</p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="#ultime-guide">Leggi le guide</a>
      <a class="btn btn-secondary" href="#domande-lettori">Fai una domanda alla redazione</a>
    </div>
  </div>
</section>

<section class="section" aria-labelledby="t-nicchie">
  <div class="wrap">
    <div class="section-head">
      <h2 id="t-nicchie">Scegli la tua sezione</h2>
      <p>Ogni sezione raccoglie guide operative aggiornate e strumenti utili per risolvere problemi concreti.</p>
    </div>
    <div class="grid-3">
      {''.join(niche_cards)}
    </div>
  </div>
</section>

<section class="section section-alt" id="ultime-guide" aria-labelledby="t-guide">
  <div class="wrap">
    <div class="section-head">
      <h2 id="t-guide">Guide recenti</h2>
      <p>Tutti gli articoli sono gratuiti, pensati per essere letti comodamente anche da smartphone e verificati su documenti pubblici.</p>
    </div>
    <div class="grid-2">
      {''.join(article_cards)}
    </div>
  </div>
</section>

{tools_home_section}

<section class="section section-alt">
  <div class="wrap">
    {render_qa_and_form(site, home_qa, "Homepage - Guide Altravì", "home")}
  </div>
</section>"""

    home_ld = [
        {
            "@context": "https://schema.org",
            "@type": "Blog",
            "name": site["site_name"],
            "description": site["description"],
            "url": site["base_url"] + "/",
            "inLanguage": "it-IT",
            "publisher": {
                "@type": "Organization",
                "name": site["brand"],
                "url": site["main_site_url"],
                "email": site["email"],
            },
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q["question"],
                    "acceptedAnswer": {"@type": "Answer", "text": q["answer"]},
                }
                for q in home_qa
            ],
        },
    ]

    write_text(
        DIST_DIR / "index.html",
        render_page(
            site,
            title="Altravì Blog 2027 — Guide pratiche su PMI, casa, diritti e viaggi",
            description=site["description"],
            canonical_path="/",
            body_html=home_body,
            nav_current="/",
            json_ld_list=home_ld,
        ),
    )

    # 2. Niche hub pages
    for n in site["niches"]:
        n_articles = [a for a in articles if a["niche"] == n["slug"]]
        cards_html = []
        for a in n_articles:
            cards_html.append(
                f"""<article class="card">
  <h3><a href="{esc(a['url_path'])}">{esc(a['title'])}</a></h3>
  <p>{esc(a['description'])}</p>
  <div class="card-meta">
    <span>{esc(format_date_it(a['date']))}</span>
    <span>·</span>
    <span>Lettura {esc(a['read_time'])}</span>
  </div>
  <a class="card-link" href="{esc(a['url_path'])}">Leggi la guida →</a>
</article>"""
            )

        tools_block = ""
        if n.get("tools"):
            t_cards = "".join(
                f"""<article class="card">
  <h3><a href="{esc(t['url'])}" target="_blank" rel="noopener noreferrer">{esc(t['name'])}</a></h3>
  <p>{esc(t['desc'])}</p>
  <a class="card-link" href="{esc(t['url'])}" target="_blank" rel="noopener noreferrer">Apri {esc(t['name'])} →</a>
</article>"""
                for t in n["tools"]
            )
            tools_block = f"""<section class="section section-alt" aria-labelledby="t-tools">
  <div class="wrap">
    <div class="section-head">
      <h2 id="t-tools">Strumenti utili del Gruppo Altravì per questa sezione</h2>
      <p>App semplici del Gruppo Altravì collegate ai temi trattati nelle guide.</p>
    </div>
    <div class="grid-2">
      {t_cards}
    </div>
  </div>
</section>"""

        niche_body = f"""<section class="hero">
  <div class="wrap">
    <nav class="breadcrumb" aria-label="Percorso">
      <a href="/">Home</a> <span>/</span> <span>{esc(n['name'])}</span>
    </nav>
    <span class="badge" style="color:{esc(n['color'])};background:{esc(n['bg'])};margin-bottom:0.8rem;">Sezione verticale</span>
    <h1>{esc(n['name'])}</h1>
    <p class="hero-lead">{esc(n['description'])}</p>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="section-head">
      <h2>Guide pubblicate</h2>
    </div>
    <div class="grid-2">
      {''.join(cards_html)}
    </div>
  </div>
</section>
{tools_block}"""

        niche_ld = [
            {
                "@context": "https://schema.org",
                "@type": "CollectionPage",
                "name": n["name"],
                "description": n["description"],
                "url": f"{site['base_url']}/{n['slug']}/",
                "inLanguage": "it-IT",
            }
        ]
        write_text(
            DIST_DIR / n["slug"] / "index.html",
            render_page(
                site,
                title=f"{n['name']} 2027 · {site['site_name']}",
                description=n["description"],
                canonical_path=f"/{n['slug']}/",
                body_html=niche_body,
                nav_current=f"/{n['slug']}/",
                json_ld_list=niche_ld,
            ),
        )

    # 3. Article pages
    for a in articles:
        n = niches_by_slug[a["niche"]]
        cta_ext = a["cta_url"].startswith("http")
        cta_attrs = ' target="_blank" rel="noopener noreferrer"' if cta_ext else ""
        related = [x for x in articles if x["slug"] != a["slug"] and x["niche"] == a["niche"]]
        related_html = ""
        if related:
            r_cards = "".join(
                f"""<article class="card">
  <h3><a href="{esc(r['url_path'])}">{esc(r['title'])}</a></h3>
  <p>{esc(r['description'])}</p>
  <a class="card-link" href="{esc(r['url_path'])}">Leggi anche questa guida →</a>
</article>"""
                for r in related[:2]
            )
            related_html = f"""<section class="section section-alt" aria-labelledby="t-rel">
  <div class="wrap">
    <h2 id="t-rel" style="margin-top:0;">Altre guide in {esc(n['short_name'])}</h2>
    <div class="grid-2">{r_cards}</div>
  </div>
</section>"""

        art_full_url = site["base_url"].rstrip("/") + a["url_path"]
        share_url_q = quote(art_full_url, safe="")
        share_text_q = quote(f"{a['title']} — {art_full_url}", safe="")
        share_title_q = quote(a["title"], safe="")
        share_html = f'''<aside class="share-box" aria-label="Condividi questa guida">
      <p class="share-box-title">Ti è stata utile? Condividi la guida o apri il confronto</p>
      <p class="share-box-sub">Inoltrala a chi può risparmiare tempo o soldi, oppure condividila sui social per raccogliere esperienze reali.</p>
      <div class="share-actions">
        <a class="share-btn" href="https://wa.me/?text={share_text_q}" target="_blank" rel="noopener noreferrer">WhatsApp</a>
        <a class="share-btn" href="https://www.facebook.com/sharer/sharer.php?u={share_url_q}" target="_blank" rel="noopener noreferrer">Facebook</a>
        <a class="share-btn" href="https://www.linkedin.com/sharing/share-offsite/?url={share_url_q}" target="_blank" rel="noopener noreferrer">LinkedIn</a>
        <a class="share-btn" href="https://x.com/intent/tweet?text={share_title_q}&amp;url={share_url_q}" target="_blank" rel="noopener noreferrer">X</a>
        <button class="share-btn" type="button" data-copy-url="{esc(art_full_url)}">Copia link</button>
      </div>
    </aside>'''

        art_body = f"""<article>
  <header class="hero">
    <div class="wrap article-shell">
      <nav class="breadcrumb" aria-label="Percorso">
        <a href="/">Home</a> <span>/</span> <a href="/{esc(n['slug'])}/">{esc(n['short_name'])}</a> <span>/</span> <span>Guida</span>
      </nav>
      <span class="badge" style="color:{esc(n['color'])};background:{esc(n['bg'])};margin-bottom:0.8rem;">{esc(n['name'])}</span>
      <h1>{esc(a['title'])}</h1>
      <p class="hero-lead">{esc(a['description'])}</p>
      <div class="article-meta">
        <span>Aggiornato il {esc(format_date_it(a['updated']))}</span>
        <span>·</span>
        <span>Tempo di lettura: {esc(a['read_time'])}</span>
      </div>
    </div>
  </header>

  <div class="wrap">
    <div class="prose">
      {a['body_html']}
    </div>

    {share_html}

    <aside class="cta-box" aria-label="Passo successivo">
      <h2>{esc(a['cta_title'])}</h2>
      <p>{esc(a['cta_text'])}</p>
      <a class="btn btn-primary" href="{esc(a['cta_url'])}"{cta_attrs}>{esc(a['cta_label'])}</a>
    </aside>

    {render_qa_and_form(site, a['qa'], a['title'], a['slug'][:12])}
  </div>
</article>
{related_html}"""

        art_ld: list[dict[str, Any]] = [
            {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": a["title"],
                "description": a["description"],
                "datePublished": a["date"],
                "dateModified": a["updated"],
                "inLanguage": "it-IT",
                "mainEntityOfPage": site["base_url"] + a["url_path"],
                "image": site["base_url"] + "/assets/og-image.png",
                "author": {"@type": "Organization", "name": site["brand"]},
                "publisher": {"@type": "Organization", "name": site["brand"]},
            },
            {
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": site["base_url"] + "/"},
                    {"@type": "ListItem", "position": 2, "name": n["name"], "item": f"{site['base_url']}/{n['slug']}/"},
                    {"@type": "ListItem", "position": 3, "name": a["title"], "item": site["base_url"] + a["url_path"]},
                ],
            },
        ]
        if a["qa"]:
            art_ld.append(
                {
                    "@context": "https://schema.org",
                    "@type": "FAQPage",
                    "mainEntity": [
                        {
                            "@type": "Question",
                            "name": q["question"],
                            "acceptedAnswer": {"@type": "Answer", "text": q["answer"]},
                        }
                        for q in a["qa"]
                    ],
                }
            )

        write_text(
            DIST_DIR / "articoli" / a["slug"] / "index.html",
            render_page(
                site,
                title=f"{a.get('seo_title') or a['title']} · {site['site_name']}",
                description=a["description"],
                canonical_path=a["url_path"],
                body_html=art_body,
                nav_current=f"/{n['slug']}/",
                json_ld_list=art_ld,
                og_type="article",
            ),
        )

    # 4. Legal pages (consistent, no phone numbers, no "di Gheoca Paula")
    legal_pages = {
        "privacy-policy": (
            "Informativa Privacy",
            "Informativa sul trattamento dei dati personali per Guide Pi.Gi Service.",
            f"""<p>Titolare del trattamento: <strong>{esc(site['brand'])}</strong>, <span class="nw">P.IVA&nbsp;{esc(site['piva'])}</span>, con sede a <span class="nw">{esc(site['city'])}</span>. Contatto scritto: <a class="nw" href="mailto:{esc(site['email'])}">{esc(site['email'])}</a>.</p>
<h2>Quali dati raccogliamo</h2>
<p>La semplice lettura delle guide non richiede registrazione e non installa cookie di profilazione. Se compili il modulo «Fai una domanda o lascia un commento» oppure scrivi via email, trattiamo nome, indirizzo email e testo del messaggio esclusivamente per rispondere alla tua richiesta ed eventualmente pubblicare in forma anonima una risposta utile nella guida.</p>
<h2>Base giuridica e conservazione</h2>
<p>Il trattamento avviene ai sensi dell'art. 6, par. 1, lett. b) e f) del Regolamento (UE) 2016/679 (GDPR) per dare riscontro alle richieste ricevute. I messaggi vengono conservati per il tempo necessario alla gestione della risposta e non vengono ceduti a terzi per scopi commerciali. L'invio tecnico del modulo utilizza il servizio di inoltro moduli Sendm8 verso la casella <span class="nw">{esc(site['email'])}</span>.</p>
<h2>Diritti dell'interessato</h2>
<p>Puoi chiedere in ogni momento l'accesso, la rettifica o la cancellazione dei tuoi dati scrivendo a <a class="nw" href="mailto:{esc(site['email'])}">{esc(site['email'])}</a>.</p>""",
        ),
        "cookie-policy": (
            "Cookie Policy",
            "Informativa sui cookie per Guide Pi.Gi Service.",
            """<p>Questo sito editoriale è un sito statico progettato per funzionare senza cookie di profilazione, senza tracciamenti pubblicitari di terze parti e senza font caricati da server esterni.</p>
<p>Eventuali dati tecnici di connessione (come log di sicurezza del server di hosting) sono gestiti esclusivamente per garantire la stabilità e la protezione del sito. Per qualsiasi domanda scrivi a <a class="nw" href="mailto:info@pigiservice.com">info@pigiservice.com</a>.</p>""",
        ),
        "note-legali": (
            "Note legali",
            "Note legali e responsabilità editoriale di Guide Pi.Gi Service.",
            f"""<p>Questo sito è gestito da <strong>{esc(site['brand'])}</strong>, <span class="nw">P.IVA&nbsp;{esc(site['piva'])}</span>, <span class="nw">{esc(site['city'])}</span>. Contatto esclusivamente per iscritto: <a class="nw" href="mailto:{esc(site['email'])}">{esc(site['email'])}</a>.</p>
<h2>Natura dei contenuti</h2>
<p>Tutte le guide pubblicate hanno scopo puramente informativo ed educativo e citano fonti ufficiali verificate al momento della stesura o dell'aggiornamento. I contenuti non costituiscono consulenza legale, fiscale, finanziaria o assicurativa personalizzata e non offrono garanzie legali su casi specifici.</p>
<h2>Collegamenti esterni</h2>
<p>Le guide includono collegamenti a portali istituzionali e ad alcune app del Gruppo Altravì. Ogni sito esterno risponde in autonomia dei propri contenuti e condizioni.</p>""",
        ),
    }

    for slug, (h1, desc, content_html) in legal_pages.items():
        body = f"""<section class="hero">
  <div class="wrap article-shell">
    <nav class="breadcrumb" aria-label="Percorso"><a href="/">Home</a> <span>/</span> <span>{esc(h1)}</span></nav>
    <h1>{esc(h1)}</h1>
  </div>
</section>
<div class="wrap"><div class="prose">{content_html}</div></div>"""
        write_text(
            DIST_DIR / slug / "index.html",
            render_page(
                site,
                title=f"{h1} · {site['site_name']}",
                description=desc,
                canonical_path=f"/{slug}/",
                body_html=body,
            ),
        )


    # 4b. Pagina spiegazione servizio Blog per siti aziendali, e-commerce e qualsiasi sito
    servizio_faqs = [
        (
            "Devo rifare il mio sito attuale per aggiungere un blog?",
            "No. Il blog si collega al tuo sito attuale (WordPress, Shopify, Wix, siti su misura o piattaforme aziendali) oppure su un sottodominio dedicato come blog.tuosito.it, senza toccare ciò che già funziona.",
        ),
        (
            "Devo scrivere io gli articoli o trovare gli argomenti?",
            "No. Ci bastano poche informazioni sulla tua attività e sulle domande che ricevi più spesso dai clienti: pensiamo noi a piano editoriale, struttura, stesura chiara in italiano e pubblicazione.",
        ),
        (
            "Garantite la prima posizione su Google?",
            "No, e diffida da chi la promette: il posizionamento dipende dal settore, dalla concorrenza e dagli aggiornamenti dei motori di ricerca. Noi lavoriamo sugli elementi concreti che contano nel tempo: velocità, struttura tecnica pulita, testi leggibili e risposte utili alle ricerche reali.",
        ),
        (
            "Va bene anche per un e-commerce o una piccola attività locale?",
            "Sì. In un e-commerce le guide aiutano chi compra a scegliere il prodotto giusto e riducono i dubbi prima del carrello; per un'attività locale o uno studio portano visite da persone che cercano proprio quel servizio.",
        ),
        (
            "Come funziona la richiesta di una proposta?",
            "Compili il modulo qui sotto oppure scrivi a info@pigiservice.com indicando l'indirizzo del tuo sito e il tuo settore: ricevi una risposta scritta chiara e senza impegno, calibrata sulle tue esigenze.",
        ),
    ]
    servizio_faq_html = "\n".join(
        f"""      <article class="qa-item">
        <p class="qa-q">{esc(q)}</p>
        <p class="qa-a">{esc(a)}</p>
      </article>"""
        for q, a in servizio_faqs
    )
    servizio_json_ld = [
        {
            "@context": "https://schema.org",
            "@type": "Service",
            "name": "Blog per siti aziendali, e-commerce e qualsiasi tipo di sito",
            "description": "Creazione e gestione editoriale di blog per siti aziendali, negozi online, studi professionali e qualsiasi sito web: articoli chiari, veloci e pronti anche per i social.",
            "url": f"{site['base_url']}/servizio-blog/",
            "provider": {
                "@type": "Organization",
                "name": site["brand"],
                "url": site["main_site_url"],
                "email": site["email"],
            },
            "areaServed": "IT",
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": site["base_url"] + "/"},
                {"@type": "ListItem", "position": 2, "name": "Servizio Blog", "item": f"{site['base_url']}/servizio-blog/"},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": a},
                }
                for q, a in servizio_faqs
            ],
        },
    ]
    servizio_body = f"""<section class="hero">
  <div class="wrap">
    <nav class="breadcrumb" aria-label="Percorso"><a href="/">Home</a> <span>/</span> <span>Blog per il tuo sito</span></nav>
    <span class="badge" style="background:#EFF6FF;color:#0F4C81;margin-bottom:0.85rem;">Servizio Blog · Gruppo Altravì</span>
    <h1>Blog per siti aziendali, <span class="nw">e-commerce</span> e qualsiasi tipo di sito</h1>
    <p class="hero-lead">Un blog curato e gestito al posto tuo: porta visite da Google nel tempo, risponde alle domande dei clienti prima dell'acquisto e ti fornisce contenuti già pronti per i tuoi canali social. Zero tecnicismi, zero tempo sottratto al tuo lavoro.</p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="#richiedi">Richiedi una proposta per il tuo sito</a>
      <a class="btn btn-secondary" href="/">Vedi un esempio reale live &rarr;</a>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="section-head">
      <h2>Funziona su qualsiasi tipo di sito</h2>
      <p>Non importa quale piattaforma usi o quanto è grande la tua attività: un blog ben impostato lavora per te ogni giorno, 24 ore su 24.</p>
    </div>
    <div class="grid-2">
      <article class="card">
        <span class="badge" style="background:#EFF6FF;color:#0F4C81;">Aziende e attività locali</span>
        <h3>Siti aziendali, PMI e locali</h3>
        <p>Ristoranti, centri estetici, artigiani, officine e imprese di servizi: trasformi un sito fermo in una risorsa aggiornata che intercetta chi cerca risposte e fornitori nella tua zona.</p>
      </article>
      <article class="card">
        <span class="badge" style="background:#F0FDF4;color:#166534;">Negozi online</span>
        <h3>E-commerce e cataloghi</h3>
        <p>Guide all'acquisto, confronti e risposte pratiche ai dubbi più frequenti dei clienti prima del carrello: più fiducia nella scelta, meno domande ripetitive e più traffico qualificato sulle schede prodotto.</p>
      </article>
      <article class="card">
        <span class="badge" style="background:#FFF7ED;color:#9A3412;">Consulenza e servizi</span>
        <h3>Studi professionali e freelance</h3>
        <p>Articoli chiari e comprensibili su problemi concreti del tuo settore per farti conoscere da chi cerca una soluzione reale, andando oltre il solo passaparola.</p>
      </article>
      <article class="card">
        <span class="badge" style="background:#F1F5F9;color:#334155;">Qualsiasi piattaforma</span>
        <h3>Qualsiasi sito o web app</h3>
        <p>WordPress, Shopify, Wix, siti su misura o un sottodominio dedicato come <span class="nw">blog.tuosito.it</span>: il blog si integra senza rifare il tuo sito attuale.</p>
      </article>
    </div>
    <div class="section-next">
      <a class="btn btn-secondary" href="#perche">Scopri cosa ti porta in concreto &darr;</a>
    </div>
  </div>
</section>

<section class="section section-alt" id="perche">
  <div class="wrap">
    <div class="section-head">
      <h2>Perché un blog gestito serve davvero al tuo sito</h2>
      <p>Tre risultati concreti e misurabili nel lavoro di tutti i giorni, senza promesse irrealistiche.</p>
    </div>
    <div class="grid-3">
      <article class="card">
        <h3>1. Visite organiche da Google nel tempo</h3>
        <p>A differenza di un post social che sparisce dopo poche ore, una guida chiara e ben strutturata resta trovabile su Google e continua a portare lettori interessati mese dopo mese.</p>
      </article>
      <article class="card">
        <h3>2. Risponde ai dubbi prima del contatto</h3>
        <p>Spieghi con parole semplici come lavori, cosa controllare e quali errori evitare: chi arriva a scriverti o ad acquistare ti conosce già e si fida di più.</p>
      </article>
      <article class="card">
        <h3>3. Contenuti già pronti per i tuoi social</h3>
        <p>Da ogni articolo ricavi subito testi, spunti e link utili per Facebook, Instagram e LinkedIn, così non resti mai senza idee e porti le persone direttamente sul tuo sito.</p>
      </article>
    </div>
    <div class="section-next">
      <a class="btn btn-secondary" href="#come-funziona">Vedi come funziona in 4 passaggi &darr;</a>
    </div>
  </div>
</section>

<section class="section" id="come-funziona">
  <div class="wrap">
    <div class="section-head">
      <h2>Come funziona in 4 passaggi semplicissimi</h2>
      <p>Nessun pannello complicato da imparare: ti guidiamo passo dopo passo dall'idea alla pubblicazione.</p>
    </div>
    <div class="steps-grid">
      <article class="step-card">
        <span class="step-num">1</span>
        <h3>Ci racconti il tuo sito</h3>
        <p>Ci mandi il link del tuo sito e ci dici quali clienti vuoi raggiungere e che domande ricevi più spesso.</p>
      </article>
      <article class="step-card">
        <span class="step-num">2</span>
        <h3>Prepariamo struttura e temi</h3>
        <p>Definiamo il piano degli articoli utili al tuo settore e colleghiamo il blog al tuo sito o al tuo sottodominio.</p>
      </article>
      <article class="step-card">
        <span class="step-num">3</span>
        <h3>Scriviamo e pubblichiamo</h3>
        <p>Pubblichiamo guide leggibili, veloci da smartphone, complete di sitemap, dati strutturati e inviti all'azione verso i tuoi servizi.</p>
      </article>
      <article class="step-card">
        <span class="step-num">4</span>
        <h3>Condividi e raccogli contatti</h3>
        <p>Ogni articolo include pulsanti di condivisione e spunti pronti per i tuoi social, portando lettori direttamente sulle tue pagine.</p>
      </article>
    </div>
    <div class="section-next">
      <a class="btn btn-primary" href="#richiedi">Richiedi una proposta per il tuo sito</a>
      <a class="btn btn-secondary" href="#esempio">Guarda l'esempio live &darr;</a>
    </div>
  </div>
</section>

<section class="section section-alt" id="esempio">
  <div class="wrap">
    <div class="service-highlight">
      <span class="badge" style="background:#FFFFFF;color:#0F4C81;border:1px solid #BFDBFE;">Esempio reale già online</span>
      <h2>Vuoi vedere subito com'è fatto un blog finito?</h2>
      <p>Stai già navigando un esempio concreto: <strong>blog.altravi.com</strong> è un blog completo, veloce da telefono, organizzato per categorie, con articoli chiari, strumenti gratuiti interattivi, sitemap per Google e inviti all'azione in ogni pagina.</p>
      <p>Tre esempi concreti già pubblicati: una guida tecnica per PMI su <a href="/articoli/sito-lento-smartphone-google-pagespeed/">come capire perché il sito è lento da smartphone con PageSpeed</a>, una guida sui diritti dei consumatori su <a href="/articoli/rimborso-ritardo-treno-volo/">rimborso per ritardo di treni e voli</a> e un <a href="/tools/calcolatore-commissioni-ristorante.html">calcolatore gratuito delle commissioni per ristoranti</a>.</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="/">Esplora blog.altravi.com &rarr;</a>
        <a class="btn btn-secondary" href="#richiedi">Voglio un blog così per il mio sito</a>
      </div>
    </div>
  </div>
</section>

<section class="section" id="faq">
  <div class="wrap">
    <div class="section-head">
      <h2>Domande frequenti</h2>
      <p>Risposte chiare e trasparenti prima di iniziare.</p>
    </div>
    <div class="qa-list" style="max-width:var(--prose);">
{servizio_faq_html}
    </div>
    <div class="section-next">
      <a class="btn btn-primary" href="#richiedi">Passa al passo successivo: richiedi una proposta &darr;</a>
    </div>
  </div>
</section>

<section class="section section-alt" id="richiedi">
  <div class="wrap">
    <div class="article-shell">
      <div class="section-head">
        <h2>Richiedi una proposta per il tuo sito</h2>
        <p>Indicaci l'indirizzo del tuo sito e cosa vorresti ottenere con il blog: ti rispondiamo per iscritto in modo chiaro e senza impegno.</p>
      </div>
      <form class="qform js-reader-form" action="{esc(site['sendm8_action'])}" method="post" novalidate>
        <input type="hidden" name="Pagina" value="Servizio Blog per siti">
        <input type="hidden" name="URL_Pagina" value="{esc(site['base_url'])}/servizio-blog/">
        <div class="hp-field" aria-hidden="true">
          <label for="srv-hp">Lascia vuoto</label>
          <input id="srv-hp" name="website_hp" type="text" tabindex="-1" autocomplete="off">
        </div>
        <div class="f-grid">
          <div class="field">
            <label for="srv-nome">Nome *</label>
            <input id="srv-nome" name="Nome" type="text" required autocomplete="name" placeholder="Es. Marco Rossi">
            <p class="err-msg" data-err-for="srv-nome" hidden>Inserisci il tuo nome.</p>
          </div>
          <div class="field">
            <label for="srv-email">Email *</label>
            <input id="srv-email" name="Email" type="email" required autocomplete="email" placeholder="nome@tuosito.it">
            <p class="err-msg" data-err-for="srv-email" hidden>Inserisci un indirizzo email valido.</p>
          </div>
        </div>
        <div class="field">
          <label for="srv-tipo">Tipo di sito *</label>
          <select id="srv-tipo" name="Argomento" required>
            <option value="Blog per sito aziendale / attività locale">Sito aziendale o attività locale</option>
            <option value="Blog per e-commerce / negozio online">E-commerce o negozio online</option>
            <option value="Blog per studio professionale / consulente">Studio professionale o consulente</option>
            <option value="Blog per altro tipo di sito">Altro tipo di sito</option>
          </select>
        </div>
        <div class="field">
          <label for="srv-msg">Link del tuo sito e cosa vorresti ottenere *</label>
          <textarea id="srv-msg" name="Domanda" required placeholder="Es. www.miosito.it — vorremmo articoli pratici per attirare clienti da Google e avere contenuti per i social."></textarea>
          <p class="err-msg" data-err-for="srv-msg" hidden>Scrivi brevemente il link del sito o la tua richiesta.</p>
        </div>
        <label class="check-row">
          <input id="srv-priv" type="checkbox" required>
          <span>Ho letto l'<a href="/privacy-policy/">Informativa Privacy</a> e accetto che i dati siano usati solo per rispondere a questa richiesta.</span>
        </label>
        <p class="err-msg" data-err-for="srv-priv" hidden style="margin-bottom:0.85rem;">Conferma di aver letto l'informativa privacy.</p>
        <button class="btn btn-primary" type="submit">Invia richiesta scritta</button>
        <div class="form-status js-form-status" hidden role="status" aria-live="polite"></div>
        <p class="form-note">Preferisci scrivere direttamente? Invia un'email a <a class="nw" href="mailto:{esc(site['email'])}">{esc(site['email'])}</a>.</p>
      </form>
    </div>
  </div>
</section>"""
    write_text(
        DIST_DIR / "servizio-blog" / "index.html",
        render_page(
            site,
            title="Creazione e gestione blog aziendale ed e-commerce 2027 | Altravì",
            description="Creiamo e gestiamo il blog per il tuo sito aziendale o e-commerce: articoli chiari, veloci e SEO-friendly per portare visite organiche da Google nel tempo.",
            canonical_path="/servizio-blog/",
            body_html=servizio_body,
            nav_current="/servizio-blog/",
            json_ld_list=servizio_json_ld,
        ),
    )

    # 5. sitemap.xml
    urls_xml = [
        (site["base_url"] + "/", "2027-01-02", "1.0"),
        (f"{site['base_url']}/servizio-blog/", "2027-01-02", "0.9"),
        *[(f"{site['base_url']}/{n['slug']}/", "2027-01-02", "0.9") for n in site["niches"]],
        *[(site["base_url"] + a["url_path"], a["updated"], "0.8") for a in articles],
        *[(f"{site['base_url']}/tools/{t['file']}", "2027-01-02", "0.8") for t in free_tools],
        (f"{site['base_url']}/privacy-policy/", "2027-01-02", "0.3"),
        (f"{site['base_url']}/cookie-policy/", "2027-01-02", "0.3"),
        (f"{site['base_url']}/note-legali/", "2027-01-02", "0.3"),
    ]
    sitemap_entries = "\n".join(
        f"  <url><loc>{esc(u)}</loc><lastmod>{d}</lastmod><priority>{p}</priority></url>"
        for u, d, p in urls_xml
    )
    write_text(
        DIST_DIR / "sitemap.xml",
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_entries}\n</urlset>\n',
    )

    # 5a. PWA: manifest, service worker, icone alla root
    if (ROOT / "pwa").exists():
        shutil.copytree(ROOT / "pwa", DIST_DIR, dirs_exist_ok=True)

    # 5b. CNAME per dominio personalizzato GitHub Pages
    if (ROOT / "CNAME").exists():
        shutil.copy2(ROOT / "CNAME", DIST_DIR / "CNAME")

    # 6. robots.txt
    write_text(
        DIST_DIR / "robots.txt",
        f"User-agent: *\nAllow: /\n\nSitemap: {site['base_url']}/sitemap.xml\n",
    )

    # 7. RSS feed.xml
    rss_items = "\n".join(
        f"""    <item>
      <title>{esc(a['title'])}</title>
      <link>{esc(site['base_url'] + a['url_path'])}</link>
      <guid>{esc(site['base_url'] + a['url_path'])}</guid>
      <description>{esc(a['description'])}</description>
      <pubDate>{datetime.strptime(a['date'], '%Y-%m-%d').strftime('%a, %d %b %Y 09:00:00 +0100')}</pubDate>
    </item>"""
        for a in articles
    )
    write_text(
        DIST_DIR / "feed.xml",
        f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>{esc(site['site_name'])}</title>
    <link>{esc(site['base_url'])}/</link>
    <description>{esc(site['description'])}</description>
    <language>it-it</language>
    <copyright>© 2027 Pi.Gi Service</copyright>
    <lastBuildDate>{datetime.strptime('2027-01-02', '%Y-%m-%d').strftime('%a, %d %b %Y 09:00:00 +0100')}</lastBuildDate>
{rss_items}
  </channel>
</rss>
""",
    )

    # 7b. Base path for project sub-paths (GitHub Pages)
    prefix = apply_base_path(DIST_DIR, site["base_url"])
    if prefix:
        print(f"Base path applicato ai link interni: {prefix}/  (base_url {site['base_url']})")

    # 8. Compliance audit
    issues = audit_dist(DIST_DIR)
    print(f"Build completata: {len(articles)} articoli, {len(site['niches'])} nicchie, {len(urls_xml)} URL in sitemap.xml")
    if issues:
        print("PROBLEMI RILEVATI:")
        for iss in issues:
            print(" -", iss)
        raise SystemExit(1)

if __name__ == "__main__":
    main()
