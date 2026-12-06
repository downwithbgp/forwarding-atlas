#!/usr/bin/env python3
"""Receive one IPv6 UDP datagram inside a network namespace."""

from __future__ import annotations

import argparse
import socket
import sys


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bind", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args()

    sock = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.settimeout(args.timeout)
    try:
        sock.bind((args.bind, args.port))
        data, address = sock.recvfrom(65535)
    except TimeoutError:
        print("timeout", file=sys.stderr)
        return 1
    finally:
        sock.close()
    print(f"received from {address[0]}:{address[1]}: {data.decode('utf-8', errors='replace')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
