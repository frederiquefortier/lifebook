"""Run the whole pipeline against the demo corpus, end to end, in one command.

    uv run python -m lifebook.demo

Builds the fixtures, creates data/demo/demo.db from the real schema, seeds the label lists
from the real CSVs, imports the corpus, and runs the entity pass. Nothing touches life.db.

The point is the summary it prints. The counts show what the import removed, what it held
out, and what it deferred, so the claim that nothing is ever dropped silently can be checked
rather than believed.

The theme and emotion pass is not run here: it needs a local Ollama server and takes hours
on a laptop, which is the wrong shape for a demo.
"""

from __future__ import annotations

import argparse
import sys

from ..db import SCHEMA_PATH, connect
from ..db.seed_labels import seed
from ..ingest import prose
from ..nlp import entities
from . import build
from .build import DEMO_DIR, DRIVE_DIR, NOTION_DIR, OVERRIDES_PATH

DEMO_DB = DEMO_DIR / "demo.db"


def _fresh_db():
    if DEMO_DB.exists():
        DEMO_DB.unlink()
    con = connect(DEMO_DB)
    con.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    con.commit()
    return con


def _overrides() -> dict[str, dict]:
    return prose.load_overrides(OVERRIDES_PATH)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the pipeline on the demo corpus.")
    parser.add_argument("--skip-ner", action="store_true", help="skip the spaCy pass")
    args = parser.parse_args(argv)

    docx_count, notion_count = build.build()
    print(f"Corpus de démonstration : {docx_count} fichiers Word, {notion_count} pages Notion.")
    print(f"  {DEMO_DIR}\n")

    con = _fresh_db()
    try:
        counts = seed(con)
        con.commit()
        print("Listes semées : "
              + ", ".join(f"{table} {added}" for table, (added, _, _) in sorted(counts.items())))
    finally:
        con.close()

    entries, holdouts, stats = prose.build_entries(DRIVE_DIR, NOTION_DIR, _overrides())

    print("\n--- Import ---")
    for key in ("files_total", "specials_skipped", "dupes_removed", "notion_kept",
                "overrides_unmatched", "total_entries"):
        if key in stats:
            print(f"{key:24} {stats[key]}")
    for key in sorted(k for k in stats if k not in {
        "files_total", "specials_skipped", "dupes_removed", "notion_kept",
        "overrides_unmatched", "total_entries",
    }):
        print(f"{key:24} {stats[key]}")

    if holdouts:
        print(f"\nRetenues (jamais supprimées)  : {len(holdouts)}")
        for h in holdouts:
            print(f"  {h.source} -> {h.reason}")

    con = connect(DEMO_DB)
    try:
        written = prose.load(con, entries)
        con.commit()
        print(f"\n{written} entrée(s) écrite(s) dans {DEMO_DB.name}.")
        spans = con.execute("SELECT count(*) FROM entries WHERE end_date IS NOT NULL").fetchone()[0]
        by_precision = con.execute(
            "SELECT date_precision, count(*) FROM entries GROUP BY 1 ORDER BY 2 DESC"
        ).fetchall()
        first, last = con.execute("SELECT min(date), max(date) FROM entries").fetchone()
        words = con.execute(
            "SELECT sum(length(content) - length(replace(content, ' ', '')) + 1) FROM entries"
        ).fetchone()[0]
        print(f"  du {first} au {last}, ~{words} mots")
        print("  précision : " + ", ".join(f"{p} {n}" for p, n in by_precision))
        print(f"  passages couvrant plusieurs jours : {spans}")
    finally:
        con.close()

    if args.skip_ner:
        print("\n(passe spaCy ignorée)")
        return 0

    con = connect(DEMO_DB)
    try:
        todo = entities.select_entries(con, None, None, False)
    finally:
        con.close()
    print(f"\n--- Noms ({len(todo)} entrees) ---")
    entities.run(todo, commit=True, model=entities.MODEL, log=print, db=DEMO_DB)
    return 0


if __name__ == "__main__":
    sys.exit(main())
