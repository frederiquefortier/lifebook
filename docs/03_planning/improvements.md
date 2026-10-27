# Improvements

Track future enhancements and feature ideas. Review this file during planning sessions to prioritize next steps.

<!-- Newest first: a new idea goes directly below this line. Template at the bottom. -->

### 2026-10-27 - Template lists: plus & moins, en ce moment, le figuier

**Description:**
- A template picker when starting to write, and three list templates beside the letter and
  the question. Designed in [07-templates.md](../00_briefing/designs/07-templates.md).
- *Plus & moins*: a title and two columns. *En ce moment*: a date and seventeen fixed
  fields, labelled in English for now as the author gave them. *Le figuier*: a title and a
  list, each line drawn in a fig on a tree, each fig hanging, picked or fallen.
- A *reading*, *listening* or *watching* line can link to a culture name, and linking it adds
  the work to that year's top list for its category, unranked.
- A fig-tree view of the bucketlist: render only, the goals' status decides where each fig
  hangs (on the branch, ripe, fallen for *Retiré*).

**Motivation:**
- These lists already exist on paper and in the letters, and they have no home: forced into
  `entries` they would be classified as prose, and the classifier would invent themes from a
  line like "je bois : du thé vert".
- The bucketlist is the most visual section of the book and currently renders as text (see
  "Photos on bucketlist achievements" below). The fig tree gives it a picture without media.

**Potential Approach:**
- Structured content, not entries, on the precedent of [ADR-019](../01_building/decisions.md):
  no themes, emotions, names or `nsfw_level`.
- One generic pair of tables rather than one pair per template, since all three are the same
  shape (a dated, titled list whose lines may belong to a named slot):
  - `list_templates` (`id`, `slug`, `name`, `definition`, `has_status`, `status`) and
    `list_template_fields` (`id`, `template_id`, `position`, `slug`, `label`,
    `links_culture`), seeded from CSV like `entry_types` ([ADR-005](../01_building/decisions.md)).
    Fields: `more` / `less` for plus & moins, the seventeen for en ce moment (`reading`,
    `playing`, … `considering`, label = the slug for now), none for the fig tree.
    `links_culture` is set on `reading`, `listening` and `watching`; `has_status` on the
    fig tree.
  - `lists` (`id`, `template_id`, `title`, `date`, `date_precision`, `created_at`,
    `updated_at`) and `list_items` (`id`, `list_id`, `field_id`, `position`, `text`,
    `name_id`, `status`, `status_date`, `status_precision`). Triggers check that `field_id`
    belongs to the list's template (null only for a template with no fields), that `name_id`
    is set only on a `links_culture` field and points at a `culture` name, and that `status`
    is set only on a `has_status` template.
- Fig state reuses the bucketlist vocabulary, `active` / `completed` / `archived`, rendered
  *sur l'arbre* / *cueillie* / *tombée*. One vocabulary means the bucketlist fig-tree view
  and a standalone fig tree draw from the same code. Like the bucketlist, a date with its own
  precision says when, and nothing is deleted.
- **Linking feeds the yearly tops.** When a line is linked to a name, the app adds that name
  to the `top_lists` row for the list's year and the name's `culture_category_id`, creating
  the list if the year has none. That needs two changes to `top_list_items`: a nullable
  `name_id` (with `UNIQUE (list_id, name_id)`, so the same book on three cards is added once),
  and a nullable `rank`, where null means "à classer". If the name has no category, the app
  asks for one then, which also types the name ([ADR-027](../01_building/decisions.md)).
- The top row is written once and then belongs to the tops: deleting the line later does not
  remove it, so a ranked list never changes behind the author's back.
- Several rows per field are allowed (two books at once), ordered by `position`. An unfilled
  field simply has no row, so "empty fields don't render" needs no flag.
- Adding a fourth template is then a seed-CSV edit, not a schema change. A field is never
  deleted from the seed, only marked `deprecated`, so old cards keep rendering.
- The bucketlist fig tree changes nothing in the schema.

**Priority:**
- [ ] High - Critical improvement
- [x] Medium - Nice to have
- [ ] Low - Future consideration

**Dependencies:**
- The curation app ([ADR-006](../01_building/decisions.md)), since these are hand-entered.
- The schema change itself needs an ADR once the shape is agreed, and `database.md` follows
  the code, so it is documented there only when `schema.sql` has it.
