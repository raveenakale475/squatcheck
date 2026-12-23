import json
from pathlib import Path
import yaml

SKILL_DIR = Path(__file__).resolve().parent.parent / "skill"


def load(directory=SKILL_DIR):
    """Read on every analysis, so edits to the skill apply to the next upload without a restart."""
    skill = yaml.safe_load((directory / "criteria.yaml").read_text())
    pages_file = directory / "pages.json"
    pages = json.loads(pages_file.read_text()) if pages_file.exists() else {}
    for c in skill["criteria"] + skill["not_assessable"]:
        c["page"] = pages.get(c["id"])
    skill["instructions"] = (directory / "SKILL.md").read_text()
    return skill
