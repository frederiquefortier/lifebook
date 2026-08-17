"""Extract every named thing the entries mention with spaCy, writing suggestions to life.db.

Runs fully local: entry text never leaves the machine, and nothing is geocoded here.

All four labels are collected, not just PER and LOC, because the label is not stable enough
to route on. The same person comes back as PER, LOC and MISC across mentions (Éloi: MISC
83 times, PER 6), so keeping only PER threw away most of the mentions of people the archive
already knew, plus everyone who was never labelled PER at all. The label only votes on the
first guess at `kind`, and the author corrects it once per name (ADR-021).

Nothing is dropped. Not a name seen once, not a lowercase one, not a word that is obviously
not a name: the queue is ranked, and junk is dismissed by hand in the app. A dismissed name
keeps its row as a tombstone so it is recognised and never proposed again.

Every written row is source='model', safe to replace on a re-run. Resumable: an entry is
done once entities_classified_at is stamped, even when it found nothing. --force redoes
entries not yet reviewed by hand.

    uv run python -m lifebook.nlp.entities --sample 30      # a spread, dry run
    uv run python -m lifebook.nlp.entities --commit         # full pass, resumable
    uv run python -m lifebook.nlp.entities --force --commit # redo all unreviewed entries
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter, defaultdict

from lifebook.db import connect
from lifebook.nlp.common import fold, stratified_sample

MODEL = "fr_core_news_lg"

# The morphologizer and attribute_ruler stay: their part-of-speech tags are what trim the
# junk off a span. Dropping the parser and lemmatizer keeps the full corpus at ~1.5 minutes.
EXCLUDE = ["parser", "lemmatizer"]

# What each label suggests, and how much it is worth. PER and LOC carry real signal; ORG is
# usually right about being an organisation; MISC means the model had no idea, which is why a
# MISC-only name lands in `unknown` for the author rather than being guessed at. Ranked, so
# one PER outvotes eighty MISC.
KIND_BY_LABEL = {"PER": "person", "LOC": "place", "ORG": "culture", "MISC": "unknown"}
KIND_RANK = ["person", "place", "culture", "unknown"]

_WS = re.compile(r"\s+")
# Leading articles survive into the span often enough to matter ("l'Espagne", "du Québec").
# Lowercase only: a capital there is usually part of the name itself, and stripping it would
# turn the surname D'Amour into Amour and La Ronde into Ronde.
_LEADING_ARTICLE = re.compile(r"^(?:[ld]['’]|(?:le|la|les|du|des|au|aux) )")
# One span often holds two names ("Zed et Ivo", "Alma & son chum"): 131 of them in the corpus.
_CONJUNCTION_WORDS = frozenset({"et", "&", "pis", "and"})
# Function words and verbs are never part of a name. In the corpus 'Ça' is a PRON 231 times.
_FUNCTIONAL_POS = frozenset(
    "ADP DET PRON CCONJ SCONJ AUX VERB ADV PART PUNCT SYM INTJ".split()
)
# ... but these lowercase words are, when they carry a surname.
_PARTICLES = frozenset("de du des van von di da della of bin ibn mac mc".split())
# A role word glued to a name ("papa sophie") is two people, the parent and the person.
# Only when the role comes first: "son chum" and "ma mentore" are one role phrase, not two.
_ROLES = frozenset(
    "papa maman mamy mami mamie papi chum blonde boss coloc mentor mentore prof "
    "tante oncle cousin cousine soeur frere mere pere".split()
)


def load_nlp(model: str):
    import spacy  # imported here so --help works without the 550 MB model loaded

    return spacy.load(model, exclude=EXCLUDE)


def clean(surface: str) -> str:
    """Tidy a raw entity span into the form worth storing as a name.

    Spans routinely arrive with a newline inside them or a possessive article glued to the
    front, and those would otherwise become distinct names.
    """
    text = _WS.sub(" ", surface).strip(" \t\n\r.,;:!?«»\"'()[]")
    return _LEADING_ARTICLE.sub("", text).strip()


def _text_of(tokens) -> str:
    span = tokens[0].doc[tokens[0].i : tokens[-1].i + 1]
    return clean(span.text)


def trim(tokens: list):
    """The name inside a span, dropping the words that came along with it.

    Two signals, both needed. Part of speech catches the function words ('Rémi à la',
    'Milo qui flip-flopait'), and case catches the rest: a lowercase word beside a
    capitalised one is not part of a French name, which is the only thing that fixes
    'texté Zed', since 'texté' tags as a NOUN in context.

    Cuts at the junk rather than only at the ends, because it turns up in the middle too, and
    keeps the longest surviving run. Never empties a span: a name that is entirely lowercase
    stays whole ('mamy' is all we have of her), and pure junk survives to be dismissed by hand
    rather than disappearing on its own.
    """
    words = _words(tokens)
    runs: list[list] = [[]]
    for word in words:
        if _is_padding(word, words):
            runs.append([])
        else:
            runs[-1].extend(word)
    best = max(runs, key=len)
    return best or list(tokens)


def _words(tokens) -> list[list]:
    # Group tokens the way whitespace does, so a hyphenated name stays one unit. spaCy splits
    # 'Anna-Lou' into three tokens and tags 'Lou' as a PRON, which would otherwise cut the
    # name in half and file her as 'Anna-'.
    words: list[list] = []
    for token in tokens:
        if words and words[-1][-1].whitespace_ == "":
            words[-1].append(token)
        else:
            words.append([token])
    return words


def _is_padding(word, words) -> bool:
    if all(token.pos_ in _FUNCTIONAL_POS for token in word):
        return True
    text = "".join(token.text for token in word)
    if text[:1].islower() and text.lower() not in _PARTICLES:
        # only when something capitalised survives; an all-lowercase name keeps its words
        return any(w is not word and "".join(t.text for t in w)[:1].isupper() for w in words)
    return False


def pieces(ent) -> list[list]:
    """One entity span into the names it actually holds, as token runs.

    Splits on conjunctions ('Zed et Ivo') and on a leading role word ('papa sophie' is the
    parent and the person). 'son chum' keeps its possessive and stays one role phrase.
    """
    groups: list[list] = [[]]
    for token in ent:
        if token.text.lower() in _CONJUNCTION_WORDS:
            groups.append([])
        else:
            groups[-1].append(token)
    out: list[list] = []
    for group in groups:
        if not group:
            continue
        if len(group) > 1 and fold(group[0].text) in _ROLES:
            out.append([group[0]])
            out.append(group[1:])
        else:
            out.append(group)
    return out


def best_spelling(counts: Counter) -> str:
    # Most frequent wins. Ties break towards a capitalised form, then alphabetically, so the
    # result does not depend on which entry happened to come first.
    return min(counts.items(), key=lambda kv: (-kv[1], not kv[0][:1].isupper(), kv[0]))[0]


def best_kind(labels: Counter) -> str:
    """The kind a name's labels point at, best signal first rather than by majority.

    Majority would file Éloi under culture: he is MISC 83 times and PER 6. A single PER is
    worth more than any amount of MISC, which means "no idea".
    """
    kinds = {KIND_BY_LABEL[label] for label in labels}
    for kind in KIND_RANK:
        if kind in kinds:
            return kind
    return "unknown"


def build_resolver(con) -> dict[str, tuple[int, str]]:
    """Folded spelling to (name_id, status), from display names plus every alias.

    Dismissed names are in here on purpose: the pass has to recognise junk to skip it, which
    is the whole point of keeping the row after the author deletes it.

    A spelling can belong to more than one row once the author has split two people who share
    a first name. Nothing in the text tells the machine which Rémi an entry means, so it
    takes the one with the most mentions: a deterministic guess, reported by
    `lifebook.db.curate conflicts` rather than made quietly.
    """
    resolver: dict[str, tuple[int, str]] = {}
    rows = con.execute(
        "SELECT spelling, id, status, (SELECT count(*) FROM entry_names WHERE name_id = n.id) AS k "
        "FROM (SELECT id, display_name AS spelling, status FROM names "
        "      UNION ALL "
        "      SELECT n2.id, a.alias, n2.status FROM name_aliases a "
        "        JOIN names n2 ON n2.id = a.name_id) AS n "
        "ORDER BY k DESC, id ASC"
    )
    for row in rows:
        resolver.setdefault(fold(row["spelling"]), (row["id"], row["status"]))
    return resolver


def select_entries(con, entry_id: int | None, sample: int | None, force: bool) -> list[dict]:
    """The entries this run will process, honouring resume/force and any sampling."""
    if entry_id is not None:
        where: str = "e.id = ?"
        params: tuple = (entry_id,)
    elif force:
        where, params = "e.names_reviewed_at IS NULL", ()
    else:
        where, params = "e.entities_classified_at IS NULL", ()
    rows = con.execute(
        "SELECT e.id, e.date, e.content, t.slug AS type, length(e.content) AS length, "
        "       e.names_reviewed_at "
        "FROM entries e JOIN entry_types t ON t.id = e.entry_type_id "
        f"WHERE {where} ORDER BY e.date, e.id",
        params,
    ).fetchall()
    entries = [dict(r) for r in rows]
    if sample is not None:
        entries = stratified_sample(entries, sample)
    return entries


def extract(doc) -> dict[str, tuple[str, str]]:
    """The names in one entry: folded key -> (spelling, label), first spelling winning.

    Deduplicated within the entry, so a name written five times is one row and one link.
    """
    found: dict[str, tuple[str, str]] = {}
    for ent in doc.ents:
        if ent.label_ not in KIND_BY_LABEL:
            continue
        for group in pieces(ent):
            text = _text_of(trim(group))
            if len(text) < 2:
                continue
            found.setdefault(fold(text), (text, ent.label_))
    return found


def resolve(con, resolver: dict[str, tuple[int, str]], surface: str, commit: bool) -> int | None:
    """The id for this spelling, creating the row on first sight.

    None when the name has been dismissed (the author deleted it and it must not come back),
    and None on a dry run, which writes nothing.
    """
    key = fold(surface)
    if key in resolver:
        row_id, status = resolver[key]
        return None if status == "dismissed" else row_id
    if not commit:
        resolver[key] = (-1, "active")  # placeholder: counts as new without writing
        return None
    cur = con.execute("INSERT INTO names (display_name) VALUES (?)", (surface,))
    resolver[key] = (cur.lastrowid, "active")
    return cur.lastrowid


def record_aliases(con, resolver, seen: dict[str, Counter]) -> int:
    """Store every spelling seen for a name, so a rename never orphans a mention.

    Including the one currently shown. Rename a person in the app and the old spellings still
    resolve to them; without this they would come back as a new row on the next pass.
    """
    added = 0
    for key, counts in seen.items():
        row_id, _status = resolver.get(key, (0, ""))
        if row_id <= 0:
            continue
        for spelling in counts:
            cur = con.execute(
                "INSERT OR IGNORE INTO name_aliases (name_id, alias) VALUES (?, ?)",
                (row_id, spelling),
            )
            added += max(cur.rowcount, 0)
    return added


def apply_guesses(
    con, resolver, spellings: dict[str, Counter], labels: dict[str, Counter]
) -> tuple[int, int]:
    """Set each row's display name and kind from everything the corpus said.

    Only rows still guessed by the model are touched. Once the author has named or typed a
    row, that is theirs and no later pass may vote it away. Return (renamed, retyped).
    """
    renamed = retyped = 0
    for key, counts in spellings.items():
        row_id, status = resolver.get(key, (0, ""))
        if row_id <= 0 or status == "dismissed":
            continue
        row = con.execute(
            "SELECT display_name, name_source, kind, kind_source FROM names WHERE id = ?", (row_id,)
        ).fetchone()
        if row["name_source"] == "model":
            best = best_spelling(counts)
            if best != row["display_name"]:
                con.execute("UPDATE names SET display_name = ? WHERE id = ?", (best, row_id))
                renamed += 1
        if row["kind_source"] == "model":
            kind = best_kind(labels[key])
            if kind != row["kind"]:
                con.execute("UPDATE names SET kind = ? WHERE id = ?", (kind, row_id))
                retyped += 1
    return renamed, retyped


def write_entry_names(con, entry: dict, name_ids: list[int]) -> None:
    """Replace this entry's model links and stamp it classified, in one transaction."""
    if entry["names_reviewed_at"] is None:
        con.execute(
            "DELETE FROM entry_names WHERE entry_id = ? AND source = 'model'", (entry["id"],)
        )
        con.executemany(
            "INSERT OR IGNORE INTO entry_names (entry_id, name_id, source) VALUES (?, ?, 'model')",
            [(entry["id"], nid) for nid in name_ids],
        )
    con.execute(
        "UPDATE entries SET entities_classified_at = CURRENT_TIMESTAMP WHERE id = ?", (entry["id"],)
    )


