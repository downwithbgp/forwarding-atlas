"""Isolated Linux network-namespace probe.

This is generic-Linux evidence, not target evidence. It creates two uniquely named disposable
namespaces connected by a veth pair, assigns a random ULA prefix, and verifies that an IPv6 UDP
datagram traverses only that isolated path.

Run with:

    FORWARDING_ATLAS_NETNS=1 .venv/bin/python -m pytest tests/test_netns.py -v

Set FORWARDING_ATLAS_REQUIRE_NETNS=1 to turn a missing capability into a failure instead of a skip.
"""

from __future__ import annotations

import os
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.netns

ROOT = Path(__file__).resolve().parents[1]
RECV = ROOT / "tests" / "integration" / "netns_udp_recv.py"
SEND = ROOT / "tests" / "integration" / "netns_udp_send.py"
PAYLOAD = "forwarding-atlas-netns-probe"


def _sudo_prefix() -> list[str] | None:
    if os.geteuid() == 0:
        return []
    if shutil.which("sudo") is None:
        return None
    probe = subprocess.run(["sudo", "-n", "true"], capture_output=True, text=True, check=False, timeout=10)
    if probe.returncode != 0:
        return None
    return ["sudo", "-n"]


def _run(prefix: list[str], command: list[str], *, check: bool = True, timeout: float = 20.0):
    result = subprocess.run(
        prefix + command,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"command failed: {' '.join(command)}\nstdout: {result.stdout}\nstderr: {result.stderr}")
    return result


def test_isolated_namespace_udp_probe():
    if not os.environ.get("FORWARDING_ATLAS_NETNS"):
        pytest.skip("set FORWARDING_ATLAS_NETNS=1 to run the namespace probe")
    require = os.environ.get("FORWARDING_ATLAS_REQUIRE_NETNS") == "1"
    prefix = _sudo_prefix()
    if prefix is None:
        message = "passwordless sudo/CAP_NET_ADMIN is unavailable"
        if require:
            pytest.fail(message)
        pytest.skip(message)

    token = secrets.token_hex(3)
    site = token[:4]
    ns_a = f"fa-{token}-a"
    ns_b = f"fa-{token}-b"
    veth_a = f"va{token}"
    veth_b = f"vb{token}"
    address_a = f"fd00:fa:{site}::1/64"
    address_b = f"fd00:fa:{site}::2/64"
    dst = f"fd00:fa:{site}::2"
    port = 40000 + secrets.randbelow(15000)
    receiver = None

    existing = _run(prefix, ["ip", "netns", "list"], check=False).stdout
    assert ns_a not in existing and ns_b not in existing

    try:
        _run(prefix, ["ip", "netns", "add", ns_a])
        _run(prefix, ["ip", "netns", "add", ns_b])
        _run(prefix, ["ip", "link", "add", veth_a, "type", "veth", "peer", "name", veth_b])
        _run(prefix, ["ip", "link", "set", veth_a, "netns", ns_a])
        _run(prefix, ["ip", "link", "set", veth_b, "netns", ns_b])

        for ns, iface in ((ns_a, "lo"), (ns_b, "lo"), (ns_a, veth_a), (ns_b, veth_b)):
            _run(prefix, ["ip", "netns", "exec", ns, "ip", "link", "set", iface, "up"])

        _run(
            prefix,
            ["ip", "netns", "exec", ns_a, "ip", "-6", "addr", "add", address_a, "dev", veth_a, "nodad"],
        )
        _run(
            prefix,
            ["ip", "netns", "exec", ns_b, "ip", "-6", "addr", "add", address_b, "dev", veth_b, "nodad"],
        )
        time.sleep(0.5)

        # No default route and no host interfaces inside either namespace.
        for ns in (ns_a, ns_b):
            default = _run(prefix, ["ip", "netns", "exec", ns, "ip", "-6", "route", "show", "default"], check=False)
            assert default.stdout.strip() == ""
            links = _run(prefix, ["ip", "netns", "exec", ns, "ip", "-brief", "link", "show"]).stdout
            assert "lo" in links
            forbidden = ("enp1s0", "docker0", "tailscale0", "br-")
            assert not any(item in links for item in forbidden), links

        route = _run(prefix, ["ip", "netns", "exec", ns_a, "ip", "-6", "route", "get", dst])
        assert veth_a in route.stdout

        # The host must not have a route through our disposable veth.
        host_route = _run(prefix, ["ip", "-6", "route", "get", dst], check=False)
        assert veth_a not in host_route.stdout

        receiver = subprocess.Popen(
            prefix
            + [
                "ip",
                "netns",
                "exec",
                ns_b,
                sys.executable,
                str(RECV),
                "--bind",
                dst,
                "--port",
                str(port),
                "--timeout",
                "10",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        time.sleep(0.7)
        if receiver.poll() is not None:
            stdout, stderr = receiver.communicate()
            raise AssertionError(f"receiver exited early: {stdout}\n{stderr}")

        _run(
            prefix,
            [
                "ip",
                "netns",
                "exec",
                ns_a,
                sys.executable,
                str(SEND),
                "--dst",
                dst,
                "--port",
                str(port),
                "--payload",
                PAYLOAD,
            ],
        )
        stdout, stderr = receiver.communicate(timeout=15)
        assert receiver.returncode == 0, f"receiver failed: {stdout}\n{stderr}"
        assert PAYLOAD in stdout
    finally:
        if receiver is not None and receiver.poll() is None:
            receiver.kill()
            receiver.communicate()
        _run(prefix, ["ip", "netns", "del", ns_a], check=False)
        _run(prefix, ["ip", "netns", "del", ns_b], check=False)
        _run(prefix, ["ip", "link", "del", veth_a], check=False)
        remaining = _run(prefix, ["ip", "netns", "list"], check=False).stdout
        assert ns_a not in remaining
        assert ns_b not in remaining
