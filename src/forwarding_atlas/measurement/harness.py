"""Off-device measurement harness on isolated Linux network namespaces.

Three namespaces are connected by two veth pairs, with the middle one acting as a Linux software
forwarding device under test::

    fa-gen  <--veth-->  fa-dut  <--veth-->  fa-recv
      generator          forwarding DUT        receiver

Everything here is **virtual Ethernet on one kernel**. It is not physical Ethernet calibration, and
no result from it may be presented as such:

* veth endpoints have no hardware timestamping and no PHY;
* all three namespaces share one kernel clock, so a one-way delay is measurable here without clock
  synchronisation — a convenience that does *not* exist across physical hosts, where a software clock
  comparison is only as good as the synchronisation behind it;
* the forwarding path is the Linux IPv6 stack, not an ASIC, a PPE or a switch fabric.

The point of the exercise is narrower and defensible: to show that the measurement framework *can
detect a deliberately introduced effect*, and to quantify its own noise floor, before anything is
claimed about a physical device.
"""

from __future__ import annotations

import json
import os
import secrets
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .sequences import analyze

ROOT = Path(__file__).resolve().parents[3]
RECEIVER = ROOT / "tests" / "integration" / "measure_receiver.py"
GENERATOR = ROOT / "tests" / "integration" / "measure_generator.py"

# Unique per-process prefix so a crashed run can never collide with a live one, and so the harness
# can prove it only ever removes namespaces it created.
RUN_TAG = f"fa-{secrets.token_hex(4)}"


def sudo_prefix() -> list[str]:
    """Return the privilege prefix, or raise with an actionable message."""

    if os.geteuid() == 0:
        return []
    if shutil.which("sudo") is None:
        raise RuntimeError("need root or passwordless sudo to create network namespaces")
    probe = subprocess.run(["sudo", "-n", "true"], capture_output=True, text=True, check=False, timeout=10)
    if probe.returncode != 0:
        raise RuntimeError("passwordless sudo is not available; cannot create network namespaces")
    return ["sudo", "-n"]


def run(prefix: list[str], command: list[str], *, check: bool = True, timeout: float = 60.0):
    result = subprocess.run(prefix + command, capture_output=True, text=True, timeout=timeout, check=False)
    if check and result.returncode != 0:
        raise RuntimeError(f"command failed: {' '.join(command)}\nstdout: {result.stdout}\nstderr: {result.stderr}")
    return result


@dataclass
class NamespaceLayout:
    """The three namespaces and the two links between them."""

    tag: str = RUN_TAG
    gen_prefix: str = "2001:db8:41a1::"
    dut_prefix: str = "2001:db8:41a2::"
    recv_prefix: str = "2001:db8:41a3::"

    @property
    def gen(self) -> str:
        return f"{self.tag}-gen"

    @property
    def dut(self) -> str:
        return f"{self.tag}-dut"

    @property
    def recv(self) -> str:
        return f"{self.tag}-recv"

    @property
    def all(self) -> tuple[str, str, str]:
        return (self.gen, self.dut, self.recv)

    # Interface names are capped at 15 characters by the kernel.
    @property
    def gen_if(self) -> str:
        return "gin"

    @property
    def dut_gen_if(self) -> str:
        return "dgi"

    @property
    def dut_recv_if(self) -> str:
        return "drg"

    @property
    def recv_if(self) -> str:
        return "rin"

    # Explicit link addresses. Deterministic MACs let every namespace hold a *permanent* neighbour
    # entry, which keeps IPv6 neighbour discovery out of the measured path. Without this, the first
    # probes wait in the unresolved-neighbour queue and appear to take seconds.
    def macs(self) -> dict[str, str]:
        return {
            "gen": "02:00:00:00:41:01",
            "dut_gen": "02:00:00:00:41:02",
            "dut_recv": "02:00:00:00:42:01",
            "recv": "02:00:00:00:42:02",
        }

    def addresses(self) -> dict[str, str]:
        return {
            "gen": f"{self.gen_prefix}2",
            "dut_gen": f"{self.gen_prefix}1",
            "dut_recv": f"{self.recv_prefix}1",
            "recv": f"{self.recv_prefix}2",
        }


