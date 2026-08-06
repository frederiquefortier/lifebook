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

-- Canonical people; each individual exists exactly once.
CREATE TABLE people (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    display_name TEXT NOT NULL,
    created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Alternate names that resolve to one person (Mom / Maman / Danielle -> one row).
CREATE TABLE person_aliases (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id  INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
    alias      TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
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
CREATE TABLE person_relationships (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id            INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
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
    person_id      INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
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

-- Geographic points: the map module backbone. App-managed; not seeded.
CREATE TABLE places (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    lat        REAL,
    lng        REAL,
    kind       TEXT,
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
    place_id       INTEGER REFERENCES places(id) ON DELETE RESTRICT,
    -- Who set place_id: 'model' (spaCy NER suggested it, awaiting map-module confirmation)
    -- or 'author'. NULL exactly when place_id is NULL. Same provenance idea as
    -- entry_people.source / the tag join tables (ADR-016, ADR-018).
    place_source   TEXT CHECK (
                       (place_id IS NULL AND place_source IS NULL) OR
                       (place_id IS NOT NULL AND place_source IS NOT NULL
                        AND place_source IN ('model', 'author'))),
    title          TEXT,
    content        TEXT NOT NULL,
    -- Provenance for bulk-imported entries: the originating .docx / Notion page.
    -- NULL for entries created later in the app. Kept so an import stays traceable.
    source         TEXT,
    nsfw_level     INTEGER NOT NULL DEFAULT 0 CHECK (nsfw_level BETWEEN 0 AND 3),
    -- Tag-pass state. `tags_classified_at` is stamped when the classifier has processed
    -- the entry, `tags_reviewed_at` when the author has vetted its tags in the app. Both
    -- are needed because an entry may legitimately end up with no themes and no emotions,
    -- so an absence of join rows cannot tell you whether the work was done.
    tags_classified_at TEXT,
    tags_reviewed_at   TEXT,
    -- Entity-pass (spaCy NER) state, the split-review mirror of the tag pass. A single
    -- `entities_classified_at` marks that the NER pass ran, needed because an entry may
    -- legitimately mention no person and have no place, so an absence of people rows / a
    -- null place_id cannot by itself tell you the work was done. People and places are
    -- vetted in two different app surfaces (the consolidation queue vs the map module), so
    -- each keeps its own review stamp rather than sharing one. See ADR-018.
    entities_classified_at TEXT,
    people_reviewed_at     TEXT,
    place_reviewed_at      TEXT,
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ───────────────────────── Join tables (many-to-many) ─────────────────────

-- A row means the person is mentioned. `source` says who linked them: 'model' (spaCy NER,
-- awaiting confirmation in the consolidation queue) or 'author'. Rejecting a suggestion
-- deletes the row; review state lives on the entry (entries.people_reviewed_at). Same
-- provenance model as the tag join tables (ADR-016, ADR-018).
CREATE TABLE entry_people (
    entry_id   INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    person_id  INTEGER NOT NULL REFERENCES people(id) ON DELETE RESTRICT,
    source     TEXT NOT NULL DEFAULT 'model' CHECK (source IN ('model', 'author')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (entry_id, person_id)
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

CREATE TABLE entry_nsfw_tags (
    entry_id    INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    nsfw_tag_id INTEGER NOT NULL REFERENCES nsfw_tags(id) ON DELETE RESTRICT,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (entry_id, nsfw_tag_id)
);

-- ─────────────────────── Yearly summary (calendar time) ───────────────────

CREATE TABLE yearly_reviews (
    year              INTEGER PRIMARY KEY,
    word_of_year      TEXT,
    retrospective     TEXT,
    annual_stats_json TEXT,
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
    person_id      INTEGER REFERENCES people(id) ON DELETE RESTRICT,
    place_id       INTEGER REFERENCES places(id) ON DELETE RESTRICT,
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
    person_id      INTEGER REFERENCES people(id) ON DELETE RESTRICT,
    place_id       INTEGER REFERENCES places(id) ON DELETE RESTRICT,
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
CREATE INDEX idx_entries_place        ON entries(place_id);

CREATE INDEX idx_person_aliases_person ON person_aliases(person_id);
CREATE INDEX idx_person_aliases_alias  ON person_aliases(alias);
CREATE INDEX idx_person_rel_person     ON person_relationships(person_id);
CREATE INDEX idx_person_rel_type       ON person_relationships(relationship_type_id);
CREATE INDEX idx_person_avatars_person ON person_avatars(person_id, effective_date);

CREATE INDEX idx_entry_people_person   ON entry_people(person_id);
CREATE INDEX idx_entry_themes_theme    ON entry_themes(theme_id);
CREATE INDEX idx_entry_emotions_emotion ON entry_emotions(emotion_id);
CREATE INDEX idx_entry_events_event    ON entry_events(event_id);
CREATE INDEX idx_entry_nsfw_tag        ON entry_nsfw_tags(nsfw_tag_id);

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

CREATE TRIGGER trg_people_updated_at AFTER UPDATE ON people FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE people SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_person_aliases_updated_at AFTER UPDATE ON person_aliases FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE person_aliases SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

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

CREATE TRIGGER trg_places_updated_at AFTER UPDATE ON places FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE places SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_top_categories_updated_at AFTER UPDATE ON top_categories FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE top_categories SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_entries_updated_at AFTER UPDATE ON entries FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE entries SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

CREATE TRIGGER trg_entry_people_updated_at AFTER UPDATE ON entry_people FOR EACH ROW
  WHEN OLD.updated_at = NEW.updated_at
  BEGIN UPDATE entry_people SET updated_at = CURRENT_TIMESTAMP WHERE rowid = NEW.rowid; END;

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

-- No inline seeds. Every Git-owned list (themes, emotions, nsfw_tags, entry_types,
-- relationship_types) is seeded from data/seed/*.csv by seed_labels.py. Editorial and
-- app-managed lists (events, places, top_categories, people) start empty by design.
