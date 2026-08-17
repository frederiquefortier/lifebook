# Database

The complete schema for `life.db` (SQLite), the single source of truth. See
[architecture.md](architecture.md) for how this layer fits the system and
[ADR-001](decisions.md) for why SQLite.

Design notes:
- **The atomic unit is one entry = one date.** Anything multi-dated is split into one
  entry per date; *grouping* (by calendar year, personal/birthday year, month, type, a
  shared title…) is done by filtering, never by storing things pre-grouped. This is
  the single most important modeling rule.
- People, themes, emotions, relationships, and NSFW tags are normalized into their
  own tables and linked via many-to-many join tables.
- Each named thing exists only once in `names`; alternate spellings are handled by
  `name_aliases`, enabling automatic consolidation during import.
- **Double temporality:** calendar time = an entry's `date` (+ `yearly_reviews`);
  personal time = age, derived from `date − config.author_birthdate` (e.g. the
  `birthday` entries). Both are just views over the same atomic entries.
- A single-row `config` table holds the one project constant that can't be derived:
  the author's birthdate.

---

## The core cluster

The 32 tables are listed in full below. This is the part that carries the project's two
invariants, so it is worth seeing at once: an entry is the atomic unit, and every dimension
the machine can write carries a `source`. `entry_highlights` is the exception that proves it,
being the one thing only the author writes.

```mermaid
erDiagram
    entries ||--o{ entry_names : ""
    entries ||--o{ entry_themes : ""
    entries ||--o{ entry_emotions : ""
    entries ||--o{ entry_nsfw_tags : ""
    entries ||--o{ entry_highlights : ""
    names   ||--o{ entry_names : ""
    themes  ||--o{ entry_themes : ""
    emotions ||--o{ entry_emotions : ""
    nsfw_tags ||--o{ entry_nsfw_tags : ""
    names   ||--o{ name_aliases : ""
    names   ||--o{ name_members : "group"
    names   ||--o{ person_relationships : ""
    names   ||--o{ person_avatars : ""

    entries {
        date date_and_precision
        int nsfw_level
        text nsfw_source "model | author"
        datetime tags_reviewed_at "last looked, not done"
        datetime names_reviewed_at "last looked, not done"
    }
    names {
        text display_name
        text kind "person|place|culture|group|unknown"
        text kind_source "model | author"
        text status "active | dismissed"
    }
    entry_names {
        text source "model | author"
    }
    entry_themes {
        text source "model | author"
    }
    entry_emotions {
        real intensity
        text source "model | author"
    }
    entry_nsfw_tags {
        text source "model | author"
    }
    entry_highlights {
        text text "the quote, and the truth"
        int start_offset "a hint, not the truth"
    }
```

---

## Schema conventions (how the DDL realizes this in SQLite)

The tables below are described conceptually; the authoritative DDL is
[`src/backend/lifebook/db/schema.sql`](../../src/backend/lifebook/db/schema.sql), built by
`lifebook.db.build_db`. Conventions applied across the whole schema (ADR-008/009/010):

- **Stamped `PRAGMA user_version = 1`**: the migration baseline (ADR-010).
- **All `id` columns are `INTEGER PRIMARY KEY AUTOINCREMENT`**: ids are never reused,
  honoring the "stable internal key, may have gaps" rule.
- **Every table carries `created_at` and `updated_at`** (TEXT, ISO-8601 via
  `CURRENT_TIMESTAMP`), even where not listed in the per-table columns below. An
  `AFTER UPDATE` trigger per table keeps `updated_at` current (a `WHEN` guard prevents
  trigger recursion).
- **Dates are stored as `TEXT` in ISO-8601 `YYYY-MM-DD`** (SQLite has no native date
  type). `date_precision` controls rendering. `entries.date` and `config.author_birthdate`
  carry a `CHECK (… GLOB '????-??-??')` shape guard; `created_at`/`updated_at` are
  datetime text.
- **Foreign keys:** enforcement is per-connection, enabled by `lifebook.db.connect()`.
  Join rows `ON DELETE CASCADE` with their `entries` row; references to dimension rows
  (names / themes / emotions / events / nsfw_tags / categories / types) use
  `ON DELETE RESTRICT` so a still-referenced dimension can't be deleted. Owned children
  (`name_aliases`, `person_relationships`, `top_list_items`, `book_citations`,
  `alphabet_items`, `bingo_cells`) cascade from their parent.
