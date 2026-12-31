#!/usr/bin/env python3
"""Build and validate the Kids Times static website.

Zero third-party dependencies — uses only the Python standard library.

Usage:
    python3 build.py
    python3 build.py --edition data/editions/2026-12-30.json
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
EDITIONS_DIR = DATA_DIR / "editions"
LATEST_JSON_PATH = DATA_DIR / "latest.json"
TEMPLATE_PATH = ROOT_DIR / "templates" / "edition.html"
DOCS_DIR = ROOT_DIR / "docs"
ARCHIVE_DIR = DOCS_DIR / "archive"

HTML_VOID_ELEMENTS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)

ALLOWED_BADGE_COLORS = frozenset(
    {"indigo", "blue", "green", "purple", "coral", "teal", "gold", "rose"}
)

# Unicode ranges covering emoji / pictographs that should never appear in <svg><text>.
EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0000FE0F"
    "\U0000200D"
    "]+"
)


class ValidationError(Exception):
    """Raised when edition JSON, template, HTML, CSS, or SVG validation fails."""


def esc(text: str) -> str:
    """HTML-escape plain text."""
    return html.escape(str(text), quote=True)


def format_inline(text: str) -> str:
    """Escape text and render simple inline emphasis (**bold**, *italic*, ***both***)."""
    escaped = esc(text)
    escaped = re.sub(r"\*\*\*(.+?)\*\*\*", r"<strong><em>\1</em></strong>", escaped)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*(.+?)\*", r"<em>\1</em>", escaped)
    return escaped


def indent_block(text: str, spaces: int) -> str:
    prefix = " " * spaces
    return "\n".join(f"{prefix}{line}" if line else "" for line in text.splitlines())


def load_template(template_path: Path) -> tuple[str, dict[str, str]]:
    """Read templates/edition.html, returning (clean_template, svg_library)."""
    raw = template_path.read_text(encoding="utf-8")
    marker_re = re.compile(
        r"<!-- SVG_LIBRARY_START -->(?P<lib>.*?)<!-- SVG_LIBRARY_END -->\s*",
        re.DOTALL,
    )
    match = marker_re.search(raw)
    if not match:
        raise ValidationError(
            f"Template {template_path} is missing SVG_LIBRARY_START / SVG_LIBRARY_END markers."
        )

    lib_block = match.group("lib")
    svg_library: dict[str, str] = {}
    tpl_re = re.compile(
        r'<template\s+data-svg="([^"]+)"\s*>(.*?)</template>',
        re.DOTALL,
    )
    for key, body in tpl_re.findall(lib_block):
        if key in svg_library:
            raise ValidationError(f"Duplicate SVG library key '{key}' in {template_path}.")
        svg_library[key] = body.strip()

    if not svg_library:
        raise ValidationError(f"No <template data-svg=\"...\"> entries found in {template_path}.")

    clean_template = marker_re.sub("", raw)
    return clean_template, svg_library


def resolve_svg(item: dict[str, Any], svg_library: dict[str, str], context: str) -> str:
    """Resolve an inline SVG from either item['svg'] or item['illustration']."""
    custom_svg = item.get("svg")
    if custom_svg:
        return str(custom_svg).strip()

    key = item.get("illustration")
    if not key:
        raise ValidationError(f"Missing 'illustration' (or 'svg') in {context}.")
    if key not in svg_library:
        available = ", ".join(sorted(svg_library))
        raise ValidationError(
            f"Unknown illustration '{key}' in {context}. Available keys: {available}"
        )
    return svg_library[key]


def validate_edition_schema(data: dict[str, Any], source_label: str) -> None:
    """Check required fields and Kids Times editorial rules before rendering."""
    required_top = [
        "meta",
        "top_stories",
        "us_news",
        "science",
        "world_news",
        "word_of_week",
        "history",
        "weather",
    ]
    missing = [k for k in required_top if k not in data]
    if missing:
        raise ValidationError(f"{source_label}: missing top-level keys: {', '.join(missing)}")

    meta = data["meta"]
    date_iso = str(meta.get("date_iso", ""))
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_iso):
        raise ValidationError(
            f"{source_label}: meta.date_iso must be YYYY-MM-DD, got '{date_iso}'."
        )

    for key in ("date_display", "brand", "tagline", "location", "edition_pill"):
        if not meta.get(key):
            raise ValidationError(f"{source_label}: meta.{key} is required.")

    # Enforce single-day San Ramon weather sidebar (no 5-day forecast).
    weather = data["weather"]
    forbidden_weather_keys = {"forecast", "five_day", "five_day_forecast", "weekly_forecast", "days"}
    found_forbidden = forbidden_weather_keys.intersection(weather.keys())
    if found_forbidden:
        raise ValidationError(
            f"{source_label}: weather must show ONLY today's weather (no 5-day forecast); "
            f"remove key(s): {', '.join(sorted(found_forbidden))}"
        )
    if not weather.get("how_it_feels") or not weather["how_it_feels"].get("text"):
        raise ValidationError(
            f"{source_label}: weather.how_it_feels.text is required for the kid-friendly note."
        )


def render_section_header(icon: str, title: str, subtitle: str) -> str:
    return (
        '          <div class="section-header">\n'
        f'            <div class="section-icon">{esc(icon)}</div>\n'
        "            <div>\n"
        f"              <h2>{esc(title)}</h2>\n"
        f'              <div class="section-sub">{esc(subtitle)}</div>\n'
        "            </div>\n"
        "          </div>"
    )


def render_source_html(
    item: dict[str, Any],
    context: str,
    css_class: str = "source-tag",
    indent: int = 16,
) -> str:
    """Render clickable source link(s) if present on a story, callout, or section."""
    links: list[str] = []

    sources_list = item.get("sources")
    if sources_list:
        for idx, entry in enumerate(sources_list):
            label = str(entry.get("label", "")).strip()
            url = str(entry.get("url", "")).strip()
            if not label:
                raise ValidationError(f"{context}.sources[{idx}]: missing 'label'.")
            if url:
                if not url.startswith("https://"):
                    raise ValidationError(
                        f"{context}.sources[{idx}]: source URL must start with https:// (got '{url}')."
                    )
                links.append(
                    f'<a class="source-link" href="{esc(url)}" target="_blank" rel="noopener noreferrer">'
                    f"{esc(label)}&nbsp;↗</a>"
                )
            else:
                links.append(esc(label))
    elif item.get("source"):
        label = str(item["source"]).strip()
        label_clean = re.sub(r"^Source:\s*", "", label, flags=re.IGNORECASE)
        url = str(item.get("source_url", "")).strip()
        if url:
            if not url.startswith("https://"):
                raise ValidationError(
                    f"{context}: source_url must start with https:// (got '{url}')."
                )
            links.append(
                f'<a class="source-link" href="{esc(url)}" target="_blank" rel="noopener noreferrer">'
                f"{esc(label_clean)}&nbsp;↗</a>"
            )
        else:
            links.append(esc(label_clean))

    if not links:
        return ""

    prefix = "Sources:" if len(links) > 1 else "Source:"
    pad = " " * indent
    return f'\n{pad}<div class="{esc(css_class)}">{prefix} {" · ".join(links)}</div>'


def render_story_card(
    story: dict[str, Any],
    svg_library: dict[str, str],
    context: str,
    featured: bool = False,
) -> str:
    svg_markup = resolve_svg(story, svg_library, context)
    badge_color = str(story.get("badge_color", "blue"))
    if badge_color not in ALLOWED_BADGE_COLORS:
        raise ValidationError(
            f"{context}: invalid badge_color '{badge_color}'. "
            f"Use one of: {', '.join(sorted(ALLOWED_BADGE_COLORS))}"
        )

    paragraphs = story.get("paragraphs", [])
    if not paragraphs:
        raise ValidationError(f"{context}: story must have at least one paragraph.")

    card_cls = "card card-featured" if featured else "card"
    para_lines = "\n".join(f"                <p>{format_inline(p)}</p>" for p in paragraphs)
    source_html = render_source_html(story, context, css_class="source-tag", indent=16)

    return (
        f'            <article class="{card_cls}">\n'
        '              <div class="card-art">\n'
        f"{indent_block(svg_markup, 16)}\n"
        "              </div>\n"
        '              <div class="card-body">\n'
        f'                <span class="badge badge-{esc(badge_color)}">{esc(story["badge"])}</span>\n'
        f'                <h3>{esc(story["title"])}</h3>\n'
        f"{para_lines}{source_html}\n"
        "              </div>\n"
        "            </article>"
    )


def render_callout(callout: dict[str, Any] | None, color: str, context: str = "callout") -> str:
    if not callout:
        return ""
    label = esc(callout["label"])
    text = format_inline(callout["text"])
    source_html = render_source_html(callout, context, css_class="callout-source", indent=12)
    return (
        f'\n\n          <div class="callout callout-{esc(color)}">\n'
        f"            <strong>{label}</strong> {text}{source_html}\n"
        "          </div>"
    )


def render_top_stories(section: dict[str, Any], svg_library: dict[str, str]) -> str:
    header = render_section_header(section["icon"], section["title"], section["subtitle"])
    cards = "\n\n".join(
        render_story_card(s, svg_library, f"top_stories.stories[{i}]", featured=True)
        for i, s in enumerate(section["stories"])
    )
    return (
        '        <section id="top-stories" class="section theme-indigo">\n'
        f"{header}\n\n"
        '          <div class="grid-2">\n'
        f"{cards}\n"
        "          </div>\n"
        "        </section>"
    )


def render_us_news(section: dict[str, Any], svg_library: dict[str, str]) -> str:
    header = render_section_header(section["icon"], section["title"], section["subtitle"])
    cards = "\n\n".join(
        render_story_card(s, svg_library, f"us_news.stories[{i}]")
        for i, s in enumerate(section["stories"])
    )
    callout = render_callout(section.get("callout"), "blue")
    return (
        '        <section id="us-news" class="section theme-blue">\n'
        f"{header}\n\n"
        '          <div class="grid-3">\n'
        f"{cards}\n"
        f"          </div>{callout}\n"
        "        </section>"
    )


def render_science(section: dict[str, Any], svg_library: dict[str, str]) -> str:
    header = render_section_header(section["icon"], section["title"], section["subtitle"])
    cards = "\n\n".join(
        render_story_card(s, svg_library, f"science.stories[{i}]")
        for i, s in enumerate(section["stories"])
    )
    callout = render_callout(section.get("callout"), "blue")
    return (
        '        <section id="science" class="section theme-purple">\n'
        f"{header}\n\n"
        '          <div class="grid-3">\n'
        f"{cards}\n"
        f"          </div>{callout}\n"
        "        </section>"
    )


def render_world_news(section: dict[str, Any], svg_library: dict[str, str]) -> str:
    header = render_section_header(section["icon"], section["title"], section["subtitle"])
    editions_html = []
    for i, ed in enumerate(section["editions"]):
        svg_markup = resolve_svg(ed, svg_library, f"world_news.editions[{i}]")
        key = re.sub(r"[^a-z0-9-]", "", str(ed.get("key", "india")).lower()) or "india"
        story_blocks = []
        for j, st in enumerate(ed["stories"]):
            st_source = render_source_html(
                st,
                f"world_news.editions[{i}].stories[{j}]",
                css_class="story-source",
                indent=18,
            )
            story_blocks.append(
                '                <div class="story-item">\n'
                f'                  <h4>{esc(st["title"])}</h4>\n'
                f'                  <p>{format_inline(st["text"])}</p>{st_source}\n'
                "                </div>"
            )
        stories_html = "\n\n".join(story_blocks)
        editions_html.append(
            f'            <div class="edition-box edition-{key}">\n'
            '              <div class="edition-art">\n'
            f"{indent_block(svg_markup, 16)}\n"
            "              </div>\n"
            '              <div class="edition-content">\n'
            f'                <div class="edition-title">{esc(ed["flag"])} <span>{esc(ed["title"])}</span></div>\n\n'
            f"{stories_html}\n"
            "              </div>\n"
            "            </div>"
        )
    callout = render_callout(section.get("callout"), "green", context="world_news.callout")
    return (
        '        <section id="world-news" class="section theme-green">\n'
        f"{header}\n\n"
        '          <div class="grid-2">\n'
        f"{chr(10).join(editions_html)}\n"
        f"          </div>{callout}\n"
        "        </section>"
    )


def render_sports(section: dict[str, Any] | None, svg_library: dict[str, str]) -> str:
    if not section:
        return ""
    header = render_section_header(section["icon"], section["title"], section["subtitle"])
    cards = "\n\n".join(
        render_story_card(s, svg_library, f"sports.stories[{i}]")
        for i, s in enumerate(section["stories"])
    )
    callout = render_callout(section.get("callout"), "rose", context="sports.callout")
    return (
        '        <section id="sports" class="section theme-rose">\n'
        f"{header}\n\n"
        '          <div class="grid-2">\n'
        f"{cards}\n"
        f"          </div>{callout}\n"
        "        </section>"
    )


def render_word_of_week(section: dict[str, Any], svg_library: dict[str, str]) -> str:
    header = render_section_header(section["icon"], section["title"], section["subtitle"])
    svg_markup = resolve_svg(section, svg_library, "word_of_week")
    details_html = "\n".join(
        '              <div class="word-mini">\n'
        f'                <strong>{esc(d["heading"])}</strong>\n'
        f'                <p>{format_inline(d["text"])}</p>\n'
        "              </div>"
        for d in section["details"]
    )
    return (
        '        <section id="word-of-week" class="section theme-gold">\n'
        f"{header}\n\n"
        '          <div class="word-card">\n'
        '            <div class="word-art">\n'
        f"{indent_block(svg_markup, 14)}\n"
        "            </div>\n"
        f'            <div class="word-pos">{esc(section["part_of_speech"])}</div>\n'
        f'            <div class="word-title">{esc(section["word"])}</div>\n'
        f'            <div class="word-pron">{esc(section["pronunciation"])}</div>\n'
        f'            <p class="word-def">{format_inline(section["definition"])}</p>\n\n'
        '            <div class="word-details">\n'
        f"{details_html}\n"
        "            </div>\n"
        "          </div>\n"
        "        </section>"
    )


def render_history(section: dict[str, Any], svg_library: dict[str, str]) -> str:
    header = render_section_header(section["icon"], section["title"], section["subtitle"])
    svg_markup = resolve_svg(section, svg_library, "history")
    paragraphs_html = "\n".join(
        f"              <p>{format_inline(p)}</p>" for p in section["paragraphs"]
    )
    callout_html = ""
    if section.get("callout"):
        c = section["callout"]
        callout_html = (
            '\n              <div class="callout callout-coral">\n'
            f'                <strong>{esc(c["label"])}</strong> {format_inline(c["text"])}\n'
            "              </div>"
        )
    source_html = render_source_html(section, "history", css_class="section-source", indent=14)
    return (
        '        <section id="history" class="section theme-coral">\n'
        f"{header}\n\n"
        '          <div class="history-grid">\n'
        '            <div class="history-visual">\n'
        '              <div class="history-art">\n'
        f"{indent_block(svg_markup, 16)}\n"
        "              </div>\n"
        '              <div class="year-stamp">\n'
        f'                <span>{esc(section["stamp_prefix"])}</span>\n'
        f'                <span class="year">{esc(section["year"])}</span>\n'
        "              </div>\n"
        "            </div>\n\n"
        '            <div class="history-copy">\n'
        f'              <h3 class="history-headline">{esc(section["headline"])}</h3>\n'
        f"{paragraphs_html}{callout_html}{source_html}\n"
        "            </div>\n"
        "          </div>\n"
        "        </section>"
    )


def render_weather(section: dict[str, Any], svg_library: dict[str, str]) -> str:
    header = render_section_header(section["icon"], section["title"], section["subtitle"])
    svg_markup = resolve_svg(section, svg_library, "weather")
    conditions_html = "<br>".join(esc(line) for line in section.get("conditions", []))
    note_html = ""
    if section.get("note"):
        n = section["note"]
        note_html = (
            '\n              <div class="weather-note">\n'
            f'                <strong>{esc(n["label"])}</strong> {format_inline(n["text"])}\n'
            "              </div>"
        )
    feels = section["how_it_feels"]
    source_html = render_source_html(section, "weather", css_class="section-source", indent=10)
    return (
        '        <section id="weather" class="section theme-teal">\n'
        f"{header}\n\n"
        '          <div class="weather-grid">\n'
        '            <div class="weather-today">\n'
        f'              <div class="weather-location">{esc(section["location_label"])}</div>\n'
        '              <div class="weather-big">\n'
        f'                <div class="weather-emoji">{esc(section["emoji"])}</div>\n'
        "                <div>\n"
        f'                  <div class="temp-main">{esc(section["temp_main"])}</div>\n'
        f'                  <div class="weather-temp-details">{esc(section["temp_details"])}</div>\n'
        "                </div>\n"
        "              </div>\n"
        f'              <p class="weather-conditions">{conditions_html}</p>{note_html}\n'
        "            </div>\n\n"
        '            <div class="weather-side">\n'
        '              <div class="weather-art">\n'
        f"{indent_block(svg_markup, 16)}\n"
        "              </div>\n"
        '              <div class="feels-box">\n'
        f'                <strong>{esc(feels["label"])}</strong> {format_inline(feels["text"])}\n'
        "              </div>\n"
        "            </div>\n"
        f"          </div>{source_html}\n"
        "        </section>"
    )


def render_archive_nav(
    all_editions: list[tuple[str, str]],
    current_date_iso: str,
    is_archive_page: bool,
) -> str:
    """Render subtle footer links between the latest edition and dated archives."""
    links: list[str] = []
    if is_archive_page:
        links.append('<a href="../index.html">← Latest Edition</a>')
    for date_iso, date_short in sorted(all_editions, reverse=True):
        if is_archive_page and date_iso == current_date_iso:
            continue
        href = f"{date_iso}.html" if is_archive_page else f"archive/{date_iso}.html"
        label = f"Archive: {date_short}" if not is_archive_page else date_short
        links.append(f'<a href="{esc(href)}">{esc(label)}</a>')
    if not links:
        return ""
    joined = "\n        ".join(links)
    return f'      <div class="footer-archive">\n        {joined}\n      </div>'


def render_edition(
    data: dict[str, Any],
    template: str,
    svg_library: dict[str, str],
    all_editions: list[tuple[str, str]],
    is_archive_page: bool = False,
) -> str:
    """Inject edition JSON into the template and return the full HTML string."""
    meta = data["meta"]
    nav_items = [
        ("#top-stories", data["top_stories"].get("nav_label", "🌟 Top Stories")),
        ("#us-news", data["us_news"].get("nav_label", "🇺🇸 US News")),
        ("#science", data["science"].get("nav_label", "🔬 Science")),
        ("#world-news", data["world_news"].get("nav_label", "🌍 World News")),
    ]
    if data.get("sports"):
        nav_items.append(("#sports", data["sports"].get("nav_label", "🏆 Sports")))
    nav_items.extend(
        [
            ("#word-of-week", data["word_of_week"].get("nav_label", "📖 Word of the Week")),
            ("#history", data["history"].get("nav_label", "🚀 This Day in History")),
            ("#weather", data["weather"].get("nav_label", "🌦️ Weather")),
        ]
    )
    nav_links = "\n".join(
        f'      <a href="{href}">{esc(label)}</a>' for href, label in nav_items
    )

    replacements = {
        "{{PAGE_TITLE}}": esc(f'{meta["brand"]} — {meta["date_display"]}'),
        "{{EDITION_PILL}}": esc(meta["edition_pill"]),
        "{{BRAND}}": esc(meta["brand"]),
        "{{TAGLINE}}": esc(meta["tagline"]),
        "{{DATE_DISPLAY}}": esc(meta["date_display"]),
        "{{LOCATION}}": esc(meta["location"]),
        "{{OFFLINE_BADGE}}": esc(
            meta.get("offline_badge", "🎨 Illustrated & 100% Offline-Ready")
        ),
        "{{NAV_LINKS}}": nav_links,
        "{{TOP_STORIES_SECTION}}": render_top_stories(data["top_stories"], svg_library),
        "{{US_NEWS_SECTION}}": render_us_news(data["us_news"], svg_library),
        "{{SCIENCE_SECTION}}": render_science(data["science"], svg_library),
        "{{WORLD_NEWS_SECTION}}": render_world_news(data["world_news"], svg_library),
        "{{SPORTS_SECTION}}": render_sports(data.get("sports"), svg_library),
        "{{WORD_OF_WEEK_SECTION}}": render_word_of_week(data["word_of_week"], svg_library),
        "{{HISTORY_SECTION}}": render_history(data["history"], svg_library),
        "{{WEATHER_SECTION}}": render_weather(data["weather"], svg_library),
        "{{FOOTER_STARS}}": esc(meta.get("footer_stars", "⭐ 📰 ⭐")),
        "{{FOOTER_NOTE}}": esc(
            meta.get(
                "footer_note",
                "Illustrated with embedded artwork — opens cleanly offline in any web browser with zero external downloads!",
            )
        ),
        "{{ARCHIVE_NAV}}": render_archive_nav(
            all_editions, meta["date_iso"], is_archive_page=is_archive_page
        ),
    }

    output = template
    for placeholder, value in replacements.items():
        output = output.replace(placeholder, value)

    leftover = re.findall(r"\{\{[A-Z0-9_]+\}\}", output)
    if leftover:
        raise ValidationError(
            f"Unreplaced template placeholders remaining: {', '.join(sorted(set(leftover)))}"
        )

    return output


# ---------------------------------------------------------------------------
# Strict HTML, CSS, Anchor, ID, and Inline SVG Validation
# ---------------------------------------------------------------------------


class _StrictHTMLValidator(HTMLParser):
    """Checks balanced tags, duplicate IDs, internal # anchors, and external refs."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.stack: list[tuple[str, int, int]] = []
        self.errors: list[str] = []
        self.seen_ids: dict[str, int] = {}
        self.hash_links: list[tuple[str, int, bool]] = []
        self.nav_depth = 0
        self.svg_depth = 0
        self.style_blocks: list[tuple[int, str]] = []
        self._in_style = False
        self._style_start_line = 0
        self._style_buf: list[str] = []
        self.seen_tags: set[str] = set()

    def _record_attrs(self, tag: str, attrs: list[tuple[str, str | None]], line: int) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if "id" in attr_map:
            el_id = attr_map["id"].strip()
            if not el_id:
                self.errors.append(f"Line {line}: empty id attribute on <{tag}>.")
            elif el_id in self.seen_ids:
                self.errors.append(
                    f"Line {line}: duplicate id '{el_id}' (first defined on line {self.seen_ids[el_id]})."
                )
            else:
                self.seen_ids[el_id] = line

        if tag == "a" and "href" in attr_map:
            href = attr_map["href"].strip()
            if href.startswith("#"):
                self.hash_links.append((href[1:], line, self.nav_depth > 0))
            elif re.match(r"^javascript:", href, re.IGNORECASE):
                self.errors.append(f"Line {line}: disallowed javascript: link on <a>.")
            elif re.match(r"^https?://", href, re.IGNORECASE):
                if not href.startswith("https://"):
                    self.errors.append(f"Line {line}: external link should use https:// ({href}).")
                if attr_map.get("target") != "_blank":
                    self.errors.append(f"Line {line}: external link must set target='_blank' ({href}).")
                rel_tokens = set(attr_map.get("rel", "").lower().split())
                if not {"noopener", "noreferrer"}.issubset(rel_tokens):
                    self.errors.append(
                        f"Line {line}: external link must set rel='noopener noreferrer' ({href})."
                    )

        # Check for external image/font/script/stylesheet dependencies.
        for attr_name in ("src", "href"):
            val = attr_map.get(attr_name, "").strip()
            if not val:
                continue
            if tag in ("img", "script", "link", "iframe", "source") and re.match(
                r"^(https?:)?//", val, re.IGNORECASE
            ):
                self.errors.append(
                    f"Line {line}: external dependency not allowed on <{tag} {attr_name}=\"{val}\">."
                )

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        line, col = self.getpos()
        self.seen_tags.add(tag_l)
        self._record_attrs(tag_l, attrs, line)

        if tag_l == "nav":
            self.nav_depth += 1
        if tag_l == "svg":
            self.svg_depth += 1
        if tag_l == "style":
            self._in_style = True
            self._style_start_line = line
            self._style_buf = []

        if self.svg_depth == 0 and tag_l in HTML_VOID_ELEMENTS:
            return
        self.stack.append((tag_l, line, col))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        line, _ = self.getpos()
        self.seen_tags.add(tag_l)
        self._record_attrs(tag_l, attrs, line)

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        line, col = self.getpos()

        if self.svg_depth == 0 and tag_l in HTML_VOID_ELEMENTS:
            self.errors.append(f"Line {line}, col {col}: unexpected closing tag </{tag_l}> for void element.")
            return

        if not self.stack:
            self.errors.append(f"Line {line}, col {col}: unexpected closing tag </{tag_l}> with no open element.")
            return

        open_tag, open_line, open_col = self.stack.pop()
        if open_tag != tag_l:
            self.errors.append(
                f"Line {line}, col {col}: mismatched closing tag </{tag_l}>; "
                f"expected </{open_tag}> (opened at line {open_line}, col {open_col})."
            )

        if tag_l == "nav" and self.nav_depth > 0:
            self.nav_depth -= 1
        if tag_l == "svg" and self.svg_depth > 0:
            self.svg_depth -= 1
        if tag_l == "style" and self._in_style:
            self.style_blocks.append((self._style_start_line, "".join(self._style_buf)))
            self._in_style = False

    def handle_data(self, data: str) -> None:
        if self._in_style:
            self._style_buf.append(data)


