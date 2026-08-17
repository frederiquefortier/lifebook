# Ingestion

How existing writings get into `life.db`. This is the unglamorous majority of the work:
getting messy, multi-source history cleanly into the schema. See
[architecture.md](architecture.md) for where this sits and [database.md](database.md)
for the target tables.

## Sources

The writings currently live in two places, in two different shapes:

- **Notion:** already split roughly the way we want (one item per piece), but most
  items lack tags / people / emotions.
- **Word documents in Google Drive:** the bulk, in a denser shape. A numbered entry
  header followed by several dated passages, e.g.

  ```
  Entré #184
  Jeudi, 1 décembre 2022
  Lorem ipsum…

  Vendredi, 2 décembre 2022
  Lorem ipsum…
  ```

Both are imported by Python scripts in the processing layer. After import and
verification, the originals are retired (archived, then removed). `life.db` becomes
the source of truth, and keeping the cloud originals is redundant exposure
([ADR-004](decisions.md)).

### The numbering scheme is just filing
The originals are filed with a manual numbering system (`Lettre 2.0.5`, where `2` = year
2 / 2018, `0` = the monthly birth-calendar grouping, etc.). That scheme is how the
author organized files. It is *not* stored. The DB stores atomic dated entries; the
"month letter by personal year" grouping is reproduced later by filtering on date +
personal time. Don't try to preserve the numbers.

## Two regimes

1. **Backlog (one-time):** the years of existing Word + Notion content. Messy, varied
   formatting, inconsistent date conventions. This is where the hard parsing work is.
