"""
Generates the 30-page Spiral-Binded Academic Project Report for COA Group 5:
  Memory Hierarchy Simulator (Cache, RAM and Secondary Memory)
Output:
  Memory_Hierarchy_Simulator_Report_Group5.docx
  (converted to PDF via LibreOffice and tuned to exact 30 pages)
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
OUT_DOCX = ROOT / "Memory_Hierarchy_Simulator_Report_Group5.docx"

TEAM_MEMBERS = [
    ("41", "24210101641", "Agastya Thapliyal"),
    ("42", "24210101606", "Ajit Nunia"),
    ("43", "24210101048", "Akash Kumar"),
    ("44", "24210101789", "Akash Kumar"),
    ("45", "24210101647", "Akash Pawar"),
    ("46", "24210101020", "Akashdeep"),
    ("47", "24210101092", "Akhil"),
    ("48", "242101011369", "Akiri Lohit Chandra"),
    ("49", "24210101506", "Akshansh Chaudhary"),
    ("50", "24210101096", "Akshat Pant"),
]

NAVY = RGBColor(15, 23, 42)
SKY = RGBColor(2, 132, 199)
SLATE = RGBColor(51, 65, 85)
MUTED = RGBColor(100, 116, 139)


def set_cell_shading(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_page_number_field(run) -> None:
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = "PAGE"
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "separate")
    fldChar3 = OxmlElement("w:fldChar")
    fldChar3.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float] | None = None,
    compact: bool = False,
    trailing_space: bool = True,
):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    vpad = 32 if compact else 75
    fsize = 8.6 if compact else 9.5

    for c, h in enumerate(headers):
        cell = table.rows[0].cells[c]
        set_cell_shading(cell, "0F172A")
        set_cell_margins(cell, vpad + 10, vpad + 10, 100, 100)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(fsize)
        r.font.color.rgb = RGBColor(255, 255, 255)
        if col_widths:
            cell.width = Inches(col_widths[c])

    for r_idx, row in enumerate(rows):
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c, val in enumerate(row):
            cell = table.rows[r_idx + 1].cells[c]
            set_cell_shading(cell, bg)
            set_cell_margins(cell, vpad, vpad, 100, 100)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(val))
            r.font.size = Pt(fsize)
            r.font.color.rgb = SLATE
            if col_widths:
                cell.width = Inches(col_widths[c])

    if trailing_space:
        sp = doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(2 if compact else 6)
    return table


def add_heading_1(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="4" w:color="0284C7"/></w:pBdr>')
    pPr.append(pBdr)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(15.5)
    r.font.color.rgb = NAVY


def add_heading_2(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(12)
    r.font.color.rgb = SKY


def add_rich_runs(p, text: str, font_size: float = 10.5, base_color: RGBColor = SLATE) -> None:
    parts = re.split(r"(`[^`]+`)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("`") and part.endswith("`"):
            r = p.add_run(part[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(font_size - 0.8)
            r.font.color.rgb = RGBColor(12, 74, 110)
        else:
            r = p.add_run(part)
            r.font.size = Pt(font_size)
            r.font.color.rgb = base_color


def add_body(doc: Document, text: str, space_after: float = 6) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    add_rich_runs(p, text, font_size=10.5, base_color=SLATE)


def add_bullet(doc: Document, lead: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    r1 = p.add_run(f"{lead}: ")
    r1.bold = True
    r1.font.size = Pt(10.5)
    r1.font.color.rgb = NAVY
    add_rich_runs(p, text, font_size=10.5, base_color=SLATE)


def add_code_block(doc: Document, title: str, code: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    cell.width = Inches(6.1)
    set_cell_shading(cell, "F1F5F9")
    set_cell_margins(cell, 100, 100, 140, 140)
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:color="CBD5E1"/>'
        '<w:bottom w:val="single" w:sz="4" w:color="CBD5E1"/>'
        '<w:left w:val="single" w:sz="18" w:color="0284C7"/>'
        '<w:right w:val="single" w:sz="4" w:color="CBD5E1"/>'
        '</w:tcBorders>'
    )
    cell._tc.get_or_add_tcPr().append(tcBorders)

    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_after = Pt(4)
    rt = p0.add_run(title)
    rt.bold = True
    rt.font.size = Pt(9.5)
    rt.font.color.rgb = NAVY

    p1 = cell.add_paragraph()
    p1.paragraph_format.line_spacing = 1.08
    p1.paragraph_format.space_after = Pt(0)
    rc = p1.add_run(code)
    rc.font.name = "Consolas"
    rc.font.size = Pt(8.5)
    rc.font.color.rgb = RGBColor(15, 23, 42)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(5)


def add_callout(doc: Document, title: str, body: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    cell.width = Inches(6.1)
    set_cell_shading(cell, "E0F2FE")
    set_cell_margins(cell, 90, 90, 140, 140)
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        '<w:left w:val="single" w:sz="20" w:color="0284C7"/>'
        '<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
        '</w:tcBorders>'
    )
    cell._tc.get_or_add_tcPr().append(tcBorders)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    r1 = p.add_run(title + "\n")
    r1.bold = True
    r1.font.size = Pt(10)
    r1.font.color.rgb = NAVY
    r2 = p.add_run(body)
    r2.font.size = Pt(9.8)
    r2.font.color.rgb = SLATE
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def add_figure(doc: Document, img_path: Path, caption: str, width_in: float = 5.75) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.font.size = Pt(9.2)
    rc.font.color.rgb = MUTED


def build_report() -> None:
    results = json.loads((ASSETS / "experiment_results.json").read_text(encoding="utf-8"))
    doc = Document()

    # Configure A4 page with spiral-binding left margin (1.25")
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.left_margin = Inches(1.25)   # Extra spiral-binding margin
    section.right_margin = Inches(0.85)
    section.top_margin = Inches(0.85)
    section.bottom_margin = Inches(0.85)
    section.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)

    # Header & Footer for pages 2..30
    hdr = section.header
    hp = hdr.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run("Memory Hierarchy Simulator (Cache, RAM & Secondary Memory)  |  COA Group 5")
    hr.font.size = Pt(8.5)
    hr.font.color.rgb = MUTED

    ftr = section.footer
    fp = ftr.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr1 = fp.add_run("Computer Organization and Architecture Project Report   |   Page ")
    fr1.font.size = Pt(8.5)
    fr1.font.color.rgb = MUTED
    fr_pg = fp.add_run()
    fr_pg.font.size = Pt(8.5)
    fr_pg.font.color.rgb = MUTED
    add_page_number_field(fr_pg)

    # ==================== PAGE 1: COVER PAGE ====================
    p_top = doc.add_paragraph()
    p_top.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_top.paragraph_format.space_before = Pt(12)
    p_top.paragraph_format.space_after = Pt(4)
    r = p_top.add_run("PROJECT REPORT\nON\n")
    r.bold = True
    r.font.size = Pt(13)
    r.font.color.rgb = MUTED

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(6)
    rt = p_title.add_run("MEMORY HIERARCHY SIMULATOR\n(CACHE, RAM AND SECONDARY MEMORY)")
    rt.bold = True
    rt.font.size = Pt(22)
    rt.font.color.rgb = NAVY

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(14)
    rs = p_sub.add_run("Submitted in partial fulfillment of the course requirements for\nComputer Organization and Architecture (COA)\nGroup No. 5  |  Academic Year 2026–2027")
    rs.font.size = Pt(11)
    rs.font.color.rgb = SKY
    rs.bold = True

    p_by = doc.add_paragraph()
    p_by.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_by.paragraph_format.space_after = Pt(6)
    rb = p_by.add_run("SUBMITTED BY — GROUP 5")
    rb.bold = True
    rb.font.size = Pt(11)
    rb.font.color.rgb = NAVY

    add_styled_table(
        doc,
        ["S.No.", "University Roll No.", "Student Name"],
        [[s, roll, name] for s, roll, name in TEAM_MEMBERS],
        col_widths=[0.8, 2.2, 3.1],
    )

    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_inst.paragraph_format.space_before = Pt(14)
    ri = p_inst.add_run(
        "Under the Supervision of: [Faculty Guide Name], Department of Computer Science & Engineering\n"
        "[YOUR UNIVERSITY / INSTITUTE NAME, CITY]\n"
        "December 2026"
    )
    ri.font.size = Pt(10.5)
    ri.font.color.rgb = SLATE

    doc.add_page_break()

    # ==================== PAGE 2: CERTIFICATE & DECLARATION ====================
    add_heading_1(doc, "CERTIFICATE")
    add_body(
        doc,
        "This is to certify that the project work entitled \"Memory Hierarchy Simulator (Cache, RAM and Secondary Memory)\" "
        "submitted by Group 5 (Roll Numbers 24210101020 to 242101011369) in partial fulfillment of the requirements for "
        "the Computer Organization and Architecture (COA) laboratory and course evaluation at [YOUR UNIVERSITY / INSTITUTE NAME] "
        "is an authentic record of original technical work carried out under our guidance during the academic session 2026–2027.",
    )
    add_body(
        doc,
        "The working simulator model, test suite, and experimental benchmarks presented in this report have been verified "
        "for functional correctness and academic completeness.",
    )

    sig_tbl = doc.add_table(rows=2, cols=2)
    sig_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c, label in enumerate(["Project Guide / Course Faculty\n[Faculty Guide Name], Dept. of CSE", "Head of Department\n[HOD Name], Dept. of CSE"]):
        c0 = sig_tbl.rows[0].cells[c]
        c0.width = Inches(3.0)
        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_before = Pt(14)
        p0.paragraph_format.space_after = Pt(1)
        p0.add_run("___________________________").font.color.rgb = SLATE
        c1 = sig_tbl.rows[1].cells[c]
        c1.width = Inches(3.0)
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(2)
        p1.add_run(label).font.size = Pt(9)

    add_heading_1(doc, "CANDIDATES' DECLARATION")
    add_body(
        doc,
        "We, the undersigned members of Group 5, hereby declare that the project report and working software entitled "
        "\"Memory Hierarchy Simulator (Cache, RAM and Secondary Memory)\" is our original work. All design specifications, "
        "Python simulation modules, interactive web visualization components, and experimental evaluations were developed "
        "collaboratively by the team, and all external textbooks or academic references have been duly cited.",
        space_after=4,
    )
    add_styled_table(
        doc,
        ["S.No.", "Roll Number", "Student Name", "Role Contribution"],
        [
            ["41", "24210101641", "Agastya Thapliyal", "Cache Engine & Bit Geometry"],
            ["42", "24210101606", "Ajit Nunia", "3C Miss Classification Logic"],
            ["43", "24210101048", "Akash Kumar", "RAM Frame & Page Table Module"],
            ["44", "24210101789", "Akash Kumar", "Page Replacement Algorithms"],
            ["45", "24210101647", "Akash Pawar", "Secondary Storage & Write-Back"],
            ["46", "24210101020", "Akashdeep", "REST Server & API Endpoints"],
            ["47", "24210101092", "Akhil", "Interactive Web Dashboard UI"],
            ["48", "242101011369", "Akiri Lohit Chandra", "System Integration & Testing"],
            ["49", "24210101506", "Akshansh Chaudhary", "Benchmarking & Chart Analytics"],
            ["50", "24210101096", "Akshat Pant", "Documentation & Presentation"],
        ],
        col_widths=[0.55, 1.45, 1.85, 2.25],
        compact=True,
    )
    doc.add_page_break()

    # ==================== PAGE 3: ACKNOWLEDGEMENT & ABSTRACT ====================
    add_heading_1(doc, "ACKNOWLEDGEMENT")
    add_body(
        doc,
        "We express our sincere gratitude to [Faculty Guide Name] and the faculty of the Department of Computer Science and "
        "Engineering for their continuous encouragement, insightful feedback, and technical guidance throughout the development "
        "of this Computer Organization and Architecture project. Their lectures on memory hierarchy design, cache coherence, "
        "and virtual memory paging provided the conceptual bedrock upon which this simulator was engineered.",
    )
    add_body(
        doc,
        "We also thank our laboratory coordinators and classmates for testing early builds of the interactive simulator and "
        "offering constructive suggestions on trace visualization, address breakdown clarity, and comparison charts. Finally, "
        "every member of Group 5 contributed dedicated effort toward software implementation, verification, and documentation.",
    )

    add_heading_1(doc, "ABSTRACT")
    add_body(
        doc,
        "Modern microprocessors execute arithmetic and logic operations in fractions of a nanosecond, yet main DRAM access "
        "requires tens of nanoseconds and non-volatile secondary storage requires orders of magnitude longer. To bridge this "
        "processor–memory speed gap without prohibitive hardware cost, computer systems organize storage into a multi-level "
        "memory hierarchy combining fast SRAM caches, medium-speed DRAM main memory, and high-capacity secondary storage.",
    )
    add_body(
        doc,
        "This project presents the design, implementation, and empirical evaluation of a unified three-level Memory Hierarchy "
        "Simulator modeling Cache (SRAM), Main Memory (RAM), and Secondary Memory (SSD/HDD). Unlike fragmented teaching tools "
        "that simulate only cache mapping or only page replacement in isolation, our simulator models end-to-end virtual-to-physical "
        "address translation, configurable cache geometry (Direct-Mapped, N-Way Set Associative, and Fully Associative), "
        "cache replacement policies (LRU, FIFO, LFU, Random), write policies (Write-Back with dirty bits and Write-Through), "
        "and virtual memory paging (FIFO, LRU, Clock, and Belady's Optimal) with coherent cache-line invalidation upon frame eviction.",
    )
    add_body(
        doc,
        "A fully-associative LRU shadow structure enables exact classification of cache misses into the 3C taxonomy: Compulsory, "
        "Capacity, and Conflict misses. Built using a dependency-free Python 3 simulation engine, a standard-library HTTP REST server, "
        "and an interactive browser-based dashboard, the working model enables step-by-step hardware inspection and comparative "
        "policy sweeps. Experimental validation across six curated COA workloads demonstrates 75.0% cache hit rate on sequential scans "
        "(15.34x speedup over disk), 84.38% hit rate on temporal loops, complete elimination of 20 conflict misses via 4-way "
        "associativity, and faithful reproduction of Belady's anomaly (9 to 10 FIFO page faults).",
    )
    add_callout(
        doc,
        "Keywords",
        "Computer Organization and Architecture, Memory Hierarchy, Cache Mapping, 3C Miss Model, Virtual Memory, Page Faults, "
        "Belady's Anomaly, Write-Back Policy, Average Memory Access Time (AMAT), Interactive Simulator.",
    )
    doc.add_page_break()

    # ==================== PAGE 4: TABLE OF CONTENTS ====================
    add_heading_1(doc, "TABLE OF CONTENTS")
    add_styled_table(
        doc,
        ["Section", "Title", "Page"],
        [
            ["—", "Cover Page, Certificate, Declaration, Acknowledgement & Abstract", "1–3"],
            ["—", "Table of Contents, List of Figures & List of Tables", "4"],
            ["Chapter 1", "Introduction (Problem Statement, Objectives & Scope)", "5–7"],
            ["Chapter 2", "Theoretical Foundations of Memory Hierarchy", "8–12"],
            ["Chapter 3", "System Analysis & Architectural Design", "13–17"],
            ["Chapter 4", "Implementation Details & Source Code Walkthrough", "18–22"],
            ["Chapter 5", "Testing, Simulation Results & Performance Analysis", "23–27"],
            ["Chapter 6", "Conclusion, Limitations & Future Enhancements", "28–29"],
            ["—", "References & Appendix: Workload Trace Quick Reference", "30"],
        ],
        col_widths=[1.1, 4.3, 0.7],
        compact=True,
    )

    add_heading_2(doc, "List of Figures")
    add_styled_table(
        doc,
        ["Figure", "Caption", "Chapter"],
        [
            ["Figure 2.1", "Three-Level Memory Hierarchy Architecture Pyramid", "Ch. 2"],
            ["Figure 3.1", "Virtual-to-Physical & Cache Address Translation Pipeline", "Ch. 3"],
            ["Figure 4.1", "Live Interactive Web Simulator Dashboard (Sequential Scan)", "Ch. 4"],
            ["Figure 5.1", "Simulated Cache Hit Rate vs. Page Fault Rate Across Workloads", "Ch. 5"],
            ["Figure 5.2", "3C Miss Breakdown vs. Cache Associativity (Stride Workload)", "Ch. 5"],
            ["Figure 5.3", "Thrashing Page Faults & Belady's Anomaly Verification", "Ch. 5"],
            ["Figure 5.4", "Average Memory Access Time (AMAT) Across Workloads (Log Scale)", "Ch. 5"],
        ],
        col_widths=[1.0, 4.3, 0.8],
        compact=True,
    )

    add_heading_2(doc, "List of Tables")
    add_styled_table(
        doc,
        ["Table", "Title", "Chapter"],
        [
            ["Table 2.1", "Comparative Characteristics of Memory Hierarchy Tiers", "Ch. 2"],
            ["Table 3.1", "Simulator Configuration Parameters & Default Geometry", "Ch. 3"],
            ["Table 3.2", "REST API Endpoint Specification", "Ch. 3"],
            ["Table 5.1", "Automated Unit Test Verification Matrix (6/6 Passing)", "Ch. 5"],
            ["Table 5.2", "Quantitative Simulation Metrics Across Six COA Workloads", "Ch. 5"],
            ["Table 5.3", "Page Replacement Policy Sensitivity on Thrashing Trace", "Ch. 5"],
        ],
        col_widths=[1.0, 4.3, 0.8],
        compact=True,
        trailing_space=False,
    )
    doc.add_page_break()

    # ==================== CHAPTER 1: INTRODUCTION (PAGES 5-7) ====================
    add_heading_1(doc, "CHAPTER 1: INTRODUCTION")
    add_heading_2(doc, "1.1 Overview of Memory Systems in Computer Architecture")
    add_body(
        doc,
        "Every computation executed by a central processing unit (CPU) relies on rapid, reliable access to instructions and "
        "operands stored in memory. In an ideal world, computer architects would equip processors with a single, infinitely large "
        "memory unit operating at the same clock frequency as the CPU arithmetic logic unit (ALU). Physics and semiconductor "
        "economics, however, impose a fundamental trade-off: memory technologies that provide single-cycle latency (such as "
        "static RAM flip-flops and register files) require six or more transistors per bit, consuming large silicon area and "
        "static power, whereas dense technologies capable of storing gigabytes or terabytes (such as dynamic RAM capacitors "
        "and NAND flash cells) operate orders of magnitude slower.",
    )
    add_body(
        doc,
        "To resolve this conflict, modern computer architectures employ a layered Memory Hierarchy. Small, ultra-fast SRAM "
        "caches sit closest to the CPU core; larger DRAM main memory serves as the active working store managed by the operating "
        "system and memory management unit (MMU); and high-capacity non-volatile secondary storage (SSD or HDD) provides the "
        "persistent backing store for virtual address spaces exceeding physical RAM capacity.",
    )

    add_heading_2(doc, "1.2 The Processor–Memory Speed Gap (Memory Wall)")
    add_body(
        doc,
        "Over the past four decades, microprocessor clock speeds and instruction-level parallelism improved exponentially, "
        "whereas DRAM row-access latency improved only modestly. This widening divergence—famously termed the 'Memory Wall' "
        "by Wulf and McKee—means that an uncached main memory reference can stall a modern superscalar pipeline for hundreds "
        "of clock cycles. When a memory access triggers a page fault requiring secondary storage I/O, the penalty escalates to "
        "thousands or millions of cycles. Consequently, overall system throughput is often governed not by ALU peak FLOPS, "
        "but by cache hit rates, associativity choices, write policies, and virtual memory page replacement efficiency.",
    )

    add_heading_2(doc, "1.3 Problem Statement")
    add_body(
        doc,
        "In undergraduate Computer Organization and Architecture (COA) coursework, students frequently struggle to connect "
        "abstract bit-field equations (Tag, Set Index, Block Offset, VPN, PFN) with dynamic runtime behavior. Existing "
        "classroom tools suffer from three practical limitations: (1) they isolate cache mapping from virtual memory paging, "
        "obscuring how a RAM page eviction invalidates resident cache lines; (2) they rarely distinguish among Compulsory, "
        "Capacity, and Conflict misses in real time; and (3) they lack side-by-side sensitivity laboratories for comparing "
        "associativity, write-back versus write-through traffic, and anomalies such as Belady's anomaly.",
    )
    doc.add_page_break()

    # PAGE 6
    add_heading_2(doc, "1.4 Project Objectives")
    add_body(
        doc,
        "The primary goal of Group 5 is to engineer a complete, deterministic, and interactive Memory Hierarchy Simulator "
        "spanning all three primary storage tiers—Cache, RAM, and Secondary Memory—backed by rigorous unit tests and visual "
        "analytics. The specific objectives are:",
    )
    add_bullet(doc, "Unified Three-Level Modeling", "Simulate L1 Cache (SRAM), Main Memory (DRAM frames & Page Table), and Secondary Memory (Disk backing store & swap) within a single cohesive execution pipeline.")
    add_bullet(doc, "Dynamic Address Anatomy", "Decode every virtual address into Virtual Page Number (VPN) and Page Offset, translate VPN to Physical Frame Number (PFN), and partition the physical address into Tag, Set Index, and Block Offset bits.")
    add_bullet(doc, "Configurable Hardware Policies", "Support Direct-Mapped, 2-Way/4-Way Set Associative, and Fully Associative caches; LRU, FIFO, LFU, and Random cache replacement; Write-Back (with dirty bits) and Write-Through policies; and FIFO, LRU, Clock, and Optimal page replacement.")
    add_bullet(doc, "3C Miss Classification", "Deploy a parallel fully-associative LRU shadow cache to classify every cache miss into Compulsory, Capacity, or Conflict misses.")
    add_bullet(doc, "Performance & AMAT Analytics", "Track cycle-accurate latencies, disk reads/writes, write-backs, Average Memory Access Time (AMAT), and speedup relative to uncached disk execution.")
    add_bullet(doc, "Interactive Visualization & Comparison Lab", "Provide a zero-dependency browser UI with step-by-step playback, manual operation injection, and automated multi-policy comparison charts.")

    add_heading_2(doc, "1.5 Scope and System Boundaries")
    add_body(
        doc,
        "The simulator targets byte-addressable CPU architectures with configurable 8- to 32-bit address spaces (defaulting "
        "to 16-bit addresses for readable hexadecimal inspection in academic demonstrations). To preserve clarity during live "
        "stepping, secondary memory latency is modeled in scaled simulation cycles (default 5,000 cycles vs. 50 cycles for RAM "
        "and 1 cycle for L1 cache) while preserving realistic order-of-magnitude hierarchy ratios. The present release models "
        "a single-core unified L1 cache backed by paged RAM and disk; multi-core snooping coherence and dedicated TLB hardware "
        "are scoped as future extensions in Chapter 6.",
    )
    doc.add_page_break()

    # PAGE 7
    add_heading_2(doc, "1.6 Methodology & Engineering Workflow")
    add_body(
        doc,
        "Development followed an iterative test-driven workflow across four engineering phases. In Phase 1, the team formalized "
        "mathematical specifications for address bit slicing, VIPT/PIPT physical frame mapping, and 3C shadow-cache state transitions. "
        "In Phase 2, we implemented the core Python engine (`simulator/memory_sim.py`) and verified edge cases—including dirty "
        "cache-line flushing on RAM page eviction and Belady's anomaly—via an automated `unittest` suite. In Phase 3, we wrapped "
        "the engine in a multi-threaded standard-library HTTP REST server (`simulator/server.py`) coupled with a responsive dark-mode "
        "HTML/CSS/JS frontend (`simulator/web/`). Finally, in Phase 4, we executed six canonical COA workloads and sensitivity sweeps "
        "to validate theoretical expectations quantitatively.",
    )
    add_styled_table(
        doc,
        ["Phase", "Deliverable Artifact", "Verification Method"],
        [
            ["Phase 1: Specification", "Address bit geometry & AMAT mathematical model", "Hand-verified bit-width & page table invariants"],
            ["Phase 2: Core Engine", "simulator/memory_sim.py & tests/test_memory_sim.py", "6 automated unit tests (100% pass rate)"],
            ["Phase 3: Server & UI", "simulator/server.py, web UI, Launch_Simulator.bat", "Live headless Edge capture & REST API checks"],
            ["Phase 4: Evaluation", "assets/experiment_results.json & matplotlib charts", "Cross-checked against Belady (1966) & 3C model"],
        ],
        col_widths=[1.4, 2.5, 2.2],
    )

    add_heading_2(doc, "1.7 Organization of This Report")
    add_body(
        doc,
        "The remainder of this report is structured as follows: Chapter 2 reviews the theoretical foundations of locality, "
        "cache mapping, virtual memory, and AMAT. Chapter 3 details the software architecture, data structures, and REST API "
        "design. Chapter 4 walks through the core Python and frontend implementation with code excerpts and live dashboard "
        "screenshots. Chapter 5 presents unit test validation and empirical results across six COA workloads. Chapter 6 "
        "concludes the report and outlines future architectural extensions.",
    )
    doc.add_page_break()

    # ==================== CHAPTER 2: THEORETICAL FOUNDATIONS (PAGES 8-12) ====================
    add_heading_1(doc, "CHAPTER 2: THEORETICAL FOUNDATIONS")
    add_heading_2(doc, "2.1 The Principle of Locality")
    add_body(
        doc,
        "The effectiveness of any memory hierarchy rests on the Principle of Locality—an empirical property of real programs "
        "showing that memory references are not uniformly random across the address space, but cluster tightly in time and space:",
    )
    add_bullet(doc, "Temporal Locality (Locality in Time)", "If a memory location is referenced at time t, it is highly likely to be referenced again in the near future (e.g., loop counters, accumulator variables, frequently invoked functions). Memory hierarchies exploit temporal locality by retaining recently used blocks in cache and active pages in RAM.")
    add_bullet(doc, "Spatial Locality (Locality in Space)", "If a memory location at address A is referenced, nearby addresses A + 1, A + 2, ... are likely to be accessed shortly thereafter (e.g., sequential array traversal, struct fields, linear instruction fetch). Hierarchies exploit spatial locality by transferring multi-byte Cache Blocks (16–64 B) and multi-kilobyte Virtual Pages rather than single bytes.")

    add_figure(
        doc,
        ASSETS / "fig1_hierarchy_pyramid.png",
        "Figure 2.1: Three-level memory hierarchy pyramid illustrating speed, cost per bit, and capacity trade-offs.",
        width_in=5.6,
    )
    doc.add_page_break()

    # PAGE 9
    add_heading_2(doc, "2.2 Storage Technologies Across Hierarchy Tiers")
    add_body(
        doc,
        "Each tier in our simulator corresponds to a distinct physical semiconductor or magnetic storage technology with "
        "characteristic access latency, volatility, and capacity scaling, summarized in Table 2.1.",
    )
    add_styled_table(
        doc,
        ["Tier", "Technology", "Volatility", "Typical Real Latency", "Simulator Default", "Management Unit"],
        [
            ["Registers", "Flip-Flops", "Volatile", "0.25–0.5 ns (1 cy)", "CPU Core", "Word (4–8 B)"],
            ["L1 Cache", "6T SRAM", "Volatile", "0.5–2 ns (1–4 cy)", "1 cycle (256 B)", "Hardware MMU (Block)"],
            ["Main Memory", "1T1C DRAM", "Volatile", "40–80 ns (50–100 cy)", "50 cycles (1 KB)", "OS Page Table (Frame)"],
            ["Secondary", "NVMe SSD / HDD", "Non-Volatile", "25 us – 5 ms", "5,000 cycles (64 KB)", "OS Swap / Backing Store"],
        ],
        col_widths=[0.95, 1.0, 0.85, 1.15, 1.05, 1.1],
    )

    add_heading_2(doc, "2.3 Cache Organization and Mapping Schemes")
    add_body(
        doc,
        "When the CPU issues a physical address, the cache controller determines whether the requested block resides in SRAM "
        "by partitioning the address into three bit fields: Block Offset (w = log2(B)), Set Index (s = log2(S)), and Tag "
        "(t = A - s - w). Depending on the number of sets S and ways per set E, three classical organizations arise:",
    )
    add_bullet(doc, "Direct-Mapped Cache (E = 1, S = L)", "Each memory block maps to exactly one cache line (Set = BlockAddr mod L). Hardware lookup requires only a single tag comparator, yielding minimum hit latency and energy, but suffers severe conflict misses when multiple active blocks share the same set index.")
    add_bullet(doc, "N-Way Set Associative Cache (E = N, S = L / N)", "Each set contains N candidate lines (commonly 2-way, 4-way, or 8-way). A block maps to Set = BlockAddr mod S and may reside in any of the N ways within that set, requiring N parallel tag comparators. This design sharply curtails conflict misses at modest hardware cost.")
    add_bullet(doc, "Fully Associative Cache (E = L, S = 1)", "There is only one set containing all L cache lines; any block can be placed in any line. Conflict misses drop to zero, though parallel tag comparison across all lines limits practical hardware sizes.")
    doc.add_page_break()

    # PAGE 10
    add_heading_2(doc, "2.4 Cache Replacement and Write Consistency Policies")
    add_body(
        doc,
        "In set-associative and fully-associative caches, a miss into a full set requires selecting a victim line for eviction. "
        "Our simulator implements four widely studied replacement policies:",
    )
    add_bullet(doc, "Least Recently Used (LRU)", "Evicts the line with the oldest last-access timestamp, directly exploiting temporal locality.")
    add_bullet(doc, "First-In, First-Out (FIFO)", "Evicts the line that arrived earliest in the set, ignoring subsequent hits; simple queue hardware.")
    add_bullet(doc, "Least Frequently Used (LFU)", "Evicts the line with the lowest access frequency count, breaking ties by LRU recency.")
    add_bullet(doc, "Random Replacement", "Selects a victim uniformly at random using a seeded PRNG for reproducible experimentation.")

    add_body(
        doc,
        "Handling CPU store instructions (Writes) introduces a consistency choice between Cache and Main Memory:",
    )
    add_bullet(doc, "Write-Back with Write-Allocate", "On a write hit, only the cache line is updated and its Dirty bit (D = 1) is set. On a write miss, the missing block is fetched from RAM into cache first (Write-Allocate) and then updated. Main memory is written only when a dirty line is evicted, reducing DRAM bandwidth.")
    add_bullet(doc, "Write-Through with No-Write-Allocate", "Every write hit updates both the cache line and RAM immediately (+50 cycles). Write misses write directly to RAM without polluting the cache, guaranteeing memory consistency at higher write latency.")

    add_heading_2(doc, "2.5 The 3C Cache Miss Taxonomy")
    add_body(
        doc,
        "Hill and Smith's 3C model categorizes every cache miss into three mutually exclusive root causes that guide hardware "
        "optimization: (1) Compulsory (Cold) Misses occur on the very first reference to a block; only prefetching or larger "
        "blocks can reduce them. (2) Capacity Misses occur because the active working set exceeds the total byte capacity of "
        "the cache; only increasing cache size mitigates them. (3) Conflict Misses occur in direct-mapped or set-associative "
        "caches when multiple blocks map to the same set and evict one another despite free space elsewhere in the cache.",
    )
    doc.add_page_break()

    # PAGE 11
    add_heading_2(doc, "2.6 Virtual Memory, Page Tables, and Page Replacement")
    add_body(
        doc,
        "Virtual memory decouples the programmer's logical address space from physical DRAM capacity. Both spaces are divided "
        "into fixed-size units—Virtual Pages and Physical Page Frames—typically 4 KB in commercial systems and 32–256 B in our "
        "instructional simulator. The upper bits of a virtual address form the Virtual Page Number (VPN), while the lower bits "
        "form the Page Offset, which passes unchanged through address translation.",
    )
    add_body(
        doc,
        "The OS maintains a Page Table mapping each resident VPN to its allocated Physical Frame Number (PFN). When a CPU "
        "access references a VPN absent from the Page Table, a Page Fault exception occurs. The simulator resolves the page fault "
        "by reading the missing page from Secondary Memory (+5,000 cycles). If all physical RAM frames are occupied, a victim frame "
        "is chosen via FIFO, LRU, Clock (Second-Chance circular hand checking the Reference bit), or Optimal (Belady's clairvoyant "
        "lookahead evicting the page unused for the longest future interval). If the victim frame is dirty, it must first be "
        "written back to Secondary Memory (+5,000 cycles) before the new page is loaded.",
    )
    add_callout(
        doc,
        "Belady's Anomaly (1966)",
        "Intuitively, allocating more RAM frames should never increase page faults. However, Belady proved that non-stack "
        "algorithms such as FIFO can suffer MORE page faults with 4 frames than with 3 frames on specific reference strings "
        "(e.g., 1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5). Stack algorithms such as LRU and Optimal satisfy the inclusion property "
        "and are immune to Belady's anomaly.",
    )
    doc.add_page_break()

    # PAGE 12
    add_heading_2(doc, "2.7 Average Memory Access Time (AMAT) & Speedup")
    add_body(
        doc,
        "To evaluate the combined efficiency of all three memory levels with a single metric, computer architects compute "
        "Average Memory Access Time (AMAT). In a three-level hierarchy with L1 cache latency T_cache, miss rate MR_cache, "
        "RAM latency T_RAM, page fault rate MR_RAM, and secondary disk latency T_disk, AMAT is expressed recursively as:",
    )
    add_code_block(
        doc,
        "Equation 2.1 — Three-Level AMAT & Speedup",
        "AMAT = T_cache + MR_cache * (T_RAM + MR_RAM * T_disk)\n"
        "Measured_AMAT = Total_Execution_Cycles / Total_Memory_Accesses\n"
        "Speedup_vs_Disk = (Total_Memory_Accesses * T_disk) / Total_Execution_Cycles",
    )
    add_body(
        doc,
        "Because T_disk (5,000 cycles) dominates T_RAM (50 cycles) and T_cache (1 cycle), even a modest rise in page fault "
        "rate (e.g., during thrashing when the active working set exceeds physical RAM frames) degrades AMAT by orders of "
        "magnitude. Conversely, high cache and RAM hit rates yield double-digit speedups over uncached disk execution.",
    )
    doc.add_page_break()

    # ==================== CHAPTER 3: SYSTEM ANALYSIS & DESIGN (PAGES 13-17) ====================
    add_heading_1(doc, "CHAPTER 3: SYSTEM ANALYSIS & ARCHITECTURAL DESIGN")
    add_heading_2(doc, "3.1 Software Architecture Overview")
    add_body(
        doc,
        "The Memory Hierarchy Simulator follows a clean three-tier software architecture designed for portability, testability, "
        "and zero external runtime dependencies on end-user machines:",
    )
    add_bullet(doc, "Domain Simulation Layer (simulator/memory_sim.py)", "Encapsulates all hardware state machines (Cache sets/lines, RAM frames, Page Table, Disk backing store, and 3C shadow cache) as pure Python dataclasses.")
    add_bullet(doc, "Service & REST API Layer (simulator/server.py)", "Wraps the simulator in a thread-safe host (`SimulatorEngineHost`) served by Python's built-in `ThreadingHTTPServer` over JSON REST endpoints.")
    add_bullet(doc, "Presentation Layer (simulator/web/)", "Provides an interactive HTML5/CSS3/Vanilla JS dashboard with live address bit slicing, animated traversal paths, hardware state grids, and a Policy Comparison Lab.")

    add_heading_2(doc, "3.2 Address Translation & Bit-Field Partitioning")
    add_figure(
        doc,
        ASSETS / "fig2_address_translation.png",
        "Figure 3.1: Virtual-to-Physical page translation followed by Cache Tag/Index/Offset extraction.",
        width_in=5.8,
    )
    doc.add_page_break()

    # PAGE 14
    add_heading_2(doc, "3.3 Configuration Geometry & Validation Rules")
    add_body(
        doc,
        "Before initializing simulation structures, `SimulatorConfig.validate()` enforces strict architectural invariants: "
        "cache size, block size, and page size must be positive powers of two; block size cannot exceed page size or cache "
        "size; RAM size must be a positive multiple of page size (enabling both power-of-2 frame counts and 3-frame Belady "
        "experiments); and total cache lines must be divisible by the chosen associativity.",
    )
    add_styled_table(
        doc,
        ["Parameter", "Symbol / Field", "Valid Range / Rule", "Default Value"],
        [
            ["Address Width", "address_bits", "8 to 32 bits", "16 bits (64 KB)"],
            ["Cache Size", "cache_size_bytes", "Power of 2 (64 B – 1 KB+)", "256 B (16 lines)"],
            ["Block / Line Size", "block_size_bytes", "Power of 2 <= page_size", "16 B (4 offset bits)"],
            ["Associativity", "associativity", "0 (Full), 1 (DM), 2, 4, ...", "2-Way (8 sets)"],
            ["Cache Policy", "cache_policy", "LRU, FIFO, LFU, RANDOM", "LRU"],
            ["Write Policy", "write_policy", "WRITE_BACK, WRITE_THROUGH", "WRITE_BACK"],
            ["RAM Size", "ram_size_bytes", "Multiple of page_size", "1024 B (16 frames)"],
            ["Page Size", "page_size_bytes", "Power of 2 >= block_size", "64 B (6 offset bits)"],
            ["Page Policy", "page_policy", "LRU, FIFO, CLOCK, OPTIMAL", "LRU"],
            ["Tier Latencies", "cache / ram / disk", "Positive integer cycles", "1 / 50 / 5,000 cy"],
        ],
        col_widths=[1.35, 1.45, 1.8, 1.5],
    )
    doc.add_page_break()

    # PAGE 15
    add_heading_2(doc, "3.4 Core Data Structures & Class Design")
    add_body(
        doc,
        "Every hardware entity is represented by an explicit Python `@dataclass` that serializes cleanly to JSON for frontend "
        "inspection and logging:",
    )
    add_bullet(doc, "CacheLine", "Stores `valid`, `dirty`, `tag`, `block_addr`, `vpn`, `last_used`, `inserted_at`, and `freq` counters.")
    add_bullet(doc, "RamFrame", "Stores `frame_id`, `valid`, `dirty`, `vpn`, `last_used`, `inserted_at`, and `ref_bit` (for Clock).")
    add_bullet(doc, "StepEvent", "Captures the full diagnostic record of one CPU memory access: virtual/physical bit fields, `cache_hit`, `miss_type` (Compulsory/Capacity/Conflict), `ram_hit`, `page_fault`, eviction messages, disk I/O counts, cycle cost, and human-readable traversal path.")
    add_bullet(doc, "MemoryHierarchySimulator", "Maintains `cache_sets`, `ram_frames`, `page_table` (`vpn -> pfn`), `disk_pages`, `seen_blocks`, `fa_lru_blocks` (3C shadow cache), cumulative `stats`, and `history`.")

    add_heading_2(doc, "3.5 Cross-Layer Coherence & Execution Algorithm")
    add_body(
        doc,
        "Each call to `step(MemoryOperation(op, address))` executes a deterministic six-stage pipeline:",
    )
    add_code_block(
        doc,
        "Algorithm 3.1 — Three-Level Access & Coherence Flow",
        "1. Decode virtual address -> (VPN, Page_Offset).\n"
        "2. Check Page Table for VPN:\n"
        "   - If present: RAM Hit -> get PFN, update last_used & ref_bit = True.\n"
        "   - If absent (Page Fault): select free frame or victim via page_policy;\n"
        "     invalidate any CacheLines matching evicted VPN (flushing dirty lines to frame);\n"
        "     if victim frame is dirty -> Disk Write (+5,000 cy); read new VPN from Disk (+5,000 + 50 cy).\n"
        "3. Construct Physical_Addr = (PFN << page_offset_bits) | Page_Offset -> (Tag, Set_Idx, Block_Off).\n"
        "4. Probe CacheSet[Set_Idx] for Valid && Tag match:\n"
        "   - Cache Hit: +1 cy; update LRU/LFU; if Write-Back set dirty=True else write RAM (+50 cy).\n"
        "   - Cache Miss: classify Compulsory/Capacity/Conflict via shadow FA-LRU cache;\n"
        "     allocate/evict victim line (write-back dirty victim to RAM +50 cy) and fill block.",
    )
    doc.add_page_break()

    # PAGE 16
    add_heading_2(doc, "3.6 REST API Specification")
    add_body(
        doc,
        "The web server exposes a concise RESTful JSON API on `http://127.0.0.1:8080` so the frontend stays decoupled from "
        "simulation logic and external scripts can automate batch experiments.",
    )
    add_styled_table(
        doc,
        ["Method", "Endpoint", "Payload / Parameters", "Response"],
        [
            ["GET", "/api/state", "None", "Full simulator snapshot (config, stats, cache, RAM, disk, history)"],
            ["GET", "/api/presets", "None", "Dictionary of 6 curated COA workload presets & configs"],
            ["POST", "/api/init", "{ config, trace }", "Validates config, parses trace, resets state, returns snapshot"],
            ["POST", "/api/step", "{}", "Executes next queued trace operation and returns snapshot + last_event"],
            ["POST", "/api/run", "{}", "Executes all remaining trace operations to completion"],
            ["POST", "/api/reset", "{}", "Rewinds simulator to step 0 while keeping loaded trace"],
            ["POST", "/api/op", "{ op, address }", "Injects an ad-hoc Read/Write operation interactively"],
            ["POST", "/api/compare", "{ config, trace, mode }", "Runs sensitivity sweep across associativity or policy variants"],
        ],
        col_widths=[0.65, 1.35, 1.65, 2.45],
    )

    add_heading_2(doc, "3.7 Hardware & Software Requirements")
    add_bullet(doc, "Runtime Requirements", "Python 3.10+ (tested on Python 3.15.0) using only the Python standard library; any modern browser (Microsoft Edge, Google Chrome, Firefox) on Windows, Linux, or macOS.")
    add_bullet(doc, "Development & Charting Dependencies", "`python-pptx`, `python-docx`, `matplotlib`, `pillow`, and `pymupdf` (isolated inside `.venv` for generating documentation and visual assets).")
    doc.add_page_break()

    # PAGE 17 — Extra design detail: Workload suite design
    add_heading_2(doc, "3.8 Curated Educational Workload Suite Design")
    add_body(
        doc,
        "To demonstrate every core COA memory phenomenon during classroom viva and automated benchmarking, the simulator "
        "includes six pre-configured workload traces:",
    )
    add_styled_table(
        doc,
        ["Preset ID", "Accesses", "Target COA Phenomenon", "Key Metric Highlighted"],
        [
            ["sequential_locality", "64", "Spatial locality across 4 pages (16B blocks)", "75.0% cache hit rate (15.34x speedup)"],
            ["temporal_loop", "32", "Repeated hot working set inside 2 pages", "84.38% cache hit rate, low AMAT"],
            ["conflict_stride", "24", "64B stride mapping to Set 0 in 64B DM cache", "20 conflict misses eliminated at 4-way"],
            ["thrashing_workload", "30", "10 distinct pages competing for 4 RAM frames", "100% page fault rate, AMAT 6,736 cy"],
            ["belady_anomaly", "12", "Reference string 1,2,3,4,1,2,5,1,2,3,4,5", "FIFO faults rise 9 -> 10 at 4 frames"],
            ["mixed_write_policy", "12", "Repeated writes to blocks before eviction", "Write-Back vs. Write-Through cycles"],
        ],
        col_widths=[1.45, 0.7, 2.15, 1.8],
    )
    add_body(
        doc,
        "Users may also edit the trace box freely using `R 0xADDR` or `W 0xADDR` syntax (decimal or hexadecimal, with `#` "
        "inline comments) or inject single manual reads and writes mid-execution to observe dirty bit transitions live.",
    )
    doc.add_page_break()

    # ==================== CHAPTER 4: IMPLEMENTATION DETAILS (PAGES 18-22) ====================
    add_heading_1(doc, "CHAPTER 4: IMPLEMENTATION DETAILS & WALKTHROUGH")
    add_heading_2(doc, "4.1 Core Address Decoding & Cache Probing")
    add_body(
        doc,
        "In `simulator/memory_sim.py`, bit-field extraction uses bitwise shifts and masks derived directly from the validated "
        "geometry properties (`block_offset_bits`, `set_index_bits`, and `page_offset_bits`). This guarantees consistency "
        "across 12-bit, 16-bit, and custom address widths.",
    )
    add_code_block(
        doc,
        "Listing 4.1 — Virtual & Cache Address Bit Extraction (simulator/memory_sim.py)",
        "def decode_virtual_address(self, address: int) -> Tuple[int, int]:\n"
        "    page_offset_mask = (1 << self.config.page_offset_bits) - 1\n"
        "    page_offset = address & page_offset_mask\n"
        "    vpn = address >> self.config.page_offset_bits\n"
        "    return vpn, page_offset\n\n"
        "def decode_cache_address(self, physical_address: int) -> Tuple[int, int, int, int]:\n"
        "    block_offset_mask = (1 << self.config.block_offset_bits) - 1\n"
        "    block_offset = physical_address & block_offset_mask\n"
        "    block_addr = physical_address >> self.config.block_offset_bits\n"
        "    if self.config.set_index_bits > 0:\n"
        "        set_mask = (1 << self.config.set_index_bits) - 1\n"
        "        set_index = block_addr & set_mask\n"
        "        tag = block_addr >> self.config.set_index_bits\n"
        "    else:\n"
        "        set_index, tag = 0, block_addr\n"
        "    return tag, set_index, block_offset, block_addr",
    )
    doc.add_page_break()

    # PAGE 19
    add_heading_2(doc, "4.2 3C Miss Classifier & Cache-RAM Coherence")
    add_body(
        doc,
        "A signature feature of our engine is exact 3C miss attribution using a shadow fully-associative LRU list "
        "(`self.fa_lru_blocks`) sized to `num_cache_lines`. Whenever a virtual block misses in the simulated cache, if it has "
        "never been seen before (`vblock_id not in self.seen_blocks`), it is classified as Compulsory; if it is currently "
        "resident in the shadow fully-associative cache, it is classified as Conflict; otherwise, it is a Capacity miss.",
    )
    add_code_block(
        doc,
        "Listing 4.2 — 3C Shadow Cache & RAM Eviction Invalidation (simulator/memory_sim.py)",
        "def _update_fa_shadow(self, block_addr: int) -> bool:\n"
        "    in_fa = block_addr in self.fa_lru_blocks\n"
        "    if in_fa:\n"
        "        self.fa_lru_blocks.remove(block_addr)\n"
        "        self.fa_lru_blocks.append(block_addr)\n"
        "    else:\n"
        "        if len(self.fa_lru_blocks) >= self.config.num_cache_lines:\n"
        "            self.fa_lru_blocks.pop(0)\n"
        "        self.fa_lru_blocks.append(block_addr)\n"
        "    return in_fa\n\n"
        "def _invalidate_cache_lines_for_vpn(self, vpn: int) -> int:\n"
        "    flushed = 0\n"
        "    for cache_set in self.cache_sets:\n"
        "        for line in cache_set:\n"
        "            if line.valid and line.vpn == vpn:\n"
        "                if line.dirty and self.config.write_policy == WritePolicy.WRITE_BACK.value:\n"
        "                    flushed += 1\n"
        "                line.valid = False\n"
        "                line.dirty = False\n"
        "    return flushed",
    )
    doc.add_page_break()

    # PAGE 20
    add_heading_2(doc, "4.3 Page Replacement Policies (FIFO, LRU, Clock, Optimal)")
    add_body(
        doc,
        "When a Page Fault occurs and all physical RAM frames are occupied, `_select_ram_victim()` chooses a frame according "
        "to the active policy. Clock replacement advances a circular `clock_hand` pointer, clearing each frame's `ref_bit` "
        "until a frame with `ref_bit == False` is encountered. Optimal replacement scans the remaining queued trace to identify "
        "the frame whose VPN will be referenced farthest in the future (or never again).",
    )
    add_code_block(
        doc,
        "Listing 4.3 — RAM Victim Selection (simulator/memory_sim.py)",
        "def _select_ram_victim(self) -> RamFrame:\n"
        "    policy = self.config.page_policy.upper()\n"
        "    if policy == 'FIFO':\n"
        "        return min(self.ram_frames, key=lambda f: f.inserted_at)\n"
        "    if policy == 'LRU':\n"
        "        return min(self.ram_frames, key=lambda f: f.last_used)\n"
        "    if policy == 'CLOCK':\n"
        "        n = len(self.ram_frames)\n"
        "        while True:\n"
        "            frame = self.ram_frames[self.clock_hand]\n"
        "            self.clock_hand = (self.clock_hand + 1) % n\n"
        "            if not frame.ref_bit:\n"
        "                return frame\n"
        "            frame.ref_bit = False\n"
        "    if policy == 'OPTIMAL':\n"
        "        future_vpns = [self.decode_virtual_address(op.address)[0] for op in self._trace_queue[self._trace_cursor:]]\n"
        "        # Pick page never used again, or farthest next use",
    )
    doc.add_page_break()

    # PAGE 21
    add_heading_2(doc, "4.4 Interactive Web Dashboard & Live Inspection")
    add_body(
        doc,
        "Figure 4.1 shows an actual screenshot captured from the running Memory Hierarchy Simulator after executing the 64-step "
        "Sequential Array Scan trace. The top bar provides three views—Live Simulator, Policy Comparison Lab, and Architecture "
        "& Formulas—while the left sidebar exposes all Cache, RAM, and Secondary Memory knobs alongside the trace editor.",
    )
    add_figure(
        doc,
        ASSETS / "ui_live_screenshot.png",
        "Figure 4.1: Live Web Simulator showing Address Anatomy, 3-Level Data Flow, KPIs, and populated Cache/RAM/Disk panels.",
        width_in=6.0,
    )
    add_body(
        doc,
        "Notice how the final read (`R 0x00FC`) is decoded into `Tag = 0x1`, `Set Index = 7`, `Block Offset = 0xC`, and virtual "
        "page `VPN 0x3 -> Frame F3` with `Page Offset = 0x3C`. The animated 3-Level Data Flow banner lights up CPU -> L1 Cache "
        "(HIT) in 1 cycle while bypassing Main RAM and Secondary Storage.",
    )
    doc.add_page_break()

    # PAGE 22
    add_heading_2(doc, "4.5 Deployment & User Operation Manual")
    add_body(
        doc,
        "Because the simulator relies exclusively on the Python standard library and vanilla browser technologies, deployment "
        "requires zero package installation or internet connectivity during viva demonstrations:",
    )
    add_bullet(doc, "Step 1 — Launch Server", "Double-click `Launch_Simulator.bat` on Windows or execute `python run_simulator.py` from the project root. The server binds to `http://127.0.0.1:8080` and automatically opens the default web browser.")
    add_bullet(doc, "Step 2 — Configure Hierarchy", "Choose Cache Size, Block Size, Associativity, Replacement Policy, Write Policy, RAM Size, Page Size, Page Replacement Policy, and latency parameters in the left sidebar.")
    add_bullet(doc, "Step 3 — Select or Author Trace", "Pick one of the six Educational Presets or type custom `R/W 0xADDR` instructions, then click 'Apply Config & Load Trace'.")
    add_bullet(doc, "Step 4 — Step, Play, or Compare", "Use 'Step Next' to inspect individual bit fields and cache line updates, 'Auto Play' with the speed slider for continuous animation, or switch to 'Policy Comparison Lab' to benchmark all associativity/policy variants side by side.")
    add_code_block(
        doc,
        "Listing 4.4 — CLI Options & Unit Test Execution",
        "# Launch web simulator on custom port without auto-opening browser\n"
        "python run_simulator.py --host 127.0.0.1 --port 8080 --no-browser\n\n"
        "# Run the full automated unit test suite\n"
        "python -m unittest discover -s tests -v",
    )
    doc.add_page_break()

    # ==================== CHAPTER 5: TESTING & RESULTS (PAGES 23-27) ====================
    add_heading_1(doc, "CHAPTER 5: TESTING, RESULTS & PERFORMANCE ANALYSIS")
    add_heading_2(doc, "5.1 Automated Unit Test Verification")
    add_body(
        doc,
        "To guarantee functional correctness of every architectural invariant, we developed six automated unit tests in "
        "`tests/test_memory_sim.py`. All six tests executed and passed in 0.002 seconds (`Ran 6 tests in 0.002s — OK`).",
    )
    add_styled_table(
        doc,
        ["Test Case", "Verified Architectural Property", "Result"],
        [
            ["test_bit_geometry_calculation", "Tag (9b), Index (3b), Offset (4b), VPN (10b), Frame count (16)", "PASS"],
            ["test_spatial_locality_hits", "1 compulsory miss + 3 hits across 16B block; 1 page fault", "PASS"],
            ["test_conflict_misses_eliminated_by_associativity", "DM conflict misses (>0) drop to 0 with 20 hits at 4-way", "PASS"],
            ["test_belady_anomaly_under_fifo", "FIFO page faults rise 9 -> 10 (3 -> 4 frames); Optimal < FIFO", "PASS"],
            ["test_write_back_vs_write_through_ram_traffic", "Write-Back absorbs 3 write hits at lower cycle count", "PASS"],
            ["test_dirty_page_swap_out_to_disk", "Dirty RAM frame triggers 1 disk write on swap-out", "PASS"],
        ],
        col_widths=[2.35, 3.05, 0.7],
    )

    add_heading_2(doc, "5.2 Quantitative Results Across Six COA Workloads")
    seq = results["presets"]["sequential_locality"]
    tmp = results["presets"]["temporal_loop"]
    cnf = results["presets"]["conflict_stride"]
    thr = results["presets"]["thrashing_workload"]
    bel = results["presets"]["belady_anomaly"]
    mxw = results["presets"]["mixed_write_policy"]

    add_styled_table(
        doc,
        ["Workload", "Accesses", "Cache Hit %", "3C (C/Cap/Conf)", "Page Faults", "AMAT (cy)", "Speedup"],
        [
            ["Sequential Scan", seq["accesses"], f"{seq['metrics']['cache_hit_rate']}%", f"{seq['stats']['compulsory_misses']}/{seq['stats']['capacity_misses']}/{seq['stats']['conflict_misses']}", seq["stats"]["page_faults"], seq["metrics"]["amat_cycles"], f"{seq['metrics']['speedup_vs_disk']}x"],
            ["Temporal Loop", tmp["accesses"], f"{tmp['metrics']['cache_hit_rate']}%", f"{tmp['stats']['compulsory_misses']}/{tmp['stats']['capacity_misses']}/{tmp['stats']['conflict_misses']}", tmp["stats"]["page_faults"], tmp["metrics"]["amat_cycles"], f"{tmp['metrics']['speedup_vs_disk']}x"],
            ["Conflict Stride (DM)", cnf["accesses"], f"{cnf['metrics']['cache_hit_rate']}%", f"{cnf['stats']['compulsory_misses']}/{cnf['stats']['capacity_misses']}/{cnf['stats']['conflict_misses']}", cnf["stats"]["page_faults"], cnf["metrics"]["amat_cycles"], f"{cnf['metrics']['speedup_vs_disk']}x"],
            ["Page Thrashing", thr["accesses"], f"{thr['metrics']['cache_hit_rate']}%", f"{thr['stats']['compulsory_misses']}/{thr['stats']['capacity_misses']}/{thr['stats']['conflict_misses']}", thr["stats"]["page_faults"], thr["metrics"]["amat_cycles"], f"{thr['metrics']['speedup_vs_disk']}x"],
            ["Belady Trace (FIFO)", bel["accesses"], f"{bel['metrics']['cache_hit_rate']}%", f"{bel['stats']['compulsory_misses']}/{bel['stats']['capacity_misses']}/{bel['stats']['conflict_misses']}", bel["stats"]["page_faults"], bel["metrics"]["amat_cycles"], f"{bel['metrics']['speedup_vs_disk']}x"],
            ["Mixed R/W (WB)", mxw["accesses"], f"{mxw['metrics']['cache_hit_rate']}%", f"{mxw['stats']['compulsory_misses']}/{mxw['stats']['capacity_misses']}/{mxw['stats']['conflict_misses']}", mxw["stats"]["page_faults"], mxw["metrics"]["amat_cycles"], f"{mxw['metrics']['speedup_vs_disk']}x"],
        ],
        col_widths=[1.4, 0.65, 0.85, 1.05, 0.75, 0.75, 0.65],
    )
    doc.add_page_break()

    # PAGE 24
    add_heading_2(doc, "5.3 Locality Analysis: Cache Hit Rate vs. Page Fault Rate")
    add_figure(
        doc,
        ASSETS / "fig3_workload_hit_rates.png",
        "Figure 5.1: Cache hit rates versus page fault rates across the six benchmark workloads.",
        width_in=5.85,
    )
    add_body(
        doc,
        "As shown in Figure 5.1, Sequential Array Scan and Hot Working-Set Loop strongly reward the three-tier hierarchy. "
        "Because each 16-byte cache block holds four consecutive 4-byte reads, Sequential Scan suffers only 16 compulsory "
        "misses out of 64 accesses (75.0% hit rate) and only 4 page faults (6.25% fault rate), achieving a 15.34x speedup over "
        "direct disk access. Temporal Loop reuses a tight 8-block working set across 4 iterations, pushing cache hit rate to "
        "84.38% and speedup to 15.56x. Conversely, Page Thrashing experiences 100.0% page faults because 10 distinct pages "
        "cycle continuously through only 4 RAM frames.",
    )
    doc.add_page_break()

    # PAGE 25
    add_heading_2(doc, "5.4 Cache Associativity & 3C Conflict Miss Elimination")
    add_figure(
        doc,
        ASSETS / "fig4_associativity_3c.png",
        "Figure 5.2: 3C miss breakdown and cache hit rate as associativity increases from Direct-Mapped to Fully Associative.",
        width_in=5.8,
    )
    add_body(
        doc,
        "Figure 5.2 quantifies the impact of cache associativity on the 24-access power-of-2 stride trace (`0x0000, 0x0040, "
        "0x0080, 0x00C0` repeated 6 times within Page 0) on a 64-byte cache (4 lines of 16 B). Under both Direct-Mapped (1-Way) "
        "and 2-Way Set Associative configurations, all four strided blocks hash to Set 0, triggering 4 compulsory misses and "
        "20 conflict misses (0.0% hit rate, AMAT 259.33 cycles). Increasing associativity to 4-Way (or Fully Associative) allows "
        "all four blocks to coexist simultaneously, eliminating all 20 conflict misses, boosting hit rate to 83.33%, and reducing "
        "AMAT to 217.67 cycles.",
    )
    doc.add_page_break()

    # PAGE 26
    add_heading_2(doc, "5.5 Page Replacement Policies & Belady's Anomaly")
    add_figure(
        doc,
        ASSETS / "fig5_page_replacement_belady.png",
        "Figure 5.3: Thrashing workload page faults by policy (left) and Belady's anomaly verification under FIFO (right).",
        width_in=5.85,
    )
    pp = results["page_policy_sweep"]
    add_styled_table(
        doc,
        ["Page Policy", "Page Faults (30 Accesses)", "Disk Reads", "Disk Writes (Dirty)", "AMAT (cycles)", "Total Cycles"],
        [[r["policy"], r["page_faults"], r["disk_reads"], r["disk_writes"], r["amat"], f"{r['total_cycles']:,}"] for r in pp],
        col_widths=[1.0, 1.25, 0.85, 1.15, 0.9, 0.95],
    )
    add_body(
        doc,
        "On the Belady trace (right panel of Figure 5.3), FIFO faults paradoxically rose from 9 (at 3 RAM frames) to 10 "
        "(at 4 RAM frames), confirming Belady's anomaly. Both stack algorithms avoided this pathology: LRU fell from 10 to 8 "
        "faults and Optimal fell from 7 to 6 faults. Under severe thrashing (Table 5.3), FIFO, Clock, and LRU all hit 30 "
        "faults (AMAT 6,736.0 cycles), whereas clairvoyant Optimal reduced faults to 22 and dirty swap-outs from 10 to 7.",
    )
    doc.add_page_break()

    # PAGE 27
    add_heading_2(doc, "5.6 AMAT Comparison & Write Policy Trade-offs")
    add_figure(
        doc,
        ASSETS / "fig6_amat_comparison.png",
        "Figure 5.4: Log-scale AMAT comparison across all six benchmark workloads.",
        width_in=5.8,
    )
    add_body(
        doc,
        "Figure 5.4 highlights the dramatic sensitivity of AMAT to secondary storage traffic. Healthy locality workloads "
        "(Sequential Scan at 326.0 cycles, Temporal Loop at 321.31 cycles, and Conflict Stride at 259.33 cycles—where all 24 "
        "accesses stayed within a single RAM page after 1 cold fault) achieve low AMAT. Once page faults multiply—such as "
        "Mixed R/W (4 faults across 12 accesses, AMAT 1,696.83 cycles) or Page Thrashing (30 faults + 10 dirty disk writes, "
        "AMAT 6,736.0 cycles, 0.74x slower than raw disk reads due to swap-out overhead)—system performance collapses.",
    )
    add_body(
        doc,
        "Similarly, comparing Write-Back against Write-Through on write-heavy traces shows that Write-Back absorbs repeated "
        "stores inside cache at 1 cycle per write hit, propagating modified data to RAM (and eventually disk) only upon eviction.",
    )
    doc.add_page_break()

    # ==================== CHAPTER 6: CONCLUSION & FUTURE SCOPE (PAGES 28-29) ====================
    add_heading_1(doc, "CHAPTER 6: CONCLUSION & FUTURE ENHANCEMENTS")
    add_heading_2(doc, "6.1 Summary of Project Contributions")
    add_body(
        doc,
        "Group 5 successfully designed, built, tested, and evaluated a comprehensive Memory Hierarchy Simulator unifying "
        "Cache Memory (SRAM), Main Memory (RAM), and Secondary Memory (SSD/HDD). Unlike single-layer teaching applets, our "
        "working model accurately couples virtual-to-physical page translation with cache indexing, dirty-bit propagation, "
        "3C miss classification, and disk swap-outs.",
    )
    add_bullet(doc, "Deterministic Python Engine", "Clean, zero-dependency implementation in `simulator/memory_sim.py` verified by 6 passing unit tests covering spatial locality, conflict miss elimination, Belady's anomaly, write-back savings, and dirty swap-outs.")
    add_bullet(doc, "Interactive Web Dashboard", "Live step-by-step visualization of address bit slicing, 3-level traversal paths, cache lines, RAM frames, page table mappings, and disk I/O counters, plus a Policy Comparison Lab.")
    add_bullet(doc, "Empirical COA Insights", "Benchmarks confirm 15.34x–19.28x speedups on localized workloads, 100% conflict miss elimination via 4-way associativity, and exact reproduction of Belady's anomaly under FIFO.")

    add_heading_2(doc, "6.2 Educational and Engineering Impact")
    add_body(
        doc,
        "As an instructional aid for Computer Organization and Architecture, the simulator transforms abstract formulas into "
        "observable hardware state transitions. Students can immediately see why power-of-2 array strides thrash direct-mapped "
        "caches, why Write-Back reduces DRAM bus saturation, and how exceeding physical RAM capacity triggers catastrophic thrashing.",
    )
    doc.add_page_break()

    # PAGE 29
    add_heading_2(doc, "6.3 Current Limitations")
    add_bullet(doc, "Single-Core Execution", "The current model simulates a single stream of CPU memory operations without multi-core contention or coherence traffic.")
    add_bullet(doc, "Single Cache Level", "Only a unified L1 cache is simulated directly above RAM, omitting split L1i/L1d caches and unified L2/L3 tiers.")
    add_bullet(doc, "Implicit Zero-Cycle Page Table Hit", "Page Table lookups are assumed to hit in a TLB/MMU without modeling separate TLB miss page-walk cycles.")

    add_heading_2(doc, "6.4 Future Scope and Planned Extensions")
    add_bullet(doc, "Multi-Level Cache Hierarchy (L1i/L1d, L2, L3) + TLB", "Extend `MemoryHierarchySimulator` into a configurable N-level pipeline with inclusive/non-inclusive/exclusive policies and an explicit Translation Lookaside Buffer (TLB).")
    add_bullet(doc, "Real Benchmark Trace Importers", "Add parsers for Valgrind Lackey, Intel PIN, and QEMU memory address traces so users can replay real C/C++ sorting, matrix-multiplication, and graph-traversal workloads.")
    add_bullet(doc, "Multi-Core MESI Coherence Simulator", "Introduce 2 to 4 parallel processor cores with private L1 caches connected over a snooping bus implementing Modified-Exclusive-Shared-Invalid (MESI) state transitions.")
    add_bullet(doc, "Exportable CSV/JSON Lab Reports", "Allow students to export step logs and comparison tables directly from the browser for laboratory submission.")
    doc.add_page_break()

    # ==================== PAGE 30: REFERENCES & APPENDIX ====================
    add_heading_1(doc, "REFERENCES")
    refs = [
        "[1] J. L. Hennessy and D. A. Patterson, Computer Architecture: A Quantitative Approach, 6th ed., Morgan Kaufmann, 2017.",
        "[2] D. A. Patterson and J. L. Hennessy, Computer Organization and Design: The Hardware/Software Interface, 6th ed., Morgan Kaufmann, 2020.",
        "[3] W. Stallings, Computer Organization and Architecture: Designing for Performance, 11th ed., Pearson, 2019.",
        "[4] A. S. Tanenbaum and H. Bos, Modern Operating Systems, 4th ed., Pearson, 2014 (Virtual Memory & Page Replacement).",
        "[5] L. A. Belady, \"A study of replacement algorithms for a virtual-storage computer,\" IBM Systems Journal, vol. 5, no. 2, pp. 78–101, 1966.",
        "[6] M. D. Hill and A. J. Smith, \"Evaluating associativity in CPU caches,\" IEEE Transactions on Computers, vol. 38, no. 12, pp. 1612–1630, 1989.",
        "[7] W. A. Wulf and S. A. McKee, \"Hitting the memory wall: Implications of the obvious,\" ACM SIGARCH Computer Architecture News, vol. 23, no. 1, pp. 20–24, 1995.",
    ]
    for rf in refs:
        add_body(doc, rf, space_after=4)

    add_heading_1(doc, "APPENDIX A: PROJECT REPOSITORY & TRACE SYNTAX")
    add_styled_table(
        doc,
        ["Path", "Description"],
        [
            ["run_simulator.py / Launch_Simulator.bat", "One-click launcher starting local HTTP server and browser UI"],
            ["simulator/memory_sim.py", "Core 3-level Cache, RAM, Disk simulation engine & 6 presets"],
            ["simulator/server.py", "Standard-library multi-threaded REST server (/api/*)"],
            ["simulator/web/{index.html,styles.css,app.js}", "Interactive visualization dashboard & Policy Comparison Lab"],
            ["tests/test_memory_sim.py", "Automated 6-case unittest verification suite"],
            ["Memory_Hierarchy_Simulator_Group5.pptx", "11-slide project presentation deck"],
        ],
        col_widths=[2.5, 3.6],
    )
    add_code_block(
        doc,
        "Appendix A.2 — Custom Memory Trace Format",
        "# Comments start with '#'; addresses may be hex (0x...) or decimal\n"
        "R 0x0000    # Read 16-bit virtual address 0x0000\n"
        "W 0x0044    # Write to virtual address 0x0044 (sets cache & RAM dirty bit)",
    )

    doc.save(OUT_DOCX)
    print(f"Saved report DOCX to {OUT_DOCX}")


if __name__ == "__main__":
    build_report()
