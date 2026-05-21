# AW Client Report Portal — V1 demo

A 2-hour cut of the PRD. Single-flow demo: pick a seeded client → fill in this
quarter's balances → see math update live → download SACS + TCC PDFs.

## What's here

- FastAPI app, server-rendered templates (no JS framework)
- SQLite for storage (file lives in `./data/portal.db`)
- WeasyPrint for PDFs — HTML/CSS templates, fixed layout
- One seeded demo client (the Hartleys — married couple, mixed account types)
- All math from the PRD, including the two rules Rebecca was specific about:
  - liabilities are not subtracted from net worth
  - trust is not folded into the non-retirement total

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python seed.py            # creates data/portal.db with one demo client
uvicorn main:app --reload # http://localhost:8000
```

WeasyPrint needs `libpango`/`libcairo` on the host. On Debian/Ubuntu:
`sudo apt-get install -y libpango-1.0-0 libpangoft2-1.0-0`. On macOS:
`brew install pango`. The Dockerfile installs them, so Docker needs no setup.

### Docker

```bash
docker compose up --build   # http://localhost:8000
```

## Deploy

The Dockerfile is the deploy unit. On Railway (the stack default in the PRD):
New Project → Deploy from GitHub repo → pick this repo. Railway builds the
Dockerfile and injects a `PORT` env var, which the container binds to
automatically. Generate a domain under Settings → Networking and it's live.

SQLite runs on the container's disk and `seed.py` re-seeds the demo client on
every boot, so the app works with no extra config. Add a Volume mounted at
`/data` if you want generated reports to survive redeploys (optional).

## What I built vs. what I cut

See `DECISIONS.md`. Short version: I built the end-to-end path that proves the
core value (data entry → math → PDF) and skipped the multi-client CRUD,
Canva export, report history, and auth. None of those are hard — they just
weren't the interesting part.

## Project layout

```
main.py            FastAPI app, routes
db.py              SQLite schema + helpers
calc.py            all the math (SACS + TCC)
pdf_gen.py         WeasyPrint wrapper
seed.py            inserts the Hartleys
templates/         Jinja2 templates
  index.html         client list
  report_form.html   the entry form (the star of the show)
  pdf/sacs.html      SACS PDF template (SVG cashflow diagram)
  pdf/tcc.html       TCC PDF template (net worth chart)
static/            CSS
```
