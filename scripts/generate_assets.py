"""
Runs real Memory Hierarchy Simulator benchmarks, exports verified metrics JSON,
generates high-resolution COA architecture diagrams and matplotlib result charts,
and captures a live screenshot of the Web UI.
"""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import threading
import time
import urllib.request

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from simulator.memory_sim import MemoryHierarchySimulator, SimulatorConfig, get_preset_traces
from simulator.server import HOST, SimulatorRequestHandler
from http.server import ThreadingHTTPServer

ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)


def run_benchmarks() -> dict:
    presets = get_preset_traces()
    results = {"presets": {}, "associativity_sweep": [], "page_policy_sweep": [], "belady_sweep": []}

    # 1. All 6 preset workloads with their recommended config
    for key, p in presets.items():
        cfg_kwargs = dict(p.get("recommended_config", {}))
        cfg = SimulatorConfig(**cfg_kwargs)
        sim = MemoryHierarchySimulator(cfg)
        ops = sim.parse_trace_text(p["trace"])
        snap = sim.run_all(ops)
        results["presets"][key] = {
            "name": p["name"],
            "accesses": snap["stats"]["total_accesses"],
            "stats": snap["stats"],
            "metrics": snap["metrics"],
            "config": snap["config"],
        }

    # 2. Associativity sweep on conflict_stride
    conflict_trace = presets["conflict_stride"]["trace"]
    for label, assoc in [("Direct-Mapped\n(1-Way)", 1), ("2-Way\nSet Assoc.", 2), ("4-Way\nSet Assoc.", 4), ("Fully\nAssociative", 0)]:
        cfg = SimulatorConfig(cache_size_bytes=64, block_size_bytes=16, associativity=assoc, ram_size_bytes=1024, page_size_bytes=256)
        sim = MemoryHierarchySimulator(cfg)
        snap = sim.run_all(sim.parse_trace_text(conflict_trace))
        results["associativity_sweep"].append({
            "label": label,
            "cache_hit_rate": snap["metrics"]["cache_hit_rate"],
            "compulsory": snap["stats"]["compulsory_misses"],
            "capacity": snap["stats"]["capacity_misses"],
            "conflict": snap["stats"]["conflict_misses"],
            "amat": snap["metrics"]["amat_cycles"],
        })

    # 3. Page replacement sweep on thrashing_workload
    thrash_trace = presets["thrashing_workload"]["trace"]
    for policy in ["FIFO", "CLOCK", "LRU", "OPTIMAL"]:
        cfg = SimulatorConfig(cache_size_bytes=128, block_size_bytes=16, associativity=2, ram_size_bytes=256, page_size_bytes=64, page_policy=policy)
        sim = MemoryHierarchySimulator(cfg)
        snap = sim.run_all(sim.parse_trace_text(thrash_trace))
        results["page_policy_sweep"].append({
            "policy": policy,
            "page_faults": snap["stats"]["page_faults"],
            "disk_reads": snap["stats"]["disk_reads"],
            "disk_writes": snap["stats"]["disk_writes"],
            "amat": snap["metrics"]["amat_cycles"],
            "total_cycles": snap["stats"]["total_cycles"],
        })

    # 4. Belady's anomaly sweep (3 vs 4 frames across FIFO, LRU, OPTIMAL)
    belady_trace = presets["belady_anomaly"]["trace"]
    for frames in [3, 4]:
        row = {"frames": frames}
        for policy in ["FIFO", "LRU", "OPTIMAL"]:
            cfg = SimulatorConfig(cache_size_bytes=128, block_size_bytes=16, associativity=2, ram_size_bytes=frames * 64, page_size_bytes=64, page_policy=policy)
            sim = MemoryHierarchySimulator(cfg)
            snap = sim.run_all(sim.parse_trace_text(belady_trace))
            row[policy] = snap["stats"]["page_faults"]
        results["belady_sweep"].append(row)

    (ASSETS / "experiment_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def draw_hierarchy_pyramid() -> None:
    fig, ax = plt.subplots(figsize=(8.2, 4.6), dpi=220)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")

    tiers = [
        (4.3, 3.0, "#1d4ed8", "CPU Registers", "1 Cycle | Bytes | Highest Cost/Bit"),
        (3.2, 4.5, "#0284c7", "Level 1: Cache Memory (SRAM)", "1–4 Cycles | KB–MB | Tag + Index + Offset"),
        (2.1, 6.1, "#0d9488", "Level 2: Main Memory (RAM / DRAM)", "50–100 Cycles | GB | Page Frames & Page Table"),
        (1.0, 7.8, "#d97706", "Level 3: Secondary Memory (SSD / HDD)", "5,000+ Cycles | TB | Non-Volatile Backing Store"),
    ]

    for y, w, color, title, desc in tiers:
        x = 5.0 - w / 2
        rect = mpatches.FancyBboxPatch(
            (x, y), w, 0.85, boxstyle="round,pad=0.06,rounding_size=0.12",
            facecolor=color, edgecolor="#0f172a", linewidth=1.4, alpha=0.92
        )
        ax.add_patch(rect)
        ax.text(5.0, y + 0.54, title, ha="center", va="center", color="white", fontsize=11, fontweight="bold")
        ax.text(5.0, y + 0.23, desc, ha="center", va="center", color="#f8fafc", fontsize=8.8)

    # Side arrows
    ax.annotate("", xy=(0.75, 5.0), xytext=(0.75, 1.1), arrowprops=dict(arrowstyle="->", lw=2.2, color="#1e293b"))
    ax.text(0.45, 3.05, "Speed & Cost / Bit\nIncreases", rotation=90, va="center", ha="center", fontsize=9.5, fontweight="bold", color="#1e293b")

    ax.annotate("", xy=(9.25, 1.1), xytext=(9.25, 5.0), arrowprops=dict(arrowstyle="->", lw=2.2, color="#1e293b"))
    ax.text(9.55, 3.05, "Capacity & Latency\nIncreases", rotation=90, va="center", ha="center", fontsize=9.5, fontweight="bold", color="#1e293b")

    ax.set_title("Three-Level Memory Hierarchy Architecture", fontsize=13, fontweight="bold", pad=8, color="#0f172a")
    fig.tight_layout()
    fig.savefig(ASSETS / "fig1_hierarchy_pyramid.png", dpi=220, facecolor="white")
    plt.close(fig)


def draw_address_translation_diagram() -> None:
    fig, ax = plt.subplots(figsize=(8.6, 4.2), dpi=220)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    ax.text(5.0, 4.85, "Virtual-to-Physical & Cache Address Translation Pipeline", ha="center", fontsize=12.5, fontweight="bold", color="#0f172a")

    # Virtual Address Bar
    ax.text(1.0, 4.2, "16-bit CPU Virtual Address:", fontsize=9.5, fontweight="bold", color="#334155")
    for x, w, col, lbl in [(1.0, 4.4, "#f59e0b", "Virtual Page Number (VPN) — 10 bits"), (5.4, 3.6, "#64748b", "Page Offset — 6 bits")]:
        ax.add_patch(mpatches.Rectangle((x, 3.55), w, 0.5, facecolor=col, edgecolor="#0f172a", lw=1.2))
        ax.text(x + w / 2, 3.8, lbl, ha="center", va="center", color="white", fontsize=9, fontweight="bold")

    # Page Table Box
    ax.add_patch(mpatches.FancyBboxPatch((1.3, 2.2), 3.8, 0.8, boxstyle="round,pad=0.05", facecolor="#0f766e", edgecolor="#0f172a", lw=1.2))
    ax.text(3.2, 2.6, "Page Table Lookup\n(Hit -> PFN | Miss -> Page Fault & Disk I/O)", ha="center", va="center", color="white", fontsize=8.8, fontweight="bold")
    ax.annotate("", xy=(3.2, 3.05), xytext=(3.2, 3.55), arrowprops=dict(arrowstyle="<-", lw=1.8, color="#0f172a"))

    # Physical Address Bar
    ax.text(1.0, 1.65, "Translated Physical Address -> Cache Lookup:", fontsize=9.5, fontweight="bold", color="#334155")
    for x, w, col, lbl in [
        (1.0, 4.1, "#0284c7", "Tag (9 bits)"),
        (5.1, 1.8, "#7c3aed", "Set Index (3 bits)"),
        (6.9, 2.1, "#10b981", "Block Offset (4 bits)"),
    ]:
        ax.add_patch(mpatches.Rectangle((x, 1.0), w, 0.52, facecolor=col, edgecolor="#0f172a", lw=1.2))
        ax.text(x + w / 2, 1.26, lbl, ha="center", va="center", color="white", fontsize=9, fontweight="bold")

    ax.annotate("", xy=(3.2, 1.55), xytext=(3.2, 2.18), arrowprops=dict(arrowstyle="->", lw=1.8, color="#0f172a"))
    ax.annotate("", xy=(7.5, 1.55), xytext=(7.2, 3.55), arrowprops=dict(arrowstyle="->", lw=1.5, ls="--", color="#475569"))
    ax.text(5.0, 0.35, "Default Geometry: 256B 2-Way Cache (16B Blocks, 8 Sets) | 1KB RAM (64B Pages, 16 Frames)", ha="center", fontsize=8.8, color="#475569")

    fig.tight_layout()
    fig.savefig(ASSETS / "fig2_address_translation.png", dpi=220, facecolor="white")
    plt.close(fig)


def draw_result_charts(results: dict) -> None:
    plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": "#cbd5e1"})

    # Fig 3: Workload Hit Rates & Page Fault Rates
    keys = list(results["presets"].keys())
    labels = [
        "Sequential\nScan",
        "Temporal\nLoop",
        "Conflict\nStride (DM)",
        "Page\nThrashing",
        "Belady\nTrace",
        "Mixed\nR/W",
    ]
    hit_rates = [results["presets"][k]["metrics"]["cache_hit_rate"] for k in keys]
    pf_rates = [results["presets"][k]["metrics"]["page_fault_rate"] for k in keys]

    x = range(len(keys))
    fig, ax = plt.subplots(figsize=(8.4, 4.3), dpi=220)
    b1 = ax.bar([i - 0.18 for i in x], hit_rates, width=0.35, label="Cache Hit Rate (%)", color="#0284c7")
    b2 = ax.bar([i + 0.18 for i in x], pf_rates, width=0.35, label="Page Fault Rate (%)", color="#ef4444")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 112)
    ax.set_ylabel("Percentage (%)")
    ax.set_title("Simulated Cache Hit Rate vs. Page Fault Rate Across COA Workloads", fontweight="bold")
    ax.legend(frameon=True)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 1.8, f"{h:.1f}%", ha="center", va="bottom", fontsize=8)
    fig.tight_layout()
    fig.savefig(ASSETS / "fig3_workload_hit_rates.png", dpi=220, facecolor="white")
    plt.close(fig)

    # Fig 4: Associativity & 3C Misses
    sw = results["associativity_sweep"]
    fig, ax = plt.subplots(figsize=(8.0, 4.2), dpi=220)
    xl = [r["label"] for r in sw]
    comp = [r["compulsory"] for r in sw]
    cap = [r["capacity"] for r in sw]
    conf = [r["conflict"] for r in sw]
    hits = [r["cache_hit_rate"] for r in sw]

    ax.bar(xl, comp, label="Compulsory Misses", color="#38bdf8")
    ax.bar(xl, cap, bottom=comp, label="Capacity Misses", color="#f59e0b")
    ax.bar(xl, conf, bottom=[a + b for a, b in zip(comp, cap)], label="Conflict Misses", color="#ef4444")
    ax.set_ylabel("Cache Miss Count (out of 24 accesses)")
    ax.set_title("3C Miss Breakdown vs. Associativity (Power-of-2 Stride Workload)", fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    ax2 = ax.twinx()
    ax2.plot(xl, hits, color="#059669", marker="o", lw=2.4, label="Cache Hit Rate (%)")
    ax2.set_ylabel("Cache Hit Rate (%)", color="#059669")
    ax2.set_ylim(0, 100)

    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc="center right", frameon=True)
    fig.tight_layout()
    fig.savefig(ASSETS / "fig4_associativity_3c.png", dpi=220, facecolor="white")
    plt.close(fig)

    # Fig 5: Page Replacement & Belady's Anomaly
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.8, 4.0), dpi=220)
    pp = results["page_policy_sweep"]
    ax1.bar([r["policy"] for r in pp], [r["page_faults"] for r in pp], color=["#ef4444", "#f59e0b", "#0284c7", "#10b981"])
    ax1.set_title("Thrashing Workload: Page Faults\n(30 Accesses, 4 RAM Frames)", fontweight="bold")
    ax1.set_ylabel("Page Faults")
    ax1.set_ylim(0, 36)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    for idx, r in enumerate(pp):
        ax1.text(idx, r["page_faults"] + 0.8, str(r["page_faults"]), ha="center", fontweight="bold")

    bs = results["belady_sweep"]
    f3, f4 = bs[0], bs[1]
    policies = ["FIFO", "LRU", "OPTIMAL"]
    x_pos = range(len(policies))
    b3 = ax2.bar([i - 0.17 for i in x_pos], [f3[p] for p in policies], width=0.33, label="3 RAM Frames", color="#64748b")
    b4 = ax2.bar([i + 0.17 for i in x_pos], [f4[p] for p in policies], width=0.33, label="4 RAM Frames", color="#2563eb")
    ax2.set_xticks(list(x_pos))
    ax2.set_xticklabels(policies)
    ax2.set_ylim(0, 12.5)
    ax2.set_title("Belady's Anomaly Verification\n(FIFO Faults Rise 9 -> 10 at 4 Frames)", fontweight="bold")
    ax2.set_ylabel("Page Faults")
    ax2.legend(frameon=True)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    for bar in list(b3) + list(b4):
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, h + 0.25, str(int(h)), ha="center", fontweight="bold")

    fig.tight_layout()
    fig.savefig(ASSETS / "fig5_page_replacement_belady.png", dpi=220, facecolor="white")
    plt.close(fig)

    # Fig 6: AMAT Comparison across Workloads (Log Scale)
    amats = [results["presets"][k]["metrics"]["amat_cycles"] for k in keys]
    fig, ax = plt.subplots(figsize=(8.2, 4.0), dpi=220)
    bars = ax.bar(labels, amats, color=["#10b981", "#059669", "#0284c7", "#ef4444", "#f59e0b", "#7c3aed"])
    ax.set_yscale("log")
    ax.set_ylim(1, 20000)
    ax.set_ylabel("AMAT (Cycles, Log Scale)")
    ax.set_title("Average Memory Access Time (AMAT) Across Simulated Workloads", fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    for bar, val in zip(bars, amats):
        ax.text(bar.get_x() + bar.get_width() / 2, val * 1.18, f"{val:.1f} cy", ha="center", fontsize=8.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(ASSETS / "fig6_amat_comparison.png", dpi=220, facecolor="white")
    plt.close(fig)


def capture_ui_screenshot() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 8765), SimulatorRequestHandler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        # Pre-run the sequential_locality workload so the UI displays live populated state!
        req = urllib.request.Request(
            "http://127.0.0.1:8765/api/run",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=5).read()

        edge_path = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
        out_img = ASSETS / "ui_live_screenshot.png"
        subprocess.run(
            [
                str(edge_path),
                "--headless",
                "--disable-gpu",
                "--window-size=1440,920",
                "--virtual-time-budget=2500",
                f"--screenshot={out_img}",
                "http://127.0.0.1:8765/?autorun=1",
            ],
            check=True,
            timeout=30,
        )
        time.sleep(0.3)
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    res = run_benchmarks()
    draw_hierarchy_pyramid()
    draw_address_translation_diagram()
    draw_result_charts(res)
    capture_ui_screenshot()
    print("Generated all assets in:", ASSETS)
