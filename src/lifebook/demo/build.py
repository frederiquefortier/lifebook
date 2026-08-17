"""Write the demo corpus to disk as real .docx and Notion .md files.

A .docx is a zip holding word/document.xml, so the minimum viable document is three XML
parts and no third-party dependency, matching the reader in ingest/docx.py.

One filename is written NFD (decomposed accents) on purpose, because that is how a file
copied off a Mac arrives, and the override that dates it is keyed NFC. Handling that gap is
the point of the fixture, so the builder must not normalize it away.
"""

from __future__ import annotations

import shutil
import unicodedata
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from . import corpus

DEMO_DIR = Path(__file__).resolve().parents[3] / "data" / "demo"
ASSETS = DEMO_DIR / "assets"
DRIVE_DIR = ASSETS / "drive"
NOTION_DIR = ASSETS / "notion"
OVERRIDES_PATH = DEMO_DIR / "date_overrides.toml"

NFD_FILENAMES = {"Lettre 10 - été.docx"}

_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""

_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

_W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def paragraphs_of(block: str) -> list[str]:
    """Split an authored block into .docx paragraphs (blank line = paragraph break)."""
    return [" ".join(p.split()) for p in block.strip().split("\n\n") if p.strip()]


def write_docx(path: Path, paragraphs: list[str]) -> None:
    body = "".join(
        f'<w:p><w:r><w:t xml:space="preserve">{escape(p)}</w:t></w:r></w:p>' for p in paragraphs
    )
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{_W_NS}"><w:body>{body}</w:body></w:document>'
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", _CONTENT_TYPES)
        archive.writestr("_rels/.rels", _RELS)
        archive.writestr("word/document.xml", document)


def build(clean: bool = True) -> tuple[int, int]:
    """Materialize the fixtures. Return (docx written, notion pages written)."""
    if clean and DEMO_DIR.exists():
        shutil.rmtree(DEMO_DIR)
    DRIVE_DIR.mkdir(parents=True, exist_ok=True)
    NOTION_DIR.mkdir(parents=True, exist_ok=True)

    for name, block in corpus.DRIVE:
        on_disk = unicodedata.normalize("NFD", name) if name in NFD_FILENAMES else name
        write_docx(DRIVE_DIR / on_disk, paragraphs_of(block))

    for name, text in corpus.NOTION:
        (NOTION_DIR / name).write_text(text, encoding="utf-8")

    OVERRIDES_PATH.write_text(corpus.OVERRIDES, encoding="utf-8")
    return len(corpus.DRIVE), len(corpus.NOTION)
