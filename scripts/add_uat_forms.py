#!/usr/bin/env python3
"""Insert two one-page, evidence-ready UAT forms into the final FYP report."""

from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor


SOURCE = Path("/Users/macbook/Downloads/Fong_Hai_Hua_TP070408_FYP_Complete_Chapter_1-6_Revised_Clean.docx")
OUTPUT = Path("/Users/macbook/Downloads/Fong_Hai_Hua_TP070408_FYP_Complete_Chapter_1-6_UAT_Forms.docx")
WIDTHS = [500, 5754, 650, 650, 650, 650, 650]
NAVY = "1F4E78"
PALE_BLUE = "D9EAF7"
PALE_YELLOW = "FFF2CC"
WHITE = "FFFFFF"


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=55, start=75, bottom=55, end=75):
    tc_pr = cell._tc.get_or_add_tcPr()
    margins = tc_pr.find(qn("w:tcMar"))
    if margins is None:
        margins = OxmlElement("w:tcMar")
        tc_pr.append(margins)
    for name, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = margins.find(qn(f"w:{name}"))
        if node is None:
            node = OxmlElement(f"w:{name}")
            margins.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_text(cell, text, *, bold=False, color="000000", size=8.5, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = text
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for paragraph in cell.paragraphs:
        paragraph.alignment = align
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1
        for run in paragraph.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(size)
            run.bold = bold
            run.font.color.rgb = RGBColor.from_string(color)


def merge_row(row, first, last):
    return row.cells[first].merge(row.cells[last])


def add_row(table):
    row = table.add_row()
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))
    return row


def configure_table(table):
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    layout = tbl_pr.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tbl_pr.append(layout)
    layout.set(qn("w:type"), "fixed")
    width = tbl_pr.find(qn("w:tblW"))
    width.set(qn("w:w"), str(sum(WIDTHS)))
    width.set(qn("w:type"), "dxa")
    indent = tbl_pr.find(qn("w:tblInd"))
    if indent is None:
        indent = OxmlElement("w:tblInd")
        tbl_pr.append(indent)
    indent.set(qn("w:w"), "0")
    indent.set(qn("w:type"), "dxa")

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for value in WIDTHS:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(value))
        grid.append(col)

    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        node = borders.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            borders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), "6")
        node.set(qn("w:color"), "7F8C9A")

    for row in table.rows:
        for cell, value in zip(row.cells, WIDTHS):
            tc_w = cell._tc.get_or_add_tcPr().find(qn("w:tcW"))
            tc_w.set(qn("w:w"), str(value))
            tc_w.set(qn("w:type"), "dxa")
            set_cell_margins(cell)


