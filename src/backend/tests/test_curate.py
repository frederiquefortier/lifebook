"""Tests for the name-queue operations: merge, split, rename, retype, dismiss.

These are the judgements the pass cannot make, so what matters is that they never lose a
mention and never leave the resolver guessing silently.
"""

from __future__ import annotations

import pytest

from lifebook.db import SCHEMA_PATH, connect
from lifebook.db.curate import (
    conflicts,
    dismiss,
    entry_count,
    examples,
    merge,
    rename,
    set_kind,
    split,
)
from lifebook.nlp.entities import build_resolver, resolve


def _db(path, entries=6):
    con = connect(path)
    con.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    con.execute("INSERT INTO entry_types (slug, name) VALUES ('journal', 'Lettre')")
    for i in range(1, entries + 1):
        con.execute(
            "INSERT INTO entries (date, entry_type_id, content) VALUES (?, 1, 'x')",
            (f"2021-01-{i:02d}",),
        )
    con.commit()
    return con


def _name(con, display, kind="person", entries=()):
    cur = con.execute("INSERT INTO names (display_name, kind) VALUES (?, ?)", (display, kind))
    nid = cur.lastrowid
    con.execute("INSERT INTO name_aliases (name_id, alias) VALUES (?, ?)", (nid, display))
    con.executemany(
        "INSERT INTO entry_names (entry_id, name_id) VALUES (?, ?)", [(e, nid) for e in entries]
    )
    return nid


# ── merge ────────────────────────────────────────────────────────────────────

def test_merge_keeps_the_mention_and_drops_the_bad_span(tmp_path):
    """The 'Milo ensemble' case: the span picked up a stray word, but the entry really does
    mention him, so the link has to survive the correction."""
    con = _db(tmp_path / "life.db")
    try:
        milo = _name(con, "Milo", entries=(1, 2))
        bad = _name(con, "Milo ensemble", entries=(3,))
        con.commit()

        merge(con, milo, [bad])
        con.commit()

        assert entry_count(con, milo) == 3          # entry 3 kept its mention
        assert con.execute("SELECT count(*) FROM names").fetchone()[0] == 1
        aliases = {r[0] for r in con.execute("SELECT alias FROM name_aliases")}
        assert "Milo ensemble" in aliases           # the bad span still resolves
        assert resolve(con, build_resolver(con), "Milo ensemble", commit=True) == milo
    finally:
        con.close()


