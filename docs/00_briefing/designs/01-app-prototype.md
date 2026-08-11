# App prototype

The whole app in one prompt, written from the data model rather than from a screen list.
The screens exist because the data needs them. Two properties of the model drive most of
the interface and are stated before anything else: every date carries a precision, and every
machine-written fact carries provenance.

Send this first. The other prompts in this folder are follow-ups against the result.

Corpus figures are the state of the ingestion as of août 2026. Refresh them before reusing
the prompt; a tool given "five entries" designs for five entries. The 2866 names in
particular are a raw working set, not a count of people: triage will take a large bite out of
it through merges, dismissals and retypings.

Decisions this prompt encodes, with the reasoning in the ADRs: highlights and their drift
([ADR-022](../../01_building/decisions.md)), the dictionary pass (ADR-023), sensitivity as an
audience filter (ADR-024), group expansion (ADR-025), the two review screens and what a
review stamp means (ADR-026), culture sharing the yearly-tops vocabulary (ADR-027).

```
Design a desktop application called Lifebook.

It is a local, single-user tool for one person's autobiographical archive: about 1150
journal entries in French, 400 000 words, spanning septembre 2018 to juin 2026, kept in a
single SQLite file on their own computer. The app writes and reviews that archive; a
printed book is generated from it later.

This is a UX/UI prototype only. No backend, no auth, no database, no AI, no APIs. All
content and all UI labels in French. Desktop only, wide screen, no responsive layout. There
are no accounts, no login, no cloud, no sharing, no collaboration. Do not design onboarding.

Populate every screen with realistic French sample data at real scale. Tables should look
like they hold a thousand rows, not five.

────────────────────────────────────────
THE TWO IDEAS THAT SHAPE EVERY SCREEN
────────────────────────────────────────

1. EVERY DATE CARRIES A PRECISION.
   A date is stored with a precision of jour, semaine, mois or année, and is rendered at
   that precision and never beyond it: "jeudi 1 décembre 2022", or "semaine du 3 avril
   2021", or "décembre 2022", or "2022". A date whose day is unknown must never display a
   day. Some entries have no date at all, which shows as nothing, never as a placeholder.
   A few entries span a range and carry an end date ("1 au 23 novembre 2022").
   Every date input in every form has a precision selector beside it. This is permanent,
   not a temporary gap to be cleaned up.

2. THE MACHINE PROPOSES, THE AUTHOR DECIDES.
   Software reads each entry and suggests people, places, themes and emotions. Every one of
   those facts is stamped either "proposé" (by the machine) or "confirmé" (by the author),
   and the two must always be visually distinguishable, everywhere they appear: in the
   editor, on a read view, in a chart legend, in a count. A suggestion is never silently
   promoted to fact. Accepting keeps it; rejecting deletes it. There is no third state.
   Design a clear, quiet visual language for this: proposed things look provisional,
   confirmed things look settled. It should be visible at a glance how much of any screen
   is still unreviewed.

────────────────────────────────────────
WHAT THE DATA HOLDS
────────────────────────────────────────

ENTRY. The atomic unit: one entry, one date. It has a date + precision (+ optional end
date), a type, an optional title (most have none; long letters use it), and a body of light
prose (only gras, italique, and lists; no headings, no images, no fonts). Four types:
Lettre (the ordinary dated entry), Fête (a year-in-review written by age, usually année
precision), Fun fact (often semaine precision), Prompt (a question and its answer).

NAMES. One list of every named thing the writing mentions, each typed as personne, lieu,
culture (books, films, brands, restaurants, artists), groupe, or indéterminé. Indéterminé is
an honest, common state, not an error. Retyping a name from one kind to another is a single
action and must be fast, because that is the main work. A name has aliases, several
spellings resolving to one row (Maman / Danielle / Mom). Names are merged, split, renamed and
dismissed. A dismissed name is kept as a tombstone, never erased, so it stops being
proposed. There are currently 2866 of these awaiting triage: 724 personnes, 625 lieux, 231
culture, 1286 indéterminés. Design for that volume.
A personne additionally holds relationship categories that change over time, each with its
own start and end date, and several can overlap: Sandrine is école from 2015, amie from 2017,
collègue from 2023, all at once. A lieu holds coordinates, when it has any. A groupe is a
named set of people ("le trio", "la squad D&D"); tagging the group tags each of its members
on the entry individually, and any one of them can then be removed, because the trio met and
one of them was not there.

THEMES. A closed, fixed vocabulary of subjects, applied at entry level. The complete list:
Identité, Sens, Spiritualité, Famille, Parentalité, Amour, Sexualité, Amitié, Société,
Travail, Direction de vie, Apprentissage, Créativité, Loisirs, Santé, Corps, Habitudes,
Finances, Voyage, Chez-soi, Deuil. Use these exact labels and invent none.

EMOTIONS. A closed list of 35 felt states, each with an intensity from 0 to 1, and each
belonging to one of nine families: Joie, Tendresse, Sérénité, Tristesse, Colère, Peur,
Dégoût, Honte, Surprise. Examples of individual emotions: Gratitude, Nostalgie, Anxiété,
Fierté, Solitude, Soulagement, Émerveillement, Impuissance, Espoir, Agacement.
Each emotion also has a position on two axes, valence (déplaisant to plaisant) and
éveil (calme to activé).

EVENTS. Author-created named happenings that group entries across time: "Suisse 2024",
"Espagne 2016". Distinct from a theme, which is an abstract recurring subject.

EXTRAITS. A marked span of the author's own prose, a sentence or a paragraph, meaning "this
one is worth keeping". Not everything gets printed, and this is how the printed book is
chosen. An extrait has no category and no note, it is just the marked text. It is the only
thing in the app the machine never proposes: everything else arrives as a suggestion, this
arrives only from the author. Highlights can overlap each other and can span paragraphs.

SENSIBILITÉ. An entry carries a level from 0 to 3 and any number of categories (sexualité,
substances, violence, deuil, santé mentale, and so on). This is not protection between the
author and their own writing. It answers one question: what can go into a book that someone
else will hold. The categories decide what is included in a volume; the level decides how the
book presents what is included, from nothing at all to a full warning page.
So: no masking anywhere by default, and nothing hidden from the author. There is one toggle,
"mode privé", off by default, for when another person can see the screen. While it is on,
anything above level 0 blurs behind a crossed-eye affordance with its categories showing, so
you can tell what it is before revealing it.

────────────────────────────────────────
SCREENS
────────────────────────────────────────

Permanent left sidebar. A small "Local" marker at the bottom that quietly states the data
lives on this machine.

TABLEAU DE BORD. Both clocks side by side: today's calendar date, and the author's personal
time (age and personal year, computed from a birthdate). Then the numbers, under a scope
toggle with three states: année, âge, tout. The same figures recomputed over a different
range, which is what makes them comparable. Words written, entries, average length, densest
month, longest silence. A year-by-year overview showing where the writing is dense and where
it is thin. The count of things waiting to be reviewed, prominent enough to pull the user in.
Quick actions: écrire, importer.

ÉCRITURE. A calm, document-like writing surface, and nothing else. The header carries the
entry number as a display value, the optional title field, the date field with its precision
control, and the type: things you know before you write. Tagging is NOT on this screen,
because nobody knows an entry's themes before writing it and a taxonomy above a blank page is
the opposite of help.
There is a quiet tab on the right edge that opens a tagging drawer, closed by default, for
the rare moment something must be noted while writing. The drawer, not a modal: tagging is a
judgment about the prose, so the prose must stay on screen.
Prose autosaves continuously. Tag decisions are not continuous, they are discrete decisions
with provenance, so each one persists the instant it is made. No save button anywhere.

LECTURE. A reading screen, distinct from writing, and where tagging actually lives. The
tagging drawer is open by default here, holding themes, emotions with their intensity,
people, places and events, each marked proposé or confirmé. After the classifier has run, the
drawer's tab carries a small mark meaning there is something new to look at: that is the
"détection auto" affordance, arriving when there is text to read rather than sitting as a
button over an empty page.

The prose itself carries three marks, and they work like three highlighters on a page:
- extraits, a full-height pale wash across the marked span;
- personnes, a shorter stroke riding the baseline, in its own color;
- lieux, the same stroke in a third color.
Marks overlap constantly, since a name usually sits inside a marked sentence. Let them
overlap the way real markers do: the wash underneath, the stroke over it, both still
readable. Do not make either mark yield.

A "calques" control turns each of the three on and off independently, plus a "texte seul"
that clears all of them. Selecting text in this view is how a new extrait is made.

Themes and emotions are never inline marks, because they classify the whole entry rather
than a span of text.

ENTRÉES. The full archive. Search, filters (année, mois, type, thème, émotion, personne,
lieu, événement, révisé ou non), sort. A dense table by default, and one warmer alternate
view. It must stay readable with long French labels.

- LA RELECTURE. A subpage of Entrées, not a top-level destination. It works by ENTRY: the
  prose with its marks, the proposed themes and emotions beside it, the mentions found in it.
  Confirm, reject, next. Its own denominator, "0 / 1151 entrées relues", never blended with
  the lexique's.
  An entry is never simply "done". A review stamp records when the author last looked, so an
  entry can honestly read "relue le 3 mars, 2 nouvelles suggestions" after a better pass has
  run, or "modifiée depuis la relecture" after its prose was edited.
  Settling the names first is the recommended order and the app should say so, but it is not
  a gate.
  A small companion list holds citations détachées: an extrait whose sentence was edited until
  the app could no longer find it in the entry. The text is intact, only its position is lost.

Each domain owns its own review flow one level down, and there is no "Révision" destination in
the sidebar. La relecture belongs to Entrées, révision des noms belongs to the lexique. Both
are large today and both recede: they are work to be finished, not places to live.

LE LEXIQUE. ONE section with three views, not three screens: personnes, culture, lieux. They
are one table filtered by kind, they share every action, and the operation that matters most
is retyping a name from one kind to another. As three separate screens that means an item
vanishing from where you are looking and reappearing where you are not. As three views it is
a card moving between tabs, which is legible and undoable.
Actions common to all three: rename, merge duplicates, split a shared first name into two,
add an alias, dismiss.
The three views do not share a layout, and should not be forced to:

- VUE PERSONNES. A list with a detail panel: aliases, relationship categories with their dates
  on a small timeline, nombre d'entrées, première et dernière mention, and that person's arc
  of mentions across the archive. Groups live here as named sets of people, defined by hand;
  tagging a group tags each member individually.
  Each person can have a drawn avatar composed from parts (face shape, hair, eyes, colors),
  not a photo. A person keeps every look they ever had, dated, so an old book keeps the old
  face. Design the composer and the history.

- VUE CULTURE. The books, films, games, brands, restaurants and artists the writing names,
  each with an optional category drawn from the same list the yearly top-10s use, so "what I
  ranked" and "what I actually wrote about" can be compared.

- VUE LIEUX. A map, with a time scrubber across the whole span so places appear and fade as
  you move through it. Events have dates and group entries, so a trip draws as a path.
  Some places will never have coordinates. "Chez Camille", "le chalet", "l'appartement de la rue
  des Peupliers" are real places in the writing and are not points. So the map needs a
  companion list beside it: places with a point, and places without, both visible. A place
  with no coordinates is not unfinished, exactly like a date with no day. Geocoding is an
  action the author takes one place at a time when they feel like it, never a queue that nags.

- RÉVISION DES NOMS. A subpage of the lexique, not a top-level destination, and the one that
  eats thousands of items. It works by NAME: deciding "Éloi is a person" is one decision
  covering 83 mentions across 49 entries. For each name: the form, how many times it appears,
  a few sample sentences so the author can tell which Rémi this is, and the decision
  (personne, lieu, culture, groupe, indéterminé, écarter). Merge, split, add an alias.
  Keyboard-only, commonest first, and it should feel like dealing cards.
  Two things worth showing: what a decision recovered ("retrouvé 41 fois de plus", because
  settling a name lets the app find every mention of it across eight years), and an honest
  denominator, "412 / 2866 noms typés".
  It sits one level down on purpose. With 2866 items it feels like the centre of the app, but
  it is a job that ends: in a year it is nearly empty while the three views above stay
  permanent. Do not design it as the section's home screen.

VOLUMES. A volume is a chosen date range published as one printed book. Pick a start and end
date, name it, and preview what it would contain: entry count, word count, span, people
appearing, and every extrait marked inside the range, browsable on its own as the raw
material for pull quotes.
Sensitivity is scoped here, by CATEGORY rather than by level: this volume excludes these
subjects, and here is exactly what dropped out as a result, counted and listed so nothing
disappears silently. The same date range can produce two volumes for two audiences.
Selection and preview only: how a quote is placed on a page is book design and is
deliberately not decided here.

RÉGLAGES. Build the Données section out properly: where the file lives on disk, export,
backups, the birthdate that personal time is computed from, and the mode privé toggle. It
carries the ownership promise.

────────────────────────────────────────
DIRECTION
────────────────────────────────────────

Calm, elegant, literary. Generous whitespace, premium typography, a quiet paper-like base.
Nothing that reads as an enterprise dashboard, nothing that treats a decade of private
writing as content.

The base is quiet so that the marks can be loud. Color in this app means one of the
dimensions, never decoration and never a person's identity: extraits, personnes and lieux
each get their own highlighter color, muted enough that a page naming eight people still
reads as a well-marked page rather than a neon one. Yellow for extraits reads instantly as
"I marked this"; the other two follow from wherever the palette lands. Emotions own a
separate scale, from unpleasant to pleasant, which must not collide with those three.
Themes stay typographic, no color at all.

The one hand-drawn, colorful thing in the app is the avatars: people own illustration rather
than hue. Keep that drawn line out of the running text, where it would be noise, and let it
appear where it is unexpected.

Include command-palette search, keyboard shortcut hints, empty states, hover states,
skeletons. No streaks, no goals, no badges, nothing that scores how often the author writes.

Generate a complete clickable prototype with every screen connected.
```
