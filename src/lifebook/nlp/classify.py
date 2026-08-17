"""Tag every entry's themes and emotions with the local model, writing suggestions to life.db.

Runs fully local via Ollama; entry text never leaves the machine. Two calls per entry, on
purpose: themes are selective (the subjects the entry is about), emotions are inclusive
(every emotion the text carries, with a coarse intensity). The two jobs pull in opposite
directions, so keeping them apart stops one temperament from bleeding into the other.

Both calls pick only from the closed vocabulary in life.db; off-list answers are dropped and
counted. Every written row is source='model', safe to replace on a re-run. Resumable: an
entry is done once tags_classified_at is stamped, even when it found nothing. --force redoes
entries not yet reviewed by hand.

    uv run python -m lifebook.nlp.classify --sample 30 --out  # tune on a spread, dry run
    uv run python -m lifebook.nlp.classify --commit           # full pass, resumable
    uv run python -m lifebook.nlp.classify --force --commit   # redo all unreviewed entries

--out writes a review file pairing each entry with the tags it got, for reading and grading
by hand. It lands in data/local, which is out of Git and out of reach of the assistant, so
the prose stays on this machine. Nothing on stdout ever carries entry text.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from lifebook.db import connect
from lifebook.nlp.common import fold, stratified_sample
from lifebook.nlp.ollama import MODEL, OllamaError, chat

# Coarse, named intensity is more reliable from a small model than a free 0..1 float, and
# maps cleanly onto entry_emotions.intensity. Keys are compared accent- and case-folded.
INTENSITY = {"legere": 0.33, "moderee": 0.66, "forte": 1.0}
DEFAULT_INTENSITY = 0.66  # when the model names an emotion but not a usable intensity
INTENSITY_LABEL = {0.33: "légère", 0.66: "modérée", 1.0: "forte"}

# The review file carries entry prose, so the caller names it but never places it: --out
# takes a stem, and the directory is fixed here. A caller that could pass a path could put
# the corpus anywhere, which is the one thing this file must not allow. data/local is out of
# Git and holds the rest of the corpus.
REPORT_DIR = Path("data/local")
DEFAULT_REPORT_STEM = "review"


def report_path(stem: str) -> Path:
    """Resolve an --out stem to its file under REPORT_DIR."""
    if not stem or any(c in stem for c in "/\\") or stem.strip(".") != stem:
        raise ValueError(
            f"--out prend un nom simple, pas un chemin : {stem!r}. "
            f"Le fichier est toujours écrit dans {REPORT_DIR}."
        )
    return REPORT_DIR / f"classify_{stem}.md"

# Char budget for the entry text in one call. num_ctx is 8192 tokens; the emotions system
# prompt (35 definitions + rules) plus the answer take the rest. ~24k chars ~= 6k tokens
# leaves comfortable headroom. Only a couple of entries in the whole corpus exceed this;
# they are truncated to fit and logged, never dropped silently.
ENTRY_CHAR_BUDGET = 24000


def load_labels(table: str) -> list[dict]:
    """Active rows of a label list as id/slug/name/definition."""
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
    return "\n".join(f"- {x['slug']} ({x['name']}) : {x['definition']}" for x in labels)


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


def theme_system_v2(themes: list[dict]) -> str:
    """Themes prompt that makes the model cite the passage carrying each theme.

    v1 let `direction` stand in whenever nothing else fit (11 entries in 31, on a restaurant
    meal and a walk in the woods among them). A theme you have to quote for is one you
    cannot pick by default.
    """
    return (
        "Tu es un outil de classification d'entrées de journal personnel en français. "
        "Tu identifies les THÈMES d'une entrée : ce dont elle parle vraiment.\n\n"
        "Règles :\n"
        "- Choisis UNIQUEMENT des 'slug' exacts de la liste ci-dessous ; n'invente rien.\n"
        "- Un thème est le SUJET de l'entrée, pas une émotion ni une façon d'écrire.\n"
        "- Pour CHAQUE thème, recopie mot pour mot un court extrait de l'entrée (5 à 15 mots) "
        "qui le porte. L'extrait doit apparaître tel quel dans le texte.\n"
        "- Si tu ne peux pas citer d'extrait, le thème ne s'applique pas : ne le mets pas.\n"
        "- N'utilise JAMAIS un thème par défaut parce qu'aucun autre ne convient. Une entrée "
        "peut ne parler d'aucun de ces thèmes ; dans ce cas réponds une liste vide.\n"
        "- Un sujet nommé dans l'entrée compte, même s'il n'occupe qu'un paragraphe.\n\n"
        "THÈMES POSSIBLES :\n" + _format_labels(themes) + "\n\n"
        "Réponds en JSON, exactement : "
        '{"themes": [{"slug": "slug", "citation": "extrait exact"}, ...]}'
    )


def emotion_system_v2(emotions: list[dict]) -> str:
    """Emotions prompt with the same evidence rule, aimed at the long tail.

    v1 put 12 emotions on one rafting entry, including `boredom` and `powerlessness`.
    Neither has a passage behind it, so requiring one should collapse the tail.
    """
    return (
        "Tu es un outil de classification d'entrées de journal personnel en français. "
        "Tu identifies les ÉMOTIONS ressenties dans une entrée.\n\n"
        "Règles :\n"
        "- Choisis UNIQUEMENT des 'slug' exacts de la liste ci-dessous ; n'invente rien.\n"
        "- Pour CHAQUE émotion, recopie mot pour mot un court extrait de l'entrée (5 à 15 "
        "mots) qui la porte. L'extrait doit apparaître tel quel dans le texte.\n"
        "- Si tu ne peux pas citer d'extrait, l'émotion n'est pas là : ne la mets pas. "
        "N'ajoute pas une émotion parce qu'elle ressemble à une autre déjà retenue.\n"
        "- Une émotion peut être implicite (ton, images, rythme), mais il faut quand même "
        "pouvoir montrer le passage qui la porte.\n"
        "- Une émotion est un état ressenti, jamais un sujet ni une notion : le temps, un "
        "lieu ou une personne ne sont pas des émotions.\n"
        "- Pour chaque émotion, donne une intensité : \"légère\", \"modérée\" ou \"forte\".\n"
        "- La liste peut être vide si aucune émotion ne se dégage vraiment.\n\n"
        "ÉMOTIONS POSSIBLES :\n" + _format_labels(emotions) + "\n\n"
        "Réponds en JSON, exactement : "
        '{"emotions": [{"slug": "slug", "intensite": "légère|modérée|forte", '
        '"citation": "extrait exact"}, ...]}'
    )


# The two calls are independent, so the versions mix freely. v3 is what measurement chose:
# quote grounding cut emotions from 4.2 to 3.2 per entry and collapsed a 12-emotion entry to
# 7 without losing its `excitement`, while the same rule on themes pushed `direction` the
# wrong way (8 -> 13). Themes were fixed in the label definitions instead, not in the prompt.
PROMPTS = {
    "v1": (theme_system, emotion_system),
    "v2": (theme_system_v2, emotion_system_v2),
    "v3": (theme_system, emotion_system_v2),
}
DEFAULT_PROMPTS = "v3"


def _slug_of(raw) -> str:
    return str(raw.get("slug", "") if isinstance(raw, dict) else raw).strip()


def _grounded(raw, text: str) -> bool:
    # A citation the model made up is worse than no citation: it means the evidence rule
    # bought nothing. Counted, never used to drop a label, so the two runs stay comparable.
    if not isinstance(raw, dict) or not raw.get("citation"):
        return True
    return fold(str(raw["citation"])) in fold(text)


def build_resolver(labels: list[dict]) -> dict[str, str]:
    """Map a folded token to its slug, accepting either the slug or the French name.

    The model is asked for slugs but sometimes returns the French `name` ('nostalgie' for
    `nostalgia`, 'habitudes' for `habits`) or a differently-cased slug. Both resolve to the
    real slug; a token that matches neither is a genuine off-list invention.
    """
    resolver: dict[str, str] = {}
    for label in labels:
        resolver[fold(label["slug"])] = label["slug"]
        resolver[fold(label["name"])] = label["slug"]
    return resolver


def _fit(content: str) -> tuple[str, bool]:
    # Returns (text, was_truncated).
    if len(content) <= ENTRY_CHAR_BUDGET:
        return content, False
    return content[:ENTRY_CHAR_BUDGET], True


def classify_themes(
    text: str, system: str, resolver: dict[str, str], model: str
) -> tuple[list[str], list[str], int]:
    """Return (known slugs, off-list tokens, ungrounded count) for the entry's themes."""
    reply = chat(system, text, model=model, fmt="json")
    picked = json.loads(reply).get("themes") or []
    known: list[str] = []
    unknown: list[str] = []
    ungrounded = 0
    seen: set[str] = set()
    for raw in picked:
        token = _slug_of(raw)
        slug = resolver.get(fold(token))
        if slug is None:
            unknown.append(token)
            continue
        if slug not in seen:
            seen.add(slug)
            known.append(slug)
            if not _grounded(raw, text):
                ungrounded += 1
    return known, unknown, ungrounded


