# AI Session Records

Track AI-assisted development sessions with summaries, successes, challenges, and friction points. Review this before similar sessions to learn from past experiences.

<!-- Newest first: a new session goes directly below this line. Template at the bottom. -->

### 2026-10-27 - Designed template lists and the bucketlist fig tree

**What We Worked On:**
- Documented three list templates (plus & moins, en ce moment, le figuier) and a picker to
  choose them when starting to write, plus a fig-tree view of the bucketlist.
- Second round with the author: figs carry a state (the bucketlist's three), reading /
  listening / watching lines link to culture names and feed the year's top lists as unranked
  rows, and the en ce moment labels stay in English as given.
- Added design brief `07-templates.md`, a product.md section, the app scope line in
  architecture.md, and an improvements.md entry with the proposed generic `lists` /
  `list_items` model.

**What Went Well:**
- The existing pieces (the `prompt` type and prompt bank in 04, "a template/editor per type"
  in architecture.md, ADR-019's structured-content precedent) meant the feature extends the
  model instead of adding a parallel one.

**What Could We Do Better:**
- First draft translated the field labels into French verbs. The author wanted them kept as
  given; ask before translating labels the author supplied.

**Friction Points:**
- database.md follows `schema.sql`, so the proposed tables live in improvements.md until an
  ADR settles them.

**Key Takeaways:**
- A new view of existing data (the fig tree) needs no schema work; keep it separate from the
  template that does.

---

### 2026-08-17 - Reorganized the repo into one sub-project per language

**What We Worked On:**
- Started as a question about why `tests/` and `data/` sat outside `src/`. The honest answer
  was that ADR-009 had followed the Python convention rather than the preference stated at
  the time, which was for `src/` to hold the project and the root to hold repo-level files.
- Settled the layout before touching anything: `src/backend/` (Python project, its own
  `pyproject.toml`, `uv.lock`, `.python-version`, `tests/`), `src/frontend/` for the app,
  `src/data/` beside them. Written up as ADR-029, with ADR-009 marked superseded on layout.
- Moved the tree, updated `pyproject.toml`, `.gitignore`, the CI workflow
  (`working-directory: src/backend`, cache glob), the pytest hook in `.claude/settings.json`,
  the README tree, and the path references in the living docs.
- Two code changes the move forced: `db.REPO_ROOT` became `db.SRC_ROOT`, and
  `classify.REPORT_DIR` went from `Path("data/local")` to `LOCAL_DIR`, so it no longer
  depends on the working directory.

**What Went Well:**
- Laying out three alternatives with costs, then two focused questions, settled a layout
  argument in one round instead of an implementation that had to be redone.
- Naming the .NET analogy's one broken joint early: a directory on `sys.path` is the import
  name, so `src/backend/` cannot itself be the package. That set the container/package split
  before any file moved.
- Dropping `pythonpath` instead of building `src/backend/src/lifebook/`. Tests still import
  the editable install, so the packaging check survives without the `src/src` path.
- The two cwd-relative paths surfaced during the move rather than at the next `uv run` from
  a different directory.

**What Could We Do Better:**
- The `uv run` commands scattered through the docs were found by grep after the move. A
  layout change should start by listing every place the layout is written down.
- Editing `pyproject.toml` before moving the tree left the repo in a state where the
  background pytest hook failed on every edit for several turns. Moving first would have
  kept the signal meaningful.

**Friction Points:**
- The pytest hook ran from the repo root, which no longer has a manifest, so it kept firing
  false failures until `cd src/backend` was added to it.
- The root `.venv` had to be discarded (a venv holds absolute paths and does not move). Cheap
  in the end, because uv's global cache still had the 500 MB French spaCy wheel.

**Key Takeaways:**
- A convention adopted from a language's defaults is worth re-checking against what was
  actually asked for. ADR-009 was defensible and still wrong for this repo.
- When a layout is borrowed from another ecosystem, find the joint where the analogy breaks
  before committing. Here it was the missing `RootNamespace` indirection.
- Journal and ADR entries record what was true when written. Old path references in
  `sessions.md` and `learnings.md` were left alone on purpose.

### 2026-08-17 - Six rounds on the theme classifier, and where prompt tuning stops paying

**What We Worked On:**
- Acted on an outside review of the two classifier prompts. Three of its five points were
  already done (temperature 0, glosses sent with the slugs, the citation check), so the
  work was the other two: a real JSON Schema instead of `format: "json"`, and enforcing the
  citation check instead of only counting it.
- Schema-constrained output: slug and intensity are now enums, so an off-list answer cannot
  be generated. Off-list and defaulted-intensity counts both went to zero and stay in the
  summary as bug signals.
- Six graded rounds on the themes prompt and the label list. `parenting` 1 -> 0,
  `direction` 13 -> 4, `creativity` unmoved at 11 after four separate attempts.
- Ingestion: FFOTD (fun fact of the day) blocks were being folded into journal entries.
  They now split off as `fun_fact` entries, which the tagging pass skips.
- Added `--ids` to pin a comparison set, after a re-ingest renumbered every entry and broke
  the baseline mid-experiment.

**What Went Well:**
- The measure-then-choose method held. v7's worked examples looked like the obvious next
  move and made things worse, and the numbers said so before anything shipped. The default
  is v6, not the newest.
- Reading the author's graded notes for *mechanism* rather than as a list of errors. "It
  tagged direction on going to buy a cooler" pointed straight at "grands projets" sitting
  in the gloss, which is what made that fix a one-word deletion instead of another rewrite.
- Splitting `inventée` from `bordure` on citation checks: `bordure` came in at 1-2 per run,
  which retired the worry that strict matching was deleting real quotes.
- Keeping every prompt version runnable meant reverting to v6 was a one-line change with
  its own test, not a git archaeology exercise.

**What Could We Do Better:**
- Two changes were shipped that a prediction, not a measurement, said would work:
  citation-first ordering (reproduced the exact v2 regression, 13) and worked examples
  (anchored `leisure` 6 -> 11). Both were argued from a plausible mechanism. Neither
  survived contact.
- The first `creativity` fix stacked three negative clauses, in a session that had already
  read a review warning that small models ignore negative constraints. The advice was in
  hand and went unapplied.
- Handing over a re-ingest command while telling the author the sample was stable. The two
  were incompatible and it cost a wasted run plus a rebuilt baseline.
- The rebuilt pinned set was wrong too: assembled from a *fresh* sample plus the graded
  entries, so most of it was entries the author had never seen. Caught by the author asking
  why entry 2 was not the 10-character one. Verifying five entries and calling the mapping
  sound was the error; the exhaustive check took one command and would have caught it.

**Friction Points:**
- Entry ids are not stable across re-ingests, so hand grading keyed to them is invalidated.
  Recovered 30 of 32 by matching on (date, length); the two misses were the FFOTD entries
  whose lengths had changed, which was itself the fix working.
- `--sample` re-derives its spread from the current table, so any ingest change reshuffles
  it. `--ids` exists now for exactly this.
- Report files are ordered by length under `--sample` (a side effect of stratified
  bucketing) and by date under `--ids`, so the same set reads in a different order and
  invites position-by-position comparison. Compare by id.
- `qwen3:14b` is pulled and would answer whether 7B is the ceiling, but it needs ~12 GB and
  died with an Ollama 500 at 8.1 GB free. The question is still open.
- Piping a background run through `tail` buffers everything until it exits, so a 20-minute
  job shows no progress. Redirect to a file instead.

**Key Takeaways:**
- A label a small model gets wrong *lexically* is fixable by deleting the offending word; a
  label it gets wrong *conceptually* is not fixable by wording at all. `creativity` needs
  "whose art is this", which is not in the text.
- Over-tagging relocates rather than reduces. Constrain the vaguest label and its mass moves
  to the next vaguest; the per-entry count stayed at 2.1-2.3 through every round.
- Once the obvious errors are gone, tightening trades false positives for false negatives
  about one for one. That is the signal to stop tuning and let the review app do its job.
- Write definitions positively. Negative clauses were measured and ignored, and the round
  that added them was the worst of the six.

---

### 2026-08-17 - Auditing the docs, and finding the guardrails gone

**What We Worked On:**
- Started from the journal being two sessions behind. The classifier grading and the demo
  and method day had never been written up, so both were reconstructed from the commits and
  the diffs and added here.
- **Then an audit of all 22 docs against the code**, checking claims rather than reading for
  sense: every table and column in `database.md` against `schema.sql`, every ADR reference,
  every internal link, the corpus figures across files, and every surviving mention of
  `confidence`.
- **Seven stale things, and they clustered.** Nearly all traced back to the one design
  reversal: `architecture.md` still had the map module writing `places` and
  `entries.place_id`, tables that ADR-020 and ADR-021 removed. `product.md` described the map
  as where the author was, which is exactly the conflation ADR-020 called out. The rest were
  smaller: `emotions.csv` listed without `arousal` and `family`, `ingestion.md` naming
  `python-docx` when the reader is stdlib `zipfile` by choice, and an "open questions" section
  whose three questions ADR-013 answered a month ago.
- **Transformers is out.** The author asked whether to use it. No: a fine-tuned French
  classifier over 21 themes and 35 emotions needs hand-tagged entries that do not exist, the
  zero-shot route needs one forward pass per label per entry and cannot return an intensity
  or a citation, and it drags in torch on a CPU laptop. Embeddings, the one place it would
  earn a spot, come from the same Ollama endpoint. Recorded as an amendment to
  [ADR-002](decisions.md), which also still promised `confidence` columns that ADR-016 killed.
- **Three update notes in [improvements.md](../03_planning/improvements.md)**, where work had
  landed and nothing came back to say so: the classifier's remaining work is now just the full
  pass, the name-span question has a precedent in ADR-022, and `person_avatars` shipped.
- **Recreated and verified**, rather than trusted. No `jq` on this machine, so the paths come
  out of the hook's stdin with a `sed` capture, which was pipe-tested against real repo paths
  in both slash and backslash form, negatives included. Then proved end to end: a write into
  `data/local` was refused and no file was created.
- The lint pass from the 15th finished alongside this: ruff and mypy both clean over 23 files,
  and CI now runs all three checks, with the suite running even when lint or types fail so one
  push reports everything at once.

**What Went Well:**
- Auditing by claim beat reading. The column-by-column comparison, the ADR reference sweep and
  the link check each found or ruled out things that rereading the prose would not have
  settled either way.
- Mypy paid for itself before it was even green: `classify_themes` and `classify_emotions`
  return three values and were still annotated as returning two, drift left when the
  ungrounded count was added and only the docstrings were updated.
- The one genuinely serious finding came from checking a doc against the machine rather than
  against the code. Nothing in the repo was wrong; the repo was missing something the docs
  said it had.

**What Could We Do Better:**
- The journal went two sessions unwritten and had to be rebuilt from git. That recovers what
  changed and loses why it was hard, which is most of the value. The 2026-08-07 entry is
  thinner than it should be for exactly that reason.
- Several docs drifted the same day the schema changed and were not swept then. Applying a
  reversal to every doc it touches is part of the reversal, not follow-up work.

**Friction Points:**
- Hook commands have to parse JSON on stdin, and this machine has no `jq`. A `sed` capture
  works but is worth remembering as the constraint the next hook will hit too.
- The hook only covers the file tools. A `cat` through Bash, or a `Grep`, passes its target in
  a different field and would not be caught. The standing rule in `CLAUDE.md` is what covers
  those, and saying so is more useful than implying the hook is airtight.

**Key Takeaways:**
- A doc that asserts a mechanism has to be checked against the mechanism. Every other claim in
  the docs was verifiable from the repo; the one that was false pointed at a file outside it.
- When several docs go stale at once, look for the single decision underneath. Six of the
  seven fixes here were downstream of one table rewrite.
- Prefer widening the enforcement to narrowing the claim. The doc said "blocks access", the
  hook blocked edits, and the doc was describing the better version.

---

### 2026-08-15 - Making the repo checkable by a stranger

**What We Worked On:**
- No new pipeline capability. The day went to the things that make the work legible from
  outside: pseudonyms, measurements written down, a runnable demo, the method, and CI.
- **Every name in the repo pseudonymized**, and the rule written into `CLAUDE.md` rather than
  left as a habit. It covers docs, tests, code comments, ADRs and fixtures. Real measurements
  stay real; the people behind them are not identifiable.
- **Two measurements moved into [learnings.md](learnings.md)** while the numbers still
  existed: the classifier evidence table (4.2 to 3.2 emotions per entry, `direction` going
  the wrong way), and the NER label instability table that killed ADR-020.
- **An ERD for the core cluster** in [database.md](database.md). Entries plus the five join
  tables, and the point it makes at a glance: every dimension a model can write carries a
  `source`, and `entry_highlights` is the exception because only the author writes it.
- **`lifebook.demo`**, an invented French corpus and a one-command run of the pipeline over
  it. The corpus is gitignored, so nothing in the repo could be checked by a reader; the
  README's claims had nothing executable behind them. `uv run python -m lifebook.demo` builds
  the fixtures, creates a throwaway database from the real `schema.sql`, seeds from the real
  CSVs, imports, and runs the entity pass. Nothing touches `life.db`.
- **The fixtures are built from the failure modes**, not from a happy path: two eras of date
  header, an inline day correction, a date range, a re-downloaded byte twin, a letter with no
  date at all, and one filename written NFD against an NFC-keyed override, which is how a file
  copied off a Mac arrives. The `.docx` files are real zips holding three XML parts, written
  without a third-party dependency so they exercise the actual reader.
- **The theme and emotion pass is deliberately out of the demo.** It needs a local Ollama
  server and runs for hours on a laptop, which is the wrong shape for something a stranger
  runs once.
- **[process.md](process.md)**, the working method: each rule and the specific failure it
  prevents, the same machine-proposes-author-decides constraint showing up inside the schema,
  and what the author supplied that the model could not. A README pass points at it and
  refreshes the status lines.
- **CI**: GitHub Actions running the suite on push and pull request, with the uv cache keyed
  on `uv.lock` because the French spaCy model is a ~500 MB wheel that should download once.
  Needed an immediate indentation fix after the first push.
- **In progress, uncommitted:** ruff and mypy added to the dev group with their config.
  Ruff is clean, with three per-file ignores each carrying the reason (French accents are not
  homoglyphs, the date regexes need `%` because an f-string would double every brace, the
  OOXML boilerplate must not be rewrapped). Mypy still has around twenty findings.

**What Went Well:**
- The demo is the honest answer to a structural problem rather than a nicety. Privacy-first
  means the evidence is unavailable by design, so the only fix is to ship something invented
  that exercises the same paths.
- Mypy earned its place immediately by finding real drift: `classify_themes` and
  `classify_emotions` return three values and are still annotated as returning two. The
  docstrings were updated when the third value was added and the signatures were not.
- `process.md` was quick to write because the rules already existed in `CLAUDE.md` and each
  one had a specific failure behind it. Documenting a method invented after the fact would
  have been fiction.

**What Could We Do Better:**
- The learnings entries were written more than a week after the measurements. They survived
  only because the graded review files were still on disk. The numbers should land in the doc
  the day they are produced.
- The first CI workflow went out with broken indentation. A local YAML parse would have caught
  it before the push, and it is one command.

**Friction Points:**
- Most of the mypy output is noise on a codebase written without annotations in mind, and the
  one finding that mattered was buried in it. Worth a pass, probably not worth a gate.
- The demo `.docx` writer has to reproduce the byte shape Word produces closely enough for
  `ingest/docx.py`, so the boilerplate is held verbatim and the linter had to be told to leave
  those lines alone.

**Key Takeaways:**
- A private corpus makes the repo unverifiable from outside. That cost is real and the demo is
  the payment, not decoration.
- Build fixtures from the awkward shapes the real data has. Every case in the demo corpus
  exists because the backlog had it and it once broke something.
- When the method is the unusual part of a project, writing the method down is part of the
  work.

---

### 2026-08-11 - Design prompts, highlights, and what the app is for between sessions

**What We Worked On:**
- Wrote a set of prompts for prompt-to-prototype tools, in a new `00_briefing/designs/`
  folder: the whole app, the emotion wheel, the heatmap calendar, and resurfacing. Built from
  the schema rather than from the earlier `app_design.md` brief, which had been written
  against Lovable before much of the model existed.
- Settled entry highlights and recorded them as [ADR-022](decisions.md): one table, the quote
  text is the truth, the offsets are a convenience, drift is derived and surfaced rather than
  silently mis-marked.
- Settled the colour rule after a few passes: color names a dimension (extraits, personnes,
  lieux as three highlighters), people own the illustrated channel through the avatars, and
  themes stay typographic.
- Then worked a list of eight design problems one at a time, four corrections and four new
  ideas, producing [ADR-023](decisions.md) through [ADR-027](decisions.md) and two more design
  prompts (`05-year-and-statistics.md`, `06-people-over-time.md`).

**What Went Well:**
- Writing the prompts from the schema surfaced two things the model already had and the
  design had never used: the `prompt` entry type, and personal time as a way to resurface
  entries by age instead of by date. Both became `04-resurfacing.md`.
- The precision-on-every-date rule turned out to be the sharpest thing to hand a prototyping
  tool. It forces honest answers on screens that would otherwise be generic (the day stack,
  the heatmap square, the review card).

**What Could We Do Better:**
- The first colour proposal (people own hue, one color per person, highlights kept
  deliberately colorless) was argued from category rather than from span length. A name is two
  words and an excerpt is two sentences; the mark should fit what it marks. The author's
  version, three highlighters, is both simpler and more characterful.
- Ideas were pitched a little too readily as a set. The useful ones were the two that came
  from the existing model, and they landed better than the invented ones.

**Friction Points:**
- The pull toward a calm, gray, tasteful reader (what these tools produce by default) fights
  the wish for the app to have a personality. Naming the base as deliberately quiet *so the
  marks can be loud* resolved it.

- Two proposals were wrong in the same way, assuming the author needed protecting from their
  own archive: withholding sensitive entries from resurfacing, and sizing the avatar strip by
  mention count. Sensitivity turned out to be an audience question, and the strip is about who
  was written about rather than who mattered. Both corrections made the feature simpler.

**Key Takeaways:**
- The app's personality is the same trait as its data rule: it refuses to assert what it does
  not know. Precision on dates, provenance on tags, drift on highlights, visible gaps in the
  day stack, no ranking on the avatar strip. Every screen is a chance to show that, or to
  break it.
- Highlights are the one dimension with no model involvement, which is a good reason for them
  to look and behave differently from everything else.
- Book design is deferred on purpose, so nothing about print layout is being decided by
  accident in the meantime. Highlights marked now survive whatever that turns out to be.
- Reviewing by name and reviewing by entry are different jobs and cannot share a progress bar.
  The schema already knew this; the design had to catch up.
- Several times the right answer was "the schema already handles it, derive it": review
  staleness, group history, the year page's counts. The recurring mistake was reaching for a
  new column.

**Schema follow-ups, not yet applied to `schema.sql` or `database.md`:**
- `entry_highlights` ([ADR-022](decisions.md)) and `name_members` ([ADR-025](decisions.md)).
- `source` on `entry_nsfw_tags`, `nsfw_source` and a review stamp on `entries`
  ([ADR-024](decisions.md)).
- An optional category on culture names, pointing at `top_categories`, which is itself due for
  a rename ([ADR-027](decisions.md)).
- `UNIQUE (entry_id, name_id)` on `entry_names` for idempotent dictionary re-runs
  ([ADR-023](decisions.md)).
- Drop `annual_stats_json` from `yearly_reviews`: derivable counts, and the one place a stored
  number can disagree with its rows.

---

### 2026-08-07 - Grading the classifier, and where the fix belongs

**What We Worked On:**
- The classifier had been built and tested on structure but never graded on output. The author
  read a 31-entry sample and it over-tagged in two different ways: 12 emotions on one rafting
  entry, `boredom` and `powerlessness` among them, and `direction de vie` on 11 entries in 31,
  including a restaurant meal and a walk in the woods.
- **A `--out` review file**, since grading is the author's job and I never see the prose. It
  pairs each entry with the tags it got, for reading and marking by hand. The flag takes a
  stem, never a path, and the directory is fixed to `data/local` in the module: a caller that
  could pass a path could write the corpus anywhere, which is the one thing that file must not
  allow. Nothing on stdout ever carries entry text.
- **Evidence-cited prompts.** Both v2 prompts make the model quote the passage carrying each
  label, on the theory that a label you have to justify is one you cannot pick by default.
- **It helped emotions and hurt themes**, which is only visible measuring the two separately.
  Emotions fell from 4.2 to 3.2 per entry and the 12-emotion entry collapsed to 7 while
  keeping its `excitement`. `direction` went from 8 picks to 13, because the model can always
  find some sentence about plans or choices, so the citation rule licensed the vague label
  instead of restraining it.
- **The theme fix went into the label definitions instead.** `direction` now reads as the
  shape of a life and explicitly not the ordinary decisions of a day, and `learning` widened
  past school. Both are edits to `themes.csv`.
- **`PROMPTS` keeps all three versions** and the default is v3, the measured combination
  (evidence on emotions, v1 on themes), rather than the newest one. The two calls are
  independent, so the versions mix freely.
- **`_grounded()` counts invented citations and never drops a label.** Dropping would change
  what the two runs are comparing, and a quote the model made up is worse than no quote: it
  means the evidence rule bought nothing.
- Committed on the 11th alongside the design-pass work.

**What Went Well:**
- Measuring per dimension. One blended number would have shown a small improvement and hidden
  a regression, and the two dimensions would have stayed on the same wrong prompt.
- Keeping the losing prompt in the table. It costs nothing and it is what makes the numbers in
  learnings.md reproducible later.
- The review file turned an opinion into a procedure: the assistant proposes the change, the
  author grades the output, the count picks the default.

**What Could We Do Better:**
- The evidence rule was proposed as a general fix for over-tagging when it is really a fix for
  one failure mode. A label the model must justify is restrained only when justifying it is
  hard, and for a vague theme it never is.

**Friction Points:**
- Every iteration costs a full grading pass by a person, so the loop is slow by construction
  and the sample has to be small enough to actually read.

**Key Takeaways:**
- A prompt fix and a definition fix are different tools. Over-tagging from a vague boundary is
  a label-list problem, and no amount of prompt engineering moves it.
- Ask the model for evidence, then check the evidence. An unverified citation rule measures
  the model's willingness to produce a quote, not the quality of its labels.
- Default to the combination measurement chose, not to the newest version of anything.

---

### 2026-08-06 - Reading the queue, and rebuilding around it

**What We Worked On:**
- The NER pass shipped in the morning, then the author read its output and it came apart.
  [ADR-021](decisions.md) replaces most of [ADR-020](decisions.md), written the same day.
- **The author found it by reading, not by testing.** "Éloi is in 49 entries in the culture
  list, but only 3 in the people queue." Measured across the corpus, the spaCy label turned
  out to be a coin flip per mention: Éloi `MISC` 83 / `PER` 6, Loubie `LOC` 49 / `PER` 0,
  Noémie and V2 `MISC` only. Routing on the label was the premise of ADR-020 and it is wrong.
- **One `names` table** with a `kind` (person / place / culture / group / unknown), plus
  `name_aliases` and `entry_names`. Moving something between types, which the author asked
  for, is now one column instead of re-pointing join rows across three tables.
- **The label votes, it does not route.** Any `PER` wins, else `LOC`, else `ORG`, else
  `unknown`. Not a majority: that would file Éloi under culture.
- **Dismissal became a stored negative**, revising [ADR-016](decisions.md). The author's
  requirement was plain: delete junk in the app and it must not come back. `Ça` is in 432
  entries, so any unreviewed one rebuilds it. `status = 'dismissed'` keeps the row as a
  tombstone the pass recognises.
- **Spans are split**: `Zed et Ivo` is two people, `papa sophie` is two, `Alma & son chum`
  is a person plus a role phrase left for the relationship layer.
- Views (`v_people`, `v_places`, `v_culture`) so the frontend still asks for people, and
  triggers to enforce what a foreign key cannot: only a person gets a relationship or a face.
- **`lifebook.db.curate`**, added once the author asked for two more things the pass cannot
  do: split one name across two people, and keep a mention while trimming the stray word the
  span swallowed (`Milo ensemble`). The second turned out to be a merge, since the dropped
  spelling survives as an alias and the bad span then resolves correctly forever.
- **The split exposed a resolver bug.** Two rows can legitimately answer to `Rémi`, and
  `build_resolver` used `setdefault`, so it took whichever it read first and sent every future
  mention there with no trace. It now takes the row with the most mentions, and
  `curate conflicts` lists every ambiguous spelling.
- **Then the author rejected the fix.** Keeping `ensemble` as an alias of Milo was storing a
  lie: it is not a way of writing his name, it is one word too many, and the pass would repeat
  it forever. So the spans are trimmed at extraction instead, which removed the junk rows and
  fixed `texté Zed`, `texté Sacha` and `Rémi à la` at the same time.
- **The trimming then cut `Anna-Lou` down to `Anna-`** in 18 entries, because spaCy tags the
  `Lou` token as a `PRON` and the cut landed inside the word. Trimming now works on
  whitespace-delimited words, never on tokens. Logged in
  [bugs.md](../02_fixing/bugs.md).

**What Went Well:**
- The author read the queue as a user, not as a reviewer of code. Every defect this session
  came from looking at actual rows: the `val` display name, the Éloi undercount, brands
  worth keeping, junk that must stay deleted. None of it was reachable from aggregates, and
  the test suite was green through all of it.
- Measuring before proposing. The label-instability table took one query and settled an
  architecture question that would otherwise have been an argument about taste.
- Being pre-cutover paid for itself. Three full rebuilds in one day, each reproducing the
  corpus exactly, made a schema rewrite a normal afternoon rather than a migration project.

**What Could We Do Better:**
- ADR-020 was written with confidence about a premise nobody had tested. The label being
  unreliable is not an exotic finding; one query against real data would have caught it
  before the ADR rather than a day after.
- I built people and places as mirrors and called the symmetry elegant. It was the wrong
  symmetry: the real insight was that they are the same table, and the mirroring made that
  harder to see.

**Friction Points:**
- Backticks inside a double-quoted bash string ran as a command substitution and silently
  emptied part of a generated file. Heredocs for anything with markdown in it.
- Part of speech is only meaningful in context, and I checked it on isolated strings first:
  `texté` reads as a `NOUN` alone but the corpus disagrees per sentence. Same mistake as
  testing NER on a made-up sentence, two sessions running. The trimming tests are written as
  whole sentences for that reason.

**Key Takeaways:**
- A green test suite says the code does what it was told. It cannot say the instruction was
  right. Reading a hundred real rows found four defects that 93 tests did not.
- Ranking is not a universal answer to noise. It worked for people, where junk was rare, and
  fails for the full name list, where `Ça` outranks everything real. When noise outranks
  signal, the queue needs a delete that sticks.
- When a schema needs an operation to move data between two tables, it is often one table
  with a column. The request for a "move" was the design telling us it was wrong.
- An alias is a claim that someone is called that. Using it as a dumping ground for bad spans
  would have made the resolver better and the data false, and the author caught it because
  they read the alias column as a sentence about a person rather than as a lookup key.

---

### 2026-08-06 - The people and places NER pass

**What We Worked On:**
- The entity pass, from no code and no `spacy` dependency to 784 people and 713 places
  extracted from all 1151 entries. Design settled by grilling first, then built in one go.
- **[ADR-020]: places are a join table, people are a working set.** Two questions ADR-018
  had assumed away, both found by trying to write the code.
- **`entries.place_id` was wrong and had to go.** A single column cannot hold what NER finds,
  and a re-run had nowhere to put a second place. Worse, it conflated two things: NER
  extracts places *mentioned*, `place_id` meant where the author *was*. New `entry_places`,
  an exact mirror of `entry_people`.
- **Everything gets a row, the queue is ranked.** No cutoff of any kind, after one was tried
  and thrown out (below).
- Rebuilt `life.db` and re-ingested to drop the columns, then ran the pass. `fr_core_news_lg`,
  no geocoding, 1.6 minutes for the corpus. 784 people and 713 places, 540 named once.
- **Rows are labelled with the commonest spelling.** Reading the top 50 of the queue is what
  surfaced it: the row took whichever mention came first by date, so the second most-present
  person in the archive was filed under a lowercase variant written 6 times against 197.
- **`display_name` is the author's field, and every spelling is kept as an alias.** The
  author's point, and it caught a latent bug: the resolver is built from display names plus
  aliases, so renaming someone in the app would have left the old spelling matching nothing
  and it would have come back as a new person on the next pass. Now `name_source` says whose
  choice the name is, and all spellings are recorded, the displayed one included.
  `place_aliases` was added to mirror it, since the map module renames places too.

**What Went Well:**
- The author's own instinct settled the places question. The proposal on the table was a
  narrow header-only rule; they asked "can't we do like people, suggested and discarded if
  they don't fit", which was simply the better model. The correction needed was only about
  the mechanism: rejections are not remembered by `source`, they survive because a reviewed
  entry is never touched again.
- Measuring the corpus before deciding, twice. The capitalised-token distribution (1463
  distinct, 868 seen once) sized the alias problem before any code, and the ranked-queue
  check afterwards confirmed the design: zero common-word false positives in the top 100
  rows, 5 across all 784. The junk sinks on its own.
- Re-ingestion reproduced the corpus exactly: 1151 entries, 402,811 words, same span, same
  character count. A rebuild is genuinely cheap while that holds.
- Printing the top 50 of the queue found two bugs that every aggregate check had missed. The
  counts, the orphan check and the false-positive rate were all clean; the defects were in a
  single column nobody had thought to look at, and in what happens after the author edits it.
- The author read the queue as a *user of the app that does not exist yet* ("display_name
  should be the name that can be edited... if it's machine set, then it should also be an
  alias"), which is where the rename bug came from. Nothing in the pass or its tests would
  have surfaced it, because the pass never renames anything.

**What Could We Do Better:**
- **A filter went in that the author had already ruled out.** Seeing junk in the tuning
  output, I dropped every lowercase span on the grounds that a French proper noun is
  capitalised, and presented it as a well-formedness rule rather than the frequency cutoff
  that had been rejected. The author asked the right question, "are we losing people with
  that", and the measurement answered it: of 163 dropped forms, 143 appear nowhere
  capitalised in the corpus, and one of them is `mamy`, written twice in 402,811 words and
  never with a capital. A grandmother deleted to tidy up a queue. Reverted, and the numbers
  above are the re-run. The lesson is not "measure afterwards", it is that dressing a
  rejected decision in new vocabulary does not make it a different decision.
- An NSFW word from the corpus was used as a junk example in a test, straight out of the
  dry-run output. Extraction output is entry content and needs the same handling as the
  entries themselves.
- The schema test had been asserting `== 28` tables since the bucketlist commit and was
  failing before this session started. Nobody noticed because the suite was not run. It is
  now derived from `schema.sql` instead of hand-pinned, the same trick already used for the
  seed CSVs.
- The first cut of the article-stripping regex turned the surname `D'Amour` into `Amour`.
  Caught by trying it on real-looking names rather than by reading it.

**Friction Points:**
- `uv add spacy` resolved a `typer` without `click`, so `import spacy` failed on its own CLI
  import. Adding `click` explicitly fixed it.
- SQLite refuses `DROP COLUMN` on a column named in a table CHECK, which `place_source` was.
  No `ALTER` path, so the change needed a full rebuild plus re-ingestion.
- French NER quality on informal prose is mediocre in isolation: a synthetic test sentence
  tagged `Camille-Ève` as a location. On the real corpus it was much better, which is a
  reminder that a made-up sentence is not a test.

**Key Takeaways:**
- Writing the code is what audits the ADR. Both flaws in ADR-018 were invisible while it was
  prose and obvious the moment something had to insert a row.
- A tail of junk is not a reason to filter. Rank instead, and let the shape of the data
  decide: 62% of mentions sit in the top 73 rows and the top 100 hold no false positives at
  all, so the noise never surfaces and costs nothing to keep.
- Case is not a signal in informal writing. The corpus is typed the way a person types, not
  the way a corpus of news articles is written, and a rule borrowed from clean prose deletes
  what makes this one personal.

---

### 2026-08-05 - Avatars, and parking the multi-user idea

**What We Worked On:**
- No pipeline code. A planning doc, a new feature design, one settled decision, and the
  schema change that came out of it. Started the 5th, finished the 6th.
- **[multi-user.md](../03_planning/multi-user.md), written to be parked.** The author raised
  shipping Lifebook to other people: per-customer import mappings instead of a hand-tuned
  one, customer-controlled book design, encryption, and AI under both. Written down
  explicitly as not a decision, so no future ADR can cite it as a reason to build anything.
- **Bring your own model.** The author's answer to the encryption problem, and it dissolves
  it: we do not host inference, the customer supplies the endpoint and key, and the product
  never holds plaintext. A settings page for the choice, a documentation site for installing
  a local runtime, and the framing that matters, none of the AI features are required. Nor is
  export. A customer who turns everything off still has a working private journal.
- **Composed avatars for people.** Each person gets a face built from parts the author draws
  by hand, stored as JSON so it stays editable, rendered to an image the book places. The
  target is a mosaic of everyone in the volume. Logged in
  [improvements.md](../03_planning/improvements.md).
- **[Avatar history settled]: `person_avatars`, append-only.** The author wanted the face to
  evolve but was unsure about keeping the old versions. Resolved in a grilling session, then
  written into `schema.sql` and applied to the existing `life.db` as an additive change.
- **Two save actions, decided at the same time.** A new row means the look changed; fixing a
  badly drawn part edits the current row. Without the split, append-only turns every typo
  into permanent history and old volumes keep the mistake forever.

**What Went Well:**
- Querying the corpus beat asking about it. The entry-per-year counts (94% inside 2020-2023)
  and the empty `people` table were both decision-relevant and neither was in the docs.
- The append-only reframe dissolved the objection rather than arguing with it. The author was
  wary of *managing* history, not of having it, and append-only means no ranges to maintain
  and nothing to prune. Against overwrite it costs one table instead of one column and an
  `ORDER BY ... LIMIT 1`. Same immutable pattern as the theme list ([ADR-012](decisions.md)).
- Separating the mosaic requirement from the versioning question. "Everyone who was there in
  those years" is an `entry_people` date filter and works under either option, which made the
  actual decision much smaller than it looked.

**What Could We Do Better:**
- I recommended overwrite on a partial reading of the data. The corpus looked like a dense
  four-year block, which makes portraits ceremony, but the deciding fact was the horizon:
  Lifebook publishes for decades, so faces change even if today's archive is short. Should
  have asked whether the corpus grows before recommending, not after.
- Applying the table to `life.db` was done from a retyped statement rather than from the file,
  which is what let the quoting drift in.

**Friction Points:**
- `python` on this machine is Python 2. Everything has to go through `uv run python`, which
  cost two failed calls before the pattern was obvious.
- SQLite accepts `"????-??-??"` as a string literal when the identifier lookup fails, so the
  `CHECK` applied cleanly but the stored schema text no longer matched `schema.sql`. Silent,
  and only visible by reading `sqlite_master.sql` back. Fixed by dropping and recreating from
  the file itself.
- Extracting statements from `schema.sql` by regex splits the `updated_at` triggers on the
  semicolon inside `BEGIN ... END`. Trigger bodies need their own pattern.
- The post-edit hook on `schema.sql` says to rebuild with `--force`, which would have dropped
  1151 ingested entries. Correct advice for a schema edit in general, wrong for a purely
  additive table, and worth noticing before running it.

**Key Takeaways:**
- Ask what the horizon is, not what the data currently holds. A four-year corpus and a
  forty-year publishing life want opposite schemas, and only one of those is visible in the DB.
- When someone hesitates on keeping history, find out whether they object to the data or to
  the work of tending it. Append-only answers the second and costs nothing.
- Verify a schema change by reading `sqlite_master.sql` back and comparing it to the file.
  Statement succeeded is not the same as statement stored as written.

---

### 2026-08-04 - The bucketlist, read from the real list

**What We Worked On:**
- Started from a Lovable prototype of the bucketlist and ended with [ADR-019](decisions.md),
  the schema, and a new prompt. Two sessions on the 4th, then a write pass on the 5th once
  the last questions were answered.
- **The prototype was judged against the real list, not against itself.** The author pasted
  their actual ~115 lines, and that is what broke the placeholder model open: most lines are
  a plain goal, some have named parts that are the point of the item (an empty "Afrique :"),
  and some are a count ("une lettre par an pendant 10 ans", 8/10). Several goals had also
  been reached more than once, Europe seven times. Three shapes, so three tables:
  `bucketlist_items`, `bucketlist_steps`, `bucketlist_achievements`.
- **Vocabulary fixed on the author's word.** `active` / `completed` / `archived`, displayed
  *Retiré*, which is the term they actually use. Nothing is deleted; an abandoned goal still
  shows, differently.
- **The number is the `id`.** Settled by the author's own add-history, which is written as id
  ranges ("110-115, 4 août 2026"). The ranges are an input format, typed into each item's
  `added_date`, not a ledger to store.
- **Counters are derived.** The handwritten header reads "FAIT : 28 / 97" while the history
  runs past 115, so the stored total had already drifted. Nothing about progress is stored.
- **Bingo and bucketlist linked** after the author noticed the overlap. A cell may point at
  one item or one step; on a linked cell the bucketlist row's `completed_date` is the single
  truth, so there are never two checkmarks for one fact.
- Cut from the prototype: seasons, an energy taxonomy, per-item categories, local tags.
  Media on an achievement is deferred to [improvements.md](../03_planning/improvements.md).

**What Went Well:**
- Asking for the real content changed the design. The model that came out of the prototype
  screens was wrong in three ways, and every one of them was visible in the first ten lines
  of the actual list.
- The author stopped the first write pass mid-edit ("wait! i wanted to talk about it BEFORE
  you touch anything"), which was right. Two more rounds of questions removed `nsfw_level`
  and changed the precision decision.

**What Could We Do Better:**
- I started editing `schema.sql` while questions were still open. The standing preference is
  to resolve the whole decision tree first, and it had been stated before.
- I proposed an `added_date_approx` boolean, and the author dissolved it in one line: if
  every date carries a precision, a rough date is just a low-precision date.

**Friction Points:**
- A table-level `CHECK` was written between two column definitions in `bingo_cells`, which
  SQLite rejects. Caught by building the schema in an in-memory database rather than by
  reading it.

**Key Takeaways:**
- Precision expresses granularity, not doubt. A confident year and a hazy guess at a year
  both render as a year, and the `note` field is where doubt goes if it ever matters.
- A prototype is useful for what it gets wrong out loud. Seasons and energy ratings were
  never in the data; seeing them proposed is what prompted saying so.

---

### 2026-07-20 - Cross-references, NER provenance, a docs audit, and thinning the AI tells

**What We Worked On:**
- Four sessions across one day, starting right after the classifier work was committed.
  No new pipeline code: the day went to design decisions, a consistency audit, and the
  writing itself.
- **Relationship types reworked** (author's opening question: "romantic seems weird between
  work, school, friendship, family"). The list was mixing two axes, bond (family, romantic,
  friendship) and context (work, school). The author kept the mix on purpose, since they
  assign relationships by hand and the list can stay loose, but renamed `romantic` to
  `romance` ("it's the word that doesn't fit, not the meaning") and added `community`,
  `neighbour`, `online`, `travel` ("if work and school are there, so should be travel").
  Nine slugs now, with every definition rewritten to open on "Lien ..." after the author
  spotted that only `romance` broke the pattern.
- **[ADR-017]: cross-references and quotes, and no répertoire entry type.** The question
  started as "what entry type is a répertoire" and the author reframed it: "I would like
  links and a way to quote other letters. But maybe all entries could have a quote block."
  That turned a type question into a universal feature. Resolved to: a custom TipTap
  `letterQuote` node plus an inline `letterRef`; excerpts **frozen** into the source entry
  with the link kept alongside; links target the durable DB `id`, never the filing number or
  the render-time letter number; Python derives an `entry_references` table from `content`,
  the same derived-index pattern as the tag tables.
- **Markdown vs HTML for `content`, settled on the author's own follow-up** ("since we will
  also have special entry types with a custom structure, does it impact the decision?"). It
  does, and it argues for Markdown: structure lives in typed columns, so `content` never
  needs HTML's expressiveness, and the schema already scatters small prose fields (book
  commentary, abécédaire texts) that are naturally Markdown. Principle recorded: structured
  data in typed columns, every prose field is Markdown.
- **[ADR-018]: people and places carry provenance, split review state, no confidence.** The
  author asked where people and locations get extracted; the answer was spaCy NER, and they
  immediately pushed further ("spaCy could do a first pass for location too, no open
  question"). I wrote that up as "confidence-gated," and the author caught it on the next
  turn: "is confidence for that still the right move? we removed it for the LLM. Who tags
  the event?" Both instincts were right. Confidence contradicted ADR-016 (and spaCy's
  default NER exposes no per-entity score anyway), and events are author-created, never
  machine-tagged. Landed on a full mirror of ADR-016: `entry_people.source`,
  `entries.place_source`, one `entities_classified_at`, and two review stamps
  (`people_reviewed_at`, `place_reviewed_at`) because people and places are vetted in two
  different app surfaces.
- **Whole-repo consistency audit** ("Is there any other inconsistency hiding?"). Schema and
  code were clean: 28 tables matching the build and the test, CSV counts matching the
  classifier's 21-theme / 35-emotion docstring, no code referencing a dropped column. The
  drift was entirely in prose docs: stale `confidence` mentions in `README.md` and
  `architecture.md`, and two ADR miscitations in `database.md` (the CSV-seed pattern is
  ADR-005, not ADR-016). Fixed. A stale `confidence` indicator in a scratch app-design note
  was left alone, since that note is a throwaway experiment and not part of the docs.
- **The AI-tells pass.** The author asked whether the code "seems to be only Claude/AI
  generated." Honest answer: yes, and the loudest tell was docstring saturation, a
  rationale-laden docstring on every function including three-line helpers like `_iso` and
  `_fold`. Thinned `prose.py`, `classify.py`, `build_db.py`, and `db/__init__.py`, and
  deliberately left `dates.py`, `notion.py`, `docx.py`, `seed_labels.py`, and `ollama.py`
  mostly alone, since their docstrings carry corpus knowledge worth keeping. Wrote the rule
  into `CLAUDE.md` so it holds for future sessions.
- **First `.claude/settings.json` hooks**, at the author's suggestion ("maybe add an
  after-edit action to review?"): a pre-edit deny on `data/local` and `*.db` (the data layer
  goes through the Python tooling, never a hand edit), a docstring-density reminder on
  `src/**.py` edits, a schema/seed staleness reminder naming the exact rebuild commands, and
  an async `pytest` run after source edits. The author scoped the docstring hook to `src/`
  and asked for the test hook to be async so it never blocks.

**What Went Well:**
- Two of the day's three design reversals came from the author's questions, not my drafts.
  "Maybe all entries could have a quote block" and "is confidence still the right move" each
  turned a narrow question into the general answer, and the second caught a contradiction I
  had introduced one turn earlier.
- Validating the schema by building it caught a real bug in the new constraint: a place with
  a null `place_source` slipped through, because `NULL IN (...)` is NULL and a CHECK only
  fails on an explicit false. Made the constraint null-safe and re-verified all six
  invariants.
- Auditing code and docs separately made the result readable: the system was consistent, the
  prose describing it was not, and saying so plainly was more useful than one mixed list.

**What Could We Do Better:**
- I introduced the "confidence-gated" wording in `ingestion.md` while ADR-016 had already
  killed confidence project-wide. Writing prose about a stage before checking the ADR that
  governs it is how docs drift in the first place, which the audit an hour later confirmed.
- The docstring saturation was mine to notice and I did not, even though `CLAUDE.md` and a
  standing memory both already asked for minimal comments. The generated code did not follow
  the project's own stated rule.

**Friction Points:**
- Glob and Grep were broken for part of the audit session, so the codebase mapping fell back
  to shell `find`/`grep` through Bash. Workable on a bounded repo, slower than it should be.
- The same Windows encoding snag as previous sessions: bare `python` is the stray 2.7, and
  the console is cp1252, so anything printing accented French needs `PYTHONIOENCODING=utf-8`
  under `uv run`.

**Key Takeaways:**
- When a special case needs a home, check whether the need is general before adding a type.
  A répertoire is not a kind of letter, it is a letter that leans on links and quotes, and
  every letter should be able to do that.
- A decision recorded in an ADR has to be applied to every stage it touches, not just the
  one it was written for. Confidence was killed once and quietly reappeared in a neighbouring
  doc within days.
- Validate a new CHECK by trying to violate it. SQL three-valued logic means a constraint
  that reads correctly can still let nulls through.
- The tells of AI authorship are in the writing, not the design. The decisions in this repo
  hold up; the uniform docstrings did not, and the fix is selectivity rather than stripping.

### 2026-07-17 - Classifier design: tag provenance, and a pre-cutover schema rebuild

**What We Worked On:**
- Turned the classifier POC into a real, resumable pass (`src/lifebook/nlp/classify.py`)
  that writes `entry_themes` / `entry_emotions` over the 1151 entries. Grilled the design one
  decision at a time first; the schema fell out of the grilling, not the other way round.
- **Tag provenance ([ADR-016]).** The load-bearing catch was the author's: going forward the
  *app* writes these tables too, so a hand-tag is not a model suggestion, and a `status`
  column conflates "who made this row" with "where it stands in review." Resolved to: a row
  means the tag applies; **rejecting deletes it**; `source` (`model`/`author`) is pure
  provenance; review state lives on the entry (`tags_classified_at` / `tags_reviewed_at`).
  The two timestamps exist because ADR-012 allows an entry to have zero tags, so absence of
  join rows is otherwise ambiguous.
- **Two columns cut by the author's own test** ("a column earns its place by being filled and
  read"): `confidence` (a 7B's self-report clusters near 0.9 regardless of correctness, noise
  dressed as signal) and `list_version` (`tags_classified_at` vs `themes.created_at` already
  answers its one question, and degrades correctly on a reword). `intensity` stayed, because
  it is reading comprehension, not introspection, and the climate curve reads it.
- **Pre-cutover, not post.** The author pushed back on treating this as a frozen-schema
  migration. Verified every non-empty table regenerates from Git + `data/local/` (entries
  from the assets, all label lists from CSV, `entry_types`/`relationship_types` from inline
  seeds now moved to CSV), so nothing irreplaceable exists yet. Amended ADR-010: the cutover
  is the first *hand-curation* (the app), not the first ingestion. So: edit `schema.sql`,
  `build_db --force`, re-seed, re-ingest. Landed back at exactly 1151 entries, FK/integrity
  clean.
- **entry_types / relationship_types moved to seed CSVs** (author's question: "shouldn't
  those be seeds like the others?"). They gained `slug`/`name`/`status`, joined
  `_LABEL_TABLES`, and `prose.py` now matches on `slug`. This also fixed the missing-`slug`
  drift against the English-slug convention, and makes the planned répertoire entry type a
  CSV edit instead of a migration.
- **Two calls per entry, not one:** the themes prompt says "be selective," the emotions
  prompt says "catch the implicit." Opposite dispositions that a small model blends if asked
  together, so they run separately.

**What Went Well:**
- Grilling before coding paid off twice over: the author caught the author-writes-tags case
  (which broke my `status` design) and the pre-cutover framing (which saved a migration
  runner we do not need yet). Both were reversals I would not have reached alone.
- Building against structure, then verifying the model step last: the whole write path
  (resume, model-only replacement, author-row survival, `--force`, the intensity CHECK) was
  proven on a temp DB copy before Ollama ran, so the only thing left to trust was the model.
- The first real dry run surfaced a genuine, fixable pattern: the model returns the French
  `name` (`nostalgie`, `habitudes`) instead of the English slug. Added a name→slug resolver;
  a re-run then came back with zero off-list tokens.

**What Could We Do Better:**
- Two bugs slipped past the structure tests because they only hit paths those tests did not
  exercise: an `ambiguous column name: id` in the `--entry-id` query (the join added a second
  `id`), and the earlier `select_entries` tests all used the `entry_id=None` branch. Exercise
  each branch of a query builder, not just the default one.

**Friction Points:**
- Same Windows snags as before: bare `python` is the stray 2.7 (use `uv run`), the console is
  cp1252 (`PYTHONIOENCODING=utf-8`), and MSYS paths (`/c/...`) are opaque to Windows Python,
  so temp-DB tests needed `C:/...` paths.
- CPU-only inference is slow (a 3-entry dry run runs past 2 minutes), so live checks ran in
  the background while docs moved forward. The full pass will be an overnight `--commit`.

**Key Takeaways:**
- Put review state where the act happens (on the entry), and keep join rows meaning only "this
  applies." That single move makes rejection a plain DELETE, the four tag states
  unambiguous, and re-runs safe by construction.
- "A column earns its place by being filled and read" is a sharp, reusable test: it cut
  `confidence` (filled with noise) and `list_version` (read from data we already have), while
  keeping `intensity` (filled by comprehension, read by the curve).
- The freeze that matters is the first irreplaceable *hand-curation*, not the first import.
  Imported data that regenerates from Git plus local sources is still pre-cutover, and worth
  the free schema edit while the window is open.

### 2026-07-05 - Local classifier POC: engine vs consumer, Qwen for French, read from the DB

**What We Worked On:**
- Untangled a privacy question ("can I run Claude Code inside Ollama?") into the real
  distinction: **engine vs consumer**. Ollama is the engine that runs a model; Claude Code
  and OpenCode are consumers that call an engine. For the classification pipeline the
  classifier is a component our Python calls, so we need the engine (Ollama), not a coding
  assistant. OpenCode has no role here. Logged this to [learnings.md].
- **Two privacy phases, not one:** *building* the tool (with a cloud model, against
  structure only) and *running* it (a local model, over thousands of private entries) are
  separate data exposures. The local model exists for the running phase; helping write the
  code touches no content. This resolved the author's worry that using Claude at all defeats
  privacy-first.
- **Model + hardware:** Qwen (`qwen2.5:7b`) for French. Classification only needs French
  *comprehension* against a closed tag list, an easy task, so a small local model suffices.
  Checked the machine: Ryzen 7 PRO 7840U, 30 GB RAM, no discrete GPU (Radeon 780M iGPU); a
  7B fits in RAM, CPU speed is the limit, short-output classification runs fine.
- **Built the POC** `src/lifebook/nlp/classify_poc.py` (stdlib only, urllib to Ollama):
  loads the tag vocabulary, builds a French system prompt, calls the local model with
  `format:"json"` + `temperature:0` + `num_ctx:8192`, and splits the returned slugs into
  known vs invented against the allowed set (the hallucination guard).
- **Two design corrections, driven by the author:** the entry is read from `life.db`
  (`--entry-id`), not a `.txt`; the default is a synthetic French sample so a no-arg run
  touches nothing private. And the tag lists are read **from the DB** (`themes`/`emotions`,
  `status='active'`), not the seed CSV. The author caught that slug/name/definition already
  live in the DB, which reversed my earlier "use the seed" call: the classifier is a runtime
  client, so it reads the DB (the source-of-truth principle), and the DB row hands over the
  `id` needed to write `entry_themes`/`entry_emotions`, so no second lookup.

**What Went Well:**
- Naming the engine/consumer split turned a confused question into a clean architecture call
  and stopped us bolting a coding agent onto a data pipeline.
- Verifying each step (seed/DB loading, prompt size, slug validation) without Ollama meant
  everything up to the network call is proven; only the model step waits on the author.

**What Could We Do Better:**
- I initially recommended reading tags from the seed CSV and, before that, described the POC
  as "reads a real entry." Both were sloppy: the first ignored that the DB already holds the
  vocabulary + ids, the second contradicted privacy-first. The author caught both. Check
  what the DB already stores before reaching for the CSV, and never plan to open real content
  when structure is all that's needed.

**Friction Points:**
- Windows console is cp1252, so accented `name` values print as mojibake (`Identit�`) even
  though the DB and the string sent to the model are correct UTF-8. Cosmetic, but a repeat of
  the ingestion session's console-encoding snag.

**Key Takeaways:**
- Engine vs consumer: a pipeline needs the model *runtime* (Ollama), not a coding agent.
  Privacy splits by phase, build against structure, run against content locally.
- Runtime clients read the DB, not the seed CSVs. The CSV is the build-time origin; once the
  DB is seeded it is the source of truth, and it carries the `id` downstream writers need.
- Constrained classification (pick from a closed, DB-sourced list, allow zero, flag anything
  off-list) is what makes a small local model trustworthy for French tagging.

### 2026-07-04 - Prose ingestion: Drive-as-spine, end_date for ranges, bugs caught by tests

**What We Worked On:**
- First ingestion code, and the first look at the real backlog (`data/local/assets`: 276
  Notion files, 119 Drive `.docx`). Built the prose importer in `src/lifebook/ingest/`
  (`docx`, `dates`, `notion`, `prose`) plus `tests/test_ingest.py`.
- **Source strategy, grilled one decision at a time** ([ADR-013]): Drive is the spine;
  Notion per-entry metadata is near-empty (emotions 0/87, tags 6%, people 64%) so it is
  dropped; only the recent Notion-only tail is kept (dated >= 2025-11-01, Lettres journal,
  14 letters). Verified a clean seam (Drive in-body dates end 2025-08-16, zero overlap).
  First pass is prose only: no people, emotions, tags, or structured specials.
- **Classification learned from the files:** a whole-number `Lettre N.` is the year-in-review
  (`birthday`/`year`); every other letter is classified by its count of standalone date
  headers (0 = held out, 1 = single `journal` entry, 2+ = monthly journal split per passage),
  not by the filename number, which drifts. The daily date-header format also drifts by era
  (`1 janvier 2021` early, `Samedi, 1er janvier 2022` later); one regex covers both. `Entré
  #NNN` filing markers and `… du mois :` / `WRAP UPS` recap blocks are stripped. Byte-twin
  `(1)/(2)/(3)` downloads are deduped by body hash.
- **Date ranges** (`1 au 23 novembre 2022`): added a nullable `entries.end_date`
  ([ADR-014]), pre-cutover so no migration. `13(14)` resolves to the start day (13).
- **Nothing dropped silently** (`entries.date` is NOT NULL): date-less letters, and prose
  before a monthly file's first date header, are held out to `data/local/
  ingest_unresolved_dates.csv`. Each imported entry keeps its origin in `entries.source`.
- **Result** (dry run + temp-DB load): 1224 entries (1178 journal passages + 28 single
  letters + 4 reviews + 14 Notion), 2 with `end_date`, 20 files held out (8 date-less +
  12 with orphan preamble). Tests green. The real `life.db` is untouched; the `--commit`
  cutover ([ADR-010]) is left for the author.
- **Successive review rounds** hardened it: unified the recap-skip rule into one `_scan`
  generator, fixed a monthly-path bug that silently dropped 101 pre-header prose paragraphs,
  fixed year-6/7/8 reviews being misclassified because they are filed with `_` not `.`, added
  `entries.source` provenance, and split `<w:br>`/`<w:tab>` so words do not fuse. Each fix
  landed with a test that exercises the real code path, not a hand-built happy case.

**What Went Well:**
- Quantifying overlap and metadata coverage *before* coding made the "drop Notion metadata"
  call obvious and avoided an expensive Notion-to-Drive matching step for data that was
  0 to 6% populated.
- Tests on synthetic paragraphs (no dependency on the private assets) caught two
  silent-data-loss bugs before any real import (see [bugs.md]).
- Cheap scans over the corpus corrected two wrong assumptions: the `Lettre N.x` number is
  not a reliable join key (the hand-transfer renumbered), and the daily-date format changed
  by era.

**What Could We Do Better:**
- The first date-header regex was year-only and silently under-matched the weekday-prefixed
  eras, which briefly looked like "58 date-less journals." Sample across eras before
  trusting one format.

**Friction Points:**
- `python` on this machine is the stray 2.7 ([ADR-008]); analysis scripts must run under
  `uv run`. The Windows console is cp1252, so accented output needs `PYTHONIOENCODING=utf-8`.

**Key Takeaways:**
- For messy multi-source history, quantify overlap and metadata completeness first. The
  cheap complete signal (dates) beat the expensive incomplete one (hand metadata).
- Tests on synthetic input are the guardrail for a parser that moves or removes content:
  both bugs here quietly dropped real prose and were invisible in a summary count.
- Capture, do not collapse: `end_date` keeps the 2 spanning passages honest instead of
  flattening them to a single day.

### 2026-06-25 - Themes seed: define the gate, freeze the list, full-life coverage

**What We Worked On:**
- Reviewed and redesigned `data/seed/themes.csv` before sealing it, grilling each decision
  one at a time. Net path: a 22-row provisional set down to 21 frozen, full-life themes.
- **Defined the gate first (the load-bearing move):** a theme is an aboutness, a subject
  an entry is *about*. It is not a mode of writing, a significance level, or a feeling. This
  test drove every cut and add.
- **Cut the leaks the gate exposes:** cross-dimension duplicates `emotions` and `gratitude`
  (`gratitude` is already an emotion); non-aboutness pseudo-themes `reflections` (a writing
  *mode*) and `daily-life` (a *significance level*, the worst offender, which would co-fire on most
  entries). Collapsed the fuzzy introspection cluster `identity`/`mindset`/`reflections`/
  `meaning` → `identity` + `meaning`.
- **Policy reversal → [ADR-012]:** frozen meanings, append-only, full-life-anticipated, no
  `other`. This amends ADR-005 (drops bootstrap-from-corpus-then-freeze, versioned-growth-
  as-the-plan, and the `other` escape hatch). Consequence recorded for the pipeline: the
  classifier must be allowed to emit zero themes and never forced to pick.
- **Full-life coverage:** added `spirituality`, `parenting`, `sexuality`, `society`, `leisure`,
  `body`; re-scoped `family` (→ origins/kin) and `love` (→ couple) so `parenting` and
  `sexuality` get clean edges.
- **`ambition` → `direction`/Direction de vie:** renamed to shed the success/performance
  connotation and absorb life pivots. Rejected `projects` (would double-tag every domain theme)
  and a standalone `transitions` theme (significance-level cousin of `daily-life`).
- **`society` broadened** from civic-participation to also own the outward gaze (worldview,
  social critique, ideologies, collective identity).
- **Boundary/wording fixes caught on re-reading:** narrowed `grief` off "transition/changement"
  creep; depluralized circular `identity`/`family` defs; split the `health`/`habits` seam
  ("hygiène de vie" → discipline); and, after the rename, removed "direction de vie" from the
  `meaning` def, which had started revendicating the new `direction` theme's territory.
- **Slug audit:** 21 unique, convention-consistent (lowercase single words, no separators);
  only `grief` collides with an `nsfw_tags` slug, which is intentional and documented (orthogonal axes,
  separate tables).
- **Applied across 4 files:** rewrote `themes.csv`, wrote ADR-012, trimmed the "provisional/
  bootstrap" framing out of `data/seed/README.md`, and in `improvements.md` superseded the
  corpus-bootstrap task + updated the classifier task (allow zero labels).

**What Went Well:**
- Writing the *definition of a theme* before touching the list turned vague "feels redundant"
  intuitions into a sharp, repeatable test. The aboutness gate did the actual work.
- Cross-checking each label against the *other* dimensions caught the duplicates fast
  (`gratitude` already an emotion; `grief` shared with nsfw is fine because nsfw is an
  orthogonal sensitivity axis).

**What Could We Do Better:**
- Same root cause as the emotions session: the provisional set carried errors (`emotions`,
  `gratitude`, `reflections`, `daily-life`) precisely because it was drafted before a
  definition existed and without cross-checking the other dimensions. Define the gate, then
  draft the list, in that order.

**Friction Points:**
- Scope/wording collisions only surfaced on a final re-read: the `ambition → direction` rename
  silently invalidated the `meaning` def, which still said "direction de vie." A rename needs a
  follow-up pass over every *other* theme's definition for the old term.

**Key Takeaways:**
- A theme is an aboutness. It is not a mode, a significance level, or a feeling. Cross-dimension
  slug overlap is allowed because emotions/nsfw are orthogonal axes, separate from competing subjects.
- Frozen meanings, append-only, and no `other` together mean the pipeline must support an entry with
  *no* theme (the m2m join makes zero rows the honest representation) and must never force a pick.
- For a lifetime archive, freeze the *meaning* and not the *size*: anticipate the full arc now, let
  unused themes sit, and only ever append a genuinely new life-domain.

### 2026-06-25 - Emotions seed: 2-D mood meter, 9-family wheel, "love is not an emotion"

**What We Worked On:**
- Reviewed and redesigned `data/seed/emotions.csv` before its first seed. Grilled every
  decision one at a time ([ADR-011]).
- **Vocabulary** → **35 emotions** (from a 32-entry draft): pruned trait-like entries
  (`créativité`, `bienveillance`) and redundant near-synonyms (`appreciation`, `power`,
  `frustration`, `exclusion`); added memoir-relevant gaps (`nostalgia`, `pride`, `relief`,
  `serenity`, `regret`, `awe`, `surprise`) and a `disgust`/`contempt` pair.
- **Slugs** → English nouns (resolving an adjective/noun drift vs the doc's examples);
  `name`/`definition` stay French-first (ADR-007).
- **2-D mood meter:** added `arousal` (0..1) alongside `valence`, reversing ADR-005's
  valence-only choice (the cheap, pre-data moment per ADR-010). Valence recalibrated
  symmetric, full ±1.0 used (`affection` +1.0 ↔ `powerlessness` −1.0).
- **9-family wheel** via a new `family` column. Pleasant split 3 ways (Joie / Tendresse /
  Sérénité) to match the 5 unpleasant families, avoiding Ekman's negativity bias on a
  grouped chart.
- **Dimensional clean-up:** `love`/Amour removed as an emotion. Its senses route to where
  they belong (felt warmth = `affection`; the bond = `people`+relationship_type; love-as-
  subject = the existing `love` **theme**). Confirmed "Suisse 2026" is an **event** and
  "voyage" a **theme**, with no free-form tags.
- **Applied across 6 files:** rewrote the CSV, added `arousal`+`family` to `schema.sql`,
  extended `seed_labels.py`, updated `database.md`, wrote ADR-011 (+ superseded note on
  ADR-005), and refreshed the stale `test_db_foundation.py` assertions. Full suite green.

**What Went Well:**
- One-decision-at-a-time grilling kept a wide design space (vocabulary, slugs, scale,
  families, balance) tractable and surfaced the real architectural reversal (arousal) and
  the conceptual error (love-as-emotion) deliberately rather than by accident.
- The "who / felt / about / which-happening" test gave a reusable rule for keeping people,
  emotions, themes, and events from bleeding into each other.

**What Could We Do Better:**
- The author had to catch the love/emotion conflation. The first family proposals carried
  "Amour" as a family even though `love` already existed as a theme. Should cross-check a
  new label against the *other* dimensions' existing lists before proposing it.

**Friction Points:**
- The seed tests were already stale (asserted 6 emotions vs a 32-row CSV) and `themes.csv`
  had independently grown 7 → 22 rows outside the session. Both tripped the suite, so
  the counts needed re-syncing. A seed-count test pinned to a hand-written number drifts
  every time a CSV changes; consider deriving the expected count from the CSV instead.

**Key Takeaways:**
- **Capture granularity ≠ display granularity:** keep the rich 35-label list for tagging,
  roll up to 9 families only for charts. You can aggregate up but never recover detail you
  didn't capture, so resist shrinking the *list* to fix a *graph*.
- Only **slugs** are costly to change post-seed (deprecate+insert by `slug`); `name`,
  `valence`, `arousal`, `family` are re-tunable `UPDATE`s on every re-seed.
- A label is only an *emotion* if it's a momentary felt state with an intensity. Bonds,
  subjects, and traits belong to other dimensions.

### 2026-06-24 - Project setup: the data-layer foundation (first code)

**What We Worked On:**
- First code in the repo (previously docs-only). Built the **reproducible `life.db`
  foundation**, the prerequisite for every other client (app, pipeline, publication).
- **Tooling & layout:** uv + Python 3.12 ([ADR-008]); src-layout, with `pyproject.toml` at
  the repo root, `src/lifebook/` as the sole DB-writing package, `frontend/` + `data/` +
  `tests/` at the root ([ADR-009]).
- **`schema.sql`**: all 28 tables from database.md as production-grade SQLite DDL:
  `AUTOINCREMENT` on every id, `created_at`/`updated_at` + `AFTER UPDATE` trigger on
  every table, TEXT ISO-8601 dates with a `GLOB` shape check, FK `ON DELETE`
  cascade/restrict rules, indexes, `PRAGMA user_version = 1`, inline seeds for
  `entry_types` + `relationship_types`.
- **Scripts (stdlib only):** `db.connect()` helper (enables `foreign_keys`), `build_db`
  (refuse-unless-`--force`), `seed_labels` (CSV-authoritative upsert + deprecate/
  reactivate), `seed_config` (reads gitignored `data/local/config.toml`).
- **Seed CSVs** (French names/definitions, English slugs) for themes/emotions/nsfw_tags;
  provisional emotion valences.
- **pytest** smoke test (9 tests) + documented migrations cutover ([ADR-010]); synced
  database.md and README.

**What Went Well:**
- Grilling out every schema decision *before* coding (id reuse, audit columns, FK delete
  rules, date storage, status semantics) meant the DDL was written once, deliberately.
- All-temp-DB tests let the suite run without touching the real `life.db`.

**Friction Points:**
- **GLOB vs LIKE wildcards:** first wrote the date check as `GLOB '____-__-__'`; GLOB uses
  `?`/`*` (not `_`/`%`), so it rejected valid dates. Fixed to `GLOB '????-??-??'`. (Logged
  in bugs.md.)

**Key Takeaways:**
- `connect()` centralizing `PRAGMA foreign_keys = ON` matters. FK enforcement is
  per-connection in SQLite and silently off otherwise.
- The build's refuse-unless-`--force` guard is the practical backstop for the ADR-010
  "never destroy real data" rule.

### 2026-06-24 - Location & map module

**What We Worked On:**
- Decided `events` tags aren't enough for a map (no coordinates, too coarse). Added a
  proper geographic dimension:
  - **`places`** table (canonical, `id`, `name`, `lat`, `lng`, optional `kind`),
    author-managed like `people`, not Git-seeded.
  - **`entries.place_id`**: where you were for that entry (one place; nullable).
  - Trip/year/whole-span maps are **derived by filtering** (a trip's map = places of the
    entries tagged with that event). No extra link tables, consistent with the atomic
    rule.
- Added the **map module** to the app scope (pick/confirm location) and a **Places / map**
  cartography section to product.md. Map libs (Leaflet/MapLibre) noted in references.

**Assumptions to confirm:**
- One place per entry (single `place_id`, not a multi-place join).
- A "home" default isn't modeled yet (null = home/unknown); could add `config` home later.

**Key Takeaways:**
- Same pattern again: put the atomic fact on the entry (`place_id`), let groupings
  (trips, years) emerge by filtering.

### 2026-06-24 - English slugs, author_birthdate, events become a tag

**What We Worked On:**
- **English slugs everywhere** (display labels stay French, app-side): entry type
  `fete` → `birthday_review`; tables `abecedaires`/`abecedaire_items` →
  `alphabets`/`alphabet_items`. Other slugs already English.
- **`config.author_dob` → `author_birthdate`** across all docs.
- **Dropped the `event` entry type**, replaced with an **`events` tag dimension**:
  `events` (id, name, optional start/end dates) + `entry_events` join. Author-managed in
  the app (select-or-add), not seeded, not classifier-driven, French names like
  *Suisse 2024* / *Espagne 2016*. It groups entries across time (a trip/place), which a
  theme wouldn't. Yearly "notable events" now = the events tagged that year (dropped
  `notable_events_json`).
- Swept product (double-temporality table, new "Named events / trips" section),
  ingestion (classify step), vision into line.

**Key Takeaways:**
- Three tag/grouping dimensions now, by origin: **themes/emotions** (NLP, Git-seeded),
  **people** and **events** (author-managed instances), and **nsfw_tags** (Git-seeded,
  sensitivity). Events are the new "happening/trip" grouping.

### 2026-06-24 - Renamed to Lifebook; real content model from the Word/Notion transfer

**What We Worked On:**
- **Naming:** system is now **Lifebook** (matches the git repo). The book is a
  **volume** = a chosen date range; cadence (decade / 5-year / yearly) is undecided.
  Swept "Décade"/"decade" across README, brief, CLAUDE, vision, product, architecture.
- **Decade out of `config`:** a volume is an app/export `date_range` filter, not stored.
  `config` now holds only `author_dob`. "Reproducible by decade" → "for any date range".
- **Atomic rule made explicit:** one entry = one date; multi-dated Word passages split
  into one entry each; grouping is by filter. Added `date_precision` (day/week/month/
  year) and `title` to `entries`.
- **Real content types captured** from the actual transfer:
  - `entries` types: `journal` (Lettres), `fete` (year-in-review by age, replacing the
    `birthday_reviews` table), `fun_fact`, `prompt` (title=Q, content=A), `event`.
  - New structured tables: `books` + `book_citations`, `abecedaires` + `abecedaire_items`,
    `bingos` + `bingo_cells`, `bucketlist_items` (running list, history derived).
- Updated product.md content layers, ingestion (two source shapes, split rule, precision,
  numbering-is-filing) to match.

**Assumptions to confirm:**
- Collapsing `birthday_reviews` into `fete` entries.
- Structured artifacts (books/abécédaire/bingo/bucketlist) are *not* run through
  people/themes/emotions analysis.
- `bucketlist` is one global running list (not per volume).

**Key Takeaways:**
- The atomic "one entry per date, group by filter" rule is the backbone. The author's
  own Word numbering scheme is filing, deliberately not modeled.

### 2026-06-24 - Top categories: app-managed, not Git-seeded

**What We Worked On:**
- Decided top-list categories are a small **app-managed** lookup: a select-or-add field,
  not a Git seed CSV.
- Schema: added `top_categories` (id, slug, name); `top_lists.category` (free text) →
  `category_id` FK. Stable id lets a category aggregate across years even if renamed.
- Recorded the distinguishing rule (in database.md, architecture.md, ADR-005):
  **lists the classifier reads** (themes / emotions / nsfw_tags) are seeded from Git
  and versioned; **purely editorial lists** (top_categories) live in the DB and are
  managed in the app, like people / aliases.

**Key Takeaways:**
- "Controlled list" isn't one pattern. There are two, split by whether the pipeline
  reads it. That distinction now has a written home.

### 2026-06-24 - "Music" generalized to yearly tops

**What We Worked On:**
- Clarified that the "yearly music Top 10" is really a general **yearly tops** feature:
  varied categories per year (songs, games by hours, books, reddit, …) and varied N
  (top 10 / 5 / 3).
- Replaced `yearly_reviews.top_songs_json` with two tables: `top_lists`
  (id, year, category, title) and `top_list_items` (id, list_id, rank, label, detail).
  Typed-but-flexible: any category, any length, queryable across the decade.
- Generalized the book sections accordingly (product.md "Yearly tops" + cartography
  "Tops over time"); swept brief/architecture/ingestion wording.

**Resolved (was deferred):**
- The earlier "music data source (Spotify/Last.fm)" open item is moot. The tops are
  written in the Word docs, so they come in through normal ingestion; exact parsing
  TBD when we see the files.

**Key Takeaways:**
- Normalized over a JSON blob because the cartography wants to trace a single category
  (music, games, …) across years, which needs queryable rows rather than opaque JSON.

### 2026-06-24 - Config table, French ADR, events & numbering

**What We Worked On:**
- Closed three gaps from a second structure review.
- **`config` table** added to `database.md` (single row: `author_dob`, decade
  bounds), which unblocks personal time / age, which had no birthdate to compute from.
- **ADR-007** added: content is French; tooling is French-first (spaCy `fr_core_news`,
  French dates, French LLM prompts; `slug` stays neutral, `name`/`definition` French).
- **Events & numbering** clarified: notable events are `event`-type entries, curated
  per year via `yearly_reviews.notable_events_json`; the book's entry number is a
  render-time 1..N chronological sequence, not the stable DB `id`.
- Swept French note into `ingestion.md`, `references.md`, `CLAUDE.md`.

**Decided not to capture (for now):**
- Music data source (Spotify/Last.fm), deferred by choice.

**Key Takeaways:**
- The biggest catch was conceptual rather than cosmetic: half the "two clocks" idea was
  uncomputable because no birthdate was stored anywhere.

### 2026-06-24 - Structure gap-review and the curation app

**What We Worked On:**
- Reviewed the docs for gaps and resolved a privacy contradiction.
- **ADR-004 rewritten:** encrypt cloud backups of `life.db`; retire the Word/Notion
  source docs after ingestion (DB becomes source of truth).
- **ADR-006 added:** local-first curation app, React + TipTap over a local FastAPI
  backend; capture + human-in-the-loop review; Python stays the only DB writer.
- **New `ingestion.md`:** import path for the Word-in-Google-Drive + Notion backlog,
  entry delimiting, date parsing, people/alias resolution, source retirement.
- **Schema baselined** in `database.md`: `entries.nsfw_level` (graded, replaces the
  boolean) from the start; removed the `media` table (out of scope for now).
- Updated architecture (clients-of-`life.db` model + "who writes what"), brief,
  README, CLAUDE, vision, product for consistency.
- Deferred: publication export mechanics (TBD at production time) and the run/setup
  runbook (when coding starts). Removed the now-baseline "graded NSFW" improvement.

**What Went Well:**
- The "who writes what" rule kept the second writer (the app) from muddying the
  single-source-of-truth principle.
- Resolving the cloud-backup contradiction tied ADR-004 back to ADR-005's privacy bar.

**Key Takeaways:**
- The app is best framed as the *curation hub* rather than just an editor. It's where the
  pipeline's suggestions become confirmed data.

### 2026-06-24 - Structuring the source brief into the docs system

**What We Worked On:**
- Took the raw source brief (a French source file, since removed) and distributed it
  across the documentation structure.
- Filled the empty/template docs: vision, references, decisions (ADRs), and improvements.
- Added new files to give the material a coherent home:
  - `00_briefing/editorial-concept.md`: the book's structure and content layers.
  - `01_building/architecture.md`: the three-layer system + workflow + backups.
  - `01_building/data-model.md`: the full `life.db` schema reference.
  - Root `README.md` and `CLAUDE.md` as entry points / AI guidance.
- Later trimmed the structure: folded the design principles into `vision.md` and the
  personas into `brief.md`, deleting the separate `design/` and `personas/` folders.

**What Went Well:**
- The source split cleanly along the dev-journal structure: vision → inspirations,
  architecture choices → ADRs, schema → its own reference, content spec → editorial.
- Cross-linked the docs so each concept points to its rationale and its schema.

**What Could We Do Better:**
- Meta-docs were written in English while the source is French; revisit if the author
  prefers French throughout.

**Friction Points:**
- `brief.md` initially contained a spec from an unrelated project; rewrote it as the
  actual Décade project brief and removed the stale cross-references.

**Key Takeaways:**
- The non-negotiable thread across every doc: data is the source of truth, and the
  renderer is replaceable. Everything else (durability, ownership, reproducibility)
  follows from that.

---

## Format

### YYYY-MM-DD - Session Title

**What We Worked On:**
- Main objectives and tasks completed
- Features implemented or problems solved

**What Went Well:**
- Successful approaches and techniques
- Effective collaboration patterns
- Quick wins

**What Could We Do Better:**
- Areas for improvement
- Misunderstandings or miscommunications
- Process inefficiencies

**Friction Points:**
- Technical blockers encountered
- Communication challenges
- Tool or workflow limitations

**Key Takeaways:**
- Lessons learned for future sessions
- Best practices identified