class MeasurementHarness:
    """Create, calibrate and tear down the isolated measurement topology.

    Namespaces and links are created with a per-run random tag and removed in ``__exit__`` even on
    failure. ``destroy()`` removes only the three namespaces this run created, by name, never by
    pattern, so unrelated namespaces on the host are untouched.
    """

    def __init__(self, layout: NamespaceLayout | None = None) -> None:
        self.layout = layout or NamespaceLayout()
        self.prefix = sudo_prefix()
        self.addresses = self.layout.addresses()
        self._created: list[str] = []
        self.setup_log: list[str] = []

    def __enter__(self) -> MeasurementHarness:
        self.setup()
        return self

    def __exit__(self, *exc: object) -> None:
        self.destroy()

    # -- lifecycle --------------------------------------------------------

    def setup(self) -> None:
        layout = self.layout
        for name in layout.all:
            run(self.prefix, ["ip", "netns", "add", name])
            self._created.append(name)
            self.setup_log.append(f"created namespace {name}")
        for name in layout.all:
            run(self.prefix, ["ip", "netns", "exec", name, "ip", "link", "set", "lo", "up"])
            # IPv6 must not auto-generate addresses we did not plan for.
            run(
                self.prefix,
                [
                    "ip",
                    "netns",
                    "exec",
                    name,
                    "sysctl",
                    "-qw",
                    "net.ipv6.conf.all.disable_ipv6=0",
                    "net.ipv6.conf.all.accept_ra=0",
                    "net.ipv6.conf.all.autoconf=0",
                ],
            )
        # veth pairs: create in the DUT namespace and move one end out.
        run(
            self.prefix,
            [
                "ip",
                "netns",
                "exec",
                layout.dut,
                "ip",
                "link",
                "add",
                layout.dut_gen_if,
                "type",
                "veth",
                "peer",
                "name",
                layout.gen_if,
            ],
        )
        run(self.prefix, ["ip", "netns", "exec", layout.dut, "ip", "link", "set", layout.gen_if, "netns", layout.gen])
        run(
            self.prefix,
            [
                "ip",
                "netns",
                "exec",
                layout.dut,
                "ip",
                "link",
                "add",
                layout.dut_recv_if,
                "type",
                "veth",
                "peer",
                "name",
                layout.recv_if,
            ],
        )
        run(self.prefix, ["ip", "netns", "exec", layout.dut, "ip", "link", "set", layout.recv_if, "netns", layout.recv])
        self.setup_log.append("created two veth pairs")

        self._addresses_and_routes()

        # The DUT: enable IPv6 forwarding and turn off anything that would rewrite or filter probes.
        run(
            self.prefix,
            [
                "ip",
                "netns",
                "exec",
                layout.dut,
                "sysctl",
                "-qw",
                "net.ipv6.conf.all.forwarding=1",
            ],
        )
        self.setup_log.append("enabled IPv6 forwarding in the DUT namespace")

    def _addresses_and_routes(self) -> None:
        layout = self.layout
        macs = layout.macs()
        entries = (
            (layout.gen, layout.gen_if, self.addresses["gen"], macs["gen"]),
            (layout.dut, layout.dut_gen_if, self.addresses["dut_gen"], macs["dut_gen"]),
            (layout.dut, layout.dut_recv_if, self.addresses["dut_recv"], macs["dut_recv"]),
            (layout.recv, layout.recv_if, self.addresses["recv"], macs["recv"]),
        )
        for namespace, interface, address, mac in entries:
            run(self.prefix, ["ip", "netns", "exec", namespace, "ip", "link", "set", interface, "up"])
            # Pin the link address so the static neighbour entries below are true.
            run(self.prefix, ["ip", "netns", "exec", namespace, "ip", "link", "set", interface, "address", mac])
            run(
                self.prefix,
                ["ip", "netns", "exec", namespace, "ip", "addr", "add", f"{address}/64", "dev", interface, "nodad"],
            )
        # The generator reaches the receiver's prefix via the DUT, and back.
        run(
            self.prefix,
            [
                "ip",
                "netns",
                "exec",
                layout.gen,
                "ip",
                "-6",
                "route",
                "add",
                f"{layout.recv_prefix}/64",
                "via",
                self.addresses["dut_gen"],
            ],
        )
        run(
            self.prefix,
            [
                "ip",
                "netns",
                "exec",
                layout.recv,
                "ip",
                "-6",
                "route",
                "add",
                f"{layout.gen_prefix}/64",
                "via",
                self.addresses["dut_recv"],
            ],
        )
        self.setup_log.append("assigned addresses and routes")
        self._install_static_neighbours()

    def _install_static_neighbours(self) -> None:
        """Pin every next hop so the measured path contains no neighbour discovery.

        IPv6 neighbour resolution queues packets until the solicitation completes, which shows up as a
        multi-second one-way delay followed by a burst. That is an artefact of the harness, not a
        property of the DUT, so it is removed by construction rather than explained away later.
        """

        layout = self.layout
        macs = layout.macs()
        entries = (
            (layout.gen, layout.gen_if, self.addresses["dut_gen"], macs["dut_gen"]),
            (layout.dut, layout.dut_gen_if, self.addresses["gen"], macs["gen"]),
            (layout.dut, layout.dut_recv_if, self.addresses["recv"], macs["recv"]),
            (layout.recv, layout.recv_if, self.addresses["dut_recv"], macs["dut_recv"]),
        )
        for namespace, interface, address, mac in entries:
            run(
                self.prefix,
                [
                    "ip",
                    "netns",
                    "exec",
                    namespace,
                    "ip",
                    "-6",
                    "neigh",
                    "replace",
                    address,
                    "lladdr",
                    mac,
                    "dev",
                    interface,
                    "nud",
                    "permanent",
                ],
            )
        self.setup_log.append("installed permanent neighbour entries")

    def destroy(self) -> None:
        for name in self._created:
            # Delete by exact name only. This never matches a namespace we did not create.
            subprocess.run(self.prefix + ["ip", "netns", "del", name], capture_output=True, text=True, check=False)
        self._created.clear()

    # -- calibration ------------------------------------------------------

    def apply_netem(
        self,
        namespace: str,
        interface: str,
        *,
        delay_ms: int | None = None,
        delay_us: int | None = None,
        loss_pct: float | None = None,
        reorder_pct: float | None = None,
        duplicate_pct: float | None = None,
        rate: str | None = None,
    ) -> str:
        """Introduce a known effect on egress of ``interface``. Returns the command used."""

        if delay_ms is not None and delay_us is not None:
            raise ValueError("give delay_ms or delay_us, not both")
        parts = ["tc", "qdisc", "replace", "dev", interface, "root", "netem"]
        if delay_us is not None:
            parts += ["delay", f"{delay_us}us"]
        elif delay_ms is not None:
            parts += ["delay", f"{delay_ms}ms"]
        if loss_pct is not None:
            parts += ["loss", f"{loss_pct}%"]
        if duplicate_pct is not None:
            parts += ["duplicate", f"{duplicate_pct}%"]
        if reorder_pct is not None:
            # netem reordering needs a delay to reorder within; use a small one if none was given.
            if delay_ms is None and delay_us is None:
                parts += ["delay", "10ms"]
            parts += ["reorder", f"{reorder_pct}%", "50%"]
        if rate is not None:
            parts += ["rate", rate]
        command = ["ip", "netns", "exec", namespace] + parts
        run(self.prefix, command)
        self.setup_log.append(" ".join(parts))
        return " ".join(parts)

    def apply_tbf(
        self,
        namespace: str,
        interface: str,
        *,
        rate: str = "200kbit",
        burst: str = "1600b",
        latency: str = "10ms",
    ) -> str:
        """Install a token-bucket shaper, a stateful software queue, on egress of ``interface``."""

        parts = [
            "tc",
            "qdisc",
            "replace",
            "dev",
            interface,
            "root",
            "tbf",
            "rate",
            rate,
            "burst",
            burst,
            "latency",
            latency,
        ]
        command = ["ip", "netns", "exec", namespace] + parts
        run(self.prefix, command)
        self.setup_log.append(" ".join(parts))
        return " ".join(parts)

    def clear_netem(self, namespace: str, interface: str) -> None:
        self.clear_qdisc(namespace, interface)

    def clear_qdisc(self, namespace: str, interface: str) -> None:
        run(
            self.prefix,
            ["ip", "netns", "exec", namespace, "tc", "qdisc", "del", "dev", interface, "root"],
            check=False,
        )

    # -- one trial --------------------------------------------------------

    def run_trial(
        self,
        *,
        count: int = 200,
        interval_ms: float = 5.0,
        port: int = 9999,
        timeout_s: float = 10.0,
        collect_samples: bool = False,
    ) -> dict[str, Any]:
        """Send ``count`` probed datagrams through the DUT and characterise what arrived.

        The receiver is started first and allowed to bind before the generator runs, because a UDP
        receiver that is not yet listening silently loses the first packets and would be scored as
        loss. The receiver is a background process; the generator runs to completion; then the
        receiver is reaped.
        """

        layout = self.layout
        recv_path = f"/tmp/{layout.tag}-recv-{port}.json"
        send_path = f"/tmp/{layout.tag}-send-{port}.json"
        destination = f"[{self.addresses['recv']}]"

        receiver = subprocess.Popen(
            self.prefix
            + [
                "ip",
                "netns",
                "exec",
                layout.recv,
                sys.executable,
                str(RECEIVER),
                "--bind",
                self.addresses["recv"],
                "--port",
                str(port),
                "--count",
                str(count),
                "--timeout",
                str(timeout_s),
                "--out",
                recv_path,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        # Wait until the receiver reports it is bound, so no probe is sent into a closed socket.
        ready = self._await_ready(receiver, timeout_s=timeout_s)

        generator = run(
            self.prefix,
            [
                "ip",
                "netns",
                "exec",
                layout.gen,
                sys.executable,
                str(GENERATOR),
                "--to",
                destination,
                "--port",
                str(port),
                "--count",
                str(count),
                "--interval-ms",
                str(interval_ms),
                "--out",
                send_path,
            ],
            check=False,
            timeout=timeout_s + 30,
        )

        try:
            receiver_out, receiver_err = receiver.communicate(timeout=timeout_s + 30)
        except subprocess.TimeoutExpired:
            receiver.kill()
            receiver_out, receiver_err = receiver.communicate()
        receiver_returncode = receiver.returncode

        # analyze() takes (sequence, send_ns) for what was sent and (sequence, send_ns, receive_ns)
        # for what arrived. The reader returns 3-tuples for both, so the send side is projected.
        sent_records = [(sequence, send_ns) for sequence, send_ns, _ in self._read_records(send_path)]
        received_records = self._read_records(recv_path)
        duration = interval_ms * count / 1000.0
        report = analyze(sent_records, received_records, duration_seconds=max(duration, 0.001))
        if collect_samples:
            # Raw per-packet trace. The summary in ``one_way_ns`` is enough for calibration, but
            # regime inference needs the series, and an oracle-free observation trace needs to know
            # which sequence numbers were lost as well as how long the delivered ones took.
            send_time = {sequence: send_ns for sequence, send_ns in sent_records}
            seen: set[int] = set()
            received_latencies: list[list[int]] = []
            for sequence, _, receive_ns in received_records:
                if sequence not in send_time or receive_ns <= 0 or sequence in seen:
                    continue
                seen.add(sequence)
                received_latencies.append([sequence, receive_ns - send_time[sequence]])
            report["sent_sequences"] = [sequence for sequence, _ in sent_records]
            report["received_latencies_ns"] = received_latencies
            # Keep the series and the per-sequence trace identical. A duplicated sequence would
            # otherwise appear twice in the series but once in a dict keyed by sequence.
            report["one_way_samples_ns"] = [latency for _, latency in received_latencies]
        report.update(
            {
                "generator_returncode": generator.returncode,
                "generator_stderr": generator.stderr[-500:] if generator.stderr else "",
                "receiver_returncode": receiver_returncode,
                "receiver_ready": ready,
                "receiver_stderr": (receiver_err or "")[-500:],
                "listen_port": port,
            }
        )
        return report

    @staticmethod
    def _await_ready(process: subprocess.Popen, *, timeout_s: float = 10.0) -> bool:
        """Wait for the receiver to print its bind acknowledgement."""

        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if process.poll() is not None:
                return False
            line = process.stdout.readline() if process.stdout is not None else ""
            if "ready" in line:
                return True
            time.sleep(0.02)
        return False

    @staticmethod
    def _read_records(path: str) -> list[tuple[int, int, int]]:
        try:
            payload = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        if isinstance(payload, dict):
            # The receiver writes "packets"; the generator writes "sent". Both are read here, so a
            # key mismatch cannot silently produce an empty record and a bogus 100% loss.
            payload = payload.get("packets", payload.get("sent", []))
        records: list[tuple[int, int, int]] = []
        for item in payload:
            if isinstance(item, dict):
                sequence = int(item["sequence"])
                send_ns = int(item["send_ns"])
                receive_ns = int(item.get("receive_ns", 0))
            else:
                sequence, send_ns = int(item[0]), int(item[1])
                receive_ns = int(item[2]) if len(item) > 2 else 0
            records.append((sequence, send_ns, receive_ns))
        return records


def environment() -> dict[str, Any]:
    """Record the virtualisation and software environment this harness ran in."""

    uname = os.uname()
    return {
        "kernel": uname.release,
        "machine": uname.machine,
        "timestamp_clock": "CLOCK_MONOTONIC shared by all namespaces on one kernel",
        "link_type": "virtual Ethernet (veth) on loopback-class kernel paths",
        "physical_ethernet": False,
        "hardware_timestamping": False,
        "python": sys.version.split()[0],
    }
