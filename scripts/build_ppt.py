"""
Generates the 11-slide PowerPoint Presentation for COA Group 5:
  Memory Hierarchy Simulator (Cache, RAM and Secondary Memory)
Output: Memory_Hierarchy_Simulator_Group5.pptx
"""

from __future__ import annotations

import json
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
OUT_PPTX = ROOT / "Memory_Hierarchy_Simulator_Group5.pptx"

NAVY = RGBColor(15, 23, 42)
SLATE = RGBColor(30, 41, 59)
BODY_TXT = RGBColor(51, 65, 85)
MUTED = RGBColor(100, 116, 139)
BG_LIGHT = RGBColor(248, 250, 252)
WHITE = RGBColor(255, 255, 255)
SKY = RGBColor(2, 132, 199)
TEAL = RGBColor(13, 148, 136)
AMBER = RGBColor(217, 119, 6)
BORDER = RGBColor(203, 213, 225)
CARD_BG = RGBColor(255, 255, 255)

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


def set_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, tag: str, slide_num: int, total: int = 11) -> None:
    set_bg(slide, BG_LIGHT)
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.12))
    bar.fill.solid()
    bar.fill.fore_color.rgb = SKY
    bar.line.fill.background()

    # Category pill
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(0.28), Inches(2.5), Inches(0.32))
    pill.fill.solid()
    pill.fill.fore_color.rgb = RGBColor(224, 242, 254)
    pill.line.fill.background()
    tf = pill.text_frame
    tf.word_wrap = False
    p = tf.paragraphs[0]
    p.text = tag.upper()
    p.alignment = PP_ALIGN.CENTER
    p.font.size = Pt(10)
    p.font.bold = True
    p.font.color.rgb = SKY

    # Slide title
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.62), Inches(12.2), Inches(0.55))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(25)
    p.font.bold = True
    p.font.color.rgb = NAVY

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.05), Inches(12.2), Inches(0.32))
    fp = ft.text_frame.paragraphs[0]
    fp.text = f"COA Project — Group 5  |  Memory Hierarchy Simulator (Cache, RAM & Secondary Memory)          Slide {slide_num} / {total}"
    fp.font.size = Pt(10)
    fp.font.color.rgb = MUTED


def add_card(slide, x: float, y: float, w: float, h: float, title: str = "", accent: RGBColor = SKY):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    card.adjustments[0] = 0.03
    card.fill.solid()
    card.fill.fore_color.rgb = CARD_BG
    card.line.color.rgb = BORDER
    card.line.width = Pt(1)

    if title:
        strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.08), Inches(0.45))
        strip.fill.solid()
        strip.fill.fore_color.rgb = accent
        strip.line.fill.background()

        tb = slide.shapes.add_textbox(Inches(x + 0.18), Inches(y + 0.08), Inches(w - 0.3), Inches(0.38))
        p = tb.text_frame.paragraphs[0]
        p.text = title
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = NAVY
    return card


def add_bullets(slide, x: float, y: float, w: float, h: float, items: list[tuple[str, str]], font_size: int = 12.5):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(7)
        r1 = p.add_run()
        r1.text = f"• {lead}: " if lead else "• "
        r1.font.bold = True
        r1.font.size = Pt(font_size)
        r1.font.color.rgb = NAVY
        r2 = p.add_run()
        r2.text = body
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = BODY_TXT


