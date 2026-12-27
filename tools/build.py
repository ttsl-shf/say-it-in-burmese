#!/usr/bin/env python3
"""Check the data, then build everything that comes from the word list (words/).

Run from the repository root:  python3 tools/build.py
  1. tools/check.py   checks words/, sorts it, rebuilds data/words.csv
  2. tools/static_pages.py  plain HTML for search engines and AI: w/<id>/ (one page per
                      entry), f/<field>/ (one per field), about/ (needs Playwright),
                      llms.txt, head tags and footer links in index.html, sitemap.xml
  4. zhs.json         simplified-character Chinese, so simplified typing finds entries
                      (needs: pip install --break-system-packages opencc-python-reimplemented)
  5. site/            a smaller copy of words/ that the web page loads (the Ornagai note and link,
                      and a meaning that only repeats the term, are left out and put back in the page)
  3. zg.json          Zawgyi spellings of the Burmese, so Zawgyi typing finds entries
                      (needs: pip install --break-system-packages python-myanmar)
PDF word lists are separate: python3 tools/build_pdf.py
"""
import html, json, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://ttsl-shf.github.io/say-it-in-burmese/"
SITE = "မြန်မာလို ဘယ်လိုခေါ်မလဲ"
DOM = {"agri": "🌱 စိုက်ပျိုးရေးနှင့် အပင်", "pest": "🐛 ဖျက်ပိုးနှင့် အပင်ရောဂါ", "chem": "⚗️ ဓာတုနှင့် ဇီဝ",
       "transport": "🚗 ယာဉ်နှင့် လမ်းစည်းကမ်း", "tech": "💻 နည်းပညာနှင့် ကွန်ရက်", "work": "💼 အလုပ်နှင့် စီးပွားရေး",
       "law": "🏛️ ဥပဒေနှင့် ရွှေ့ပြောင်းနေထိုင်ခြင်း", "civic": "🗳️ နိုင်ငံရေးနှင့် လူ့အဖွဲ့အစည်း", "health": "🩺 ကျန်းမာရေး", "daily": "🏠 နေ့စဉ်ဘဝ"}
ST = {"rec": "မြန်မာ အခေါ်အဝေါ် · Burmese term", "both": "နှစ်မျိုးလုံး သုံးနိုင် · Both in use",
      "open": "ဘာသာပြန် ရှာဆဲ · Rendering wanted"}
e = lambda s: html.escape(str(s or ""), quote=True)

def main():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check.py")])
    if r.returncode: sys.exit(r.returncode)
    sys.path.insert(0, os.path.join(ROOT, "tools")); import words; W = words.load()
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import static_pages
    static_pages.build(W)
    site_data(W)
    try:
        from myanmar import converter
        zg = {}
        for w in W:
            parts = [w.get("term", "")] + w.get("others", []) + ([] if w.get("note_my") == ORN[0] else [w.get("note_my", "")])
            s = " | ".join(converter.convert(p, "unicode", "zawgyi") for p in parts if p and any("က" <= c <= "႟" for c in p))
            if s: zg[w["id"]] = s
        json.dump(zg, open(os.path.join(ROOT, "zg.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(f"zg.json: {len(zg)} entries")
    except ImportError:
        print("python-myanmar not installed: zg.json left as it was")
    zhs(W)

ORN = ("Ornagai အဘိဓာန်မှ ယူထားပါသည်။", "Taken from the Ornagai dictionary (Mysteryzillion community data).",
       "取自 Ornagai 詞典（Mysteryzillion 論壇社群資料）。")
ORN_REF = "Ornagai English–Myanmar dictionary"

def site_data(W):
    """site/<part>.json: the word list as the web page loads it, about half the size of words/.
    Left out, and put back by the page (see unpack() in index.html): empty fields; the standard
    Ornagai note ("o":1); the Ornagai link ("or": its place in refs, from 1); a Burmese meaning
    that is the same as the term ("dt":1)."""
    from urllib.parse import quote
    out = os.path.join(ROOT, "site"); os.makedirs(out, exist_ok=True)
    parts = {}
    for w in W:
        x = dict(w)
        if (x.get("note_my"), x.get("note_en"), x.get("note_zh")) == ORN:
            x["o"] = 1; x["note_my"] = x["note_en"] = x["note_zh"] = ""
        url = "https://www.ornagai.com/search?q=" + quote(w["en"], safe="!~*'()")
        refs = x.get("refs") or []
        for i, r in enumerate(refs):
            if r.get("text") == ORN_REF and r.get("url") == url and set(r) == {"text", "url"}:
                x["or"] = i + 1; x["refs"] = refs[:i] + refs[i + 1:]; break
        if x.get("def_my") and x.get("def_my") == x.get("term"):
            x["dt"] = 1; x["def_my"] = ""
        x = {k: v for k, v in x.items() if k in ("id", "en") or v not in ("", [], None, 0, False)}
        c = (w["en"][:1] or "0").lower()
        parts.setdefault(c + ".json" if "a" <= c <= "z" else "0.json", []).append(x)
    names = sorted(parts)
    for n in names:
        json.dump(parts[n], open(os.path.join(out, n), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    for n in os.listdir(out):
        if n.endswith(".json") and n != "index.json" and n not in names: os.remove(os.path.join(out, n))
    json.dump({"count": len(W), "parts": names}, open(os.path.join(out, "index.json"), "w"), separators=(",", ":"))
    print(f"site/: {len(W)} entries in {len(names)} files")

def zhs(W):
    """Simplified-character spellings of the Chinese, so typing in simplified Chinese finds entries."""
    try:
        from opencc import OpenCC
    except ImportError:
        print("opencc not installed (pip install --break-system-packages opencc-python-reimplemented): zhs.json left as it was")
        return
    t2s = OpenCC("t2s")
    out = {}
    for w in W:
        z = w.get("zh", "")
        s = t2s.convert(z) if z else ""
        if s and s != z: out[w["id"]] = s
    json.dump(out, open(os.path.join(ROOT, "zhs.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"zhs.json: {len(out)} entries")


if __name__ == "__main__":
    main()
