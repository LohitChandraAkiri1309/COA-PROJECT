"""
HTTP server and REST API for the Memory Hierarchy Simulator.
Uses Python's built-in http.server so no external web frameworks are required.
"""

from __future__ import annotations

from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
from typing import Any, Dict, List
import webbrowser

from .memory_sim import (
    MemoryHierarchySimulator,
    SimulatorConfig,
    get_preset_traces,
)

WEB_DIR = Path(__file__).resolve().parent / "web"


class SimulatorEngineHost:
    """Thread-safe holder for the active simulator instance."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.sim = MemoryHierarchySimulator(SimulatorConfig())
        presets = get_preset_traces()
        default_trace = presets["sequential_locality"]["trace"]
        self.sim.load_trace(self.sim.parse_trace_text(default_trace))

    def _build_config(self, cfg_data: Dict[str, Any]) -> SimulatorConfig:
        allowed = {
            "address_bits",
            "cache_size_bytes",
            "block_size_bytes",
            "associativity",
            "cache_policy",
            "write_policy",
            "ram_size_bytes",
            "page_size_bytes",
            "page_policy",
            "cache_latency_cycles",
            "ram_latency_cycles",
            "disk_latency_cycles",
            "random_seed",
        }
        filtered = {k: v for k, v in cfg_data.items() if k in allowed}
        return SimulatorConfig(**filtered)

    def init_simulation(self, payload: Dict[str, Any]) -> dict:
        with self.lock:
            cfg = self._build_config(payload.get("config", {}))
            cfg.validate()
            self.sim = MemoryHierarchySimulator(cfg)
            trace_text = payload.get("trace", "")
            ops = self.sim.parse_trace_text(trace_text)
            self.sim.load_trace(ops)
            return self.sim.snapshot()

    def step(self) -> dict:
        with self.lock:
            event = self.sim.step_next()
            snap = self.sim.snapshot()
            snap["last_event"] = event.__dict__ if event else None
            return snap

    def run_all(self) -> dict:
        with self.lock:
            snap = self.sim.run_all()
            snap["last_event"] = snap["history"][-1] if snap["history"] else None
            return snap

    def reset(self) -> dict:
        with self.lock:
            queue = list(self.sim._trace_queue)
            self.sim.reset()
            self.sim.load_trace(queue)
            return self.sim.snapshot()

    def single_op(self, op: str, address_str: str) -> dict:
        with self.lock:
            ops = self.sim.parse_trace_text(f"{op} {address_str}")
            event = self.sim.step(ops[0])
            snap = self.sim.snapshot()
            snap["last_event"] = event.__dict__
            return snap

    def compare_configs(self, payload: Dict[str, Any]) -> dict:
        base_cfg_dict = dict(payload.get("config", {}))
        trace_text = payload.get("trace", "")
        mode = payload.get("mode", "associativity")

        results: List[dict] = []
        if mode == "associativity":
            variants = [
                ("Direct-Mapped (1-Way)", {"associativity": 1}),
                ("2-Way Set Assoc.", {"associativity": 2}),
                ("4-Way Set Assoc.", {"associativity": 4}),
                ("Fully Associative", {"associativity": 0}),
            ]
        elif mode == "cache_policy":
            variants = [
                ("LRU", {"cache_policy": "LRU"}),
                ("FIFO", {"cache_policy": "FIFO"}),
                ("LFU", {"cache_policy": "LFU"}),
                ("Random", {"cache_policy": "RANDOM"}),
            ]
        elif mode == "page_policy":
            variants = [
                ("LRU", {"page_policy": "LRU"}),
                ("FIFO", {"page_policy": "FIFO"}),
                ("Clock", {"page_policy": "CLOCK"}),
                ("Optimal (Belady)", {"page_policy": "OPTIMAL"}),
            ]
        elif mode == "write_policy":
            variants = [
                ("Write-Back + Write-Alloc", {"write_policy": "WRITE_BACK"}),
                ("Write-Through + No-Write-Alloc", {"write_policy": "WRITE_THROUGH"}),
            ]
        else:
            raise ValueError(f"Unsupported comparison mode: {mode}")

        for label, overrides in variants:
            merged = {**base_cfg_dict, **overrides}
            cfg = self._build_config(merged)
            cfg.validate()
            sim = MemoryHierarchySimulator(cfg)
            ops = sim.parse_trace_text(trace_text)
            snap = sim.run_all(ops)
            results.append({
                "label": label,
                "stats": snap["stats"],
                "metrics": snap["metrics"],
            })

        return {"mode": mode, "results": results}


HOST = SimulatorEngineHost()


class SimulatorRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def log_message(self, format: str, *args: Any) -> None:
        return  # Keep console clean during demo

    def _send_json(self, status: int, data: Any) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def do_GET(self) -> None:
        if self.path == "/api/state":
            with HOST.lock:
                self._send_json(HTTPStatus.OK, HOST.sim.snapshot())
            return
        if self.path == "/api/presets":
            self._send_json(HTTPStatus.OK, get_preset_traces())
            return
        if self.path == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:
        try:
            payload = self._read_json()
            if self.path == "/api/init":
                self._send_json(HTTPStatus.OK, HOST.init_simulation(payload))
            elif self.path == "/api/step":
                self._send_json(HTTPStatus.OK, HOST.step())
            elif self.path == "/api/run":
                self._send_json(HTTPStatus.OK, HOST.run_all())
            elif self.path == "/api/reset":
                self._send_json(HTTPStatus.OK, HOST.reset())
            elif self.path == "/api/op":
                self._send_json(
                    HTTPStatus.OK,
                    HOST.single_op(payload.get("op", "R"), str(payload.get("address", "0x0000"))),
                )
            elif self.path == "/api/compare":
                self._send_json(HTTPStatus.OK, HOST.compare_configs(payload))
            else:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint {self.path}"})
        except Exception as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})


def serve(host: str = "127.0.0.1", port: int = 8080, open_browser: bool = True) -> None:
    server = ThreadingHTTPServer((host, port), SimulatorRequestHandler)
    url = f"http://{host}:{port}"
    print(f"Memory Hierarchy Simulator running at {url}")
    print("Press Ctrl+C to stop the server.")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down simulator server.")
    finally:
        server.server_close()