def run(entries: list[dict], commit: bool, model: str, log, db=None) -> None:
    nlp = load_nlp(model)
    con = connect(db) if db is not None else connect()
    try:
        resolver = build_resolver(con)
        known = len(resolver)
        spellings: dict[str, Counter] = defaultdict(Counter)
        labels: dict[str, Counter] = defaultdict(Counter)
        mentions: Counter = Counter()
        empty = skipped = 0

        texts = [e["content"] for e in entries]
        piped = zip(entries, nlp.pipe(texts, batch_size=8), strict=True)
        for i, (entry, doc) in enumerate(piped, 1):
            found = extract(doc)
            if not found:
                empty += 1
            name_ids = []
            shown = []
            for key, (spelling, label) in found.items():
                spellings[key][spelling] += 1
                labels[key][label] += 1
                mentions[key] += 1
                nid = resolve(con, resolver, spelling, commit)
                if nid is None and resolver.get(key, (0, ""))[1] == "dismissed":
                    skipped += 1
                    continue
                if nid:
                    name_ids.append(nid)
                shown.append(spelling)

            log(
                f"[{entry['date']}] #{entry['id']} ({entry['type']}, {entry['length']} car.)\n"
                f"  noms : {', '.join(shown) or '(aucun)'}"
            )
            if commit:
                write_entry_names(con, entry, name_ids)
                con.commit()
            if i % 100 == 0:
                log(f"  ... {i}/{len(entries)}")

        aliased = renamed = retyped = 0
        if commit:
            aliased = record_aliases(con, resolver, spellings)
            renamed, retyped = apply_guesses(con, resolver, spellings, labels)
            con.commit()
            by_kind = dict(
                con.execute(
                    "SELECT kind, count(*) FROM names WHERE status = 'active' GROUP BY kind"
                ).fetchall()
            )
        else:
            by_kind = {}
    finally:
        con.close()

    log("")
    log(f"Terminé : {len(entries)} entrée(s) traitée(s).")
    log(f"  sans aucun nom      : {empty}")
    log(f"  noms distincts      : {len(spellings)} ({len(resolver) - known} nouveau(x))")
    log(f"  vus une seule fois  : {sum(1 for v in mentions.values() if v == 1)}")
    if skipped:
        log(f"  écartés (rejetés)   : {skipped} mention(s) de noms supprimés dans l'app")
    if commit:
        log(f"  alias enregistrés   : {aliased}")
        log(f"  renommés / retypés  : {renamed} / {retyped}")
        log("  par type            : "
            + ", ".join(f"{k} {n}" for k, n in sorted(by_kind.items(), key=lambda kv: -kv[1])))
    else:
        log("(dry run ; ajoute --commit pour écrire dans life.db)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract named things into life.db.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--entry-id", type=int, help="process a single entry by id")
    group.add_argument("--sample", type=int, help="a deterministic spread of N entries, for tuning")
    parser.add_argument(
        "--force",
        action="store_true",
        help="redo every entry not yet reviewed by hand (default: only unprocessed)",
    )
    parser.add_argument("--commit", action="store_true", help="write to life.db (default: dry run)")
    parser.add_argument("--model", default=MODEL, help=f"spaCy model (default {MODEL})")
    args = parser.parse_args(argv)

    con = connect()
    try:
        entries = select_entries(con, args.entry_id, args.sample, args.force)
    finally:
        con.close()

    print(f"Modèle : {args.model}")
    print(f"{len(entries)} entrée(s) à traiter"
          + (" [dry run]" if not args.commit else " [écriture]") + ".\n")
    if not entries:
        print("Rien à faire.")
        return 0

    run(entries, args.commit, args.model, print)
    return 0


if __name__ == "__main__":
    sys.exit(main())
