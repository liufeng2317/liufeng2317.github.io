# Personal Website

This repository hosts the source code and content for the personal website of [Feng Liu](https://liufeng2317.github.io/).

Here you can learn more about my academic work, ongoing projects, and professional background.

## ✏️ Editing content

The homepage is a single Jekyll page (`index.html`) built by GitHub Pages. All text lives in `_data/`:

| File | What it holds |
| --- | --- |
| `_data/profile.yml` | Name, tagline, bio paragraphs, research interests, profile links |
| `_data/news.yml` | Hand-written news (awards, talks…); paper news is generated from Scholar and merged in by date |
| `_data/scholar.json` | **Generated** — publication list synced from Google Scholar (do not edit) |
| `_data/publications.yml` | Hand-curated papers: the featured carousel (order, summary, tags, cover), plus DOI/code/topic overrides for the synced list |
| `_data/projects.yml` | Open-source projects: type, description, links (docs, paper, dataset); star counts load live from GitHub |
| `_data/education.yml`, `_data/honors.yml` | Timeline section |

Styles are in `assets/css/site.css`, the interactive seismogram and other behaviour in `assets/js/site.js`. Fonts are self-hosted in `assets/fonts/`.

### Google Scholar sync

`scripts/sync_scholar.py` fetches the Scholar profile and writes `_data/scholar.json`, adding publication dates and DOIs from arXiv IDs and Crossref; the newest papers also become "Latest news" items. The GitHub Action
`.github/workflows/sync-scholar.yml` runs it daily (and on demand from the Actions tab) and commits only
when something changed. Settings (profile id, name spellings to highlight, hidden titles, topic keywords)
are under `scholar:` in `_config.yml`. If Scholar blocks the request the old data is kept; you can also
run `pip install pyyaml && python3 scripts/sync_scholar.py` locally and commit the result.

Featured-paper cover images are drawn by `scripts/make_covers.py` (see its docstring).

Local preview: `bundle install && bundle exec jekyll serve`, then open http://localhost:4000.


## 📧 Contact

For any inquiries or collaboration opportunities, please contact me at:

Email: fengliu@fas.harvard.edu
