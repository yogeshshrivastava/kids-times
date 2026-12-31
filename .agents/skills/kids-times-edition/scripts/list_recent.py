#!/usr/bin/env python3
"""Print recent Kids Times editions (for deduplication) and available SVG keys."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
EDITIONS_DIR = ROOT / "data" / "editions"
TEMPLATE_PATH = ROOT / "templates" / "edition.html"


def main() -> None:
    edition_files = sorted(EDITIONS_DIR.glob("*.json"))[-14:]
    print(f"=== Recent Editions ({len(edition_files)}) ===")
    for path in edition_files:
        data = json.loads(path.read_text(encoding="utf-8"))
        date_iso = data.get("meta", {}).get("date_iso", path.stem)
        word = data.get("word_of_week", {}).get("word", "")
        hist = data.get("history", {}).get("title", "")
        print(f"\n[{date_iso}] Word: {word} | History: {hist}")
        for section_key in ("top_stories", "us_news", "science", "sports"):
            for story in data.get(section_key, {}).get("stories", []):
                print(f"  - ({section_key}) {story.get('title', '')}")
        for ed in data.get("world_news", {}).get("editions", []):
            for story in ed.get("stories", []):
                print(f"  - (world:{ed.get('key', '')}) {story.get('title', '')}")

    tpl_text = TEMPLATE_PATH.read_text(encoding="utf-8")
    svg_keys = sorted(re.findall(r'<template\s+data-svg="([^"]+)"\s*>', tpl_text))
    print(f"\n=== Built-in SVG Keys ({len(svg_keys)}) ===")
    print(", ".join(svg_keys))


if __name__ == "__main__":
    main()
