# Kids Times — Phased Plan & Cloud Automation Architecture

This document tracks the phased rollout of **Kids Times**, starting with a simple laptop-driven Week 1 to dial in editorial quality, then graduating to a hands-off daily cloud pipeline powered by **Gemini + GitHub Actions**.

---

## Phase 1 (Week 1): Laptop Publishing & Editorial Refinement

**Goal:** Publish daily to GitHub Pages from your laptop for the first week, observe what works best for your readers, and refine the template and artwork before automating.

### Daily Workflow (Week 1)
1. Copy the previous day's edition JSON into `data/editions/YYYY-MM-DD.json` and update stories, Word of the Week, This Day in History, and today's San Ramon weather + `"How it feels"` note.
2. Run `python3 build.py` to regenerate `docs/index.html`, `docs/archive/YYYY-MM-DD.html`, and sync `data/latest.json` (with strict HTML/CSS/SVG/weather validation).
3. Preview locally (`python3 -m http.server 8000 --directory docs`).
4. Commit and push to GitHub (`main`), where GitHub Pages serves `/docs` automatically.

### What to Refine During Week 1
- **Editorial voice & reading level:** Tune story length, bolding, callout prompts, and kid-friendly tone.
- **Reusable SVG library (`templates/edition.html`):** Grow the built-in illustration set based on real daily topics (e.g., sunny, partly cloudy, foggy, rainy, windy San Ramon weather; space, dinosaurs, animals, kindness, robotics, sports, India, UK, books, history) so daily builds stay 100% self-contained and crisp.
- **Archive scaling:** Once 5–7 editions exist, add a dedicated `docs/archive/index.html` listing past issues so the footer stays clean.
- **CI Safety Net (already enabled):** `.github/workflows/validate.yml` runs `python3 build.py` on every push and PR to `main`.

---

## Phase 2 (Week 2+): Daily Cloud Automation (Gemini + GitHub Actions)

**Goal:** Move the daily update to the cloud so Kids Times refreshes automatically every morning with minimal effort—while keeping strict editorial and technical guardrails.

### Recommended Architecture

```text
GitHub Actions Daily Cron (e.g. 6:00 AM PT / 13:00 UTC)
   │
   ├──► 1. Deterministic Weather Fetch (api.weather.gov — free, no key)
   │       • Today's San Ramon high/low/rain/wind + Contra Costa alerts
   │       • Maps condition directly to a validated weather SVG key
   │
   ├──► 2. Deduplication Context (local repo files)
   │       • Reads last 7–14 days of data/editions/*.json
   │       • Extracts recent headlines & Words of the Week to avoid repeats
   │
   ├──► 3. Cloud Gemini Agent (scripts/generate_edition.py)
   │       • Calls Gemini API (GEMINI_API_KEY in GitHub Secrets)
   │       • Google Search Grounding enabled for verified, current news
   │       • Structured JSON Output locked to the Kids Times schema
   │       • Writes kid-friendly "How it feels" note from exact NWS numbers
   │       • Picks validated illustration keys from templates/edition.html
   │         (optional custom inline SVG with fallback if validation fails)
   │
   ├──► 4. Strict Validation Gate (python3 build.py)
   │       • Enforces today-only weather (no 5-day forecast)
   │       • Validates balanced HTML tags, unique IDs, # nav anchors,
   │         balanced CSS braces, zero external URLs, and XML-valid SVGs
   │       • If anything fails → workflow fails safely; live site untouched
   │
   └──► 5. GitHub Publish
           • Start safe: opens daily PR (branch: edition/YYYY-MM-DD)
             with headline & weather summary → 1-click Merge publishes
             to GitHub Pages in ~30 seconds
           • Optional later: graduate to auto-merge on green validation
```

### Components to Add in Phase 2
- `scripts/fetch_weather.py` — Deterministic NWS (`api.weather.gov`) fetcher for San Ramon, CA + Contra Costa County alerts.
- `scripts/generate_edition.py` — Cloud Gemini agent using Google Search grounding + Structured JSON output + 14-day repeat guard.
- `.github/workflows/daily-edition.yml` — Scheduled daily workflow (with `workflow_dispatch` for manual on-demand runs) that runs the generator, runs `python3 build.py`, and opens a daily Pull Request.
- **GitHub Secret required:** `GEMINI_API_KEY`.

---

## Optional Future Evolution (Phase 3)
- **Archive index page:** Auto-generate `docs/archive/index.html` grouped by month.
- **100% Google Cloud option:** If richer multi-agent workflows or GCP observability are ever wanted, the same `scripts/generate_edition.py` can be hosted as a **Cloud Run Job** or **Vertex AI Agent Engine / Google ADK** agent triggered by **Cloud Scheduler**.
