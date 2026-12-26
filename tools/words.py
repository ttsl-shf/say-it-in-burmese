#!/usr/bin/env python3
"""Read and write the word list, which is kept in parts: words/a.json ... words/z.json, words/0.json.

One file would be too large for GitHub (over 50 MB), so entries are split by the first
letter of their English headword (anything not a-z goes in 0.json). words/index.json lists
the parts; the site loads them all.

In Python:
    sys.path.insert(0, "tools"); import words
    W = words.load()          # every entry, as one list
    words.save(W)             # writes the parts again (check.py does this for you)

For old scripts that read and write a single words.json:
    python3 tools/words.py join    # writes words.json (not committed) from the parts
    ... run the script, which edits words.json ...
    python3 tools/check.py         # checks words.json, splits it back into the parts, deletes it
check.py refuses if the parts changed (for example after a git pull) since the join, so
nobody's edits are overwritten: join again and redo the change.
"""
import hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "words")
JOINED = os.path.join(ROOT, "words.json")
STAMP = os.path.join(ROOT, ".words-join-stamp")

def part_of(w):
    c = (w.get("en") or "").strip().lower()[:1]
    return c if "a" <= c <= "z" else "0"

def _index():
    p = os.path.join(DIR, "index.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"parts": []}

def load_parts():
    W = []
    for name in _index()["parts"]:
        W += json.load(open(os.path.join(DIR, name), encoding="utf-8"))
    return W

def parts_hash():
    h = hashlib.sha256()
    for name in sorted(os.listdir(DIR)) if os.path.isdir(DIR) else []:
        if name.endswith(".json"):
            h.update(name.encode()); h.update(open(os.path.join(DIR, name), "rb").read())
    return h.hexdigest()

def load():
    """Every entry. If a joined words.json is being edited, that is the current list."""
    if os.path.exists(JOINED):
        return json.load(open(JOINED, encoding="utf-8"))
    return load_parts()

def save(W):
    """Write W into the parts (and the index), removing parts that are now empty."""
    os.makedirs(DIR, exist_ok=True)
    groups = {}
    for w in W: groups.setdefault(part_of(w), []).append(w)
    names = []
    for key in sorted(groups, key=lambda k: (k != "0", k)):
        name = key + ".json"; names.append(name)
        with open(os.path.join(DIR, name), "w", encoding="utf-8") as f:
            json.dump(groups[key], f, ensure_ascii=False, indent=0)
    for name in os.listdir(DIR):
        if name.endswith(".json") and name != "index.json" and name not in names:
            os.remove(os.path.join(DIR, name))
    with open(os.path.join(DIR, "index.json"), "w", encoding="utf-8") as f:
        json.dump({"count": len(W), "parts": names}, f, ensure_ascii=False)

def check_join_is_current():
    """Called by check.py before splitting a joined words.json back."""
    if not os.path.exists(JOINED): return
    stamp = open(STAMP).read().strip() if os.path.exists(STAMP) else ""
    if stamp != parts_hash():
        sys.exit("words.json was joined from an older copy of words/ (the parts changed since, "
                 "e.g. after git pull). Nothing was written. Run: python3 tools/words.py join, then redo the change.")

def finish_join():
    for p in (JOINED, STAMP):
        if os.path.exists(p): os.remove(p)

def join():
    json.dump(load_parts(), open(JOINED, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    open(STAMP, "w").write(parts_hash())
    print("words.json written from words/. Edit it, then run python3 tools/check.py to split it back.")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "join": join()
    else: sys.exit(__doc__)
