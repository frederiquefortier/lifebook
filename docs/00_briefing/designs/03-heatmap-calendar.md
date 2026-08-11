# Heatmap calendar

A day grid covering the whole archive, around 2900 squares, as the way to navigate eight
years at once.

The one correction against the obvious version: it is not a writing-volume heatmap. Colored
by contribution count it becomes a productivity chart, which is the wrong thing to say about
a private journal. Colored by emotional climate it reads as weather, and the same grid then
re-drives from any lens: a person, a theme, an event, a sensitivity level.

The hard part is date precision. An entry known only to its month has no single square, and
pinning it to one would be the interface asserting something the data does not know. The
prompt hands that problem over explicitly rather than letting it get solved silently.

Send after [01](01-app-prototype.md).

```
Add a heatmap calendar: a dense grid of every day in the archive, one small square per day,
laid out year by year, covering septembre 2018 to today in a single scrollable view. Around
2900 days. It is the main way of navigating eight years at once.

Crucially, this is not a writing-volume heatmap. What drives the color is chosen by the
user, and the default is emotional climate, so a year reads as weather rather than as
productivity. Offer at least these lenses:

- Climat émotionnel (default): color from the day's emotions, unpleasant to pleasant along a
  diverging scale, with the intensity driving saturation. Days with no entry are empty, and
  empty must look clearly different from neutral.
- Famille d'émotion: pick one family, the grid shows where it appears.
- Personne: pick someone, the grid lights every day they are mentioned. This is the view that
  shows a relationship arriving, running, and fading.
- Thème: pick one of the 21 themes.
- Événement: a trip lights up as a contiguous block.
- Volume d'écriture: word count per day. Offer it, but do not make it the default.
- Sensibilité: where the level 1 to 3 entries sit.

Behavior:
- Hovering a day shows a small card: the date at its precision, the entry's opening line,
  its emotions and people.
- Clicking a day opens that entry.
- A day whose entry has semaine, mois or année precision cannot be one square. Decide how to
  render an imprecise entry honestly, for example as a soft band across the week or month it
  covers rather than as a single confident day. Do not silently pin it to a day.
- The row labels can switch between calendar years and personal years, so the same grid can
  be read birthday to birthday instead of January to December.
- Lenses combine with the archive's existing filters, and the current lens is always named on
  screen with its legend.
```
