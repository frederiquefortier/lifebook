"""Tests for the review file and the tag-count summary.

The review file is the only place entry prose is written, so what matters is that it lands
where it was told, keeps the accents, and renders the intensity as the word the author
chose rather than the float the schema stores.
"""

from __future__ import annotations

import json

import pytest

from lifebook.nlp import classify
from lifebook.nlp.classify import (
    PROMPTS,
    REPORT_DIR,
    _distribution,
    _open_report,
    _write_report_entry,
    build_resolver,
    build_schema,
    classify_emotions,
    classify_themes,
    report_path,
)

LABELS = [
    {"id": 1, "slug": "work", "name": "Travail", "definition": "Emploi."},
    {"id": 2, "slug": "joy", "name": "Joie", "definition": "Bonheur."},
]
TEXT = "Une journée au bureau, puis un fou rire avec Maya."


def _reply(monkeypatch, payload):
    monkeypatch.setattr(classify, "chat", lambda *a, **k: json.dumps(payload))

ENTRY = {
    "id": 7,
    "date": "2021-03-04",
    "type": "journal",
    "length": 64,
    "content": "  Première ligne, déçue et fière.\n\nSecond paragraphe.  ",
}


def _report(tmp_path, *rows):
    path = tmp_path / "sub" / "review.md"
    fh = _open_report(path, "qwen2.5:7b", len(rows))
    for entry, themes, emotions in rows:
        _write_report_entry(fh, entry, themes, emotions)
    fh.close()
    return path.read_text(encoding="utf-8")


def test_report_creates_missing_parent(tmp_path):
    _report(tmp_path, (ENTRY, ["work"], []))
    assert (tmp_path / "sub" / "review.md").exists()


def test_report_keeps_accents_and_prose(tmp_path):
    text = _report(tmp_path, (ENTRY, ["work"], []))
    assert "Première ligne, déçue et fière." in text
    assert "Second paragraphe." in text


def test_report_renders_intensity_as_words(tmp_path):
    text = _report(tmp_path, (ENTRY, [], [("disappointment", 1.0), ("hope", 0.33)]))
    assert "disappointment (forte)" in text
    assert "hope (légère)" in text
    assert "0.33" not in text


def test_report_marks_empty_tags(tmp_path):
    text = _report(tmp_path, (ENTRY, [], []))
    assert "**Thèmes :** (aucun)" in text
    assert "**Émotions :** (aucune)" in text


def test_report_one_section_and_verdict_per_entry(tmp_path):
    text = _report(tmp_path, (ENTRY, ["work"], []), (dict(ENTRY, id=8), ["love"], []))
    assert text.count("**Verdict :**") == 2
    assert "## #7 · 2021-03-04 · journal · 64 car." in text
    assert "## #8 · " in text


def test_report_survives_an_unmapped_intensity(tmp_path):
    # DEFAULT_INTENSITY is one of the three, but a future value must not crash the writer.
    text = _report(tmp_path, (ENTRY, [], [("joy", 0.5)]))
    assert "joy (0.5)" in text


def test_themes_accept_the_v1_bare_string(monkeypatch):
    _reply(monkeypatch, {"themes": ["work"]})
    known, unknown, notes = classify_themes(TEXT, "sys", build_resolver(LABELS), "m")
    # No citation was asked for, so a missing one is not a fault worth noting.
    assert (known, unknown, notes) == (["work"], [], [])


def test_themes_accept_the_v2_object_and_drop_the_citation(monkeypatch):
    _reply(monkeypatch, {"themes": [{"slug": "work", "citation": "Une journée au bureau"}]})
    known, unknown, notes = classify_themes(TEXT, "sys", build_resolver(LABELS), "m")
    assert (known, unknown, notes) == (["work"], [], [])


def test_themes_count_a_citation_that_is_not_in_the_text(monkeypatch):
    _reply(monkeypatch, {"themes": [{"slug": "work", "citation": "réunion de crise"}]})
    known, _, notes = classify_themes(TEXT, "sys", build_resolver(LABELS), "m")
    assert known == ["work"]  # counted, not dropped, unless enforcement is asked for
    assert notes == [("work", "inventée", "réunion de crise")]


def test_themes_drop_an_invented_citation_when_it_is_required(monkeypatch):
    _reply(monkeypatch, {"themes": [{"slug": "work", "citation": "réunion de crise"}]})
    known, _, notes = classify_themes(
        TEXT, "sys", build_resolver(LABELS), "m", require_citation=True)
    assert known == []
    assert notes == [("work", "inventée", "réunion de crise")]


def test_a_missing_citation_only_drops_when_one_was_required(monkeypatch):
    _reply(monkeypatch, {"themes": [{"slug": "work"}]})
    kept, _, _ = classify_themes(TEXT, "sys", build_resolver(LABELS), "m")
    dropped, _, notes = classify_themes(
        TEXT, "sys", build_resolver(LABELS), "m", require_citation=True)
    assert kept == ["work"]
    assert dropped == []
    assert notes == [("work", "absente", "")]