def classify_emotions(
    text: str, system: str, resolver: dict[str, str], model: str
) -> tuple[list[tuple[str, float]], list[str], int]:
    """Return ([(slug, intensity), ...], off-list tokens, ungrounded count)."""
    reply = chat(system, text, model=model, fmt="json")
    picked = json.loads(reply).get("emotions") or []
    known: list[tuple[str, float]] = []
    unknown: list[str] = []
    ungrounded = 0
    seen: set[str] = set()
    for item in picked:
        if isinstance(item, dict):
            intensity = INTENSITY.get(fold(str(item.get("intensite", ""))), DEFAULT_INTENSITY)
        else:  # a bare slug string, if the model ignores the shape
            intensity = DEFAULT_INTENSITY
        token = _slug_of(item)
        if not token:
            continue
        slug = resolver.get(fold(token))
        if slug is None:
            unknown.append(token)
            continue
        if slug not in seen:
            seen.add(slug)
            known.append((slug, intensity))
            if not _grounded(item, text):
                ungrounded += 1
    return known, unknown, ungrounded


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


def _open_report(path: Path, model: str, count: int):
    path.parent.mkdir(parents=True, exist_ok=True)
    fh = path.open("w", encoding="utf-8")
    fh.write(
        f"# Relecture du classement\n\n"
        f"Modèle : `{model}` · {count} entrée(s).\n\n"
        "Une entrée par section : le texte, puis ce que le modèle a proposé. Corrige à la "
        "main sous *Verdict* (thème de trop, thème manquant, émotion inventée, intensité "
        "fausse). Ce fichier n'est jamais relu par le code, il est là pour être lu.\n"
    )
    return fh


