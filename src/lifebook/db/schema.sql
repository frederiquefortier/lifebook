-- Lifebook: life.db schema (SQLite).
-- The single source of truth. Generated/maintained by hand from docs/01_building/database.md.
--
-- Conventions (see database.md):
--   * Every id is INTEGER PRIMARY KEY AUTOINCREMENT  -> ids are never reused.
--   * Every table carries created_at / updated_at (TEXT, ISO-8601 via CURRENT_TIMESTAMP);
--     an AFTER UPDATE trigger keeps updated_at current. The WHEN guard prevents recursion.
--   * Dates are TEXT ISO-8601 'YYYY-MM-DD'. date_precision says how to render them.
--   * Foreign keys: join rows CASCADE when their entry is deleted; references to
--     dimension rows (people/themes/...) RESTRICT so a tagged dimension can't vanish.
--   * PRAGMA foreign_keys is per-connection and is enabled by lifebook.db.connect().
--
-- This file is the authoritative baseline. While there is no real data it may be edited
-- and the DB rebuilt with `build_db --force`. Once life.db holds real entries, freeze
-- this file and evolve with additive numbered migrations instead.

PRAGMA user_version = 1;

-- ───────────────────────────── Project config ─────────────────────────────

-- Single-row table: the one constant that can't be derived, the author's birthdate,
-- which makes personal time (age, birthday-to-birthday) computable. Seeded locally from
-- a gitignored file, never committed; see lifebook/db/seed_config.py.
CREATE TABLE config (
    id               INTEGER PRIMARY KEY CHECK (id = 1),
    author_birthdate TEXT NOT NULL CHECK (author_birthdate GLOB '????-??-??'),
    created_at       TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at       TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ───────────────────────── Dimension / lookup tables ──────────────────────

-- Prose-shaped entry types. Runtime copy of data/seed/entry_types.csv.
-- The pipeline matches on `slug`; `name` is the French label the app displays.
CREATE TABLE entry_types (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    slug       TEXT NOT NULL UNIQUE,
    name       TEXT NOT NULL,
    definition TEXT,
    status     TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'deprecated')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Every named thing the writing mentions: people, places, and the culture around them
-- (brands, books, films, games, series, artists, food, institutions). One table because the
-- NER label is not reliable enough to route on. The same person comes back as PER, LOC and
-- MISC across mentions (Éloi: MISC 83 times, PER 6), so the type cannot be a per-mention
-- decision. It is a property of the name, guessed once and corrected by hand (ADR-021).
--
-- `kind` is that correction, and moving something between types is this one column. `unknown`
-- is where a name lands when nothing but MISC ever pointed at it, and it is an honest state,
-- not a failure: most of the culture arrives that way.
--
-- `status = 'dismissed'` is a tombstone. Junk is deleted in the app, but the row stays so the
-- pass recognises the form and never proposes it again. Without it, deleting 'Ça' means it
-- returns from any of its 432 unreviewed entries on the next run. This is the one place the
-- schema stores a negative, and it is per-name, not per-mention (revises ADR-016).
--
-- `lat` / `lng` / `place_kind` only mean anything for a place, and the CHECKs say so.
CREATE TABLE names (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    display_name TEXT NOT NULL,
    -- Who chose display_name: 'model' picked the commonest spelling and a later pass may
    -- pick again, 'author' set it by hand and no pass overwrites it.
    name_source  TEXT NOT NULL DEFAULT 'model' CHECK (name_source IN ('model', 'author')),
    kind         TEXT NOT NULL DEFAULT 'unknown'
                     CHECK (kind IN ('person', 'place', 'culture', 'group', 'unknown')),
    kind_source  TEXT NOT NULL DEFAULT 'model' CHECK (kind_source IN ('model', 'author')),
    status       TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'dismissed')),
    lat          REAL CHECK (lat IS NULL OR kind = 'place'),
    lng          REAL CHECK (lng IS NULL OR kind = 'place'),
    -- home / city / country / venue, for map zoom and clustering.
    place_kind   TEXT CHECK (place_kind IS NULL OR kind = 'place'),
    -- What a culture row is (musique, jeux, livres, restaurants, …), drawn from the same
    -- app-managed list the yearly tops use rather than a second vocabulary about the same
    -- subject. Optional: 'indéterminé' is a fine resting state and nothing forces the author
    -- to type culture at all. What it buys is one join between what was ranked that year and
    -- what was actually written about (ADR-027).
    culture_category_id INTEGER REFERENCES top_categories(id) ON DELETE RESTRICT
                     CHECK (culture_category_id IS NULL OR kind = 'culture'),
    created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Who is in a named set of people ('le trio', 'la squad D&D'). Both columns point at names;
