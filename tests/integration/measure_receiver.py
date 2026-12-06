#!/usr/bin/env python3
"""Receive UDP probes and record when each one arrived.

Prints ``ready`` once the socket is bound, so the harness can hold the generator back until the
receiver is actually listening. Without that handshake the first probes arrive at a closed port and
are scored as loss, which would look like a device drop that never happened.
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
    parser.add_argument("--bind", required=True)
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--count", type=int, default=200)
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    records: list[dict[str, int]] = []
    with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((args.bind, args.port))
        sock.settimeout(0.2)
        print("ready", flush=True)
        deadline = time.monotonic() + args.timeout
        while len(records) < args.count and time.monotonic() < deadline:
            try:
                data, _address = sock.recvfrom(2048)
            except TimeoutError:
                continue
            except OSError as exc:
                print(f"receive failed: {exc}", file=sys.stderr)
                break
            receive_ns = time.monotonic_ns()
            if len(data) < PAYLOAD.size:
                continue
            sequence, send_ns = PAYLOAD.unpack_from(data)
            records.append({"sequence": sequence, "send_ns": send_ns, "receive_ns": receive_ns})

    Path(args.out).write_text(json.dumps({"packets": records}), encoding="utf-8")
    print(f"received {len(records)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
