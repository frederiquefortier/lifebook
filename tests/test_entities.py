"""Tests for the NER pass.

The spaCy model is never loaded here: these cover the parts that decide what ends up in
life.db, which are span cleaning and splitting, the kind guess, the alias resolver, and the
dismissal that has to survive a re-run. Entity quality is judged by reading a --sample dry
run, not by asserting on it.
"""

from __future__ import annotations

from collections import Counter

import pytest

from lifebook.db import SCHEMA_PATH, connect
from lifebook.nlp.entities import (
    apply_guesses,
    best_kind,
    best_spelling,
    build_resolver,
    clean,
    extract,
    record_aliases,
    resolve,
    write_entry_names,
)


class _Tok:
    """Enough of a spaCy token for extract(): text, coarse POS, and a way back to the doc."""

    def __init__(self, text, i, doc):
        self.text, self.i, self.doc = text, i, doc
        # capitalised words read as proper nouns, lowercase ones as common nouns. The POS
        # cases that actually matter (PRON, ADV, VERB) are covered against the real model.
        self.pos_ = "PROPN" if text[:1].isupper() else "NOUN"


class _Span:
    def __init__(self, tokens, label=None):
        self._tokens, self.label_ = tokens, label
        self.text = " ".join(t.text for t in tokens)

    def __iter__(self):
        return iter(self._tokens)


class _Doc:
    """A doc whose entities are whitespace-split spans, for the parts of extract() that are
    about labels and deduplication rather than part of speech."""

    def __init__(self, ents):
        self._tokens, self.ents = [], []
        for text, label in ents:
            start = len(self._tokens)
            for word in text.split():
                self._tokens.append(_Tok(word, len(self._tokens), self))
            self.ents.append(_Span(self._tokens[start:], label))

    def __getitem__(self, sl):
        return _Span(self._tokens[sl])


def _db(path):
    con = connect(path)
    con.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    con.execute("INSERT INTO entry_types (slug, name) VALUES ('journal', 'Lettre')")
    con.execute(
        "INSERT INTO entries (date, entry_type_id, content) VALUES ('2021-06-01', 1, 'x')"
    )
    con.commit()
    return con


# ── surface forms ────────────────────────────────────────────────────────────

@pytest.mark.parametrize(
    "raw, expected",
    [
        ("l'Espagne", "Espagne"),
        ("du Québec", "Québec"),
        ("Maman,", "Maman"),
        ("Camille\n  Tremblay", "Camille Tremblay"),  # spans run across line breaks
        ("La Ronde", "La Ronde"),                 # capitalised article is part of the name
        ("D'Amour", "D'Amour"),                   # ... and so is an elided one
        ("Camille-Ève", "Camille-Ève"),
    ],
)
def test_clean(raw, expected):
    assert clean(raw) == expected




def test_extract_dedupes_within_an_entry_keeping_first_spelling():
    doc = _Doc([("Aurèle", "PER"), ("aurele", "PER"), ("AURÈLE", "PER")])
    assert [s for s, _ in extract(doc).values()] == ["Aurèle"]


def test_extract_keeps_every_label():
    # ORG and MISC are collected now: the label is a hint, not a filter (ADR-021).
    doc = _Doc([("Val", "PER"), ("Montréal", "LOC"), ("Nintendo", "ORG"), ("Éloi", "MISC")])
    assert {s for s, _ in extract(doc).values()} == {"Val", "Montréal", "Nintendo", "Éloi"}


def test_extract_keeps_lowercase_spans():
    """Most lowercase spans are misfires, but the writing is informal and some names are never
    capitalised at all. Filtering on case erased a grandmother ('mamy', twice in the corpus,
    never with a capital), so junk is kept and dismissed by hand instead."""
    doc = _Doc([("mamy", "PER"), ("Nils", "PER")])
    assert {s for s, _ in extract(doc).values()} == {"mamy", "Nils"}


# ── the kind guess ───────────────────────────────────────────────────────────

def test_one_per_outvotes_any_amount_of_misc():
    # Éloi's real numbers. A majority vote would file him under culture.
    assert best_kind(Counter({"MISC": 83, "PER": 6})) == "person"


@pytest.mark.parametrize(
    "labels, kind",
    [
        ({"PER": 1}, "person"),
        ({"LOC": 49, "MISC": 9}, "place"),   # Loubie: wrong, and one click to fix
        ({"ORG": 3, "MISC": 2}, "culture"),
        ({"MISC": 13}, "unknown"),           # MISC alone means the model had no idea
    ],
)
def test_best_kind(labels, kind):
    assert best_kind(Counter(labels)) == kind


