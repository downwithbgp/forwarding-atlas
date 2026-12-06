#!/usr/bin/env python3
"""Send one IPv6 UDP datagram inside a network namespace."""

from __future__ import annotations

import argparse
import socket


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dst", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--payload", required=True)
    args = parser.parse_args()

    sock = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
    try:
        sent = sock.sendto(args.payload.encode("utf-8"), (args.dst, args.port))
    finally:
        sock.close()
    print(f"sent {sent} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
