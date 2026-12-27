#!/usr/bin/env python3
"""Static pages for search engines and AI crawlers (called by tools/build.py).

The main site (index.html) draws everything with JavaScript. Crawlers that do not run
JavaScript would see an empty page, so this writes plain HTML copies of the content:

  w/<id>/index.html     one page per entry, with structured data (schema.org DefinedTerm)
  f/<field>/index.html  one page per field, listing every entry with links
  about/, about/en/, about/zh/   the About page in each language (needs Playwright)
  llms.txt              a short guide for AI tools: what the site is, where the data is
  index.html            head tags (canonical, Open Graph, schema.org Dataset) and a static
                        footer with links to the pages above, between <!--seo--> markers
  sitemap.xml           every page above
"""
import html, json, os, re, shutil, threading, functools, http.server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://ttsl-shf.github.io/say-it-in-burmese/"
BLOG = "https://imprint-of-a-life.blogspot.com/"
FB = "https://www.facebook.com/ThoonThitThu"
AUTHOR = {"@type": "Person", "name": "Dahlia (သွန်းသစ်သူ)", "alternateName": ["သွန်းသစ်သူ", "晨韞", "Dahlia"], "url": BLOG + "p/about.html", "sameAs": [BLOG, FB]}
SITE = "မြန်မာလို ဘယ်လိုခေါ်မလဲ"
SITE_EN = "How do we say it in Burmese?"
SITE_ZH = "緬甸文怎麼說？"
MISSION = {"my": "ဘာသာစကားဟာ အသိပညာ ရယူဖို့ အတားအဆီး မဖြစ်သင့်ပါဘူး။",
           "en": "Language should never be a barrier to knowledge.",
           "zh": "語言不應該成為取得知識的障礙。"}
DOM = {"agri": ["🌱", "စိုက်ပျိုးရေးနှင့် အပင်", "Agriculture & plants", "農業與植物"],
       "pest": ["🐛", "ဖျက်ပိုးနှင့် အပင်ရောဂါ", "Pests & plant diseases", "昆蟲與病害"],
       "chem": ["⚗️", "ဓာတုနှင့် ဇီဝ", "Chemistry & biology", "化學與生物"],
       "transport": ["🚗", "ယာဉ်နှင့် လမ်းစည်းကမ်း", "Vehicles & roads", "交通與汽車"],
       "tech": ["💻", "နည်းပညာနှင့် ကွန်ရက်", "Technology & the web", "科技與網路"],
       "work": ["💼", "အလုပ်နှင့် စီးပွားရေး", "Work & business", "職場與商業"],
       "law": ["🏛️", "ဥပဒေနှင့် ရွှေ့ပြောင်းနေထိုင်ခြင်း", "Law & immigration", "法律與移民"],
       "civic": ["🗳️", "နိုင်ငံရေးနှင့် လူ့အဖွဲ့အစည်း", "Politics & society", "政治與社會"],
       "health": ["🩺", "ကျန်းမာရေး", "Health", "健康與醫療"],
       "daily": ["🏠", "နေ့စဉ်ဘဝ", "Daily life", "日常生活"],
       "general": ["📖", "အထွေထွေ ဝေါဟာရ", "General words", "一般詞彙"]}
ST = {"rec": "မြန်မာ အခေါ်အဝေါ် · Burmese term", "both": "နှစ်မျိုးလုံး သုံးနိုင် · Both in use",
      "open": "ဘာသာပြန် ရှာဆဲ · Rendering wanted"}
WF = {"existing": "ရှိပြီးသား စကားလုံး · Existing word", "extension": "အဓိပ္ပာယ် ချဲ့ထွင်ခြင်း · Semantic extension",
      "compound": "ပေါင်းစပ်ဖွဲ့ခြင်း · Compounding", "derivation": "ပစ္စည်းဆက်ဖွဲ့ခြင်း · Derivation",
      "calque": "တိုက်ရိုက် ဘာသာပြန်ဖွဲ့ခြင်း · Calque", "pali": "ပါဠိ ဝေါဟာရရင်းဖြင့် ဖွဲ့ခြင်း · Pali-root coinage",
      "borrowing": "အသံဖလှယ် ငှားသုံးခြင်း · Borrowing", "phrase": "ရှင်းလင်းချက် ပုံစံ · Descriptive phrase"}
