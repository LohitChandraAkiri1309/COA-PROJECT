"""Entrypoint to launch the Memory Hierarchy Simulator Web UI."""

import argparse
from simulator.server import serve


def main() -> None:
    parser = argparse.ArgumentParser(description="COA Group 5 - Memory Hierarchy Simulator")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8080, help="Port number (default: 8080)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser")
    args = parser.parse_args()
    serve(host=args.host, port=args.port, open_browser=not args.no_browser)


if __name__ == "__main__":
    main()
