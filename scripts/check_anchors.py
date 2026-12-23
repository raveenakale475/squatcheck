"""Check every skill anchor phrase occurs in a plain-text copy of the reference."""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import skill as skills

norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
text = norm(re.sub(r"(?m)^\d+\t", "", Path(sys.argv[1]).read_text()))
s = skills.load()
missing = [c["id"] for c in s["criteria"] + s["not_assessable"] if norm(c["anchor"]) not in text]
print(f"{len(s['criteria']) + len(s['not_assessable']) - len(missing)} anchors found, missing: {missing}")
sys.exit(bool(missing))
