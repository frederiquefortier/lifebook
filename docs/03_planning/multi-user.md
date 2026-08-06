# Multi-user (if Lifebook ever ships to other people)

Lifebook is built for one person, on one machine, with one `life.db`. This file parks the
idea of turning it into something other people could use, so the thought is written down
without bending the current build toward it.

**Status: not planned, not scheduled.** Nothing here is a decision. No ADR should cite this
file as a reason to do anything. It exists so that when a design choice happens to be
free, we can pick the one that does not slam this door.

Recorded 2026-08-05.

---

## What a customer would need

### 1. A personal import configuration

Today ingestion is tuned to one corpus: Word files then Notion exports, with a hand-written
override layer for the letters the parser cannot place
([ingestion.md](../01_building/ingestion.md), [ADR-013](../01_building/decisions.md),
[ADR-015](../01_building/decisions.md)). Another person's Word documents and Notion database
will not look like this one's. Their date lines, their heading levels, their property names.

So the mapping from source file to entry fields has to become data the customer owns, not
code we ship. Something like a per-user profile: which property is the date, which is the
title, what a day boundary looks like, which files to skip.

Writing that profile by hand is not a consumer task. The idea is an assistant that reads a
sample of the customer's files and proposes the mapping, which the customer then confirms
field by field. That could be an LLM step in the app, or an MCP server the customer points
at their own Notion workspace so the tool sees the real schema instead of an export. Either
way the output is a reviewable config file, not a black box: the same shape as the current
`date_overrides.toml`, just generated instead of typed.

The assistant runs on whatever model the customer configured (section 4). Without one, they
map the fields by hand, which is tedious but not blocked.

### 2. Customer-designed books

The render engine is InDesign by hand right now ([ADR-003](../01_building/decisions.md)).
That does not ship to anyone. A customer-facing product needs the web renderer already
parked in [improvements.md](improvements.md) ("Automated layout / digital renderer"), plus a
theming layer on top of it: typography, palette, page furniture, which sections appear and
in what order.

The principle to keep is the one that already holds: design is a render target, never a
source. A customer changing their book design must never be able to change their data.

### 3. Encryption and privacy first

The current model is simple because everything is local: the DB lives on the author's disk,
the cloud copy is encrypted, and Git only ever holds code and label lists
([ADR-004](../01_building/decisions.md)). A journal is the most private thing a person owns,
so a hosted version has to be at least as private, which means end-to-end: keys derived on
the customer's device, the server holding ciphertext it cannot read.

That collides with anything server-side, because full-text search, aggregation for the
cartography and the classifier all want plaintext. The way out is to keep all three on the
customer's side and leave the server as dumb storage, which is what the next section is
about.

### 4. AI classification: the customer brings their own model

We do not host inference and we do not resell tokens. If a customer wants automatic themes,
emotions, people and places, they supply the model. That is the resolution of the encryption
problem above: the product never has to be trusted with plaintext, because it never sees it.

A **settings page** holds the choice. One provider field, one endpoint, one key, one model
name, plus a test button. Two shapes to support:

- a local runtime on their own machine (Ollama is what the author's build already uses, see
  [ADR-016](../01_building/decisions.md)), where nothing leaves the device;
- a hosted API with their own key, where the entry text goes to whoever they picked, and the
  settings page has to say so in plain words before they save.

A **documentation site** covers the part that is genuinely hard for a non-technical person:
installing a local runtime, pulling a model, and pointing the app at it. Written for someone
who is not comfortable sending their journal anywhere, because that is the person most
likely to want this product.

The important framing: **none of this is required.** The app writes, stores and organizes
entries with no model configured at all. Classification is an accelerator on top of manual
tagging, and the same is true of export and the printed book. The customer picks how much
of the machinery they turn on, and a customer who turns none of it on still has a working
private journal.

Two things that stay simple as a result. The label lists are not private, they are shipped
vocabulary, so only entry text and people ever need protecting. And a model the customer
owns can be handed the whole entry, which means no need to invent a reduced representation
that leaks less.

---

## What this changes today

Nothing. Single-user local stays the design ([ADR-006](../01_building/decisions.md)).

Two habits worth keeping anyway, because they cost nothing now:

- Keep corpus-specific knowledge in config files rather than in Python. The override layer
  already works this way.
- Keep the classifier behind a seam that does not care where the model runs.
