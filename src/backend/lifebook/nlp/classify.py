"""Tag every entry's themes and emotions with the local model, writing suggestions to life.db.

Runs fully local via Ollama; entry text never leaves the machine. Two calls per entry, on
purpose: themes are selective (the subjects the entry is about), emotions are inclusive
(every emotion the text carries, with a coarse intensity). The two jobs pull in opposite
directions, so keeping them apart stops one temperament from bleeding into the other.

Both calls pick only from the closed vocabulary in life.db, enforced by a JSON Schema sent
to Ollama: the slug and intensity are enums, so an off-list or unreadable answer cannot be
generated at all. The off-list counter stays as a check that the constraint held.
Each label must also quote the passage it rests on, and a quote that is not in the entry
takes the label down with it. Every written row is source='model', safe to replace on a
re-run. Resumable: an entry is done once tags_classified_at is stamped, even when it found
nothing. --force redoes entries not yet reviewed by hand.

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
from dataclasses import dataclass
from pathlib import Path

from lifebook.db import LOCAL_DIR, connect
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
REPORT_DIR = LOCAL_DIR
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


# Worked examples, on invented text. The first two answer with nothing: an empty list is
# the hardest behaviour to convey as a rule (ADR-012 forbids forcing a pick) and it anchors
# no label. The third shows a single label on a boundary nobody would argue with. A richer
# example teaches the opposite of "sélectif", and demonstrating a vague label manufactures
# the default-picking this is meant to stop.
_EX_EMPTY = "J'ai sorti les poubelles, puis relu mes courriels avant de me coucher."
_EX_ERRAND = "Passé au magasin chercher une lampe de poche et des piles pour le chalet."
_EX_ONE = "Trois jours à Lisbonne avec Maya. On a marché jusqu'au fleuve chaque matin."


def theme_system(themes: list[dict]) -> str:
    """Themes prompt that argues the empty answer positively, with two examples of it.

    Across v4 and v5 the count held at 2.2-2.3 themes per entry while individual labels
    moved around underneath: constraining `direction` sent the mass to `creativity`, and
    constraining that sent it on again. A 76-character entry was still given a theme. The
    model is not choosing wrongly so much as declining to choose nothing, so this states
    when nothing is the right answer instead of forbidding the labels one at a time.
    """
    return (
        "Tu es un outil de classification d'entrées de journal personnel en français. "
        "Tu identifies les THÈMES d'une entrée : ce dont elle parle vraiment.\n\n"
        "Règles :\n"
        "- Choisis UNIQUEMENT des 'slug' exacts de la liste ci-dessous.\n"
        "- Un thème est le SUJET de l'entrée : ce que l'entrée raconte, pas les mots "
        "qu'elle emploie ni la manière dont elle est écrite.\n"
        "- Un thème valide est central : l'entrée y revient, ou lui consacre un passage "
        "entier.\n"
        "- La liste vide est une bonne réponse, et c'est la bonne réponse la plus "
        "fréquente pour une entrée courte ou factuelle : une course, un repas, une tâche, "
        "une note de quelques lignes. Une journée ordinaire ne parle d'aucun thème.\n"
        "- Fie-toi à la définition du thème, pas à la ressemblance de son nom avec un mot "
        "de l'entrée.\n\n"
        "THÈMES POSSIBLES :\n" + _format_labels(themes) + "\n\n"
        "Exemples.\n"
        f"Entrée : « {_EX_EMPTY} »\n"
        'Réponse : {"themes": []}\n'
        f"Entrée : « {_EX_ERRAND} »\n"
        'Réponse : {"themes": []}\n'
        f"Entrée : « {_EX_ONE} »\n"
        'Réponse : {"themes": ["travel"]}\n\n'
        'Réponds en JSON, exactement : {"themes": ["slug", ...]}'
    )


def emotion_system(emotions: list[dict]) -> str:
    """Emotions prompt with the citation before the slug, plus two worked examples."""
    return (
        "Tu es un outil de classification d'entrées de journal personnel en français. "
        "Tu identifies les ÉMOTIONS ressenties dans une entrée.\n\n"
        "Règles :\n"
        "- Choisis UNIQUEMENT des 'slug' exacts de la liste ci-dessous.\n"
        "- Procède dans cet ordre : trouve d'abord un extrait de l'entrée (5 à 15 mots, "
        "recopié mot pour mot), puis nomme l'émotion que cet extrait porte.\n"
        "- Une émotion peut être implicite (ton, images, rythme), à condition qu'un passage "
        "précis la porte.\n"
        "- Une émotion est un état ressenti : le temps, un lieu ou une personne n'en sont "
        "pas.\n"
        "- Donne pour chacune une intensité : \"légère\", \"modérée\" ou \"forte\".\n"
        "- Une entrée peut ne dégager aucune émotion : réponds alors une liste vide.\n\n"
        "ÉMOTIONS POSSIBLES :\n" + _format_labels(emotions) + "\n\n"
        "Exemples.\n"
        f"Entrée : « {_EX_EMPTY} »\n"
        'Réponse : {"emotions": []}\n'
        f"Entrée : « {_EX_ONE} »\n"
        'Réponse : {"emotions": [{"citation": "On a marché jusqu\'au fleuve chaque matin", '
        '"slug": "serenity", "intensite": "modérée"}]}\n\n'
        "Réponds en JSON, exactement : "
        '{"emotions": [{"citation": "extrait exact", "slug": "slug", '
        '"intensite": "légère|modérée|forte"}, ...]}'
    )




# (slug, why it was flagged, the citation the model gave). Written to the review file so a
# rejection can be judged next to the entry it came from, and counted for the summary.
Note = tuple[str, str, str]


def _slug_of(raw) -> str:
    return str(raw.get("slug", "") if isinstance(raw, dict) else raw).strip()


def _citation_of(raw) -> str:
    return str(raw.get("citation", "")).strip() if isinstance(raw, dict) else ""


def _worth_noting(verdict: str, require_citation: bool) -> bool:
    # A missing citation is only a fault when one was asked for. Under a prompt that never
    # requested quotes (v1 themes), every label would otherwise be flagged 'absente' and
    # the counts would say nothing.
    if verdict == "exacte":
        return False
    return require_citation or verdict != "absente"


def build_schema(kind: str, labels: list[dict], cited: bool) -> dict:
    """JSON Schema for one call, for Ollama's `format` field.

    Two things this buys over fmt="json". The slug and intensity enums make an off-list or
    unreadable answer impossible instead of merely unlikely. And `citation` is declared
    first on purpose: the properties are generated in order, so the model has to commit to
    a passage from the entry before it names the label that passage carries, rather than
    picking a label and looking for a justification afterwards.
    """
    slugs = [x["slug"] for x in labels]
    if not cited and kind == "themes":
        item: dict = {"type": "string", "enum": slugs}
    else:
        properties: dict = {}
        if cited:
            properties["citation"] = {"type": "string"}
        properties["slug"] = {"type": "string", "enum": slugs}
        if kind == "emotions":
            properties["intensite"] = {"type": "string", "enum": list(INTENSITY_LABEL.values())}
        item = {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        }
    # No minItems: an entry that fits no label gets none, and the classifier is never
    # allowed to be forced into a pick (ADR-012).
    return {
        "type": "object",
        "properties": {kind: {"type": "array", "items": item}},
        "required": [kind],
        "additionalProperties": False,
    }


# Typographic variants the model swaps in when it copies a passage. French prose is full of
# ’ and …, and the seed definitions use them too, so a quote can be genuine and still miss a
# byte-for-byte test. Normalising these is what makes dropping a label safe.
_PUNCT = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "«": '"', "»": '"',
                        "–": "-", "—": "-", "…": "..."})


def _norm_quote(text: str) -> str:
    # Beyond fold(): collapse every whitespace run, so a quote copied across a line break
    # still matches, and level the typographic punctuation.
    folded = fold(text.translate(_PUNCT))
    return " ".join(folded.split()).strip(" .,;:!?\"'()[]-")


def _interior(quote: str) -> str:
    # The quote minus its first and last word. A model that mis-cut the edges of a real
    # passage still matches here; one that invented the passage does not.
    words = quote.split()
    return " ".join(words[1:-1]) if len(words) > 2 else ""


def grounding(raw, text: str) -> str:
    """How the citation behind a label relates to the entry: exacte, bordure, inventée, absente.

    `bordure` means the passage is real but the model mis-cut its edges, which is a
    different mistake from inventing it and is worth counting apart.
    """
    if not isinstance(raw, dict) or not raw.get("citation"):
        return "absente"
    quote = _norm_quote(str(raw["citation"]))
    haystack = _norm_quote(text)
    if quote and quote in haystack:
        return "exacte"
    inside = _interior(quote)
    if inside and inside in haystack:
        return "bordure"
    return "inventée"


def _fit(content: str) -> tuple[str, bool]:
    # Returns (text, was_truncated).
    if len(content) <= ENTRY_CHAR_BUDGET:
        return content, False
    return content[:ENTRY_CHAR_BUDGET], True


def classify_themes(
    text: str, system: str, valid: set[str], model: str,
    fmt: dict | None = None, require_citation: bool = False
) -> tuple[list[str], list[str], list[Note]]:
    """Return (known slugs, off-list tokens, notes) for the entry's themes.

    A note records a label whose citation was not an exact match; with require_citation
    the label is dropped rather than only counted. The schema constrains the slug to the
    vocabulary, so off-list tokens should never appear: any that do mean the constraint
    did not hold, which is a bug and not a model quirk.
    """
    reply = chat(system, text, model=model, fmt=fmt)
    picked = json.loads(reply).get("themes") or []
    known: list[str] = []
    unknown: list[str] = []
    notes: list[Note] = []
    seen: set[str] = set()
    for raw in picked:
        slug = _slug_of(raw)
        if slug not in valid:
            unknown.append(slug)
            continue
        if slug in seen:
            continue
        seen.add(slug)
        verdict = grounding(raw, text)
        if _worth_noting(verdict, require_citation):
            notes.append((slug, verdict, _citation_of(raw)))
            if require_citation:
                continue
        known.append(slug)
    return known, unknown, notes


def classify_emotions(
    text: str, system: str, valid: set[str], model: str,
    fmt: dict | None = None, require_citation: bool = False
) -> tuple[list[tuple[str, float]], list[str], list[Note]]:
    """Return ([(slug, intensity), ...], off-list tokens, notes). See classify_themes."""
    reply = chat(system, text, model=model, fmt=fmt)
    picked = json.loads(reply).get("emotions") or []
    known: list[tuple[str, float]] = []
    unknown: list[str] = []
    notes: list[Note] = []
    seen: set[str] = set()
    for item in picked:
        slug = _slug_of(item)
        if slug not in valid:
            unknown.append(slug)
            continue
        if slug in seen:
            continue
        seen.add(slug)
        verdict = grounding(item, text)
        if _worth_noting(verdict, require_citation):
            notes.append((slug, verdict, _citation_of(item)))
            if require_citation:
                continue
        named = fold(str(item.get("intensite", ""))) if isinstance(item, dict) else ""
        if named not in INTENSITY:
            # Counted apart from a real "modérée": the two are indistinguishable once
            # stored, so a prompt that stops eliciting an intensity would go unnoticed.
            notes.append((slug, "intensité absente", ""))
        known.append((slug, INTENSITY.get(named, DEFAULT_INTENSITY)))
    return known, unknown, notes


# Entry types that carry no autobiography, so themes and emotions do not apply. A fun fact
# is trivia the author copied down; tagging it invents a subject the entry never had.
# Asked for by id, an entry is still processed: an explicit request is never second-guessed.
UNTAGGED_TYPES = ("fun_fact",)


def select_entries(con, entry_id: int | None, sample: int | None, force: bool,
                   ids: list[int] | None = None) -> list[dict]:
    """The entries this run will process, honouring resume/force and any sampling.

    `ids` pins an exact set. --sample re-derives its spread from whatever is in the table,
    so any re-ingest reshuffles it and two runs stop being comparable; naming the ids is how
    a tuning comparison survives the corpus changing underneath it.
    """
    if ids:
        placeholders = ", ".join("?" for _ in ids)
        where = f"e.id IN ({placeholders})"
        params: tuple = tuple(ids)
    elif entry_id is not None:
        where = "e.id = ?"
        params = (entry_id,)
    elif force:
        # Redo everything not yet reviewed by hand; reviewed entries are never touched.
        where, params = "e.tags_reviewed_at IS NULL", ()
    else:
        where, params = "e.tags_classified_at IS NULL", ()
    if entry_id is None and not ids:
        holes = ", ".join("?" for _ in UNTAGGED_TYPES)
        where += f" AND t.slug NOT IN ({holes})"
        params = params + UNTAGGED_TYPES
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
                        only: str = "both", notes: list[Note] | None = None) -> None:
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
    # Rejections sit next to the prose they were drawn from, so "was this drop right?" is
    # answerable without opening a second file. Nothing leaves data/local.
    rejected = "; ".join(
        f"{slug} ({why} : « {quote} »)" if quote else f"{slug} ({why})"
        for slug, why, quote in notes or []
    ) or "(aucun rejet)"
    fh.write(
        f"\n---\n\n## #{entry['id']} · {entry['date']} · {entry['type']} · "
        f"{entry['length']} car.\n\n{entry['content'].strip()}\n\n"
        f"**Thèmes :** {themes}\n\n"
        f"**Émotions :** {emotions}\n\n"
        f"**Rejetées :** {rejected}"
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


@dataclass(frozen=True)
class Options:
    """The tuning knobs, grouped so run() keeps a readable signature."""

    only: str = "both"
    enforce: bool = True


# Only the emotions call asks the model to quote. Measured twice: requiring a quote for a
# theme pushes the vaguest one up rather than down, because finding a sentence about plans
# is never the hard part. Themes were fixed in the label definitions instead.
THEMES_CITE = False
EMOTIONS_CITE = True


def run(entries, themes, emotions, commit: bool, model: str, log, out: Path | None = None,
        opts: Options | None = None) -> None:
    opts = opts or Options()
    theme_id = {t["slug"]: t["id"] for t in themes}
    emotion_id = {e["slug"]: e["id"] for e in emotions}
    only = opts.only
    theme_sys = theme_system(themes)
    emotion_sys = emotion_system(emotions)
    theme_slugs_valid = set(theme_id)
    emotion_slugs_valid = set(emotion_id)
    theme_fmt = build_schema("themes", themes, THEMES_CITE)
    emotion_fmt = build_schema("emotions", emotions, EMOTIONS_CITE)

    con = connect() if commit else None
    report = _open_report(out, model, len(entries)) if out else None
    off_list: dict[str, int] = defaultdict(int)
    picked_counts: dict[str, int] = defaultdict(int)
    reasons: dict[str, int] = defaultdict(int)
    intensities: dict[float, int] = defaultdict(int)
    theme_counts: list[int] = []
    emotion_counts: list[int] = []
    truncated = 0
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
            notes: list[Note] = []
            try:
                if only != "emotions":
                    theme_slugs, t_bad, t_notes = classify_themes(
                        text, theme_sys, theme_slugs_valid, model, theme_fmt,
                        opts.enforce and THEMES_CITE)
                    notes += t_notes
                if only != "themes":
                    emo_pairs, e_bad, e_notes = classify_emotions(
                        text, emotion_sys, emotion_slugs_valid, model, emotion_fmt,
                        opts.enforce and EMOTIONS_CITE)
                    notes += e_notes
            except OllamaError as exc:
                sys.exit(str(exc))  # server down: stop; resume picks up where we left off.
            except json.JSONDecodeError:
                log(f"  entrée {entry['id']} : réponse illisible, ignorée (réessai plus tard).")
                continue

            for slug in t_bad + e_bad:
                off_list[slug] += 1
            for _, why, _ in notes:
                reasons[why] += 1
            for slug in theme_slugs:
                picked_counts[slug] += 1
            for slug, inten in emo_pairs:
                picked_counts[slug] += 1
                intensities[inten] += 1
            theme_counts.append(len(theme_slugs))
            emotion_counts.append(len(emo_pairs))
            if report is not None:
                _write_report_entry(report, entry, theme_slugs, emo_pairs, only, notes)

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
    verb = "retirée(s)" if opts.enforce else "signalée(s), gardée(s)"
    for why in ("inventée", "bordure", "absente", "intensité absente"):
        if reasons.get(why):
            log(f"Citation {why} : {reasons[why]} étiquette(s) {verb}.")
    if intensities:
        spread = ", ".join(
            f"{INTENSITY_LABEL.get(v, v)}:{n}" for v, n in sorted(intensities.items())
        )
        log(f"Intensités : {spread}")
    if picked_counts:
        # Per-slug frequency: a vague label acting as a default shows up here without
        # anyone having to read the entries.
        ranked = ", ".join(
            f"{slug} ×{n}" for slug, n in
            sorted(picked_counts.items(), key=lambda kv: (-kv[1], kv[0]))
        )
        log(f"Étiquettes retenues : {ranked}")
    if out is not None:
        log(f"Relecture écrite dans {out} (non lue par le code).")
    if truncated:
        log(f"{truncated} entrée(s) tronquée(s) pour tenir dans le contexte.")
    if off_list:
        # The schema makes the slug an enum, so this should always be empty. Anything here
        # means the constraint did not hold, which is a bug and not a model quirk.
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
    group.add_argument(
        "--ids",
        help="comma-separated entry ids: the exact same set every run, so a comparison "
             "survives a re-ingest reshuffling what --sample would pick",
    )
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
        "--keep-ungrounded",
        action="store_true",
        help="keep a label whose citation is not in the entry, counting it instead of "
             "dropping it (how the earlier recorded runs were measured)",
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
        pinned = [int(x) for x in args.ids.split(",") if x.strip()] if args.ids else None
        entries = select_entries(con, args.entry_id, args.sample, args.force, pinned)
    finally:
        con.close()

    opts = Options(only=args.only, enforce=not args.keep_ungrounded)
    print(f"Modèle : {args.model}"
          + ("" if opts.enforce else " · citations non vérifiées"))
    print(f"{len(entries)} entrée(s) à traiter"
          + (" [dry run]" if not args.commit else " [écriture]") + ".\n")
    if not entries:
        print("Rien à faire.")
        return 0

    # Flush every line: a full pass runs for hours, and a redirected stdout that is killed
    # part-way otherwise loses everything it had buffered.
    run(entries, themes, emotions, args.commit, args.model,
        lambda message: print(message, flush=True), out, opts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
