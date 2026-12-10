#!/usr/bin/env python3
"""Fail if homepage <title> or meta description lengths are outside SEO bounds."""

from __future__ import annotations

import sys
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = [
    ("el", ROOT / "index.html"),
    ("en", ROOT / "en" / "index.html"),
    ("de", ROOT / "de" / "index.html"),
    ("nl", ROOT / "nl" / "index.html"),
    ("fr", ROOT / "fr" / "index.html"),
    ("he", ROOT / "he" / "index.html"),
]

TITLE_MAX = 60
DESC_MIN = 110
DESC_MAX = 160


class HeadMetaParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title: str | None = None
        self.description: str | None = None
        self._in_title = False
        self._title_buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "title":
            self._in_title = True
            self._title_buf = []
        if tag == "meta":
            ad = dict(attrs)
            if ad.get("name") == "description":
                self.description = ad.get("content") or ""

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title" and self._in_title:
            self.title = "".join(self._title_buf)
            self._in_title = False


def codepoint_len(text: str) -> int:
    return len(unescape(text))


def parse_page(path: Path) -> tuple[str | None, str | None]:
    parser = HeadMetaParser()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    return parser.title, parser.description


def main() -> int:
    failed = False
    for lang, path in PAGES:
        if not path.is_file():
            print(f"FAIL {lang}: missing {path}", file=sys.stderr)
            failed = True
            continue
        title, description = parse_page(path)
        if title is None:
            print(f"FAIL {lang}: no <title> in {path}", file=sys.stderr)
            failed = True
            continue
        if description is None:
            print(f"FAIL {lang}: no meta description in {path}", file=sys.stderr)
            failed = True
            continue

        t_len = codepoint_len(title)
        d_len = codepoint_len(description)
        title_ok = t_len <= TITLE_MAX
        desc_ok = DESC_MIN <= d_len <= DESC_MAX
        status = "ok" if title_ok and desc_ok else "FAIL"
        print(f"{status} {lang}: title={t_len} (max {TITLE_MAX}), description={d_len} ({DESC_MIN}-{DESC_MAX})")
        if not title_ok:
            print(f"  title: {title!r}", file=sys.stderr)
            failed = True
        if not desc_ok:
            print(f"  description: {description!r}", file=sys.stderr)
            failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