- **Indexes** on `entries.date` and every FK column used for joins/lookups.

---

## Project config

### `config`
A single-row table. Just the author's birthdate, which is what makes personal
time (age, birthday-to-birthday) computable at all.

| Field | Type |
|---|---|
| author_birthdate | DATE |

> **No "decade" here.** A volume (decade / 5-year / 1-year; undecided, depends on
> print size) is just a `date_range_start … date_range_end` filter applied at
> app/export time rather than stored state. The app always shows the whole archive and
> navigates by year; the book is whatever date range is chosen at publication.

---

## Core content

### `entries`
The atomic unit: one dated, taggable, analyzable piece of content. Covers the
prose-shaped types (see `entry_types`). Structured artifacts (`books`, `alphabets`,
`bingos`, `bucketlist_items`) live in their own tables further down.

| Field | Type |
|---|---|
| id | INTEGER |
| date | DATE |
| end_date | DATE |
| date_precision | TEXT |
| entry_type_id | INTEGER |
| title | TEXT |
| content | TEXT |
| source | TEXT |
| nsfw_level | INTEGER |
| nsfw_source | TEXT |
| nsfw_classified_at | DATETIME |
| nsfw_reviewed_at | DATETIME |
| tags_classified_at | DATETIME |
| tags_reviewed_at | DATETIME |
| entities_classified_at | DATETIME |
| names_reviewed_at | DATETIME |
| created_at | DATETIME |
| updated_at | DATETIME |

`date_precision` is `day` \| `week` \| `month` \| `year`. Many entries are only known to
a week (fun facts), a month, or a year (the `birthday`). `date` stores the
best/anchor date; precision tells rendering whether to show "jeudi 1 décembre 2022" vs
"décembre 2022".

`end_date` is normally null. A few passages cover a span of days ("1 au 23 novembre
2022"); those store the range's start in `date` and its end in `end_date` (with a
`CHECK` that it is a valid date not before `date`), so the span is never lost.

`source` records where a bulk-imported entry came from (its `.docx` or Notion page), so
the one-way import stays traceable to verify against the originals. Entries later created
in the app leave it null.

Places are **not** a column here, and neither is anything else the prose names. They live in
`entry_names`, because NER finds several per entry and a single column has nowhere to put the
second one ([ADR-021](decisions.md)).

`title` is optional: used by the longer subject letters (and as a display label where a
type wants one); most journal entries have none.

`id` is the **stable internal key**: never reused, may have gaps. The book's *visible*
entry number is not `id`; it's a clean 1..N chronological sequence computed at render
time. A backdated insert simply shifts the numbering in the next edition (fine, since
each book is a snapshot).

