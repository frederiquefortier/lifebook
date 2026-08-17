# Lifebook

[![tests](https://github.com/frederiquefortier/lifebook/actions/workflows/tests.yml/badge.svg)](https://github.com/frederiquefortier/lifebook/actions/workflows/tests.yml)

**Lifebook turns years of French journals and notes into one queryable SQLite archive, enriches it with local NLP, and renders any date range into a print-ready book.**

The book is just a snapshot; the real product is the archive beneath it, built so the data outlives every tool that touches it.

<!-- Hero media: add as the assets exist. A sample spread or a short capture-to-print clip belongs here. -->
<!-- ![A sample typeset book spread](docs/assets/hero.png) -->
<!-- ![Curation app: entry editor and NLP review panel](docs/assets/app.png) -->

## Highlights

- 🗄️ **One SQLite file holds the entire life archive.** Print, web, and exports all regenerate from it, so no rendered output is ever the original.
- 🤖 **The machine proposes, the author disposes.** Every name, theme, and emotion tag is stamped `model` or `author` and waits in a review queue, so a decade of analysis never quietly becomes fact.
- 📊 **A `health` tag means the same thing in 2044 as in 2024.** Themes and emotions come from closed, versioned vocabularies, so years of entries actually add up.
- 🇫🇷 **Every entry is read in French, on the author's own machine.** Date parsing, NER, and classifier prompts are French-first, and the model that reads entries runs locally, so nothing is approximated through English and no journal text reaches a cloud API.
- 📓 **Built with an AI assistant under written rules, one of which is that it never reads the corpus.** [process.md](docs/01_building/process.md) records which decisions were deliberately kept away from it.

## Overview

Lifebook runs as a one-way pipeline around a single database.

1. Entries are captured in the curation app or imported from the Word and Notion backlog.
2. Python enriches each entry with people, places, themes, and emotions. Everything it writes is a suggestion the author confirms in the app.
3. A chosen date range is exported, typeset in InDesign or Affinity, and printed.

The data only moves forward. A typeset file is never read back into the database, so any volume can be rebuilt years later by re-running the pipeline against the same data.

Where it stands: the schema and the ingestion pass are built and running, with 1164 entries loaded spanning septembre 2018 to juin 2026, about four novels' worth of words, and the corpus grows every week. 1148 of those are taggable; the rest are copied trivia, kept but deliberately never classified ([ADR-028](docs/01_building/decisions.md)). The entity pass has found 2866 named things awaiting triage: 724 people, 625 places, 231 cultural references, and 1286 the model could not type. The theme and emotion classifier is written and tuned against graded samples but has not yet made its full pass. The curation app has a full design spec and no code yet; the export step is after it.

## Problem

Years of personal writing pile up in scattered Word documents and Notion. Turning them into a keepsake book is usually a one-off job that dies with the layout tool it was made in. The tool owns the content, nothing is queryable or analyzable, and the next book starts over.

What's missing is the system underneath the book: something that preserves the writing, analyzes it, and can reproduce a volume for any span. It also has to respect two things most tools ignore. The content is intimate and in French, and it has to stay owned and private rather than sitting in a vendor's cloud.

## Goals

- Centralize all personal writing in one place.
- Preserve it in durable, open formats that stay readable for decades.
- Analyze it automatically: people, places, themes, emotions, statistics.
- Publish any volume (a chosen date range) and reproduce it later from the same data.
- Keep full ownership, local-first, with no mandatory cloud.

## Architecture

`life.db` (SQLite) is the single source of truth, and Python is the only language allowed to write it. The curation app and the publication step are both clients of that file. Two constraints sit underneath the design: the content is private and French, and the schema has to keep working for a lifetime.

```
                 Curation app (React/TipTap + local FastAPI)
                              │ read/write
                              ▼
   Python (import, NLP, stats) ──►  life.db  ──► InDesign / Affinity ──► PDF
                                source of truth         render engine
```

Two writers touch the database, and neither is authoritative. The app writes human-authored data (entries, metadata, people decisions, accept and reject verdicts). Python writes machine-generated data (imported entries, plus tag and entity suggestions the app later confirms). `life.db` is the truth; both are clients.

```
repo/
  README.md  CLAUDE.md  .gitignore
  .github/        CI: lint, types, tests           # built
  docs/           brief, vision, architecture, ADRs, journal
    00_briefing/designs/                           # app map + prompt-to-prototype briefs
  src/
    backend/      pyproject.toml, uv.lock          # the Python project root
      lifebook/
        db/       schema.sql, build, seed, curate  # built
        ingest/   Word + Notion, French dates      # built
        nlp/      names: people/places/culture     # built, corpus pass done
                  themes, emotions, local model    # built, tuned, full pass pending
        demo/     invented corpus, runnable        # built
        stats/ export/ api/                        # planned
      tests/                                       # 158 tests, ingestion-heavy
    frontend/                                      # planned: React/TipTap curation app
    data/{seed,local}/                             # seed CSVs (Git) + life.db (gitignored)
```

### Stack

| Layer | Role | Tech |
|---|---|---|
| Data | Authoritative single-file archive | SQLite (`life.db`) |
| Processing | Import, clean, extract, analyze, export | Python 3.12, spaCy, Qwen 2.5 7B via Ollama, uv |
| Curation app | Write entries, review NLP suggestions | React + TipTap, local FastAPI |
| Publication | Typographic polish for print | InDesign / Affinity Publisher to PDF |

As a result, regenerating a past volume re-runs the pipeline against the same database, and the layout tool never holds anything that can't be reproduced. Full schema in [database.md](docs/01_building/database.md), rationale in the [ADRs](docs/01_building/decisions.md), and the working method, including what was deliberately kept away from the AI assistant, in [process.md](docs/01_building/process.md).

### Try it without the data

The corpus is private, so the repo ships an invented French one that exercises the awkward paths the real backlog has: two eras of date header, an inline day correction, a date range, a re-downloaded duplicate, an NFD filename against an NFC-keyed override, and a letter with no date at all.

```
cd src/backend
uv run python -m lifebook.demo
```

It builds the fixtures, creates a throwaway database from the real schema, imports, and runs the entity pass. The summary is the point: what was deduplicated, what was deferred, and what was held out rather than dropped.

Every push runs the same three checks GitHub does, all from `src/backend/`: `uv run ruff check .`, `uv run mypy`, and `uv run pytest`. All three are green, and the suite reports 158 tests.

## Challenges

- **Eight years of files that drift.** The backlog was written by hand over years, so filenames, numbering, and date headers all changed shape mid-corpus. Letters are classified by how many date headers they hold rather than by their filename, and the numbering is treated as filing rather than data.
- **Text that cannot be placed in time.** Some letters carry no usable date and no amount of parsing will fix them. They are held out to a report and resolved by hand in a small override file, because guessing a date silently corrupts an archive meant to last.
- **Aggregating a decade of fuzzy, first-person text.** Free-form extraction gives labels that can't be compared across years (`career anxiety` one year, `professional stress` the next), so entries are classified against closed, versioned lists instead. Tuning that classifier had to be measured per dimension: forcing the model to quote the passage behind each label cut emotions from 4.2 to 3.2 per entry, and pushed the vaguest theme the wrong way. Later rounds separated the labels a 7B model gets wrong lexically, fixable by deleting one word from a neighbouring definition, from the ones it gets wrong conceptually, which nothing reachable from a prompt fixes ([the numbers](docs/01_building/learnings.md)).
- **Privacy under analysis.** The content is intimate, so the model that reads entries runs locally: Qwen 2.5 7B on Ollama, CPU-only on a laptop with no discrete GPU. Cloud models help build the pipeline but never see the text.
- **A schema that has to last a lifetime.** It stays easy to edit now and switches to additive, numbered migrations the moment it holds irreplaceable data.

These constraints shaped nearly every decision below.

## Key Decisions

Full context, alternatives, and trade-offs live in the [architectural decision records](docs/01_building/decisions.md).

- **One SQLite file is the truth and the renderer is replaceable** ([ADR-001](docs/01_building/decisions.md), [ADR-003](docs/01_building/decisions.md)). The pipeline runs one way into a single portable file. A client/server database would need a server and back up worse for a personal project, and authoring in the layout tool would couple the archive to proprietary software and make volumes impossible to reproduce.
- **A marked quote outranks its position in the text** ([ADR-022](docs/01_building/decisions.md)). Highlights store the sentence itself, with character offsets kept only as a hint. Anchoring by offset alone is the standard approach and silently marks the wrong sentence the first time a paragraph above it is edited.
- **Provenance instead of confidence scores** ([ADR-016](docs/01_building/decisions.md), [ADR-026](docs/01_building/decisions.md)). Every machine-written tag carries `source='model'`, and a review stamp records when the author last looked rather than marking an entry done. Storing a small model's self-reported confidence was rejected as noise dressed up as a number, and a done flag would mean wiping a decade of review to re-run an improved pass.
- **Closed, versioned label lists** ([ADR-005](docs/01_building/decisions.md), [ADR-011](docs/01_building/decisions.md), [ADR-012](docs/01_building/decisions.md)). Themes and emotions are fixed vocabularies, CSV in Git with a runtime copy in the DB. Free-form extraction can't be aggregated across years.
- **Local-first app and a local classifier** ([ADR-006](docs/01_building/decisions.md), [ADR-007](docs/01_building/decisions.md)). Capture, review, and analysis all run offline against French models, so intimate text never reaches a cloud API and nothing is translated on the way in. Ollama keeps the model behind one local endpoint, so swapping Qwen for another French-capable model is a one-line change.

## Future Work

Tracked in [improvements.md](docs/03_planning/improvements.md).

- **Run the classifier over the full corpus**, then work the review queues. The entity pass has already filled the name queue; triaging it is what turns 1164 imported entries into an analyzable archive.
- **Curation app.** The React/TipTap and FastAPI capture-and-review tool. Its screens, and the reasoning behind each, are specified in [docs/00_briefing/designs](docs/00_briefing/designs); none of it is built.
- **Structured artifacts.** Bucketlist, bingo, yearly tops, and abécédaires have schemas but no interface yet ([ADR-019](docs/01_building/decisions.md)).
- **Automated layout and a web renderer.** Generate InDesign-ready exports from Python, and possibly a web edition from the same database.
- **Reproducibility pass.** Parameterize the pipeline by date range and snapshot the environment so any later volume is one scripted run.

## Lessons Learned

- The dangerous bugs were the quiet ones. Three separate ingestion defects deleted prose without raising anything: a regex that swallowed paragraphs containing a common French phrase, a split that dropped everything before the first date header, and a parser that returned zero pages on a blank line. Tests that assert nothing was lost caught what tests asserting correct output could not.
- A label system lives or dies on where the boundaries are drawn, not on the code. Most of the design work went into deciding what a theme actually is, a subject rather than a mood, so each fact has exactly one home. When the classifier over-tagged, the fixes that worked deleted one misleading word from a definition; the rewrites that argued with the model achieved nothing, and over-tagging simply relocated to the next vaguest label rather than going away.
- Machine output needs provenance from the first row written. Adding a `source` column early costs one column; retrofitting it means never knowing which of a decade of tags a human actually agreed with.
- SQLite hides sharp edges that only bite later: foreign keys are off per connection until enabled, there is no native date type, and `updated_at` needs a trigger. A single connection helper is the cleanest place to absorb that.
- Choosing durable formats up front (one open file, CSV seed lists, ISO-8601 dates) is cheap now and pays off decades later, which is exactly when it can't be retrofitted.
