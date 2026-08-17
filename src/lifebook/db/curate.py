"""Work the name queue: merge, split, rename, retype, dismiss.

The operations the triage needs and the NER pass cannot do, because each one is a judgement
about identity that only the author can make. Python stays the only writer of life.db
(ADR-009), so these live here rather than in the app talking to SQLite directly; the app will
call the same functions.

Every command is a dry run unless given --commit, like the passes.

    uv run python -m lifebook.db.curate list --kind unknown
    uv run python -m lifebook.db.curate show 412 --examples 8
    uv run python -m lifebook.db.curate merge 903 412 --into 87 --commit
    uv run python -m lifebook.db.curate merge 1509 --into 1390 --drop-aliases --commit
    uv run python -m lifebook.db.curate split 87 --entries 12,45,88 --name "Rémi (cégep)" --commit
    uv run python -m lifebook.db.curate rename 412 Milo --commit
    uv run python -m lifebook.db.curate kind 412 person --commit
    uv run python -m lifebook.db.curate dismiss 77 91 --commit
"""

from __future__ import annotations

import argparse
import sys

from lifebook.db import connect
from lifebook.nlp.common import fold

KINDS = ("person", "place", "culture", "group", "unknown")


def _row(con, name_id: int):
    row = con.execute("SELECT * FROM names WHERE id = ?", (name_id,)).fetchone()
    if row is None:
        raise SystemExit(f"aucun nom #{name_id}")
    return row


def entry_count(con, name_id: int) -> int:
    return con.execute(
        "SELECT count(*) FROM entry_names WHERE name_id = ?", (name_id,)
    ).fetchone()[0]


def merge(con, keep: int, drop: list[int], keep_aliases: bool = True) -> dict:
    """Fold rows into one. Their mentions move; the rows themselves go.

    `keep_aliases` decides what happens to their spellings. Keep them when the dropped row was
    a real variant ('sam' into 'Sam'), so the variant still resolves. Drop them when the row
    was a bad span ('Milo ensemble'): 'ensemble' is not a way of writing his name, it is one
    word too many, and storing it as an alias would be a lie the pass then repeats. The
    mention itself survives either way, which is the point of merging rather than dismissing.
    """
    kept = _row(con, keep)
    moved_links = moved_aliases = 0
    for name_id in drop:
        if name_id == keep:
            continue
        row = _row(con, name_id)
        # A mention already on the survivor is not a second mention.
        con.execute(
            "INSERT OR IGNORE INTO entry_names (entry_id, name_id, source) "
            "SELECT entry_id, ?, source FROM entry_names WHERE name_id = ?",
            (keep, name_id),
        )
        moved_links += con.execute(
            "SELECT count(*) FROM entry_names WHERE name_id = ?", (name_id,)
        ).fetchone()[0]
        con.execute("DELETE FROM entry_names WHERE name_id = ?", (name_id,))
        if keep_aliases:
            con.execute(
                "INSERT OR IGNORE INTO name_aliases (name_id, alias) "
                "SELECT ?, alias FROM name_aliases WHERE name_id = ?",
                (keep, name_id),
            )
            con.execute(
                "INSERT OR IGNORE INTO name_aliases (name_id, alias) VALUES (?, ?)",
                (keep, row["display_name"]),
            )
            moved_aliases += 1
        con.execute("DELETE FROM names WHERE id = ?", (name_id,))
    # Merging is the author saying what this row is; the pass must stop voting on its name.
    con.execute("UPDATE names SET name_source = 'author' WHERE id = ?", (keep,))
    return {"kept": kept["display_name"], "links": moved_links, "aliases": moved_aliases}


def split(con, name_id: int, entry_ids: list[int], new_name: str, aliases: list[str]) -> dict:
    """Move some of a row's mentions onto a new row. Two people, one spelling.

    The mentions are the evidence, so the author picks entries rather than describing a rule.
    `aliases` are spellings that belong to the new row only; anything left on the old one keeps
    resolving there, which is how the ambiguity gets settled (see resolve_conflicts).
    """
    row = _row(con, name_id)
    cur = con.execute(
        "INSERT INTO names (display_name, name_source, kind, kind_source) "
        "VALUES (?, 'author', ?, ?)",
        (new_name, row["kind"], row["kind_source"]),
    )
    new_id = cur.lastrowid
    moved = 0
    for entry_id in entry_ids:
        n = con.execute(
            "UPDATE entry_names SET name_id = ? WHERE entry_id = ? AND name_id = ?",
            (new_id, entry_id, name_id),
        ).rowcount
        if n == 0:
            raise SystemExit(f"l'entrée #{entry_id} ne mentionne pas #{name_id}")
        moved += n
    for alias in aliases:
        con.execute("DELETE FROM name_aliases WHERE name_id = ? AND alias = ?", (name_id, alias))
        con.execute(
            "INSERT OR IGNORE INTO name_aliases (name_id, alias) VALUES (?, ?)", (new_id, alias)
        )
    con.execute(
        "INSERT OR IGNORE INTO name_aliases (name_id, alias) VALUES (?, ?)", (new_id, new_name)
    )
    return {"new_id": new_id, "moved": moved, "left": entry_count(con, name_id)}