`nsfw_level` is a graded sensitivity score from 0 to 3. It drives *how* the book
treats a section. The categories (*what* the content is) live in `entry_nsfw_tags`. See
the [NSFW section](#nsfw) below. The local model proposes both, so the level carries
`nsfw_source` and its own pair of stamps, exactly like the tag and entity passes
([ADR-024](decisions.md)).

**Every `*_reviewed_at` records when the author last looked, not that the entry is done.**
"Needs attention" is derived: a `source='model'` row created after the stamp, or `updated_at`
past it (the prose was edited since). That is what lets an improved classifier prompt be
re-run over the corpus without erasing 1151 entries' worth of review, and what lets an entry
honestly read *relue le 3 mars, 2 nouvelles suggestions* ([ADR-026](decisions.md)).

`tags_classified_at` / `tags_reviewed_at` track the tag pass: the first is stamped when the
classifier has processed the entry (even if it found no tags), the second when the author
has vetted them in the app. See [`entry_themes` / `entry_emotions`](#join-tables-many-to-many)
and [ADR-016](decisions.md).

`entities_classified_at` / `names_reviewed_at` are the same idea for the spaCy NER pass.
The first marks that the pass ran (an entry may legitimately name nothing at all, so absence
of rows isn't proof the work was done), the second that the author has vetted what it found.
One review stamp, not two: people, places and culture are one queue now that they are one
table. See [ADR-018](decisions.md), [ADR-021](decisions.md).

That stamp covers vetting the *mentions inside this entry*. Typing a name itself is a global
decision covering every entry it appears in, its state is `names.kind_source`, and it needs no
stamp here. The two are different jobs in different units and get different screens: *le
lexique* works by name, *la relecture* works by entry ([ADR-026](decisions.md)).

### `entry_types`
Normalized list of entry types, the prose-shaped types stored in `entries`. Seeded from
`src/data/seed/entry_types.csv` (the CSV-seed pattern of [ADR-005](decisions.md)):

| Field | Type |
|---|---|
| id | INTEGER |
| slug | TEXT |
| name | TEXT |
| definition | TEXT |
| status | TEXT |

`slug` is the stable English key the pipeline matches on; `name` is the French label the
app displays; `status` is `active` \| `deprecated`. The types:

| Slug | What it is | Notes |
|---|---|---|
| `journal` | Generic dated entry (the *Lettres*): date, text, tags, people, emotions | The core of the book. Long subject letters use `title`. |
| `birthday` | Personal year-in-review *by age* (the *Fêtes*) | Personal-time anchor; usually `year` precision. Replaces the old `birthday_reviews` table. |
| `fun_fact` | A single fact | Often `week` precision; no specific day. |
| `prompt` | A question + its answer | `title` = question, `content` = answer. |

Named happenings (trips, places, milestones like *Suisse 2024*) are a tag that
groups entries. See [Events](#events).

Books, alphabets, bingo, and the bucketlist are not entries; they have their own
structured tables (see [Structured content](#structured-content)).

---

## People & relationships

### `names`
Every named thing the writing mentions: people, places, and the culture around them (brands,
books, films, games, series, artists, food, institutions). One table, because the spaCy label
is not stable enough to route on: the same person comes back as `PER`, `LOC` and `MISC`
across mentions ([ADR-021](decisions.md)).

| Field | Type |
|---|---|
| id | INTEGER |
| display_name | TEXT |
| name_source | TEXT |
| kind | TEXT |
| kind_source | TEXT |
| status | TEXT |
| lat | REAL |
| lng | REAL |
| place_kind | TEXT |
| culture_category_id | INTEGER |

`kind` is `person` \| `place` \| `culture` \| `group` \| `unknown`. **Moving something between
types is this one column**, which is why the types share a table at all. `unknown` is where a
name lands when only `MISC` ever pointed at it, and it is an honest state rather than a
failure: most of the culture arrives that way, and so do people the model never recognised.

`name_source` and `kind_source` (`model` \| `author`) mark what the author has settled. The
pass sets a name and a kind while they are still `model`, and never touches either once it
is `author`.

`status` is `active` \| `dismissed`. Deleting junk in the app sets `dismissed` and keeps the
row as a tombstone, so the pass recognises the form and never proposes it again. Without it,
deleting `Ça` means it returns from any of its 432 unreviewed entries on the next run. This
is the only stored negative in the schema, and it is per-name; a *mention* is still rejected
by deleting its `entry_names` row ([ADR-016](decisions.md), revised by
[ADR-021](decisions.md)).

`lat` / `lng` / `place_kind` only mean anything for a place, and a `CHECK` enforces that.
Coordinates are never filled by the pass: it stays offline, and the map module geocodes at
review. Many places never get any: *chez Camille*, *le chalet* are real places in the writing
and are not points, which is a resting state and not an unfinished one.

`culture_category_id` only means anything for culture, same `CHECK`. It points at
[`top_categories`](#top_categories), the list the yearly tops already use, rather than a second
vocabulary about the same subject. Optional, so `unknown` stays fine. What it buys is one join
between what was ranked in a year and what was actually written about
([ADR-027](decisions.md)).

After a pass this is a working set, not a curated list. A count of rows is not a count of
people until the triage is done.

### `name_aliases`
Every spelling that resolves to one name (`Mom` / `Maman` / `Danielle`, `Ozone` /
`Café Ozone`, `Google` / `google`).

| Field | Type |
|---|---|
| id | INTEGER |
| name_id | INTEGER |
| alias | TEXT |

The pass records **every** spelling it sees, including the one currently used as
`display_name`, with `UNIQUE (name_id, alias)` keeping re-runs idempotent. That is what makes
renaming safe: the resolver is built from display names plus aliases, so relabelling `Val` to
`Valentine` in the app leaves `Val` still resolving to the same row instead of arriving as a
new one on the next pass. Merging in the queue writes an alias too, so the table grows into a
resolver as the work gets done.

A spelling can belong to **more than one row**, which is what a split leaves behind when two
people share a first name. `UNIQUE (name_id, alias)` allows it on purpose. The pass then takes
the row with the most mentions and `lifebook.db.curate conflicts` lists every ambiguous
spelling, because nothing in an entry says which Rémi it means.

### `name_members`
Who is in a group. A `group` is a named set of people (*le trio*, *la squad D&D*) that the
author defines by hand; both columns point at `names`, and triggers enforce that one is a
group and the other a person.

| Field | Type |
|---|---|
| id | INTEGER |
| group_id | INTEGER |
| person_id | INTEGER |

**Tagging a group writes an `entry_names` row per member.** Presence is not derived from this
table at query time, for two reasons ([ADR-025](decisions.md)). Derivation could not express
the trio meeting without Noémie except by storing a negative, which this schema avoids
everywhere. And editing a group would retroactively rewrite who was in every past entry, the
same reproducibility failure that makes `person_avatars` append-only.

Membership therefore carries no dates: expanding at insert time already froze what was true
that day. The group itself gets an `entry_names` row only when the text actually names it.

### Views
The unified table is a storage decision, not an API. Clients ask for what they mean and never
write a `kind` filter or remember to exclude dismissed rows:

| View | What it is |
|---|---|
| `v_people` | active names of kind `person` |
| `v_places` | active places, with coordinates |
| `v_culture` | active culture, with its category |
| `v_groups` | active groups |
| `v_name_queue` | what the pass guessed and the author has not typed yet, commonest first |
| `v_highlights_detached` | highlights whose sentence is no longer findable in its entry |

Because a foreign key can check that a row exists but not what `kind` it is, triggers enforce
the rest: `person_relationships` and `person_avatars` must point at a person, and a person
cannot stop being one while those rows exist.

### `relationship_types`
Normalized relationship taxonomy. Seeded from `src/data/seed/relationship_types.csv`
(the CSV-seed pattern of [ADR-005](decisions.md)); new categories are a CSV edit and a
re-seed, no schema change.

| Field | Type |
|---|---|
| id | INTEGER |
| slug | TEXT |
| name | TEXT |
| definition | TEXT |
| status | TEXT |

`slug` (`family`, `romance`, `friendship`, `work`, `school`, `community`, `neighbour`,
`online`, `travel`) is the stable key; `name` is
the French label; `status` is `active` \| `deprecated`.

### `person_relationships`
Tracks how relationships evolve over time. A single person may hold multiple
relationships simultaneously (e.g. `friendship` and `work` can coexist).

| Field | Type |
|---|---|
| id | INTEGER |
| person_id | INTEGER |
| relationship_type_id | INTEGER |
| start_date | DATE |
| end_date | DATE |

Example (one person, evolving over time):

| person | relationship | start |
|---|---|---|
| Sandrine | school | 2015 |
| Sandrine | friendship | 2017 |
| Sandrine | work | 2023 |

### `person_avatars`
The person's face, composed in the app from hand-drawn parts (face shape, hair, eyes, colours)
and stored as JSON so it can be reopened and edited. Not a photo, not an upload. Feeds the
mosaic of everyone in the volume, and gives *Presences in my life* a visual vocabulary. See
the entry in [improvements.md](../03_planning/improvements.md).

| Field | Type |
|---|---|
| id | INTEGER |
| person_id | INTEGER |
| effective_date | DATE |
| composition | TEXT (JSON) |

**Append-only.** A person keeps every look they ever had, and the renderer takes the latest
row at or before the volume's end date. Overwriting one avatar per person would mean every
past volume silently re-faces itself the next time that person is redrawn, which breaks
reproducibility the same way editing a typeset file would ([ADR-003](decisions.md)). The
pattern is the immutable one already used for the theme list ([ADR-012](decisions.md)): rows
accumulate, none are curated or pruned.

A new row means the person's look changed. Correcting a badly drawn part updates the current
row in place instead, so the app offers two actions at save time. Without that split every
correction becomes permanent history and old volumes keep the mistake.

`composition` names parts and colours per slot. It holds no image path: the rendered file is
derived, exported by Python beside the other exports, so the JSON stays the source.

---

## Analysis dimensions

Themes and emotions are closed, versioned label lists ([ADR-005](decisions.md)).
Their source of truth is flat CSV files in Git (`src/data/seed/themes.csv`,
`src/data/seed/emotions.csv`); the tables below are the runtime copy, seeded from those
CSVs by `seed_labels.py` and never hand-edited. The tables exist so the join tables can
reference stable `id`s and so labels can be aggregated in SQL.

### `themes`
Runtime copy of the theme list (seeded from `src/data/seed/themes.csv`).

| Field | Type |
|---|---|
| id | INTEGER |
| slug | TEXT |
| name | TEXT |
| definition | TEXT |
| status | TEXT |

`slug` is the stable key matched against the CSV; `definition` is the gloss used by the
embeddings / LLM prompt; `status` is `active` or `deprecated` (deprecated rows are kept,
never deleted, so historical tags stay valid).
Examples: `identity`, `travel`, `ambition`, `family`, `creativity`, `grief`, `love`.

### `emotions`
Runtime copy of the emotion list (seeded from `src/data/seed/emotions.csv`). 35 felt states
([ADR-011](decisions.md)).

| Field | Type |
|---|---|
| id | INTEGER |
| slug | TEXT |
| name | TEXT |
| definition | TEXT |
| status | TEXT |
| valence | REAL |
| arousal | REAL |
| family | TEXT |

`valence` (unpleasant ↔ pleasant, −1…+1) and `arousal` (calm ↔ activated, 0…1) place each
emotion on the 2-D **mood meter**: `valence` × each entry's `intensity` gives the smooth
"emotional climate" curve, while `arousal` separates calm from energetic states at the same
valence (e.g. `serenity` vs `excitement`). `family` is the emotion's slug in the **9-family
wheel** (named after each prototype emotion), used to roll the 35 discrete labels up into
readable grouped charts without losing capture detail:

| Family | French | Tone |
|---|---|---|
| `joy` | Joie | active pleasant |
| `tenderness` | Tendresse | felt warmth / connection |
| `serenity` | Sérénité | calm pleasant |
| `sadness` | Tristesse | low-energy unpleasant |
| `anger` | Colère | activated unpleasant |
| `fear` | Peur | threat |
| `disgust` | Dégoût | aversion |
| `shame` | Honte | self-conscious |
| `surprise` | Surprise | neutral |

The families split the *pleasant* side as finely as the *unpleasant* side (3 vs 5), avoiding
the negativity bias of a raw Ekman-6 grouping. Slugs are English nouns; `name`/`definition`
are French ([ADR-007](decisions.md)). **`love` is not here**: the felt warmth is `affection`
(family `tenderness`); the *bond* is `people` + relationship_type; love *as a subject* is the
`love` theme.
Examples: `joy`, `sadness`, `anxiety`, `anger`, `gratitude`, `nostalgia`.

---

## Events

A named happening that groups entries: a trip, a place, a milestone (e.g. *Suisse
2024*, *Espagne 2016*). Several entries can share one event. It's distinct from a
theme: a theme is an abstract recurring subject, an event is one specific named
happening.

Like `people` and `top_categories`, events are author-managed in the app
(select-or-add), not seeded from Git and not classifier-driven. Values are real
labels (often French), so there's no English slug: just an `id` and `name`, like
`people`.

### `events`
| Field | Type |
|---|---|
| id | INTEGER |
| name | TEXT |
| start_date | DATE |
| end_date | DATE |

`start_date` / `end_date` are optional: a bounded trip has them (and they let the app
*suggest* the tag for entries in that range); an open-ended one leaves them null.

### `entry_events`
| Field | Type |
|---|---|
| entry_id | INTEGER |
| event_id | INTEGER |

---

## Places

Places are rows in [`names`](#names) with `kind = 'place'`, carrying `lat` / `lng` /
`place_kind`, and reachable through the `v_places` view. They are not a separate table: the
NER label is too unstable to decide what something is, and a place that turns out to be a
person has to move with one column update ([ADR-021](decisions.md)).

A place is a point on the map (*Barcelona*), distinct from an `event`, which is a named
happening (*Espagne 2016*) that groups entries and is always author-created.

The map for any slice (an entry, a year, an `events` trip, or the whole span) is those
entries' places, derived by filtering.

---

## Join tables (many-to-many)

### `entry_names`
| Field | Type |
|---|---|
| entry_id | INTEGER |
| name_id | INTEGER |
| source | TEXT |

A row means the name is mentioned in the entry. `source` (`'model'` | `'author'`) records who
linked it, exactly like the tag join tables. Rejecting one mention deletes the row; rejecting
the name itself is `names.status = 'dismissed'`. Review state is on the entry
(`names_reviewed_at`). See [ADR-018](decisions.md), [ADR-021](decisions.md).

### `entry_themes`
| Field | Type |
|---|---|
| entry_id | INTEGER |
| theme_id | INTEGER |
| source | TEXT |

### `entry_emotions`
| Field | Type |
|---|---|
| entry_id | INTEGER |
| emotion_id | INTEGER |
| intensity | REAL |
| source | TEXT |

A tag row means the tag applies; rejecting a suggestion deletes the row, so these tables
never hold a negative. `source` (`'model'` | `'author'`) records who created it. Whether a
tag has been reviewed is a property of the *entry*, not the row: `entries.tags_classified_at`
(the classifier processed it) and `entries.tags_reviewed_at` (the author vetted it). Those
two dates also disambiguate the legitimate "no themes, no emotions" outcome from "not yet
classified," and answer "classified before theme X existed?" against `themes.created_at`.
`intensity` (0..1) scales the emotion's `valence` for the climate curve. See
[ADR-016](decisions.md); `confidence` and `list_version` were dropped there.

### `entry_highlights`
A marked span of the author's own prose: *this one is worth keeping*. Not everything gets
printed, and this is how the printed book is chosen.

| Field | Type |
|---|---|
| id | INTEGER |
| entry_id | INTEGER |
| text | TEXT |
| start_offset | INTEGER |
| end_offset | INTEGER |

**`text` is the source of truth and is what gets printed.** The offsets are a convenience
anchor into `entries.content` (0-based, into the stored Markdown, never into rendered output,
which would tie the data to whichever renderer is current). Resolution is derived at read
time and never stored:

| State | Meaning |
|---|---|
| text still at the offsets | clean |
| a single exact match elsewhere | the prose above it shifted; re-anchor silently |
| zero or several matches | position genuinely unknown; an orphan, listed as *citation détachée* |

The quote survives all three, which is the point of storing it. `v_highlights_detached`
surfaces the third case; the second is resolved in Python and never reaches the view.

No `source` column: this is the only dimension in the schema with no model involvement.
No `kind` and no `note` either, since a taxonomy of highlights would be invented before a
single book exists, and unlike `book_citations` there is no other author to react to.
Overlaps are allowed and a highlight may span paragraphs. Where a highlight lands in a book
is not stored ([ADR-022](decisions.md)).

---

## NSFW

Sensitivity is an **audience** question, not a shield between the author and their own
writing. It answers what can go into a book someone else will hold, which is why every level
below maps to a book treatment rather than to a reading behaviour ([ADR-024](decisions.md)).

Two separate things, with two separate jobs:

- **the categories** (topic → what the content is) decide what a volume *includes*. Sharing is
  not a linear scale: printing deuil for family and not sexualité is a normal choice and no
  number orders it, so the volume composer scopes by category.
- **the level** (0–3) decides how the book *presents* what is included.

Nothing is masked in the app by default. A single *mode privé* toggle, off by default, blurs
anything above level 0 for when another person can see the screen.

### Sensitivity levels (`entries.nsfw_level`)
A fixed 0–3 scale, each tied to a concrete book treatment:

| Level | Meaning | Book treatment |
|---|---|---|
| 0 | None / safe | No warning. The vast majority of entries. |
| 1 | Mild / personal | Sensitive but not graphic. Subtle marker, no warning page. |
| 2 | Mature | Content warning + visual separation before the section. |
| 3 | Explicit / heavy | Full warning page; clearly skippable; most protected. |

### `nsfw_tags`
Closed list of sensitivity categories (the *topic* of sensitive content), seeded
from `src/data/seed/nsfw_tags.csv`, same source-vs-runtime-copy pattern as themes /
emotions ([ADR-005](decisions.md)).

| Field | Type |
|---|---|
| id | INTEGER |
| slug | TEXT |
| name | TEXT |
| definition | TEXT |
| status | TEXT |

Starting set (topic-based, multi-label, edit once ingestion shows what's really there):
`sexual`, `substance_use`, `violence`, `self_harm`, `abuse`, `trauma`,
`mental_health`, `grief`.

> Note: `explicit` was dropped (that's intensity → the *level*), and `nudity` folded
> into `sexual`.

### `entry_nsfw_tags`
Many-to-many relationship. Machine-proposed like any other tag, so it carries the same
`source` provenance; review state is `entries.nsfw_reviewed_at`.

| Field | Type |
|---|---|
| entry_id | INTEGER |
| nsfw_tag_id | INTEGER |
| source | TEXT |

A sensitive entry combines its level with its categories:
```json
{ "nsfw_level": 3, "nsfw_tags": ["sexual", "trauma"] }
```
while most entries are simply:
```json
{ "nsfw_level": 0 }
```

See the [NSFW handling section](../00_briefing/product.md) for how this is
surfaced in the book.

---

## Yearly summary (calendar time)

### `yearly_reviews`
Calendar-year scalars that don't belong to any single entry.

| Field | Type |
|---|---|
| year | INTEGER |
| word_of_year | TEXT |
| retrospective | TEXT |

The year's *événements marquants* for the separator page are the `events` tagged in
that year (optionally a curated subset). No separate column needed. The yearly
"top N" lists (songs, games, books, …) live in `top_lists` / `top_list_items` below.

No stats column. An `annual_stats_json` was dropped: those counts derive from the entries in
the range, and a stored copy was the one place in the schema where a number could disagree
with the rows under it, the same reasoning as the bucketlist fraction
([ADR-019](decisions.md)).

> The personal-time counterpart (the year-in-review *by age*) is a `birthday` entry
> rather than a table, on the personal-time axis via `date − config.author_birthdate`.

---

## Yearly tops

Per-year ranked lists whose topic and length vary year to year: top 10 songs one
year; top 5 games by hours played and top 3 books another. Modeled as typed lists with
ranked items so the final cartography can trace any one category (music, games, …)
across the whole span, while still allowing each year to have whatever lists it had.

### `top_categories`
The kinds of top list (`songs`, `games`, `books`, `reddit`, `films`, …). Managed in
the app rather than seeded from Git: the editor shows a select of existing categories and
lets you add a new one on the fly.

| Field | Type |
|---|---|
| id | INTEGER |
| slug | TEXT |
| name | TEXT |

> **Two kinds of controlled list.** Themes, emotions, and `nsfw_tags` are *seeded from
> Git CSVs* because the pipeline/classifier reads them and they need definitions +
> versioning ([ADR-005](decisions.md)). `top_categories` is the other kind: pure
> author-entered editorial data with no classifier behind it, so it lives only in the
> DB and is managed in the app (select + add-new), like `names` / `name_aliases`.

### `top_lists`
One ranked list for one year (e.g. "Top 10 chansons 2018").

| Field | Type |
|---|---|
| id | INTEGER |
| year | INTEGER |
| category_id | INTEGER |
| title | TEXT |

`category_id` → `top_categories`. Referencing a stable id (not free text) is what lets
a category be aggregated across years even if its display `name` is later edited.
`title` is an optional per-list display label.

### `top_list_items`
The ranked rows of a list. There is no fixed N: top 3 or top 10 is just how many
rows exist.

| Field | Type |
|---|---|
| id | INTEGER |
| list_id | INTEGER |
| rank | INTEGER |
| label | TEXT |
| detail | TEXT |

`label` is the item (song / game / book name); `detail` is optional extra (artist,
author, "1 200 h played", …).

> **Source:** the tops are mostly already written in the Word docs, so they arrive via
> normal [ingestion](ingestion.md); exact parsing is figured out when we see them.

---

## Structured content

Content with internal structure that doesn't fit the prose `entries` shape. These are
editorial artifacts: they are not run through the people/themes/emotions analysis
(that's for the prose entries).

### Books (`livres`)
A book read, with one or more citations.

**`books`**: `id`, `title`, `author`, `commentary`, `date`, `date_precision`
(often `month`).
**`book_citations`**: `id`, `book_id`, `rank`, `text`, `reflection` (a book can have
several citations; `reflection` optional).

### Alphabets (*abécédaires*)
26 letters, each with a word and a short text (some years have one).

**`alphabets`**: `id`, `year`, `title`.
**`alphabet_items`**: `id`, `alphabet_id`, `position` (A–Z), `letter`, `word`,
`text`. Example: `P` · *Planchette* · "Expression artistique à la suisse…".

### Bucketlist
A single **running list** (not per year): goals added, completed, or archived over time.
Three tables, because the real list has three shapes in it (see [ADR-019](decisions.md)).

**`bucketlist_items`**: `id`, `text`, `note`, `status` (`active` \| `completed` \|
`archived`), `added_date`, `completed_date`, `archived_date`, each with its own
precision, and `target_count`.

**`bucketlist_steps`**: `id`, `item_id`, `position`, `label`, `person_id`, `place_id`,
`status`, the same three dates and precisions. Only items that need parts have them
("Amérique", "Europe", "Afrique", …). A step often *is* a person or a place: one letter
per proche, one village per ancestor.

**`bucketlist_achievements`**: `id`, `item_id`, `step_id`, `date`, `date_precision`,
`note`, `person_id`, `place_id`, `entry_id`. One dated thing that happened, with a
caption. Many per item or step: Europe was reached in 2015 and returned to in 2019,
2020, 2022, 2023, 2024 and 2026.

An item's number in the list is its `id`, assigned on insert and never reused. Nothing
is deleted: an abandoned goal becomes `archived` and still shows, differently. The word
shown for it in the app and the book is *Retiré*.

`status` holds the current state and the dates hold the *when*. It is nearly derivable
from them, but not quite: an item archived on a day nobody wrote down has no
`archived_date` and is still archived. The app writes the status and its matching date
together.

**Progress derives three ways** from that one shape:
- steps with a `completed_date` over total steps (the continents);
- achievement count over `target_count` ("une lettre par an pendant 10 ans", 8/10);
- plain `status` for everything else, which is most of the list.

Counts like "28 / 97 completed (4 archived, excluded from the total)" are derived from
these rows, never stored: the handwritten header already drifted out of date against a
list that runs past 115.

The add-history exists and goes back to *25 février 2020*, but it is recorded as id
ranges ("110-115, 4 août 2026"). That is an input format, not a thing to store: each
range is typed into the `added_date` of the items it covers. Much of it is loose
("probablement autour du 13 août 2021"), which is what `added_precision` is for. The
column always holds a full anchor day and the precision says how much of it to render,
the same convention as `entries.date`. Where even the year is unknown, `added_date` is
null.

`note` carries all the free commentary at any status, whether it qualifies a completion
("ongles galaxy"), comments on something still open ("vu le mal de mer, ça sera
difficile") or explains an archiving. There is no separate description or motivation
field, and **items carry no themes, emotions or events**: they are editorial artifacts,
not entries.

The list is hand-curated in the app. It is small enough that there is no import pass
for it, unlike the prose ([ingestion.md](ingestion.md)).

### Bingo
A 5×5 grid per calendar year; cells get checked off (nice check animation in the app).
`bingos` stays bare: a bingo has a year and nothing else, no title and no theme.

**`bingos`**: `id`, `year`.
**`bingo_cells`**: `id`, `bingo_id`, `row`, `col`, `label`, `icon`, `checked_at`
(null = unchecked), `bucketlist_item_id`, `bucketlist_step_id`.

A cell may point at a bucketlist row: at a whole item ("faire un don à une association
différente chaque mois pour un an", realised through the 2024 bingo) or at one step of a
longer one. At most one of the two FKs is set. On a linked cell `checked_at` is ignored
and the check state comes from the bucketlist row's `completed_date`, so checking it in
either place writes one fact. Declared after the bucketlist tables, since it references
them.

---

> **Media is out of scope for now**: no `media` table yet. Artwork, images, and other
> files will be added later when the book actually needs them; at that point the schema
> gains a `media` table and the files live outside the DB (only references stored).