def validate_css_braces(css_text: str, start_line: int) -> list[str]:
    """Validate balanced braces, comments, strings, and zero external URLs in CSS."""
    errors: list[str] = []
    i = 0
    n = len(css_text)
    depth = 0
    line = start_line
    in_string: str | None = None
    cleaned_chars: list[str] = []

    while i < n:
        ch = css_text[i]
        nxt = css_text[i + 1] if i + 1 < n else ""

        if ch == "\n":
            line += 1

        if in_string:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_string:
                in_string = None
            i += 1
            continue

        if ch == "/" and nxt == "*":
            end_idx = css_text.find("*/", i + 2)
            if end_idx == -1:
                errors.append(f"Line {line}: unclosed CSS comment '/*'.")
                return errors
            line += css_text[i : end_idx + 2].count("\n")
            i = end_idx + 2
            continue

        if ch in ('"', "'"):
            in_string = ch
            i += 1
            continue

        cleaned_chars.append(ch)
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                errors.append(f"Line {line}: unmatched closing CSS brace '}}'.")
                return errors
        i += 1

    if in_string:
        errors.append(f"Line {line}: unclosed CSS string literal ({in_string}).")
    if depth != 0:
        errors.append(f"CSS block starting at line {start_line} has {depth} unclosed '{{' brace(s).")

    # Check for external font/image imports in CSS.
    if re.search(r"@import\b", css_text, re.IGNORECASE):
        errors.append(f"CSS block starting at line {start_line} contains @import (external dependency).")
    if re.search(r"url\(\s*['\"]?(?:https?:)?//", css_text, re.IGNORECASE):
        errors.append(f"CSS block starting at line {start_line} contains an external url(...) dependency.")

    return errors


