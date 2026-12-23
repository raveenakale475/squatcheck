"""Fill skill/pages.json from the real PDF so citations carry page numbers.
Usage: python scripts/map_pages.py Assignment_or_Document_for_skill.pdf [--offset 3]
--offset is (PDF page number - reference page number): 3 for the combined assignment PDF, 0 for the reference alone."""
import argparse, json, re, sys
from pathlib import Path
import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import skill as skills

norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
ap = argparse.ArgumentParser()
ap.add_argument("pdf")
ap.add_argument("--offset", type=int, default=3)
a = ap.parse_args()
with pdfplumber.open(a.pdf) as pdf:
    pages = [norm(p.extract_text() or "") for p in pdf.pages]
s = skills.load()
found = {}
for c in s["criteria"] + s["not_assessable"]:
    # join with the next page so a phrase split by a page break is still found
    hits = [i for i in range(a.offset, len(pages)) if norm(c["anchor"]) in pages[i]] or \
           [i for i in range(a.offset, len(pages) - 1) if norm(c["anchor"]) in pages[i] + pages[i + 1]]
    if hits:
        found[c["id"]] = hits[0] + 1 - a.offset
        print(f"{c['id']:18} reference p.{found[c['id']]}  (all matches: {[h + 1 - a.offset for h in hits]})")
    else:
        print(f"{c['id']:18} NOT FOUND - check anchor '{c['anchor']}'")
(skills.SKILL_DIR / "pages.json").write_text(json.dumps(found, indent=2))
