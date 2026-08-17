# Learnings

Document new concepts, techniques, and knowledge gained. Reference this file to build on past learning and find resources for deeper understanding.

<!-- Newest first: a new entry goes directly below this line. Template at the bottom. -->

### 2026-08-17 - A label a small model gets wrong lexically can be fixed; a label it gets wrong conceptually cannot

**What Was New:**
- Six rounds of tuning the theme classifier against a graded sample, with the label list
  and the prompt as the two levers. Two labels were fixed outright and one resisted
  everything, and the difference between them turned out to be predictable.
- `parenting` fired on entries about the author's own parents. The cause was in the
  neighbouring gloss: `family` read "dynamiques avec la **parenté**", and *Parentalité* is
  the nearest label to that word. Removing it took the label from 1 to 0.
- `direction` was picked on trip planning and on going out to buy a cooler. Its gloss read
  "ambitions, **grands projets**, bifurcations", and a camping trip is a project. Removing
  the word took it from 13 to 4, and naming *préparatifs* in `travel` gave the content
  somewhere to go.
- `creativity` was picked for watching a series, visiting a museum, baking bread, and for
  writing an entry poetically. Four attempts moved it 8 -> 14 -> 12 -> 11 -> 11.

**Key Points:**

| Intervention on `creativity` | Count (of ~31) |
|---|---|
| baseline | 8 |
| exclusion clauses ("Pas le fait de regarder...") | 14 |
| positive rewrite with verbs | 12 |
| narrowed to art-form nouns, museums added to `leisure` | 11 |
| worked examples showing the boundary (v7) | 11 |

- The two labels that were fixable failed **lexically**: a specific word in a gloss pulled
  the model to the wrong label, and deleting the word fixed it. `creativity` fails
  **conceptually**: it needs "whose art is this, mine or someone else's", which is not a
  property of the text. A museum, a series and a recipe sit next to "art" however the
  definition is worded, so rewording cannot reach it.
- Negative clauses were ignored outright. "Ne s'applique pas...", "Pas le fait de..." moved
  nothing, and the round that added them was the worst of the six. Every definition is now
  positive-only, with a test enforcing it.
- **Over-tagging relocates rather than reduces.** Themes per entry held at 2.1-2.3 across
  every round while individual labels moved underneath: constraining `direction` sent the
  mass to `creativity`, and constraining that sent it on to `identity`. One entry of 304
  characters was tagged `direction`, then `creativity`, then `creativity` again. The model
  is not choosing wrongly so much as declining to choose nothing.
- Worked examples anchor the labels they demonstrate. Two of seven examples answered
  `leisure`; `leisure` went 6 -> 11 and took `family`, `friendship`, `work` and `home` off
  entries that had them right, including putting a theme on a 76-character entry the
  previous version had correctly left empty. The default stayed at v6, not the newest.
- Tightening trades false positives for false negatives at roughly one for one once the
  obvious errors are gone. `direction` at 4 is below its old baseline of 8, and one entry
  that genuinely was about life direction lost the label to get there.

- The six versions lived side by side in a `PROMPTS` registry while the comparison ran,
  which is what made reverting to v6 a one-line change after v7 lost. Once the answer was
  settled the registry was collapsed to the chosen pair, `theme_system` and
  `emotion_system`, and the losing versions deleted. The numbers above are the record; the
  code carries only what runs.

**Sources:**
- `src/lifebook/nlp/classify.py`, `theme_system` / `emotion_system` and their docstrings.
- `data/seed/themes.csv`, and the graded review files in `data/local/` written by `--out`.

**Applied In:**
- The theme definitions, the v5/v6/v7 prompts, and `--ids` for a stable comparison set.

---

### 2026-08-07 - Making a classifier cite its evidence helps one dimension and hurts the other

**What Was New:**
- A 7B local model over-tags. On a 31-entry graded sample it put 12 emotions on one rafting
  entry, `boredom` and `powerlessness` among them, and reached for `direction de vie` on 11
  entries in 31, including a restaurant meal and a walk in the woods.
- The obvious fix is to make the model quote the passage carrying each label, on the theory
  that a label you have to justify is one you cannot pick by default.
- It worked on emotions and backfired on themes, which is only visible if the two are
  measured separately.

**Key Points:**

