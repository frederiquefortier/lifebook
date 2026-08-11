# Resurfacing

The answer to "why open the app on a Tuesday". Everything in [01](01-app-prototype.md) is
capture, review or publish, which makes the archive a thing you feed and occasionally audit.
Nothing brings you back to it.

Two screens fix that, and they share a mechanism. The *même jour* reader is the five-year
journal: one day, stacked across every year of the archive. The prompt bank is a question
waiting for you on the days you have nothing to say.

Both were already in the model and unused. `entry_types` has held a `prompt` type (a question
in `title`, its answer in `content`) since the type list was seeded, and personal time has
been computable from `config.author_birthdate` since the config table existed. Neither had an
interface.

The prompt bank itself is a seed CSV in Git, the pattern of [ADR-005](../../01_building/decisions.md):
no personal content, editable in a text editor, versioned with the repo. It needs no state of
its own, because an answered question is already a `prompt` entry carrying that question in
its title.

Send after [01](01-app-prototype.md).

```
Add two screens to the app. Both are about coming back to the archive rather than adding to
it. All labels and content in French.

────────────────────────────────────────
MÊME JOUR
────────────────────────────────────────

A five-year-journal reader: one calendar day, stacked across every year the archive covers.
Today is 11 août, so the screen shows 11 août 2018, 2019, 2020 and so on, each year an entry
or an absence, all on one page, newest at the top.

- A year with no entry stays visible as an empty row. Not writing that day is information,
  and collapsing the gaps would make eight thin years look like eight full ones.
- Each row shows the date at its own precision, the author's age that day, and the entry's
  opening lines. Clicking opens it.
- An entry known only to its month or its year has no day to sit on. Those cannot be pinned
  to a square in the stack: put what is certain in the day column, and hold the imprecise
  ones in a quieter band underneath, "ce mois-là". Never place an entry on a day the data
  does not know.
- Arrows move to the previous and next day, and there is a way to jump to any date.

Then the second clock, which is what a paper five-year journal cannot do. A toggle switches
the stack from "the same date" to "the same age": the same position in your personal year,
across different calendar years. "Tu avais 26 ans et 4 mois." Same screen, same rows,
different axis.

Somewhere quiet on the home screen, a single resurfaced entry for today, drawn from either
clock, with a way into the full stack.

────────────────────────────────────────
BANQUE DE QUESTIONS
────────────────────────────────────────

A list of writing prompts the author has collected, for the days the blank page wins.
Answering one creates an entry of type Prompt: the question becomes its title, the answer
its body.

- Unanswered questions come first. An answered question stays in the bank, showing when it
  was answered.
- A question can be answered more than once, and that is the point: the same question at 28
  and at 34 is two different entries. Show how many times each has been answered.
- When answering a question that has been answered before, do not show the old answer until
  the new one is written. Then offer it, side by side.
- Sample questions, in French, of the kind someone would keep by hand: "De quoi as-tu peur en
  ce moment ?", "Qu'est-ce qui t'a fait rire cette semaine ?", "Qu'est-ce que tu dirais à la
  personne que tu étais il y a dix ans ?"
- A way to add a question, and a shuffle for when none of them appeal.

Both screens are quiet. No streaks, no goals, no scoring, no notification badges, nothing
that congratulates or reproaches the author for how often they write.
```