def rename(con, name_id: int, new_name: str) -> dict:
    """Relabel a row, keeping the old spelling as an alias so its mentions still resolve."""
    row = _row(con, name_id)
    con.execute(
        "INSERT OR IGNORE INTO name_aliases (name_id, alias) VALUES (?, ?)",
        (name_id, row["display_name"]),
    )
    con.execute(
        "UPDATE names SET display_name = ?, name_source = 'author' WHERE id = ?",
        (new_name, name_id),
    )
    return {"was": row["display_name"], "now": new_name}


def set_kind(con, name_id: int, kind: str) -> dict:
    row = _row(con, name_id)
    con.execute(
        "UPDATE names SET kind = ?, kind_source = 'author' WHERE id = ?", (kind, name_id)
    )
    return {"was": row["kind"], "now": kind}


def dismiss(con, name_ids: list[int]) -> dict:
    """Delete junk for good: the row stays as a tombstone so the pass never proposes it again."""
    links = 0
    for name_id in name_ids:
        links += entry_count(con, name_id)
        con.execute("DELETE FROM entry_names WHERE name_id = ?", (name_id,))
        con.execute("UPDATE names SET status = 'dismissed' WHERE id = ?", (name_id,))
    return {"dismissed": len(name_ids), "links": links}


def _fold_map(text: str) -> tuple[str, list[int]]:
    # Folded text plus, for each folded character, where it came from in the original. Folding
    # drops combining marks and so changes length; without the map a match cannot be shown
    # back in the author's own spelling.
    folded, index = [], []
    for i, char in enumerate(text):
        for piece in fold(char):
            folded.append(piece)
            index.append(i)
    return "".join(folded), index


def examples(con, name_id: int, limit: int = 5, width: int = 90) -> list[dict]:
    """Where this name actually appears: the sentence around each mention.

    The mention has no stored offset, so the text is searched for the row's spellings. That is
    what makes a queue row judgeable at all: `Loubie` is filed as a place and only the
    sentence says otherwise, and two people called Rémi can only be told apart by reading.
    """
    aliases = [r[0] for r in con.execute(
        "SELECT alias FROM name_aliases WHERE name_id = ?", (name_id,))]
    row = _row(con, name_id)
    spellings = [*aliases, row["display_name"]]
    needles = sorted({fold(a) for a in spellings if a}, key=len, reverse=True)
    out: list[dict] = []
    rows = con.execute(
        "SELECT e.id, e.date, e.content FROM entry_names en JOIN entries e ON e.id = en.entry_id "
        "WHERE en.name_id = ? ORDER BY e.date", (name_id,)
    )
    for entry in rows:
        if len(out) >= limit:
            break
        folded, index = _fold_map(entry["content"])
        for needle in needles:
            at = folded.find(needle)
            if at < 0:
                continue
            start, end = index[at], index[at + len(needle) - 1] + 1
            left = entry["content"].rfind("\n", 0, start) + 1
            right = entry["content"].find("\n", end)
            right = len(entry["content"]) if right < 0 else right
            before = entry["content"][max(left, start - width) : start].lstrip()
            after = entry["content"][end : min(right, end + width)].rstrip()
            out.append({
                "entry_id": entry["id"],
                "date": entry["date"],
                "before": before,
                "match": entry["content"][start:end],
                "after": after,
            })
            break
    return out


