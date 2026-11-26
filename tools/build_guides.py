"""Build the MBM Free Resources from the approved guide Markdown.

Usage (from the Landing_Page folder):
    python tools/build_guides.py

Source: ../Resources_Guides/For_Code/*.en.md and *.es.md (one pair per guide),
        PDFs named in each file's `pdf:` field, found in ../Resources_Guides/.

For every slug that has BOTH languages with status "approved", this:
  - copies the two .md files into resources/ (verbatim),
  - copies the two PDFs into assets/pdf/,
  - writes the reading view resources/<slug>/index.html,
  - regenerates resources/guides.js, which drives the cards on the home page.
Anything not approved, or missing a language, is skipped and reported.

Card order: an optional `order:` number in the metadata (lower first); without it,
higher guide numbers come first (Guide 8, then Guide 5). Standard library only.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent            # Landing_Page
GUIDES_SRC = ROOT.parent / "Resources_Guides"             # MBM/Resources_Guides
MD_DIR = GUIDES_SRC / "For_Code"
OUT = ROOT / "resources"
PDF_OUT = ROOT / "assets" / "pdf"

SLOGANS = {"Fuel For Financial Freedom.", "Cataliza tu libertad financiera."}
ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI"}
UI = {
    "en": {"back": "Back to resources", "pdf": "Download PDF", "volume": "Volume",
           "lang": "Language", "home": "Maximum Business Management home"},
    "es": {"back": "Volver a recursos", "pdf": "Descargar PDF", "volume": "Volumen",
           "lang": "Idioma", "home": "Inicio de Maximum Business Management"},
}


def parse(path):
    text = path.read_text(encoding="utf-8-sig")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if not m:
        sys.exit(f"{path.name}: missing metadata header")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        try:
            v = json.loads(v)          # values are JSON-quoted strings or numbers
        except ValueError:
            pass
        meta[k.strip()] = v
    return meta, m.group(2).strip()


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", s)
    return s


def body_html(md, disclaimer):
    out = []
    for block in re.split(r"\n\s*\n", md.strip()):
        block = " ".join(l.strip() for l in block.splitlines())
        if block == disclaimer:
            continue  # rendered once, as the quiet final line
        if block.startswith("## "):
            out.append(f"<h2>{inline(block[3:])}</h2>")
        elif block in SLOGANS:
            out.append(f'<p class="slogan">{inline(block)}</p>')
        else:
            out.append(f"<p>{inline(block)}</p>")
    return "\n        ".join(out)


def volume_label(lang, meta):
    vol = meta.get("volume")
    return f'{UI[lang]["volume"]} {ROMAN.get(vol, vol)}: {meta.get("volumeTitle", "")}'


def article(lang, meta, md, pdf_name):
    ui = UI[lang]
    hidden = "" if lang == "en" else " hidden"
    title = inline(meta["title"])
    pdf = (f'<a class="pdf" href="../../assets/pdf/{pdf_name}" download '
           f'aria-label="{ui["pdf"]}: {html.escape(meta["title"])}">{ui["pdf"]}</a>') if pdf_name else ""
    return f"""<article class="guide" lang="{lang}" data-lang-block="{lang}"{hidden}>
      <a class="backlink" href="../../index.html#resources">&larr; {ui["back"]}</a>
      <p class="eyebrow">{html.escape(volume_label(lang, meta))}</p>
      <h1>{title}</h1>
      <p class="summary">{inline(meta["summary"])}</p>
      <div class="meta-row"><hr class="rule">{pdf}</div>
      <div class="body">
        {body_html(md, meta["disclaimer"])}
      </div>
      <p class="disclaimer">{html.escape(meta["disclaimer"])}</p>
      <a class="backlink end" href="../../index.html#resources">&larr; {ui["back"]}</a>
    </article>"""


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title_en} | Maximum Business Management</title>
<meta name="description" content="{summary_en}">
<link rel="icon" type="image/svg+xml" href="../../assets/logo/mbm-logo-emerald.svg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500;600&family=Inter:wght@400;500&display=swap" rel="stylesheet">
<style>
  :root{{--bg:#0A0A0A;--line:#1E1E1E;--emerald:#2E9E62;--gold:#C9A24B;--silver:#B8BCC2;--text:#D4D7DB;--muted:#8A8F95;
    --serif:'Cormorant Garamond',Georgia,serif;--sans:Inter,system-ui,-apple-system,Segoe UI,sans-serif}}
  *,*::before,*::after{{box-sizing:border-box}}
  body{{margin:0;background:var(--bg);color:var(--text);font-family:var(--sans);font-size:17px;line-height:1.75;-webkit-font-smoothing:antialiased}}
  a{{color:var(--emerald)}} a:hover{{color:var(--gold)}}
  :focus-visible{{outline:2px solid var(--gold);outline-offset:3px;border-radius:2px}}
  .wrap{{max-width:1080px;margin:0 auto;padding:0 16px}}
  @media (min-width:768px){{.wrap{{padding:0 32px}}}}
  header{{border-bottom:1px solid var(--line)}}
  .bar{{display:flex;align-items:center;justify-content:space-between;gap:16px;padding-top:18px;padding-bottom:18px}}
  .home img{{height:30px;width:auto;display:block}}
  .lang{{display:flex;align-items:center;gap:2px;font-size:.8rem;letter-spacing:.1em}}
  .lang button{{background:none;border:0;color:var(--muted);font:inherit;letter-spacing:inherit;padding:6px 8px;cursor:pointer}}
  .lang button[aria-pressed="true"]{{color:var(--emerald)}} .lang button:hover{{color:var(--gold)}}
  .lang .sep{{color:var(--line)}}
  .guide{{max-width:36em;margin:0 auto;padding:48px 0 96px}}  /* about 65-70 characters per line */
  .guide[hidden]{{display:none}}
  .backlink{{display:inline-block;font-size:.75rem;letter-spacing:.16em;text-transform:uppercase;text-decoration:none;color:var(--silver);margin-bottom:40px}}
  .backlink:hover{{color:var(--gold)}}
  .backlink.end{{margin:40px 0 0}}
  .eyebrow{{font-size:.72rem;letter-spacing:.22em;text-transform:uppercase;color:var(--gold);margin:0 0 16px}}
  h1,h2{{font-family:var(--serif);font-weight:500;color:var(--emerald);margin:0}}
  h1{{font-size:clamp(2.1rem,6vw,3.2rem);line-height:1.12}}
  .summary{{font-family:var(--serif);font-style:italic;font-size:1.3rem;line-height:1.5;color:var(--silver);margin:20px 0 0}}
  .meta-row{{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;margin:28px 0 40px}}
  .rule{{width:64px;height:1px;background:var(--gold);border:0;margin:0}}
  .pdf{{font-size:.75rem;letter-spacing:.16em;text-transform:uppercase;text-decoration:none;color:var(--emerald);border:1px solid var(--emerald);padding:12px 18px}}
  .pdf:hover{{background:var(--emerald);color:#0A0A0A}}
  .body h2{{font-size:1.75rem;line-height:1.25;margin:44px 0 12px}}
  .body p{{margin:0 0 18px}}
  .body .slogan{{font-family:var(--serif);font-style:italic;font-size:1.6rem;color:var(--emerald);text-align:center;margin:48px 0 8px}}
  .disclaimer{{font-size:.8rem;color:var(--muted);text-align:center;border-top:1px solid var(--line);padding-top:20px;margin-top:32px}}
  footer{{border-top:1px solid var(--line);padding:32px 0 48px;font-size:.82rem;color:var(--muted)}}
  @media (prefers-reduced-motion:reduce){{*,*::before,*::after{{animation:none!important;transition:none!important}}}}
</style>
</head>
<body>
<header>
  <div class="wrap bar">
    <a class="home" href="../../index.html" aria-label="{home_en}" data-ui-attr="aria-label:home"><img src="../../assets/logo/mbm-logo-emerald.svg" alt=""></a>
    <div class="lang" role="group" aria-label="Language" data-ui-attr="aria-label:lang">
      <button type="button" data-lang="en" aria-pressed="true" lang="en">EN</button>
      <span class="sep" aria-hidden="true">|</span>
      <button type="button" data-lang="es" aria-pressed="false" lang="es">ES</button>
    </div>
  </div>
</header>
<main class="wrap">
    {article_en}
    {article_es}
</main>
<footer><div class="wrap">&copy; 2026 Maximum Business Management</div></footer>
<script>
const UI = {ui_json};
const TITLES = {titles_json};
function applyLang(lang) {{
  document.documentElement.lang = lang;
  document.title = TITLES[lang] + " | Maximum Business Management";
  document.querySelectorAll("[data-lang-block]").forEach(a => {{ a.hidden = a.dataset.langBlock !== lang; }});
  document.querySelectorAll("[data-ui-attr]").forEach(el => {{
    const [attr, key] = el.dataset.uiAttr.split(":");
    el.setAttribute(attr, UI[lang][key]);
  }});
  document.querySelectorAll(".lang button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
  try {{ localStorage.setItem("mbm-lang", lang); }} catch (e) {{}}
}}
document.querySelectorAll(".lang button").forEach(b => b.addEventListener("click", () => applyLang(b.dataset.lang)));
let saved = null;
try {{ saved = localStorage.getItem("mbm-lang"); }} catch (e) {{}}
applyLang(saved === "es" ? "es" : "en");
</script>
</body>
</html>
"""


