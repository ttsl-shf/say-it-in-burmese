#!/usr/bin/env python3
"""Check the data, then build everything that comes from words.json.

Run from the repository root:  python3 tools/build.py
  1. tools/check.py   checks words.json, sorts it, rebuilds data/words.csv
  2. w/<id>/index.html one small page per entry (Google and Facebook previews)
  3. sitemap.xml       list of all pages, for search engines
  4. zg.json          Zawgyi spellings of the Burmese, so Zawgyi typing finds entries
                      (needs: pip install --break-system-packages python-myanmar)
PDF word lists are separate: python3 tools/build_pdf.py
"""
import html, json, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://ttsl-shf.github.io/say-it-in-burmese/"
SITE = "မြန်မာလို ဘယ်လိုခေါ်မလဲ"
DOM = {"agri": "🌱 စိုက်ပျိုးရေးနှင့် အပင်", "pest": "🐛 ဖျက်ပိုးနှင့် အပင်ရောဂါ", "chem": "⚗️ ဓာတုနှင့် ဇီဝ",
       "transport": "🚗 ယာဉ်နှင့် လမ်းစည်းကမ်း", "tech": "💻 နည်းပညာနှင့် ကွန်ရက်", "work": "💼 အလုပ်နှင့် စီးပွားရေး",
       "law": "🏛️ ဥပဒေနှင့် ရွှေ့ပြောင်းနေထိုင်ခြင်း", "health": "🩺 ကျန်းမာရေး", "daily": "🏠 နေ့စဉ်ဘဝ"}
ST = {"rec": "မြန်မာ အခေါ်အဝေါ် · Burmese term", "both": "နှစ်မျိုးလုံး သုံးနိုင် · Both in use",
      "open": "ဘာသာပြန် ရှာဆဲ · Rendering wanted"}
e = lambda s: html.escape(str(s or ""), quote=True)

CSS = """:root{color-scheme:light dark;--bg:#fff;--ink:#10131a;--mute:#5b6170;--pr:#0b4f8a;--rule:#d9dce3}
@media(prefers-color-scheme:dark){:root{--bg:#0f1217;--ink:#e9e7e2;--mute:#9aa0ad;--pr:#79b3e8;--rule:#2a303a}}
@font-face{font-family:Padauk;src:url(../../assets/fonts/Padauk-Regular.ttf)}
@font-face{font-family:Padauk;font-weight:700;src:url(../../assets/fonts/Padauk-Bold.ttf)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.7 Padauk,"Noto Sans Myanmar","Myanmar Text",system-ui,"Noto Sans TC",sans-serif}
main{max-width:720px;margin:0 auto;padding:28px max(5vw,16px) 48px}
a{color:var(--pr)}.site{font-weight:700;text-decoration:none;color:var(--ink)}
h1{font-family:Georgia,serif;font-size:32px;margin:24px 0 0;line-height:1.2}
.st{color:var(--mute);font-size:14px}.term{font-size:46px;font-weight:700;color:var(--pr);line-height:1.4;margin:10px 0}
.term.open{color:var(--mute)}dl{display:grid;grid-template-columns:max-content 1fr;gap:6px 16px;border-top:1px solid var(--rule);padding-top:14px}
dt{color:var(--mute);font-size:14px}dd{margin:0}.go{display:inline-block;margin-top:24px;border:1px solid var(--ink);border-radius:6px;padding:8px 14px;text-decoration:none;color:var(--ink)}"""

def page(w):
    term = w.get("term") or w["en"]
    others = w.get("others", [])
    if w["status"] == "open":
        desc = f"{w['en']} ကို အခုလောလောဆယ် {term} လို့ ခေါ်ကြပါတယ်။ မြန်မာ အခေါ်အဝေါ် ရှာဆဲ ဖြစ်ပါတယ်။ {w['en']} in Burmese."
    else:
        desc = f"{w['en']} ကို မြန်မာလို {term} လို့ ခေါ်ပါတယ်။" + (f" အခြား အသုံးများ: {'၊ '.join(others)}။" if others else "") + f" {w['en']} in Burmese: {term}."
    title = f"{w['en']} မြန်မာလို ဘယ်လိုခေါ်မလဲ: {term}"
    url = f"{BASE}w/{w['id']}/"
    rows = []
    if others: rows.append(("အခြား အသုံးများ", "၊ ".join(others)))
    if w.get("form"): rows.append(("ဖွဲ့စည်းပုံ", w["form"]))
    if w.get("zh"): rows.append(("တရုတ်", w["zh"]))
    if w.get("sci"): rows.append(("သိပ္ပံအမည်", w["sci"]))
    rows.append(("နယ်ပယ်", " · ".join(DOM.get(d, d) for d in w["domains"])))
    if w.get("note_my"): rows.append(("မှတ်ချက်", w["note_my"]))
    for ex in w.get("examples", []):
        rows.append(("ဥပမာ", ex.get("my", "")))
    dl = "".join(f"<dt>{e(a)}</dt><dd>{e(b)}</dd>" for a, b in rows)
    return f"""<!doctype html>
<html lang="my">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{e(SITE)}">
<meta property="og:title" content="{e(w['en'])} → {e(term)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">
<style>{CSS}</style>
</head>
<body><main>
<a class="site" href="../../">{e(SITE)}</a>
<h1>{e(w['en'])}</h1>
<div class="st">{e(ST.get(w['status'], ''))}{'' if w.get('reviewed') else ' · မစစ်ဆေးရသေး'}</div>
<div class="term{' open' if w['status']=='open' else ''}">{e(term)}</div>
<dl>{dl}</dl>
<a class="go" href="../../#w-{e(w['id'])}">ဝေါဟာရ အားလုံး ရှာကြည့်ရန် · See all words</a>
</main></body>
</html>
"""

def main():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check.py")])
    if r.returncode: sys.exit(r.returncode)
    W = json.load(open(os.path.join(ROOT, "words.json"), encoding="utf-8"))
    wdir = os.path.join(ROOT, "w")
    if os.path.isdir(wdir): shutil.rmtree(wdir)
    for w in W:
        d = os.path.join(wdir, w["id"]); os.makedirs(d)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(w))
    urls = [BASE, BASE + "#about"] + [f"{BASE}w/{w['id']}/" for w in W]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
         "".join(f"<url><loc>{html.escape(u)}</loc></url>\n" for u in urls if "#" not in u) + "</urlset>\n"
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(sm)
    try:
        from myanmar import converter
        zg = {}
        for w in W:
            parts = [w.get("term", "")] + w.get("others", []) + [w.get("note_my", "")]
            s = " | ".join(converter.convert(p, "unicode", "zawgyi") for p in parts if p and any("က" <= c <= "႟" for c in p))
            if s: zg[w["id"]] = s
        json.dump(zg, open(os.path.join(ROOT, "zg.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(f"zg.json: {len(zg)} entries")
    except ImportError:
        print("python-myanmar not installed: zg.json left as it was")
    print(f"pages: {len(W)} in w/, sitemap.xml written")

if __name__ == "__main__":
    main()
