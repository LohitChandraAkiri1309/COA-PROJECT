"""
Memory Hierarchy Simulator (Cache, RAM, and Secondary Memory)
COA Group 5 Project

Models a three-level memory hierarchy:
  Level 1: CPU Cache (SRAM) - Direct Mapped, N-Way Set Associative, Fully Associative
  Level 2: Main Memory (RAM / DRAM) - Paged virtual-to-physical frame mapping
  Level 3: Secondary Memory (SSD/HDD Backing Store) - Page-in and dirty swap-out

Supports step-by-step execution, 3C miss classification (Compulsory, Capacity, Conflict),
Cache replacement (LRU, FIFO, LFU, Random), Write policies (Write-Back, Write-Through),
Page replacement (LRU, FIFO, Clock, Optimal), and AMAT/cycle analytics.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
import math
import random
from typing import Dict, List, Optional, Tuple


class ReplacementPolicy(str, Enum):
    LRU = "LRU"
    FIFO = "FIFO"
    LFU = "LFU"
    RANDOM = "RANDOM"
    CLOCK = "CLOCK"
    OPTIMAL = "OPTIMAL"


class WritePolicy(str, Enum):
    WRITE_BACK = "WRITE_BACK"
    WRITE_THROUGH = "WRITE_THROUGH"


@dataclass
class SimulatorConfig:
    address_bits: int = 16
    cache_size_bytes: int = 256
    block_size_bytes: int = 16
    associativity: int = 2  # 1 = Direct-mapped, N = N-way, 0 = Fully associative
    cache_policy: str = "LRU"
    write_policy: str = "WRITE_BACK"

    ram_size_bytes: int = 1024
    page_size_bytes: int = 64
    page_policy: str = "LRU"

    cache_latency_cycles: int = 1
    ram_latency_cycles: int = 50
    disk_latency_cycles: int = 5000
    random_seed: int = 42

    def validate(self) -> None:
        if not (8 <= self.address_bits <= 32):
            raise ValueError("address_bits must be between 8 and 32.")
        for name, val in [
            ("cache_size_bytes", self.cache_size_bytes),
            ("block_size_bytes", self.block_size_bytes),
            ("page_size_bytes", self.page_size_bytes),
        ]:
            if val <= 0 or (val & (val - 1)) != 0:
                raise ValueError(f"{name} ({val}) must be a positive power of 2.")
        if self.ram_size_bytes <= 0 or self.ram_size_bytes % self.page_size_bytes != 0:
            raise ValueError(
                f"ram_size_bytes ({self.ram_size_bytes}) must be a positive multiple of page_size_bytes ({self.page_size_bytes})."
            )
        if self.block_size_bytes > self.cache_size_bytes:
            raise ValueError("block_size_bytes cannot exceed cache_size_bytes.")
        if self.page_size_bytes > self.ram_size_bytes:
            raise ValueError("page_size_bytes cannot exceed ram_size_bytes.")
        if self.block_size_bytes > self.page_size_bytes:
            raise ValueError("block_size_bytes cannot exceed page_size_bytes.")
        num_lines = self.cache_size_bytes // self.block_size_bytes
        if self.associativity < 0:
            raise ValueError("associativity must be >= 0 (0 = fully associative).")
        if self.associativity > 0 and num_lines % self.associativity != 0:
            raise ValueError(
                f"Number of cache lines ({num_lines}) must be divisible by associativity ({self.associativity})."
            )

    @property
    def num_cache_lines(self) -> int:
        return self.cache_size_bytes // self.block_size_bytes

    @property
    def effective_associativity(self) -> int:
        return self.num_cache_lines if self.associativity == 0 else self.associativity

    @property
    def num_cache_sets(self) -> int:
        return self.num_cache_lines // self.effective_associativity

    @property
    def block_offset_bits(self) -> int:
        return int(math.log2(self.block_size_bytes))

    @property
    def set_index_bits(self) -> int:
        return int(math.log2(self.num_cache_sets)) if self.num_cache_sets > 1 else 0

    @property
    def tag_bits(self) -> int:
        return self.address_bits - self.block_offset_bits - self.set_index_bits

    @property
    def num_ram_frames(self) -> int:
        return self.ram_size_bytes // self.page_size_bytes

    @property
    def page_offset_bits(self) -> int:
        return int(math.log2(self.page_size_bytes))

    @property
    def vpn_bits(self) -> int:
        return self.address_bits - self.page_offset_bits


@dataclass
class MemoryOperation:
    op: str  # "R" or "W"
    address: int
    value: Optional[int] = None


@dataclass
class CacheLine:
    valid: bool = False
    dirty: bool = False
    tag: int = 0
    block_addr: int = 0  # physical block number (for write-back & visualization)
    vpn: int = 0
    last_used: int = 0
    inserted_at: int = 0
    freq: int = 0


@dataclass
class RamFrame:
    frame_id: int
    valid: bool = False
    dirty: bool = False
    vpn: Optional[int] = None
    last_used: int = 0
    inserted_at: int = 0
    ref_bit: bool = False


@dataclass
class StepEvent:
    step: int
    op: str
    address: int
    address_hex: str
    vpn: int
    page_offset: int
    pfn: Optional[int]
    tag: int
    set_index: int
    block_offset: int
    cache_hit: bool
    miss_type: Optional[str]  # "Compulsory", "Capacity", "Conflict", or None
    ram_hit: bool
    page_fault: bool
    cache_eviction: Optional[str]
    ram_eviction: Optional[str]
    disk_reads: int
    disk_writes: int
    cycles: int
    path: str
    notes: str


class MemoryHierarchySimulator:
    """Deterministic step-by-step simulator for Cache, RAM, and Secondary Memory."""

    def __init__(self, config: Optional[SimulatorConfig] = None):
        self.config = config or SimulatorConfig()
        self.config.validate()
        self.rng = random.Random(self.config.random_seed)
        self.reset()

    def reset(self) -> None:
        self.step_count = 0
        self.rng = random.Random(self.config.random_seed)

        # Cache: list of sets, each set is list of CacheLine
        self.cache_sets: List[List[CacheLine]] = [
            [CacheLine() for _ in range(self.config.effective_associativity)]
            for _ in range(self.config.num_cache_sets)
        ]

        # RAM frames & Page table
        self.ram_frames: List[RamFrame] = [
            RamFrame(frame_id=i) for i in range(self.config.num_ram_frames)
        ]
        self.page_table: Dict[int, int] = {}  # vpn -> frame_id
        self.clock_hand: int = 0

        # Secondary Memory (backing store tracks modified/accessed virtual pages)
        self.disk_pages: Dict[int, dict] = {}

        # 3C Miss tracking: seen blocks & fully-associative shadow cache for Capacity vs Conflict
        self.seen_blocks: set[int] = set()
        self.fa_lru_blocks: List[int] = []

        # Statistics
        self.stats = {
            "total_accesses": 0,
            "reads": 0,
            "writes": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "compulsory_misses": 0,
            "capacity_misses": 0,
            "conflict_misses": 0,
            "ram_hits": 0,
            "page_faults": 0,
            "disk_reads": 0,
            "disk_writes": 0,
            "cache_write_backs": 0,
            "total_cycles": 0,
        }
        self.history: List[StepEvent] = []
        self._trace_queue: List[MemoryOperation] = []
        self._trace_cursor: int = 0

    def load_trace(self, trace: List[MemoryOperation]) -> None:
        self._trace_queue = list(trace)
        self._trace_cursor = 0

    def parse_trace_text(self, text: str) -> List[MemoryOperation]:
        ops: List[MemoryOperation] = []
        max_addr = (1 << self.config.address_bits) - 1
        for line_no, raw in enumerate(text.splitlines(), start=1):
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.replace(",", " ").split()
            if len(parts) == 1:
                op = "R"
                addr_str = parts[0]
            else:
                op = parts[0].upper()
                addr_str = parts[1]
            if op not in ("R", "W", "READ", "WRITE"):
                raise ValueError(f"Line {line_no}: unknown operation '{parts[0]}'. Use R or W.")
            op = "R" if op.startswith("R") else "W"
            addr = int(addr_str, 16) if addr_str.lower().startswith("0x") else int(addr_str)
            if addr < 0 or addr > max_addr:
                raise ValueError(
                    f"Line {line_no}: address {addr_str} out of {self.config.address_bits}-bit range (0..0x{max_addr:X})."
                )
            ops.append(MemoryOperation(op=op, address=addr))
        return ops

    def decode_virtual_address(self, address: int) -> Tuple[int, int]:
        page_offset_mask = (1 << self.config.page_offset_bits) - 1
        page_offset = address & page_offset_mask
        vpn = address >> self.config.page_offset_bits
        return vpn, page_offset

    def decode_cache_address(self, physical_address: int) -> Tuple[int, int, int, int]:
        block_offset_mask = (1 << self.config.block_offset_bits) - 1
        block_offset = physical_address & block_offset_mask
        block_addr = physical_address >> self.config.block_offset_bits

        if self.config.set_index_bits > 0:
            set_mask = (1 << self.config.set_index_bits) - 1
            set_index = block_addr & set_mask
            tag = block_addr >> self.config.set_index_bits
        else:
            set_index = 0
            tag = block_addr
        return tag, set_index, block_offset, block_addr

    def _select_ram_victim(self) -> RamFrame:
        policy = self.config.page_policy.upper()
        if policy == "FIFO":
            return min(self.ram_frames, key=lambda f: f.inserted_at)
        if policy == "LRU":
            return min(self.ram_frames, key=lambda f: f.last_used)
        if policy == "CLOCK":
            n = len(self.ram_frames)
            while True:
                frame = self.ram_frames[self.clock_hand]
                self.clock_hand = (self.clock_hand + 1) % n
                if not frame.ref_bit:
                    return frame
                frame.ref_bit = False
        if policy == "OPTIMAL":
            future_vpns = [
                self.decode_virtual_address(op.address)[0]
                for op in self._trace_queue[self._trace_cursor :]
            ]
            farthest_idx = -1
            victim = self.ram_frames[0]
            for frame in self.ram_frames:
                if frame.vpn in future_vpns:
                    next_use = future_vpns.index(frame.vpn)
                    if next_use > farthest_idx:
                        farthest_idx = next_use
                        victim = frame
                else:
                    return frame
            return victim
        return min(self.ram_frames, key=lambda f: f.last_used)

    def _select_cache_victim(self, cache_set: List[CacheLine]) -> CacheLine:
        policy = self.config.cache_policy.upper()
        if policy == "FIFO":
            return min(cache_set, key=lambda ln: ln.inserted_at)
        if policy == "LFU":
            return min(cache_set, key=lambda ln: (ln.freq, ln.last_used))
        if policy == "RANDOM":
            return self.rng.choice(cache_set)
        # Default LRU
        return min(cache_set, key=lambda ln: ln.last_used)

    def _update_fa_shadow(self, block_addr: int) -> bool:
        """Maintains a fully-associative LRU shadow cache of capacity num_cache_lines to distinguish Capacity vs Conflict misses."""
        in_fa = block_addr in self.fa_lru_blocks
        if in_fa:
            self.fa_lru_blocks.remove(block_addr)
            self.fa_lru_blocks.append(block_addr)
        else:
            if len(self.fa_lru_blocks) >= self.config.num_cache_lines:
                self.fa_lru_blocks.pop(0)
            self.fa_lru_blocks.append(block_addr)
        return in_fa

    def _invalidate_cache_lines_for_vpn(self, vpn: int) -> int:
        """When a RAM page is evicted to disk, invalidate its cache lines and flush dirty lines if write-back."""
        flushed = 0
        for cache_set in self.cache_sets:
            for line in cache_set:
                if line.valid and line.vpn == vpn:
                    if line.dirty and self.config.write_policy == WritePolicy.WRITE_BACK.value:
                        flushed += 1
                    line.valid = False
                    line.dirty = False
        return flushed

    def step(self, operation: MemoryOperation) -> StepEvent:
        self.step_count += 1
        op = operation.op.upper()
        addr = operation.address
        self.stats["total_accesses"] += 1
        if op == "R":
            self.stats["reads"] += 1
        else:
            self.stats["writes"] += 1

        vpn, page_offset = self.decode_virtual_address(addr)

        # Ensure backing store entry exists for this virtual page
        if vpn not in self.disk_pages:
            self.disk_pages[vpn] = {"vpn": vpn, "dirty_on_disk": False, "reads": 0, "writes": 0}

        cycles = 0
        step_disk_reads = 0
        step_disk_writes = 0
        ram_hit = False
        page_fault = False
        ram_eviction_msg: Optional[str] = None
        cache_eviction_msg: Optional[str] = None
        notes: List[str] = []

        # Step 1: Resolve VPN -> PFN in RAM (Page Table check)
        # Note: On a cache hit, the processor conceptually accesses cache first;
        # we use VIPT/PIPT-consistent physical mapping so RAM eviction invalidates cache lines cleanly.
        if vpn in self.page_table:
            pfn = self.page_table[vpn]
            frame = self.ram_frames[pfn]
            frame.last_used = self.step_count
            frame.ref_bit = True
            ram_hit = True
        else:
            # Page Fault! Load page from Secondary Memory into RAM
            page_fault = True
            self.stats["page_faults"] += 1
            free_frames = [f for f in self.ram_frames if not f.valid]
            if free_frames:
                frame = free_frames[0]
            else:
                frame = self._select_ram_victim()
                old_vpn = frame.vpn
                assert old_vpn is not None
                flushed = self._invalidate_cache_lines_for_vpn(old_vpn)
                if flushed > 0:
                    frame.dirty = True
                    notes.append(f"Flushed {flushed} dirty cache line(s) for evicted VPN 0x{old_vpn:X}.")
                if frame.dirty:
                    step_disk_writes += 1
                    self.stats["disk_writes"] += 1
                    self.disk_pages[old_vpn]["writes"] += 1
                    cycles += self.config.disk_latency_cycles
                    ram_eviction_msg = f"Evicted dirty VPN 0x{old_vpn:X} from Frame {frame.frame_id} -> Disk Write"
                else:
                    ram_eviction_msg = f"Evicted clean VPN 0x{old_vpn:X} from Frame {frame.frame_id}"
                del self.page_table[old_vpn]

            # Read page from Secondary Memory
            step_disk_reads += 1
            self.stats["disk_reads"] += 1
            self.disk_pages[vpn]["reads"] += 1
            cycles += self.config.disk_latency_cycles + self.config.ram_latency_cycles

            frame.valid = True
            frame.dirty = False
            frame.vpn = vpn
            frame.inserted_at = self.step_count
            frame.last_used = self.step_count
            frame.ref_bit = True
            pfn = frame.frame_id
            self.page_table[vpn] = pfn
            notes.append(f"Page Fault: loaded VPN 0x{vpn:X} from Secondary Memory into RAM Frame {pfn}.")

        physical_addr = (pfn << self.config.page_offset_bits) | page_offset
        tag, set_index, block_offset, block_addr = self.decode_cache_address(physical_addr)
        # Use virtual block identity for 3C tracking across runs
        vblock_id = addr >> self.config.block_offset_bits

        # Step 2: Check Cache
        cache_set = self.cache_sets[set_index]
        hit_line: Optional[CacheLine] = None
        for ln in cache_set:
            if ln.valid and ln.tag == tag:
                hit_line = ln
                break

        miss_type: Optional[str] = None
        if hit_line is not None:
            cache_hit = True
            self.stats["cache_hits"] += 1
            hit_line.last_used = self.step_count
            hit_line.freq += 1
            cycles += self.config.cache_latency_cycles
            self._update_fa_shadow(vblock_id)

            if op == "W":
                if self.config.write_policy == WritePolicy.WRITE_BACK.value:
                    hit_line.dirty = True
                    notes.append("Cache Write Hit (Write-Back): marked cache line dirty.")
                else:
                    # Write-Through updates RAM immediately
                    frame.dirty = True
                    cycles += self.config.ram_latency_cycles
                    notes.append("Cache Write Hit (Write-Through): propagated write to RAM.")
            else:
                notes.append(f"Cache Read Hit in Set {set_index}.")
            path = f"CPU -> Cache HIT (Set {set_index}, Tag 0x{tag:X})"
        else:
            cache_hit = False
            self.stats["cache_misses"] += 1
            in_fa = self._update_fa_shadow(vblock_id)
            if vblock_id not in self.seen_blocks:
                self.seen_blocks.add(vblock_id)
                miss_type = "Compulsory"
                self.stats["compulsory_misses"] += 1
            elif in_fa:
                miss_type = "Conflict"
                self.stats["conflict_misses"] += 1
            else:
                miss_type = "Capacity"
                self.stats["capacity_misses"] += 1

            if not page_fault:
                self.stats["ram_hits"] += 1
                cycles += self.config.cache_latency_cycles + self.config.ram_latency_cycles
                path = f"CPU -> Cache MISS ({miss_type}) -> RAM HIT (Frame {pfn}) -> Fill Cache"
            else:
                cycles += self.config.cache_latency_cycles
                path = f"CPU -> Cache MISS ({miss_type}) -> Page FAULT -> Disk Read -> RAM Frame {pfn} -> Fill Cache"

            # Handle Write-Through No-Write-Allocate vs Write-Allocate
            if op == "W" and self.config.write_policy == WritePolicy.WRITE_THROUGH.value:
                frame.dirty = True
                notes.append("Write Miss (Write-Through / No-Write-Allocate): wrote directly to RAM.")
            else:
                empty_lines = [ln for ln in cache_set if not ln.valid]
                if empty_lines:
                    target = empty_lines[0]
                else:
                    target = self._select_cache_victim(cache_set)
                    if target.dirty and self.config.write_policy == WritePolicy.WRITE_BACK.value:
                        self.stats["cache_write_backs"] += 1
                        cycles += self.config.ram_latency_cycles
                        if target.vpn in self.page_table:
                            self.ram_frames[self.page_table[target.vpn]].dirty = True
                        cache_eviction_msg = f"Evicted dirty Tag 0x{target.tag:X} from Set {set_index} -> Write-Back to RAM"
                    else:
                        cache_eviction_msg = f"Evicted clean Tag 0x{target.tag:X} from Set {set_index}"

                target.valid = True
                target.dirty = (op == "W" and self.config.write_policy == WritePolicy.WRITE_BACK.value)
                target.tag = tag
                target.block_addr = block_addr
                target.vpn = vpn
                target.last_used = self.step_count
                target.inserted_at = self.step_count
                target.freq = 1

                if op == "W":
                    notes.append(f"Write Miss (Write-Allocate): loaded block into Set {set_index}, marked dirty.")
                elif not page_fault:
                    notes.append(f"Read Miss: fetched block from RAM Frame {pfn} into Cache Set {set_index}.")

        if op == "W" and page_fault:
            frame.dirty = True

        self.stats["total_cycles"] += cycles

        event = StepEvent(
            step=self.step_count,
            op=op,
            address=addr,
            address_hex=f"0x{addr:0{(self.config.address_bits + 3) // 4}X}",
            vpn=vpn,
            page_offset=page_offset,
            pfn=pfn,
            tag=tag,
            set_index=set_index,
            block_offset=block_offset,
            cache_hit=cache_hit,
            miss_type=miss_type,
            ram_hit=ram_hit,
            page_fault=page_fault,
            cache_eviction=cache_eviction_msg,
            ram_eviction=ram_eviction_msg,
            disk_reads=step_disk_reads,
            disk_writes=step_disk_writes,
            cycles=cycles,
            path=path,
            notes=" ".join(notes),
        )
        self.history.append(event)
        return event

    def run_all(self, trace: Optional[List[MemoryOperation]] = None) -> dict:
        if trace is not None:
            self.reset()
            self.load_trace(trace)
        while self._trace_cursor < len(self._trace_queue):
            op = self._trace_queue[self._trace_cursor]
            self._trace_cursor += 1
            self.step(op)
        return self.snapshot()

    def step_next(self) -> Optional[StepEvent]:
        if self._trace_cursor >= len(self._trace_queue):
            return None
        op = self._trace_queue[self._trace_cursor]
        self._trace_cursor += 1
        return self.step(op)

    def compute_metrics(self) -> dict:
        total = self.stats["total_accesses"]
        if total == 0:
            return {
                "cache_hit_rate": 0.0,
                "cache_miss_rate": 0.0,
                "ram_hit_rate": 0.0,
                "page_fault_rate": 0.0,
                "amat_cycles": 0.0,
                "baseline_disk_cycles": 0,
                "baseline_ram_cycles": 0,
                "speedup_vs_disk": 0.0,
                "speedup_vs_ram_only": 0.0,
            }
        cache_hit_rate = self.stats["cache_hits"] / total
        cache_miss_rate = self.stats["cache_misses"] / total
        ram_accesses = self.stats["ram_hits"] + self.stats["page_faults"]
        page_fault_rate = self.stats["page_faults"] / total
        ram_hit_rate = (self.stats["ram_hits"] / ram_accesses) if ram_accesses > 0 else 1.0
        amat = self.stats["total_cycles"] / total
        baseline_disk = total * self.config.disk_latency_cycles
        baseline_ram = total * self.config.ram_latency_cycles
        return {
            "cache_hit_rate": round(cache_hit_rate * 100, 2),
            "cache_miss_rate": round(cache_miss_rate * 100, 2),
            "ram_hit_rate": round(ram_hit_rate * 100, 2),
            "page_fault_rate": round(page_fault_rate * 100, 2),
            "amat_cycles": round(amat, 2),
            "baseline_disk_cycles": baseline_disk,
            "baseline_ram_cycles": baseline_ram,
            "speedup_vs_disk": round(baseline_disk / max(1, self.stats["total_cycles"]), 2),
            "speedup_vs_ram_only": round(baseline_ram / max(1, self.stats["total_cycles"]), 2),
        }

    def snapshot(self) -> dict:
        return {
            "config": {
                **asdict(self.config),
                "num_cache_lines": self.config.num_cache_lines,
                "effective_associativity": self.config.effective_associativity,
                "num_cache_sets": self.config.num_cache_sets,
                "tag_bits": self.config.tag_bits,
                "set_index_bits": self.config.set_index_bits,
                "block_offset_bits": self.config.block_offset_bits,
                "num_ram_frames": self.config.num_ram_frames,
                "vpn_bits": self.config.vpn_bits,
                "page_offset_bits": self.config.page_offset_bits,
            },
            "stats": dict(self.stats),
            "metrics": self.compute_metrics(),
            "cache_sets": [
                [asdict(ln) for ln in cset] for cset in self.cache_sets
            ],
            "ram_frames": [asdict(f) for f in self.ram_frames],
            "page_table": [
                {"vpn": vpn, "vpn_hex": f"0x{vpn:X}", "pfn": pfn}
                for vpn, pfn in sorted(self.page_table.items())
            ],
            "disk_pages": sorted(self.disk_pages.values(), key=lambda d: d["vpn"]),
            "history": [asdict(ev) for ev in self.history],
            "remaining_steps": max(0, len(self._trace_queue) - self._trace_cursor),
            "total_trace_steps": len(self._trace_queue),
        }


def get_preset_traces() -> Dict[str, dict]:
    """Curated COA educational workloads demonstrating locality, conflict misses, thrashing, and Belady's anomaly."""
    return {
        "sequential_locality": {
            "name": "Sequential Array Scan (Spatial Locality)",
            "description": "Iterates sequentially through 64-byte words/elements across 4 pages, highlighting spatial locality within cache blocks and pages.",
            "recommended_config": {"cache_size_bytes": 256, "block_size_bytes": 16, "associativity": 2, "ram_size_bytes": 1024, "page_size_bytes": 64},
            "trace": "\n".join(f"R 0x{addr:04X}" for addr in range(0x0000, 0x0100, 4)),
        },
        "temporal_loop": {
            "name": "Hot Working-Set Loop (Temporal Locality)",
            "description": "Repeatedly reads and writes a tight 8-block working set inside 2 pages, achieving high cache & RAM hit rates.",
            "recommended_config": {"cache_size_bytes": 256, "block_size_bytes": 16, "associativity": 2, "ram_size_bytes": 512, "page_size_bytes": 64},
            "trace": "\n".join(
                f"{'W' if i % 4 == 3 else 'R'} 0x{addr:04X}"
                for _ in range(4)
                for i, addr in enumerate([0x0000, 0x0010, 0x0020, 0x0040, 0x0050, 0x0004, 0x0014, 0x0044])
            ),
        },
        "conflict_stride": {
            "name": "Power-of-2 Stride (Conflict Misses)",
            "description": "Accesses addresses separated by 64 bytes (0x0040) within Page 0, mapping to Set 0 in a 64B Direct-Mapped cache and showing how 4-way associativity eliminates conflict misses.",
            "recommended_config": {"cache_size_bytes": 64, "block_size_bytes": 16, "associativity": 1, "ram_size_bytes": 1024, "page_size_bytes": 256},
            "trace": "\n".join(
                f"R 0x{addr:04X}"
                for _ in range(6)
                for addr in [0x0000, 0x0040, 0x0080, 0x00C0]
            ),
        },
        "thrashing_workload": {
            "name": "Working Set > RAM (Page Thrashing)",
            "description": "Cycles through 10 distinct virtual pages when RAM only holds 4 frames (256B RAM / 64B pages), causing continuous page faults and disk swap-outs.",
            "recommended_config": {"cache_size_bytes": 128, "block_size_bytes": 16, "associativity": 2, "ram_size_bytes": 256, "page_size_bytes": 64},
            "trace": "\n".join(
                f"{'W' if p % 3 == 0 else 'R'} 0x{p * 64:04X}"
                for _ in range(3)
                for p in range(10)
            ),
        },
        "belady_anomaly": {
            "name": "Belady's Anomaly (FIFO 3 vs 4 Frames)",
            "description": "Classic page reference string (1,2,3,4,1,2,5,1,2,3,4,5) mapped to 64B pages. Under FIFO, 4 RAM frames produce MORE page faults (10) than 3 frames (9)!",
            "recommended_config": {"cache_size_bytes": 128, "block_size_bytes": 16, "associativity": 2, "ram_size_bytes": 256, "page_size_bytes": 64, "page_policy": "FIFO"},
            "trace": "\n".join(f"R 0x{p * 64:04X}" for p in [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]),
        },
        "mixed_write_policy": {
            "name": "Mixed Read/Write (Write-Back vs Write-Through)",
            "description": "Repeated writes to the same cache blocks followed by evictions, comparing Write-Back dirty write traffic against Write-Through.",
            "recommended_config": {"cache_size_bytes": 128, "block_size_bytes": 16, "associativity": 1, "ram_size_bytes": 512, "page_size_bytes": 64},
            "trace": "\n".join([
                "W 0x0000", "W 0x0004", "W 0x0008", "R 0x000C",
                "W 0x0080", "R 0x0000", "W 0x0100", "W 0x0010",
                "W 0x0014", "R 0x0080", "W 0x0180", "R 0x0010",
            ]),
        },
    }