def main():
    if not MD_DIR.is_dir():
        sys.exit(f"Not found: {MD_DIR}")
    pairs = {}
    for p in sorted(MD_DIR.glob("*.md")):
        m = re.match(r"^(.*)\.(en|es)\.md$", p.name)
        if m:
            meta, body = parse(p)
            pairs.setdefault(meta.get("slug") or m.group(1), {})[m.group(2)] = (meta, body, p)

    OUT.mkdir(exist_ok=True)
    PDF_OUT.mkdir(parents=True, exist_ok=True)
    listing, built, skipped = [], [], []
    for slug, langs in pairs.items():
        if set(langs) != {"en", "es"}:
            skipped.append(f"{slug} (needs both .en.md and .es.md)")
            continue
        if any(langs[l][0].get("status") != "approved" for l in langs):
            skipped.append(f"{slug} (not approved)")
            continue
        en_meta = langs["en"][0]
        entry = {"slug": slug, "guide": en_meta.get("guide"), "volume": en_meta.get("volume"),
                 "order": en_meta.get("order"), "url": f"resources/{slug}/"}
        articles = {}
        for lang, (meta, body, src_md) in langs.items():
            shutil.copy2(src_md, OUT / src_md.name)
            pdf_name = None
            if meta.get("pdf"):
                src = GUIDES_SRC / meta["pdf"]
                if src.exists():
                    shutil.copy2(src, PDF_OUT / src.name)
                    pdf_name = src.name
                else:
                    print(f"  warning: PDF not found, button omitted: {src}")
            articles[lang] = article(lang, meta, body, pdf_name)
            entry[lang] = {"title": meta["title"], "summary": meta["summary"],
                           "label": volume_label(lang, meta),
                           "pdf": f"assets/pdf/{pdf_name}" if pdf_name else None}
        page = PAGE.format(
            title_en=html.escape(en_meta["title"]),
            summary_en=html.escape(en_meta["summary"]),
            home_en=UI["en"]["home"],
            article_en=articles["en"], article_es=articles["es"],
            ui_json=json.dumps(UI, ensure_ascii=False),
            titles_json=json.dumps({l: langs[l][0]["title"] for l in langs}, ensure_ascii=False),
        )
        (OUT / slug).mkdir(exist_ok=True)
        (OUT / slug / "index.html").write_text(page, encoding="utf-8")
        listing.append(entry)
        built.append(slug)

    listing.sort(key=lambda e: (e["order"] if isinstance(e.get("order"), (int, float)) else float("inf"),
                                -(e.get("guide") or 0)))
    (OUT / "guides.js").write_text(
        "/* Generated by tools/build_guides.py. Do not edit by hand. */\n"
        "window.MBM_GUIDES = " + json.dumps(listing, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8")
    print("Built:", ", ".join(built) or "none")
    if skipped:
        print("Skipped:", "; ".join(skipped))


if __name__ == "__main__":
    main()
