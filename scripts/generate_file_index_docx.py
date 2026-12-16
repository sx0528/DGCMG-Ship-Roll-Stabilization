#!/usr/bin/env python3
"""Convert docs/project_file_index.md into a formatted Word document.

Usage:
    python scripts/generate_file_index_docx.py
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / "docs" / "project_file_index.md"
OUT = ROOT / "docs" / "project_file_index.docx"


def set_cell_shading(cell, fill: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_cell_margins(cell, top: int = 35, bottom: int = 35, left: int = 65, right: int = 65) -> None:
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in("w:tcMar")
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar")
        tcPr.append(tcMar)
    for tag, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = tcMar.find(qn(f"w:{tag}"))
        if node is None:
            node = OxmlElement(f"w:{tag}")
            tcMar.append(node)
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")


def set_repeat_table_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)


def set_row_cant_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    cantSplit = OxmlElement("w:cantSplit")
    cantSplit.set(qn("w:val"), "true")
    trPr.append(cantSplit)


def add_page_number_footer(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("第 ")
    run.font.size = Pt(8)
    add_field(p, "PAGE")
    run = p.add_run(" 页 / 共 ")
    run.font.size = Pt(8)
    add_field(p, "NUMPAGES")
    run = p.add_run(" 页")
    run.font.size = Pt(8)


def add_field(paragraph, field: str) -> None:
    run = paragraph.add_run()
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = f" {field} "
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = "1"
    fldChar3 = OxmlElement("w:fldChar")
    fldChar3.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(t)
    run._r.append(fldChar3)


def add_inline(paragraph, text: str, size: float = 9, bold: bool = False) -> None:
    """Handle simple `code` and **bold** inline markers."""
    pattern = re.compile(r"(\*\*.+?\*\*|`.+?`)")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos:m.start()])
            r.font.size = Pt(size)
            r.bold = bold
        token = m.group(0)
        if token.startswith("**"):
            r = paragraph.add_run(token[2:-2])
            r.font.size = Pt(size)
            r.bold = True
        else:
            r = paragraph.add_run(token[1:-1])
            r.font.size = Pt(size - 1)
            r.font.name = "Consolas"
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        r.font.size = Pt(size)
        r.bold = bold


def style_table(doc: Document) -> None:
    style = doc.styles["Table Grid"]
    style.font.name = "宋体"
    style.font.size = Pt(8.5)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def add_table(doc: Document, rows: list[list[str]], widths: list[float]) -> None:
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            cell.width = Cm(widths[j])
            set_cell_margins(cell)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            if i == 0:
                set_cell_shading(cell, "1F4E79")
                add_inline(p, value, size=8.5, bold=True)
                for r in p.runs:
                    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            else:
                add_inline(p, value, size=8)
        if i == 0:
            set_repeat_table_header(table.rows[i])
        set_row_cant_split(table.rows[i])
    # set explicit column widths on grid
    for j, width in enumerate(widths):
        table.columns[j].width = Cm(width)


def split_table_row(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in line.split("|")]


def is_separator(row: list[str]) -> bool:
    return all(re.fullmatch(r":?-{2,}:?", c.strip()) for c in row)


def main() -> None:
    text = MD.read_text(encoding="utf-8")
    lines = text.splitlines()

    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.PORTRAIT
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(1.35)
    sec.right_margin = Cm(1.35)
    sec.top_margin = Cm(1.45)
    sec.bottom_margin = Cm(1.45)
    sec.header_distance = Cm(0.7)
    sec.footer_distance = Cm(0.7)
    style_table(doc)
    add_page_number_footer(sec)

    header = sec.header
    hp = header.paragraphs[0]
    hp.text = "双框架 CMG 船舶减摇项目 · 项目文件索引"
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in hp.runs:
        r.font.size = Pt(8)
        r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

    i = 0
    page_break_before_next_h3 = False
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                r = split_table_row(lines[i])
                if not is_separator(r):
                    rows.append(r)
                i += 1
            if rows:
                ncols = len(rows[0])
                if ncols == 3:
                    add_table(doc, rows, [8.1, 1.55, 8.45])
                elif ncols == 2:
                    add_table(doc, rows, [5.4, 12.7])
                else:
                    add_table(doc, rows, [18.1 / ncols] * ncols)
                doc.add_paragraph().paragraph_format.space_after = Pt(2)
            continue
        if stripped.startswith("#### "):
            h = doc.add_heading(level=2)
            p = h.add_run(stripped[5:].replace("`", ""))
            p.font.size = Pt(12)
            p.font.bold = True
            p.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
            i += 1
            continue
        if stripped.startswith("### "):
            if page_break_before_next_h3:
                doc.add_page_break()
            page_break_before_next_h3 = True
            h = doc.add_heading(level=1)
            p = h.add_run(stripped[4:].replace("`", ""))
            p.font.size = Pt(14)
            p.font.bold = True
            p.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
            i += 1
            continue
        if stripped.startswith("## "):
            h = doc.add_heading(level=1)
            p = h.add_run(stripped[3:].replace("`", ""))
            p.font.size = Pt(15)
            p.font.bold = True
            p.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
            i += 1
            continue
        if stripped.startswith("# "):
            h = doc.add_heading(level=0)
            p = h.add_run(stripped[2:])
            p.font.size = Pt(21)
            p.font.bold = True
            p.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
            i += 1
            continue
        if stripped.startswith("> "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            add_inline(p, stripped[2:], size=9)
            for r in p.runs:
                r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
            i += 1
            continue
        if stripped.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(2)
            add_inline(p, stripped[2:], size=9)
            i += 1
            continue
        if stripped == "---":
            i += 1
            continue
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        add_inline(p, stripped, size=9)
        i += 1

    # base CJK font
    normal = doc.styles["Normal"]
    normal.font.name = "宋体"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(9)
    doc.save(OUT)
    print(f"wrote {OUT} ({OUT.stat().st_size/1024:.1f} KB)")


if __name__ == "__main__":
    main()