def build_form(document, tester_number):
    table = document.add_table(rows=0, cols=7)

    row = add_row(table)
    cell = merge_row(row, 0, 6)
    shade(cell, NAVY)
    set_text(cell, f"USER ACCEPTANCE TESTING - TESTER {tester_number}", bold=True, color=WHITE, size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER)

    row = add_row(table)
    cell = merge_row(row, 0, 6)
    shade(cell, PALE_YELLOW)
    set_text(cell, "Form preparation: Complete  |  UAT evidence: Pending tester completion", bold=True, size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER)

    row = add_row(table)
    cell = merge_row(row, 0, 6)
    shade(cell, PALE_BLUE)
    set_text(cell, "Tester profile", bold=True, color=NAVY, size=9)

    row = add_row(table)
    cell = merge_row(row, 0, 6)
    set_text(cell, "Name / Tester ID: ______________________________________________________________", bold=True)

    row = add_row(table)
    cell = merge_row(row, 0, 6)
    set_text(cell, "Age range: ____________________    Role / familiarity: __________________________________", bold=True)

    row = add_row(table)
    cell = merge_row(row, 0, 6)
    set_text(cell, "Browser / device: __________________________    Date / duration: ________________________", bold=True)

    row = add_row(table)
    cell = merge_row(row, 0, 6)
    set_text(cell, "Rating scale: 1 Strongly disagree | 2 Disagree | 3 Neutral | 4 Agree | 5 Strongly agree", bold=True, size=8, align=WD_ALIGN_PARAGRAPH.CENTER)

    row = add_row(table)
    for index, text in enumerate(("No.", "Usability and comprehension criteria", "1", "2", "3", "4", "5")):
        shade(row.cells[index], PALE_BLUE)
        set_text(row.cells[index], text, bold=True, color=NAVY, size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER if index != 1 else WD_ALIGN_PARAGRAPH.LEFT)

    criteria = [
        "Navigation and page labels were clear.",
        "Official monitoring and the machine-learning estimate were clearly separated.",
        "The model score and its non-warning limitation were understandable.",
        "Weather evidence and charts supported interpretation.",
        "Privacy, consent and disclaimer wording were clear.",
    ]
    for number, statement in enumerate(criteria, 1):
        row = add_row(table)
        set_text(row.cells[0], str(number), align=WD_ALIGN_PARAGRAPH.CENTER)
        set_text(row.cells[1], statement)
        for cell in row.cells[2:]:
            set_text(cell, "□", size=10, align=WD_ALIGN_PARAGRAPH.CENTER)

    row = add_row(table)
    task_cell = merge_row(row, 1, 3)
    for cell, text in ((row.cells[0], "No."), (task_cell, "Functional task and acceptance criterion"), (row.cells[4], "Pass"), (row.cells[5], "Fail"), (row.cells[6], "N/A")):
        shade(cell, PALE_BLUE)
        set_text(cell, text, bold=True, color=NAVY, size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER if cell is not task_cell else WD_ALIGN_PARAGRAPH.LEFT)

    tasks = [
        "Open monitoring dashboard - official source and update time are visible.",
        "Run a supported location/date assessment - score, risk band and evidence appear.",
        "Explain the score - it is not described as an exact probability or official warning.",
        "Deny geolocation and continue - manual location selection remains usable.",
        "Use the explorer with a prepared non-sensitive CSV - output or a clear validation message appears.",
        "Review subscription and unsubscribe controls - consent and stored-data wording are understood.",
    ]
    for number, task in enumerate(tasks, 1):
        row = add_row(table)
        task_cell = merge_row(row, 1, 3)
        set_text(row.cells[0], str(number), align=WD_ALIGN_PARAGRAPH.CENTER)
        set_text(task_cell, task, size=8)
        for cell in row.cells[4:]:
            set_text(cell, "□", size=10, align=WD_ALIGN_PARAGRAPH.CENTER)

    row = add_row(table)
    cell = merge_row(row, 0, 6)
    shade(cell, "F7F9FC")
    set_text(cell, "Tester comment / improvement suggestion:\n\n", bold=True, size=8.5)

    row = add_row(table)
    signature_label = merge_row(row, 0, 1)
    signature = merge_row(row, 2, 4)
    set_text(signature_label, "Signature / digital consent", bold=True, size=8)
    set_text(signature, "")
    set_text(row.cells[5], "Date", bold=True, size=8, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_text(row.cells[6], "")

    configure_table(table)
    return table


def replace_cached_text(document, replacements):
    for node in document.element.body.xpath(".//w:t"):
        if node.text:
            for old, new in replacements.items():
                node.text = node.text.replace(old, new)


def main():
    document = Document(SOURCE)
    paragraphs = {" ".join(p.text.split()): p for p in document.paragraphs}
    caption_one = paragraphs["Table : UAT task protocol"]
    caption_two = paragraphs["Table : UAT rating form (one copy per tester)"]

    old_one = document.tables[31]._element
    old_two = document.tables[32]._element
    form_one = build_form(document, 1)
    form_two = build_form(document, 2)
    caption_one._p.addnext(form_one._tbl)
    caption_two._p.addnext(form_two._tbl)
    old_one.getparent().remove(old_one)
    old_two.getparent().remove(old_two)

    for caption in (caption_one, caption_two):
        caption.paragraph_format.page_break_before = True
        caption.paragraph_format.keep_with_next = True

    evidence_cell = document.tables[30].cell(0, 0)
    set_text(
        evidence_cell,
        "Form preparation status: Complete. Two evidence-ready UAT forms are included below. "
        "UAT execution remains pending until real testers provide ratings, comments and signatures.",
        bold=True,
        size=9,
    )
    shade(evidence_cell, PALE_YELLOW)

    replace_cached_text(
        document,
        {
            "UAT task protocol": "UAT form - Tester 1",
            "UAT rating form (one copy per tester)": "UAT form - Tester 2",
        },
    )
    document.core_properties.title = "FloodSense MY Final Year Project Report with UAT Forms"
    document.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