def test_best_spelling_prefers_frequency_then_capitals():
    assert best_spelling(Counter({"val": 6, "Val": 197})) == "Val"
    assert best_spelling(Counter({"val": 5, "Val": 5})) == "Val"  # tie goes to the capital
    assert best_spelling(Counter({"mamy": 2})) == "mamy"          # no capital to prefer


# ── resolver, aliases, renaming ──────────────────────────────────────────────

def test_unknown_name_creates_a_row_and_is_reused(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        r = build_resolver(con)
        new_id = resolve(con, r, "Camille-Ève", commit=True)
        row = con.execute("SELECT display_name FROM names WHERE id = ?", (new_id,)).fetchone()
        assert row[0] == "Camille-Ève"
        assert resolve(con, r, "camille-eve", commit=True) == new_id  # folded
    finally:
        con.close()


def test_dry_run_writes_nothing(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        r = build_resolver(con)
        assert resolve(con, r, "Sandrine", commit=False) is None
        con.commit()
        assert con.execute("SELECT count(*) FROM names").fetchone()[0] == 0
    finally:
        con.close()


def test_every_spelling_is_kept_as_an_alias(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        r = build_resolver(con)
        resolve(con, r, "val", commit=True)
        seen = {"val": Counter({"val": 6, "Val": 197})}
        assert record_aliases(con, r, seen) == 2
        assert {x[0] for x in con.execute("SELECT alias FROM name_aliases")} == {"val", "Val"}
        assert record_aliases(con, r, seen) == 0  # idempotent
    finally:
        con.close()


def test_a_renamed_row_still_resolves(tmp_path):
    """Renaming in the app must not make the old spelling come back as a new row."""
    con = _db(tmp_path / "life.db")
    try:
        r = build_resolver(con)
        nid = resolve(con, r, "Val", commit=True)
        record_aliases(con, r, {"val": Counter({"Val": 197})})
        con.execute(
            "UPDATE names SET display_name = 'Valentine', name_source = 'author' WHERE id = ?",
            (nid,),
        )
        con.commit()
        assert resolve(con, build_resolver(con), "Val", commit=True) == nid
        assert con.execute("SELECT count(*) FROM names").fetchone()[0] == 1
    finally:
        con.close()


def test_guesses_are_applied_but_never_over_the_author(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        r = build_resolver(con)
        model_id = resolve(con, r, "eloi", commit=True)
        author_id = resolve(con, r, "Loubie", commit=True)
        con.execute(
            "UPDATE names SET display_name = 'Loubie', name_source = 'author', "
            "kind = 'person', kind_source = 'author' WHERE id = ?",
            (author_id,),
        )
        con.commit()

        spellings = {"eloi": Counter({"Éloi": 83}), "loubie": Counter({"Loubie": 49})}
        labels = {"eloi": Counter({"MISC": 83, "PER": 6}), "loubie": Counter({"LOC": 49})}
        renamed, retyped = apply_guesses(con, r, spellings, labels)
        assert (renamed, retyped) == (1, 1)  # only the model-owned row moved

        got = dict(con.execute("SELECT id, display_name || '/' || kind FROM names").fetchall())
        assert got[model_id] == "Éloi/person"
        assert got[author_id] == "Loubie/person"  # untouched, still not a place
    finally:
        con.close()


# ── dismissal ────────────────────────────────────────────────────────────────

def test_a_dismissed_name_never_comes_back(tmp_path):
    """Deleting junk in the app has to stick. 'Ça' is in 432 entries, so without a tombstone
    the next pass rebuilds it from the first unreviewed one (ADR-021)."""
    con = _db(tmp_path / "life.db")
    try:
        r = build_resolver(con)
        nid = resolve(con, r, "Ça", commit=True)
        record_aliases(con, r, {"ca": Counter({"Ça": 400, "ça": 32})})
        con.execute("UPDATE names SET status = 'dismissed' WHERE id = ?", (nid,))
        con.execute("DELETE FROM entry_names WHERE name_id = ?", (nid,))
        con.commit()

        fresh = build_resolver(con)
        assert resolve(con, fresh, "Ça", commit=True) is None
        assert resolve(con, fresh, "ça", commit=True) is None   # every alias too
        assert con.execute("SELECT count(*) FROM names").fetchone()[0] == 1
    finally:
        con.close()


def test_a_dismissed_name_is_not_relabelled(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        r = build_resolver(con)
        nid = resolve(con, r, "Ça", commit=True)
        con.execute("UPDATE names SET status = 'dismissed' WHERE id = ?", (nid,))
        con.commit()
        r = build_resolver(con)
        spellings = {"ca": Counter({"ça": 900})}
        assert apply_guesses(con, r, spellings, {"ca": Counter({"MISC": 900})}) == (0, 0)
    finally:
        con.close()


# ── writes ───────────────────────────────────────────────────────────────────

def _entry(reviewed=None):
    return {"id": 1, "names_reviewed_at": reviewed}


def test_write_stamps_even_when_nothing_found(tmp_path):
    # An entry can legitimately name nobody, so absence of rows cannot mark the work done.
    con = _db(tmp_path / "life.db")
    try:
        write_entry_names(con, _entry(), [])
        con.commit()
        assert con.execute("SELECT entities_classified_at FROM entries WHERE id = 1").fetchone()[0]
    finally:
        con.close()


def test_rerun_replaces_model_rows_but_never_author_rows(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        con.executemany("INSERT INTO names (display_name) VALUES (?)", [("Sandrine",), ("Nils",)])
        con.execute("INSERT INTO entry_names (entry_id, name_id, source) VALUES (1, 1, 'author')")
        con.commit()
        write_entry_names(con, _entry(), [2])
        con.commit()
        rows = dict(con.execute("SELECT name_id, source FROM entry_names"))
        assert rows == {1: "author", 2: "model"}
    finally:
        con.close()


def test_a_reviewed_entry_is_left_alone(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        con.execute("INSERT INTO names (display_name) VALUES ('Sandrine')")
        con.execute("INSERT INTO entry_names (entry_id, name_id, source) VALUES (1, 1, 'model')")
        con.commit()
        write_entry_names(con, _entry(reviewed="2026-08-06"), [])
        con.commit()
        assert con.execute("SELECT count(*) FROM entry_names").fetchone()[0] == 1
    finally:
        con.close()


def test_two_spellings_of_one_name_link_once(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        con.execute("INSERT INTO names (display_name) VALUES ('Danielle')")
        con.execute("INSERT INTO name_aliases (name_id, alias) VALUES (1, 'Maman')")
        con.commit()
        write_entry_names(con, _entry(), [1, 1])
        con.commit()
        assert con.execute("SELECT count(*) FROM entry_names").fetchone()[0] == 1
    finally:
        con.close()


# ── span trimming (needs the model, so these are the one place it loads) ─────

@pytest.fixture(scope="module")
def nlp():
    from lifebook.nlp.entities import load_nlp

    return load_nlp("fr_core_news_lg")


@pytest.mark.parametrize(
    "sentence, expected",
    [
        # the words that come along with a name and are not part of it
        ("J'ai texté Zed hier soir.", ["Zed"]),
        ("On est allés au cinéma Milo ensemble, finalement.", ["Milo"]),
        ("Rémi à la maison, puis Milo qui flip-flopait encore.", ["Rémi", "Milo"]),
        # ... without eating the names that legitimately hold several words
        ("On a mangé au Café Ozone avec la Kite Squad.", ["Café Ozone", "Kite Squad"]),
        ("J'ai joué à Horizon Zero Dawn avec Vincent van Gogh.",
         ["Horizon Zero Dawn", "Vincent van Gogh"]),
        ("Anna-Lou et Camille Tremblay sont venues.", ["Anna-Lou", "Camille Tremblay"]),
        # a hyphenated name is one word even when spaCy splits it into three tokens and
        # mis-tags the middle: 'Lou' reads as a PRON here, which used to file her as 'Anna-'
        ("Anna-Lou dit des trucs sur moi qui serait trop akward.", ["Anna-Lou"]),
        ("Camille-Soleil et Louis-Félix aussi.", ["Camille-Soleil", "Louis-Félix"]),
        # one span, two people
        ("J'ai vu Zed et Ivo.", ["Zed", "Ivo"]),
        ("J'ai parlé à papa sophie.", ["papa", "sophie"]),
    ],
)
def test_trimming_on_real_sentences(nlp, sentence, expected):
    """Written as sentences on purpose: a span's part-of-speech tags depend on context, and
    'texté' tags as a NOUN in isolation, so a bare string is not a test."""
    found = [s for s, _ in extract(nlp(sentence)).values()]
    for want in expected:
        assert want in found, f"{want!r} missing from {found!r}"