def validate_svg_xml(svg_markup: str, label: str) -> list[str]:
    """Strictly parse an <svg> as XML and check width, height, preserveAspectRatio, and text."""
    errors: list[str] = []
    try:
        root = ET.fromstring(svg_markup)
    except ET.ParseError as exc:
        return [f"{label}: invalid XML in <svg>: {exc}"]

    local_tag = root.tag.split("}", 1)[-1]
    if local_tag != "svg":
        errors.append(f"{label}: expected root <svg>, got <{local_tag}>.")
        return errors

    for attr in ("width", "height", "preserveAspectRatio"):
        val = (root.attrib.get(attr) or "").strip()
        if not val:
            errors.append(f"{label}: <svg> is missing required explicit '{attr}' attribute.")

    for dim in ("width", "height"):
        val = (root.attrib.get(dim) or "").strip()
        if val and not re.fullmatch(r"\d+(\.\d+)?", val):
            errors.append(f"{label}: <svg> {dim}='{val}' must be a positive number.")

    # Ensure no emojis appear inside <svg><text> or <tspan>.
    for elem in root.iter():
        elem_tag = elem.tag.split("}", 1)[-1]
        if elem_tag in ("text", "tspan"):
            text_content = "".join(elem.itertext())
            if EMOJI_RE.search(text_content):
                errors.append(
                    f"{label}: emoji found inside <svg><{elem_tag}> ('{text_content.strip()}'). "
                    "Use clean SVG shapes instead of emojis inside <svg><text>."
                )

    return errors


