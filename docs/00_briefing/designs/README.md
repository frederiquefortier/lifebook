# Design prompts

Prompts written for prompt-to-prototype tools (Figma Make, Lovable). Each file is one
self-contained prompt meant to be pasted whole, plus a short note on what it is for.

These are briefs, not specifications. The schema in
[database.md](../../01_building/database.md) is what the prompts describe, and it wins
wherever the two disagree. A prototype is a way to see the data model wearing an interface,
never a source of truth about it.

| File | What it produces |
|---|---|
| [00-app-map.md](00-app-map.md) | Not a prompt: every screen, how they connect, and what each one does |
| [01-app-prototype.md](01-app-prototype.md) | The whole app: writing, browsing, reviewing, people, places, volumes |
| [02-emotion-wheel.md](02-emotion-wheel.md) | The radial emotion selector, replacing the multiselect |
| [03-heatmap-calendar.md](03-heatmap-calendar.md) | The eight-year day grid, colored by whatever lens is chosen |
| [04-resurfacing.md](04-resurfacing.md) | The même jour reader and the prompt bank: why you open the app on a Tuesday |
| [05-year-and-statistics.md](05-year-and-statistics.md) | The year page, the dashboard's scope toggle, and the theme/emotion crossings |
| [06-people-over-time.md](06-people-over-time.md) | The avatar strip across the years, one person's arc, premières fois |
| [07-templates.md](07-templates.md) | The template picker, plus & moins, en ce moment, le figuier, and the bucketlist as a fig tree |

Send 01 first. The rest are follow-ups against the prototype it produces, since a tool asked
for everything at once flattens the parts that need care.

## Rules that hold across all of them

- **Color names a dimension.** Extraits, personnes and lieux each get one highlighter color
  and the prose is marked with them like a page worked over with markers. Color never means a
  particular person and never means decoration. Emotions own a separate scale; themes stay
  typographic.
- **People own illustration, not hue.** The drawn avatars are the one colorful, hand-made
  thing in the app, with one exception: the fig tree of [07](07-templates.md), whose drawing
  is stored with the avatar parts. Keep the drawn line out of the running text.
- **Every mark can be turned off.** The reading view has a *calques* control, one toggle per
  mark plus "texte seul".
- **Nothing scores the writing.** No streaks, no goals, no badges. An app that refuses to fake
  a date does not get to tell you that you missed three days.

## Still to write

- **Structured artifacts.** Bucketlist (its three shapes of goal) and the 5x5 yearly bingo
  with its links into the bucketlist. The year page in `05` renders the tops, the abécédaire
  and the bingo grid, but the editing side of those artifacts is its own design work.
- **Book design.** Deferred on purpose. Highlights, sensitivity levels and volumes are all
  built so that nothing about print layout is being decided by accident in the meantime.

## Notes from the first runs

- These tools default to English sample content even when told not to. French has to be
  restated in the body of the prompt, not only at the top.
- They also invent taxonomies. Any closed list (the 21 themes, the 35 emotions, the 9
  families, the four entry types) has to be given in full, with an explicit instruction not
  to add to it.
- Desktop-only gets ignored and responsive breakpoints show up anyway. Cheaper to ignore
  them than to fight for it.
