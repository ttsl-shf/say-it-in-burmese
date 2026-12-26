#!/usr/bin/env python3
"""Check the data, then build everything that comes from the word list (words/).

Run from the repository root:  python3 tools/build.py
  1. tools/check.py   checks words/, sorts it, rebuilds data/words.csv
  2. tools/static_pages.py  plain HTML for search engines and AI: w/<id>/ (one page per
                      entry), f/<field>/ (one per field), about/ (needs Playwright),
                      llms.txt, head tags and footer links in index.html, sitemap.xml
  4. zhs.json         simplified-character Chinese, so simplified typing finds entries
                      (needs: pip install --break-system-packages opencc-python-reimplemented)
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
    zhs(W)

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