def build_deck() -> None:
    results = json.loads((ASSETS / "experiment_results.json").read_text(encoding="utf-8"))
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # SLIDE 1: TITLE SLIDE
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)
    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.25), Inches(7.5))
    accent.fill.solid()
    accent.fill.fore_color.rgb = SKY
    accent.line.fill.background()

    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.75), Inches(4.5), Inches(0.42))
    badge.fill.solid()
    badge.fill.fore_color.rgb = RGBColor(30, 58, 138)
    badge.line.color.rgb = SKY
    bp = badge.text_frame.paragraphs[0]
    bp.text = "COMPUTER ORGANIZATION & ARCHITECTURE  |  GROUP 5"
    bp.alignment = PP_ALIGN.CENTER
    bp.font.size = Pt(11)
    bp.font.bold = True
    bp.font.color.rgb = RGBColor(186, 230, 253)

    tb = s1.shapes.add_textbox(Inches(0.8), Inches(1.4), Inches(11.6), Inches(1.4))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Memory Hierarchy Simulator"
    p.font.size = Pt(40)
    p.font.bold = True
    p.font.color.rgb = WHITE
    p2 = tf.add_paragraph()
    p2.text = "Interactive Modeling of Cache (SRAM), Main Memory (RAM) & Secondary Memory"
    p2.font.size = Pt(19)
    p2.font.color.rgb = RGBColor(125, 211, 252)

    # Team table card (2 columns of 5 members)
    panel = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(3.1), Inches(11.7), Inches(3.25))
    panel.adjustments[0] = 0.03
    panel.fill.solid()
    panel.fill.fore_color.rgb = SLATE
    panel.line.color.rgb = RGBColor(71, 85, 105)

    hdr = s1.shapes.add_textbox(Inches(1.05), Inches(3.22), Inches(11.2), Inches(0.38))
    hp = hdr.text_frame.paragraphs[0]
    hp.text = "Project Team Members (Group 5)"
    hp.font.size = Pt(14)
    hp.font.bold = True
    hp.font.color.rgb = RGBColor(56, 189, 248)

    for col_idx, chunk in enumerate([TEAM_MEMBERS[:5], TEAM_MEMBERS[5:]]):
        tx = Inches(1.05 + col_idx * 5.85)
        tbl_shape = s1.shapes.add_table(6, 3, tx, Inches(3.68), Inches(5.45), Inches(2.4))
        tbl = tbl_shape.table
        tbl.columns[0].width = Inches(0.65)
        tbl.columns[1].width = Inches(1.85)
        tbl.columns[2].width = Inches(2.95)
        headers = ["S.No", "Roll Number", "Student Name"]
        for c, htxt in enumerate(headers):
            cell = tbl.cell(0, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = SKY
            cp = cell.text_frame.paragraphs[0]
            cp.text = htxt
            cp.font.size = Pt(10.5)
            cp.font.bold = True
            cp.font.color.rgb = WHITE
        for r, (sno, roll, name) in enumerate(chunk, start=1):
            for c, val in enumerate([sno, roll, name]):
                cell = tbl.cell(r, c)
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(15, 23, 42) if r % 2 else RGBColor(22, 33, 54)
                cp = cell.text_frame.paragraphs[0]
                cp.text = val
                cp.font.size = Pt(10.5)
                cp.font.color.rgb = RGBColor(226, 232, 240)

    ft1 = s1.shapes.add_textbox(Inches(0.8), Inches(6.6), Inches(11.7), Inches(0.45))
    fp1 = ft1.text_frame.paragraphs[0]
    fp1.text = "Department of Computer Science & Engineering  |  Academic Year 2026–27"
    fp1.font.size = Pt(12)
    fp1.font.color.rgb = RGBColor(148, 163, 184)

    # SLIDE 2: PROBLEM STATEMENT & OBJECTIVES
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "Problem Statement & Project Objectives", "Motivation", 2)

    add_card(s2, 0.55, 1.35, 6.0, 5.4, "The Processor–Memory Speed Gap", AMBER)
    add_bullets(s2, 0.78, 1.95, 5.5, 4.6, [
        ("Memory Wall", "CPU clock speeds outpace DRAM and secondary storage latencies by orders of magnitude (1 cycle vs. 50–100+ cycles for RAM and thousands for disk)."),
        ("Opaque Hardware Behavior", "Students learn cache mapping, page faults, and replacement policies statically on paper without observing dynamic state transitions."),
        ("Locality Sensitivity", "Small changes in stride, associativity, or working-set size drastically alter AMAT and cause thrashing or conflict misses."),
        ("Need for Unified Tooling", "Most educational applets simulate only cache OR only virtual memory paging, hiding cross-layer interactions like dirty page swap-outs."),
    ], font_size=13)

    add_card(s2, 6.8, 1.35, 5.95, 5.4, "Project Objectives & Deliverables", TEAL)
    add_bullets(s2, 7.02, 1.95, 5.5, 4.6, [
        ("3-Tier Unified Simulator", "Build an accurate, deterministic simulator covering Cache (SRAM), Main Memory (RAM), and Secondary Storage (Disk/SSD)."),
        ("Full Policy Configurability", "Support Direct-Mapped, N-Way Set Associative, and Fully Associative caches with LRU, FIFO, LFU, Random, and Write-Back/Through."),
        ("Virtual Memory & Paging", "Implement Page Table lookup, Page Fault handling, Clock/LRU/FIFO/Optimal replacement, and dirty cache flush on page eviction."),
        ("3C Miss & AMAT Analytics", "Classify Compulsory, Capacity, and Conflict misses automatically and compute live AMAT and speedup over baseline disk access."),
        ("Interactive Web Visualization", "Provide step-by-step execution, live bit-field anatomy, and a Policy Comparison Lab for empirical sensitivity studies."),
    ], font_size=13)

    # SLIDE 3: THREE-LEVEL MEMORY HIERARCHY OVERVIEW
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "Three-Level Memory Hierarchy Principles", "COA Foundations", 3)

    add_card(s3, 0.55, 1.35, 6.2, 5.4, "Hierarchy Pyramid & Trade-offs", SKY)
    s3.shapes.add_picture(str(ASSETS / "fig1_hierarchy_pyramid.png"), Inches(0.7), Inches(1.92), width=Inches(5.9))

    add_card(s3, 7.0, 1.35, 5.75, 2.55, "Principle of Locality", TEAL)
    add_bullets(s3, 7.2, 1.88, 5.35, 1.9, [
        ("Temporal Locality", "Recently accessed instructions/data are likely to be referenced again soon (exploited by keeping hot blocks in Cache & frames in RAM)."),
        ("Spatial Locality", "Addresses near a recent reference are likely to be accessed soon (exploited via multi-byte Cache Blocks and multi-block RAM Pages)."),
    ], font_size=12)

    add_card(s3, 7.0, 4.08, 5.75, 2.67, "Simulated Technology Parameters", AMBER)
    tbl3 = s3.shapes.add_table(4, 4, Inches(7.2), Inches(4.62), Inches(5.35), Inches(1.95)).table
    rows3 = [
        ["Level", "Tech", "Default Size", "Latency"],
        ["L1 Cache", "SRAM", "64 B – 1 KB", "1 cycle"],
        ["Main RAM", "DRAM", "192 B – 4 KB", "50 cycles"],
        ["Secondary", "SSD/HDD", "64 KB Space", "5,000 cycles"],
    ]
    for r, row in enumerate(rows3):
        for c, val in enumerate(row):
            cell = tbl3.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = SKY if r == 0 else (BG_LIGHT if r % 2 else WHITE)
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(11)
            p.font.bold = (r == 0 or c == 0)
            p.font.color.rgb = WHITE if r == 0 else NAVY

    # SLIDE 4: SYSTEM ARCHITECTURE & SOFTWARE DESIGN
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "System Architecture & Implementation Stack", "Architecture", 4)

    tiers4 = [
        ("1. Core Simulation Engine", "simulator/memory_sim.py", SKY, [
            ("Pure Python Engine", "Zero external runtime dependencies; deterministic execution."),
            ("Data Structures", "CacheLine, RamFrame, PageTable dict, DiskPages backing store, StepEvent."),
            ("Shadow Cache (3C)", "Maintains a fully-associative LRU shadow structure to separate Capacity vs. Conflict misses."),
        ]),
        ("2. REST API & Web Server", "simulator/server.py", TEAL, [
            ("ThreadingHTTPServer", "Built-in Python stdlib server exposing JSON endpoints."),
            ("Interactive Endpoints", "/api/init, /api/step, /api/run, /api/reset, /api/op, /api/compare."),
            ("One-Click Launch", "run_simulator.py and Launch_Simulator.bat auto-open browser."),
        ]),
        ("3. Interactive UI & Verification", "simulator/web/ & tests/", AMBER, [
            ("Live Dashboard", "HTML5/CSS3/JS visualizer with animated CPU-Cache-RAM-Disk data path."),
            ("Comparison Lab", "Side-by-side policy sweeps with live charts and AMAT tables."),
            ("Automated Unit Tests", "6 unittest cases verifying 3C misses, Belady's anomaly, and write-back."),
        ]),
    ]
    for idx, (title, sub, col, pts) in enumerate(tiers4):
        x = 0.55 + idx * 4.18
        add_card(s4, x, 1.38, 3.92, 5.35, title, col)
        sub_tb = s4.shapes.add_textbox(Inches(x + 0.18), Inches(1.88), Inches(3.55), Inches(0.32))
        sp = sub_tb.text_frame.paragraphs[0]
        sp.text = sub
        sp.font.size = Pt(11)
        sp.font.bold = True
        sp.font.color.rgb = col
        add_bullets(s4, x + 0.18, 2.28, 3.55, 4.2, pts, font_size=12.5)

    # SLIDE 5: ADDRESS TRANSLATION & BIT-FIELD MAPPING
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "Virtual-to-Physical & Cache Address Translation", "Addressing", 5)

    add_card(s5, 0.55, 1.35, 12.2, 3.55, "End-to-End Bit Partitioning Pipeline", SKY)
    s5.shapes.add_picture(str(ASSETS / "fig2_address_translation.png"), Inches(3.55), Inches(1.86), height=Inches(2.95))

    add_card(s5, 0.55, 5.05, 5.95, 1.75, "Cache Bit Geometry Equations", TEAL)
    add_bullets(s5, 0.75, 5.52, 5.55, 1.2, [
        ("Block Offset Bits", "log2(Block Size) = log2(16) = 4 bits."),
        ("Set Index Bits", "log2(Cache Lines / Associativity) = log2(16 / 2) = 3 bits."),
        ("Tag Bits", "Address Bits − Set Index − Block Offset = 16 − 3 − 4 = 9 bits."),
    ], font_size=11.5)

    add_card(s5, 6.75, 5.05, 6.0, 1.75, "Virtual Memory Geometry Equations", AMBER)
    add_bullets(s5, 6.95, 5.52, 5.6, 1.2, [
        ("Page Offset Bits", "log2(Page Size) = log2(64) = 6 bits (preserved across translation)."),
        ("Virtual Page Number (VPN)", "16 − 6 = 10 bits mapped via Page Table to Physical Frame (PFN)."),
        ("Physical Address", "(PFN << Page Offset Bits) | Page Offset, routed to Cache lookup."),
    ], font_size=11.5)

    # SLIDE 6: CACHE POLICIES & 3C MISS CLASSIFICATION
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "Cache Architecture, Policies & 3C Miss Model", "Level 1: Cache", 6)

    add_card(s6, 0.55, 1.35, 4.0, 5.4, "Mapping & Replacement", SKY)
    add_bullets(s6, 0.75, 1.92, 3.6, 4.6, [
        ("Direct-Mapped (1-Way)", "Each block maps to exactly 1 line; fast lookup, prone to conflict misses."),
        ("N-Way Set Associative", "Blocks map to a set of N ways (2-Way, 4-Way); balances hardware cost and hit rate."),
        ("Fully Associative", "Any block fits anywhere; zero conflict misses."),
        ("Replacement Policies", "LRU (recency), FIFO (arrival order), LFU (frequency + LRU tie-break), and Random."),
    ], font_size=12)

    add_card(s6, 4.72, 1.35, 3.9, 5.4, "Write Consistency Policies", TEAL)
    add_bullets(s6, 4.92, 1.92, 3.5, 4.6, [
        ("Write-Back + Write-Allocate", "Writes modify only the cache line and set a Dirty bit (D=1). RAM is updated only when the dirty line is evicted."),
        ("Benefit of Write-Back", "Absorbs repeated writes to the same block at 1-cycle cache latency."),
        ("Write-Through + No-Write-Alloc", "Every write propagates immediately to RAM (+50 cycles); write misses bypass cache."),
        ("RAM Dirty Propagation", "Dirty cache write-backs also mark the backing RAM frame dirty for disk sync."),
    ], font_size=12)

    add_card(s6, 8.8, 1.35, 3.95, 5.4, "3C Miss Classification", AMBER)
    add_bullets(s6, 9.0, 1.92, 3.55, 4.6, [
        ("Compulsory (Cold) Miss", "First-ever access to a virtual block; unavoidable regardless of cache size or associativity."),
        ("Capacity Miss", "Working set exceeds total cache capacity; occurs even in a fully-associative LRU shadow cache."),
        ("Conflict Miss", "Block would have hit in a fully-associative cache of identical capacity, but collided in a specific set."),
        ("Diagnostic Value", "Guides hardware sizing (larger cache vs. higher associativity)."),
    ], font_size=12)

    # SLIDE 7: RAM PAGING, PAGE FAULTS & SECONDARY STORAGE
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "Main Memory Paging & Secondary Storage Swap", "Level 2 & Level 3", 7)

    add_card(s7, 0.55, 1.35, 6.0, 5.4, "Page Fault & Replacement Mechanics", TEAL)
    add_bullets(s7, 0.75, 1.95, 5.6, 4.5, [
        ("Page Table Lookup", "Translates VPN -> Physical Frame Number (PFN). On hit, updates LRU timestamp and Reference bit."),
        ("Page Fault Trigger", "When VPN is absent from RAM, the OS/MMU allocates a free frame or selects a victim frame."),
        ("4 Replacement Policies", "FIFO (oldest arrival), LRU (least recently used), Clock (Second-Chance circular hand), Optimal (Belady's lookahead)."),
        ("Cache Coherence on Eviction", "Evicting a RAM frame automatically invalidates its cached lines and flushes dirty lines before swap-out."),
    ], font_size=12.5)

    add_card(s7, 6.8, 1.35, 5.95, 5.4, "Secondary Storage & AMAT Formulation", AMBER)
    add_bullets(s7, 7.0, 1.95, 5.55, 2.7, [
        ("Backing Store I/O", "Every Page Fault incurs a Disk Read (+5,000 cycles). Evicting a dirty frame incurs an extra Disk Write (+5,000 cycles)."),
        ("Thrashing Detection", "When active working-set pages exceed physical RAM frames, page fault rate spikes toward 100% and AMAT explodes."),
    ], font_size=12.5)

    fbox = s7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.05), Inches(4.8), Inches(5.45), Inches(1.65))
    fbox.fill.solid()
    fbox.fill.fore_color.rgb = NAVY
    fbox.line.color.rgb = SKY
    fp7 = fbox.text_frame
    fp7.word_wrap = True
    p_eq1 = fp7.paragraphs[0]
    p_eq1.text = "Average Memory Access Time (AMAT)"
    p_eq1.font.size = Pt(12)
    p_eq1.font.bold = True
    p_eq1.font.color.rgb = RGBColor(56, 189, 248)
    p_eq2 = fp7.add_paragraph()
    p_eq2.text = "AMAT = T_cache + MR_cache × (T_RAM + MR_RAM × T_disk)"
    p_eq2.font.size = Pt(13)
    p_eq2.font.bold = True
    p_eq2.font.color.rgb = WHITE
    p_eq3 = fp7.add_paragraph()
    p_eq3.text = "Speedup vs. Disk = (N × T_disk) / Total_Cycles"
    p_eq3.font.size = Pt(11.5)
    p_eq3.font.color.rgb = RGBColor(167, 243, 208)

    # SLIDE 8: LIVE WORKING MODEL SHOWCASE
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "Working Model: Interactive Web Simulator", "Live Demo", 8)

    s8.shapes.add_picture(str(ASSETS / "ui_live_screenshot.png"), Inches(0.55), Inches(1.32), width=Inches(8.55))

    add_card(s8, 9.3, 1.32, 3.45, 5.45, "Key Interactive Features", SKY)
    add_bullets(s8, 9.48, 1.88, 3.1, 4.7, [
        ("Live Address Bar", "Displays Tag, Set Index, Block Offset, and VPN -> PFN for every step."),
        ("3-Level Flow Diagram", "Highlights CPU -> Cache -> RAM -> Disk path with cycle cost."),
        ("Hardware State Grids", "Inspects Valid/Dirty bits, LRU timestamps, Page Table, and Disk I/O."),
        ("6 Preset Traces", "Sequential, Temporal Loop, Conflict Stride, Thrashing, Belady, Mixed R/W."),
        ("Policy Comparison Lab", "Generates side-by-side Hit Rate and AMAT bar charts."),
    ], font_size=11.5)

    # SLIDE 9: EXPERIMENTAL RESULTS — WORKLOADS & ASSOCIATIVITY
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "Results: Workload Locality & 3C Conflict Elimination", "Evaluation (1/2)", 9)

    add_card(s9, 0.55, 1.32, 6.05, 4.15, "Hit Rate vs. Page Fault Rate (6 Workloads)", SKY)
    s9.shapes.add_picture(str(ASSETS / "fig3_workload_hit_rates.png"), Inches(0.68), Inches(1.86), width=Inches(5.8))

    add_card(s9, 6.75, 1.32, 6.0, 4.15, "Associativity Impact on Conflict Misses", TEAL)
    s9.shapes.add_picture(str(ASSETS / "fig4_associativity_3c.png"), Inches(6.88), Inches(1.86), width=Inches(5.75))

    seq = results["presets"]["sequential_locality"]
    tmp = results["presets"]["temporal_loop"]
    sw = results["associativity_sweep"]
    add_card(s9, 0.55, 5.62, 12.2, 1.25, "Key Observations from Simulated Runs", AMBER)
    obs9 = s9.shapes.add_textbox(Inches(0.75), Inches(6.05), Inches(11.8), Inches(0.75))
    tf9 = obs9.text_frame
    tf9.word_wrap = True
    p9 = tf9.paragraphs[0]
    p9.text = (
        f"• Spatial & Temporal Locality: Sequential Scan achieved {seq['metrics']['cache_hit_rate']}% cache hit rate "
        f"({seq['metrics']['speedup_vs_disk']}x speedup vs. disk); Temporal Loop reached {tmp['metrics']['cache_hit_rate']}%.\n"
        f"• Conflict Elimination: On the 24-access stride trace, 1-Way & 2-Way suffered {sw[0]['conflict']} conflict misses (0% hit rate), "
        f"whereas 4-Way & Fully Associative eliminated all conflict misses and jumped to {sw[2]['cache_hit_rate']}% hit rate."
    )
    p9.font.size = Pt(11.5)
    p9.font.color.rgb = BODY_TXT

    # SLIDE 10: EXPERIMENTAL RESULTS — BELADY'S ANOMALY & AMAT
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "Results: Page Replacement, Belady's Anomaly & AMAT", "Evaluation (2/2)", 10)

    add_card(s10, 0.55, 1.32, 6.15, 4.15, "Paging Policies & Belady's Anomaly", SKY)
    s10.shapes.add_picture(str(ASSETS / "fig5_page_replacement_belady.png"), Inches(0.65), Inches(1.88), width=Inches(5.95))

    add_card(s10, 6.85, 1.32, 5.9, 4.15, "AMAT Across Workloads (Log Scale)", AMBER)
    s10.shapes.add_picture(str(ASSETS / "fig6_amat_comparison.png"), Inches(6.98), Inches(1.88), width=Inches(5.65))

    thr = results["presets"]["thrashing_workload"]
    bel = results["belady_sweep"]
    add_card(s10, 0.55, 5.62, 12.2, 1.25, "Verified Quantitative Findings", TEAL)
    obs10 = s10.shapes.add_textbox(Inches(0.75), Inches(6.05), Inches(11.8), Inches(0.75))
    tf10 = obs10.text_frame
    tf10.word_wrap = True
    p10 = tf10.paragraphs[0]
    p10.text = (
        f"• Belady's Anomaly Reproduced: Under FIFO, page faults increased from {bel[0]['FIFO']} (3 frames) to {bel[1]['FIFO']} (4 frames), "
        f"while stack algorithms LRU ({bel[0]['LRU']}->{bel[1]['LRU']}) and Optimal ({bel[0]['OPTIMAL']}->{bel[1]['OPTIMAL']}) decreased monotonically.\n"
        f"• Thrashing Penalty: When 10 pages competed for 4 RAM frames, AMAT spiked to {thr['metrics']['amat_cycles']} cycles "
        f"(with {thr['stats']['disk_writes']} dirty swap-outs), vs. {tmp['metrics']['amat_cycles']} cycles for Temporal Loop."
    )
    p10.font.size = Pt(11.5)
    p10.font.color.rgb = BODY_TXT

    # SLIDE 11: CONCLUSION & FUTURE SCOPE
    s11 = prs.slides.add_slide(blank)
    set_bg(s11, NAVY)
    bar11 = s11.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
    bar11.fill.solid()
    bar11.fill.fore_color.rgb = TEAL
    bar11.line.fill.background()

    tb11 = s11.shapes.add_textbox(Inches(0.8), Inches(0.6), Inches(11.7), Inches(0.7))
    p11 = tb11.text_frame.paragraphs[0]
    p11.text = "Conclusion, Future Scope & Q&A"
    p11.font.size = Pt(30)
    p11.font.bold = True
    p11.font.color.rgb = WHITE

    for idx, (ctitle, ccol, items) in enumerate([
        ("Project Takeaways", SKY, [
            ("Unified 3-Tier Simulation", "Accurately couples Cache, RAM Page Table, and Secondary Disk swap-outs in one interactive tool."),
            ("Verified Correctness", "All 6 unit tests pass, reproducing locality, 3C conflict elimination, Write-Back savings, and Belady's anomaly."),
            ("Zero-Friction Demo", "Runs locally via Python stdlib + browser with live step-by-step hardware inspection."),
        ]),
        ("Future Enhancements", AMBER, [
            ("Multi-Level Cache + TLB", "Add split L1i/L1d, unified L2/L3 inclusive/exclusive caches, and a Translation Lookaside Buffer (TLB)."),
            ("Real Program Trace Import", "Parse Valgrind/PIN/QEMU memory traces to benchmark real sorting and matrix-multiply kernels."),
            ("Multi-Core Coherence", "Extend to dual-core snooping MESI cache coherence protocol visualization."),
        ]),
    ]):
        cx = 0.8 + idx * 6.0
        box = s11.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(cx), Inches(1.55), Inches(5.7), Inches(3.9))
        box.fill.solid()
        box.fill.fore_color.rgb = SLATE
        box.line.color.rgb = ccol
        tbox = s11.shapes.add_textbox(Inches(cx + 0.25), Inches(1.75), Inches(5.2), Inches(0.4))
        tp = tbox.text_frame.paragraphs[0]
        tp.text = ctitle
        tp.font.size = Pt(17)
        tp.font.bold = True
        tp.font.color.rgb = RGBColor(125, 211, 252) if idx == 0 else RGBColor(253, 224, 71)

        btb = s11.shapes.add_textbox(Inches(cx + 0.25), Inches(2.25), Inches(5.2), Inches(3.0))
        btf = btb.text_frame
        btf.word_wrap = True
        for i, (lead, body) in enumerate(items):
            bp = btf.paragraphs[0] if i == 0 else btf.add_paragraph()
            bp.space_after = Pt(10)
            r1 = bp.add_run()
            r1.text = f"• {lead}: "
            r1.font.bold = True
            r1.font.size = Pt(13)
            r1.font.color.rgb = WHITE
            r2 = bp.add_run()
            r2.text = body
            r2.font.size = Pt(13)
            r2.font.color.rgb = RGBColor(203, 213, 225)

    thanks = s11.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(5.75), Inches(11.7), Inches(1.1))
    thanks.fill.solid()
    thanks.fill.fore_color.rgb = RGBColor(12, 74, 110)
    thanks.line.color.rgb = SKY
    thp = thanks.text_frame
    thp.word_wrap = True
    p_th1 = thp.paragraphs[0]
    p_th1.text = "Thank You!  —  Questions & Live Simulator Demonstration"
    p_th1.alignment = PP_ALIGN.CENTER
    p_th1.font.size = Pt(20)
    p_th1.font.bold = True
    p_th1.font.color.rgb = WHITE
    p_th2 = thp.add_paragraph()
    p_th2.text = "COA Group 5  |  Roll Nos. 24210101020 – 242101011369  |  Launch_Simulator.bat"
    p_th2.alignment = PP_ALIGN.CENTER
    p_th2.font.size = Pt(12)
    p_th2.font.color.rgb = RGBColor(186, 230, 253)

    prs.save(OUT_PPTX)
    print(f"Saved {len(prs.slides)}-slide presentation to {OUT_PPTX}")


if __name__ == "__main__":
    build_deck()