def test_citation_matching_ignores_case_and_accents(monkeypatch):
    _reply(monkeypatch, {"themes": [{"slug": "work", "citation": "UNE JOURNEE AU BUREAU"}]})
    _, _, notes = classify_themes(TEXT, "sys", build_resolver(LABELS), "m")
    assert notes == []


def test_citation_matching_survives_a_line_break_and_a_curly_apostrophe(monkeypatch):
    text = "On s'est levés tôt,\n   puis on a marché longtemps."
    _reply(monkeypatch, {"themes": [{"slug": "work", "citation": "On s’est levés tôt, puis on a"}]})
    _, _, notes = classify_themes(text, "sys", build_resolver(LABELS), "m")
    assert notes == []


def test_a_quote_with_mis_cut_edges_counts_as_bordure(monkeypatch):
    # The passage is real; the model just took a word too many at each end.
    _reply(monkeypatch, {"themes": [
        {"slug": "work", "citation": "Hier une journée au bureau demain"}]})
    _, _, notes = classify_themes(TEXT, "sys", build_resolver(LABELS), "m")
    assert [why for _, why, _ in notes] == ["bordure"]


def test_emotions_keep_intensity_alongside_the_citation(monkeypatch):
    _reply(monkeypatch, {"emotions": [
        {"slug": "joy", "intensite": "forte", "citation": "un fou rire avec Maya"}]})
    known, unknown, notes = classify_emotions(TEXT, "sys", build_resolver(LABELS), "m")
    assert (known, unknown, notes) == ([("joy", 1.0)], [], [])


def test_a_defaulted_intensity_is_counted_apart_from_a_real_moderee(monkeypatch):
    _reply(monkeypatch, {"emotions": [
        {"slug": "joy", "citation": "un fou rire avec Maya"}]})
    known, _, notes = classify_emotions(TEXT, "sys", build_resolver(LABELS), "m")
    assert known == [("joy", 0.66)]  # stored the same as a real "modérée"
    assert notes == [("joy", "intensité absente", "")]


def test_off_list_slug_is_reported_not_counted_as_ungrounded(monkeypatch):
    _reply(monkeypatch, {"themes": [{"slug": "satisfaction", "citation": "inventé"}]})
    known, unknown, notes = classify_themes(TEXT, "sys", build_resolver(LABELS), "m")
    assert (known, unknown, notes) == ([], ["satisfaction"], [])


def test_v3_pairs_plain_themes_with_evidence_cited_emotions():
    # The measured combination: quote grounding helped emotions and hurt themes.
    assert PROMPTS["v3"][0] is PROMPTS["v1"][0]
    assert PROMPTS["v3"][1] is PROMPTS["v2"][1]


def test_v6_is_the_default():
    from lifebook.nlp.classify import DEFAULT_PROMPTS
    assert DEFAULT_PROMPTS == "v6"


def test_v5_pairs_uncited_themes_with_v4_emotions():
    # Requiring a quote for a theme pushed `direction` to 13 under v2 and again under v4.
    # The rule stays where it works, on emotions.
    from lifebook.nlp.classify import CITES, emotion_system_v4, theme_system_v5
    assert PROMPTS["v5"] == (theme_system_v5, emotion_system_v4)
    assert theme_system_v5 not in CITES
    assert emotion_system_v4 in CITES


