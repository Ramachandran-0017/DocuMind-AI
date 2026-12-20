"""Assemble exactly the static walkthrough files in a fresh Pages artifact."""

from html.parser import HTMLParser
from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SCREENS = {"chat", "dashboard", "library-mobile", "analytics-mobile"}
PUBLIC = {"index.html", "samples/invoice.txt"} | {f"screens/{name}.png" for name in SCREENS}


class Walkthrough(HTMLParser):
    def __init__(self):
        super().__init__()
        self.views = set()
        self.links = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "button":
            self.views.add(values.get("data-view"))
        for attr in ("src", "href"):
            if attr in values:
                self.links.add(values[attr])


def build():
    parser = Walkthrough()
    parser.feed((DOCS / "index.html").read_text(encoding="utf-8"))
    if parser.views != SCREENS or not parser.links <= PUBLIC:
        raise ValueError("Check walkthrough links and the approved public file list")
    site = ROOT / "_site"
    if site.is_symlink() or site.resolve() != site:
        raise ValueError("Use a local _site directory")
    site.mkdir(exist_ok=True)
    for path in site.rglob("*"):
        name = path.relative_to(site).as_posix()
        if (
            path.is_symlink()
            or path.resolve() != path
            or name not in PUBLIC | {"screens", "samples"}
        ):
            raise ValueError(f"Unexpected path in Pages output: {name}")
    for name in sorted(PUBLIC):
        source = DOCS / name
        if source.resolve() != source or not source.is_file() or source.stat().st_size == 0:
            raise ValueError(f"Missing, linked or empty public file: {name}")
        dest = site / name
        dest.parent.mkdir(exist_ok=True)
        copyfile(source, dest)
    print(f"Walkthrough ready with {len(PUBLIC)} files in {site}")


if __name__ == "__main__":
    build()