-- triggers enforce that one is a group and the other a person.
--
-- Undated on purpose. Tagging a group WRITES an entry_names row per member rather than
-- deriving presence from this table, so membership as it stood that day is already frozen in
-- those rows. Deriving instead would rewrite who was in every past entry the moment someone
-- joins or leaves, the same reproducibility failure that makes person_avatars append-only,
-- and it could not express the trio meeting without Noémie without storing a negative (ADR-025).
CREATE TABLE name_members (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id   INTEGER NOT NULL REFERENCES names(id) ON DELETE CASCADE,
    person_id  INTEGER NOT NULL REFERENCES names(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (group_id, person_id)
);

-- Every spelling that resolves to one name (Mom / Maman / Danielle, Ozone / Café Ozone,
-- Google / google). The NER pass records all of them, including the one currently used as
-- `display_name`: that is what lets the author rename a row without the old spellings
-- ceasing to resolve and arriving again as a brand new row on the next pass.
CREATE TABLE name_aliases (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name_id    INTEGER NOT NULL REFERENCES names(id) ON DELETE CASCADE,
    alias      TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (name_id, alias)
);

-- Relationship taxonomy. Runtime copy of data/seed/relationship_types.csv.
CREATE TABLE relationship_types (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    slug       TEXT NOT NULL UNIQUE,
    name       TEXT NOT NULL,
    definition TEXT,
    status     TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'deprecated')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- How a relationship evolves over time; one person may hold several at once.
-- person_id points at a names row whose kind is 'person'; a trigger enforces that, since a
-- foreign key can only check the row exists (ADR-021).
CREATE TABLE person_relationships (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id            INTEGER NOT NULL REFERENCES names(id) ON DELETE CASCADE,
    relationship_type_id INTEGER NOT NULL REFERENCES relationship_types(id) ON DELETE RESTRICT,
    start_date           TEXT,
    end_date             TEXT,
    created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- A person's face, composed in the app from hand-drawn parts and stored as JSON so it stays
-- editable. Append-only: a person keeps every look they ever had, and the renderer takes the
-- latest row at or before the volume's end date, so regenerating an old volume years later
-- still shows the faces of that time.
--
-- `composition` is {slot: {part, colour}} (face shape, hair, eyes, ...). No image path here:
-- the rendered file is derived, exported by Python beside the other exports.
--
-- The app writes a new row only when the person's look changed. Fixing a badly drawn part
-- updates the current row instead, otherwise every correction becomes permanent history and
-- old volumes keep the mistake.
CREATE TABLE person_avatars (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id      INTEGER NOT NULL REFERENCES names(id) ON DELETE CASCADE,
    effective_date TEXT NOT NULL CHECK (effective_date GLOB '????-??-??'),
    composition    TEXT NOT NULL,
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (person_id, effective_date)
);

-- Closed, versioned theme list. Runtime copy of data/seed/themes.csv.
CREATE TABLE themes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    slug       TEXT NOT NULL UNIQUE,
    name       TEXT NOT NULL,
    definition TEXT,
    status     TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'deprecated')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Closed, versioned emotion list. Runtime copy of data/seed/emotions.csv.
-- valence (-1..+1, unpleasant..pleasant) and arousal (0..1, calm..activated) place each
-- emotion on the 2-D mood meter; `family` is its slug in the 9-family wheel for grouped
-- views. valence × per-entry intensity drives the continuous "emotional climate" curve.
CREATE TABLE emotions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    slug       TEXT NOT NULL UNIQUE,
    name       TEXT NOT NULL,
    definition TEXT,
    status     TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'deprecated')),
    valence    REAL,
    arousal    REAL,
    family     TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Closed sensitivity-category list. Runtime copy of data/seed/nsfw_tags.csv.