2. **Steady-state (ongoing):** new entries created going forward. These come in
   through the [curation app](architecture.md#curation-app--capture--review), not this
   importer. Ingestion is mostly about the backlog.

## Pipeline (backlog)

1. **Extract** raw text per source:
   - Word: a `.docx` is a zip holding `word/document.xml`, so it is read with the standard
     library and no third-party dependency. In-paragraph breaks and tabs are kept so runs on
     either side do not fuse into one word, and a text box's paragraphs are folded into their
     container rather than emitted twice.
   - Notion: a workspace export, one Markdown file per page; the blocks normalize to text.
2. **Delimit & split to one entry per date.** A single Word "Entré #N" with several
   dated passages becomes one `entries` row per date (the atomic rule, see
   [database.md](database.md)). The original entry number is dropped.
3. **Parse dates + precision.** Normalize the varied (French) date formats (e.g. *12
   janvier 2018*) to ISO `DATE` ([ADR-007](decisions.md)) and set `date_precision`
   (`day` / `week` / `month` / `year`): fun facts are often a week, books a month, the
   *fête* a year. A passage written across several days (*1 au 23 novembre 2022*) keeps both
   ends in `entries.end_date` instead of being flattened to its first day
   ([ADR-014](decisions.md)).

   **Nothing is guessed and nothing is dropped.** `entries.date` is NOT NULL, so a letter
   carrying no usable date, and prose sitting above a monthly file's first date header, are
   held out to a report rather than invented or silently lost. The author places them in a
   small TOML override file keyed by filename, which the next run reads
   ([ADR-015](decisions.md)). The key is NFC-normalized, because a file copied off a Mac
   arrives with decomposed accents and would otherwise never match.
4. **Clean.** Strip artifacts (encoding gremlins, stray formatting), keep the content.
5. **Classify entry type / target table.** Map each item to its `entry_type` (`journal`,
   `birthday`, `fun_fact`, `prompt`) or to a structured table (`books`,
   `alphabets`, `bingos`). Often inferable from the source section;
   default to `journal` and refine in the app. The bucketlist is the exception: it is small
   enough to type by hand in the app and has no import pass ([ADR-019](decisions.md)). A named-trip header (*Espagne 2016*) is not
   its own entry: it is a grouping. The place in it (*Espagne*) is a location suggestion for
   the NER pass; the *event* itself is author-created in the app, never machine-tagged (see
   [database.md](database.md#events)).
6. **Load.** Prose → `entries` (`nsfw_level` defaults to 0; tagged later). Structured
   types → their own tables (e.g. a book + its citations).
7. **Stage analysis.** People / place / culture / theme / emotion extraction runs over the
   prose entries as *suggestions* for later human review. Named things come from spaCy NER
   (`fr_core_news_lg`), **all four labels collected**: the label is too unstable to route on,
   so it only votes on a first guess at `kind` and the author corrects it
   ([ADR-021](decisions.md)). There is no `GPE`, that is an English label. Themes and
   emotions come from the classifier. Every suggestion is written with `source = 'model'` and
   finalizes nothing: the app triages names (kind, merges, dismissals) and confirms places on
   the map, stamping `entities_classified_at` on the pass and `names_reviewed_at` on review.
   No confidence score is stored (dropped project-wide, [ADR-016](decisions.md)); provenance
   plus review state carries the same weight ([ADR-018](decisions.md)).


## Names & alias resolution

`names` keeps each named thing once, with alternate spellings in `name_aliases`, so
*Mom / Maman / Danielle* collapse to one record and so do *Ozone / Café Ozone*.

- **Automatic first pass:** every distinct spelling becomes its own `names` row, matched
  case- and accent-folded against known display names and aliases. Nothing is merged by the
  machine, and nothing is dropped: not a name seen once, not a lowercase one, not a word that
  is obviously not a name.
- **Every spelling is kept as an alias**, including the one on display, and the row takes
  whichever is commonest across the corpus. Renaming in the app is therefore safe: the old
  spellings still resolve instead of returning as a new row.
- **Human triage:** the "what is this, and is it the same one?" decisions happen in the
  curation app ([architecture.md](architecture.md#curation-app--capture--review)), not blindly
  in the importer. Setting `kind` moves something between types with one column.
- **Dismissal is permanent.** Deleting junk sets `status = 'dismissed'` and keeps the row, so
  the pass recognises the form and never proposes it again ([ADR-021](decisions.md)).
- **Spans are trimmed and split** before anything is stored, so `texté Zed` is `Zed` and
  `Zed et Ivo` is two rows ([ADR-021](decisions.md)).
- **The queue is ranked by entry count.** After the first full pass over 1151 entries: 2866
  names, 7490 links, 3011 aliases, split 724 person / 625 place / 231 culture / 1286 unknown,
  and 2021 seen exactly once. Unlike the people-only pass, the junk here is *more* frequent
  than the signal (`Ça` leads at 432 entries), so ranking alone does not bury it and
  dismissal is what makes the queue converge.


## Verification before retiring sources

Don't delete the cloud originals until import is checked:
- entry counts reconcile (source vs. `entries`);
- spot-check a sample for content fidelity and correct dates;
- ambiguous-date and unclassified queues are cleared.

Only then archive + remove the Word/Notion originals.

## What the real files settled

These were open until the backlog was actually read. Recorded here because the answers are
what the importer implements ([ADR-013](decisions.md)).

- **The delimiter is the date header, not the filename.** A whole-number `Lettre N.` is the
  year-in-review; every other letter is classified by how many standalone date headers it
  holds: none means it is held out, one makes a single `journal` entry, two or more split into
  one entry per passage. The filename numbering drifted during the hand transfer and is not a
  reliable key.
- **Prose first, structured content later.** Books, alphabets, bingos and yearly tops are
  skipped by this pass and typed in the app, so the importer only ever writes `entries`.
- **A fun fact is its own entry, not part of the day.** For two weeks in autumn 2022 the
  daily entries open with a copied `FFOTD` ("fun fact of the day"), either as a bare header
  with the fact beneath or inline on one line. It splits off as a `fun_fact` entry on the
  same date and the day keeps whatever it actually says; the tagging pass then skips it
  ([ADR-028](decisions.md)). Unlike a recap header it does not swallow the rest of the day.
- **Drive is the spine and Notion barely overlaps it.** Notion per-entry metadata was near
  empty (emotions 0 of 87, tags 6%) and is dropped; only the Notion-only tail from
  2025-11-01 keeps its entries, where the Drive in-body dates have already stopped. Byte-twin
  `(1)/(2)/(3)` re-downloads are deduplicated by body hash.
