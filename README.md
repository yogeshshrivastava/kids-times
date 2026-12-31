# Kids Times

## Summary

**Kids Times** is a cheerful, illustrated, 100% offline-ready static newspaper for kids. Each edition includes kid-friendly Top Stories, US News, Science Lab, World News (India & UK), Sports (Warriors, 49ers, India Cricket & International), Word of the Week, This Day in History, clickable verified source links for deep dives, and today's San Ramon weather.

- **Live Website:** https://yogeshshrivastava.github.io/kids-times/
- **Archive:** [docs/archive/](docs/archive/)

---

## How to Update Using the Skill

This repository includes the reusable **`kids-times-edition`** agent skill (`.agents/skills/kids-times-edition/SKILL.md`), which handles checking past editions to avoid repeats, researching fresh stories with verified direct source links, fetching today's San Ramon weather, building and validating the site, visually checking desktop & mobile layouts, and publishing to GitHub Pages.

- **Update on-demand in chat (with preview first):**
  > *"Create today's Kids Times edition and show me the preview before publishing."*
- **Update and publish immediately:**
  > *"Create and publish today's Kids Times edition."*
- **Automate daily on a schedule:**
  - Run **`/schedule`** in Antigravity (for example: *"Every morning at 6:30 AM, run the `kids-times-edition` skill to draft today's edition and preview it for my review"* — or auto-publish once validation passes).

---

## Project Structure

```text
kids-times/
├── data/
│   ├── editions/
│   │   └── 2026-12-30.json      # Dated edition content (stories, links, weather)
│   └── latest.json              # Automatically synced copy of the newest edition
├── templates/
│   └── edition.html             # Reusable HTML/CSS template & inline SVG library
├── docs/                        # Generated static site served by GitHub Pages
│   ├── index.html               # Latest edition
│   ├── archive/                 # Dated HTML archive copies
│   └── .nojekyll
├── .agents/skills/
│   └── kids-times-edition/      # Agent skill for creating & publishing editions
├── .github/workflows/
│   └── validate.yml             # CI validation on push/PR
├── build.py                     # Zero-dependency static site builder & validator
├── AGENTS.md                    # Technical build, validation, and deployment guide
├── PLAN.md                      # Phased roadmap (Week 1 laptop → Phase 2 cloud)
└── README.md                    # Project overview
```

*For technical build instructions, validation rules, local preview commands, and GitHub Pages deployment details, see [AGENTS.md](AGENTS.md) and [PLAN.md](PLAN.md).*