def _write_report_entry(fh, entry: dict, theme_slugs: list[str], emo_pairs,
                        only: str = "both") -> None:
    # A dimension that was not asked for reads as "(non demandé)", never as "(aucun)", so a
    # --only run cannot be misread as the model finding nothing.
    themes = ", ".join(theme_slugs) or "(aucun)"
    emotions = ", ".join(
        f"{slug} ({INTENSITY_LABEL.get(inten, inten)})" for slug, inten in emo_pairs
    ) or "(aucune)"
    if only == "themes":
        emotions = "(non demandé)"
    elif only == "emotions":
        themes = "(non demandé)"
    fh.write(
        f"\n---\n\n## #{entry['id']} · {entry['date']} · {entry['type']} · "
        f"{entry['length']} car.\n\n{entry['content'].strip()}\n\n"
        f"**Thèmes :** {themes}\n\n"
        f"**Émotions :** {emotions}"
        "\n\n**Verdict :**\n"
    )
    fh.flush()  # a full pass runs for hours; the file stays readable while it does


def _distribution(counts: list[int]) -> str:
    # Mean plus a histogram, the shape that shows over-tagging. No entry text involved.
    if not counts:
        return "0"
    mean = sum(counts) / len(counts)
    hist = ", ".join(f"{n}:{c}" for n, c in sorted(Counter(counts).items()))
    return f"moyenne {mean:.1f} (par entrée: {hist})"


