import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGES = [*ROOT.glob("docs/**/*.md"), *ROOT.glob("wiki/*.md"), ROOT / "README.md", ROOT / "CLAUDE.md"]


@pytest.mark.parametrize("page", PAGES, ids=lambda p: str(p.relative_to(ROOT)))
def test_relative_links_point_to_existing_files(page):
    links = re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8"))
    missing = [
        link for link in links
        if not link.startswith(("http://", "https://"))
        and not (page.parent / link.split("#")[0]).exists()
    ]
    assert missing == []


@pytest.mark.parametrize("folder, pattern", [("docs", "*/*.md"), ("wiki", "*.md")])
def test_every_page_is_listed_in_its_index(folder, pattern):
    index = (ROOT / folder / "README.md").read_text(encoding="utf-8")
    pages = [p for p in (ROOT / folder).glob(pattern) if p.name != "README.md"]
    assert pages
    for page in pages:
        assert page.relative_to(ROOT / folder).as_posix() in index, page.name
