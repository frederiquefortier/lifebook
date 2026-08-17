# How this gets built

A note on method, because the way this repo was written is unusual enough to be worth
stating plainly rather than leaving a reader to infer it.

Most of the code here was written with an AI assistant, under a set of rules kept in
[CLAUDE.md](../../CLAUDE.md). This document is about those rules and what they were for. The
interesting part is not that a model was involved, it is which decisions were deliberately
kept away from it and why.

## Why there is so much documentation

`docs/` runs to roughly 6,000 lines against roughly 5,000 lines of code and tests. That ratio
is deliberate, and it is a consequence of the method rather than a habit that got out of hand.

An assistant starts every session with no memory of the last one. Anything not written down
gets re-derived, and re-derivation is silent: the answer comes back fluent and plausible and
contradicts a decision made three weeks ago, with nothing to flag the contradiction. On a
project meant to last decades, that is how a schema ends up with two incompatible halves and
no record of when they diverged. So the documents are not a description of the code written
after the fact. They are the state the work runs on, and they are addressed to the next
session as much as to any reader.

Three places where a document did work code could not:

- [ADR-021](decisions.md) overturns [ADR-020](decisions.md) after a measurement showed the
  NER label was not stable enough to route on. That reversal was only possible because 020
  had recorded what it assumed and why. Without it, the next session re-derives the routing
  from scratch and the two designs sit in the repo together.
- The classifier over-tagged, and the fix was rewriting two theme definitions rather than the
  prompt ([learnings.md](learnings.md)). That fix exists because the vocabulary is an
  editable artifact with a definition per label. Had the list lived inside a prompt string,
  the same problem would have been prompt-fiddling with nothing to compare across runs.
- [bugs.md](../02_fixing/bugs.md) records three ingestion defects that deleted prose without
  raising anything. Each entry ends with what would have caught it, which is what stops a
  later pass from reintroducing the same silent loss.

For a team, documentation is a tax on writing code, paid so other people can read it later.
Here it is closer to source: the ADRs decide the schema, the label definitions decide what
the classifier can say, and CLAUDE.md decides what the assistant is allowed to do. Writing
the decision down before the code is also what forces the decision to be made instead of
defaulted into by whatever got implemented first.

What this does not make them is a manual. These are working documents, kept in the order the
work happened, newest first, with each file's entry template at the bottom. A reader who
wants the system rather than its history should start at the [README](../../README.md) and
[architecture.md](architecture.md), which are the two written outward.

## The rules, and the failure each one prevents

**Design before code.** No schema, ADR, or shared structure gets edited while the design is
still being discussed. Options and trade-offs first, an explicit decision second,
implementation third. Without this an assistant produces something plausible immediately, and
a plausible implementation is the most expensive kind of wrong answer: it looks finished, so
the thinking never happens.

**Every structural decision becomes an ADR.** There are 27, and several revise earlier ones.
The rule is that the record gets written when the decision is made, not when the code lands,
because an ADR written afterwards documents what was built and loses the alternatives that
were rejected. Those are the part a later session needs.

**The assistant never writes to git.** No commits, no staging, no branches. It proposes
message text; the author runs the command. This is not caution for its own sake. `git commit`
takes the whole index, so an assistant staging one file can sweep unrelated work into a
commit that claims to be about something else, and the author's working state is not
auditable from the outside.

**The assistant never reads the corpus.** `src/data/local/` holds the journal, and a hook blocks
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