def run(entries, themes, emotions, commit: bool, model: str, log, out: Path | None = None,
        prompts: str = DEFAULT_PROMPTS, only: str = "both") -> None:
    theme_id = {t["slug"]: t["id"] for t in themes}
    emotion_id = {e["slug"]: e["id"] for e in emotions}
    build_theme_sys, build_emotion_sys = PROMPTS[prompts]
    theme_sys = build_theme_sys(themes)
    emotion_sys = build_emotion_sys(emotions)
    theme_resolver = build_resolver(themes)
    emotion_resolver = build_resolver(emotions)

    con = connect() if commit else None
    report = _open_report(out, model, len(entries)) if out else None
    off_list: dict[str, int] = defaultdict(int)
    theme_counts: list[int] = []
    emotion_counts: list[int] = []
    truncated = 0
    ungrounded = 0
    try:
        for i, entry in enumerate(entries, 1):
            text, was_truncated = _fit(entry["content"])
            if was_truncated:
                truncated += 1
                log(f"  entrée {entry['id']} tronquée à {ENTRY_CHAR_BUDGET} car "
                    f"({entry['length']} car.) pour tenir dans le contexte.")
            theme_slugs: list[str] = []
            emo_pairs: list[tuple[str, float]] = []
            t_bad: list[str] = []
            e_bad: list[str] = []
            t_loose = e_loose = 0
            try:
                if only != "emotions":
                    theme_slugs, t_bad, t_loose = classify_themes(
                        text, theme_sys, theme_resolver, model)
                if only != "themes":
                    emo_pairs, e_bad, e_loose = classify_emotions(
                        text, emotion_sys, emotion_resolver, model)
            except OllamaError as exc:
                sys.exit(str(exc))  # server down: stop; resume picks up where we left off.
            except json.JSONDecodeError:
                log(f"  entrée {entry['id']} : réponse illisible, ignorée (réessai plus tard).")
                continue

            for slug in t_bad + e_bad:
                off_list[slug] += 1
            ungrounded += t_loose + e_loose
            theme_counts.append(len(theme_slugs))
            emotion_counts.append(len(emo_pairs))
            if report is not None:
                _write_report_entry(report, entry, theme_slugs, emo_pairs, only)

            log(
                f"[{entry['date']}] #{entry['id']} ({entry['type']}, {entry['length']} car.)\n"
                f"  thèmes   : {', '.join(theme_slugs) or '(aucun)'}\n"
                f"  émotions : "
                + (", ".join(f"{s} ({inten})" for s, inten in emo_pairs) or "(aucune)")
            )

            if con is not None:  # opened only when commit is set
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
        if report is not None:
            report.close()

    log("")
    log(f"Terminé : {len(entries)} entrée(s) traitée(s).")
    log(f"Thèmes   : {_distribution(theme_counts)}")
    log(f"Émotions : {_distribution(emotion_counts)}")
    total_tags = sum(theme_counts) + sum(emotion_counts)
    if ungrounded:
        log(f"Citations introuvables dans le texte : {ungrounded}/{total_tags} étiquette(s).")
    if out is not None:
        log(f"Relecture écrite dans {out} (non lue par le code).")
    if truncated:
        log(f"{truncated} entrée(s) tronquée(s) pour tenir dans le contexte.")
    if off_list:
        summary = ", ".join(f"{slug} ×{n}" for slug, n in sorted(off_list.items()))
        log(f"Slugs hors liste ignorés (le modèle a inventé) : {summary}")
    if not commit:
        log("(dry run ; ajoute --commit pour écrire dans life.db)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Classify entries' themes and emotions into life.db."
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--entry-id", type=int, help="classify a single entry by id")
    group.add_argument("--sample", type=int, help="a deterministic spread of N entries, for tuning")
    parser.add_argument(
        "--force",
        action="store_true",
        help="reclassify every entry not yet reviewed by hand (default: only unclassified)",
    )
    parser.add_argument("--commit", action="store_true", help="write to life.db (default: dry run)")
    parser.add_argument(
        "--out",
        nargs="?",
        const=DEFAULT_REPORT_STEM,
        metavar="NOM",
        default=None,
        help=f"write a review file pairing each entry with its tags, as "
             f"{REPORT_DIR}/classify_NOM.md (default NOM={DEFAULT_REPORT_STEM})",
    )
    parser.add_argument(
        "--only",
        choices=("themes", "emotions", "both"),
        default="both",
        help="run a single call, halving the loop while tuning one dimension (default both)",
    )
    parser.add_argument(
        "--prompts",
        choices=sorted(PROMPTS),
        default=DEFAULT_PROMPTS,
        help="v1 original, v2 evidence-cited on both calls, v3 evidence-cited on emotions "
             f"only (default {DEFAULT_PROMPTS})",
    )
    parser.add_argument("--model", default=MODEL, help=f"Ollama model (default {MODEL})")
    args = parser.parse_args(argv)

    if args.only != "both" and args.commit:
        # write_tags clears both dimensions' model rows and stamps the entry classified, so a
        # one-sided pass would wipe the other dimension. --only is for tuning, dry run only.
        sys.exit("--only ne s'utilise pas avec --commit : la passe écraserait l'autre "
                 "dimension. Retire --commit, ou lance la passe complète.")

    try:
        out = report_path(args.out) if args.out else None
    except ValueError as exc:
        sys.exit(str(exc))

    themes = load_labels("themes")
    emotions = load_labels("emotions")

    con = connect()
    try:
        entries = select_entries(con, args.entry_id, args.sample, args.force)
    finally:
        con.close()

    print(f"Modèle : {args.model} · prompts {args.prompts}")
    print(f"{len(entries)} entrée(s) à traiter"
          + (" [dry run]" if not args.commit else " [écriture]") + ".\n")
    if not entries:
        print("Rien à faire.")
        return 0

    # Flush every line: a full pass runs for hours, and a redirected stdout that is killed
    # part-way otherwise loses everything it had buffered.
    run(entries, themes, emotions, args.commit, args.model,
        lambda message: print(message, flush=True), out, args.prompts, args.only)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