-- (The 0-3 intensity LEVEL is a separate column on entries.)
CREATE TABLE nsfw_tags (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    slug       TEXT NOT NULL UNIQUE,
    name       TEXT NOT NULL,
    definition TEXT,
    status     TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'deprecated')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Named happenings that group entries (a trip, a milestone). App-managed; not seeded.
CREATE TABLE events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    start_date TEXT,
    end_date   TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Kinds of yearly "top" list (songs, games, ...). App-managed select-or-add; not seeded.
CREATE TABLE top_categories (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    slug       TEXT NOT NULL UNIQUE,
    name       TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ───────────────────────────── Core content ───────────────────────────────

-- The atomic unit: one dated, taggable, analyzable piece of content.
CREATE TABLE entries (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    date           TEXT NOT NULL CHECK (date GLOB '????-??-??'),
    -- Optional span end for a passage covering a range of days ('1 au 23 novembre').
    -- NULL for the vast majority: a single-dated entry. Must not precede `date`.
    -- `date_precision` stays 'day' for a range (both ends are known days); the span
    -- lives in `end_date`, so rendering checks end_date, not precision, to detect a range.
    end_date       TEXT CHECK (end_date IS NULL OR
                       (end_date GLOB '????-??-??' AND end_date >= date)),
    date_precision TEXT NOT NULL DEFAULT 'day'
                       CHECK (date_precision IN ('day', 'week', 'month', 'year')),
    entry_type_id  INTEGER NOT NULL REFERENCES entry_types(id) ON DELETE RESTRICT,
    title          TEXT,
    content        TEXT NOT NULL,
    -- Provenance for bulk-imported entries: the originating .docx / Notion page.
    -- NULL for entries created later in the app. Kept so an import stays traceable.
    source         TEXT,
    -- Sensitivity is an audience question, not a shield between the author and their own
    -- writing: the categories in entry_nsfw_tags decide what a volume includes, and this
    -- level decides how the book presents what is included, from nothing to a warning page
    -- (ADR-024). The local model proposes both, so the level carries provenance and its own
    -- review stamp, exactly like the tag and entity passes above.
    nsfw_level     INTEGER NOT NULL DEFAULT 0 CHECK (nsfw_level BETWEEN 0 AND 3),
    nsfw_source    TEXT NOT NULL DEFAULT 'author' CHECK (nsfw_source IN ('model', 'author')),
    nsfw_classified_at TEXT,
    nsfw_reviewed_at   TEXT,
    -- Tag-pass state. `tags_classified_at` is stamped when the classifier has processed
    -- the entry, `tags_reviewed_at` when the author has vetted its tags in the app. Both
    -- are needed because an entry may legitimately end up with no themes and no emotions,
    -- so an absence of join rows cannot tell you whether the work was done.
    --
    -- Every *_reviewed_at below records when the author LAST LOOKED, not that the entry is
    -- done. "Needs attention" is derived: a source='model' row created after the stamp, or
    -- updated_at past it (the prose was edited since). That is what lets a better classifier
    -- prompt be re-run over the corpus without erasing 1151 entries' worth of review, and
    -- what lets an entry honestly read "relue le 3 mars, 2 nouvelles suggestions" (ADR-026).
    tags_classified_at TEXT,
    tags_reviewed_at   TEXT,
    -- Entity-pass (spaCy NER) state. `entities_classified_at` marks that the pass ran, needed
    -- because an entry may legitimately name nothing at all, so an absence of entry_names rows
    -- cannot by itself tell you the work was done. One review stamp, not two: people, places
    -- and culture are one queue now that they are one table (ADR-021). It covers vetting the
    -- *mentions inside this entry*; typing a name itself is a global decision whose state is
    -- names.kind_source, and it needs no stamp here (ADR-026).
    entities_classified_at TEXT,
    names_reviewed_at      TEXT,
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ───────────────────────── Join tables (many-to-many) ─────────────────────

-- A row means the name is mentioned in the entry. `source` says who linked it: 'model'
-- (the NER pass, awaiting confirmation) or 'author'. Rejecting one mention deletes the row;
-- rejecting the name itself is names.status = 'dismissed'. Review state lives on the entry
-- (entries.names_reviewed_at). Same provenance model as the tag join tables (ADR-016).
CREATE TABLE entry_names (
    entry_id   INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    name_id    INTEGER NOT NULL REFERENCES names(id) ON DELETE RESTRICT,
    source     TEXT NOT NULL DEFAULT 'model' CHECK (source IN ('model', 'author')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (entry_id, name_id)
);

-- A tag row means the tag applies. Rejecting a suggestion deletes the row, so these
-- tables never carry a negative. `source` says who put it there and never changes;
-- whether it has been reviewed lives on the entry (`entries.tags_reviewed_at`), because
-- review is an act on an entry, not on one tag. The four states that result:
--   suggested  source='model',  entry not yet reviewed
--   confirmed  source='model',  entry reviewed
--   rejected   the row is gone
--   author     source='author'  (tagged by hand, true on arrival)
CREATE TABLE entry_themes (
    entry_id   INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    theme_id   INTEGER NOT NULL REFERENCES themes(id) ON DELETE RESTRICT,
    source     TEXT NOT NULL DEFAULT 'model' CHECK (source IN ('model', 'author')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (entry_id, theme_id)
);

-- `intensity` (0..1) is how strongly the emotion reads in this entry; the classifier maps
-- a coarse légère/modérée/forte onto it. valence × intensity is the emotional climate curve.
CREATE TABLE entry_emotions (
    entry_id   INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    emotion_id INTEGER NOT NULL REFERENCES emotions(id) ON DELETE RESTRICT,
    intensity  REAL CHECK (intensity IS NULL OR (intensity > 0 AND intensity <= 1)),
    source     TEXT NOT NULL DEFAULT 'model' CHECK (source IN ('model', 'author')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (entry_id, emotion_id)
);

CREATE TABLE entry_events (
    entry_id   INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    event_id   INTEGER NOT NULL REFERENCES events(id) ON DELETE RESTRICT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (entry_id, event_id)
);

-- What the sensitive content is about. These decide what a volume includes, because sharing
-- is not a linear scale: printing deuil for family and not sexualité is a normal choice and
-- no number orders it. Machine-proposed like any other tag, so it carries provenance (ADR-024).
CREATE TABLE entry_nsfw_tags (
    entry_id    INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    nsfw_tag_id INTEGER NOT NULL REFERENCES nsfw_tags(id) ON DELETE RESTRICT,
    source      TEXT NOT NULL DEFAULT 'model' CHECK (source IN ('model', 'author')),
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (entry_id, nsfw_tag_id)
);

-- A marked span of the author's own prose: "this one is worth keeping". The only dimension
-- in the schema with no model involvement, so there is no `source` column to write.
--
-- `text` IS the source of truth and is what gets printed. The offsets are a convenience
-- anchor into entries.content (0-based, into the stored Markdown, never into rendered output,
-- which would tie the data to whichever renderer is current). Resolution is derived at read
-- time and never stored: text still at the offsets means clean, a single exact match
-- elsewhere means the prose above it shifted and the app re-anchors silently, and zero or
-- several matches means the position is genuinely unknown. The quote survives either way,
-- which is the whole point of storing it (ADR-022).
--
-- No `kind` and no `note`: a taxonomy of highlights would be invented before a single book
-- exists, and unlike book_citations there is no other author to react to. Overlaps are
-- allowed and a highlight may span paragraphs.
CREATE TABLE entry_highlights (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id     INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    text         TEXT NOT NULL,
    start_offset INTEGER NOT NULL CHECK (start_offset >= 0),
    end_offset   INTEGER NOT NULL CHECK (end_offset > start_offset),
    created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ─────────────────────── Yearly summary (calendar time) ───────────────────

-- The editorial part of a year: the word, the retrospective prose. No stats column. Counts
-- are derived from the entries in the range, the same rule as the bucketlist fraction
-- (ADR-019); a stored annual_stats_json was the one place in the schema where a number could
-- disagree with the rows under it.
CREATE TABLE yearly_reviews (
    year              INTEGER PRIMARY KEY,
    word_of_year      TEXT,
    retrospective     TEXT,
    created_at        TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ───────────────────────────── Yearly tops ────────────────────────────────

CREATE TABLE top_lists (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    year        INTEGER NOT NULL,
    category_id INTEGER NOT NULL REFERENCES top_categories(id) ON DELETE RESTRICT,
    title       TEXT,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE top_list_items (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    list_id    INTEGER NOT NULL REFERENCES top_lists(id) ON DELETE CASCADE,
    rank       INTEGER NOT NULL,
    label      TEXT NOT NULL,
    detail     TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ─────────────────────────── Structured content ───────────────────────────

CREATE TABLE books (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    title          TEXT NOT NULL,
    author         TEXT,
    commentary     TEXT,
    date           TEXT,
    date_precision TEXT NOT NULL DEFAULT 'day'
                       CHECK (date_precision IN ('day', 'week', 'month', 'year')),
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE book_citations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id    INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    rank       INTEGER,
    text       TEXT NOT NULL,
    reflection TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE alphabets (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    year       INTEGER NOT NULL,
    title      TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE alphabet_items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    alphabet_id INTEGER NOT NULL REFERENCES alphabets(id) ON DELETE CASCADE,
    position    INTEGER,
    letter      TEXT,
    word        TEXT,
    text        TEXT,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- A single running list (not per year): goals added, completed, or archived over time.
-- Hand-curated in the app; there is no import pass for it (ADR-019).
CREATE TABLE bucketlist_items (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    text           TEXT NOT NULL,
    -- Free commentary, valid at any status: a qualifier on a completion ('ongles galaxy'),
    -- an aside on something still open ('vu le mal de mer, ça sera difficile'), or the
    -- reason an item was archived. There is no separate description or motivation field.
    note           TEXT,
    status         TEXT NOT NULL DEFAULT 'active'
                       CHECK (status IN ('active', 'completed', 'archived')),
    -- The three life dates, each with its own precision. All nullable: the add-history was
    -- kept loosely and much of it is a year or a rough month ('probablement autour du
    -- 13 août 2021'), so the column holds the best anchor day and the precision says how
    -- much of it to show. Distinct from created_at/updated_at, which are row stamps.
    added_date     TEXT CHECK (added_date IS NULL OR added_date GLOB '????-??-??'),
    added_precision TEXT NOT NULL DEFAULT 'day'
                       CHECK (added_precision IN ('day', 'week', 'month', 'year')),
    completed_date TEXT CHECK (completed_date IS NULL OR completed_date GLOB '????-??-??'),
    completed_precision TEXT NOT NULL DEFAULT 'day'
                       CHECK (completed_precision IN ('day', 'week', 'month', 'year')),
    archived_date  TEXT CHECK (archived_date IS NULL OR archived_date GLOB '????-??-??'),
    archived_precision TEXT NOT NULL DEFAULT 'day'
                       CHECK (archived_precision IN ('day', 'week', 'month', 'year')),
    -- Set only for items whose goal is a count rather than a set of named steps
    -- ("m'écrire une lettre par an pendant 10 ans, 8/10"). Progress is then the
    -- achievement count over this. NULL for everything else.
    target_count   INTEGER CHECK (target_count IS NULL OR target_count > 0),
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- The named parts of an item that has them ('Amérique', 'Europe', 'Afrique', …).
-- Only some items have steps, and an unfinished step is a row with no completed_date:
-- an empty 'Afrique :' is the point of the item, so the row has to exist while empty.
CREATE TABLE bucketlist_steps (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id        INTEGER NOT NULL REFERENCES bucketlist_items(id) ON DELETE CASCADE,
    position       INTEGER,
    label          TEXT NOT NULL,
    -- A step is often a person or a place: one letter per proche, one village per ancestor.
    person_id      INTEGER REFERENCES names(id) ON DELETE RESTRICT,
    place_id       INTEGER REFERENCES names(id) ON DELETE RESTRICT,
    status         TEXT NOT NULL DEFAULT 'active'
                       CHECK (status IN ('active', 'completed', 'archived')),
    added_date     TEXT CHECK (added_date IS NULL OR added_date GLOB '????-??-??'),
    added_precision TEXT NOT NULL DEFAULT 'day'
                       CHECK (added_precision IN ('day', 'week', 'month', 'year')),
    completed_date TEXT CHECK (completed_date IS NULL OR completed_date GLOB '????-??-??'),
    completed_precision TEXT NOT NULL DEFAULT 'day'
                       CHECK (completed_precision IN ('day', 'week', 'month', 'year')),
    archived_date  TEXT CHECK (archived_date IS NULL OR archived_date GLOB '????-??-??'),
    archived_precision TEXT NOT NULL DEFAULT 'day'
                       CHECK (archived_precision IN ('day', 'week', 'month', 'year')),
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- One dated thing that happened, with a caption. Many per item or per step: Europe was
-- reached in 2015 and visited again in 2019, 2020, 2022, 2023, 2024 and 2026, and the
-- paper-book-in-French item was done twice. completed_date says when a step first
-- counted; these say what happened.
CREATE TABLE bucketlist_achievements (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id        INTEGER NOT NULL REFERENCES bucketlist_items(id) ON DELETE CASCADE,
    step_id        INTEGER REFERENCES bucketlist_steps(id) ON DELETE CASCADE,
    date           TEXT NOT NULL CHECK (date GLOB '????-??-??'),
    -- Much of the history is year-only, so this is not decorative.
    date_precision TEXT NOT NULL DEFAULT 'day'
                       CHECK (date_precision IN ('day', 'week', 'month', 'year')),
    note           TEXT,
    person_id      INTEGER REFERENCES names(id) ON DELETE RESTRICT,
    place_id       INTEGER REFERENCES names(id) ON DELETE RESTRICT,
    -- Optional link to the letter that tells the story. An achievement is a record with a
    -- caption and stands on its own; most will never have one (ADR-019).
    entry_id       INTEGER REFERENCES entries(id) ON DELETE SET NULL,
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Declared after the bucketlist tables because its cells reference them.
CREATE TABLE bingos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    year       INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE bingo_cells (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    bingo_id   INTEGER NOT NULL REFERENCES bingos(id) ON DELETE CASCADE,
    "row"      INTEGER,
    "col"      INTEGER,
    label      TEXT,
    icon       TEXT,
    -- NULL = unchecked. Ignored on a linked cell: when the cell points at a bucketlist
    -- row, that row's completed_date is the single truth and checking the cell writes
    -- there. Two stored checkmarks would drift (ADR-019).
    checked_at TEXT,
    -- A cell may stand for a whole bucketlist item ('faire un don à une association
    -- différente chaque mois pour un an', realised through the 2024 bingo) or for one
    -- step of a longer one. At most one of the two is set.
    bucketlist_item_id INTEGER REFERENCES bucketlist_items(id) ON DELETE SET NULL,
    bucketlist_step_id INTEGER REFERENCES bucketlist_steps(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (bucketlist_item_id IS NULL OR bucketlist_step_id IS NULL)
);

-- ───────────────────────────────── Indexes ────────────────────────────────

CREATE INDEX idx_entries_date         ON entries(date);
CREATE INDEX idx_entries_entry_type   ON entries(entry_type_id);

CREATE INDEX idx_name_aliases_name     ON name_aliases(name_id);
CREATE INDEX idx_name_aliases_alias    ON name_aliases(alias);
CREATE INDEX idx_names_kind            ON names(kind, status);
CREATE INDEX idx_person_rel_person     ON person_relationships(person_id);
CREATE INDEX idx_person_rel_type       ON person_relationships(relationship_type_id);
CREATE INDEX idx_person_avatars_person ON person_avatars(person_id, effective_date);
CREATE INDEX idx_names_culture_category ON names(culture_category_id);
CREATE INDEX idx_name_members_group     ON name_members(group_id);
CREATE INDEX idx_name_members_person    ON name_members(person_id);

CREATE INDEX idx_entry_names_name      ON entry_names(name_id);
CREATE INDEX idx_entry_themes_theme    ON entry_themes(theme_id);
CREATE INDEX idx_entry_emotions_emotion ON entry_emotions(emotion_id);
CREATE INDEX idx_entry_events_event    ON entry_events(event_id);
CREATE INDEX idx_entry_nsfw_tag        ON entry_nsfw_tags(nsfw_tag_id);
CREATE INDEX idx_entry_highlights_entry ON entry_highlights(entry_id);

CREATE INDEX idx_top_lists_category    ON top_lists(category_id);
CREATE INDEX idx_top_lists_year        ON top_lists(year);
CREATE INDEX idx_top_list_items_list   ON top_list_items(list_id);

CREATE INDEX idx_book_citations_book   ON book_citations(book_id);
CREATE INDEX idx_alphabet_items_alpha  ON alphabet_items(alphabet_id);
CREATE INDEX idx_bingo_cells_bingo     ON bingo_cells(bingo_id);

CREATE INDEX idx_bucketlist_steps_item ON bucketlist_steps(item_id);
CREATE INDEX idx_bucketlist_ach_item   ON bucketlist_achievements(item_id);
CREATE INDEX idx_bucketlist_ach_step   ON bucketlist_achievements(step_id);
CREATE INDEX idx_bucketlist_ach_date   ON bucketlist_achievements(date);

-- ───────────── updated_at triggers (one per table; WHEN guard = no recursion) ─────────────
-- Pattern: bump updated_at only when the caller didn't already change it, so the
-- trigger's own UPDATE doesn't re-fire. rowid works uniformly across all tables.

CREATE TRIGGER trg_config_updated_at AFTER UPDATE ON config FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE config SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_entry_types_updated_at AFTER UPDATE ON entry_types FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE entry_types SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_names_updated_at AFTER UPDATE ON names FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE names SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_name_aliases_updated_at AFTER UPDATE ON name_aliases FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE name_aliases SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_relationship_types_updated_at AFTER UPDATE ON relationship_types FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE relationship_types SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_person_relationships_updated_at AFTER UPDATE ON person_relationships FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE person_relationships SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_person_avatars_updated_at AFTER UPDATE ON person_avatars FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE person_avatars SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_themes_updated_at AFTER UPDATE ON themes FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE themes SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_emotions_updated_at AFTER UPDATE ON emotions FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE emotions SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_nsfw_tags_updated_at AFTER UPDATE ON nsfw_tags FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE nsfw_tags SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_events_updated_at AFTER UPDATE ON events FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE events SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_top_categories_updated_at AFTER UPDATE ON top_categories FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE top_categories SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_entries_updated_at AFTER UPDATE ON entries FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE entries SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_entry_names_updated_at AFTER UPDATE ON entry_names FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE entry_names SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_entry_themes_updated_at AFTER UPDATE ON entry_themes FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE entry_themes SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_entry_emotions_updated_at AFTER UPDATE ON entry_emotions FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE entry_emotions SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_entry_events_updated_at AFTER UPDATE ON entry_events FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE entry_events SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_entry_nsfw_tags_updated_at AFTER UPDATE ON entry_nsfw_tags FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE entry_nsfw_tags SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_entry_highlights_updated_at AFTER UPDATE ON entry_highlights FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE entry_highlights SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_name_members_updated_at AFTER UPDATE ON name_members FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE name_members SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_yearly_reviews_updated_at AFTER UPDATE ON yearly_reviews FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE yearly_reviews SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_top_lists_updated_at AFTER UPDATE ON top_lists FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE top_lists SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_top_list_items_updated_at AFTER UPDATE ON top_list_items FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE top_list_items SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_books_updated_at AFTER UPDATE ON books FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE books SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_book_citations_updated_at AFTER UPDATE ON book_citations FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE book_citations SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_alphabets_updated_at AFTER UPDATE ON alphabets FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE alphabets SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_alphabet_items_updated_at AFTER UPDATE ON alphabet_items FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE alphabet_items SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_bingos_updated_at AFTER UPDATE ON bingos FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE bingos SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_bingo_cells_updated_at AFTER UPDATE ON bingo_cells FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE bingo_cells SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_bucketlist_items_updated_at AFTER UPDATE ON bucketlist_items FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE bucketlist_items SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_bucketlist_steps_updated_at AFTER UPDATE ON bucketlist_steps FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE bucketlist_steps SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_bucketlist_ach_updated_at AFTER UPDATE ON bucketlist_achievements FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE bucketlist_achievements SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

-- ───────── kind guards (a foreign key checks the row, not what it is) ─────────
-- names is one table, so `person_id INTEGER REFERENCES names(id)` cannot stop a relationship
-- or an avatar being attached to a café. These say so out loud, at write time, in the DB
-- rather than in whichever client happens to be writing (ADR-021).

CREATE TRIGGER trg_person_rel_is_person BEFORE INSERT ON person_relationships FOR EACH ROW
  WHEN (SELECT kind FROM names WHERE id = NEW.person_id) <> 'person'
  BEGIN SELECT RAISE(ABORT, 'person_relationships.person_id must reference a names row of kind person'); END;

CREATE TRIGGER trg_person_avatar_is_person BEFORE INSERT ON person_avatars FOR EACH ROW
  WHEN (SELECT kind FROM names WHERE id = NEW.person_id) <> 'person'
  BEGIN SELECT RAISE(ABORT, 'person_avatars.person_id must reference a names row of kind person'); END;

CREATE TRIGGER trg_name_member_is_person BEFORE INSERT ON name_members FOR EACH ROW
  WHEN (SELECT kind FROM names WHERE id = NEW.person_id) <> 'person'
  BEGIN SELECT RAISE(ABORT, 'name_members.person_id must reference a names row of kind person'); END;

CREATE TRIGGER trg_name_member_is_group BEFORE INSERT ON name_members FOR EACH ROW
  WHEN (SELECT kind FROM names WHERE id = NEW.group_id) <> 'group'
  BEGIN SELECT RAISE(ABORT, 'name_members.group_id must reference a names row of kind group'); END;

-- Changing a kind is the whole point of the unified table, but it must not orphan the
-- person-only rows that were attached while it was still a person.
CREATE TRIGGER trg_kind_change_keeps_person BEFORE UPDATE OF kind ON names FOR EACH ROW
  WHEN OLD.kind = 'person' AND NEW.kind <> 'person'
   AND (EXISTS (SELECT 1 FROM person_relationships WHERE person_id = OLD.id)
        OR EXISTS (SELECT 1 FROM person_avatars WHERE person_id = OLD.id)
        OR EXISTS (SELECT 1 FROM name_members WHERE person_id = OLD.id))
  BEGIN SELECT RAISE(ABORT, 'cannot leave kind person while relationships, avatars or group memberships exist'); END;

CREATE TRIGGER trg_kind_change_keeps_group BEFORE UPDATE OF kind ON names FOR EACH ROW
  WHEN OLD.kind = 'group' AND NEW.kind <> 'group'
   AND EXISTS (SELECT 1 FROM name_members WHERE group_id = OLD.id)
  BEGIN SELECT RAISE(ABORT, 'cannot leave kind group while members exist'); END;

-- ─────────────────────────────────── Views ───────────────────────────────────
-- The unified table is a storage decision. Clients still ask for people, places and culture,
-- and never have to remember the kind filter or the dismissed rows.

CREATE VIEW v_people AS
  SELECT id, display_name, name_source, kind_source, created_at, updated_at
  FROM names WHERE kind = 'person' AND status = 'active';

CREATE VIEW v_places AS
  SELECT id, display_name, name_source, kind_source, lat, lng, place_kind, created_at, updated_at
  FROM names WHERE kind = 'place' AND status = 'active';

CREATE VIEW v_culture AS
  SELECT id, display_name, name_source, kind_source, culture_category_id, created_at, updated_at
  FROM names WHERE kind = 'culture' AND status = 'active';

CREATE VIEW v_groups AS
  SELECT id, display_name, name_source, kind_source, created_at, updated_at
  FROM names WHERE kind = 'group' AND status = 'active';

-- Highlights whose sentence can no longer be found in the entry: not at the stored offsets,
-- and nowhere else either. The text is intact and still printable, only its position is lost,
-- so this is a small review list ("citations détachées") rather than an error. The
-- re-anchorable case, where the quote moved but is still unique in the text, is resolved in
-- Python and never reaches here (ADR-022). Offsets are 0-based; substr() is 1-based.
CREATE VIEW v_highlights_detached AS
  SELECT h.id, h.entry_id, h.text, h.start_offset, h.end_offset
  FROM entry_highlights h JOIN entries e ON e.id = h.entry_id
  WHERE substr(e.content, h.start_offset + 1, h.end_offset - h.start_offset) <> h.text
    AND instr(e.content, h.text) = 0;

-- The triage queue: what the pass found and the author has not typed yet, commonest first.
CREATE VIEW v_name_queue AS
  SELECT n.id, n.display_name, n.kind, n.kind_source, count(en.entry_id) AS entries
  FROM names n JOIN entry_names en ON en.name_id = n.id
  WHERE n.status = 'active' AND n.kind_source = 'model'
  GROUP BY n.id ORDER BY entries DESC;

-- No inline seeds. Every Git-owned list (themes, emotions, nsfw_tags, entry_types,
-- relationship_types) is seeded from data/seed/*.csv by seed_labels.py. Editorial and
-- app-managed lists (events, top_categories, names) start empty by design.
