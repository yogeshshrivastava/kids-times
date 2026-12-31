# Kids Times Edition JSON Schema Reference

Each edition lives at `data/editions/YYYY-MM-DD.json`. Look at `data/latest.json` for a complete live example.

## Inline Emphasis Syntax
Body strings (`paragraphs`, `text`, `definition`, `callout.text`, `how_it_feels.text`, `note.text`) are HTML-escaped automatically and support:
- `**bold**` → `<strong>bold</strong>`
- `*italic*` → `<em>italic</em>`
- `***bold italic***` → `<strong><em>bold italic</em></strong>`

## Source Link Fields
Supported on story cards, World News `story` items, `callout`, `history`, and `weather`:
- Single source:
  ```json
  "source": "NASA Space Station Blog (Dec 29, 2026)",
  "source_url": "https://www.nasa.gov/..."
  ```
- Multiple sources:
  ```json
  "sources": [
    { "label": "National Trust", "url": "https://www.nationaltrust.org.uk/..." },
    { "label": "CRT", "url": "https://www.thecrt.co.uk/..." }
  ]
  ```
All URLs must begin with `https://`. `build.py` automatically renders `target="_blank" rel="noopener noreferrer"` and `&nbsp;↗`.

## Badge Colors
Allowed values for `badge_color`: `indigo`, `blue`, `green`, `purple`, `coral`, `teal`, `gold`, `rose`.

## Illustrations
Every story card, World News edition box, Word of the Week, History, and Weather item requires either:
- `"illustration": "<key>"` matching a `<template data-svg="<key>">` in `templates/edition.html`, OR
- `"svg": "<svg width=\"...\" height=\"...\" preserveAspectRatio=\"xMidYMid meet\" viewBox=\"0 0 W H\" xmlns=\"http://www.w3.org/2000/svg\" role=\"img\" aria-label=\"...\">...</svg>"`

Recommended aspect ratios:
- Top Stories: `400x200`
- US News & Science Lab: `320x150`
- World News (India / UK): `380x135`
- Sports Arena (Warriors / 49ers / India Cricket / International): `400x170`
- Word of the Week: `340x120`
- This Day in History: `240x165`
- San Ramon Weather: `280x120`

## Top-Level Structure
- `meta`: `date_iso` (`YYYY-MM-DD`), `date_display`, `date_short`, `edition_pill`, `brand`, `tagline`, `location`, `offline_badge`, `footer_stars`, `footer_note`
- `top_stories`: `icon`, `nav_label`, `title`, `subtitle`, `stories[]`
- `us_news`: `icon`, `nav_label`, `title`, `subtitle`, `stories[]`, optional `callout`
- `science`: `icon`, `nav_label`, `title`, `subtitle`, `stories[]`, optional `callout`
- `world_news`: `icon`, `nav_label`, `title`, `subtitle`, `editions[]` (`key`: `india` or `uk`, `flag`, `title`, `illustration`/`svg`, `stories[]`), optional `callout`
- `sports`: `icon`, `nav_label`, `title`, `subtitle`, `stories[]` (4 cards: Golden State Warriors, San Francisco 49ers, India Cricket Team, International Sports), optional `callout`
- `word_of_week`: `icon`, `nav_label`, `title`, `subtitle`, `illustration`/`svg`, `part_of_speech`, `word`, `pronunciation`, `definition`, `details[]` (`heading`, `text`)
- `history`: `icon`, `nav_label`, `title`, `subtitle`, `illustration`/`svg`, `stamp_prefix`, `year`, `headline`, `paragraphs[]`, optional `callout`, `source`/`source_url`
- `weather`: `icon`, `nav_label`, `title`, `subtitle`, `illustration`/`svg`, `location_label`, `emoji`, `temp_main`, `temp_details`, `conditions[]`, optional `note` (`label`, `text`), `how_it_feels` (`label`, `text`), `source`/`source_url`
  - **Forbidden keys** (today-only rule): `forecast`, `five_day`, `five_day_forecast`, `weekly_forecast`, `days`.