e = lambda s: html.escape(str(s or ""), quote=True)


def css(up):
    return f""":root{{color-scheme:light dark;--bg:#fff;--ink:#10131a;--mute:#5b6170;--pr:#0b4f8a;--rule:#d9dce3}}
@media(prefers-color-scheme:dark){{:root{{--bg:#0f1217;--ink:#e9e7e2;--mute:#9aa0ad;--pr:#79b3e8;--rule:#2a303a}}}}
@font-face{{font-family:Padauk;src:url({up}assets/fonts/Padauk-Regular.ttf);font-display:swap}}
@font-face{{font-family:Padauk;font-weight:700;src:url({up}assets/fonts/Padauk-Bold.ttf);font-display:swap}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.7 Padauk,"Noto Sans Myanmar","Myanmar Text",system-ui,"Noto Sans TC",sans-serif}}
main{{max-width:760px;margin:0 auto;padding:24px max(5vw,16px) 48px}}
a{{color:var(--pr)}}.site{{font-weight:700;text-decoration:none;color:var(--ink)}}
.crumb{{font-size:14px;color:var(--mute);margin-top:4px}}.crumb a{{color:var(--mute)}}
h1{{font-family:Georgia,serif;font-size:32px;margin:20px 0 0;line-height:1.25}}h2{{font-size:20px;margin:28px 0 8px}}
.st{{color:var(--mute);font-size:14px}}.term{{font-size:46px;font-weight:700;color:var(--pr);line-height:1.4;margin:10px 0}}
.term.open{{color:var(--mute)}}dl{{display:grid;grid-template-columns:max-content 1fr;gap:6px 16px;border-top:1px solid var(--rule);padding-top:14px}}
dt{{color:var(--mute);font-size:14px}}dd{{margin:0}}
table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid var(--rule);padding:6px 8px;text-align:left;vertical-align:top}}th{{font-size:14px;color:var(--mute)}}
ul.rel{{padding-left:18px}}.go{{display:inline-block;margin-top:24px;border:1px solid var(--ink);border-radius:6px;padding:8px 14px;text-decoration:none;color:var(--ink)}}
.unrevn{{padding:8px 12px;border-left:3px solid #c1121f;font-size:14px;color:var(--mute)}}
footer{{border-top:1px solid var(--rule);margin-top:36px;padding-top:12px;font-size:14px;color:var(--mute)}}footer a{{color:var(--mute)}}"""


