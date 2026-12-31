---
name: kids-times-edition
description: >-
  Creates, validates, previews, and publishes a new daily Kids Times edition
  (data/editions/YYYY-MM-DD.json and static docs/ site for GitHub Pages).
  Use when the user asks to create, draft, update, or publish today's or the
  next Kids Times edition, or when running on a recurring daily schedule.
---

# Kids Times Daily Edition Workflow

End-to-end runbook for generating, validating, visually checking, and publishing a new **Kids Times** edition in this repository (`yogeshshrivastava/kids-times`).

## Editorial & Technical Guardrails

- **Audience:** Curious kids (~7–12 years old) and families. Keep stories upbeat, factual, easy to understand, and inspiring.
- **100% Self-Contained / Offline-Ready:** Zero external images, fonts, stylesheets, or scripts. All artwork must be inline `<svg>`.
- **Clickable Direct Sources:** Every story, World News Good News Bonus, This Day in History, and San Ramon Weather must include a verified, direct `https://` publisher URL (`source_url` or `sources: [{label, url}]`). **Never** save temporary search redirect URLs (such as `vertexaisearch.cloud.google.com/grounding-api-redirect/...`); resolve to the canonical publisher URL first.
- **San Ramon Weather Rules:** Placed in the full-width bottom `#weather` section. Show **ONLY today's San Ramon, CA weather** plus a kid-friendly `"How it feels"` clothing note (and active Contra Costa County NWS alert if applicable). **Never add a 5-day forecast** (`build.py` rejects forecast keys).
- **SVG Rules:** Every `<svg>` must be valid XML with explicit numeric `width`, `height`, `preserveAspectRatio="xMidYMid meet"`, `viewBox`, `xmlns="http://www.w3.org/2000/svg"`, `role="img"`, `aria-label`, unique `<defs>` IDs, and **zero emojis inside `<svg><text>`**.

---

## Step-by-Step Procedure

### 1. Check Recent Editions & Available Illustrations

Run the helper script to avoid repeating recent stories, Words of the Week, or History milestones, and to see all built-in SVG keys:

```bash
python3 .agents/skills/kids-times-edition/scripts/list_recent.py
```

Determine the target edition date (`YYYY-MM-DD`, defaulting to today's local Pacific date unless the user specifies another date).

### 2. Research Fresh Content & Today's San Ramon Weather

Use live web search (and NWS forecast for San Ramon, CA) to gather verified facts and direct `https://` source links for all 7 sections:

1. **Top Stories (2 featured cards):** Two exciting, verified recent breakthroughs or big kid-friendly news events (science, space, dinosaurs, nature, or inspiring achievements).
2. **US News (3 cards + `callout` "Think About It"):** Positive kid-relevant US stories (kid heroes, health/school wins, heartwarming or playful news).
3. **Science Lab (3 cards):** Fascinating recent discoveries in nature, animals, robotics, space, or inventions.
4. **World News (India Edition: 2 stories, UK Edition: 2 stories, + `callout` "Good News Bonus"):** Inspiring youth awards/education, wildlife comebacks, or community wins.
5. **Word of the Week:** A fun vocabulary word not used in recent editions, with `part_of_speech`, phonetic `pronunciation`, kid-friendly `definition`, and 3 `details` cards (`💡 Example Sentence`, `📜 Cool Origin`, `🎯 Mini Challenge`).
6. **This Day in History:** A notable milestone that happened on the target edition's **month and day**, with `stamp_prefix`, `year`, `headline`, 2 concise paragraphs, `callout` ("Mind-Blowing Fact"), and a verified source link.
7. **San Ramon Weather (Today Only):** Today's high, low, evening temp, rain probability, wind, any active Contra Costa County NWS advisory/watch, a warm kid-friendly `"🧥 How it feels:"` note, and source link `https://forecast.weather.gov/MapClick.php?lat=37.7799&lon=-121.978`.

### 3. Write Edition JSON & Validate Locally

1. Refer to [schema.md](./references/schema.md) for exact field names, allowed badge colors, inline emphasis syntax (`**bold**`, `*italic*`, `***bold italic***`), and illustration options (either a built-in `"illustration"` key from `templates/edition.html` or custom inline `"svg"`).
2. Write `data/editions/YYYY-MM-DD.json`.
3. Build and strictly validate:

```bash
python3 build.py
```

Confirm exit code `0`. `build.py` generates `docs/index.html`, writes `docs/archive/YYYY-MM-DD.html`, syncs `data/latest.json`, and checks balanced HTML tags, unique IDs, valid `#` nav anchors, balanced CSS braces, HTTPS source links, zero external asset dependencies, today-only weather, and XML-valid inline SVGs.

### 4. Visual Preview & QA

1. Start a temporary local HTTP server (`python3 -m http.server 8766 --bind 127.0.0.1 --directory docs`).
2. Inspect `http://127.0.0.1:8766/` in the browser on both **desktop (`1280×900`)** and **mobile (`390×844`)**:
   - Confirm `0` console errors, `0` external network requests, and `0` horizontal overflow on both viewports.
   - Verify all sections, clickable source links, the bottom San Ramon Weather grid, and all inline SVGs render cleanly.
3. Unless the user explicitly requested immediate/unattended publishing, **present a concise summary (headlines, weather, source links, and visual preview) and wait for approval** before publishing to GitHub.

### 5. Publish to GitHub Pages (After Approval or in Auto-Publish Mode)

1. Stop any temporary local preview server.
2. Check `git status -s` and commit all updated files (`data/editions/YYYY-MM-DD.json`, `data/latest.json`, `docs/index.html`, `docs/archive/`, plus `templates/edition.html` if new reusable SVGs were added).
3. Push `main` to `yogeshshrivastava/kids-times`:
   - If plain `git push origin main` works, use it.
   - If plain `git push` prompts for missing macOS Keychain credentials, publish atomically via the authenticated GitHub plugin CLI (`gh api` Git Data API: `/git/trees` → `/git/commits` → `PATCH /git/refs/heads/main`), then sync local `main` with `git fetch origin main && git reset --hard origin/main`.
4. Verify both GitHub Actions workflows complete with `success`:
   - `Validate Kids Times Build`
   - `pages-build-deployment`
5. Report the live links back to the user:
   - Latest: `https://yogeshshrivastava.github.io/kids-times/`
   - Dated archive: `https://yogeshshrivastava.github.io/kids-times/archive/YYYY-MM-DD.html`
