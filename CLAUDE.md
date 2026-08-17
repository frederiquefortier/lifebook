# CLAUDE.md

Guidance for AI assistants working in this repository.

## What this is
**Lifebook** is a durable, ownable autobiographical system. The printed book is a
*snapshot* (a "volume" is a chosen date range; cadence undecided); the data and tooling
are the lasting product. Start with the [README](README.md) and the
[vision](docs/00_briefing/inspirations/vision.md).

## Core principle (do not violate)
**The data is the single source of truth.** `life.db` (SQLite) is authoritative. The
layout tool (InDesign / Affinity, or a future web renderer) is a *render engine* only.
The pipeline flows one way: `SQLite → Python → Export → InDesign → PDF`. Never treat a
typeset file as something to import back upstream.

See the [Principles section in vision.md](docs/00_briefing/inspirations/vision.md#principles)
before proposing changes: durability over convenience, full ownership, reproducible
for any date range, privacy first, two clocks (calendar + personal time).

## Architecture
`life.db` (SQLite) is the single source of truth; everything else is a client.
1. **Data.** SQLite `life.db`. Schema in [database.md](docs/01_building/database.md).
2. **Curation app.** Local-first React/TipTap + local FastAPI: write entries, review
   NLP suggestions, people/alias consolidation ([ADR-006](docs/01_building/decisions.md)).
3. **Processing.** Python (spaCy, Transformers, local LLM): import (Word/Notion, see
   [ingestion.md](docs/01_building/ingestion.md)), clean, extract people/themes/emotions, stats, export.
4. **Publication.** InDesign / Affinity Publisher to PDF.

The app and Python are both DB clients; see "who writes what" in
[architecture.md](docs/01_building/architecture.md). Python is the only language that
writes the DB.

## Layout
`src/` holds one sub-project per language: `src/backend/` (Python, with `pyproject.toml`,
`uv.lock` and `tests/`) and `src/frontend/` (the React app, not built yet). `src/data/`
sits beside them: `seed/` in Git, `local/` out of it. The repo root keeps only
`README.md`, `CLAUDE.md`, `.gitignore`, `.github/` and `docs/` ([ADR-029](docs/01_building/decisions.md)).

**Every uv command runs from `src/backend/`**, not the repo root: `cd src/backend` first,
or `uv run --project src/backend ...`.

## Working in the docs (dev journal)
- Before changing direction, check [decisions.md](docs/01_building/decisions.md) (ADRs).
- Log bug fixes in [bugs.md](docs/02_fixing/bugs.md), new concepts in
  [learnings.md](docs/01_building/learnings.md), AI sessions in
  [sessions.md](docs/01_building/sessions.md), and ideas in
  [improvements.md](docs/03_planning/improvements.md).
- Keep each doc in the format defined at the bottom of its file. New entries go at the top,
  newest first, directly below the comment marker.

## Conventions
- Meta-documentation is written in **English**; the **content (entries) is French**, and
  tooling must be French-first: NLP models, date parsing, LLM prompts ([ADR-007](docs/01_building/decisions.md)).
- **Never a real name in Git.** Everything committed (docs, tests, code comments, ADRs,
  demo fixtures) uses pseudonyms. Real measurements are fine and encouraged; the people
  behind them are not identifiable. When adding an example, invent a name rather than
  reaching for one out of the corpus.
- **In Git:** code, scripts, label-list CSVs, schemas, app source, docs. **Out of Git:**
  `life.db` (data), exported PDFs, large files. Back up 3-2-1 (local + cloud + cold);
  **encrypt the cloud copy** ([ADR-004](docs/01_building/decisions.md)).
- Write in a plain, human voice across prose, comments, docstrings, and commits. No em
  dashes; use periods, commas, colons, or parentheses. Avoid the AI tells: "X, not Y"
  antithesis, "it's not just X, it's Y" framing, filler adjectives, and bold scattered
  mid-sentence. Keep comments minimal and factual.
- Docstrings and comments are selective, not automatic. A uniform rationale-laden docstring
  on every function is itself an AI tell. Rules:
  - No docstring on a private helper whose name and signature already say what it does
    (`_iso`, `_fold`, `_fit`). Let it stand bare.
  - Public functions get a one-line summary of *what*. Add a "why" line only when the
    reason is genuinely non-obvious (a constraint, an invariant, a corpus quirk).
  - Do not restate the signature ("Returns an int"). Keep a return note only when it names
    tuple fields the type doesn't (`Return (known, off-list)`).
  - Keep the domain-knowledge comments: format drift, the Notion cutover, NFC/NFD, the
    "never dropped" invariant. Those prove the thinking was human. Cut the rest.
