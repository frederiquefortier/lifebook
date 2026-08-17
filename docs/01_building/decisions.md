# Architectural Decision Records

Document architectural choices with context, alternatives considered, and trade-offs. Check this file before proposing changes that might conflict with past decisions.

<!-- Newest first: a new ADR goes directly below this line. Template at the bottom. -->

### ADR-029: One sub-project per language under `src/` (2026-08-17)

**Context:**
- [ADR-009](#adr-009-repository-layout-one-lifebook-python-package-as-the-sole-db-writer-2026-06-24)
  chose the Python src-layout: `src/` held only the importable package, everything else
  (`data/`, `tests/`, `pyproject.toml`, `frontend/`) sat at the repo root. Twelve entries
  at the root, and `src/` with exactly one child.
- That was the Python convention rather than the stated preference, which was for `src/`
  to hold the project and the root to hold only repo-level files.
- The React app is about to be built. Under ADR-009 it would land at the root as
  `frontend/`, with the FastAPI backend inside `src/lifebook/api/`: the two halves of the
  app in two unrelated places, and nothing in the tree saying why.

**Decision:**
- `src/` holds one sub-project per language, each owning its own manifest and tests, the
  way a .NET solution holds a project per assembly:
  ```
  repo/  README.md  CLAUDE.md  .gitignore  .github/  docs/
         src/backend/   pyproject.toml, uv.lock, .python-version
                        lifebook/{db,ingest,nlp,stats,export,api}/  tests/
         src/frontend/  the React/TipTap app (not built yet)
         src/data/      seed/ (Git) + local/ (gitignored)
  ```
- `src/backend/` is the project folder and `lifebook/` inside it is the package. Python has
  no equivalent of `RootNamespace`, so a directory on `sys.path` is the import name:
  making `backend/` itself the package would mean `from backend.db import connect`, a
  generic name that says nothing about what the code is.
- **All uv commands run from `src/backend/`.** That is where `.venv` lives too.
- `pytest` sets no `pythonpath`. Tests import the editable install rather than the working
  directory, which keeps the one thing the old src-layout bought: a subpackage missing from
  the wheel fails the suite instead of passing locally.

**Alternatives Considered:**
- Keep ADR-009 -> Leaves the app split across `src/lifebook/api/` and a root `frontend/`,
  and leaves a `src/` with a single child.
- Manifest at the repo root, pointing down at `src/backend/lifebook` -> `uv run` works from
  anywhere and CI needs no path flags, but the root keeps `pyproject.toml`, `uv.lock` and
  `.python-version`, which is most of what the move was meant to clear.
- `src/backend/src/lifebook/` -> Preserves the strict src-layout inside the sub-project, at
  the cost of a `src/src` path nobody wants to read.
- Flat layout (`lifebook/` at the root) -> Gives `lifebook/lifebook/db/` repetition, and
  imports resolving from the working directory stop packaging mistakes from failing tests.

**Consequences:**
- The root is 6 entries instead of 12. `.github/` has to stay there for Actions to see it.
- The two halves of the curation app read as siblings, and the language boundary is the
  only directory boundary at the top of `src/`.
- Adding a second Python project later costs nothing: it becomes another folder under
  `src/`, with its own manifest.
- Trade-off: `cd src/backend` before any uv command, and CI carries a
  `working-directory`. Forgetting it gives "no `pyproject.toml` found" rather than
  anything subtle.
- Trade-off: `data/local/` now reads as living under `src/`, though a SQLite file and a
  private corpus are not source. Keeping the root clean was worth the loose naming.
- `db.REPO_ROOT` is gone, replaced by `db.SRC_ROOT`, and `classify.REPORT_DIR` is now
  absolute (derived from `LOCAL_DIR`) instead of relative to the working directory.

---

### ADR-028: Some entry types are kept but never tagged (2026-08-17)

**Context:**
- The Drive letters carry blocks that are not autobiography. `FFOTD` ("fun fact of the day")
  ran at the top of most daily entries for two weeks in autumn 2022: copied trivia, sitting
  inside otherwise ordinary journal days.
- Folded into the day's entry, the trivia reached the classifier and pulled themes out of
  it. `entry_types` already had a `fun_fact` row ("Fait curieux ou marquant noté pour
  lui-même, hors forme de journal") that nothing had ever written to.
- The first attempt simply dropped the trivia at ingest, which contradicts the rule that
  nothing is discarded silently (`_holdout` exists so unplaceable prose is surfaced, never
  deleted).

**Decision:**
- The fun fact becomes **its own entry** on the same date, typed `fun_fact`, alongside the
  journal entry for whatever the day actually says. Both shapes in the source are handled:
  a bare `FFOTD :` header with the fact on the next line, and the fact inline. The marker is
  stripped so the stored content is the fact itself.
- Unlike a recap header, it does not swallow the rest of the day. A day whose only content
  was a fun fact yields no journal entry.
- `classify` skips entry types listed in `UNTAGGED_TYPES` (`fun_fact` today). Themes and
  emotions do not apply to trivia; tagging it invents a subject the entry never had.
- Asked for explicitly by `--entry-id` or `--ids`, such an entry is still processed. An
  explicit request is never second-guessed.

**Alternatives Considered:**
- Drop FFOTD at ingest -> smaller corpus and no type needed, but it deletes content the
  author wrote down, and "kept, ownable, durable" is the whole point of the project.
- Leave them inside the journal entries and let the classifier tag them -> no ingest work,
  but the tags are wrong on ~17 entries and the author pays for it at review time.
- Reuse the recap-block mechanism (`SECTION_HEADER`) -> already exists, but it swallows
  everything until the next date, which would delete the real prose that follows the fact on
  most of those days.

**Consequences:**
- The trivia is kept, findable and correctly typed, and it stops polluting the theme counts.
- `fun_fact` entries keep `tags_classified_at` NULL forever, since the classifier genuinely
  never processes them. Honest under [ADR-016](#adr-016), but any UI that reads NULL as
  "needs work" must filter by type or it will show work that will never be done.
- The rule generalises: `prompt` (question and answer) is the next candidate if it ever gets
  populated, and the decision of what is taggable now lives in one named constant.

---

### ADR-027: Culture shares the yearly-tops vocabulary (2026-08-11)

**Context:**
- `names` holds 231 rows of kind `culture` (books, films, games, brands, restaurants, artists,
  food, institutions) and the design gave them nowhere to live.
- `top_lists` already holds ranked yearly lists of songs, games and books, typed by
  `top_categories`. Both tables are about the same subject and neither knows the other exists.
- Asking what a culture row *is* (a book? a restaurant?) needs a vocabulary, and inventing a
  second one would mean maintaining two lists about one subject and reconciling them forever.

**Decision:**
- A culture name carries an optional category drawn from `top_categories`, the same
  author-managed select-or-add list the yearly tops use. `indéterminé` stays a valid resting
  state; nothing forces the author to type culture at all.
- `top_categories` is to be renamed when the culture screen is built. It will cover
  restaurants and brands as well as songs and games, so the current name is already too narrow.

**Alternatives Considered:**
- A separate `culture_kind` taxonomy -> two vocabularies for one subject, kept in sync by hand.
- Free text -> the aggregation problem [ADR-005](decisions.md) exists to avoid.
- Leaving culture untyped -> workable, but it forecloses the crossing below.

**Consequences:**
- What was ranked and what was written about become one join: mentioned twelve times in 2021
  and ranked second that year; ranked and then never written about again; written about
  constantly and never ranked.
- Adding a category is still typing it once, in the app, with no seed file and no migration.

---

### ADR-026: Review stamps record when the author last looked (2026-08-11)

**Context:**
- `tags_reviewed_at` and `names_reviewed_at` read as done flags, which breaks in three ways: a
  re-run of a pass adds proposals to entries already marked reviewed, editing the prose can
  invalidate tags that were vetted, and a better classifier prompt would otherwise mean
  wiping 1151 stamps to see its output.
- Separately, the review screen conflated jobs that work in different units. Typing a name is
  one decision covering every entry it appears in; vetting a mention or a tag is per entry. A
  single queue with one progress bar cannot describe either honestly.

**Decision:**
- A stamp is a timestamp of the last review, not a boolean. "Needs attention" is derived: any
  `source='model'` row created after the stamp, or `entries.updated_at` past it.
- Name triage needs no stamp of its own. Its state is already `kind_source` flipping from
  `model` to `author`, which is what `v_name_queue` reads.
- Two screens, not tabs. **Le lexique** works by name off `v_name_queue`. **La relecture**
  works by entry. Each states its own denominator and never a blended one, the counting rule
  of [ADR-019](decisions.md).
- The lexique is the recommended order, not a hard gate.

**Alternatives Considered:**
- Clearing the stamp when new proposals arrive -> destroys the record of work already done,
  and one improved pass would erase the whole corpus's review history.
- A `reviewed` boolean -> cannot express "vetted in March, gained two proposals in August",
  which is the normal state of an archive under an improving pipeline.
- One queue with tabs -> what was designed first. Makes dictionary-building and proofreading
  look like one gesture and makes the progress number meaningless.

**Consequences:**
- Re-running a pass is cheap and non-destructive, which is what makes [ADR-023](decisions.md)
  practical.
- Editing an entry surfaces it as *modifié depuis la relecture* with no new column and no
  trigger.
- [ADR-021](decisions.md)'s "one review stamp, not two" is about *mentions inside an entry*.
  It does not cover name triage, and reads as though it might.

---

### ADR-025: A group expands into its members when tagged (2026-08-11)

**Context:**
- `names.kind = 'group'` is a named set of people ("le trio", "la squad D&D"), and the app
  should let the author tag the group and have everyone in it tagged on the entry.
- Membership needed somewhere to live, and the expansion needed a rule: write a row per
  member, or compute presence from membership at query time.

**Decision:**
- One table, `name_members`, group and person both pointing at `names`, with the same
  kind-enforcing triggers `person_relationships` already uses. Membership carries no dates.
- Selecting a group **writes an `entry_names` row per member**, as `author`, editable and
  deletable afterwards.
- The group gets its own `entry_names` row only when the text actually names it. Used as a
  shortcut over prose that names nobody, there is no group row, only the members.

**Alternatives Considered:**
- Deriving presence from membership at query time -> tidier, and wrong twice. It cannot express
  an absent member without storing a negative, which this schema avoids everywhere. And
  editing a group would retroactively rewrite who was in every past entry: the same
  reproducibility failure that makes `person_avatars` append-only ([ADR-003](decisions.md)).
- Dated membership -> unnecessary. Expanding at insert time already froze what was true that
  day, so later membership edits leave history alone.

**Consequences:**
- The trio met and Noémie was not there: delete her row. No special case.
- The reading view needs no special handling. It marks people by matching names and aliases
  against the text, so a member who is not written in the entry simply does not match. The
  mark stays honest about the page while the tag stays honest about who was there.

---

### ADR-024: Sensitivity is an audience filter, not a reader shield (2026-08-11)

**Context:**
- `nsfw_level` and `entry_nsfw_tags` were being designed as protection between the author and
  their own writing: masked previews, sensitive entries withheld from resurfacing.
- That is not what they are for. The author does not need shielding from their own archive.
  The question sensitivity answers is what can safely go into a book someone else will hold.
- Which is what the schema always said: [database.md](database.md) maps every level to a
  *book treatment*, not to a reading behaviour.

**Decision:**
- **Categories decide what is in; the level decides how the book presents what is in.** The
  volume composer scopes by category, because sharing is not a linear scale: printing deuil
  for family and not sexualité is a normal choice and no number orders it. An included entry's
  level then drives its treatment, from no warning to a full warning page.
- No masking anywhere by default. A single *mode privé* toggle, off by default, blurs anything
  above level 0 with a crossed-eye affordance and the categories showing, for when someone
  else can see the screen. That is the only reason blur exists.
- Nothing is withheld from resurfacing.
- The local model proposes both the level and the categories, under the usual provenance
  rules: `source` on `entry_nsfw_tags`, and `nsfw_source` plus a review stamp on `entries`.
  It runs as its own pass, not folded into the theme and emotion classifier.
- It should lean toward over-flagging. Clearing a false flag costs one click; a miss reaches a
  printed book.

**Alternatives Considered:**
- Masking driven by level in every list -> paternalistic, and it makes the app tedious against
  its own content. Level 1 is "sensitive but not graphic" and is probably the common case.
- Withholding level 3 from resurfacing -> designed for a harm the author does not have.
- Folding sensitivity into the existing tag classifier call -> cheaper per entry, but mixing
  objectives degrades all three, and the sensitivity prompt needs re-running alone as it is
  tuned.
- Excluding a single passage rather than a whole entry -> real, and out of scope for v1. When
  it returns, the mechanism is a span anchored in the text, which
  [ADR-022](decisions.md) already builds.

**Consequences:**
- Two volumes over one date range for two audiences becomes free: same years, different
  excluded categories.
- That is the second thing pointing at volumes eventually becoming stored rows, which
  [ADR-022](decisions.md) deferred. Still deferred.
- The classifier prompt must be explicit that a sensitivity category is not a theme. *Deuil*
  and *Santé* exist as themes, `grief` and `mental_health` as categories, and they are not the
  same fact. Left implicit, the model will mirror the themes and half the archive comes back
  flagged.

---

### ADR-023: A dictionary pass after triage, not a second NER run (2026-08-11)

**Context:**
- The first spaCy pass ([ADR-021](decisions.md)) discovers what the corpus names, guessing each
  mention independently. It misses mentions of names it elsewhere found, because the label is
  decided per occurrence.
- Once the lexique is triaged, `names.display_name` plus `name_aliases` is a resolver: a list
  of every spelling that means something known.
- The question was whether to re-run NER over the corpus to recover what it missed.

**Decision:**
- The second pass is deterministic string matching against display names and aliases, not a
  model. Perfect recall on known forms, no inference, cheap enough to re-run after every
  triage session rather than once.
- Matching normalizes case and NFC/NFD and respects word boundaries, since a dictionary match
  is exact by definition and inherits none of NER's tolerance.
- A form belonging to more than one name is proposed and flagged, never asserted. Nothing in
  the sentence says which Rémi it is, and the pass does not get to guess.
- `dismissed` names are never matched.
- New rows land as `source='model'` and surface through the staleness rule: a review stamp
  records when the author last looked, so an entry gains new proposals without losing its
  history.
- Separately, the local model may propose a name's `kind` in the lexique from a few sample
  contexts. `kind_source` stays `model` until the author touches it. This turns the queue from
  2866 blanks into 2866 guesses to confirm or correct.

**Alternatives Considered:**
- Re-running spaCy -> the label is a coin flip per mention, which is the premise of
  [ADR-021](decisions.md). A second run costs a full pass and still misses known names.
- One NER pass and nothing after -> known names stay unfound across the corpus, and triage
  work does not compound.
- Deriving mentions at query time from the alias list instead of writing rows -> editing an
  alias would silently change which entries mention whom, retroactively. Same reproducibility
  failure refused for group expansion and for `person_avatars`.

**Consequences:**
- Triage compounds backwards. Typing one name recovers its missed mentions across eight years,
  which the lexique should show: "retrouvé 41 fois de plus".
- Re-runs need `UNIQUE (entry_id, name_id)` to stay idempotent.
- **Rejected mentions come back.** Rejecting a mention deletes its row and no negative is
  stored ([ADR-016](decisions.md), [ADR-021](decisions.md)), so the next dictionary pass
  re-adds it. Sweeping before proofreading an entry hides most of this. If it becomes a real
  annoyance the fix is a per-mention negative, which amends the no-stored-negatives stance
  rather than extending it. Deliberately not decided here.

---

### ADR-022: Entry highlights, where the quote outranks its position (2026-08-11)

**Context:**
- Not everything in the archive gets printed. The author needs to mark the sentences and
  excerpts worth keeping, and that judgment is the one thing no model can supply.
- `book_citations` already stores the text of a quote from someone else's book. Entries had
  no equivalent for the author's own prose.
- A highlight is a span inside `entries.content`, and `content` gets edited for years after
  the highlight is made. Whatever anchors it has to survive that.
- The volume composer will want to pull specific sentences out of an entry and place them in
  the book. Book design is deferred and is new territory, so nothing about print layout is
  decided here.

**Decision:**
- One table, `entry_highlights`: `entry_id`, `text`, `start_offset`, `end_offset`.
- **The stored `text` is the source of truth.** The offsets are a convenience anchor into the
  stored Markdown, not into rendered output.
- Resolution is derived at read time, never stored. The text still sitting at the offsets
  means the highlight is clean. A single exact match elsewhere in the entry means the prose
  above it shifted, so the app re-anchors silently. Zero matches or several means its
  position is genuinely unknown: the highlight becomes an orphan, still intact and still
  printable, surfaced in the review queue as *citation détachée*.
- No `kind`, no `note`, no `source`. A highlight is author-written by definition, which makes
  it the only dimension in the schema with no model involvement.
- Overlaps are allowed, and a highlight may span paragraphs.
- Where a highlight lands in a book is not stored. A volume stays a date-range filter as
  described in [database.md](database.md).

**Alternatives Considered:**
- Character offsets alone -> the standard approach, and the wrong one here. Editing a
  paragraph above a highlight slides every highlight below it and the app then marks the
  wrong sentence. Silent corruption is the failure mode this project exists to avoid.
- Anchoring into the rendered HTML instead of the Markdown -> couples the data to the current
  renderer, the coupling refused in [ADR-003](decisions.md).
- Storing the resolution status on the row -> a cache that lies the moment the entry is
  edited. Derived counts are already the pattern ([ADR-019](decisions.md)).
- A `kind` column (citation, ouverture, drôle) -> a taxonomy invented before a single book
  exists. If the categories turn out to be real, they are additive later.
- Storing per-volume placement now -> volumes are not stored state, and print requirements
  are unknown. Deferring costs nothing: highlights marked today are all still there when the
  book flow is designed.
- Reusing `book_citations` -> the same shape but a different fact. That table holds someone
  else's writing plus the author's reflection on it; a highlight is the author's own sentence
  and needs no gloss.

**Consequences:**
- A quote keeps saying what it said on the day it was marked, even if the entry is tidied
  years later.
- Drift is visible and repairable instead of silently wrong, and silent re-anchoring is safe
  precisely because the text, not the position, is what gets printed.
- Print treatment stays open. In the app a highlight is a wash on the running text; in the
  book it becomes a pulled quote block or inline brackets, decided at book design.
- The reading view gains a third inline mark alongside people and places, which is what
  drives the *calques* control in the design prompts.
- Pre-cutover, so this lands as a direct edit to `schema.sql` rather than a migration
  ([ADR-010](decisions.md)).

---

### ADR-021: One `names` table, because the NER label is not reliable (2026-08-06)

**Context:**
- [ADR-020](decisions.md) routed entities by their spaCy label: `PER` to `people`, `LOC` to
  `places`, `ORG` and `MISC` discarded. Reading the first queue by hand killed that premise.
- The author noticed Éloi sitting in 3 entries when the raw output had him in 49. Measured
  across the corpus, the label is a coin flip per mention:

  | form | PER | LOC | MISC | truth |
  |---|---:|---:|---:|---|
  | Éloi | 6 | 0 | 83 | person |
  | Rémi | 85 | 0 | 46 | person |
  | Loubie | 0 | 49 | 9 | person |
  | Noémie | 0 | 0 | 13 | person |
  | V2 | 0 | 0 | 52 | person |

  Keeping only `PER` therefore threw away most mentions of people the archive already knew,
  and missed everyone never labelled `PER` at all.
- Discarding `ORG` and `MISC` also threw away something wanted: brands, films, games,
  series, food, institutions. The author asked to keep them as a snapshot of the period.
- Two more defects surfaced in the same reading: 131 spans hold two names (`Zed et Rey`), and
  27 are a role word glued to a name (`papa jérémie`).
- And a requirement the old model could not meet: junk deleted in the app has to stay
  deleted. `Ça` is in 432 entries, so any unreviewed one rebuilds it on the next run.

**Decision:**
- **One `names` table**, with `kind` in `person` | `place` | `culture` | `group` | `unknown`.
  `name_aliases` and `entry_names` replace the per-type pairs. Moving something between
  types is one column, which is what the author asked for and what three tables made
  expensive.
- **The label votes on the first guess, it does not route.** Any `PER` makes it a person,
  else any `LOC` a place, else `ORG` culture, else `unknown`. Not a majority: Éloi is
  MISC 83 to PER 6, and a majority would file him under culture. `MISC` means "no idea", so
  `unknown` is an honest state rather than a failure, and it is where the culture arrives.
- **`kind_source` and `name_source`** (`model` | `author`) mark what the author has settled.
  No pass overwrites either once it is `author`.
- **`status = 'dismissed'` is a tombstone**, and it is a stored negative. The row stays after
  the author deletes the name, so the pass recognises the form and never proposes it again.
  This **revises [ADR-016](decisions.md)**'s "the tables never carry a negative": that rule
  holds for a mention, which is per-entry and covered by the review stamp, but not for a
  name, whose junk-ness is a corpus-wide fact. It is the only negative in the schema.
- **Spans are split** on conjunctions (`et`, `&`, `pis`) and on a leading role word.
  `Zed et Rey` is two people; `Elias & son chum` is `Elias` plus a role phrase left whole
  for the relationship layer; `papa jérémie` is two.
- **And trimmed of the words that came along with the name.** `texté Zed`, `Milo ensemble`
  and `Rémi à la` are one name plus noise, not names. Two signals are needed and neither
  is sufficient alone: part of speech catches the function words (`Ça` is a `PRON` 231 times
  in the corpus), and case catches the rest, because `texté` tags as a `NOUN` in context and
  only "a lowercase word beside a capitalised one is not part of a French name" removes it.
  Lowercase particles that carry surnames (`de`, `van`, `von`) are kept, so `Vincent van
  Gogh` survives, and a span is never emptied: an all-lowercase name keeps its words, and
  pure junk survives to be dismissed by hand rather than vanishing on its own. This is why
  the `morphologizer` and `attribute_ruler` stay in the pipeline; the corpus still runs in
  about 1.5 minutes. Trimming works on whitespace-delimited words rather than tokens, or it
  cuts hyphenated names in half (see [bugs.md](../02_fixing/bugs.md), 2026-08-06).
- **Views (`v_people`, `v_places`, `v_culture`, `v_name_queue`) keep the unified table a
  storage decision**, so the app still asks for people and never writes a `kind` filter.
- **Triggers enforce what the foreign keys cannot**: `person_relationships` and
  `person_avatars` must point at a row whose `kind` is `person`, a person cannot stop being
  one while those rows exist, and coordinates only exist on a place.
- **Merge and split are first-class operations** (`lifebook.db.curate`), because both are
  judgements the pass cannot make. Merging folds rows together, moves their mentions, and
  can keep the dropped spellings as aliases, which is right for a real variant (`bruno` into
  `Bruno`) and wrong for a bad span, since `ensemble` is not a way of writing Milo's name.
  `--drop-aliases` discards them; the mention survives either way, which is the point of
  merging rather than dismissing. Splitting moves chosen mentions onto a new row, since the
  entries are the only evidence for which of two people was meant.
- **A spelling may belong to several rows, and the pass says so instead of guessing.** Two
  people really called Rémi both answer to `Rémi`, and nothing in the text separates
  them. The resolver takes the row with the most mentions, deterministically, and
  `curate conflicts` lists every ambiguous spelling. Naming the new row something else
  removes the ambiguity by construction.

**Alternatives Considered:**
- Keep three tables and add a move operation -> rejected: "move" becomes real code that has
  to re-point every join row and be right, and every consumer keeps three tables in mind.
- Tag brands inside `people` with a kind -> rejected: a `people` row implies a face to draw,
  a relationship and a tile in the mosaic. One forgotten filter and a McFlurry gets an avatar.
- Majority vote on the label -> rejected: files Éloi under culture. See above.
- Feed `MISC` into `people` -> rejected: 1590 forms of mostly junk, and unlike the people
  tail the junk here is *more* frequent than the signal, so ranking would not bury it.
- Delete the row on dismissal -> rejected: it comes straight back. This is the requirement
  that forced a stored negative.

**Consequences:**
- Supersedes most of [ADR-020](decisions.md), a day old. What survives from it: nothing is
  dropped for being rare or lowercase, the row takes its commonest spelling, every spelling
  is kept as an alias, and no geocoding in the pass.
- The first unified pass: 2866 names from 1151 entries, 7490 links, 3011 aliases. 724
  person, 625 place, 231 culture, 1286 unknown. Éloi is 49 entries instead of 3, and span
  trimming removed 418 rows that were a name plus a stray word.
- The triage burden is real and moves to the author: 2021 names appear once. That is the
  deliberate trade for never silently losing a `mamy` or a `Noémie`.
- Ranking no longer suffices on its own. `Ça` leads the queue at 432 entries, so the top is
  junk rather than signal, and dismissal is what makes the queue converge.
- `entries` loses `people_reviewed_at` and `place_reviewed_at` for one `names_reviewed_at`:
  one table, one queue, one stamp.
- The resolver can no longer assume a spelling has one owner. It used to take whichever row
  it read first, which would have sent every future `Rémi` to a coin-flip winner with no
  trace.

---

### ADR-020: Places are a join table, and `people` is a working set (2026-08-06)

> **Largely superseded by ADR-021 the same day**, once the code met the data. The label-based
> routing here is wrong; the working-set model, the no-filtering rule, the commonest-spelling
> naming and the alias handling all carried forward.

**Context:**
- The NER pass specified in [ADR-018](decisions.md) had no code. Writing it forced two
  questions the earlier ADR had assumed away.
- **Places.** `entries.place_id` was a single foreign key, but NER finds every place the
  prose names, and a re-run had nowhere to put a second one. The two things were also being
  conflated: NER extracts places *mentioned*, while `place_id` and the map spread in
  [product.md](../00_briefing/product.md) mean where the author *was*. An entry that says
  "j'aimerais aller au Japon" mentions Japan and happened in a kitchen.
- **People.** `entry_people` needs a `person_id`, so something has to turn a surface string
  into a `people` row. spaCy hands over strings: `Maman`, `Camille`, `Camille-Ève` and `C-E` are
  four strings and possibly one person.

**Decision:**
- **`entry_places(entry_id, place_id, source)`**, an exact mirror of `entry_people`. Drop
  `entries.place_id` and `entries.place_source`; keep `place_reviewed_at` on the entry.
  Several places per entry, rejection deletes the row, no negative is ever stored. Being
  somewhere stops being a stored distinction and becomes the rule applied at review: keep
  the places you were at, delete the ones you only wrote about.
- **`people` is a working set, not a curated list.** The pass creates one row per distinct
  folded surface form and links it `source='model'`. The consolidation queue merges them,
  and merging is what writes `person_aliases`, which then resolves that spelling directly on
  the next run. The alias table becomes a resolver that grows instead of a form to fill in.
- **Nothing is filtered out. Every `PER` span gets a row**, including a name seen once and
  including a lowercase one. Queue relief comes from *ranking* by mention count, never from
  dropping.
- **The row is labelled with the commonest spelling, not the first one.** Creating the row
  from whichever mention came first by date filed the second most-present person in the
  archive under a lowercase variant used 6 times against 197. The pass reads the whole
  corpus, then relabels.
- **`display_name` is the author's field, and `name_source` says whose it is.** `'model'`
  means the pass chose it and a later pass may choose again; `'author'` means it was edited
  in the app and is never overwritten. Same two values as every other provenance column in
  the schema. `places.name_source` mirrors it.
- **Every spelling seen becomes an alias, including the displayed one.** Otherwise renaming
  a person in the app silently breaks resolution: the resolver is built from display names
  and aliases, so relabelling `Val` to `Valentine` would leave `Val` matching nothing and it
  would return as a brand new person on the next pass. Recording all of them makes the
  rename safe and keeps the mention. `place_aliases` mirrors `person_aliases` for the same
  reason, since the map module renames places (`Mtl` to `Montréal`) just as often.
- **`fr_core_news_lg`, and no geocoding.** `places` rows carry a name and null coordinates;
  the map module fills those in at review. The pass stays offline.

**Alternatives Considered:**
- Keep the single `place_id`, filled from body mentions -> rejected: fills the map with
  places never visited, a wrong answer that looks like a right one.
- Keep `place_id`, fill it only from a named-trip header -> rejected: correct but tiny, and
  it leaves every other mention with nowhere to go.
- Keep `place_id` *and* add `entry_places` -> rejected: two mechanisms for one subject, and
  a review UI that has to explain the difference.
- A staging `entity_mentions` table, promoted into `people` by hand -> rejected: keeps
  `people` pristine at the cost of entering every alias as a separate deliberate act, and
  the surface form is already preserved as the auto-created row's `display_name`.
- Skip surface forms seen once corpus-wide -> rejected: silently drops real people, the same
  class of quiet loss as the ingestion defects that deleted prose without raising anything.
- Skip lowercase spans, on the grounds that a French proper noun is capitalised -> **tried,
  measured, rejected.** It looked like a well-formedness rule rather than a frequency one,
  and it removed a fifth of the model's output. Checking what it actually dropped: 163
  distinct forms, 143 of which appear nowhere capitalised. Most are verbs and stray words,
  but `mamy` is in there, written twice in 402,811 words and never with a capital. The
  writing is informal, so case is not a reliable signal of a name, and the rule erased a
  grandmother to remove junk that the ranking already handles.

**Consequences:**
- `people` holds 784 rows after the first pass, of which 540 are mentioned once. It is
  meaningless as a count of "people in my life" until the queue is worked, and that is the
  intended state, not a defect.
- Measured after the first full pass: zero common-word false positives in the top 100 rows
  of the ranked queue, 5 across all 784, and the top 73 rows carry 62% of all mentions. The
  junk sinks on its own, which is what makes ranking a sufficient answer to the tail and why
  no filter is needed.
- `entry_people.person_id` is `ON DELETE RESTRICT`, so rejecting a false positive means
  clearing its join rows first. A wart the consolidation UI has to absorb.
- After the first pass: 811 person aliases across 784 people, 26 of whom are written more
  than one way (`Val` / `val`, `Naïa` / `Naia`). Those are free merges the queue no
  longer has to ask about.
- The app must set `name_source = 'author'` whenever it writes `display_name`, and add the
  new spelling as an alias if it is not one already. Nothing enforces that at the schema
  level; it is a contract the curation app has to keep.
- Two people who share a first name collide into one row, and splitting is much harder than
  merging: it means deciding, entry by entry, which one each mention was. Logged in
  [improvements.md](../03_planning/improvements.md) as an app feature.
- Dropping the columns needed a rebuild rather than an `ALTER`, since SQLite refuses
  `DROP COLUMN` on a column named in a table CHECK. Free now, a migration after the cutover
  ([ADR-010](decisions.md)).

---

### ADR-019: The bucketlist is three tables, and the bingo borrows from it (2026-08-04)

**Context:**
- The bucketlist was a placeholder: `id`, `number`, `text`, `status`, `added_date`,
  `done_date`. Reading the author's actual list against it, the shape was wrong in three
  ways at once.
- The real list holds three different kinds of line. Most are a single goal with a status
  ("Écrire un livre"). Some have named parts that are the point of the item ("Voyager sur
  chaque continent" with a line per continent, including an empty *Afrique :*). Some are a
  count ("m'écrire une lettre par an pendant 10 ans", 8/10). And several completions
  happened more than once: Europe in 2015, 2019, 2020, 2022, 2023, 2024, 2026.
- A prototype (Lovable) suggested seasons, an energy taxonomy and per-item categories. It
  also raised a real question: the yearly bingo and the bucketlist overlap, because a bingo
  cell is sometimes a bucketlist goal being worked on that year.
- The list's counters are handwritten and already stale: the header reads "FAIT : 28 / 97"
  while the add-history runs past id 115.

**Decision:**
- **Three tables.** `bucketlist_items` (the goal), `bucketlist_steps` (its named parts, only
  where they exist), `bucketlist_achievements` (one dated record with a caption, many per
  item or step). See [database.md](database.md#bucketlist).
- **Progress is derived, three ways:** completed steps over total steps, achievement count
  over `target_count`, or plain `status`. No stored percentage, no stored counters.
- **`active` / `completed` / `archived`,** displayed *Retiré*. Nothing is deleted; an
  abandoned goal still shows, differently.
- **The number is the `id`,** auto-assigned and never reused. It is already how the author
  thinks about the list: the add-history is written as id ranges.
- **Every date carries a precision** (`day` | `week` | `month` | `year`), on all three life
  dates of items and steps and on the achievement date. Much of the history is loose
  ("probablement autour du 13 août 2021"), and the existing convention already covers it:
  store the best anchor day, let precision decide what renders.
- **A bingo cell may link to one bucketlist item or one step.** On a linked cell the
  bucketlist row's `completed_date` is the single truth and the cell's `checked_at` is
  ignored, so checking it in either surface writes the same row. `bingos` stays `id`, `year`.
- **Items carry no themes, emotions or events, and no `nsfw_level`.** They are editorial
  artifacts, not entries. An achievement is a line in a list; the sensitive material, if
  any, lives in the letter behind it, which already has its own grading.
- **Hand-curated, no import pass.** ~115 lines, entered in the app.
- **Cut:** seasons, the energy taxonomy, per-item categories, bucketlist-local tags.

**Alternatives Considered:**
- Keep one flat table and encode parts in the text -> rejected: the continents item is
  queryable progress, not prose, and an unreached continent has to exist as a row.
- Make an achievement an `entry` -> rejected: an achievement is a dated caption, not a
  letter. It gets an optional `entry_id` for the times a letter does tell the story.
- Store the counters and the add-history as their own ledger -> rejected: the handwritten
  header already drifted. The id ranges are an input format, typed into `added_date`.
- An `added_date_approx` boolean beside the dates -> rejected once precision went on every
  date; a rough date is a low-precision date.
- Let a linked bingo cell keep its own `checked_at` -> rejected: two stored checkmarks for
  one fact drift.

**Consequences:**
- Two new tables, one rewritten, four new columns on `bingo_cells`. Pre-cutover, so this is
  a direct `schema.sql` edit ([ADR-010](decisions.md)).
- Every counter the book prints is computed at render time and cannot go stale.
- Media on an achievement (the photo behind it) is out of scope for now and is logged in
  [improvements.md](../03_planning/improvements.md).
- Still open, deliberately: whether archived items appear in the printed book.

---

### ADR-018: People and places carry provenance and split review state, not confidence (2026-07-20)

> **Split review superseded by ADR-021 (2026-08-06).** People, places and culture became one
> `names` table, so `people_reviewed_at` and `place_reviewed_at` collapse into a single
> `names_reviewed_at`: one table, one queue, one stamp. The provenance half of this ADR
> stands, and `entry_names.source` carries it.

**Context:**
- spaCy NER runs a first pass over imported prose to suggest people and places (the same
  stage that runs the theme/emotion classifier). See [ingestion.md](ingestion.md).
- The schema had no way to record that a suggestion was machine-made. `entry_people` was
  just `(entry_id, person_id)`, and `entries.place_id` was a bare foreign key, so an
  NER-suggested person or place was indistinguishable from a hand-assigned one, and there
  was no anchor for a review queue.
- [ADR-016](decisions.md) already settled this for theme/emotion tags: a `source` column,
  rejection is deletion, review state on the entry, and no `confidence` (a small model's
  self-report is noise). The question was whether people/places follow the same model, and
  how review state maps given they are vetted in two different app surfaces.

**Decision:**
- **Mirror the ADR-016 provenance model.** Add `entry_people.source` and
  `entries.place_source` (`'model'` | `'author'`). A row/`place_id` means it applies;
  rejecting a suggestion deletes it; `source` is provenance only and never changes. No
  `confidence`, consistent with the tag pass (spaCy's default NER exposes no per-entity
  score anyway).
- **Split review, shared classify.** One `entities_classified_at` marks that the NER pass
  ran (needed because an entry may legitimately name no person and have no place, so absence
  of rows is not proof of work). People and places are confirmed in two separate surfaces
  (the consolidation queue vs the map module), so each keeps its own review stamp:
  `people_reviewed_at`, `place_reviewed_at`.
- **Events stay author-only.** Events are never machine-tagged; a named-trip header yields a
  place suggestion, but the event is author-created in the app ([database.md](database.md#events)).

**Alternatives Considered:**
- Keep `confidence` and gate suggestions on it -> rejected: contradicts ADR-016, and spaCy
  NER gives no usable score.
- One shared `entities_reviewed_at` for people and places -> rejected: a mixed entry would
  stay in one queue until both surfaces are done; the two review UIs are genuinely separate.
- Two full classify/review pairs -> rejected: one NER pass sets both at once, so a second
  classify timestamp is redundant.
- No schema change, treat NER output as plain writes -> rejected: loses the model-vs-author
  distinction and leaves review queues no anchor.

**Consequences:**
- People and places now share one provenance-and-review pattern with tags: one mental model
  across the whole analysis stage.
- Three new nullable columns on `entries` plus one on `entry_people`. Pre-cutover, so the
  change is a direct `schema.sql` edit ([ADR-010](decisions.md)).
- Resume query: `entities_classified_at IS NULL`. People queue:
  `entities_classified_at IS NOT NULL AND people_reviewed_at IS NULL` (same shape for
  places). A re-run replaces only `source='model'` rows on unreviewed entries.

---

### ADR-017: Entry cross-references and quotes, and no répertoire entry type (2026-07-20)

**Context:**
- Répertoires (letters that curate or index other letters, or survey a person, e.g. 3.8,
  4.5) had no home. The deferred item in
  [improvements.md](../03_planning/improvements.md) proposed either a new `repertoire`
  entry type or a dedicated render block, left for the author to decide during the
  special-types pass.
- Stepping back, the need is general: any letter should be able to link to another and
  quote from it. A répertoire is just a letter that does this heavily. That reframes the
  question from "what type is a répertoire" to "how do entries reference and quote each
  other, and where does that relationship live".
- `entries.content` holds prose written in the app's editor, so its storage format is part
  of this question (settled below: Markdown). A cross-reference is a relationship between two rows, and the DB is the single source of
  truth, so the link cannot live only inside prose if it must be queryable and
  integrity-checked.

**Decision:**
- **Cross-references and quotes are a universal entry feature, not a type.** No `repertoire`
  entry type; `entry_types` stays at `journal`, `birthday`, `fun_fact`, `prompt`. A
  répertoire is an ordinary entry that leans on the feature (an overview of other letters,
  or of a person via that person's tag plus references).
- **Editor:** a custom TipTap node, a `letterQuote` block, plus an optional inline
  `letterRef` for a bare link.
- **Serialization stays legible Markdown.** A reference becomes a normal link
  `[label](lettre://<id>)`; a quote becomes a Markdown blockquote holding the excerpt,
  attributed with that link. Opened raw with no app, it still reads as a quote with a
  source.
- **Quotes are frozen.** The excerpt text is copied into the source entry's `content`, with
  the link kept alongside. The words survive edits or deletion of the target; the link
  still resolves the target when it exists.
- **Links target the durable DB `id`,** never the filing number ("3.8", which is just
  filing) nor the render-time letter number ("Lettre #153", computed at build). The author
  picks a letter by title or date in the app; the id is stored under the hood and resolved
  to the current display number at render.
- **Python derives an `entry_references(source_entry_id, target_entry_id, ...)` table** from
  `content` on ingest/save, the same pattern as `entry_themes` / `entry_emotions`
  ([ADR-016]): the prose is the source of truth for the link, the table is a queryable,
  integrity-checked index, not a second source.
- **Content stays Markdown, reinforced by the structured types.** Structure lives in typed
  columns (bingo, goals, abécédaire, tops, books), so `content` never has to express
  structure and stays simple prose. Those tables also scatter small prose fields across the
  schema (book commentary, citations, abécédaire texts, labels) that are naturally plain
  prose; making `content` HTML would leave it the lone non-Markdown prose field and force
  two parse paths in the export. Principle: structured data in typed columns, every prose
  field is Markdown.

**Alternatives Considered:**
- New `repertoire` entry type or dedicated render block -> the link/quote need is general to
  every entry; a type or special render path adds a case for something that is just normal
  prose plus references. Keep only a tag, and only if répertoires must navigate or lay out
  differently, which they do not.
- Live-pulled quotes (store the pointer, resolve the text at render) -> single source of
  truth and never stale, but the raw file stops being self-contained and the quote is empty
  if the target is missing. Rejected for durability; frozen accepts staleness in exchange
  for a legible, standalone file.
- Link and quote as prose only, no derived table -> "which letters point at B" needs a
  full-text scan, integrity is unenforced, and dangling links go undetected. Rejected.
- HTML or ProseMirror JSON for `content` -> JSON is not human-legible, the worst fit for a
  durable archive. HTML round-trips losslessly from TipTap and holds custom nodes trivially,
  but `content` never needs its structural expressiveness (structure is in typed tables) and
  it would be the only non-Markdown prose field in the DB. Rejected, with a flip condition:
  if the custom node's Markdown round-trip proves fragile in a spike, revisit HTML for
  `content` alone.

**Consequences:**
- One general feature powers répertoires and any cross-letter citation; no schema type
  added.
- Raw files stay self-contained and legible; the cross-letter relationship is queryable and
  integrity-checked; one prose format across the whole DB.
- Trade-offs: frozen quotes can drift from their source (a later source range or hash could
  detect it if it matters); the custom node needs a Markdown serialize/parse layer that must
  be built and tested before it is relied on; `lettre://id` links are app-specific, so raw
  Markdown is not fully portable to other writing tools (the frozen text and plain link
  degrade gracefully).
- New `entry_references` table to add to the schema during implementation (pre-cutover, so a
  free edit).
- Resolves the répertoire half of the 2026-07-04 improvements item; prompts already map to
  `prompt` and goal-bilans to the `goals` table.

---

### ADR-016: Tag provenance and review state, and what the join tables don't store (2026-07-17)

**Context:**
- The closed-set classifier ([improvements.md]) is the first thing to write `entry_themes`
  and `entry_emotions`. Both tables were empty, so their shape could still change for free
  ([ADR-010]'s pre-data logic). Designing the writer forced four questions the schema had
  guessed at: what a row means, how a rejected suggestion is represented, and whether the
  guessed `confidence` and `list_version` columns carry real information.
- Going forward the app writes these tables too: an entry you tag by hand was never a
  suggestion. A single `status`-style column conflates *who created a row* with *where it
  stands in review*; those are one question for a hand-tag and two for a model tag.

**Decision:**
- **A row means the tag applies.** Rejecting a suggestion **deletes** the row, so the join
  tables never carry a negative. `source` (`'model'` | `'author'`) records who created it and
  never changes.
- **Review is an act on an entry, not on a tag**, so it lives on `entries`:
  `tags_classified_at` (the classifier has processed it) and `tags_reviewed_at` (the author
  has vetted its tags). The four real states fall out with nothing stored twice: *suggested*
  = `source='model'` + entry unreviewed; *confirmed* = `source='model'` + entry reviewed;
  *rejected* = row deleted; *author* = `source='author'` (true on arrival).
- **Two timestamps, because zero rows is ambiguous.** An entry may legitimately end up with
  no themes and no emotions ([ADR-012] allows zero), so an absence of join rows cannot tell
  you whether the work was done. `tags_classified_at` disambiguates and doubles as the resume
  key; the classifier stamps it even when it found nothing.
- **`confidence` dropped.** A small model's self-reported confidence is not a measurement and
  clusters near 0.9 regardless of correctness. A column earns its place by being filled and
  read; this one would be filled with noise. Review is per-entry (you read the entry anyway),
  so no per-tag number is needed. If a self-consistency vote ever earns it back, a nullable
  column is a one-line re-add.
- **`list_version` dropped.** Its one real question ("was this classified before theme X
  existed?") is answered exactly by `tags_classified_at` vs `themes.created_at`, which also
  degrades correctly for the reword-without-rescope case ([ADR-012]) that an integer version
  would get wrong. Nothing to bump, nothing to drift.
- **`entry_emotions.intensity` kept and filled.** Unlike confidence, intensity is reading
  comprehension ("how strongly does this read?"), which the model is good at, and something
  reads it: `valence × intensity` is the emotional-climate curve. The classifier emits a
  coarse `légère`/`modérée`/`forte`, stored as `0.33`/`0.66`/`1.0`.

**Alternatives Considered:**
- One `status` column with four values -> expressible, but conflates origin and review and
  needs a CHECK to forbid `(author, rejected)`; putting review on the entry makes the illegal
  states unrepresentable.
- Keep `confidence`, ask the model -> a filter built from noise, worse because it looks useful.
- Keep `list_version` from a config row -> a registry to hand-maintain and a judgment call on
  what counts as a new version, for information the timestamps already hold.

**Consequences:**
- Charts filter on `tags_reviewed_at IS NOT NULL` for author-truth; the review queue is
  `tags_classified_at IS NOT NULL AND tags_reviewed_at IS NULL`; resume is
  `tags_classified_at IS NULL`. A re-run replaces only `source='model'` rows on unreviewed
  entries, so confirmations and hand-tags are safe by construction.
- Rejections leave no trace, so the model's precision is not computable from the DB. Accepted:
  the gold-set idea in [improvements.md] is deferred, and real review in the app is the
  measurement anyway.
- These columns changed while the tables were empty (a `schema.sql` edit + rebuild + re-ingest),
  which was still free because no hand-curated data existed yet. See [ADR-010], amended below.

### ADR-015: A manual override layer for letters the parser cannot place (2026-07-04)

**Context:**
- The prose importer classifies each Drive letter by counting its standalone date headers
  (0 / 1 / 2+). A tail of ~20 letters defeats that heuristic, each in a different way:
  - dateless letters (no header at all);
  - year-in-review letters whose date is written messily at the end (`1819 août 2024.`,
    `12... nop 13 août 2020.`), so no header parses;
  - files where the date sits at the *end* of each passage, which the header-then-content
    parser silently misdates by one;
  - répertoires and goal-bilans whose internal date lines get shredded into dozens of bogus
    daily entries;
  - titled two-part letters that need a title attached per section.
  These were held out into a report, and "held out" means never ingested.
- Fixing this in the parser's own heuristics would make the generic classifier fragile: a
  date-at-end rule misfires on ordinary journals, and nothing reliably separates a répertoire
  from a sporadic journal. And baking the private per-letter dates into git-tracked code
  violates the out-of-git privacy rule ([ADR-004]).

**Decision:**
- Add a gitignored `data/local/date_overrides.toml`, keyed by source filename with DD-MM-YYYY
  dates, that the importer consults per file before the automatic classifier. Modes: `whole`
  (one entry at a fixed date, internal headers ignored), `preamble` (the orphan preamble
  becomes its own dated entry, the rest splits normally), `defer_preamble` (drop a leading
  goals block, keep the dailies), `end_dates` (a date header closes the passage *above* it),
  `sections` (split on detected headers and attach given titles), and `skip` (defer the whole
  file to a future special-type pass).
- The overrides are *data* beside `life.db`, not code: the parser stays generic and private
  dates never enter git. Filename lookup is NFC-normalized, because Drive stores some accents
  decomposed (NFD `août`) and others precomposed.

**Alternatives Considered:**
- Extend the parser heuristics (auto date-at-end, auto répertoire detection) -> fragile; a
  trailing-date rule misfires on normal journals, and no signal cleanly flags a répertoire.
- Hardcode a dict in `prose.py` -> puts private journal dates into git-tracked source,
  against the out-of-git rule ([ADR-004]).
- Edit the source `.docx` to insert clean headers -> mutates raw upstream assets; the
  pipeline is one-way and the raw files are read-only.
- Leave them held out -> ~20 real entries (two of them birthday reviews) never ingested, and
  the silently mis-ingested répertoires keep polluting the corpus with bogus dailies.

**Consequences:**
- Every held-out letter resolves (held-out files 20 -> 0); répertoires / goals / prompts are
  explicitly deferred rather than shredded (removed dozens of bogus daily entries).
- Surfaced a real parser bug: end-dated files were misdated by one passage (a St-Valentin
  entry landed on 3 février instead of 14). `end_dates` fixes it; sibling files that are
  start-dated were already correct.
- To keep the module's "nothing is dropped silently" promise at the override layer itself,
  the importer tracks which keys matched and holds out any leftover (a typo, or a name that
  lost the dedup race or is a special), rather than letting that letter fall back to the
  automatic classifier unnoticed. Hand-authored overrides are validated up front and fail
  naming the offending file.
- Trade-off: the overrides file is hand-maintained and lives outside git, so it is backed up
  with `life.db` ([ADR-004]) and must be kept in sync if a source filename changes. The
  deferred specials still need first-class modeling (tracked in
  [improvements.md](../03_planning/improvements.md)).

---

### ADR-014: `entries.end_date` for passages that span a range of days (2026-07-04)

**Context:**
- A few backlog passages are written about a span rather than a day (`1e novembre au 23
  novembre 2022`; `Samedi, 6 mai 2023 au lundi, 15 mai 2023`). Each is one block of
  reflection, so it cannot be split into per-day entries, and the atomic "one entry = one
  date" rule has no single date for it.
- The schema stored only `date` + `date_precision` (day/week/month/year). We are
  pre-cutover ([ADR-010]), so a schema change is a free edit now and a migration later.

**Decision:**
- Add a nullable `entries.end_date` (TEXT ISO date) with
  `CHECK (end_date IS NULL OR (end_date GLOB '????-??-??' AND end_date >= date))`. A ranged
  passage stores the start in `date` and the end in `end_date`; every other entry leaves it
  null (a single-dated entry).
- `date_precision` stays orthogonal: it says how precise the anchor date is; `end_date`
  says whether the entry spans. A consumer may treat a null `end_date` as a single date.
- `13(14) août 2021` (a letter begun the 13th, finished the 14th) resolves to the start day
  (13) with no `end_date`; only explicit `X au Y` ranges get one.

**Alternatives Considered:**
- Start date + coarser precision (week/month) -> loses the exact end and fits badly
  (`1-23 nov` is neither a clean week nor a month).
- Start date, day precision (treat like `13(14)`) -> a 23-day span then looks identical to
  a single day.
- Hold the ~2 ranges out for manual entry -> avoids the model, but the author chose to
  represent them faithfully while the change is free.

**Consequences:**
- The 2 spanning passages are captured without losing the span; the "capture detail you
  cannot recover later" principle ([ADR-011]) holds.
- One nullable column to carry in `schema.sql`, the importer, and `database.md`; the range
  parser inherits the month/year of the left endpoint from the right.
- Trade-off: consumers that care about spans must read `end_date`; those that do not can
  ignore it.

---

### ADR-013: Backlog ingestion: Drive is the spine, prose first (2026-07-04)

**Context:**
- The backlog lives in two overlapping places: Word `.docx` in Google Drive (the fuller
  original, ~101 unique letters) and a Notion "Journals" template (a hand-curated but
  partial subset). The author had begun transferring Drive to Notion by hand, renumbering
  along the way. A strategy was needed before writing the importer: which source is
  authoritative, and how to avoid importing the same content twice.

**Decision:**
- **Drive is the spine** for entry bodies and dates. Drive letters carry their own French
  dates in-body, so Notion is not needed for dating.
- **Notion per-entry metadata is dropped.** Coverage is near-empty (emotions 0/87, tags 6%,
  people 64%, all re-derivable later by the classifier). Matching Notion to Drive to salvage
  it would be costly (the renumbering makes the `Lettre N.x` number an unreliable join key)
  for almost no gain.
- **Keep only the Notion-only tail:** entries dated >= 2025-11-01 in the Lettres journal (14
  letters typed straight into Notion). Drive prose ends 2025-08-16, so the two sources meet
  at a clean seam and no cross-source dedup is required. Recent Bingo/Abécédaire Notion pages
  are specials, excluded here.
- **First pass is prose only:** no people, emotions, tags, or structured specials (bingo,
  abécédaire, music tops, bucketlist; the "poésie" file is a compilation of other letters and
  is ignored). Later passes handle those.
- **Within-Drive duplicates** (byte-twin `(1)/(2)/(3)` downloads) are removed by hashing the
  body text, not by filename.
- **Date-less letters are held out, not guessed** (`entries.date` is NOT NULL): reported to a
  CSV for manual dating. Prose that appears before the first date header of a monthly file
  (often a continuation of the previous month's last entry) is held out the same way, never
  silently dropped.
- **Provenance is kept.** Each imported entry records its originating file or Notion page in
  the nullable `entries.source`, so the one-way import stays verifiable against the originals
  before they are retired ([ADR-004]). App-created entries leave it null.

**Alternatives Considered:**
- Notion as the spine -> its subset misses the untransferred majority and its bodies are no
  richer; only its dates and the Personnes list have value.
- Match Notion to Drive to merge metadata -> expensive fuzzy matching (renumbered, sometimes
  edited) for metadata that is 0 to 6% populated.
- Union both fully as separate entries and dedup by hand -> unnecessary once the seam is shown
  to be clean; the tail is only 14 entries.
- Infer missing dates from the filing numbers -> the numbering is "just filing"
  ([ingestion.md](ingestion.md)) and guessing dates corrupts a lifetime archive.

**Consequences:**
- One authoritative source for bodies, hand-work reused only for the recent tail, and no
  double-import (guaranteed by the date seam). ~1224 prose entries in pass 1; 8 held out;
  specials and people deferred.
- Trade-off: Notion's hand-tagged people are not reused now; the classifier re-derives people
  later. The Personnes list (75 people, de-aliased, with relationships) is noted for the
  deferred people pass.

---

### ADR-012: Themes: frozen, full-life, append-only, no `other` (2026-06-25)

**Context:**
- Seeding `data/seed/themes.csv` forced the question of what the theme list *is*. ADR-005
  framed it as a provisional starter set, bootstrapped from a corpus sample and then
  frozen, kept honest over time by versioned growth and an `other` escape hatch.
- Reviewing the starter set surfaced a different intent: the author would rather settle a
  stable, full-life set now, anticipating the whole arc of a life (including themes that
  may go unused for years or never), than discover it from an early, unrepresentative slice
  of writing. A stable axis set makes decade-over-decade aggregation trivially honest.
- The starter set also leaked across dimensions and within itself (an `emotions` theme
  duplicating the emotions dimension; `gratitude` already an emotion; `reflections` and
  `daily-life` describing a *mode* or a *significance level* rather than a subject; a fuzzy
  introspection cluster `identity`/`mindset`/`reflections`/`meaning` that co-fired).

**Decision:**
- **Definition (the gate).** A theme is an *aboutness*: a subject an entry is *about*.
  Not a mode of writing (`reflections`), not a significance level (`daily-life`), not a
  feeling (those are the emotions dimension, ADR-011). Each theme owns a slice no other theme
  or dimension owns. Every candidate must pass this test before entering the list.
- **Frozen meanings, append-only.** A theme's `slug` and meaning are immutable once set.
  A 2024 `health` tag must mean the same thing in 2044. The list may only grow by appending
  a genuinely new life-domain; existing meanings are never redrawn or deleted. Definitions
  may be *worded* more clearly without changing scope. (Amended by ADR-016: the append is
  tracked by `themes.created_at` vs `entries.tags_classified_at`, not a `list_version`
  stamp, which is dropped. The two dates answer "was this entry classified before theme X
  existed?" exactly, and a reword leaves `created_at` untouched, which is the correct
  behaviour a version integer would have muddied.)
- **Full-life, anticipated now.** The list is built for a whole life up front rather than
  bootstrapped from a corpus sample. Unused themes are acceptable and expected; mis-bounded ones are not,
  because the freeze makes a bad boundary permanent.
- **No `other`.** ADR-005's uncategorized escape hatch is dropped. An entry that fits no theme
  simply carries no theme: `entry_themes` is many-to-many, so zero rows is the natural,
  honest representation. Consequence for the pipeline: the classifier must be allowed to emit
  *zero* themes and must never be built to force a pick. (The "confidence gating" that once
  qualified this is dropped per ADR-016; the zero-themes rule itself stands.)
- **The list (21).** `identity`, `meaning`, `spirituality`, `family`, `parenting`, `love`,
  `sexuality`, `friendship`, `society`, `work`, `direction`, `learning`, `creativity`,
  `leisure`, `health`, `body`, `habits`, `finance`, `travel`, `home`, `grief`. Cross-dimension
  slug overlap is allowed: `grief` is both a theme and an nsfw tag because nsfw is an orthogonal
  *sensitivity* axis rather than a competing subject.

**Alternatives Considered:**
- Bootstrap-then-freeze with versioned growth + `other` (ADR-005 as written) -> Defers the
  hard boundary work to an early, unrepresentative corpus slice and leans on `other` as a
  crutch; the author prefers to anticipate the full arc now and let unfitting entries stay
  untagged.
- A free-form / open theme list -> The typo/synonym rot ADR-005 exists to prevent.
- Keep the fuzzy starter set (`emotions`, `reflections`, `daily-life`, the introspection four)
  -> Themes that co-fire on most entries aggregate to noise; they fail the aboutness gate.

**Consequences:**
- One stable, full-life axis set; decade-over-decade theme charts are honest by construction.
- The aboutness gate + frozen meanings keep boundaries clean and comparable for a lifetime.
- This amends ADR-005: bootstrap-then-freeze, versioned-growth-as-the-plan, and the `other`
  hatch are superseded by frozen/append-only/full-life/no-`other`. ADR-005's mechanics that
  still hold (closed list, `list_version`, CSV-is-source / DB-is-runtime-copy) are unchanged.
- Trade-off: the author must get the full-life boundaries right *now*; a missing domain can
  only be appended later, never carved out of an existing theme's frozen meaning.

---

### ADR-011: Emotions  2-D mood meter, 9-family wheel, and "love is not an emotion" (2026-06-25)

**Context:**
- Seeding `data/seed/emotions.csv` forced three latent decisions: how rich the discrete
  emotion list should be, how it feeds the "emotional climate" graph, and where the line
  sits between an *emotion* and the other entry dimensions (people, themes, events).
- ADR-005 anchored each emotion with valence only and explicitly dropped arousal.
  That collapses calm-vs-energetic states at the same valence (`serenity` ≈ `excitement`
  on the curve) and, grouped by Ekman-style families, renders the *pleasant* side as one
  flat block against a finely-split *unpleasant* side (Ekman is negativity-biased).
- The seed list also mislabeled `love` as an emotion ("Amour"), conflating three
  different things that already have homes in the schema.

**Decision:**
- **2-D mood meter.** Add an `arousal REAL` (0..1, calm..activated) column alongside
  `valence` (−1..+1). The pair places each emotion on the valence×arousal plane; the
  continuous curve still uses `valence` × per-entry `intensity`, with `arousal` available
  for energy-aware views. (Done now, pre-data, per ADR-010; post-cutover it would be a
  migration.)
- **35 emotions in a 9-family wheel.** Slugs are English nouns (matching the doc's own
  examples and resolving an adjective/noun drift); `name`/`definition` stay French-first
  (ADR-007). A `family TEXT` column groups the 35 into 9 families: `joy`, `tenderness`,
  `serenity` (3 pleasant) · `sadness`, `anger`, `fear`, `disgust`, `shame` (5 unpleasant) ·
  `surprise` (neutral), each named after its prototype emotion. Splitting the pleasant
  side into three matches the unpleasant side's granularity, so good times are as legible
  as hard times on a grouped chart.
- **"Love is not an emotion."** Drop `love`/Amour as both an emotion and a family. Its three
  senses are routed to where they belong: the *felt warmth* is the `affection` emotion
  (family `tenderness`); the *bond* is `people` + relationship_type; love *as a subject* is
  the existing `love` theme (`themes.csv`). The same "who / felt / about / which
  happening" test keeps people, emotions, themes, and events from bleeding into each other
  (notably: "Suisse 2026" is an event, "voyage" is a theme; no free-form tags).
- Values (valence/arousal/family) are re-tunable: `seed_labels.py` upserts them by `slug`
  on every re-seed, so only slug changes are costly.

**Alternatives Considered:**
- Keep valence-only (ADR-005) -> Loses the calm/energetic axis permanently after data
  exists; the cheap moment to add arousal is now.
- A literal textbook wheel (Plutchik-8 / Ekman-6) -> `trust`/`disgust`/`anticipation` fit a
  French memoir poorly, and both lump `love` into `joy`; love/connection is a primary
  storyline of an autobiography and earns its own family register.
- Shrink the list to ~10 "big" emotions for a simpler graph -> Permanently lossy; you can
  aggregate 35→9 for display but never recover `nostalgia`/`regret`/`relief` after the fact.
  Capture granularity ≠ display granularity.
- A free-form `tags` dimension -> Reintroduces the typo/synonym rot that closed `themes` +
  dated `events` exist to prevent.

**Consequences:**
- The climate graph gains an energy axis and a balanced family rollup; the discrete list is
  rich enough for a memoir without flattening the positive side.
- Clean dimensional boundaries: each fact (who / felt / about / which happening) has exactly
  one home, so the classifier and the author aren't choosing between overlapping systems.
- Trade-off: the classifier must emit `arousal` as well as `valence`, and the family
  taxonomy is one more curated column to keep coherent as the list evolves.

---

### ADR-010: Deferred schema migrations with a first-ingestion cutover (2026-06-24)

**Context:**
- The schema will evolve over a lifetime. While `life.db` holds no real data, the cheapest
  way to change it is to edit `schema.sql` and rebuild. Once it holds irreplaceable
  entries, that's destructive: changes must be additive and applied in place.

**Decision:**
- `schema.sql` is the authoritative baseline; the DB stamps `PRAGMA user_version = 1`.
- **Pre-data phase (now):** edit `schema.sql` freely and rebuild with `build_db --force`.
- **Cutover:** the first *irreplaceable* data freezes `schema.sql`. From then on,
  schema changes are additive, numbered SQL migrations (`migrations/0002_*.sql`, …),
  each bumping `user_version`; `schema.sql` is never destructively edited again.
- No migration framework is adopted yet (Alembic is SQLAlchemy-oriented; we use raw
  `sqlite3`). A lightweight runner is added at cutover.

**Amendment (2026-07-17, with ADR-016):** the cutover trigger was written as "the first
real ingestion of entries," but this ADR's own Context ties the freeze to *irreplaceable*
data, and imported entries are not that: every non-empty table in `life.db` regenerates
from Git (`schema.sql`, the seed CSVs) plus `data/local/` (the assets and
`date_overrides.toml`). What can't be regenerated is **hand-curation**: confirmed tags,
merged people, entries written in the app. So the real cutover is the first such act, which
needs the curation app ([ADR-006]) that does not exist yet. Until then we are still
pre-data: the ADR-016 tag-schema change was applied by editing `schema.sql`, rebuilding, and
re-ingesting. The migration runner is built at the true cutover, not before.

**Alternatives Considered:**
- Stand up migrations from day one -> Structure before it's needed; slows iteration while
  the schema is still churning and there's nothing to lose.
- Alembic now -> Heavy ORM dependency for a raw-`sqlite3` project.

**Consequences:**
- Fast iteration now, safety later, with a clearly defined switch-over moment.
- Trade-off: the discipline of "never `--force` once data exists" must be remembered
  (the `build_db` refuse-unless-`--force` guard backs it up).

---

### ADR-009: Repository layout: one `lifebook` Python package as the sole DB writer (2026-06-24)

> **Layout superseded by [ADR-029](#adr-029-one-sub-project-per-language-under-src-2026-08-17)
> (2026-08-17).** What survives: one `lifebook` package is still the sole DB writer, the
> FastAPI backend still lives inside it as `api/`, and the frontend is still the one
> separate non-Python piece. What changed: where the directories sit.

**Context:**
- Code is starting. ADR-006 establishes that Python is the only language that writes
  `life.db` and that the curation app's FastAPI backend *reuses* the processing layer.
  The layout should encode that, not fight it.

**Decision:**
- Use the src-layout: `pyproject.toml` at the repo root, and `src/` holding *only*
  the importable Python package. A single package `lifebook` is the only DB writer;
  its subpackages are `db` (schema, build/seed, the shared `connect()` helper), and
  (built later) `ingest`, `nlp`, `stats`, `export`, `api` (the FastAPI backend, *inside*
  the package so it imports the pipeline directly).
- The React/TipTap frontend is the one separate, non-Python piece: `frontend/` at
  the repo root.
- Non-code assets live at the repo root, not under `src/`: seed CSVs in `data/seed/`
  (Git source of truth, ADR-005); all gitignored machine-local private state in
  `data/local/` (ADR-004): the `config.toml` inputs and `life.db` itself
  (`data/local/life.db`).
- Layout sketch:
  ```
  repo/  pyproject.toml  README.md  .gitignore  docs/
         src/lifebook/{db,ingest,nlp,stats,export,api}/
         frontend/   data/{seed,local}/   tests/
  ```

**Why src-layout (vs flat-layout):** keeping `src/` thin (package-only) means the code
can't be imported from the working directory by accident (tests run against the
*installed* package, catching packaging mistakes), and it avoids the repo-dir/package
name repetition (`lifebook/lifebook/`) that a flat layout would produce.

**Alternatives Considered:**
- Split `db/` + `pipeline/` + `app/{backend,frontend}` -> The backend reuses the
  pipeline, so it would import across sibling top-level dirs; a single package is cleaner
  and avoids interpreter/import friction for a Python newcomer.
- Flat `src/` (schema/scripts/data) -> Fine short-term but doesn't express the
  package-vs-frontend boundary that's coming.

**Consequences:**
- Clean imports, one `pyproject.toml`, one DB-writing package; the only language boundary
  (Python vs JS) is also the only directory boundary that matters.
- Trade-off: a tighter coupling of backend and pipeline (by design, they share the DB
  layer).

---

### ADR-008: Python tooling: uv, pinned to Python 3.12 (2026-06-24)

**Context:**
- The project needs a reproducible Python environment, runnable by someone new to Python,
  on a Windows machine where `python` resolves to a stray 2.7 and only `py` finds 3.11.
  That interpreter ambiguity is the classic beginner foot-gun.

**Decision:**
- Use uv for environment + dependency management. uv pins the interpreter
  (`.python-version`) and `uv run` always uses the right one: no venv-activation ritual,
  no "which Python" confusion. It writes standard `pyproject.toml`, so there's no lock-in.
- Pin Python 3.12 (uv fetches it): modern, with mature wheel support across the
  spaCy / transformers / numpy stack the NLP steps will need, avoiding 3.13's bleeding-edge
  wheel gaps.
- The data-layer foundation has no runtime dependencies (stdlib `sqlite3` / `csv` /
  `tomllib`); `pytest` is a dev dependency-group only.

**Alternatives Considered:**
- venv + pip -> Works and is universal, but re-exposes the interpreter-ambiguity foot-gun
  this machine already demonstrates.
- Poetry -> Heavier, slower resolver; uv covers the same ground faster.
- Python 3.11 (already installed) / 3.13 (newest) -> 3.11 ages out sooner; 3.13 risks
  ML-wheel gaps when the NLP work starts.

**Consequences:**
- One fast tool handles interpreter, venv, and deps reproducibly; trivial onboarding
  (`uv sync`, `uv run …`).
- Trade-off: uv is a newer tool, so some web answers still assume pip, mitigated by uv's
  standard-file output and pip-compatibility.

---

### ADR-007: Content is French: tooling must be French-first (2026-06-24)

**Context:**
- The writings are in French (and so are book features like *mot de l'année* and
  *abécédaire*). Defaults in most NLP/LLM tooling are English-first, which would
  silently degrade quality on French text.

**Decision:**
- Treat French as the primary content language end-to-end:
  - **Ingestion** parses French date formats (e.g. *12 janvier 2018*) and French text.
  - **NLP** uses French-capable models, e.g. spaCy `fr_core_news_*` for person/NER,
    and French-capable embeddings / classifier models.
  - **LLM** prompts and label `definition` glosses are written in French (the model
    reads French entries best when instructed in French).
  - **Label lists:** `slug` stays neutral/English (a stable code key), while `name` and
    `definition` are French for display and prompting.
- Entry `content` is stored verbatim in its original French; no translation.

**Alternatives Considered:**
- English-first / default models -> Measurably worse on French NER, dates, and
  classification; the silent-degradation trap.
- Translate everything to English for processing -> Lossy, distorts voice and nuance,
  adds a fragile step; rejected.
- Bilingual everything -> Unnecessary overhead for a single-language corpus.

**Consequences:**
- Analysis quality holds up on the actual content.
- Trade-off: model choices are constrained to those with good French support, and the
  label-list definitions must be authored in French.

---

### ADR-006: Local-first curation app (React/TipTap + FastAPI) (2026-06-24)

**Context:**
- The "living system for decades" vision needs a day-to-day way to add new entries;
  the snapshot-from-data model said nothing about intake.
- The analysis pipeline produces *suggestions* (themes, emotions, alias matches) that a
  human must confirm; there was no place for that human-in-the-loop review.
- The data is private and must not leave the machine ([ADR-005], privacy principle).

**Decision:**
- Build a local-first app that is both the capture tool (write/edit entries) and
  the curation hub (review and confirm pipeline suggestions).
- **Stack:** React + TipTap frontend (Google-Docs-style rich editor) over a thin
  local FastAPI backend that reads/writes `life.db`. Runs on localhost only.
- Python stays the only language that writes the DB (the app's backend reuses the
  processing layer). `life.db` remains the single source of truth; the app and the
  Python batch jobs are both clients (see "who writes what" in
  [architecture.md](architecture.md)).
- Scope and features are listed in [architecture.md](architecture.md); it can be
  packaged as a desktop app (Tauri/Electron) later.

**Alternatives Considered:**
- Keep editing in Word/Notion and only ever re-import -> No place for human review of
  suggestions; keeps private content in the cloud; clunky intake.
- A hosted web app -> Sends private data off the machine; violates ADR-005.
- Electron + better-sqlite3 (all-JS) -> Works, but makes JS *and* Python both write the
  DB; rejected to keep a single DB-writing language.
- Tauri + Rust -> Smallest/most secure, but adds Rust as a third language for no
  current benefit.

**Consequences:**
- The system gains a real intake loop and a home for confirming NLP output.
- Reuses Python skills and keeps DB writes in one language; stays fully offline.
- Trade-off: it's a second codebase to build and maintain alongside the pipeline; two
  writers to `life.db` means "who writes what" must stay disciplined.

---

### ADR-005: Closed, versioned label lists for themes & emotions (2026-06-24)

> **Partly superseded.** [ADR-011] adds arousal; [ADR-012] freezes the theme list and drops
> `other`; **[ADR-016]** drops the per-tag `confidence` and the `list_version` stamp, and
> replaces the confidence-gated-suggestion flow with the source/review-timestamp model. The
> core idea (closed, comparable label lists; local LLM; CSV-is-source, DB-is-runtime-copy)
> stands. Read the rules below through those three.

**Context:**
- The value of the analysis layer is longitudinal aggregation: heatmaps, "themes
  over the decade," evolution curves. That requires labels that are *comparable and
  countable across ten years*.
- Free-form theme/emotion extraction produces inconsistent labels (e.g. `career
  anxiety` one year, `professional stress` another) that cannot be aggregated, and
  cannot be evaluated for accuracy.
- The content is intimate and NSFW-flagged; ownership and privacy are core principles.

**Decision:**
- Classify entries against a closed, fixed list of themes and emotions rather than
  extracting free-form labels. (The lists are flat controlled vocabularies, not a
  hierarchy, hence "label lists," not "taxonomy.")
- Rules:
  - **Multi-label** with per-label `confidence` / `intensity` (schema already supports
    this); results are *suggestions* gated by confidence and spot-reviewed.
  - Keep an `other` / uncategorized escape hatch so the model is never forced to
    mislabel; review `other` periodically to grow the list.
  - **Version the list** by recording which `list_version` each tag was produced under,
    so additions in a later volume can be re-tagged honestly (supports
    "reproducible for any date range").
  - **Themes** are bootstrapped from the corpus (one open/clustering pass on a sample
    to discover real recurring themes), then frozen into the list rather than invented from
    a generic template.
  - **Emotions** use a small discrete set, plus a per-emotion valence anchor
    (pleasant ↔ unpleasant) so a continuous "emotional climate" curve can be derived
    alongside the discrete labels. (Arousal was considered and dropped as
    lower-value; superseded by [ADR-011](#adr-011-emotions--2-d-mood-meter-9-family-wheel-and-love-is-not-an-emotion-2026-06-25), which adds it.)
- Tooling: a local open-weight LLM fed the list (returning labels +
  confidence + a supporting quote), optionally with an embeddings/similarity first
  pass as a cheap cross-check. Run locally so private content never leaves the machine.
  - **Build-time vs. run-time:** cloud LLMs (including Claude Code) are fine for
    *building* the pipeline: writing the code, schema, and seed scripts, none of
    which contain private entries. But the run-time classifier that reads the
    entries must be local (e.g. Ollama / llama.cpp); never send journal text to a
    cloud API. The stated bar is "data doesn't leave the machine," which is stricter
    than "won't be trained on," so cloud fails it regardless of provider policy.

**Where the lists live (source vs. runtime copy):**
- **Source of truth (flat CSV files in Git):** `data/seed/themes.csv` and
  `data/seed/emotions.csv`. These are what you hand-edit, diff, and review. Columns:
  `slug, name, definition, status` (themes) and the same plus `valence`
  (emotions). `definition` is the gloss that drives the embeddings / LLM prompt;
  `status` is `active | deprecated`.
- **Runtime copy (the `themes` / `emotions` tables in `life.db`):** seeded from the
  CSVs by a script (`seed_labels.py`), never hand-edited. These supply the `id`s that
  `entry_themes` / `entry_emotions` reference, and enable SQL aggregation.
- Sync is insert-or-update by `slug`; rows that already have tags pointing at them are
  marked `deprecated`, never deleted.
- CSV chosen over YAML/JSON: the data is tabular, CSV opens in anything forever, diffs
  cleanly line-by-line, needs no dependency or parser quirks (YAML's whitespace and
  type-coercion footguns cut against durability).
- **`nsfw_tags` follows the same pattern**: it's also a closed controlled list, so it
  lives in `data/seed/nsfw_tags.csv` and is seeded the same way (the *level* `0–3` is a
  separate intensity score on the entry; see [database.md](database.md#nsfw)).
- **Not everything controlled is seeded.** The seed-from-Git pattern is for lists the
  *pipeline/classifier reads* and must version. Purely editorial lookup lists with
  no classifier behind them, e.g. `top_categories`, are managed in the app
  (select-or-add) and live only in the DB, like `people` / `person_aliases`.

**Alternatives Considered:**
- Free-form / open extraction -> Inconsistent, non-aggregatable labels; unmeasurable.
- Fine-tuned classifier -> Needs labeled training data that doesn't exist at this
  scale; overkill for a few thousand entries.
- Zero-shot NLI classification -> Workable but weaker than an LLM on nuanced,
  first-person (often French) text.
- Cloud LLM API -> Rejected for sensitive content; conflicts with ownership/privacy.
- Lists living *only* in the DB -> `life.db` is not in Git, so the lists couldn't be
  versioned, diffed, or reproduced, and the LLM/embedding definitions would have no
  home.
- Lists living *only* in a file -> No referential integrity for the join tables and no
  SQL aggregation. Hence: file = source, DB = runtime copy.

**Consequences:**
- Labels are comparable across years, enabling the final analytical cartography.
- The fuzzy problem becomes measurable: hand-label a sample, measure accuracy, tune
  thresholds.
- The supporting quote per label builds trust and is reusable in the book.
- Trade-off: the lists must be curated and versioned over time, theme discovery needs
  an upfront bootstrap pass, and the CSV→DB seed step must be re-run after any edit.
  See [improvements.md](../03_planning/improvements.md) for the bootstrap task and
  [database.md](database.md) for the `list_version` columns.

---

### ADR-004: Encrypted 3-2-1 backups and a scoped Git repository (2026-06-24)

**Context:**
- A lifetime archive must survive disk failure, theft, and accidental deletion.
- `life.db` is the *concentrated* archive: consolidated, analyzed, sensitivity-tagged.
  It is far more sensitive than the scattered source docs, and the privacy principle
  (and ADR-005) says private content must not leave the machine in the clear.
- Reality: the current source writings already live in Google Drive and Notion. That
  cloud exposure is the past; the consolidated DB is what's worth protecting going
  forward.

**Decision:**
- Keep a minimum of 3 copies: local (primary computer), cloud (Google Drive / Dropbox
  / iCloud), and a cold offline copy (external drive, annual archive).
- **Encrypt any copy that leaves the machine**: the cloud copy is an encrypted
  `life.db` archive, never plaintext.
- After ingestion, the original Word/Notion sources are retired (archived, then
  removed): once imported and verified, `life.db` is the source of truth, so the cloud
  originals are redundant exposure.
- Track in Git: Python code, scripts, label-list CSVs, schemas, templates, the app
  source, documentation. Keep out of Git: `life.db` (data, not versioned), exported
  PDFs, large files.

**Amendment (2026-07-17):** the 3-2-1 rule is written about `life.db`, but the whole of
`data/local/` needs the same protection, not just the DB. `life.db` regenerates from Git
plus the local sources, so the irreplaceable pieces are the *inputs* that gitignore keeps
out of the repo: `data/local/assets/` (the Drive/Notion originals, until they are retired)
and `data/local/date_overrides.toml` (the hand-made ADR-015 date judgments, which are a
decision record, not data, and today exist on one disk only). Back up the folder, encrypted,
under the same 3-2-1 discipline. `date_overrides.toml` stays out of Git on purpose: it
carries private filenames and dates, and the repo has a public-facing remote.

**Alternatives Considered:**
- Single cloud copy only -> Single point of failure; no offline protection.
- Plaintext cloud backups -> Contradicts the privacy principle and ADR-005.
- Keeping the cloud source docs around indefinitely -> Redundant exposure once the DB
  is authoritative.
- `life.db` in Git -> It's data, not code; bloats history and would put private content
  in the repo.

**Consequences:**
- Strong protection against the common failure modes of a personal archive, without
  reintroducing the cloud-plaintext exposure the project is trying to leave behind.
- Trade-off: backups are a manual discipline, and encryption adds a key to manage
  (lose the key, lose the backup); the key itself needs its own safe storage.

---

### ADR-003: InDesign / Affinity as a render engine, not the source (2026-06-24)

**Context:**
- The book must be high quality and allow manual typographic polish.
- Layout tools are not durable and must not own the canonical content.

**Decision:**
- Use Adobe InDesign or Affinity Publisher purely as a rendering layer.
- Workflow is one-directional: SQLite → Python → Export → InDesign → PDF.
- Manual edits (typography, pagination, images, hierarchy) happen downstream and are
  never re-imported into the data.

**Alternatives Considered:**
- Author directly in InDesign -> Couples the archive to a proprietary tool; not
  reproducible; dies with the software.
- Fully automated layout with no manual step -> Sacrifices editorial craft and print
  quality.

**Consequences:**
- The data stays portable and the output stays beautiful.
- Trade-off: manual layout work is redone if a decade is regenerated; the layout step
  is not yet automated. A future digital renderer could serve as a parallel render
  target.

---

### ADR-002: Python (with spaCy / Transformers) for the processing layer (2026-06-24)

**Context:**
- Raw writings need to be imported, cleaned, and analyzed (people, themes, emotions,
  statistics) repeatably across decades.

**Decision:**
- Use scripted Python for import (from Word), cleaning, NLP extraction, statistics,
  and export generation. Candidate libraries: spaCy and Transformers.

**Alternatives Considered:**
- Manual tagging in a spreadsheet -> Not reproducible; doesn't scale across a decade
  of entries.
- A heavyweight ML service / SaaS -> Conflicts with the ownership and durability
  principles.

**Consequences:**
- Analyses are reproducible and re-runnable for each decade.
- Trade-off: NLP results need confidence scores and human review (reflected by the
  `confidence` columns in the schema).

**Amendment (2026-08-15):** two parts of this have been overtaken.

*Transformers is not used and is not planned.* The names pass is spaCy
([ADR-021](decisions.md)); themes and emotions go to a local generative model behind Ollama
([ADR-007](decisions.md)). Fine-tuning a French classifier over 21 themes and 35 emotions
needs hundreds of hand-tagged entries that do not exist, and producing them costs more than
the problem. The zero-shot alternative needs one forward pass per label per entry and cannot
return the intensity or the citation the prompts rely on, which is what made the tuning
measurable ([learnings.md](learnings.md)). It would also add a multi-gigabyte torch
dependency to a CPU-only laptop. If embeddings are ever wanted, for resurfacing or for
clustering spellings, Ollama serves them from the same endpoint and no new library is needed.

*Confidence scores are gone.* Dropped project-wide by [ADR-016](decisions.md) and
[ADR-018](decisions.md): a small model's self-report clusters near 0.9 whether it is right or
wrong. Provenance (`source`) plus a review stamp carries the weight instead, and the
`confidence` columns named above are not in the schema.

---

### ADR-001: SQLite (`life.db`) as the single source of truth (2026-06-24)

**Context:**
- The project must store a lifetime of writings durably and independently of any
  layout tool, with full ownership and easy backup.

**Decision:**
- Store all canonical content in a single SQLite file, `life.db`. The data does not
  live in InDesign. All outputs are regenerated from this file. See
  [database.md](database.md).

**Alternatives Considered:**
- A client/server database (Postgres/MySQL) -> Requires running a server; harder to
  back up and far less portable for a personal lifetime project.
- Flat files / Word documents as the source -> Hard to query, analyze, and keep
  consistent; no relational integrity for people/themes/emotions.
- Storing content in InDesign -> Couples the archive to a proprietary, non-durable
  tool.

**Consequences:**
- One portable, durable file holds the entire project memory; trivial to back up and
  migrate; no server.
- Enables normalized people/themes/emotions and reproducible analysis.
- Trade-off: concurrency and very large blobs are not SQLite strengths, so when media
  is added later, the files will live outside the DB (only references stored).

---

## Format

### ADR-XXX: Decision Title (YYYY-MM-DD)

**Context:**
- Why the decision was needed
- What problem it solves

**Decision:**
- What was chosen

**Alternatives Considered:**
- Option 1 -> Why rejected
- Option 2 -> Why rejected

**Consequences:**
- Benefits
- Trade-offs
