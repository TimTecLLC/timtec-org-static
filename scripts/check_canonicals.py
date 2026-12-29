#!/usr/bin/env python3
"""Canonical-tag check for the static www.timtec.org pages.

For every tracked HTML page that is published:
* a page that is its own URL must have exactly one canonical, equal to its
  https://www.timtec.org/... URL with a trailing slash for directories;
* a redirect alias (meta refresh) must be noindex and point its canonical at an
  existing page on www.timtec.org or at the structure.timtec.org tool it opens;
* 404.html must be noindex.

Usage: python3 scripts/check_canonicals.py
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://www.timtec.org"
SKIP_PREFIXES = ("docs/", "themes/")


def tracked_html() -> list[str]:
    out = subprocess.run(["git", "ls-files", "*.html"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [f for f in out.stdout.split() if not f.startswith(SKIP_PREFIXES)]


def expected_url(path: str) -> str:
    if path == "index.html":
        return SITE + "/"
    if path.endswith("/index.html"):
        return f"{SITE}/{path[: -len('index.html')]}"
    return f"{SITE}/{path}"


def target_exists(url: str) -> bool:
    if url.startswith("https://structure.timtec.org/"):
        return True
    if not url.startswith(SITE + "/"):
        return False
    rel = url[len(SITE) + 1:]
    p = ROOT / rel
    return (p / "index.html").exists() if rel.endswith("/") or rel == "" else p.exists()


def main() -> int:
    errors: list[str] = []
    checked = 0
    for f in tracked_html():
        text = (ROOT / f).read_text(encoding="utf-8", errors="replace")
        head = text[: text.lower().find("</head>")] if "</head>" in text.lower() else text
        canonicals = []
        for tag in re.findall(r"<link\b[^>]*>", head, re.I):
            if re.search(r"rel=[\"']canonical[\"']", tag, re.I):
                m = re.search(r"href=[\"']([^\"']*)[\"']", tag, re.I)
                canonicals.append(m.group(1) if m else "")
        robots = " ".join(re.findall(r"<meta\b[^>]*name=[\"']robots[\"'][^>]*content=[\"']([^\"']*)[\"']", head, re.I)).lower()
        refresh = re.search(r"http-equiv=[\"']refresh[\"']", head, re.I) is not None
        checked += 1

        if f == "404.html":
            if "noindex" not in robots:
                errors.append("404.html should be noindex")
            continue
        if len(canonicals) != 1:
            errors.append(f"{f}: expected exactly one canonical, found {len(canonicals)}")
            continue
        canon = canonicals[0]
        if refresh:
            if "noindex" not in robots:
                errors.append(f"{f}: redirect alias should be noindex")
            if not target_exists(canon):
                errors.append(f"{f}: redirect canonical {canon} does not resolve to a page")
            continue
        exp = expected_url(f)
        if canon != exp:
            errors.append(f"{f}: canonical {canon} != {exp}")
    print(f"Checked {checked} HTML pages")
    for e in errors:
        print("FAIL:", e)
    if errors:
        return 1
    print("OK: canonical tags are consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
