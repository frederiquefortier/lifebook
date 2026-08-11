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
    known, unknown, loose = classify_themes(TEXT, "sys", build_resolver(LABELS), "m")
    assert (known, unknown, loose) == (["work"], [], 0)


def test_themes_accept_the_v2_object_and_drop_the_citation(monkeypatch):
    _reply(monkeypatch, {"themes": [{"slug": "work", "citation": "Une journée au bureau"}]})
    known, unknown, loose = classify_themes(TEXT, "sys", build_resolver(LABELS), "m")
    assert (known, unknown, loose) == (["work"], [], 0)


def test_themes_count_a_citation_that_is_not_in_the_text(monkeypatch):
    _reply(monkeypatch, {"themes": [{"slug": "work", "citation": "réunion de crise"}]})
    known, _, loose = classify_themes(TEXT, "sys", build_resolver(LABELS), "m")
    assert known == ["work"]  # counted, never dropped, so the two runs stay comparable
    assert loose == 1


def test_citation_matching_ignores_case_and_accents(monkeypatch):
    _reply(monkeypatch, {"themes": [{"slug": "work", "citation": "UNE JOURNEE AU BUREAU"}]})
    _, _, loose = classify_themes(TEXT, "sys", build_resolver(LABELS), "m")
    assert loose == 0


def test_emotions_keep_intensity_alongside_the_citation(monkeypatch):
    _reply(monkeypatch, {"emotions": [
        {"slug": "joy", "intensite": "forte", "citation": "un fou rire avec Maya"}]})
    known, unknown, loose = classify_emotions(TEXT, "sys", build_resolver(LABELS), "m")
    assert (known, unknown, loose) == ([("joy", 1.0)], [], 0)


def test_off_list_slug_is_reported_not_counted_as_ungrounded(monkeypatch):
    _reply(monkeypatch, {"themes": [{"slug": "satisfaction", "citation": "inventé"}]})
    known, unknown, loose = classify_themes(TEXT, "sys", build_resolver(LABELS), "m")
    assert (known, unknown, loose) == ([], ["satisfaction"], 0)


def test_v3_pairs_plain_themes_with_evidence_cited_emotions():
    # The measured combination: quote grounding helped emotions and hurt themes.
    assert PROMPTS["v3"][0] is PROMPTS["v1"][0]
    assert PROMPTS["v3"][1] is PROMPTS["v2"][1]


def test_v3_is_the_default():
    from lifebook.nlp.classify import DEFAULT_PROMPTS
    assert DEFAULT_PROMPTS == "v3"


@pytest.mark.parametrize("version", ["v1", "v2", "v3"])
def test_both_prompt_versions_list_every_label(version):
    build_theme_sys, build_emotion_sys = PROMPTS[version]
    for text in (build_theme_sys(LABELS), build_emotion_sys(LABELS)):
        assert "work" in text and "joy" in text


def test_v2_asks_for_a_citation_and_forbids_a_default_theme():
    build_theme_sys, build_emotion_sys = PROMPTS["v2"]
    themes = build_theme_sys(LABELS)
    assert "citation" in themes and "par défaut" in themes
    assert "citation" in build_emotion_sys(LABELS)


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
