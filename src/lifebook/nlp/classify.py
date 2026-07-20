"""Tag every entry's themes and emotions with the local model, writing suggestions to life.db.

Runs fully local via Ollama: entry text goes only to the local model, never to any cloud
service. Two calls per entry, on purpose:

  themes    "be selective": only the subjects the entry is really about (21-label list).
  emotions  "catch the implicit": every emotion the text carries, named or not, each with a
            coarse intensity (35-label list). The two jobs pull in opposite directions, so
            keeping them apart stops one temperament from bleeding into the other.

Both calls pick only from the closed vocabulary read from life.db (active themes / emotions).
Anything the model returns off-list is dropped and counted, never written.

Every written row is source='model' (a suggestion). Review happens later in the app and is
recorded on the entry (tags_reviewed_at), so these rows are safe to replace on a re-run.

Resumable: an entry is done once entries.tags_classified_at is stamped, even when the model
found no themes and no emotions (a legitimate outcome), so a re-run skips it. --force redoes
entries that have not yet been reviewed by hand, replacing only their model rows.

Writes nothing by default (a dry run that prints what it would do). Pass --commit to write.

Usage:
    uv run python -m lifebook.nlp.classify --sample 30          # tune: spread of 30, dry run
    uv run python -m lifebook.nlp.classify --entry-id 42        # one entry, dry run
    uv run python -m lifebook.nlp.classify --commit             # full pass, resumable
    uv run python -m lifebook.nlp.classify --force --commit     # redo all unreviewed entries
"""

from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from collections import defaultdict

from lifebook.db import connect
from lifebook.nlp.ollama import MODEL, OllamaError, chat

# Coarse, named intensity is more reliable from a small model than a free 0..1 float, and
# maps cleanly onto entry_emotions.intensity. Keys are compared accent- and case-folded.
INTENSITY = {"legere": 0.33, "moderee": 0.66, "forte": 1.0}
DEFAULT_INTENSITY = 0.66  # when the model names an emotion but not a usable intensity

# Char budget for the entry text in one call. num_ctx is 8192 tokens; the emotions system
# prompt (35 definitions + rules) plus the answer take the rest. ~24k chars ~= 6k tokens
# leaves comfortable headroom. Only a couple of entries in the whole corpus exceed this;
# they are truncated to fit and logged, never dropped silently.
ENTRY_CHAR_BUDGET = 24000


def load_labels(table: str) -> list[dict]:
    """Active rows of a label list ('themes' or 'emotions') as id/slug/name/definition.

    The id rides along so the writer can fill the join table without a second lookup.
    """
    if table not in ("themes", "emotions"):
        raise ValueError(f"Unknown label table: {table!r}")
    con = connect()
    try:
        rows = con.execute(
            f"SELECT id, slug, name, definition FROM {table} "
            "WHERE status = 'active' ORDER BY id"
        ).fetchall()
    finally:
        con.close()
    return [dict(r) for r in rows]


def _format_labels(labels: list[dict]) -> str:
    return "\n".join(f"- {l['slug']} ({l['name']}) : {l['definition']}" for l in labels)


def theme_system(themes: list[dict]) -> str:
    """System prompt for the themes call. Selective: only central subjects."""
    return (
        "Tu es un outil de classification d'entrées de journal personnel en français. "
        "Tu identifies les THÈMES d'une entrée : ce dont elle parle vraiment.\n\n"
        "Règles :\n"
        "- Choisis UNIQUEMENT des 'slug' exacts de la liste ci-dessous ; n'invente rien.\n"
        "- Un thème est le SUJET de l'entrée, pas une émotion ni une façon d'écrire.\n"
        "- Reste sélectif : garde seulement les sujets centraux. N'ajoute pas un thème pour "
        "un détail ou une réflexion de passage. En cas de doute, ne le mets pas.\n"
        "- La liste peut être vide si aucun thème ne correspond vraiment.\n\n"
        "THÈMES POSSIBLES :\n" + _format_labels(themes) + "\n\n"
        'Réponds en JSON, exactement : {"themes": ["slug", ...]}'
    )


def emotion_system(emotions: list[dict]) -> str:
    """System prompt for the emotions call. Inclusive, with a coarse intensity per emotion."""
    return (
        "Tu es un outil de classification d'entrées de journal personnel en français. "
        "Tu identifies les ÉMOTIONS ressenties dans une entrée.\n\n"
        "Règles :\n"
        "- Choisis UNIQUEMENT des 'slug' exacts de la liste ci-dessous ; n'invente rien.\n"
        "- Retiens toutes les émotions clairement présentes, y compris celles exprimées de "
        "façon implicite par les souvenirs, les images, le ton ou le rythme, pas seulement "
        "par un mot d'émotion explicite.\n"
        "- Une émotion est un état ressenti, jamais un sujet ni une notion : le temps, un "
        "lieu ou une personne ne sont pas des émotions.\n"
        "- Pour chaque émotion, donne une intensité : \"légère\", \"modérée\" ou \"forte\".\n"
        "- La liste peut être vide si aucune émotion ne se dégage vraiment.\n\n"
        "ÉMOTIONS POSSIBLES :\n" + _format_labels(emotions) + "\n\n"
        "Réponds en JSON, exactement : "
        '{"emotions": [{"slug": "slug", "intensite": "légère|modérée|forte"}, ...]}'
    )