- `top_list_items` gaining `name_id` and a nullable `rank` touches the yearly tops, which
  arrive via ingestion; the ingest side has to accept unranked rows too.
- The fig-tree drawing is stored with the avatar parts in the app's assets, not in `life.db`.
- No import pass: the few lists already in the Drive letters are retyped in the app, like the
  bucketlist. Their letters keep whatever `skip` override they need meanwhile
  ([ADR-015](../01_building/decisions.md)).
- No default category per field: the author picks it (watching covers films and series
  alike). A linked name that already has a category keeps it; one without is asked for.

**Status:**
- [x] Proposed
- [ ] In Progress
- [ ] Completed
- [ ] Deferred

---

### 2026-08-17 - Commentary: notes written on reread

**Description:**
- A place to write a note on an entry at reread time, without touching the entry. "I was
  wrong about this", "this is where it started", "I had forgotten her name entirely." The
  prose stays what was written then; the note is what the author thinks now.
- Each note carries its own date, so an entry from 2018 can hold a note from 2026 and
  another from 2031, and they read as a stack in chronological order.
- Open at the outset: whether a note attaches to the whole entry, to a span of it, or both.

**Motivation:**
- The archive has one voice and one clock right now: the author at the moment of writing.
  Rereading is the other half of keeping a journal, and today it leaves no trace at all.
  Editing the entry to add hindsight would destroy the only thing the entry is good for.
