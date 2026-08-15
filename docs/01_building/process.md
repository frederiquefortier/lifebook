# How this gets built

A note on method, because the way this repo was written is unusual enough to be worth
stating plainly rather than leaving a reader to infer it.

Most of the code here was written with an AI assistant, under a set of rules kept in
[CLAUDE.md](../../CLAUDE.md). This document is about those rules and what they were for. The
interesting part is not that a model was involved, it is which decisions were deliberately
kept away from it and why.

## The rules, and the failure each one prevents

**Design before code.** No schema, ADR, or shared structure gets edited while the design is
still being discussed. Options and trade-offs first, an explicit decision second,
implementation third. Without this an assistant produces something plausible immediately, and
a plausible implementation is the most expensive kind of wrong answer: it looks finished, so
the thinking never happens.

**Every structural decision becomes an ADR.** There are 27, and several revise earlier ones.
[ADR-021](decisions.md) overturns [ADR-020](decisions.md) entirely after a measurement
contradicted it. That is the mechanism that keeps a long project coherent across sessions:
the reasoning is written down where the next session will read it, so a decision is not
silently re-litigated three weeks later into something incompatible.

**The assistant never writes to git.** No commits, no staging, no branches. It proposes
message text; the author runs the command. This is not caution for its own sake. `git commit`
takes the whole index, so an assistant staging one file can sweep unrelated work into a
commit that claims to be about something else, and the author's working state is not
auditable from the outside.

**The assistant never reads the corpus.** `data/local/` holds the journal, and a hook blocks
access to it. Entry text pulled into a transcript leaves the machine, which the privacy
principle the whole project rests on forbids. The assistant runs the tooling and reads its
aggregate output: counts, distributions, hold-out reports. It has never read an entry.

**No real name in Git, anywhere.** Docs, tests, code comments, ADRs, demo fixtures: all
pseudonyms. Measurements are real and stay real; the people behind them are not identifiable.

**A stated voice.** Plain prose, no em dashes, no "X, not Y" antithesis, docstrings only
where a signature does not already say it. Left alone, assistant-written documentation
converges on a recognisable register that reads as filler. Naming the register is the only
way to keep it out.

## The same idea, inside the product

The constraint the guardrails express is that the machine proposes and the author decides.
The schema enforces the same thing about its own data, which is not a coincidence: it is the
project's actual subject.

Every dimension a model can write carries a `source` of `model` or `author`, and a review
stamp records when the author last looked rather than marking anything done
([ADR-016](decisions.md), [ADR-026](decisions.md)). Rejecting a suggestion deletes it, so the
tables never hold a machine's negative opinion. A confidence score was considered and
rejected as noise dressed up as a number ([ADR-018](decisions.md)).

The clearest statement of it is the exception. `entry_highlights`, the table holding the
sentences worth printing, has no `source` column at all, because it is the one thing a model
never writes ([ADR-022](decisions.md)).

## What the author supplied that the model could not

This is the part that matters, and it follows structurally from the no-corpus rule rather
than from anyone's opinion about what models are good at.

**Where the label boundaries go.** The theme list is 21 subjects with French definitions.
Deciding that a theme is a subject rather than a mood, that *Direction de vie* means the
shape of a life and not an ordinary decision, that *Amour* the subject is distinct from
*affection* the felt state: that is a judgment about one person's writing, made by the person
who has read all of it.

**Which fixes worked.** The classifier over-tagged. Making it quote the passage behind each
label fixed emotions and made themes worse, and the only way to know was to grade a sample by
hand and count ([the numbers](learnings.md)). The assistant proposed the change; the author
graded the output; the measurement chose the default.

**The corrections.** Several proposals in the design pass were wrong in the same direction,
assuming the author needed protecting from her own archive: withholding sensitive entries
from resurfacing, sizing the avatar strip by mention count so the "important" people were
bigger. Both were rejected by the person whose archive it is. Sensitivity turned out to be a
question about audiences, not about reading, and the strip is about who was written about
rather than who mattered ([ADR-024](decisions.md)). Both features got simpler.

**Everything the writing is about.** The corpus is 1151 entries and 402,811 words the
assistant has never seen. Every claim it has ever made about the content came from an
aggregate the author ran and pasted back.

## What this is not

It is not an argument that the process was frictionless. The rules exist because of specific
failures, one of which is documented in CLAUDE.md with a date and a repo name. It is not a
claim that the assistant designed the system; the ADRs record arguments in both directions
and a fair number that the author won. And it is not a template. It is what a single-author
project with private data and a decades-long horizon needed in order to move fast without
accumulating decisions nobody could later explain.