def conflicts(con) -> list[dict]:
    """Spellings that resolve to more than one active row, which only a split creates.

    The pass cannot read an entry and tell which Rémi it means, so it falls back to the row
    with the most mentions. That is a guess, and it is reported rather than made quietly: the
    fix is to leave the bare spelling on one row and give the other a distinguishing alias.
    """
    seen: dict[str, list] = {}
    rows = con.execute(
        "SELECT n.id, n.display_name, a.alias FROM names n "
        "JOIN name_aliases a ON a.name_id = n.id WHERE n.status = 'active'"
    ).fetchall()
    for row in rows:
        seen.setdefault(fold(row["alias"]), []).append(row)
    out = []
    for group in seen.values():
        owners = {r["id"]: r["display_name"] for r in group}
        if len(owners) > 1:
            out.append({"alias": group[0]["alias"], "owners": owners})
    return sorted(out, key=lambda c: c["alias"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Work the name queue in life.db.")
    parser.add_argument("--commit", action="store_true", help="write to life.db (default: dry run)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("list", help="the queue, commonest first")
    p.add_argument("--kind", choices=KINDS)
    p.add_argument("--limit", type=int, default=40)

    p = sub.add_parser("show", help="one name, its spellings, its entries and its sentences")
    p.add_argument("name_id", type=int)
    p.add_argument("--examples", type=int, default=5, help="how many sentences to show")

    p = sub.add_parser("merge", help="fold rows into one")
    p.add_argument("drop", type=int, nargs="+")
    p.add_argument("--into", type=int, required=True)
    p.add_argument(
        "--drop-aliases",
        action="store_true",
        help="discard the dropped spellings instead of keeping them (a bad span is not a name)",
    )

    p = sub.add_parser("split", help="move some mentions onto a new row")
    p.add_argument("name_id", type=int)
    p.add_argument("--entries", required=True, help="comma-separated entry ids")
    p.add_argument("--name", required=True)
    p.add_argument("--alias", action="append", default=[], help="spelling the new row takes")

    p = sub.add_parser("rename", help="relabel a row")
    p.add_argument("name_id", type=int)
    p.add_argument("new_name")

    p = sub.add_parser("kind", help="retype a row")
    p.add_argument("name_id", type=int)
    p.add_argument("kind", choices=KINDS)

    p = sub.add_parser("dismiss", help="delete junk for good")
    p.add_argument("name_id", type=int, nargs="+")

    sub.add_parser("conflicts", help="spellings that resolve to more than one row")

    args = parser.parse_args(argv)
    con = connect()
    try:
        if args.cmd == "list":
            where = "WHERE n.status = 'active'" + (" AND n.kind = ?" if args.kind else "")
            params = (args.kind,) if args.kind else ()
            rows = con.execute(
                "SELECT n.id, n.display_name, n.kind, count(en.entry_id) k "
                f"FROM names n JOIN entry_names en ON en.name_id = n.id {where} "
                "GROUP BY n.id ORDER BY k DESC, n.display_name LIMIT ?",
                (*params, args.limit),
            ).fetchall()
            for r in rows:
                print(
                    f"{r['id']:6d}  {r['display_name']:<28} {r['kind']:<8} {r['k']:4d} entrées"
                )
            return 0

        if args.cmd == "show":
            row = _row(con, args.name_id)
            print(f"#{row['id']}  {row['display_name']}  [{row['kind']}, {row['status']}]")
            aliases = [r[0] for r in con.execute(
                "SELECT alias FROM name_aliases WHERE name_id = ?", (args.name_id,))]
            print("  orthographes : " + ", ".join(aliases))
            entries = con.execute(
                "SELECT e.id, e.date FROM entry_names en JOIN entries e ON e.id = en.entry_id "
                "WHERE en.name_id = ? ORDER BY e.date", (args.name_id,)).fetchall()
            shown = entries[:12]
            listed = ", ".join(f"#{e['id']} ({e['date']})" for e in shown)
            more = " ..." if len(entries) > len(shown) else ""
            print(f"  {len(entries)} entrée(s) : {listed}{more}")
            found = examples(con, args.name_id, args.examples)
            if found:
                print("\n  En contexte :")
                for ex in found:
                    print(
                        f"    [{ex['date']}] #{ex['entry_id']}  "
                        f"...{ex['before']} >>{ex['match']}<< {ex['after']}..."
                    )
            elif entries:
                # every spelling was trimmed out of the prose it came from
                print("\n  (aucune occurrence retrouvee dans le texte)")
            return 0

        if args.cmd == "conflicts":
            found = conflicts(con)
            for c in found:
                owners = ", ".join(f"#{i} {n}" for i, n in c["owners"].items())
                print(f"{c['alias']:<24} -> {owners}")
            print(f"{len(found)} orthographe(s) ambiguë(s).")
            return 0

        if args.cmd == "merge":
            result = merge(con, args.into, args.drop, keep_aliases=not args.drop_aliases)
        elif args.cmd == "split":
            entry_ids = [int(x) for x in args.entries.split(",") if x.strip()]
            result = split(con, args.name_id, entry_ids, args.name, args.alias)
        elif args.cmd == "rename":
            result = rename(con, args.name_id, args.new_name)
        elif args.cmd == "kind":
            result = set_kind(con, args.name_id, args.kind)
        elif args.cmd == "dismiss":
            result = dismiss(con, args.name_id)

        print(result)
        if args.commit:
            con.commit()
            print("écrit dans life.db")
            if args.cmd == "split":
                for c in conflicts(con):
                    owners = ", ".join(f"#{i} {n}" for i, n in c["owners"].items())
                    print(f"  ambigu : {c['alias']} -> {owners}")
        else:
            con.rollback()
            print("(dry run ; ajoute --commit pour écrire)")
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