def validate_html_document(html_text: str, doc_label: str) -> dict[str, int]:
    """Run all HTML, CSS, anchor, ID, and inline SVG XML validations."""
    errors: list[str] = []

    if not html_text.lstrip().lower().startswith("<!doctype html>"):
        errors.append("Document must start with <!DOCTYPE html>.")

    parser = _StrictHTMLValidator()
    parser.feed(html_text)
    parser.close()
    errors.extend(parser.errors)

    for open_tag, open_line, open_col in reversed(parser.stack):
        errors.append(f"Unclosed tag <{open_tag}> opened at line {open_line}, col {open_col}.")

    for required_tag in ("html", "head", "body", "nav", "main"):
        if required_tag not in parser.seen_tags:
            errors.append(f"Missing required <{required_tag}> element.")

    # Validate # anchors (nav + all internal links).
    nav_anchor_count = 0
    for target_id, line, in_nav in parser.hash_links:
        if in_nav:
            nav_anchor_count += 1
        if not target_id or target_id not in parser.seen_ids:
            scope = "nav anchor" if in_nav else "anchor"
            errors.append(f"Line {line}: broken {scope} href='#{target_id}' (no matching id).")

    if nav_anchor_count == 0:
        errors.append("No internal #section anchors found inside <nav>.")

    # Validate CSS braces in every <style> block.
    if not parser.style_blocks:
        errors.append("No <style> block found in generated HTML.")
    for start_line, css_text in parser.style_blocks:
        errors.extend(validate_css_braces(css_text, start_line))

    # Extract and strictly parse every inline <svg>...</svg> as XML.
    svg_matches = list(re.finditer(r"<svg\b[^>]*>.*?</svg>", html_text, re.DOTALL | re.IGNORECASE))
    if not svg_matches:
        errors.append("No inline <svg> illustrations found in generated HTML.")

    for idx, match in enumerate(svg_matches, start=1):
        svg_str = match.group(0)
        aria_m = re.search(r'aria-label="([^"]+)"', svg_str)
        desc = f"SVG #{idx}" + (f" ({aria_m.group(1)[:40]})" if aria_m else "")
        errors.extend(validate_svg_xml(svg_str, desc))

    if errors:
        formatted = "\n  - ".join(errors)
        raise ValidationError(f"Validation failed for {doc_label}:\n  - {formatted}")

    return {
        "svg_count": len(svg_matches),
        "id_count": len(parser.seen_ids),
        "nav_anchors": nav_anchor_count,
        "style_blocks": len(parser.style_blocks),
    }


