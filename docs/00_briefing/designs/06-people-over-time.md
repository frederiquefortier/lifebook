# Présences

Who was in the writing, over eight years. Three views that share one idea and differ in
scope: the strip is everyone across the years, the arc is one person across the years, and
the premières fois list is the moment anything entered the archive at all.

The strip is where the avatars stop being a detail of the Personnes screen and become the
thing the app is remembered for. It is also, unchanged, a printable spread.

Two constraints that came out of the design conversation and matter more than they look:

- **No sizing, no threshold.** The strip is not an attendance record. It says who the author
  wrote about that year, and someone unseen for five years can still hold a lasting presence
  in the writing. Sizing faces by mention count would assert a ranking of importance the data
  cannot support, and any cutoff between a passing thought and a real one would be invented.
  Every face the same size, everyone who appears at all appears.
- **Avatars are dated and append-only**, so each year shows the face of that year. That is the
  whole payoff of the append-only decision in `person_avatars`.

Send after [01](01-app-prototype.md).

```
Add three views about the people in the archive. French throughout, desktop only, prototype
only.

────────────────────────────────────────
LA BANDE DES ANNÉES
────────────────────────────────────────

One line per year, stacked, covering the whole archive. Each line holds the avatar of every
person the author wrote about that year, flowing left to right.

- Every face is the same size. Do not scale them by how often someone was mentioned, and do
  not filter anyone out for appearing only once. This view is about who was written about,
  not about who mattered most or who was physically around, and it should say so plainly
  somewhere on the screen.
- Each year shows the person as they looked that year. A person's avatar has a history, so
  their hair changes as you read down the strip.
- Within a line, keep the people who were already there in their existing relative order and
  append the year's new arrivals at the end. The left of each line is continuity, the right is
  what is new. This implies no ranking.
- Hovering or clicking a face lights that person up in every year they appear and dims
  everything else. That is how one person is followed down the strip, including the case that
  matters most: present in 2019, absent for four years, back in 2024.
- People with no avatar drawn yet show as initials in a plain circle. Clicking one opens the
  avatar composer. The strip should be the reason the avatars eventually get drawn, since
  nobody will sit down and draw two hundred of them from a settings screen.
- The row labels switch between calendar years and ages. The age version is the stronger
  artifact: "27 ans" down the side, faces across.

────────────────────────────────────────
L'ARC D'UNE PERSONNE
────────────────────────────────────────

On a person's detail panel, their presence across the whole archive: mentions over time, from
their first to their last, with their relationship categories drawn along it where those are
known.

Build this on mentions alone. Relationship categories are hand-entered and dated, there are
hundreds of people, and most will never be filled in. They decorate the arc where they exist
and the arc must be complete without them.

Offer a second alignment: instead of calendar time, align to the person's own first mention,
so every arc starts at zero. That is the only view in the app that compares relationships to
each other rather than to the calendar, and it shows the shape of a friendship rather than
its dates.

────────────────────────────────────────
PREMIÈRES FOIS
────────────────────────────────────────

A list, read top to bottom, of the first time each name entered the writing: the entry, its
date, and the sentence it appeared in. The first mention of someone now central. The first
mention of a city, in a sentence where the author clearly had not been there yet.

Names only. Last mentions too, as a companion list or a second column.

Two behaviours to build in, because they follow from the data rather than from the design:

- A last mention is only last until the author writes about that person again. Call it
  "dernière mention", never anything that reads as an ending, and let the row change without
  it looking like a bug.
- A first mention can move backwards. As names are settled, the app finds mentions that the
  first automated pass missed, some of them earlier than the one currently shown. The list
  gets more accurate over time and should expect its own rows to shift.
```