def test_every_theme_definition_reaches_the_model_positively():
    # Measured: the model ignored 'Pas...' and 'Ne s'applique pas' clauses entirely, and a
    # definition that only says what a theme is not gives it nothing to match on.
    import csv
    from pathlib import Path
    forbidden = ("ne s'applique", "pas le fait", "pas la manière", "pas les décisions")
    with Path("data/seed/themes.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert rows, "seed list not found"
    offenders = [r["slug"] for r in rows
                 if any(bad in r["definition"].lower() for bad in forbidden)]
    assert offenders == []


def test_v7_demonstrates_the_boundaries_the_definitions_could_not_fix():
    # Three rewrites of the `creativity` gloss moved nothing. These pairs show the model
    # the boundary instead of describing it: consuming art is leisure, cooking is nothing,
    # and making something is still creativity so the label does not simply vanish.
    from lifebook.nlp.classify import _THEME_EXAMPLES
    answers = {tuple(a) for _, a in _THEME_EXAMPLES}
    assert () in answers                # an entry with no theme at all
    assert ("leisure",) in answers      # watching a series, visiting a museum
    assert ("creativity",) in answers   # writing your own pages
    empty = [text for text, a in _THEME_EXAMPLES if not a]
    assert len(empty) >= 3
    assert any("recette" in text for text in empty)  # cooking answers with nothing


def test_v7_examples_render_as_the_json_shape_asked_for():
    text = PROMPTS["v7"][0](LABELS)
    assert '{"themes": []}' in text
    assert '{"themes": ["leisure"]}' in text
    assert '{"themes": ["creativity"]}' in text


def test_v6_states_the_empty_answer_and_shows_it_twice():
    text = PROMPTS["v6"][0](LABELS)
    assert "La liste vide est une bonne réponse" in text
    assert text.count('{"themes": []}') == 2


def test_v5_theme_prompt_asks_for_bare_slugs():
    text = PROMPTS["v5"][0](LABELS)
    assert "citation" not in text
    assert '{"themes": ["slug", ...]}' in text
    assert '{"themes": []}' in text


def test_v4_puts_the_citation_before_the_slug_on_both_calls():
    # Under a schema the properties generate in order, so the model has to find the passage
    # before it names the label. The prompt shows the same order as the schema.
    for build in PROMPTS["v4"]:
        text = build(LABELS)
        assert text.index('"citation"') < text.index('"slug"')


def test_v4_shows_an_empty_answer_before_any_labelled_one():
    for build in PROMPTS["v4"]:
        text = build(LABELS)
        empty = text.index('": []}')
        assert empty < text.index('"citation": "')


@pytest.mark.parametrize("version", ["v1", "v2", "v3", "v4", "v5", "v6", "v7"])
def test_both_prompt_versions_list_every_label(version):
    build_theme_sys, build_emotion_sys = PROMPTS[version]
    for text in (build_theme_sys(LABELS), build_emotion_sys(LABELS)):
        assert "work" in text and "joy" in text


def test_v2_asks_for_a_citation_and_forbids_a_default_theme():
    build_theme_sys, build_emotion_sys = PROMPTS["v2"]
    themes = build_theme_sys(LABELS)
    assert "citation" in themes and "par défaut" in themes
    assert "citation" in build_emotion_sys(LABELS)


def test_schema_pins_the_slug_to_the_label_list():
    schema = build_schema("themes", LABELS, cited=True)
    item = schema["properties"]["themes"]["items"]
    assert item["properties"]["slug"]["enum"] == ["work", "joy"]
    assert item["additionalProperties"] is False


def test_schema_declares_the_citation_before_the_slug():
    # Property order is generation order, so this is the citation-first rule made mechanical.
    item = build_schema("emotions", LABELS, cited=True)["properties"]["emotions"]["items"]
    assert list(item["properties"]) == ["citation", "slug", "intensite"]
    assert item["required"] == ["citation", "slug", "intensite"]


def test_schema_pins_the_three_intensity_words():
    item = build_schema("emotions", LABELS, cited=True)["properties"]["emotions"]["items"]
    assert item["properties"]["intensite"]["enum"] == ["légère", "modérée", "forte"]


def test_schema_allows_an_empty_answer():
    # ADR-012: an entry that fits no label gets none, so nothing may impose a minimum.
    for kind, cited in (("themes", False), ("themes", True), ("emotions", True)):
        array = build_schema(kind, LABELS, cited)["properties"][kind]
        assert "minItems" not in array


def test_uncited_theme_schema_is_a_plain_slug_list():
    array = build_schema("themes", LABELS, cited=False)["properties"]["themes"]
    assert array["items"] == {"type": "string", "enum": ["work", "joy"]}


def test_report_lists_a_rejected_label_with_its_reason(tmp_path):
    path = tmp_path / "r.md"
    fh = _open_report(path, "m", 1)
    _write_report_entry(fh, ENTRY, [], [], notes=[("direction", "inventée", "un cap à tenir")])
    fh.close()
    text = path.read_text(encoding="utf-8")
    assert "**Rejetées :** direction (inventée : « un cap à tenir »)" in text


def test_report_marks_a_dimension_that_was_not_asked_for(tmp_path):
    path = tmp_path / "r.md"
    fh = _open_report(path, "m", 1)
    _write_report_entry(fh, ENTRY, ["work"], [], only="themes")
    fh.close()
    text = path.read_text(encoding="utf-8")
    assert "**Émotions :** (non demandé)" in text
    assert "(aucune)" not in text  # not asked for must never read as found nothing


def test_report_marks_themes_not_asked_for(tmp_path):
    path = tmp_path / "r.md"
    fh = _open_report(path, "m", 1)
    _write_report_entry(fh, ENTRY, [], [("joy", 1.0)], only="emotions")
    fh.close()
    text = path.read_text(encoding="utf-8")
    assert "**Thèmes :** (non demandé)" in text
    assert "(aucun)" not in text


def test_only_with_commit_is_refused():
    # A one-sided pass would clear the other dimension's model rows; see write_tags.
    with pytest.raises(SystemExit):
        classify.main(["--only", "themes", "--commit"])


def test_distribution_reports_mean_and_shape():
    assert _distribution([2, 2, 3, 0]) == "moyenne 1.8 (par entrée: 0:1, 2:2, 3:1)"


def test_distribution_handles_no_entries():
    assert _distribution([]) == "0"


def test_report_path_stays_out_of_git():
    # data/local is gitignored and holds the corpus; the report carries entry prose.
    assert REPORT_DIR.parts[:2] == ("data", "local")
    assert report_path("baseline") == REPORT_DIR / "classify_baseline.md"


@pytest.mark.parametrize(
    "stem",
    ["../escape", "sub/escape", "sub\\escape", "..", ".", "", "/tmp/escape"],
)
def test_report_path_refuses_to_leave_its_directory(stem):
    # A stem that resolves anywhere else would put entry prose outside data/local.
    with pytest.raises(ValueError):
        report_path(stem)
