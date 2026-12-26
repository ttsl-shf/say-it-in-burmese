# မြန်မာလို ဘယ်လိုခေါ်မလဲ · How do we say it in Burmese?

Burmese words for English loanwords, with word formation, other forms in use and Chinese equivalents.

- Site: https://ttsl-shf.github.io/say-it-in-burmese/
- Data: `words/` (JSON, one file per first letter, listed in `words/index.json`), `data/words.csv` (words) and `data/definitions.csv` (definitions and notes, joined by `id`)
- Suggest a word: buttons on each entry open a Google Form
- Editor: Dahlia (သွန်းသစ်သူ / 晨韞)

**Status: draft.** Entries are under review.

## Licence
Content and data: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). You may copy, share and adapt them with attribution.

## Editing
- `words/*.json` is the source of truth: one object per entry (fields are listed in `tools/check.py`), split by the first letter of the English headword because one file would be too large for GitHub. In Python use `tools/words.py` (`words.load()`, `words.save(W)`); scripts that expect one `words.json` can run `python3 tools/words.py join` first, and `tools/check.py` splits it back.
- After any change run `python3 tools/check.py`; it checks the data, sorts it and rebuilds the two CSV files in `data/`.
- `index.html` is the whole site (no build step). GitHub Pages publishes `main` within a minute or two.
