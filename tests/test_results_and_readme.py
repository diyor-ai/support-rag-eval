"""The README tables are generated from the frozen result files; these tests keep them honest."""
import re
from pathlib import Path

from tools import make_tables

ROOT = Path(__file__).resolve().parent.parent


def test_result_files_pass_the_asserts():
    assert make_tables.build()


def test_readme_block_matches_generated_tables():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    m = re.search(re.escape(make_tables.BEGIN) + r"\n\n(.*?)\n\n" + re.escape(make_tables.END), text, re.S)
    assert m, "results markers missing"
    assert m.group(1) == make_tables.build()


def test_readme_and_license_basics():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "Fictional company" in text and "Agreement with the judge" in text and "pending" not in text
    assert (ROOT / "LICENSE").read_text(encoding="utf-8").startswith("MIT License")
