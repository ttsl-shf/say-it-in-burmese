#!/usr/bin/env python3
"""Build printable word lists: pdf/<field>.pdf and pdf/all.pdf.

Run from the repository root after tools/build.py:  python3 tools/build_pdf.py
Needs Playwright with Chromium (pre-installed in Claude's cloud workspace).
Uses the Padauk font in assets/fonts, so Burmese is shaped correctly.
"""
import html, json, os, sys, datetime
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOM = {"agri": ("စိုက်ပျိုးရေးနှင့် အပင်", "Agriculture & plants"), "pest": ("ဖျက်ပိုးနှင့် အပင်ရောဂါ", "Pests & plant diseases"),
       "chem": ("ဓာတုနှင့် ဇီဝ", "Chemistry & biology"), "transport": ("ယာဉ်နှင့် လမ်းစည်းကမ်း", "Vehicles & roads"),
       "tech": ("နည်းပညာနှင့် ကွန်ရက်", "Technology & the web"), "work": ("အလုပ်နှင့် စီးပွားရေး", "Work & business"),
       "law": ("ဥပဒေနှင့် ရွှေ့ပြောင်းနေထိုင်ခြင်း", "Law & immigration"), "civic": ("နိုင်ငံရေးနှင့် လူ့အဖွဲ့အစည်း", "Politics & society"), "health": ("ကျန်းမာရေး", "Health"), "daily": ("နေ့စဉ်ဘဝ", "Daily life"), "general": ("အထွေထွေ ဝေါဟာရ", "General words")}
e = lambda s: html.escape(str(s or ""))
FONT = "file://" + os.path.join(ROOT, "assets", "fonts")

def doc(title_my, title_en, words):
    rows = "".join(
        f"<tr><td class=en>{e(w['en'])}{'<i>' + e(w['sci']) + '</i>' if w.get('sci') else ''}</td>"
        f"<td class=my{' style=color:#5b6170' if w['status']=='open' else ''}>{e(w['term'])}</td>"
        f"<td class=oth>{e('၊ '.join(w.get('others', [])))}</td><td class=zh>{e(w.get('zh'))}</td></tr>" for w in words)
    today = datetime.date.today().isoformat()
    return f"""<!doctype html><html lang=my><head><meta charset=utf-8><style>
@font-face{{font-family:Padauk;src:url({FONT}/Padauk-Regular.ttf)}}@font-face{{font-family:Padauk;font-weight:700;src:url({FONT}/Padauk-Bold.ttf)}}
@page{{size:A4;margin:16mm 14mm 18mm}}
body{{font:11pt/1.5 Padauk,"Noto Sans CJK TC",sans-serif;color:#10131a}}
h1{{font-size:22pt;margin:0}}h2{{font-size:13pt;font-weight:400;color:#5b6170;margin:2px 0 10px}}
.meta{{font-size:9pt;color:#5b6170;margin-bottom:10px}}
table{{width:100%;border-collapse:collapse}}th{{text-align:left;font-size:9pt;color:#5b6170;border-bottom:1.5px solid #10131a;padding:4px}}
td{{border-bottom:.5px solid #d9dce3;padding:4px;vertical-align:top}}tr{{break-inside:avoid}}
.en{{width:24%;font-family:Georgia,serif}}.en i{{display:block;font-size:8.5pt;color:#5b6170}}
.my{{width:28%;font-weight:700;color:#0b4f8a;font-size:12pt}}.oth{{width:28%;font-size:9.5pt;color:#5b6170}}.zh{{width:20%;font-size:10pt}}
</style></head><body>
<h1>မြန်မာလို ဘယ်လိုခေါ်မလဲ</h1><h2>{e(title_my)} · {e(title_en)}</h2>
<div class=meta>{len(words)} ဝေါဟာရ · {today} · https://ttsl-shf.github.io/say-it-in-burmese/ · CC BY 4.0 · မီးခိုးရောင် = ဘာသာပြန် ရှာဆဲ (Rendering wanted)</div>
<table><thead><tr><th>English</th><th>မြန်မာ အခေါ်အဝေါ်</th><th>အခြား အသုံးများ</th><th>中文</th></tr></thead><tbody>{rows}</tbody></table>
</body></html>"""

def main():
    sys.path.insert(0, os.path.join(ROOT, "tools")); import words; W = words.load()
    out = os.path.join(ROOT, "pdf"); os.makedirs(out, exist_ok=True)
    jobs = [("all", "ဝေါဟာရ အားလုံး", "All words", W)] + \
           [(d, my, en, [w for w in W if d in w["domains"]]) for d, (my, en) in DOM.items()]
    counts = {}
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page()
        for key, my, en, ws in jobs:
            if not ws: continue
            tmp = os.path.join(out, f".{key}.html"); open(tmp, "w", encoding="utf-8").write(doc(my, en, ws))
            pg.goto("file://" + tmp); pg.wait_for_timeout(300)
            pg.pdf(path=os.path.join(out, f"{key}.pdf"), format="A4", print_background=True,
                   display_header_footer=True, header_template="<span></span>",
                   footer_template='<div style="font-size:8px;color:#888;width:100%;text-align:center"><span class="pageNumber"></span> / <span class="totalPages"></span></div>',
                   margin={"top": "16mm", "bottom": "18mm", "left": "14mm", "right": "14mm"})
            os.remove(tmp); counts[key] = len(ws)
        b.close()
    json.dump(counts, open(os.path.join(out, "index.json"), "w"), separators=(",", ":"))
    print("PDF:", ", ".join(f"{k} ({v})" for k, v in counts.items()))

if __name__ == "__main__":
    main()
