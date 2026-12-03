"""Unit tests for the Memory Hierarchy Simulator."""

import unittest

from simulator.memory_sim import (
    MemoryHierarchySimulator,
    MemoryOperation,
    SimulatorConfig,
    get_preset_traces,
)


class TestMemoryHierarchySimulator(unittest.TestCase):
    def test_bit_geometry_calculation(self):
        cfg = SimulatorConfig(
            address_bits=16,
            cache_size_bytes=256,
            block_size_bytes=16,
            associativity=2,
            ram_size_bytes=1024,
            page_size_bytes=64,
        )
        cfg.validate()
        self.assertEqual(cfg.num_cache_lines, 16)
        self.assertEqual(cfg.num_cache_sets, 8)
        self.assertEqual(cfg.block_offset_bits, 4)
        self.assertEqual(cfg.set_index_bits, 3)
        self.assertEqual(cfg.tag_bits, 9)
        self.assertEqual(cfg.num_ram_frames, 16)
        self.assertEqual(cfg.page_offset_bits, 6)
        self.assertEqual(cfg.vpn_bits, 10)

    def test_spatial_locality_hits(self):
        cfg = SimulatorConfig(cache_size_bytes=256, block_size_bytes=16, associativity=1)
        sim = MemoryHierarchySimulator(cfg)
        # 4 consecutive 4-byte reads inside the same 16-byte block
        ops = [MemoryOperation("R", a) for a in (0x0000, 0x0004, 0x0008, 0x000C)]
        snap = sim.run_all(ops)
        self.assertEqual(snap["stats"]["cache_misses"], 1)
        self.assertEqual(snap["stats"]["compulsory_misses"], 1)
        self.assertEqual(snap["stats"]["cache_hits"], 3)
        self.assertEqual(snap["stats"]["page_faults"], 1)

    def test_conflict_misses_eliminated_by_associativity(self):
        presets = get_preset_traces()
        trace_text = presets["conflict_stride"]["trace"]

        dm_sim = MemoryHierarchySimulator(
            SimulatorConfig(cache_size_bytes=64, block_size_bytes=16, associativity=1, ram_size_bytes=1024, page_size_bytes=256)
        )
        dm_snap = dm_sim.run_all(dm_sim.parse_trace_text(trace_text))
        self.assertGreater(dm_snap["stats"]["conflict_misses"], 0)
        self.assertEqual(dm_snap["stats"]["cache_hits"], 0)

        assoc_sim = MemoryHierarchySimulator(
            SimulatorConfig(cache_size_bytes=64, block_size_bytes=16, associativity=4, ram_size_bytes=1024, page_size_bytes=256)
        )
        assoc_snap = assoc_sim.run_all(assoc_sim.parse_trace_text(trace_text))
        self.assertEqual(assoc_snap["stats"]["conflict_misses"], 0)
        self.assertEqual(assoc_snap["stats"]["cache_hits"], 20)

    def test_belady_anomaly_under_fifo(self):
        presets = get_preset_traces()
        trace_text = presets["belady_anomaly"]["trace"]

        sim3 = MemoryHierarchySimulator(
            SimulatorConfig(ram_size_bytes=192, page_size_bytes=64, page_policy="FIFO")
        )
        snap3 = sim3.run_all(sim3.parse_trace_text(trace_text))

        sim4 = MemoryHierarchySimulator(
            SimulatorConfig(ram_size_bytes=256, page_size_bytes=64, page_policy="FIFO")
        )
        snap4 = sim4.run_all(sim4.parse_trace_text(trace_text))

        # Classic Belady's anomaly: FIFO gets 9 faults on 3 frames and 10 faults on 4 frames!
        self.assertEqual(snap3["stats"]["page_faults"], 9)
        self.assertEqual(snap4["stats"]["page_faults"], 10)
        self.assertGreater(snap4["stats"]["page_faults"], snap3["stats"]["page_faults"])

        opt_sim = MemoryHierarchySimulator(
            SimulatorConfig(ram_size_bytes=256, page_size_bytes=64, page_policy="OPTIMAL")
        )
        opt_snap = opt_sim.run_all(opt_sim.parse_trace_text(trace_text))
        self.assertLess(opt_snap["stats"]["page_faults"], snap4["stats"]["page_faults"])

    def test_write_back_vs_write_through_ram_traffic(self):
        trace = [
            MemoryOperation("W", 0x0000),
            MemoryOperation("W", 0x0004),
            MemoryOperation("W", 0x0008),
            MemoryOperation("W", 0x000C),
        ]
        wb = MemoryHierarchySimulator(SimulatorConfig(write_policy="WRITE_BACK"))
        wb_snap = wb.run_all(trace)

        wt = MemoryHierarchySimulator(SimulatorConfig(write_policy="WRITE_THROUGH"))
        wt_snap = wt.run_all(trace)

        # Write-Back absorbs subsequent writes in cache (3 cache hits x 1 cy = lower cycles)
        self.assertLess(wb_snap["stats"]["total_cycles"], wt_snap["stats"]["total_cycles"])
        self.assertEqual(wb_snap["stats"]["cache_hits"], 3)

    def test_dirty_page_swap_out_to_disk(self):
        # RAM has 2 frames (128B / 64B); writing to 3 distinct pages must evict a dirty frame to disk
        sim = MemoryHierarchySimulator(
            SimulatorConfig(cache_size_bytes=64, block_size_bytes=16, associativity=1, ram_size_bytes=128, page_size_bytes=64, page_policy="FIFO")
        )
        ops = [
            MemoryOperation("W", 0x0000),  # VPN 0
            MemoryOperation("W", 0x0040),  # VPN 1
            MemoryOperation("W", 0x0080),  # VPN 2 -> evicts VPN 0 (dirty!)
        ]
        snap = sim.run_all(ops)
        self.assertEqual(snap["stats"]["page_faults"], 3)
        self.assertEqual(snap["stats"]["disk_reads"], 3)
        self.assertEqual(snap["stats"]["disk_writes"], 1)


if __name__ == "__main__":
    unittest.main()