| Prompt | Emotions per entry | 12-emotion entry | `direction` picked |
|---|---|---|---|
| v1, no evidence rule | 4.2 | 12 | 8 |
| v2, evidence on both calls | 3.2 | 7 | 13 |
| v3, evidence on emotions only | 3.2 | 7 | 8 |

- The emotion tail collapsed without losing the real signal: the rafting entry kept its
  `excitement`.
- Themes went the wrong way because the model can always find *some* sentence about plans or
  choices, so the citation rule licensed the vague label instead of restraining it.
- The theme fix belonged in the label definitions, not the prompt. `direction` now reads "le
  cap qu'on donne à sa vie… pas les décisions ordinaires d'une journée", and `learning`
  widened past school. A label system lives on where its boundaries are drawn.
- A citation the model invents is worse than none, so `_grounded()` checks the quote against
  the text and counts the misses. It never drops a label, because dropping would change what
  the two runs are comparing.
- The two calls are independent, so prompt versions mix freely. `PROMPTS` keeps all three and
  the default is the measured combination rather than the newest one.

**Sources:**
- `src/lifebook/nlp/classify.py`, the `PROMPTS` table and `theme_system_v2` / `emotion_system_v2`.
- Graded review files in `data/local/`, written by `--out`.

---

### 2026-08-06 - A NER label is not stable enough to route on

> Names in this file, and everywhere else in the repo, are pseudonyms. The counts are the
> real measurements; the people are not identifiable.

**What Was New:**
- spaCy assigns an entity label per mention, independently each time. Over a corpus, the same
  name comes back as a different type on different occurrences.
- The first design routed on that label: `PER` to people, `LOC` to places, `ORG` and `MISC`
  discarded. Reading one queue by hand killed the premise.

**Key Points:**

| Form | PER | LOC | MISC | What it actually is |
|---|---:|---:|---:|---|
| Éloi | 6 | 0 | 83 | person |
| Rémi | 85 | 0 | 46 | person |
| Loubie | 0 | 49 | 9 | person |

- Routing on the label filed Éloi under 3 entries when the raw output had him in 49. The
  loss was invisible: nothing errored, the queue simply looked shorter than the truth.
- The type is a property of the *name*, not of the mention. So one table, one `kind` column,
  and moving something between types is one update.
- `unknown` had to be a real state rather than a failure. Most of the culture arrives that
  way, and so do people the model never recognised.
- Deleting junk needed a tombstone. Without one, dismissing `Ça` means it returns from any of
  its 432 unreviewed entries on the next run. That is the only stored negative in the schema.

**Sources:**
- [ADR-020 and ADR-021](decisions.md), the second revising the first.
- `src/lifebook/db/schema.sql`, the `names` table comments.

---

### 2026-07-05 - Local LLM for classification: engine vs consumer, and Qwen for French

**What Was New:**
- Sorting out what runs a local model versus what calls one, while picking the tool for
  local emotion/theme classification of the French entries (privacy-first, so it stays
  on the machine).

**Key Points:**
- **Engine vs consumer are different layers.** Ollama is the *engine*: it loads a model
  and exposes a small local API that programs call. OpenCode and Claude Code are
  *consumers*: coding assistants that call out to an engine, they do not run a model
  themselves. For the pipeline, the classifier is a component our Python calls, so we
  need the engine (Ollama), not a coding assistant. OpenCode has no role here.
- **Ollama over embedding the model in Python.** We could load the model directly
  (llama-cpp-python, transformers), but Ollama is fewer moving parts: `ollama pull` once,
  then call it in a few lines. Swapping models is a one-line change, so the choice is
  low-stakes and reversible.
- **Qwen handles French fine for this.** Qwen3 lists French among its native languages and
  beats Mistral's small models on multilingual work. Classification only needs French
  *comprehension* (read the entry, emit a label), which is far easier than generating
  French prose, so the bar is low. Keep content, prompt, and label vocabulary all in
  French so the model never drifts (fits the French-first tooling principle, ADR-007).
- **Constrained classification, not open generation.** Emotion and theme are done by
  handing the model the fixed list of allowed tags and asking it to pick from that set.
  This is why a small local model is enough: it is choosing from a closed vocabulary, not
  inventing labels.
- **Hardware reality (this machine):** Ryzen 7 PRO 7840U, 30 GB RAM, no discrete GPU
  (Radeon 780M iGPU). A 7B-14B model fits comfortably in RAM; the limit is CPU speed, not
  memory. Classification is short-output so it runs much faster than agentic coding would.