def test_merge_does_not_double_count_a_shared_entry(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        keep = _name(con, "Sam", entries=(1, 2))
        other = _name(con, "sam", entries=(2, 3))
        con.commit()
        merge(con, keep, [other])
        con.commit()
        assert entry_count(con, keep) == 3  # 1, 2, 3 and not 2 twice
    finally:
        con.close()


def test_merge_stops_the_pass_renaming_the_survivor(tmp_path):
    # Merging is the author saying what this row is, so a later pass must not vote on its name.
    con = _db(tmp_path / "life.db")
    try:
        keep = _name(con, "Milo", entries=(1,))
        merge(con, keep, [_name(con, "Milo ensemble", entries=(2,))])
        con.commit()
        source = con.execute("SELECT name_source FROM names WHERE id = ?", (keep,)).fetchone()
        assert source[0] == "author"
    finally:
        con.close()


# ── split ────────────────────────────────────────────────────────────────────

def test_split_moves_the_chosen_entries_only(tmp_path):
    """Two Rémis under one row. The mentions are the evidence, so the author picks entries."""
    con = _db(tmp_path / "life.db")
    try:
        remi = _name(con, "Rémi", entries=(1, 2, 3, 4, 5))
        con.commit()

        out = split(con, remi, [2, 4], "Rémi (cégep)", aliases=[])
        con.commit()

        assert out["moved"] == 2 and out["left"] == 3
        moved = {r[0] for r in con.execute(
            "SELECT entry_id FROM entry_names WHERE name_id = ?", (out["new_id"],))}
        assert moved == {2, 4}
        # nothing was lost: every original mention still exists somewhere
        assert con.execute("SELECT count(*) FROM entry_names").fetchone()[0] == 5
    finally:
        con.close()


def test_split_refuses_an_entry_that_does_not_mention_the_name(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        remi = _name(con, "Rémi", entries=(1, 2))
        con.commit()
        with pytest.raises(SystemExit):
            split(con, remi, [5], "Rémi (cégep)", aliases=[])
    finally:
        con.close()


def test_splitting_under_a_distinguishing_name_leaves_no_ambiguity(tmp_path):
    # The cheap case: the new row is called something else, so the bare spelling still has
    # exactly one owner and nothing has to be guessed.
    con = _db(tmp_path / "life.db")
    try:
        remi = _name(con, "Rémi", entries=(1, 2, 3, 4))
        con.commit()
        split(con, remi, [4], "Rémi (cégep)", aliases=[])
        con.commit()
        assert conflicts(con) == []
        assert resolve(con, build_resolver(con), "Rémi", commit=True) == remi
    finally:
        con.close()


def test_two_people_really_called_remi_are_reported_not_guessed(tmp_path):
    """When both rows keep the same name, nothing in the text says which one an entry means.
    The pass takes the row with the most mentions, and the ambiguity is reported rather than
    resolved quietly."""
    con = _db(tmp_path / "life.db")
    try:
        remi = _name(con, "Rémi", entries=(1, 2, 3, 4))
        con.commit()
        out = split(con, remi, [4], "Rémi", aliases=[])
        con.commit()

        found = conflicts(con)
        assert len(found) == 1 and set(found[0]["owners"]) == {remi, out["new_id"]}
        # deterministic fallback: more mentions wins, not whichever row was read first
        assert resolve(con, build_resolver(con), "Rémi", commit=True) == remi
    finally:
        con.close()


def test_giving_the_new_row_its_own_spelling_settles_the_ambiguity(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        remi = _name(con, "Rémi", entries=(1, 2, 3))
        con.execute("INSERT INTO name_aliases (name_id, alias) VALUES (?, 'Toto')", (remi,))
        con.commit()
        out = split(con, remi, [3], "Rémi Roy", aliases=["Toto"])
        con.commit()

        assert conflicts(con) == []
        r = build_resolver(con)
        assert resolve(con, r, "Toto", commit=True) == out["new_id"]
        assert resolve(con, r, "Rémi", commit=True) == remi
    finally:
        con.close()


# ── rename, retype, dismiss ──────────────────────────────────────────────────

def test_rename_keeps_the_old_spelling_resolving(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        nid = _name(con, "Val", entries=(1,))
        con.commit()
        rename(con, nid, "Valentine")
        con.commit()
        assert resolve(con, build_resolver(con), "Val", commit=True) == nid
        assert con.execute("SELECT count(*) FROM names").fetchone()[0] == 1
    finally:
        con.close()


def test_set_kind_is_the_whole_move_operation(tmp_path):
    # Loubie arrives as a place because spaCy said LOC 49 times. One column fixes it.
    con = _db(tmp_path / "life.db")
    try:
        nid = _name(con, "Loubie", kind="place", entries=(1, 2))
        con.commit()
        set_kind(con, nid, "person")
        con.commit()
        row = con.execute("SELECT kind, kind_source FROM names WHERE id = ?", (nid,)).fetchone()
        assert (row["kind"], row["kind_source"]) == ("person", "author")
        assert entry_count(con, nid) == 2  # the mentions came along
        assert [r[0] for r in con.execute("SELECT display_name FROM v_people")] == ["Loubie"]
    finally:
        con.close()


def test_dismiss_drops_the_links_and_leaves_a_tombstone(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        junk = _name(con, "Ça", kind="unknown", entries=(1, 2, 3))
        con.commit()
        assert dismiss(con, [junk]) == {"dismissed": 1, "links": 3}
        con.commit()
        assert con.execute("SELECT count(*) FROM entry_names").fetchone()[0] == 0
        status = con.execute("SELECT status FROM names WHERE id = ?", (junk,)).fetchone()
        assert status[0] == "dismissed"
        assert resolve(con, build_resolver(con), "Ça", commit=True) is None
    finally:
        con.close()


def test_a_dismissed_row_is_not_a_conflict(tmp_path):
    con = _db(tmp_path / "life.db")
    try:
        keep = _name(con, "Rémi", entries=(1,))
        junk = _name(con, "Rémi", entries=(2,))
        con.commit()
        assert len(conflicts(con)) == 1
        dismiss(con, [junk])
        con.commit()
        assert conflicts(con) == []
        assert resolve(con, build_resolver(con), "Rémi", commit=True) == keep
    finally:
        con.close()


def test_merge_can_discard_a_bad_span_instead_of_aliasing_it(tmp_path):
    """'Milo ensemble' is not a way of writing his name, it is one word too many. Keeping it
    as an alias would store a lie the pass then repeats."""
    con = _db(tmp_path / "life.db")
    try:
        milo = _name(con, "Milo", entries=(1, 2))
        bad = _name(con, "Milo ensemble", entries=(3,))
        con.commit()
        merge(con, milo, [bad], keep_aliases=False)
        con.commit()
        assert entry_count(con, milo) == 3                       # the mention survives
        assert {r[0] for r in con.execute("SELECT alias FROM name_aliases")} == {"Milo"}
    finally:
        con.close()


# ── context ──────────────────────────────────────────────────────────────────

def test_examples_show_the_sentence_a_name_came_from(tmp_path):
    """A queue row is not judgeable without its context: 'Loubie' is filed as a place and
    only the sentence says otherwise."""
    con = _db(tmp_path / "life.db", entries=0)
    con.execute(
        "INSERT INTO entries (date, entry_type_id, content) VALUES ('2021-06-01', 1, ?)",
        ("Hier on a soupe chez Loubie, il avait fait du pain. C'etait bon.",),
    )
    nid = _name(con, "Loubie", kind="place", entries=(1,))
    con.commit()
    try:
        (ex,) = examples(con, nid)
        assert ex["match"] == "Loubie"
        assert "soupe chez" in ex["before"] and "il avait fait" in ex["after"]
        assert ex["entry_id"] == 1 and ex["date"] == "2021-06-01"
    finally:
        con.close()


def test_examples_match_a_differently_accented_spelling(tmp_path):
    # The row is folded to match, but the snippet has to come back in the author's own writing.
    con = _db(tmp_path / "life.db", entries=0)
    con.execute(
        "INSERT INTO entries (date, entry_type_id, content) VALUES ('2021-06-01', 1, ?)",
        ("On a vu Anna-Lou au parc.",),
    )
    nid = _name(con, "anna-lou", entries=(1,))
    con.commit()
    try:
        (ex,) = examples(con, nid)
        assert ex["match"] == "Anna-Lou"  # accents preserved, not the folded form
    finally:
        con.close()


def test_examples_are_empty_when_the_spelling_is_not_in_the_prose(tmp_path):
    # Renaming a row by hand can leave a display name that appears nowhere in the text.
    con = _db(tmp_path / "life.db", entries=0)
    con.execute(
        "INSERT INTO entries (date, entry_type_id, content) VALUES ('2021-06-01', 1, 'Rien ici.')"
    )
    nid = _name(con, "Absente", entries=(1,))
    con.commit()
    try:
        assert examples(con, nid) == []
    finally:
        con.close()
