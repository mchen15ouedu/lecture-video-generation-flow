"""Ingest: turn the Material (a PDF) into pages the agent can read and cite.

For each page in the chosen range it writes the page's text (`p006.txt`) and a
picture of the page (`p006.png`, 110 dpi). Equations often lose their symbols in
extracted text (fonts without a Unicode map), so the agent reads the picture for
any math and the text for prose. Refs in the Script are `p<N>`, the PDF's own page
number counted from 1, whatever the book prints on the page.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from lecture_video import paths


def parse_pages(spec: str | None, count: int) -> list[int]:
    """'6-10,12' -> [6, 7, 8, 9, 10, 12] (1-based, clipped to the document)."""
    if not spec:
        return list(range(1, count + 1))
    pages: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            pages.extend(range(int(a), int(b) + 1))
        elif part:
            pages.append(int(part))
    return [p for p in pages if 1 <= p <= count]


def outline(pdf: Path) -> list[dict]:
    """The PDF's bookmarks with their pages: how to find a chapter's range."""
    import pymupdf as fitz

    with fitz.open(pdf) as doc:
        return [{"level": lvl, "title": title, "page": page} for lvl, title, page in doc.get_toc()]


def ingest(pdf: Path, lecture: str, pages: str | None = None, title: str | None = None, dpi: int = 110) -> dict:
    import pymupdf as fitz

    material = paths.work_dir(lecture) / "material"
    material.mkdir(parents=True, exist_ok=True)
    source = material / ("source" + pdf.suffix.lower())
    if pdf.resolve() != source.resolve():
        shutil.copyfile(pdf, source)
    entries = []
    with fitz.open(source) as doc:
        chosen = parse_pages(pages, doc.page_count)
        for n in chosen:
            page = doc[n - 1]
            stem = f"p{n:03d}"
            (material / f"{stem}.txt").write_text(page.get_text("text"), encoding="utf-8")
            page.get_pixmap(dpi=dpi).save(str(material / f"{stem}.png"))
            entries.append({"ref": f"p{n}", "label": page.get_label() or None, "text": f"{stem}.txt", "image": f"{stem}.png"})
        manifest = {
            "lecture": lecture,
            "source": pdf.name,
            "title": title or doc.metadata.get("title") or pdf.stem,
            "page_count": doc.page_count,
            "pages": entries,
        }
    (material / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest
