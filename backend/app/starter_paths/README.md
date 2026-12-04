# starter_paths

Two ready-made, live learning paths built only from free online resources (YouTube videos and
articles): **Data Engineering** (`data-engineering`) and **SEO Mastery** (`seo-mastery`).

## Run it
Not part of `python -m app.seed` (that is design sample data and never runs in production), so
the tests and e2e databases keep their counts. Run it on purpose, locally or on the server:
```
cd backend && .venv/bin/python -m app.starter_paths
docker compose run --rm api python -m app.starter_paths
```
It prints `imported: data-engineering, seo-mastery`.

## What it writes
- Through the same upsert helpers the sample seeds use: paths, topics, the map (positions and
  trail), levels, outcomes, checklists and resources. No endpoint or table of its own.
- Fields `data` and `marketing`, and the owner trainer `editorial-team`, only when missing; an
  existing field or trainer is never changed.
- Each path is reset to the shipped content on every run (admin edits to these two paths are
  overwritten), so edit them in the content files, or stop running the command.

## Content
- `data_engineering.py`, `seo_mastery.py`: six linear topics each, two or three levels, every
  level with a short summary, hours, outcomes, a checklist and two or three resources.
- `definitions.py`: the shape, plus `video()` and `article()` helpers.
- Every URL was opened and every YouTube id confirmed through oEmbed when written; links rot, so
  re-check them before a big launch. Arabic titles describe the (mostly English) resource.
- Tests: `backend/tests/test_starter_paths.py`.
