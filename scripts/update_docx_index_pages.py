#!/usr/bin/env python3
"""Refresh cached TOC, figure-list and table-list page numbers from a rendered PDF."""

import re
import shutil
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from lxml import etree
from pypdf import PdfReader


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W_NS}


def normalise(value):
    value = re.sub(r"(?<=\d)(?=[A-Za-z])|(?<=[A-Za-z])(?=\d)", " ", value)
    value = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", value.casefold())
    return " ".join(re.sub(r"[^a-z0-9.]+", " ", value).split())


def rendered_page(title, pages):
    needle = normalise(title)
    pattern = re.compile(rf"(?<![a-z0-9.]){re.escape(needle)}(?![a-z0-9.])")
    matches = []
    for number, text in pages:
        match = pattern.search(text) if needle else None
        if match:
            matches.append((number, match.start()))
    if not matches:
        return None
    # Exclude the contents/list pages when a body match exists.
    body_matches = [match for match in matches if match[0] < 4 or match[0] > 9]
    return min(body_matches or matches, key=lambda match: match[1])[0]


def main(docx_path, pdf_path):
    pdf_pages = [
        (number, normalise(page.extract_text() or ""))
        for number, page in enumerate(PdfReader(pdf_path).pages, 1)
    ]

    with ZipFile(docx_path) as archive:
        document_xml = archive.read("word/document.xml")
    root = etree.fromstring(document_xml)

    updated = 0
    unresolved = []
    for paragraph in root.xpath(".//w:p", namespaces=NS):
        styles = paragraph.xpath("./w:pPr/w:pStyle/@w:val", namespaces=NS)
        if not styles or styles[0] not in {"TOC1", "TOC2", "TOC3", "TableofFigures"}:
            continue
        text_nodes = paragraph.xpath(".//w:t", namespaces=NS)
        if len(text_nodes) < 2 or not (text_nodes[-1].text or "").strip().isdigit():
            continue
        title = "".join((node.text or "") for node in text_nodes[:-1]).strip()
        page_number = rendered_page(title, pdf_pages)
        if page_number is None:
            unresolved.append(title)
            continue
        text_nodes[-1].text = str(page_number)
        updated += 1

    temp_path = Path(tempfile.mkstemp(suffix=".docx")[1])
    try:
        with ZipFile(docx_path) as source, ZipFile(temp_path, "w", ZIP_DEFLATED) as target:
            for item in source.infolist():
                data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True) if item.filename == "word/document.xml" else source.read(item.filename)
                target.writestr(item, data)
        shutil.move(temp_path, docx_path)
    finally:
        temp_path.unlink(missing_ok=True)

    print(f"Updated {updated} cached index page numbers")
    if unresolved:
        print("Unresolved:")
        for title in unresolved:
            print(f"- {title}")


if __name__ == "__main__":
    import sys

    main(Path(sys.argv[1]), Path(sys.argv[2]))
