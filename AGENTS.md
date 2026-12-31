# Kids Times — Technical & Agent Guide

Technical reference for agents and maintainers working on **Kids Times** (`yogeshshrivastava/kids-times`). For the end-to-end daily edition procedure, activate the workspace skill at `.agents/skills/kids-times-edition/SKILL.md`.

---

## Core Architecture & Constraints

- **Content vs. Layout:**
  - Edition content lives in dated JSON files under `data/editions/YYYY-MM-DD.json`.
  - `data/latest.json` is automatically synced by `build.py` to match the newest edition.
  - Layout, CSS, and built-in inline SVG illustrations live in `templates/edition.html` (`<template data-svg="...">` blocks inside `SVG_LIBRARY_START` / `SVG_LIBRARY_END`, stripped from final HTML).
- **100% Offline-Ready:** Zero external images, fonts, stylesheets, or scripts. All artwork must be inline `<svg>`. External clickable `<a href="https://...">` source links are allowed and required for deep-dive citations.
- **San Ramon Weather Rules:**
  - Rendered in the full-width bottom `#weather` section (below `#history`, above `<footer>`).
  - Must show **today's San Ramon, CA weather only** plus a kid-friendly `how_it_feels` note (and active Contra Costa NWS alert if any).
  - **No 5-day forecast** (`build.py` rejects `forecast`, `five_day`, `five_day_forecast`, `weekly_forecast`, and `days` keys).
- **SVG Rules:** Every `<svg>` must strictly parse as XML, define explicit numeric `width`, `height`, and `preserveAspectRatio="xMidYMid meet"`, use unique `<defs>` IDs across the rendered document, and contain **zero emojis inside `<svg><text>` or `<tspan>`**.

---

## Build & Validation (`build.py`)

Zero third-party packages required (Python 3 standard library only):

```bash
# Build all editions into docs/archive/, latest into docs/index.html, and sync data/latest.json
python3 build.py

# Build a specific edition JSON only
python3 build.py --edition data/editions/2026-12-30.json
```

### Automated Checks Enforced Before Writing Output
If any check fails, `build.py` exits non-zero without overwriting `docs/`:
1. **Edition Schema:** Required top-level sections, `YYYY-MM-DD` date format, valid `badge_color`, today-only weather guard, valid `illustration` key (or inline `svg`), and `https://` source URLs.
2. **HTML Structure:** `<!DOCTYPE html>`, balanced/closed tags, required landmark elements, no leftover `{{PLACEHOLDER}}` tokens.
3. **IDs & Anchors:** Zero duplicate `id` attributes across HTML + SVG `<defs>`, and every `#anchor` (including all `<nav>` links) resolves to a real `id`.
4. **External Link Safety:** Every external `<a>` uses `https://`, `target="_blank"`, and `rel="noopener noreferrer"`; no `javascript:` links.
5. **CSS Integrity:** Balanced `{}` braces, closed strings/comments, and zero `@import` or external `url(http...)`.
6. **Strict Inline SVG XML:** Parses every `<svg>` via `xml.etree.ElementTree`, checks explicit `width`/`height`/`preserveAspectRatio`, and rejects emoji characters in `<text>`/`<tspan>`.

---

## Local Preview & Visual QA

Open `docs/index.html` directly (works offline) or serve locally:

```bash
python3 -m http.server 8000 --directory docs
```

When visually verifying changes in a browser, check:
- **Desktop (`1280×900`)** and **Mobile (`390×844`)** viewports
- `0` console errors, `0` external network asset requests, and `0` horizontal overflow
- All inline SVGs render with non-zero dimensions and intact aspect ratios
- Bottom `#weather` grid and all clickable `.source-link` citations

---

## Helper Scripts & References

- **Tiered Subagent Model Strategy (defined in `kids-times-edition` skill):**
  - **Collection:** Fan out 4 parallel `research` subagents on `Model: "flash"` (Top Stories/Science/History, US/World News, Sports Desk, San Ramon Weather/Word).
  - **Narrative Synthesis:** Use the primary intelligent model (`inherit` / `pro`) to transform verified facts into a cohesive, age-appropriate kid-friendly narrative (`data/editions/YYYY-MM-DD.json`) and custom SVGs.
  - **Visual QA:** Delegate desktop (`1280×900`) & mobile (`390×844`) inspection to the `browser` subagent on `Model: "flash"`.
- **Deduplication & SVG inventory:**
  ```bash
  python3 .agents/skills/kids-times-edition/scripts/list_recent.py
  ```
- **JSON Schema & SVG sizing reference:** `.agents/skills/kids-times-edition/references/schema.md`
- **Phased Roadmap (Week 1 → Phase 2 Cloud Gemini + GitHub Actions):** `PLAN.md`

---

## GitHub Pages & CI Deployment

- **Repository:** `https://github.com/yogeshshrivastava/kids-times`
- **GitHub Pages Source:** Branch `main`, folder `/docs` (`docs/.nojekyll` disables Jekyll processing)
- **Live Site:** `https://yogeshshrivastava.github.io/kids-times/`
- **CI Workflow:** `.github/workflows/validate.yml` runs `python3 build.py` on every push and pull request to `main`.
- **Publishing:**
  - Standard flow: `git add ... && git commit -m "..." && git push origin main`
  - If plain `git push` prompts for missing macOS Keychain credentials in an agent environment with the authenticated GitHub plugin (`gh`), publish atomically via `gh api` (Git Data API: `POST /git/trees` → `POST /git/commits` → `PATCH /git/refs/heads/main`) and sync locally with `git fetch origin main && git reset --hard origin/main`.