**Sources:**
- [Ollama: OpenCode integration](https://docs.ollama.com/integrations/opencode),
  [Qwen 3 vs Mistral 2026](https://www.kunalganglani.com/blog/qwen-3-vs-mistral-2026).

**Applied In:**
- Local classification pass in the Python processing pipeline (emotion + theme tagging).

### 2026-06-24 - pathlib, functions/type hints, and a single DB front door

**What Was New:**
- Concepts from `lifebook/db/__init__.py`: robust file paths, function definitions with
  type hints, and centralizing DB connections.

**Key Points:**
- **Robust paths with `pathlib`:** `Path(__file__).resolve().parent` gives the folder of
  the current file; walking `.parent` upward derives the repo root. Building paths this
  way means commands work regardless of the current working directory (vs hard-coding
  `"data/local/life.db"`). `__file__` ≈ Node's `__filename`.
- **`/` joins Path segments:** `REPO_ROOT / "data" / "seed"` ≈ `path.join(...)`, and it
  uses the OS-correct separator. UPPERCASE names = "constant" convention; leading `_`
  (e.g. `_DB_DIR`) = "internal, don't import elsewhere" convention.
- **Functions & type hints:** `def connect(path: Path | str = LIFE_DB_PATH) -> sqlite3.Connection:`.
  Here `path: Path | str` is a type hint (optional, TypeScript-style; `|` = "or"),
  `= LIFE_DB_PATH` is a default argument, `-> ...` is the return type. `from __future__
  import annotations` at the top enables modern hint syntax (boilerplate).
- **Single DB front door:** every client opens the DB via `connect()`, which always runs
  `PRAGMA foreign_keys = ON` (FK enforcement is per-connection + OFF by default in
  SQLite) and sets `row_factory = sqlite3.Row` (read columns by name, `row["slug"]`,
  instead of by index `row[0]`). Define the safety/convenience once, get it everywhere.

**Sources:**
- [pathlib](https://docs.python.org/3/library/pathlib.html),
  [typing](https://docs.python.org/3/library/typing.html),
  [sqlite3.Row](https://docs.python.org/3/library/sqlite3.html#sqlite3.Row).

**Applied In:**
- `src/lifebook/db/__init__.py` (`connect()` + path constants).

### 2026-06-24 - Python modules, packages, __init__.py, docstrings

**What Was New:**
- What makes a folder an importable package, and why `__init__.py` files exist.

**Key Points:**
- **Module** = a single `.py` file. **Package** = a *folder* marked by an `__init__.py`
  file (which can contain sub-packages). The folder/file names are the import names.
- `__init__.py` signals "this folder is an importable package" and runs once on first
  import: the natural home for package-level setup or just a docstring. Rough Node
  analogy: `__init__.py` ≈ a folder's `index.js` (the entry point when you import a folder).
- Ours is intentionally empty except a docstring: existence makes `lifebook`
  importable; we deliberately don't re-export anything, so imports stay explicit
  (`from lifebook.db import connect`) and cheap.
- **Docstring** = a `"""triple-quoted"""` string at the top of a module/function; Python
  keeps it as the object's official documentation (like JSDoc, but a real string).
- Import dots map to the folder tree: `from lifebook.db import connect` = package →
  sub-package → name. "Dunder" = double-underscore, Python's marker for special names
  (`__init__`, `__name__`, …).

**Sources:**
- [Python tutorial: Modules & Packages](https://docs.python.org/3/tutorial/modules.html),
  [PEP 257: docstrings](https://peps.python.org/pep-0257/).

**Applied In:**
- `src/lifebook/__init__.py` and every sub-package's `__init__.py`.

### 2026-06-24 - Pinning the Python version (.python-version)

**What Was New:**
- The role of the one-line `.python-version` file, and how it differs from
  `requires-python` ([ADR-008](decisions.md)).

**Key Points:**
- `.python-version` is a one-line file (`3.12`) naming the exact Python the project
  develops on. `uv` reads it and uses that version, even auto-downloading it if the
  machine doesn't have it (we saw it fetch CPython 3.12.13).
- Distinct from `pyproject.toml`'s `requires-python = ">=3.12"`, which sets the minimum
  allowed. So: `.python-version` = "the exact one we use"; `requires-python` = "the
  floor we support".
- Committed to Git so the pin travels with the project, with no "which Python?" drift across
  machines. Especially valuable here, where the box has 2.7 (`python`) and 3.11 (`py`).
- Roughly the Python equivalent of `.nvmrc` for Node.

**Sources:**
- [uv: Python versions](https://docs.astral.sh/uv/concepts/python-versions/).

**Applied In:**
- `.python-version` (repo root) + `requires-python` in `pyproject.toml`.

### 2026-06-24 - Python build backends (and why hatchling)

**What Was New:**
- Came up explaining `pyproject.toml`'s `[build-system]` block ([ADR-008](decisions.md)).

**Key Points:**
- Making code an installable package (so `import lifebook` works after `uv sync`)
  requires a **build backend**: the tool that turns the source folder into an
  installable "wheel". It's what `[build-system]` names.
- Python splits this in two (PEP 517): a build **frontend** (the tool you run, `uv` or
  `pip`) calls a build **backend** (does the actual building, `hatchling`). You interact
  with the frontend constantly and the backend essentially never.
- **Why hatchling here:** it's uv's default, needs minimal config (our whole build is one
  line, `packages = ["src/lifebook"]`), is standards-based (pure `pyproject.toml`, no
  `setup.py`), and well-maintained.
- **Low-stakes / swappable:** the backend only affects how the package is *built/installed*;
  it does not change how the code *runs*. Alternatives: `setuptools` (older, more powerful, noisier
  config), `flit-core` (minimal), `maturin` (for Rust). Switching later is a few lines.

**Sources:**
- [Hatchling](https://hatch.pypa.io/latest/), [PEP 517 (build backends)](https://peps.python.org/pep-0517/),
  [packaging overview](https://packaging.python.org/en/latest/).

**Applied In:**
- `pyproject.toml` `[build-system]` + `[tool.hatch.build.targets.wheel]`.

### 2026-06-24 - SQLite gotchas + Python packaging (uv, src-layout)

**What Was New:**
- Concepts that shaped the data-layer foundation ([sessions.md](sessions.md),
  [ADR-008/009/010](decisions.md)).

**Key Points:**
- **`PRAGMA foreign_keys` is per-connection and defaults OFF** in SQLite. FK constraints
  are silently *not enforced* unless every connection turns it on; hence the shared
  `lifebook.db.connect()` helper.
- **`GLOB` ≠ `LIKE` wildcards.** `GLOB` uses `?` (one char) / `*` (many); `LIKE` uses `_`
  / `%`. Mixing them silently breaks pattern CHECKs (see [bugs.md](../02_fixing/bugs.md)).
- **No native date type.** Dates are stored as `TEXT` ISO-8601 (`YYYY-MM-DD`), which sorts
  chronologically and reads forever; `date_precision` controls rendering.
- **`AUTOINCREMENT` prevents id reuse.** Plain `INTEGER PRIMARY KEY` can reuse the id of a
  deleted highest row; `AUTOINCREMENT` guarantees monotonic, never-reused ids.
- **No `ON UPDATE` for columns.** `updated_at` is maintained by a per-table `AFTER UPDATE`
  trigger, with a `WHEN OLD.updated_at = NEW.updated_at` guard to avoid recursion.
- **uv + src-layout.** uv pins the interpreter (`.python-version`) so `uv run` always uses
  the right Python; the **src-layout** (`pyproject.toml` at root, package under `src/`)
  means code is imported only when installed: tests run against the installed package,
  catching packaging mistakes.

**Sources:**
- SQLite: [foreign keys](https://www.sqlite.org/foreignkeys.html),
  [GLOB/LIKE](https://www.sqlite.org/lang_expr.html#like),
  [AUTOINCREMENT](https://www.sqlite.org/autoinc.html),
  [date/time](https://www.sqlite.org/lang_datefunc.html).
- Python: [uv docs](https://docs.astral.sh/uv/),
  [src-layout vs flat](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/).

**Applied In:**
- `src/lifebook/db/` (schema.sql, connect(), build/seed scripts) and the project layout.

---

## Format

### YYYY-MM-DD - Learning Title

**What Was New:**
- Core concept or technique learned
- Context of when it came up

**Key Points:**
- Important details to remember
- How it works or why it matters

**Sources:**
- Documentation links
- Articles or tutorials referenced
- Code examples or repositories

**Where to Learn More:**
- Advanced resources
- Related topics to explore
- Practice exercises or projects

**Applied In:**
- Where/how this was used in practice (optional)