def validate_svg_library(svg_library: dict[str, str]) -> None:
    """Validate every SVG in templates/edition.html so unused templates stay healthy too."""
    errors: list[str] = []
    for key, svg_markup in sorted(svg_library.items()):
        errors.extend(validate_svg_xml(svg_markup, f"Template SVG '{key}'"))
    if errors:
        formatted = "\n  - ".join(errors)
        raise ValidationError(f"Template SVG library validation failed:\n  - {formatted}")


def load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Malformed JSON in {path}: {exc}") from exc


def build_site(specific_edition: Path | None = None) -> None:
    template, svg_library = load_template(TEMPLATE_PATH)
    validate_svg_library(svg_library)

    if specific_edition:
        edition_paths = [specific_edition.resolve()]
    else:
        edition_paths = sorted(EDITIONS_DIR.glob("*.json"))
        if not edition_paths:
            raise ValidationError(f"No edition JSON files found in {EDITIONS_DIR}.")

    loaded_editions: list[tuple[str, Path, dict[str, Any]]] = []
    for path in edition_paths:
        data = load_json(path)
        validate_edition_schema(data, str(path.relative_to(ROOT_DIR)))
        date_iso = data["meta"]["date_iso"]
        loaded_editions.append((date_iso, path, data))

    loaded_editions.sort(key=lambda item: item[0])
    all_edition_meta = [
        (date_iso, data["meta"].get("date_short", date_iso))
        for date_iso, _, data in loaded_editions
    ]

    # Render and validate all outputs in memory BEFORE writing anything to disk.
    pending_writes: list[tuple[Path, str, dict[str, int]]] = []
    for date_iso, _, data in loaded_editions:
        archive_html = render_edition(
            data, template, svg_library, all_edition_meta, is_archive_page=True
        )
        archive_stats = validate_html_document(archive_html, f"docs/archive/{date_iso}.html")
        pending_writes.append((ARCHIVE_DIR / f"{date_iso}.html", archive_html, archive_stats))

    latest_date_iso, latest_path, latest_data = loaded_editions[-1]
    index_html = render_edition(
        latest_data, template, svg_library, all_edition_meta, is_archive_page=False
    )
    index_stats = validate_html_document(index_html, "docs/index.html")
    pending_writes.append((DOCS_DIR / "index.html", index_html, index_stats))

    # Write validated outputs.
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")

    for out_path, content, stats in pending_writes:
        out_path.write_text(content, encoding="utf-8")
        rel = out_path.relative_to(ROOT_DIR)
        print(
            f"[OK] Built & validated {rel} "
            f"(SVGs: {stats['svg_count']}, IDs: {stats['id_count']}, "
            f"nav anchors: {stats['nav_anchors']}, CSS blocks: {stats['style_blocks']})"
        )

    # Keep data/latest.json synced to the latest built edition.
    latest_text = latest_path.read_text(encoding="utf-8")
    if not LATEST_JSON_PATH.exists() or LATEST_JSON_PATH.read_text(encoding="utf-8") != latest_text:
        LATEST_JSON_PATH.write_text(latest_text, encoding="utf-8")
        print(f"[OK] Synced data/latest.json -> {latest_date_iso}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and validate the Kids Times static website into docs/."
    )
    parser.add_argument(
        "--edition",
        type=Path,
        default=None,
        help="Optional path to a single edition JSON file to build.",
    )
    args = parser.parse_args(argv)

    try:
        build_site(specific_edition=args.edition)
    except ValidationError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"[ERROR] File error: {exc}", file=sys.stderr)
        return 1

    print("Kids Times build completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
