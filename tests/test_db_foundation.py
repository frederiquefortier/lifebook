"""Smoke test for the life.db data-layer foundation.

Covers: build (28 tables, empty Git-owned lists, user_version), label seeding counts,
idempotency, the deprecate/reactivate sync rule, FK enforcement, and config seeding.
Everything runs against temp databases; the real src/life.db is never touched.
"""

from __future__ import annotations

import re
import sqlite3

import pytest

from lifebook.db import SCHEMA_PATH, build_db, connect, seed_labels
from lifebook.db import seed_config as seed_config_mod


def _fresh_db(path):
    """Build a temp life.db from schema.sql and return an open connection."""
    con = connect(path)
    con.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    con.commit()
    return con


def _table_count(con):
    (n,) = con.execute(
        "SELECT count(*) FROM sqlite_master "
        "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    ).fetchone()
    return n


def _seed_rows(csv_name):
    """Expected row count for a seed CSV, read with the seeder's own parser so the
    number tracks the file (one insert per slug) instead of being hand-pinned."""
    return len(seed_labels._read_csv(seed_labels.SEED_DIR / csv_name))


def _schema_tables():
    """How many tables schema.sql declares. Counted from the file for the same reason as
    _seed_rows: a hand-pinned number goes stale silently every time a table is added."""
    return len(re.findall(r"^CREATE TABLE ", SCHEMA_PATH.read_text(encoding="utf-8"), re.M))


# ── build ──────────────────────────────────────────────────────────────────

def test_build_creates_schema(tmp_path, monkeypatch):
    db = tmp_path / "life.db"
    monkeypatch.setattr(build_db, "LIFE_DB_PATH", db)

    assert build_db.build(force=True) == _schema_tables()
    assert db.exists()

    con = connect(db)
    try:
        assert _table_count(con) == _schema_tables()
        assert con.execute("PRAGMA user_version").fetchone()[0] == 1
        # No inline seeds any more: every Git-owned list is filled by seed_labels.
        assert con.execute("SELECT count(*) FROM entry_types").fetchone()[0] == 0
        assert con.execute("SELECT count(*) FROM relationship_types").fetchone()[0] == 0
    finally:
        con.close()


def test_build_refuses_without_force(tmp_path, monkeypatch):
    db = tmp_path / "life.db"
    monkeypatch.setattr(build_db, "LIFE_DB_PATH", db)
    assert build_db.build(force=True) == _schema_tables()
    # second build without --force must refuse and leave the file intact
    assert build_db.build(force=False) == -1
    assert db.exists()


# ── label seeding ────────────────────────────────────────────────────────────

def test_seed_labels_counts(tmp_path):
    con = _fresh_db(tmp_path / "life.db")
    try:
        results = seed_labels.seed(con)
        # guard: each list actually seeded something (so a derived 0 == 0 can't pass blind)
        assert all(inserted > 0 for inserted, _, _ in results.values())
        assert results["themes"] == (_seed_rows("themes.csv"), 0, 0)
        assert results["emotions"] == (_seed_rows("emotions.csv"), 0, 0)
        assert results["nsfw_tags"] == (_seed_rows("nsfw_tags.csv"), 0, 0)
        assert results["entry_types"] == (_seed_rows("entry_types.csv"), 0, 0)
        assert results["relationship_types"] == (_seed_rows("relationship_types.csv"), 0, 0)
        # valence / arousal / family landed for a known emotion (ADR-011)
        row = con.execute(
            "SELECT valence, arousal, family FROM emotions WHERE slug = 'joy'"
        ).fetchone()
        assert row["valence"] == pytest.approx(0.85)
        assert row["arousal"] == pytest.approx(0.6)
        assert row["family"] == "joy"
    finally:
        con.close()


def test_seed_labels_idempotent(tmp_path):
    con = _fresh_db(tmp_path / "life.db")
    try:
        seed_labels.seed(con)
        second = seed_labels.seed(con)
        assert second["themes"] == (0, _seed_rows("themes.csv"), 0)
        assert second["emotions"] == (0, _seed_rows("emotions.csv"), 0)
        assert second["nsfw_tags"] == (0, _seed_rows("nsfw_tags.csv"), 0)
        # no duplication
        assert con.execute("SELECT count(*) FROM themes").fetchone()[0] == _seed_rows("themes.csv")
    finally:
        con.close()


def test_deprecate_then_reactivate(tmp_path, monkeypatch):
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()
    themes = seed_dir / "themes.csv"
    monkeypatch.setattr(seed_labels, "SEED_DIR", seed_dir)

    con = _fresh_db(tmp_path / "life.db")
    try:
        themes.write_text(
            "slug,name,definition,status\n"
            "love,Amour,desc,active\n"
            "family,Famille,desc,active\n",
            encoding="utf-8",
        )
        assert seed_labels.seed_table(con, "themes", "themes.csv", []) == (2, 0, 0)

        # drop 'love' -> it is deprecated, not deleted
        themes.write_text(
            "slug,name,definition,status\nfamily,Famille,desc,active\n", encoding="utf-8"
        )
        assert seed_labels.seed_table(con, "themes", "themes.csv", []) == (0, 1, 1)
        status = con.execute("SELECT status FROM themes WHERE slug = 'love'").fetchone()[0]
        assert status == "deprecated"
        assert con.execute("SELECT count(*) FROM themes").fetchone()[0] == 2

        # re-add 'love' as active -> reactivated
        themes.write_text(
            "slug,name,definition,status\n"
            "love,Amour,desc,active\n"
            "family,Famille,desc,active\n",
            encoding="utf-8",
        )
        assert seed_labels.seed_table(con, "themes", "themes.csv", []) == (0, 2, 0)
        status = con.execute("SELECT status FROM themes WHERE slug = 'love'").fetchone()[0]
        assert status == "active"
    finally:
        con.close()


# ── foreign keys & triggers ──────────────────────────────────────────────────

def test_foreign_keys_enforced(tmp_path):
    con = _fresh_db(tmp_path / "life.db")
    try:
        with pytest.raises(sqlite3.IntegrityError):
            con.execute(
                "INSERT INTO entry_names (entry_id, name_id) VALUES (999, 999)"
            )
            con.commit()
    finally:
        con.close()


def test_entry_names_is_many_per_entry(tmp_path):
    """One entry carries several names, which is the whole point of the join table: NER finds
    every name the prose holds and review decides what each one is (ADR-021)."""
    con = _fresh_db(tmp_path / "life.db")
    try:
        con.execute("INSERT INTO entry_types (slug, name) VALUES ('journal', 'Lettre')")
        con.execute(
            "INSERT INTO entries (date, entry_type_id, content) VALUES ('2021-06-01', 1, 'x')"
        )
        con.executemany(
            "INSERT INTO names (display_name, kind) VALUES (?, ?)",
            [("Montréal", "place"), ("Val", "person"), ("Nintendo", "culture")],
        )
        con.executemany(
            "INSERT INTO entry_names (entry_id, name_id, source) VALUES (?, ?, ?)",
            [(1, 1, "model"), (1, 2, "author"), (1, 3, "model")],
        )
        con.commit()
        assert con.execute("SELECT count(*) FROM entry_names WHERE entry_id = 1").fetchone()[0] == 3

        with pytest.raises(sqlite3.IntegrityError):
            con.execute(
                "INSERT INTO entry_names (entry_id, name_id, source) VALUES (1, 1, 'guess')"
            )
        con.rollback()

        # deleting the entry takes its links; the names themselves survive
        con.execute("DELETE FROM entries WHERE id = 1")
        con.commit()
        assert con.execute("SELECT count(*) FROM entry_names").fetchone()[0] == 0
        assert con.execute("SELECT count(*) FROM names").fetchone()[0] == 3
    finally:
        con.close()


def test_views_hide_the_kind_filter(tmp_path):
    # Clients ask for people and places; the unified table is a storage decision, not an API.
    con = _fresh_db(tmp_path / "life.db")
    try:
        con.executemany(
            "INSERT INTO names (display_name, kind, status) VALUES (?, ?, ?)",
            [("Val", "person", "active"), ("Montréal", "place", "active"),
             ("Nintendo", "culture", "active"), ("Ça", "unknown", "dismissed"),
             ("Ancien", "person", "dismissed")],
        )
        con.commit()
        assert [r[0] for r in con.execute("SELECT display_name FROM v_people")] == ["Val"]
        assert [r[0] for r in con.execute("SELECT display_name FROM v_places")] == ["Montréal"]
        assert [r[0] for r in con.execute("SELECT display_name FROM v_culture")] == ["Nintendo"]
    finally:
        con.close()


def test_person_only_tables_reject_a_non_person(tmp_path):
    """A foreign key can check the row exists, not what kind it is, so the guard is a trigger.
    Without it a café could be given a relationship and a face (ADR-021)."""
    con = _fresh_db(tmp_path / "life.db")
    try:
        con.execute("INSERT INTO names (display_name, kind) VALUES ('Café Ozone', 'culture')")
        con.execute("INSERT INTO names (display_name, kind) VALUES ('Val', 'person')")
        con.execute("INSERT INTO relationship_types (slug, name) VALUES ('friendship', 'Amitié')")
        con.commit()
        with pytest.raises(sqlite3.IntegrityError):
            con.execute(
                "INSERT INTO person_relationships (person_id, relationship_type_id) VALUES (1, 1)"
            )
        con.rollback()
        with pytest.raises(sqlite3.IntegrityError):
            con.execute(
                "INSERT INTO person_avatars (person_id, effective_date, composition) "
                "VALUES (1, '2020-01-01', '{}')"
            )
        con.rollback()

        # and a person cannot quietly stop being one while those rows exist
        con.execute(
            "INSERT INTO person_relationships (person_id, relationship_type_id) VALUES (2, 1)"
        )
        con.commit()
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("UPDATE names SET kind = 'culture' WHERE id = 2")
        con.rollback()
    finally:
        con.close()


def test_coordinates_only_on_a_place(tmp_path):
    con = _fresh_db(tmp_path / "life.db")
    try:
        con.execute("INSERT INTO names (display_name, kind) VALUES ('Nintendo', 'culture')")
        con.commit()
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("UPDATE names SET lat = 45.5 WHERE id = 1")
        con.rollback()
    finally:
        con.close()


def test_updated_at_trigger(tmp_path):
    con = _fresh_db(tmp_path / "life.db")
    try:
        con.execute("INSERT INTO names (display_name) VALUES ('Danielle')")
        con.commit()
        before = con.execute("SELECT created_at, updated_at FROM names WHERE id = 1").fetchone()
        # force a distinct timestamp, then update a real column
        con.execute("UPDATE names SET updated_at = '2000-01-01 00:00:00' WHERE id = 1")
        con.execute("UPDATE names SET display_name = 'Maman' WHERE id = 1")
        con.commit()
        after = con.execute("SELECT updated_at FROM names WHERE id = 1").fetchone()[0]
        assert after != "2000-01-01 00:00:00"  # trigger bumped it
        assert before["created_at"] is not None
    finally:
        con.close()


# ── config seeding ───────────────────────────────────────────────────────────

def test_seed_config_from_toml(tmp_path, monkeypatch):
    cfg = tmp_path / "config.toml"
    cfg.write_text('author_birthdate = "2000-08-13"\n', encoding="utf-8")
    monkeypatch.setattr(seed_config_mod, "LOCAL_CONFIG_PATH", cfg)

    con = _fresh_db(tmp_path / "life.db")
    try:
        assert seed_config_mod.seed_config(con) is True
        row = con.execute("SELECT author_birthdate FROM config WHERE id = 1").fetchone()
        assert row[0] == "2000-08-13"
        # idempotent upsert
        assert seed_config_mod.seed_config(con) is True
        assert con.execute("SELECT count(*) FROM config").fetchone()[0] == 1
    finally:
        con.close()


def test_seed_config_missing_file_skips(tmp_path, monkeypatch):
    monkeypatch.setattr(seed_config_mod, "LOCAL_CONFIG_PATH", tmp_path / "absent.toml")
    con = _fresh_db(tmp_path / "life.db")
    try:
        assert seed_config_mod.seed_config(con) is False
    finally:
        con.close()