- It is what the two-clocks principle asks for
  ([vision](../00_briefing/inspirations/vision.md#principles)) at entry level: calendar time
  says when it happened, the note says when it was reread and understood differently.
- It gives the book a second register. A page can carry the entry as written and a marginal
  note dated years later, which is a real editorial device and not a data problem.
- `entry_highlights` deliberately shipped with no `note` column ([ADR-022](../01_building/decisions.md)),
  on the grounds that a taxonomy of highlights would be invented before a book exists. That
  reasoning was about *classifying* highlights. Wanting to say something about a passage is a
  different need and this is where it goes.

**Potential Approach:**
- A table of its own, one row per note: entry, text, the date it was written, timestamps.
  Never derived, never model-written, so no `source` column, same reasoning as
  `entry_highlights`.
- The dated part is the design decision. `written_on` has to be a real column and not
  `created_at` doing double duty, because a note may be backdated ("this is what I thought
  when I reread the 2015 volume") and because `created_at` is bookkeeping the author never
  sees.
- If a note can attach to a span, the anchoring problem is already solved:
  [ADR-022](../01_building/decisions.md) settled it for highlights, text as truth and offsets
  as a convenience that re-anchors or admits it is lost. The cheap version is a nullable
  `entry_highlight_id` on the note, so a note is either on the entry or on a highlight the
  author already marked, and no second anchoring scheme enters the schema.
- The renderer needs to know what to do with notes in a printed volume: marginal, footnote,
  a block after the entry, or excluded. That is a design question, not a schema one, and it
  can wait.

**Priority:**
- [ ] High - Critical improvement
- [x] Medium - Nice to have
- [ ] Low - Future consideration

**Dependencies:**
- The curation app ([ADR-006](../01_building/decisions.md)), since rereading is the gesture
  and there is nowhere else to make it.
- Sits next to [assigning a name to a selection](#2026-08-06---assign-a-name-to-a-selection-not-just-to-the-entry):
  both put something on a passage rather than on an entry, and they should not each invent
  their own anchoring.
- Still pre-cutover ([ADR-010](../01_building/decisions.md)), so the table is a plain
  `schema.sql` edit today and a migration after the first app-created data.

**Status:**
- [x] Proposed
- [ ] In Progress
- [ ] Completed
- [ ] Deferred

---

### 2026-08-06 - Assign a name to a selection, not just to the entry

> **The open question below has a precedent (2026-08-11).**
> [ADR-022](../01_building/decisions.md) made the same trade for highlights and chose the
> span table: the quoted text is the truth, the character offsets are a convenience, and
> drift is derived and surfaced rather than silently mis-marking a sentence. The prose stays
> the author's words. Applying that here means a name span is stored the same way and the
> importer never writes markup into `content`. The design pass also settled the visible half:
> extraits, personnes and lieux are three highlighters over the prose
> ([designs](../00_briefing/designs/README.md)), so the marking is committed to and the
> storage question is what is left.

**Description:**
- Today a name is attached to a whole entry (`entry_names`). The author wants to select a
  passage and say *this* is who it is about: highlight the words, pick a name, done. Both
  levels stay, the entry-wide tag and the span.
- Each `kind` gets a colour, so a read-through shows people, places and culture at a glance,
  and the highlighting can be switched off to read the prose clean.

**Motivation:**
- An entry that runs 8000 characters and names twelve people says almost nothing by being
  tagged with twelve people. The span is where the meaning is.
- It is the missing half of the person-split problem
  ([splitting one person row into two](#2026-08-06---splitting-one-person-row-into-two)):
  telling two Rémis apart means pointing at the mentions, and right now there is nothing
  to point at.
- It also makes the queue reviewable in place. Seeing `texté Zed` highlighted inside its
  sentence is how the author caught the trimming bug in the first place.

**Potential Approach:**
- **The precedent is [ADR-017](../01_building/decisions.md)**, and it probably answers this.
  Content is Markdown; a cross-reference is written as `[label](lettre://<id>)` and Python
  derives `entry_references` from the prose. A name span would be `[Rémi](nom://9)`,
  derived the same way into the span index. The assignment then travels with the words
  through every edit, and the raw file still reads as a sentence with no app.
- **The open question is whether confirming a suggestion should rewrite the prose.** Under
  that scheme the app writes markup into `content`, which ADR-017 already accepts for quotes
  and links, but those are deliberate author acts and there are few of them. A person named
  108 times is a different density, and `content` is the one thing in the archive that is
  purely the author's words.
- The alternative is a span table holding character offsets and leaving the prose untouched,
  which keeps the writing pristine and makes every offset a hostage to the next edit. That
  trade is the decision to make.
- Whichever wins, the entry-level row stays for a name assigned to the whole entry, and the
  model keeps suggesting at entry level: NER gives offsets, but a suggestion the author has
  not confirmed should not be editing their prose.
- Colours belong to `kind` and live in the app and the render, not in the data.

**Priority:**
- [ ] High - Critical improvement
- [x] Medium - Nice to have
- [ ] Low - Future consideration

**Dependencies:**
- The curation app ([ADR-006](../01_building/decisions.md)) and its TipTap editor, since this
  is a selection gesture before it is anything else.
- Wants deciding alongside [ADR-017](../01_building/decisions.md)'s serialization, because
  both write links into the same prose.

**Status:**
- [x] Proposed
- [ ] In Progress
- [ ] Completed
- [ ] Deferred

---

### 2026-08-06 - Splitting one person row into two

> **Delivered 2026-08-06** as `lifebook.db.curate split`, alongside `merge`, `rename`, `kind`
> and `dismiss`. What remains is the UI: the CLI needs entry ids, so telling two people apart
> still means reading entries somewhere else.

**Description:**
- The NER pass keys a row on the spelling it finds ([ADR-021](../01_building/decisions.md)),
  so two different people who share a first name arrive as one row. `split` moves chosen
  mentions onto a new row; the entries are the evidence, so the author picks them.

**Motivation:**
- Merging is the easy direction. Splitting means going back through every entry that mentions
  the name and deciding which of the two it was, which is real work the UI has to support
  rather than something the author can do with a text field.
- Left undone, the count of "how many people are in my life" stays quietly wrong, and any
  avatar attached to the row is wrong for one of them ([composed avatars](#2026-08-05---composed-avatars-for-people-and-the-mosaic)).

**Potential Approach:**
- The hard part left is showing enough of each entry to tell two people apart without making
  the author reread the archive. A search over the entry text for the surrounding sentence
  would probably be enough.
- Where the corpus already distinguishes them (`Rémi Gagnon`, `Rémi Roy`), those rows
  are a starting point for which entries belong to whom.

**Priority:**
- [ ] High - Critical improvement
- [x] Medium - Nice to have
- [ ] Low - Future consideration

**Dependencies:**
- The triage queue in the curation app ([ADR-006](../01_building/decisions.md)).

**Status:**
- [ ] Proposed
- [x] In Progress: the operation exists, the UI does not
- [ ] Completed
- [ ] Deferred

---

### 2026-08-05 - Composed avatars for people, and the mosaic

> **The table shipped 2026-08-06.** `person_avatars` is in `schema.sql` and in `life.db`,
> append-only as decided below, so the pre-cutover window this needed has been used. What
> remains is entirely the feature: the hand-drawn part library, the composer UI, and the
> render step.

**Description:**
- Every `person` gets an avatar built in the app from a set of drawn parts: face shape, hair,
  eyes, nose, mouth, skin and hair colour, glasses, facial hair, and whatever else the part
  set ends up covering. Not a photo, and not an upload.
- Stored twice, on purpose: the **composition as JSON** (which part, which colour, per slot)
  so the avatar stays editable forever, and a **rendered image** the book design can place.
  The JSON is the source, the image is derived, the same one-way rule as
  [ADR-003](../01_building/decisions.md).
- The payoff is a mosaic: the inside covers, or a full spread, tiled with the face of every
  person the entries contain. The book opens on the crowd of a life.

**Motivation:**
- People are already first-class in the data (`names` with `kind = 'person'`, `name_aliases`,
  `entry_names`), and the cartography counts them, but nothing in the book gives them a face. Real photos
  would solve that and create three problems: nobody consented, most of them do not exist,
  and they would not survive a print aesthetic. A drawn set solves all three at once.
- It gives the *Presences in my life* section ([product.md](../00_briefing/product.md)) a
  visual vocabulary: the same face can sit next to a frequency chart, in a répertoire entry,
  or in a relational network diagram.
- The mosaic scales with the corpus. Every person consolidated during review adds a tile, so
  the more careful the alias work, the better the spread looks.

**Potential Approach:**
- **The parts are drawn by the author.** Not commissioned, not an open-licence set. That
  makes the part library a real piece of work with its own deadline, and it makes the mosaic
  hand-made all the way down, which is the point.
- The part set is layered SVG, one file per part, tinted by the colours in the JSON. SVG
  because it composes cleanly, recolours without redrawing, and prints at any size.
- Rendering to an image is a Python step beside the other exports, so the app only ever
  writes the JSON and Python stays the only DB writer ([ADR-009](../01_building/decisions.md)).
- **An avatar evolves over time, and the versions are kept.** Settled 2026-08-06, see
  "Avatar history" below. A `person_avatars` table, append-only, one row per version stamped
  with the date it takes effect. The renderer takes the latest version at or before the
  volume's end date. Becomes an ADR when the feature is actually built.
- Open: what a person with no avatar renders as in the mosaic. A neutral silhouette keeps the
  grid honest about who is missing.

**Avatar history (resolved 2026-08-06):**
- The corpus is 2015, then 2018 onward, and it keeps growing forward for as long as the
  author keeps writing. That, not the size of today's archive, is what decides this: over a
  publishing life measured in decades, people's faces change, and overwriting one avatar per
  person means every past volume silently re-faces itself the next time that person is
  redrawn. Same failure ADR-003 exists to prevent, so old volumes have to keep their faces.
- Append-only removes the part the author was actually wary of. There are no date ranges to
  maintain, no versions to prune, no history to curate. Rows accumulate and are never edited
  or deleted, the same immutable pattern as the theme list
  ([ADR-012](../01_building/decisions.md)). Against overwrite the real cost is one table
  instead of one column and an `ORDER BY effective_date DESC LIMIT 1` in the renderer.
- **Corrections are not evolution, and the composer asks.** Two buttons on save: *Save* edits
  the current version in place, for fixing a nose that was drawn wrong; *New look* writes a
  new row dated today, for a person who cut their hair. Without the split, append-only turns
  every typo into permanent history and old volumes keep the bad nose forever. The author
  always knows which one they are doing at the moment they do it, so the app asks instead of
  guessing from timestamps or diffs.
- Note for whoever builds the mosaic: "everyone who was there in those years" is a *filter*,
  not a versioning feature. It comes from `entry_names` joined to entry dates, and would
  have worked under either option. Versioning answers a different question, which face a
  person present in several volumes wears in each.

**Priority:**
- [ ] High - Critical improvement
- [x] Medium - Nice to have
- [ ] Low - Future consideration

**Dependencies:**
- The hand-drawn part library. Nothing can be composed before it exists, and it is the only
  dependency here that no amount of code removes.
- The curation app ([ADR-006](../01_building/decisions.md)), which is where the composer UI
  lives, and reviewed people (alias consolidation) so the mosaic is faces, not duplicates.
- Shares the unanswered question in "Photos on bucketlist achievements" below: where derived
  image files live on disk and how they get backed up with `life.db`.
- `person_avatars` is a plain `schema.sql` edit while the project is pre-cutover
  ([ADR-010](../01_building/decisions.md)). After the first app-created data it is a
  migration, so add the table early even if the composer comes much later.

**Status:**
- [x] Proposed
- [ ] In Progress
- [ ] Completed
- [ ] Deferred

---

### 2026-08-05 - Multi-user: could this ship to other people?

**Description:**
- Parked in [multi-user.md](multi-user.md). Four things a customer-facing version would
  need: a personal import mapping instead of a hand-tuned one, customer-controlled book
  design, end-to-end encryption, and a bring-your-own-model setup so the AI features never
  require us to hold plaintext. Every one of those features is optional by design.

**Motivation:**
- Not to build it. To have the thought written down so a future design choice can avoid
  closing the door when avoiding it is free.

**Priority:**
- [x] Low - Future consideration

**Dependencies:**
- The web renderer (see "Automated layout / digital renderer" below) is a prerequisite for
  any customer-designed book.

**Status:**
- [x] Deferred

---

### 2026-08-04 - Photos on bucketlist achievements

**Description:**
- A bucketlist achievement is a dated line with a caption ("Europe, 2015"). Most of them
  have a photo behind them, and the printed page for the list would be far better with it.
- Deliberately left out of [ADR-019](../01_building/decisions.md) so the model could be
  settled without dragging in file storage.

**Motivation:**
- The list is one of the most visual sections in the book, and right now it renders as text.
- It is also the smallest, most contained place to work out image handling, before the same
  question arrives for entries.

**Potential Approach:**
- The `media` table was removed from the schema early on as out of scope. Bringing it back
  for one table is the decision to make: a general `media` table keyed by row, or a plain
  `image_path` on `bucketlist_achievements`.
- Whatever holds the file has to respect the ownership principle: files on disk beside
  `life.db`, backed up with it, no third-party host.

**Priority:**
- [x] Medium - Nice to have

**Dependencies:**
- Needs a decision on media storage generally, since entries will want the same thing.

**Status:**
- [x] Deferred

---

### 2026-07-04 - First-class handling for répertoires, goal-bilans, and prompts

> **Répertoire resolved by [ADR-017](../01_building/decisions.md) (2026-07-20).**
> Cross-references and quotes became a universal entry feature (a custom TipTap node, a
> frozen excerpt plus a `lettre://id` link, indexed by a derived `entry_references` table),
> so a répertoire is just an ordinary entry that uses it. No `repertoire` entry type.
> Prompts already map to `entry_type = 'prompt'` and goal-bilans to the `goals` table.
> Still open: replace the `skip` / `whole` overrides on these files with real ingestion, and
> chase additional goal-bilan files.

**Description:**
- A set of letters are not journal prose: répertoires (curated overviews of other letters or
  of a person, e.g. 3.8, 4.5, 4.6, 5.5), goal lists with a bilan (5.1, 5.4, and the "Mai
  Goals" block inside 3.0.10), and prompts (2.7, 2.15, 7.0.5). They are currently *deferred*
  via `date_overrides.toml` ([ADR-015](../01_building/decisions.md)) as `skip`, or collapsed
  into one `whole` entry, so they stop polluting the corpus with bogus daily entries.
- Give them a proper representation instead of skip-or-blob.

**Motivation:**
- These carry real content that belongs in the book, but not as fake journal entries: the
  répertoires especially (the author: "I love it, but I don't know how to keep it as is").
- `entry_types` already has `prompt`; the goal lists relate to the `goals` table in the
  schema. Only the répertoire has no natural home yet.

**Potential Approach:**
- Decide a representation per kind: prompts -> `entry_type = 'prompt'`; goal lists -> the
  `goals` table (added / checked / removed over time); répertoires -> a new entry type or a
  dedicated render block.
- Once modeled, replace the `skip` / `whole` overrides for those files with real ingestion.
- Chase the "there should be more than 2" goal-bilan files: the override scan already flags
  candidates (multi-month, non-chronological headers); confirm and route them here.

**Owner / when:** the author decides the répertoire representation during the special-types
pass, once the curation app ([ADR-006](../01_building/decisions.md)) exists to review these by
hand; until then the `skip` overrides are the deliberate holding pattern, not an oversight.

**Priority:**
- [ ] High - Critical improvement
- [x] Medium - Nice to have
- [ ] Low - Future consideration

**Dependencies:**
- Schema decisions on new/extended entry types; the override layer
  ([ADR-015](../01_building/decisions.md)) is the current holding pattern.

**Status:**
- [x] Proposed
- [ ] In Progress
- [ ] Completed
- [ ] Deferred

---

### 2026-06-24 - Bootstrap the theme list from the corpus

> **Superseded by [ADR-012](../01_building/decisions.md) (2026-06-25).** The author chose to
> anticipate a stable, full-life theme set up front instead of discovering it from a corpus
> sample, and dropped the `other` bucket. `data/seed/themes.csv` is frozen at 21 themes with
> immutable, append-only meanings. Kept below for history.

**Description:**
- Before freezing the closed theme list (see [ADR-005](../01_building/decisions.md)),
  run a discovery pass over a representative sample of entries to find the *actual*
  recurring themes of the life, then curate that into `data/seed/themes.csv`.

**Motivation:**
- A life's themes are idiosyncratic; a generic, a-priori list will both miss real
  themes and include ones that never occur.
- Aggregation quality (the whole point of the cartography) depends on the list
  matching reality.

**Potential Approach:**
- Embed a sample of entries; cluster (e.g. topic modeling / embedding clusters) to
  surface candidate themes; review and name the clusters.
- Write v1 into `data/seed/themes.csv` (with `definition` glosses), seed it into the DB
  via `seed_labels.py`, and tag the full corpus against it under `list_version` 1.
- Periodically review the `other` bucket to grow later versions.

**Priority:**
- [x] High - Critical improvement
- [ ] Medium - Nice to have
- [ ] Low - Future consideration

**Dependencies:**
- A populated `entries` table (ingestion done) and the closed-list decision
  ([ADR-005](../01_building/decisions.md)).

**Status:**
- [ ] Proposed
- [ ] In Progress
- [ ] Completed
- [x] Deferred: superseded by ADR-012

---

### 2026-06-24 - Closed-set classifier for themes & emotions (local LLM)

**Description:**
- Implement the analysis layer as classification against the closed label lists
  ([ADR-005](../01_building/decisions.md)): per entry, assign multi-label themes and
  emotions with confidence, plus a supporting quote.

**Motivation:**
- Produces consistent, aggregatable, evaluable labels: the basis for the heatmap,
  theme-evolution, and emotion curves in the final cartography.
- Keeps intimate content private and the author in control.

**Potential Approach:**
- A local open-weight LLM fed the list (names + `definition` glosses read from the DB),
  returning slugs from the closed vocabulary.
- Store discrete emotion labels *and* the continuous `valence` score for smooth
  heatmaps / mood curves.
- Allow zero themes per entry: there is no `other` bucket; an entry that fits no theme
  gets none ([ADR-012](../01_building/decisions.md)). The classifier must never force a pick.

**Delivered (2026-07-17, [ADR-016](../01_building/decisions.md)):** `src/lifebook/nlp/classify.py`,
a resumable two-call pass (themes selective, emotions inclusive with a coarse
`légère`/`modérée`/`forte` intensity), local via Ollama (`qwen2.5:7b`). Writes
`source='model'` suggestions; stamps `entries.tags_classified_at`. Off-list tokens are
dropped, with a name→slug rescue for the model's habit of returning the French `name`. Two
plan items were **cut** during design: `confidence` (a small model's self-report is noise,
not a measurement) and `list_version` (`tags_classified_at` vs `themes.created_at` answers
its question). Two are **deferred**: confidence-gated review (review is per-entry in the app)
and the hand-labeled gold set (real app review is the measurement; revisit if accuracy needs
a hard number). What remains before this is "done": tune the two prompts against a
stratified `--sample`, then a full `--commit` pass.

**Tuned (2026-08-07):** the prompt tuning is done and the full `--commit` pass is the only
thing left. `--out` writes a review file the author grades by hand, and a graded 31-entry
sample is what the deferred gold set turned into: not a fixed answer key, but enough marked
output to count against. Making the model quote the passage behind each label cut emotions
from 4.2 to 3.2 per entry and pushed the vaguest theme the wrong way, so the shipped default
applies the rule to emotions only and the theme fix went into the label definitions instead
([the numbers](../01_building/learnings.md)).

**Reopened and closed again (2026-08-17):** an outside review of the prompts reopened the
tuning. Shipped from it: Ollama JSON Schema output, so the slug and intensity enums make an
off-list or unreadable answer impossible (both counters now read zero and stay as bug
signals); the citation check enforced rather than counted, splitting a hallucinated quote
(`inventée`) from a mis-cut real one (`bordure`); per-slug, intensity and rejection counters
on stdout; rejected labels written next to their entry in the review file; a request timeout
so a hung server cannot eat a night; and `--ids` to pin a comparison set.

Six graded rounds on themes. `parenting` 1 -> 0 and `direction` 13 -> 4, both by deleting a
word from a gloss that was recruiting the wrong label. `creativity` did not move (11 of 30)
across four attempts, because the distinction it needs is not in the text. Emotions settled
at 2.7 per entry, down from 4.2, with intensities spread 41/36/8 across
`légère`/`modérée`/`forte`, so the three-point scale carries information and stays.

**What remains: the full `--commit` pass** (~13 h over 1148 taggable entries). The residual
theme errors are judgement calls the review app is built to fix in one click, and tightening
further now trades a false positive for a false negative
([why](../01_building/learnings.md)). Two open threads, neither blocking: whether
`qwen3:14b` clears `creativity` (untested, needs ~12 GB free), and using curated
`person_relationships` to derive relational themes such as `family` deterministically once
names are reviewed, which would fix systematic misses no prompt has reached.

**Priority:**
- [x] High - Critical improvement
- [ ] Medium - Nice to have
- [ ] Low - Future consideration

**Dependencies:**
- Frozen theme list ([ADR-012](../01_building/decisions.md)) and emotion set, seeded into the DB.
- Populated `entries`; `entry_themes` / `entry_emotions` join tables.

**Status:**
- [x] Proposed
- [x] In Progress
- [ ] Completed
- [ ] Deferred

---

### 2026-06-24 - Automated layout / digital renderer

**Description:**
- Automate the export → layout step, and/or build a digital (web) book renderer as an
  additional render target for the same data.

**Motivation:**
- Today the InDesign step is manual and redone if a decade is regenerated.
- A scripted renderer would make "reconstruct any decade from the data" closer to
  one command, and enable an interactive web edition.

**Potential Approach:**
- Generate InDesign-ready exports (IDML/tagged text) from Python.
- In parallel, develop a web renderer fed by the same `life.db` exports.

**Priority:**
- [ ] High - Critical improvement
- [x] Medium - Nice to have
- [ ] Low - Future consideration

**Dependencies:**
- Stable data export format from the processing layer ([architecture.md](../01_building/architecture.md)).

**Status:**
- [x] Proposed
- [ ] In Progress
- [ ] Completed
- [ ] Deferred

---

### 2026-06-24 - Future-volume reproducibility pass

**Description:**
- Harden the pipeline so any future volume (next date range) can be produced by
  re-running the same scripted process with minimal manual setup.

**Motivation:**
- The core vision is repeated publication from the same durable system.
- Reproducibility is the difference between an archive and a one-off book.

**Potential Approach:**
- Parameterize scripts by date range (the volume = `date_range_start … date_range_end`).
- Snapshot tool versions; document the environment for the Future Self persona.

**Priority:**
- [ ] High - Critical improvement
- [ ] Medium - Nice to have
- [x] Low - Future consideration

**Dependencies:**
- A working end-to-end first-volume pipeline.

**Status:**
- [x] Proposed
- [ ] In Progress
- [ ] Completed
- [ ] Deferred

---

## Format

### YYYY-MM-DD - Improvement Title

**Description:**
- What the improvement would do
- Problem it would solve or value it would add

**Motivation:**
- Why this would be beneficial
- Use cases or scenarios

**Potential Approach:**
- Initial thoughts on implementation
- Technologies or patterns to consider

**Priority:**
- [ ] High - Critical improvement
- [ ] Medium - Nice to have
- [ ] Low - Future consideration

**Dependencies:**
- Prerequisites or related work needed
- Blockers or considerations

**Status:**
- [ ] Proposed
- [ ] In Progress
- [ ] Completed
- [ ] Deferred
