# Kids Times

A clean, self-contained, 100% offline-ready static newspaper for kids. Content lives in dated JSON files, layout and inline SVG artwork live in a reusable template, and a zero-dependency Python script builds and validates the site into `docs/` for free GitHub Pages hosting.

## Project Structure

```text
kids-times/
├── data/
│   ├── editions/
│   │   └── 2026-12-30.json   # Dated edition content
│   └── latest.json           # Automatically synced copy of the newest edition
├── templates/
│   └── edition.html          # Reusable HTML, CSS, and built-in inline SVG library
├── docs/                     # Generated static site (GitHub Pages root)
│   ├── index.html            # Latest edition
│   ├── archive/
│   │   └── 2026-12-30.html   # Dated archive copies
│   └── .nojekyll
├── build.py                  # Static site generator + strict HTML/CSS/SVG validator
└── README.md
```

## Adding a New Edition

1. Copy the latest edition file to a new dated file in `data/editions/`:
   ```bash
   cp data/editions/2026-12-30.json data/editions/2027-01-06.json
   ```
2. Update the JSON fields:
   - `meta.date_iso` (format `YYYY-MM-DD`), `meta.date_display`, `meta.date_short`, and `meta.edition_pill`.
   - Stories in `top_stories`, `us_news`, `science`, `world_news`, `word_of_week`, and `history`.
     - Inline emphasis uses `**bold**`, `*italic*`, and `***bold italic***`.
   - `weather` for **today's San Ramon weather only** plus the kid-friendly `how_it_feels` note (no 5-day forecast).
   - Illustrations: set `"illustration"` to a built-in key from `templates/edition.html` (such as `"weather-sunny-hills"` or `"weather-rainy-hills"`), or provide a custom `"svg": "<svg width=\"...\" height=\"...\" preserveAspectRatio=\"xMidYMid meet\" ...>...</svg>"` directly in the JSON item (no emojis inside `<svg><text>`).

## Building & Validating

Requires Python 3 (no third-party packages):

```bash
python3 build.py
```

This builds `docs/index.html` from the newest edition, writes dated copies into `docs/archive/`, syncs `data/latest.json`, and strictly validates every generated file before writing:
- Balanced, properly closed HTML tags
- Unique `id` attributes (no duplicates)
- Valid `#section` navigation anchors
- Balanced CSS braces and zero external font/image URLs
- Strict XML parsing of every inline `<svg>` with explicit `width`, `height`, `preserveAspectRatio`, and zero emojis inside `<svg><text>`

To build a single specific edition:

```bash
python3 build.py --edition data/editions/2026-12-30.json
```

## Previewing Locally

Open `docs/index.html` directly in any browser, or run Python's built-in local server:

```bash
python3 -m http.server 8000 --directory docs
```

Then visit `http://localhost:8000`.

## Publishing with GitHub Pages

### First-Time Setup (from your laptop)

1. Create a new empty repository on GitHub (e.g., `kids-times`, without initializing a README).
2. In this folder, make your initial commit and push to GitHub:
   ```bash
   git add .
   git commit -m "Initial Kids Times static site (Dec 30, 2026 edition)"
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
3. In your GitHub repo, open **Settings → Pages**.
4. Under **Build and deployment**, set **Source** to **Deploy from a branch**.
5. Select **`main`** and choose **`/docs`** as the folder, then click **Save**.
6. GitHub Pages will publish `docs/index.html` at `https://<your-username>.github.io/<your-repo>/` (with past editions at `/archive/YYYY-MM-DD.html`).

### Daily Publishing Loop (Week 1)

```bash
python3 build.py
git add data/ docs/ templates/
git commit -m "Kids Times edition: YYYY-MM-DD"
git push
```

Every push to `main` is also automatically checked by `.github/workflows/validate.yml`.

## Roadmap & Cloud Automation

See [PLAN.md](PLAN.md) for the phased plan — starting with Week 1 laptop publishing & refinement, followed by Phase 2 daily cloud automation using **Gemini (with Google Search grounding) + GitHub Actions**.
