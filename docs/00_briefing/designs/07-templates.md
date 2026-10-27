# Templates

A way to start something other than a blank letter. Today the app opens one shape, prose, and
the prompt bank in [04](04-resurfacing.md) only changes what is written in it. Some things the
author keeps by hand are lists with a fixed layout: a page split into *plus* and *moins*, a
dated "en ce moment" card, a fig tree. They are written by filling a form, and they render
from it.

The picker is the one new mechanism. Choosing *Nouvelle lettre*, *Question* or one of the
list templates opens the matching editor. The architecture already promised this ("a
template/editor per type" in [architecture.md](../../01_building/architecture.md)); this brief
is the first time it is designed.

The three templates:

- **Plus & moins.** A title, then two columns: *plus* on one side, *moins* on the other.
  Usually a year or a season ("Plus & moins 2026").
- **En ce moment.** A date, then a fixed list of fields: *reading, playing, watching…* Any
  field can be left empty, and an empty field does not render. It is a snapshot, so a new one
  is a new card, never an edit of the last. A *reading*, *listening* or *watching* line can
  link to the book, song or film it names, and linking it adds that work to the year's top
  list for its category, waiting to be ranked.
- **Le figuier.** A title and a list of things, each drawn inside a fig on an illustrated
  tree. The image is Plath's: every fig a possible life. Each fig has a state: hanging,
  picked, or fallen. The same drawing is offered as a second view of the bucketlist (below),
  where the figs are the goals and the state is the goal's status.

All three are structured content, not prose entries. They are not run through themes,
emotions or names, for the same reason as the bucketlist ([ADR-019](../../01_building/decisions.md)).
The data model is proposed in [improvements.md](../../03_planning/improvements.md) and is not
in the schema yet; the prompt below only needs the shapes.

Send after [01](01-app-prototype.md).

```
Add a template picker to the app and three list templates. All labels and content in French,
except the En ce moment field labels, which stay in English exactly as given.

────────────────────────────────────────
LE CHOIX DU MODÈLE
────────────────────────────────────────

"Écrire" no longer opens straight onto a blank letter. It opens a small chooser:

- Lettre (the default, one click or Enter keeps today's behaviour)
- Question (opens the banque de questions)
- Plus & moins
- En ce moment
- Le figuier

Each option shows a tiny thumbnail of its layout, not an icon. The chooser should feel like
picking a page from a stationery drawer, not like a settings menu. Templates are a fixed list:
do not add others.

Every template has a date with a precision (day, week, month, year), the same date control
as a letter. Lists are browsable by template and appear on the year page in their year.

────────────────────────────────────────
PLUS & MOINS
────────────────────────────────────────

A title at the top ("Plus & moins 2026"), then two columns side by side, headed "Plus" and
"Moins". Each column is a list of short lines, added with Enter, reordered by drag. The
columns are independent: they do not need the same number of lines and the lines do not pair
up across the divide.

Sample lines: Plus: "de marche le matin", "de lettres écrites à la main", "dire non".
Moins: "d'écran au lit", "de café après 15 h", "m'excuser pour rien".

────────────────────────────────────────
EN CE MOMENT
────────────────────────────────────────

A dated card. Under the date, a list of fields in this order, each label followed by a free
text line:

Reading · Playing · Watching · Trying · Cooking · Eating · Drinking · Texting · Pinning ·
Crafting · Loving · Hating · Enjoying · Feeling · Listening · Celebrating · Considering

- All seventeen are shown while editing; any can stay empty, and empty ones do not appear in
  the reading view.
- "Nouveau" starts a new card with today's date, empty. Offer the previous card's answers as
  a quiet ghost text per field that can be accepted with Tab, since some things last for
  weeks.
- A reading view that lines several cards up side by side, so the same field can be read
  across time: what was being read in mars, in juin, in octobre.
- Reading, Listening and Watching lines can be linked to a work: typing offers matching
  books, songs, films and series already in the archive, or creates a new one. A linked line
  shows the work's name as a small chip.
- Linking a work the first time in a year adds it to that year's top list for its category
  (Livres 2026, Chansons 2026, Films 2026), at the bottom in an unranked "à classer" group.
  A quiet confirmation says so: "Ajouté à Livres 2026, à classer". The same book on three
  cards is added once. If the work has no category yet, ask for one right there, with the
  same select-or-add control the tops use. Never preselect a category from the field: a
  Watching line can be a film or a series, and the author decides.

────────────────────────────────────────
LE FIGUIER
────────────────────────────────────────

A title, then a list of short lines. In the reading view each line sits inside a hand-drawn
fig on a fig tree, the title above or under the tree. The tree is one illustration that holds
anywhere from 3 to about 30 figs; figs are placed along the branches, never overlapping, text
inside each fig, small and centred.

Each fig has one of three states, set from the edit list with a date when known:
- Sur l'arbre: hanging on a branch, the default.
- Cueillie: ripe and warmer, the year written small under it.
- Tombée: on the ground under the tree, still legible, greyed. A fallen fig is never deleted.

Editing is a plain list (add, reorder, delete, change state). The tree is only the reading
view.

────────────────────────────────────────
LA BUCKETLIST EN FIGUIER
────────────────────────────────────────

The bucketlist gets a second view, beside its list view: the same goals drawn on the same
fig tree. Nothing about the data changes; this is a way of looking at it.

- Active goals hang on the tree.
- Completed goals are ripe: a warmer fig, the completion year written small under it.
- Retired goals (Retiré) lie on the ground under the tree, still legible, greyed.
- A goal with steps (one per continent) is a cluster of small figs on one stem.
- With 115 goals the tree must stay readable: zoom and pan, and clicking a fig opens the goal.
```

## Notes

- **Illustration.** The fig tree is the second hand-drawn element after the avatars, and it
  is stored with them: in the app's assets beside the avatar parts, never in `life.db`. The
  data holds only the lines and their states; the drawing is how they render.
- **No import.** The lists that already exist in the Drive letters are few, so they are
  retyped in the app, like the bucketlist. There is no ingest pass for them.
- **English field labels.** The En ce moment labels stay in English for now, as the author
  wrote them, against the French-first convention for the rest of the app.
- **Removing a linked line.** Once a work is in a top list it belongs to that list. Deleting
  the En ce moment line that added it does not remove it from the tops; the author does that
  in the top list.
