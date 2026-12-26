"""Build web/index.html, the phone version of FixMate's guided diagnosis.

The questions, causes and advice come straight from fixmate/core/knowledge_base.py,
so the phone page and the desktop app always give the same answers.

Run from the project folder:  python tools/build_web.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fixmate.core.knowledge_base import PROBLEMS  # noqa: E402


def build():
    template = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
    data = json.dumps(PROBLEMS, ensure_ascii=False).replace("</", "<\\/")
    out = ROOT / "web" / "index.html"
    out.write_text(template.replace("/*PROBLEMS_JSON*/", data), encoding="utf-8")
    return out


if __name__ == "__main__":
    print(f"Built {build()}")