def _fold(text: str) -> str:
    """Lowercase and strip accents, so 'Modérée' and 'moderee' compare equal."""
    stripped = unicodedata.normalize("NFKD", text)
    stripped = "".join(c for c in stripped if not unicodedata.combining(c))
    return stripped.strip().lower()


def build_resolver(labels: list[dict]) -> dict[str, str]:
    """Map a folded token to its slug, accepting either the slug or the French name.

    The model is asked for slugs but sometimes returns the French `name` ('nostalgie' for
    `nostalgia`, 'habitudes' for `habits`) or a differently-cased slug. Both resolve to the
    real slug; a token that matches neither is a genuine off-list invention.
    """
    resolver: dict[str, str] = {}
    for l in labels:
        resolver[_fold(l["slug"])] = l["slug"]
        resolver[_fold(l["name"])] = l["slug"]
    return resolver


def _fit(content: str) -> tuple[str, bool]:
    """Trim the entry to the char budget. Returns (text, was_truncated)."""
    if len(content) <= ENTRY_CHAR_BUDGET:
        return content, False
    return content[:ENTRY_CHAR_BUDGET], True


def classify_themes(
    text: str, system: str, resolver: dict[str, str], model: str
) -> tuple[list[str], list[str]]:
    """Return (known slugs, off-list tokens) for the entry's themes."""
    reply = chat(system, text, model=model, fmt="json")
    picked = json.loads(reply).get("themes") or []
    known, unknown = [], []
    seen: set[str] = set()
    for raw in picked:
        token = str(raw).strip()
        slug = resolver.get(_fold(token))
        if slug is None:
            unknown.append(token)
            continue
        if slug not in seen:
            seen.add(slug)
            known.append(slug)
    return known, unknown


def classify_emotions(
    text: str, system: str, resolver: dict[str, str], model: str
) -> tuple[list[tuple[str, float]], list[str]]:
    """Return ([(slug, intensity), ...], off-list tokens) for the entry's emotions."""
    reply = chat(system, text, model=model, fmt="json")
    picked = json.loads(reply).get("emotions") or []
    known, unknown = [], []
    seen: set[str] = set()
    for item in picked:
        if isinstance(item, dict):
            token = str(item.get("slug", "")).strip()
            intensity = INTENSITY.get(_fold(str(item.get("intensite", ""))), DEFAULT_INTENSITY)
        else:  # a bare slug string, if the model ignores the shape
            token = str(item).strip()
            intensity = DEFAULT_INTENSITY
        if not token:
            continue
        slug = resolver.get(_fold(token))
        if slug is None:
            unknown.append(token)
            continue
        if slug not in seen:
            seen.add(slug)
            known.append((slug, intensity))
    return known, unknown


def _spread(items: list, k: int) -> list:
    """Evenly-spaced pick of k items, preserving the input order (spread, not random)."""
    if k >= len(items):
        return items
    step = len(items) / k
    return [items[int(i * step)] for i in range(k)]


def stratified_sample(rows: list[dict], n: int) -> list[dict]:
    """A spread of ~n entries across entry type and, within each, entry length.

    Deterministic (no randomness), so re-running --sample shows the same entries while you
    tune the prompts. Sorting each type bucket by length before spreading guarantees both
    short and long entries appear; era comes along incidentally.
    """
    if n >= len(rows):
        return rows
    buckets: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        buckets[r["type"]].append(r)
    total = len(rows)
    out: list[dict] = []
    for items in buckets.values():
        items.sort(key=lambda r: r["length"])
        k = max(1, round(n * len(items) / total))
        out.extend(_spread(items, k))
    return out


def select_entries(con, entry_id: int | None, sample: int | None, force: bool) -> list[dict]:
    """The entries this run will process, honouring resume/force and any sampling."""
    if entry_id is not None:
        where = "e.id = ?"
        params: tuple = (entry_id,)
    elif force:
        # Redo everything not yet reviewed by hand; reviewed entries are never touched.
        where, params = "e.tags_reviewed_at IS NULL", ()
    else:
        where, params = "e.tags_classified_at IS NULL", ()
    rows = con.execute(
        "SELECT e.id, e.date, e.content, t.slug AS type, length(e.content) AS length "
        "FROM entries e JOIN entry_types t ON t.id = e.entry_type_id "
        f"WHERE {where} ORDER BY e.date, e.id",
        params,
    ).fetchall()
    entries = [dict(r) for r in rows]
    if sample is not None:
        entries = stratified_sample(entries, sample)
    return entries