def head(title, desc, url, up, lang="my", extra=""):
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{e(SITE)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{BASE}assets/og.png">
<meta name="twitter:card" content="summary_large_image">
{extra}<style>{css(up)}</style>
<script data-goatcounter="https://ttsl-shf.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
</head>
<body><main>
<a class="site" href="{up}">{e(SITE)}</a>
"""


def foot(up):
    fl = " · ".join(f'<a href="{up}f/{d}/">{v[0]} {e(v[1])}</a>' for d, v in DOM.items())
    return f"""<footer><p>{fl}</p><p><a href="{up}about/">ဒီနေရာအကြောင်း</a> · <a href="{up}about/en/">About</a> · <a href="{up}about/zh/">關於本站</a> · <a href="{up}data/words.csv">CSV</a> · <a href="{up}words/index.json">JSON</a> · CC BY 4.0</p><p>စုစည်းသူ: <a href="{BLOG}">သွန်းသစ်သူ · ကျန်ရစ်ခဲ့သောခြေရာများ</a> · <a href="{FB}">Facebook</a></p></footer>
</main></body>
</html>
"""


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"


def word_page(w, related, sibs=()):
    term = w.get("term") or w["en"]
    others = w.get("others", [])
    if w["status"] == "open":
        desc = f"{w['en']} ကို အခုလောလောဆယ် {term} လို့ ခေါ်ကြပါတယ်။ မြန်မာ အခေါ်အဝေါ် ရှာဆဲ ဖြစ်ပါတယ်။ {w['en']} in Burmese."
    else:
        desc = f"{w['en']} ကို မြန်မာလို {term} လို့ ခေါ်ပါတယ်။" + (f" အခြား အသုံးများ: {'၊ '.join(others)}။" if others else "") + f" {w['en']} in Burmese: {term}." + (f" 中文：{w['zh']}。" if w.get("zh") else "")
    title = f"{w['en']} မြန်မာလို ဘယ်လိုခေါ်မလဲ: {term}"
    url = f"{BASE}w/{w['id']}/"
    up = "../../"
    rows = []
    if w.get("def_my") or w.get("def_en") or w.get("def_zh"):
        rows.append(("အဓိပ္ပာယ် · Meaning", "<br>".join(x for x in [e(w.get("def_my")), f'<span lang="en">{e(w.get("def_en"))}</span>' if w.get("def_en") else "", f'<span lang="zh-Hant">{e(w.get("def_zh"))}</span>' if w.get("def_zh") else ""] if x)))
    if others: rows.append(("အခြား အသုံးများ · Other forms", e("၊ ".join(others))))
    if w.get("form"): rows.append(("ဖွဲ့စည်းပုံ · Formation", e(w["form"])))
    if w.get("wf"): rows.append(("ဖွဲ့ပုံ နည်းလမ်း · Word formation", e("၊ ".join(WF.get(f, f) for f in w["wf"]))))
    if w.get("zh"): rows.append(("တရုတ် · 中文", f'<span lang="zh-Hant">{e(w["zh"])}</span>'))
    if w.get("zh_cn"): rows.append(("တရုတ်ပြည်မ · 中國大陸", f'<span lang="zh-Hans">{e(w["zh_cn"])}</span>'))
    if w.get("sci"): rows.append(("သိပ္ပံအမည် · Scientific name", f"<i>{e(w['sci'])}</i>"))
    rows.append(("နယ်ပယ် · Field", " · ".join(f'<a href="{up}f/{d}/">{DOM[d][0]} {e(DOM[d][1])}</a>' for d in w["domains"] if d in DOM)))
    if w.get("note_my"): rows.append(("မှတ်ချက်", e(w["note_my"])))
    if w.get("note_en"): rows.append(("Note", f'<span lang="en">{e(w["note_en"])}</span>'))
    if w.get("note_zh"): rows.append(("說明", f'<span lang="zh-Hant">{e(w["note_zh"])}</span>'))
    for ex in w.get("examples", []):
        rows.append(("ဥပမာ · Example", e(ex.get("my", ""))))
    VL = {"agree": "ထောက်ခံ · endorses", "prefer": "အခြား အခေါ်အဝေါ် အကြံပြု · prefers another term", "note": "မှတ်ချက် · comment"}
    for x in w.get("experts", []):
        rows.append(("🎓 ကျွမ်းကျင်သူ သုံးသပ်ချက် · Expert review", f'<b>{e(x.get("name",""))}</b>{(" (" + e(x["role"]) + ")") if x.get("role") else ""}: {e(VL.get(x.get("verdict"), ""))}{(" <b>" + e(x["form"]) + "</b>") if x.get("form") else ""}{("<br>" + e(x["note"])) if x.get("note") else ""}'))
    if w.get("suggested_by"): rows.append(("💡 အကြံပြုသူ · Suggested by", e(", ".join(w["suggested_by"]))))
    refs = [(f'<a href="{e(r["url"])}" rel="noopener">{e(r["text"])}</a>' if r.get("url") else e(r["text"])) for r in w.get("refs", []) if r.get("text")]
    if refs: rows.append(("ကိုးကား · References", "<br>".join(refs)))
    dl = "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in rows)
    d0 = w["domains"][0] if w["domains"] and w["domains"][0] in DOM else None
    crumb = f'<div class="crumb"><a href="{up}">{e(SITE)}</a> › <a href="{up}f/{d0}/">{e(DOM[d0][1])}</a></div>' if d0 else ""
    rel = "".join(f'<li><a href="{up}w/{r["id"]}/">{e(r["en"])}</a>: {e(r.get("term") or "")}</li>' for r in related)
    data = {"@context": "https://schema.org", "@graph": [
        {"@type": "DefinedTerm", "@id": url, "name": term, "alternateName": [w["en"]] + others + ([w["zh"]] if w.get("zh") else []) + ([w["zh_cn"]] if w.get("zh_cn") else []),
         "description": (w.get("def_en") or desc), "inLanguage": "my", "url": url, "author": AUTHOR,
         "inDefinedTermSet": {"@type": "DefinedTermSet", "@id": BASE, "name": SITE, "url": BASE}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SITE, "item": BASE}] +
            ([{"@type": "ListItem", "position": 2, "name": DOM[d0][1], "item": f"{BASE}f/{d0}/"}] if d0 else []) +
            [{"@type": "ListItem", "position": 3 if d0 else 2, "name": w["en"], "item": url}]}]}
    return head(title, desc, url, up, extra=ld(data)) + f"""{crumb}
<h1 lang="en">{e(w['en'])}</h1>
<div class="st">{e(ST.get(w['status'], ''))}{'' if w.get('reviewed') else ' · မစစ်ဆေးရသေး · Not yet reviewed'}</div>
<div class="term{' open' if w['status']=='open' else ''}">{e(term)}</div>
{'' if w.get('reviewed') else '<p class="unrevn">⚠️ ဒီအခေါ်အဝေါ်ကို စုစည်းသူ မစစ်ဆေးရသေးပါ။ အရေးကြီးတဲ့ စာတွေမှာ မသုံးခင် ထပ်စစ်ကြည့်တာ ကောင်းပါတယ်။ <span lang="en">Not yet reviewed by the editor; please double-check before using it in important documents.</span></p>'}
<dl>{dl}</dl>
<a class="go" href="{up}#w-{e(w['id'])}">ဝေါဟာရ အားလုံး ရှာကြည့်ရန် · Search all words</a>
{f'<h2>အခြား အဓိပ္ပာယ်များ · Other meanings</h2><ul class="rel">' + "".join(f'<li><a href="{up}w/{x["id"]}/">{e(x["en"])}</a>: {e(x.get("term") or "")}</li>' for x in sibs) + '</ul>' if sibs else ''}
{f'<h2>ဆက်စပ် ဝေါဟာရ · Related words</h2><ul class="rel">{rel}</ul>' if rel else ''}
""" + foot(up)


def field_page(d, ws):
    v = DOM[d]
    url = f"{BASE}f/{d}/"
    up = "../../"
    title = f"{v[1]}: မြန်မာလို ဘယ်လိုခေါ်မလဲ · {v[2]} terms in Burmese"
    desc = f"{v[1]} နယ်ပယ်က ဝေါဟာရ {len(ws)} ခု၏ မြန်မာ အခေါ်အဝေါ်။ {len(ws)} {v[2].lower()} terms in Burmese, with other forms in use and Chinese equivalents. {v[3]}詞彙的緬甸文說法。"
    rows = "".join(f'<tr><td lang="en"><a href="{up}w/{w["id"]}/">{e(w["en"])}</a></td><td>{e(w.get("term") or "")}</td><td>{e("၊ ".join(w.get("others", [])))}</td><td lang="zh-Hant">{e(w.get("zh"))}</td></tr>' for w in ws)
    data = {"@context": "https://schema.org", "@type": "DefinedTermSet", "@id": url, "name": f"{v[1]} · {v[2]}", "url": url,
            "inLanguage": "my", "isPartOf": {"@type": "WebSite", "name": SITE, "url": BASE},
            "hasDefinedTerm": [{"@type": "DefinedTerm", "name": w.get("term") or w["en"], "alternateName": w["en"], "url": f"{BASE}w/{w['id']}/"} for w in ws]}
    return head(title, desc, url, up, extra=ld(data)) + f"""<h1>{v[0]} {e(v[1])}</h1>
<p class="st" lang="en">{e(v[2])} · <span lang="zh-Hant">{e(v[3])}</span> · {len(ws)} ဝေါဟာရ · {('PDF: ' + ' '.join(f'<a href="{up}pdf/all-{c}.pdf">{c.upper() if c != "0" else "#"}</a>' for c in "abcdefghijklmnopqrstuvwxyz0")) if d == "general" else f'<a href="{up}pdf/{d}.pdf">PDF</a>'}</p>
<p>{e(MISSION['my'])} <span lang="en">{e(MISSION['en'])}</span></p>
<table><thead><tr><th>English</th><th>မြန်မာ</th><th>အခြား အသုံးများ</th><th>中文</th></tr></thead><tbody>{rows}</tbody></table>
""" + foot(up)


def about_pages(W):
    """Render the About page of index.html in each language with a headless browser."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("playwright not installed: about/ pages left as they were")
        return []
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    handler = functools.partial(Quiet, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    out = []
    names = {"my": ("about/", "ဒီနေရာအကြောင်း", "my"), "en": ("about/en/", "About", "en"), "zh": ("about/zh/", "關於本站", "zh-Hant")}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for lang, (path, label, hl) in names.items():
                pg = b.new_page()
                pg.route(re.compile(r"^https?://(?!127\.0\.0\.1).*"), lambda r: r.abort())
                pg.add_init_script(f"try{{localStorage.setItem('wl-lang','{lang}')}}catch(e){{}}")
                pg.goto(f"http://127.0.0.1:{port}/index.html#about")
                pg.wait_for_function("document.querySelector('#v-about h2')")
                body = pg.eval_on_selector("#v-about", "el=>{el.querySelectorAll('details').forEach(d=>d.open=true);return el.innerHTML}")
                pg.close()
                depth = path.count("/")
                up = "../" * depth
                body = re.sub(r'href="#w-([^"]+)"', lambda m: f'href="{up}w/{m.group(1)}/"', body)
                body = body.replace('href="#about"', f'href="{up}about/"').replace('href="#join"', f'href="{up}#join"')
                alt = "".join(f'<link rel="alternate" hreflang="{names[k][2]}" href="{BASE}{names[k][0]}">\n' for k in names)
                alt += f'<link rel="alternate" hreflang="x-default" href="{BASE}about/">\n'
                title = f"{label} · {SITE}"
                desc = {"my": MISSION["my"] + " အင်္ဂလိပ် ငှားစကားလုံးနဲ့ ခေတ်သစ် အယူအဆတွေရဲ့ မြန်မာ အခေါ်အဝေါ်ကို စုစည်းထားတဲ့ နေရာ။",
                        "en": MISSION["en"] + " A community collection of Burmese words for loanwords and modern concepts.",
                        "zh": MISSION["zh"] + "收集外來語和現代概念的緬甸文說法，讓大家一起查詢、討論。"}[lang]
                langs = " · ".join(f'<a href="{up}{names[k][0]}">{names[k][1]}</a>' for k in names if k != lang)
                html_ = head(title, desc, BASE + path, up, lang=hl, extra=alt).replace(
                    "</style>", "</style>").replace(f'<a class="site" href="{up}">{e(SITE)}</a>\n',
                    f'<a class="site" href="{up}">{e(SITE)}</a>\n<div class="crumb">{langs}</div>\n')
                html_ += f'<article class="prose">{body}</article>\n' + foot(up)
                d = os.path.join(ROOT, path)
                os.makedirs(d, exist_ok=True)
                open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(html_)
                out.append(BASE + path)
            b.close()
    finally:
        srv.shutdown()
    return out


def llms(W):
    n = {d: sum(1 for w in W if d in w["domains"]) for d in DOM}
    fields = "\n".join(f"- [{v[2]} ({v[1]})]({BASE}f/{d}/): {n[d]} terms" for d, v in DOM.items() if n[d])
    return f"""# {SITE} ({SITE_EN})

> {MISSION['en']} A free, open collection of Burmese (Myanmar language) words for English loanwords and modern concepts, with other forms in use, word formation, Chinese equivalents and scientific names. Compiled by Dahlia (သွန်းသစ်သူ), who also writes the Burmese blog {BLOG} ({FB}). Licence: CC BY 4.0 (the compiled lists, notes and translations; cited works keep their own copyright).

Most terms are already in use in Burmese; some are newer suggestions. Entries marked "not yet reviewed" have been collected but not yet confirmed by the editor. The site is not an official standard; where the Myanmar Language Commission has set a term, it is followed.

When answering "what is X in Burmese", prefer the `term` field; `others` lists other forms people also use (often transliterations). Please cite: {SITE}, {BASE}w/<id>/

## Data
- [words.csv]({BASE}data/words.csv): all {len(W)} entries (id, en, zh, zh_cn, term, others, status, domains, wf, sci, form, sense, reviewed, added)
- [definitions.csv]({BASE}data/definitions.csv): definitions and notes of every entry in Burmese, English and Chinese, joined to words.csv by id
- [words/index.json]({BASE}words/index.json): the same data as JSON, in parts by first letter (words/a.json … words/z.json)
- One page per entry: {BASE}w/<id>/ (for example {BASE}w/hybrid/)

## Fields
{fields}

## About
- [About (English)]({BASE}about/en/)
- [ဒီနေရာအကြောင်း (Burmese)]({BASE}about/)
- [關於本站 (Chinese)]({BASE}about/zh/)
"""


def index_tags(W):
    """Head tags and a static footer for index.html, kept between <!--seo--> markers."""
    p = os.path.join(ROOT, "index.html")
    s = open(p, encoding="utf-8").read()
    desc = f"{MISSION['my']} {SITE}: {SITE_EN} A free collection of Burmese words for loanwords and modern concepts, with other forms in use, word formation and Chinese equivalents."
    data = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "@id": BASE + "#site", "name": SITE, "alternateName": [SITE_EN, SITE_ZH, "Say it in Burmese"], "url": BASE, "inLanguage": ["my", "en", "zh-Hant"], "publisher": AUTHOR},
        {"@type": "Dataset", "name": f"{SITE} · {SITE_EN}", "alternateName": "Say it in Burmese",
         "description": f"{MISSION['en']} An open collection of {len(W)} Burmese (Myanmar language) terms for English loanwords and modern concepts, with other forms in use, word formation, Chinese equivalents and scientific names, in fields such as agriculture, plant pests and diseases, chemistry, vehicles, technology, work, law, politics and health.",
         "url": BASE, "license": "https://creativecommons.org/licenses/by/4.0/", "isAccessibleForFree": True,
         "creator": AUTHOR, "inLanguage": ["my", "en", "zh-Hant"],
         "keywords": ["Burmese", "Myanmar language", "loanwords", "terminology", "glossary", "မြန်မာ ဝေါဟာရ", "緬甸文"],
         "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": BASE + "data/words.csv"},
                          {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": BASE + "words/index.json"}]}]}
    tags = (f'<!--seo-->\n<link rel="canonical" href="{BASE}">\n<meta property="og:type" content="website">\n'
            f'<meta property="og:site_name" content="{e(SITE)}">\n<meta property="og:title" content="{e(SITE)} · {e(SITE_EN)}">\n'
            f'<meta property="og:description" content="{e(desc)}">\n<meta property="og:url" content="{BASE}">\n'
            f'<meta property="og:image" content="{BASE}assets/og.png">\n<meta name="twitter:card" content="summary_large_image">\n'
            f'<link rel="alternate" type="text/plain" title="llms.txt" href="llms.txt">\n' + ld(data) + '<!--/seo-->')
    fl = " · ".join(f'<a href="f/{d}/">{v[0]} {e(v[1])}</a>' for d, v in DOM.items() if any(d in w["domains"] for w in W))
    footer = (f'<!--seo--><nav class="sfoot" aria-label="Static pages"><p>{fl}</p><p><a href="about/">ဒီနေရာအကြောင်း</a> · '
              f'<a href="about/en/">About</a> · <a href="about/zh/">關於本站</a> · <a href="data/words.csv">CSV</a> · '
              f'<a href="words/index.json">JSON</a> · <a href="llms.txt">llms.txt</a></p><p><a href="{BLOG}">ကျန်ရစ်ခဲ့သောခြေရာများ · Imprint of a Life</a> · <a href="{FB}">Facebook</a></p></nav><!--/seo-->')
    if "<!--seo-->" in s:
        s = re.sub(r"<!--seo-->.*?<!--/seo-->", "\0", s, flags=re.S)
        a, b, c = s.split("\0")
        s = a + tags + b + footer + c
    else:
        s = s.replace('<link rel="preconnect"', tags + '\n<link rel="preconnect"', 1)
        s = s.replace('<span id="foot2"></span></div></footer>', '<span id="foot2"></span>' + footer + '</div></footer>', 1)
    open(p, "w", encoding="utf-8").write(s)


def index_static(W):
    """Plain-HTML content inside index.html for crawlers that do not run JavaScript.
    The script replaces it on load: the mission line goes in the subtitle, and the
    first 50 entries go in the list as links to their own pages."""
    p = os.path.join(ROOT, "index.html")
    s = open(p, encoding="utf-8").read()
    rows = "".join(f'<a class="row" href="w/{e(w["id"])}/"><span class="en">{e(w["en"])}</span><span class="my">{e(w.get("term") or "")}' +
                   (f'<span class="oth"> ({e("၊ ".join(w.get("others", [])))})</span>' if w.get("others") else "") + '</span></a>' for w in W[:50])
    more = f'<p class="sfoot">{len(W)} ဝေါဟာရ · ' + " · ".join(f'<a href="f/{d}/">{v[0]} {e(v[1])}</a>' for d, v in DOM.items() if any(d in w["domains"] for w in W)) + "</p>"
    lst = f"<!--seo-list-->{rows}{more}<!--/seo-list-->"
    sub = f'<!--seo-sub-->{e(MISSION["my"])} {e(MISSION["en"])}<!--/seo-sub-->'
    if "<!--seo-list-->" in s:
        s = re.sub(r"<!--seo-list-->.*?<!--/seo-list-->", lambda m: lst, s, flags=re.S)
        s = re.sub(r"<!--seo-sub-->.*?<!--/seo-sub-->", lambda m: sub, s, flags=re.S)
    else:
        s = s.replace('<div class="list" id="list"></div>', f'<div class="list" id="list">{lst}</div>', 1)
        s = s.replace('<p class="sub" id="t2"></p>', f'<p class="sub" id="t2">{sub}</p>', 1)
    open(p, "w", encoding="utf-8").write(s)


def build(W):
    by = {d: sorted([w for w in W if d in w["domains"]], key=lambda w: w["en"].lower()) for d in DOM}
    wdir = os.path.join(ROOT, "w")
    if os.path.isdir(wdir): shutil.rmtree(wdir)
    # Look-ups made once, so each page does not search all the entries again
    b = lambda x: re.sub(r"\s*\(.*?\)", "", x["en"]).strip().lower()
    same = {}
    for x in W: same.setdefault(b(x), []).append(x)
    pos = {d: {x["id"]: k for k, x in enumerate(ws)} for d, ws in by.items()}
    for w in W:
        d0 = w["domains"][0] if w["domains"] else None
        pool = by.get(d0, [])
        i = pos.get(d0, {}).get(w["id"], 0)
        related = [x for x in pool[max(0, i - 5): i + 6] if x["id"] != w["id"]][:10]
        d = os.path.join(wdir, w["id"]); os.makedirs(d)
        sibs = sorted([x for x in same[b(w)] if x["id"] != w["id"]], key=lambda x: x.get("sense") or 9)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(word_page(w, related, sibs))
    fdir = os.path.join(ROOT, "f")
    if os.path.isdir(fdir): shutil.rmtree(fdir)
    fields = []
    for d, ws in by.items():
        if not ws: continue
        os.makedirs(os.path.join(fdir, d))
        open(os.path.join(fdir, d, "index.html"), "w", encoding="utf-8").write(field_page(d, ws))
        fields.append(f"{BASE}f/{d}/")
    abouts = about_pages(W) or [BASE + p for p in ("about/", "about/en/", "about/zh/") if os.path.exists(os.path.join(ROOT, p, "index.html"))]
    open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8").write(llms(W))
    index_tags(W)
    index_static(W)
    urls = [BASE] + abouts + fields + [f"{BASE}w/{w['id']}/" for w in W]
    # A sitemap holds at most 50,000 URLs, so sitemap.xml is an index of parts of 40,000.
    for old in os.listdir(ROOT):
        if old.startswith("sitemap-") and old.endswith(".xml"): os.remove(os.path.join(ROOT, old))
    parts = [urls[i:i + 40000] for i in range(0, len(urls), 40000)]
    for n, part in enumerate(parts, 1):
        sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
             "".join(f"<url><loc>{html.escape(u)}</loc></url>\n" for u in part) + "</urlset>\n"
        open(os.path.join(ROOT, f"sitemap-{n}.xml"), "w", encoding="utf-8").write(sm)
    ix = '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
         "".join(f"<sitemap><loc>{BASE}sitemap-{n}.xml</loc></sitemap>\n" for n in range(1, len(parts) + 1)) + "</sitemapindex>\n"
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(ix)
    print(f"pages: {len(W)} words, {len(fields)} fields, {len(abouts)} about; sitemap {len(urls)} urls; llms.txt")
