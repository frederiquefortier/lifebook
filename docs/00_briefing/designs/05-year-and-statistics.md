# Années et statistiques

Two screens that look similar and are not, plus the crossings that belong with the numbers.

The distinction that separates them: **statistics generalize to any range, artifacts belong
to one specific year.** Words written and entry counts work for a calendar year, a personal
year, or the whole archive, which is what makes a scope toggle meaningful. A top 10, an
abécédaire, a bingo grid and a word of the year exist only for the year they were made in
and have no all-time version.

So the dashboard owns the numbers and the year page owns the artifacts. The volume preview
is a third thing again, and lives in [01](01-app-prototype.md) with the publication work.

Two notes on the data. `annual_stats_json` on `yearly_reviews` is a cache of counts that are
derivable from the rows, and should be dropped rather than rendered: it is the one place in
the schema where a stored number can disagree with the entries under it. And the year page is
calendar-only on purpose, because `top_lists`, `alphabets` and `bingos` all key on a calendar
year; the personal-year equivalent already exists as the Fête, which is an entry with its own
read view.

Send after [01](01-app-prototype.md).

```
Add a year page, extend the dashboard's statistics, and add a crossings view. French
throughout, desktop only, prototype only.

────────────────────────────────────────
UNE ANNÉE
────────────────────────────────────────

One page per calendar year, navigable year to year, holding everything that belongs to that
year and to no other range:

- Le mot de l'année, given prominence. One word, set large.
- La rétrospective, a piece of prose written about that year.
- Les événements marquants: the named happenings tagged in that year (a trip, a move, a
  milestone), each linking to the entries it groups.
- Les tops: the ranked lists that year had, and only the ones it had. There is no fixed set.
  One year has a top 10 songs; another has a top 5 games with hours played and a top 3 books.
  Each item can carry a detail line (the artist, the author, "1 200 h").
- L'abécédaire, if that year has one: 26 letters, each with a word and a short text.
- Le bingo: a 5x5 grid for that year, cells checked or not.
- The year's emotional climate, and the people who first appeared and last appeared in it.

This page is editorial, not statistical. Do not turn it into a dashboard. It should read like
the opening pages of a chapter, because that is roughly what it will become in print.

Do not add an age toggle here. These artifacts are stored by calendar year and there is
nothing to show on the personal axis, so a toggle would promise a view that cannot be filled.

────────────────────────────────────────
STATISTIQUES (ON THE DASHBOARD)
────────────────────────────────────────

Extend the dashboard with a scope toggle carrying three states: année, âge, tout. Everything
below recomputes over the chosen range, which is the entire point: the same figures across
different spans are comparable, and the two clocks are both genuinely computable here.

- Mots écrits, entrées, longueur moyenne, mois le plus dense, plus long silence.
- Words per month over the range, and entries over time.
- The emotion families, and the 2-D mood map placing emotions by valence and éveil.
- The emotional climate curve, valence scaled by intensity across the range.
- Themes, most-mentioned people, most-mentioned places.

On the "tout" scope these cover septembre 2018 to today. On "âge" the buckets run birthday to
birthday rather than January to January, and the axis is labelled by age.

────────────────────────────────────────
CROISEMENTS
────────────────────────────────────────

A section of the dashboard, not its own screen. A grid crossing the 21 themes against the 9
emotion families. Not the 35 individual emotions: 21 by 35 is wallpaper, 21 by 9 is a grid
someone can read.

The important part, and the thing that makes this worth building at all: DO NOT color the
grid by raw co-occurrence counts. Raw counts are dominated by whatever is common, so Travail
crossed with Joie will look strong simply because both are frequent, and the reader learns
nothing except which labels are common. Color by deviation from what would be expected if the
two were independent: the pairs that occur more, or less, than chance. Show the raw counts on
hover so nothing is hidden behind a derived number.

Label it as co-occurrence and nothing stronger. Themes and emotions are tagged on the whole
entry, not on a span, so a crossing says these two were tagged on the same entry. It does not
say one caused the other, and a long entry may hold both for entirely unrelated reasons.
```
