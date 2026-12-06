#!/usr/bin/env python3
"""Send sequence-numbered UDP probes through the DUT and record when each one left.

Each payload carries ``(sequence, send_ns)`` where ``send_ns`` is ``CLOCK_MONOTONIC`` read immediately
before the send. All three namespaces in the harness share one kernel clock, which is what makes a
one-way delay computable here. That convenience does not exist across physical hosts.

The record is written as JSON so the analyser never has to trust stdout parsing.
"""

from __future__ import annotations

import argparse
import json
import socket
import struct
import sys
import time
from pathlib import Path

PAYLOAD = struct.Struct("!QQ")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--to", required=True, help="destination address, bracketed for IPv6")
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--count", type=int, default=200)
    parser.add_argument("--interval-ms", type=float, default=5.0)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    records: list[dict[str, int]] = []
    with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as sock:
        sock.setblocking(False)
        destination = (args.to.strip("[]"), args.port, 0, 0)
        interval = args.interval_ms / 1000.0
        next_send = time.monotonic()
        for sequence in range(args.count):
            delay = next_send - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            next_send += interval
            send_ns = time.monotonic_ns()
            try:
                sock.sendto(PAYLOAD.pack(sequence, send_ns), destination)
            except OSError as exc:
                print(f"send failed at {sequence}: {exc}", file=sys.stderr)
                break
            records.append({"sequence": sequence, "send_ns": send_ns})

    Path(args.out).write_text(json.dumps({"sent": records}), encoding="utf-8")
    print(f"sent {len(records)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
