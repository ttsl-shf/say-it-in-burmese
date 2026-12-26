#!/usr/bin/env python3
"""Check the word list (words/*.json, or a joined words.json) and rebuild data/words.csv.

Run from the repository root:  python3 tools/check.py
Exits with an error listing every problem; fix them and run again.
"""
import csv, json, re, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATUS = {"rec", "both", "open"}
DOMAINS = {"agri", "pest", "chem", "transport", "tech", "work", "law", "civic", "health", "daily", "general"}
WF = {"existing", "extension", "compound", "derivation", "calque", "pali", "borrowing", "phrase"}
FIELDS = ["id", "en", "zh", "zh_cn", "term", "others", "status", "domains", "wf", "sci", "form",
          "def_my", "def_en", "def_zh", "note_my", "note_en", "note_zh", "refs", "reviewed", "added", "examples", "sense"]
# Zawgyi signs: characters Unicode Burmese never uses, or an asat-style ္ not followed by a consonant
ZAWGYI = re.compile(r"[ၚၠ-႗]|္(?![က-အ])")
INVISIBLE = re.compile(r"[​⁠﻿]")

def main():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import words
    words.check_join_is_current()
    W = words.load()
    errs, ids, seen = [], set(), {}
    for n, w in enumerate(W):
        where = f"#{n} {w.get('id','?')}"
        for k in ("id", "en", "status", "domains"):
            if not w.get(k): errs.append(f"{where}: missing {k}")
        if not re.fullmatch(r"[a-z0-9-]+", w.get("id", "")): errs.append(f"{where}: id must be lowercase letters, digits, hyphens")
        if w.get("id") in ids: errs.append(f"{where}: duplicate id")
        ids.add(w.get("id"))
        if w.get("status") not in STATUS: errs.append(f"{where}: status must be one of {sorted(STATUS)}")
        if w.get("status") in ("rec", "both") and not w.get("term"): errs.append(f"{where}: status {w['status']} needs a term")
        for d in w.get("domains", []):
            if d not in DOMAINS: errs.append(f"{where}: unknown domain {d}")
        for f in w.get("wf", []):
            if f not in WF: errs.append(f"{where}: unknown word formation {f}")
        if w.get("term") and w.get("term") in w.get("others", []): errs.append(f"{where}: term repeated in others")
        for r in w.get("refs", []):
            if not isinstance(r, dict) or not r.get("text"): errs.append(f"{where}: each ref needs a text")
        for k in ("term", "form", "note_my"):
            v = w.get(k, "") or ""
            if ZAWGYI.search(v): errs.append(f"{where}: {k} looks like Zawgyi, convert to Unicode")
            if INVISIBLE.search(v): errs.append(f"{where}: {k} has an invisible character")
        for v in [w.get("term", "")] + w.get("others", []):
            if v and re.search(r"[,၊/;，]", v): errs.append(f"{where}: '{v}' holds several forms; put one form per item (term + others)")
            if v and re.search(r"([\u102b-\u103e])\1", v): errs.append(f"{where}: '{v}' repeats a vowel or sign mark (typo?)")
            if v and "ဥ်" in v: errs.append(f"{where}: '{v}' uses ဥ် where ဉ် is usual (check spelling)")
        key = (w.get("en", "").lower(), tuple(sorted(w.get("domains", []))))
        if key in seen: errs.append(f"{where}: same English word and field as {seen[key]}; merge them or give different fields")
        seen[key] = w.get("id")
        if not isinstance(w.setdefault("reviewed", False), bool): errs.append(f"{where}: reviewed must be true or false")
        if w.setdefault("added", "") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", w["added"]): errs.append(f"{where}: added must be YYYY-MM-DD or empty")
        for ex in w.setdefault("examples", []):
            if not isinstance(ex, dict) or not ex.get("my"): errs.append(f"{where}: each example needs a Burmese sentence in 'my'")
        for k in ("others", "wf", "refs"): w.setdefault(k, [])
        if not isinstance(w.setdefault("sense", 0), int) or w["sense"] < 0: errs.append(f"{where}: sense must be 0 (not set) or 1, 2, 3 (1 = most common meaning)")
        for k in ("zh", "zh_cn", "term", "sci", "form", "def_my", "def_en", "def_zh", "note_my", "note_en", "note_zh"): w.setdefault(k, "")
    if errs:
        print("\n".join(errs)); print(f"\n{len(errs)} problem(s)."); sys.exit(1)
    W.sort(key=lambda w: w["en"].lower())
    words.save(W)
    words.finish_join()
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    # Two CSV files, each under GitHub's 50 MB warning: the words, and their definitions and notes (joined by id).
    cols = ["id", "en", "zh", "zh_cn", "term", "others", "status", "domains", "wf", "sci", "form", "sense", "reviewed", "added"]
    with open(os.path.join(ROOT, "data", "words.csv"), "w", encoding="utf-8-sig", newline="") as f:
        wr = csv.writer(f); wr.writerow(cols)
        for w in W: wr.writerow([";".join(w[c]) if isinstance(w[c], list) else w[c] for c in cols])
    cols = ["id", "def_my", "def_en", "def_zh", "note_my", "note_en", "note_zh"]
    with open(os.path.join(ROOT, "data", "definitions.csv"), "w", encoding="utf-8-sig", newline="") as f:
        wr = csv.writer(f); wr.writerow(cols)
        for w in W: wr.writerow([w[c] for c in cols])
    print(f"OK: {len(W)} entries. words/ sorted, data/words.csv and data/definitions.csv rebuilt.")

if __name__ == "__main__":
    main()
