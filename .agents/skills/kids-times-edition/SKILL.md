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

### 2. Tiered Subagent Research & Narrative Workflow

Distribute work across models so data collection is fast and parallel while storytelling uses the strongest model:

#### Step 2A — Fast Parallel Collection (`research` subagents on `Model: "flash"`)
Launch **4 parallel `research` subagents** (`TypeName: "research"`, `Model: "flash"`) in one turn, passing each the target date and the recent deduplication list from Step 1:

1. **Top Stories & Science Scout:** Gather verified recent facts, dates, and publisher sources for **Top Stories (2)**, **Science Lab (3)**, and **This Day in History** (matching the edition's month and day).
2. **US & World News Scout:** Gather verified kid-friendly stories and sources for **US News (3)**, **India Edition (2)**, **UK Edition (2)**, and **Good News Bonus (1)**.
3. **Sports Desk Scout:** Gather verified latest updates and sources for **Golden State Warriors**, **San Francisco 49ers**, **India Cricket Team**, and **International Sports** (e.g., chess, football/soccer, tennis, Olympics, athletics).
4. **Weather & Vocabulary Scout:** Gather **today's San Ramon, CA weather only** (high, low, evening temp, rain chance, wind, active Contra Costa NWS alert — no 5-day forecast) plus a fresh **Word of the Week** candidate (unused in recent editions) with pronunciation and origin.

Resolve any temporary search redirect URLs returned by scouts to direct canonical `https://` publisher URLs before writing the JSON (and always use `https://forecast.weather.gov/MapClick.php?lat=37.7799&lon=-121.978` for San Ramon Weather).

#### Step 2B — Kid-Friendly Narrative Synthesis (Primary Intelligent Model)
Once all 4 scouts return, the **primary coordinator (strongest reasoning/writing model)** formulates the raw research into a cohesive, upbeat **Kids Times** narrative written for curious 7–12-year-olds across all 8 sections:

1. **Top Stories (2 featured cards):** Clear, exciting explanations of two big breakthroughs or events.
2. **US News (3 cards + `callout` "Think About It"):** Positive kid-relevant stories + an engaging family discussion question.
3. **Science Lab (3 cards):** Vivid, accurate explanations of cool discoveries in nature, robotics, animals, or space.
4. **World News (India Edition: 2 stories, UK Edition: 2 stories, + `callout` "Good News Bonus"):** Inspiring youth, education, and wildlife wins.
5. **Sports Arena (4 cards + `callout` "Locker Room Question"):** Energetic recaps for **Golden State Warriors**, **San Francisco 49ers**, **India Cricket Team**, and **International Sports**.
6. **Word of the Week:** Fun vocabulary word with `part_of_speech`, phonetic `pronunciation`, kid-friendly `definition`, and 3 `details` cards (`💡 Example Sentence`, `📜 Cool Origin`, `🎯 Mini Challenge`).
7. **This Day in History:** Engaging story for the target month & day with `stamp_prefix`, `year`, `headline`, 2 concise paragraphs, `callout` ("Mind-Blowing Fact"), and verified source link.
8. **San Ramon Weather (Today Only):** Accurate today-only numbers + warm, practical `"🧥 How it feels:"` clothing advice.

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