def write_tags(
    con,
    entry_id: int,
    theme_ids: list[int],
    emotion_rows: list[tuple[int, float]],
) -> None:
    """Replace this entry's model tags and stamp it classified, in one transaction.

    Only model-sourced rows are cleared, so a re-run never disturbs author tags. Reviewed
    entries are excluded upstream (select_entries), so this only ever runs on unreviewed ones.
    """
    con.execute("DELETE FROM entry_themes WHERE entry_id = ? AND source = 'model'", (entry_id,))
    con.execute("DELETE FROM entry_emotions WHERE entry_id = ? AND source = 'model'", (entry_id,))
    con.executemany(
        "INSERT INTO entry_themes (entry_id, theme_id, source) VALUES (?, ?, 'model')",
        [(entry_id, tid) for tid in theme_ids],
    )
    con.executemany(
        "INSERT INTO entry_emotions (entry_id, emotion_id, intensity, source) "
        "VALUES (?, ?, ?, 'model')",
        [(entry_id, eid, inten) for eid, inten in emotion_rows],
    )
    con.execute(
        "UPDATE entries SET tags_classified_at = CURRENT_TIMESTAMP WHERE id = ?", (entry_id,)
    )


def run(entries, themes, emotions, commit: bool, model: str, log) -> None:
    theme_id = {t["slug"]: t["id"] for t in themes}
    emotion_id = {e["slug"]: e["id"] for e in emotions}
    theme_sys = theme_system(themes)
    emotion_sys = emotion_system(emotions)
    theme_resolver = build_resolver(themes)
    emotion_resolver = build_resolver(emotions)

    con = connect() if commit else None
    off_list: dict[str, int] = defaultdict(int)
    truncated = 0
    try:
        for i, entry in enumerate(entries, 1):
            text, was_truncated = _fit(entry["content"])
            if was_truncated:
                truncated += 1
                log(f"  entrée {entry['id']} tronquée à {ENTRY_CHAR_BUDGET} car "
                    f"({entry['length']} car.) pour tenir dans le contexte.")
            try:
                theme_slugs, t_bad = classify_themes(text, theme_sys, theme_resolver, model)
                emo_pairs, e_bad = classify_emotions(text, emotion_sys, emotion_resolver, model)
            except OllamaError as exc:
                sys.exit(str(exc))  # server down: stop; resume picks up where we left off.
            except json.JSONDecodeError:
                log(f"  entrée {entry['id']} : réponse illisible, ignorée (réessai plus tard).")
                continue

            for slug in t_bad + e_bad:
                off_list[slug] += 1

            log(
                f"[{entry['date']}] #{entry['id']} ({entry['type']}, {entry['length']} car.)\n"
                f"  thèmes   : {', '.join(theme_slugs) or '(aucun)'}\n"
                f"  émotions : "
                + (", ".join(f"{s} ({inten})" for s, inten in emo_pairs) or "(aucune)")
            )

            if commit:
                write_tags(
                    con,
                    entry["id"],
                    [theme_id[s] for s in theme_slugs],
                    [(emotion_id[s], inten) for s, inten in emo_pairs],
                )
                con.commit()
            if i % 25 == 0:
                log(f"  ... {i}/{len(entries)}")
    finally:
        if con is not None:
            con.close()

    log("")
    log(f"Terminé : {len(entries)} entrée(s) traitée(s).")
    if truncated:
        log(f"{truncated} entrée(s) tronquée(s) pour tenir dans le contexte.")
    if off_list:
        summary = ", ".join(f"{slug} ×{n}" for slug, n in sorted(off_list.items()))
        log(f"Slugs hors liste ignorés (le modèle a inventé) : {summary}")
    if not commit:
        log("(dry run ; ajoute --commit pour écrire dans life.db)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Classify entries' themes and emotions into life.db.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--entry-id", type=int, help="classify a single entry by id")
    group.add_argument("--sample", type=int, help="a deterministic spread of N entries, for tuning")
    parser.add_argument(
        "--force",
        action="store_true",
        help="reclassify every entry not yet reviewed by hand (default: only unclassified)",
    )
    parser.add_argument("--commit", action="store_true", help="write to life.db (default: dry run)")
    parser.add_argument("--model", default=MODEL, help=f"Ollama model (default {MODEL})")
    args = parser.parse_args(argv)

    themes = load_labels("themes")
    emotions = load_labels("emotions")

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

    run(entries, themes, emotions, args.commit, args.model, print)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
