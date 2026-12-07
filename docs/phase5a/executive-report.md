# Phase V-A executive report

## What actually implements Ubiquiti hardware offload?

The ER-X shipping image uses the built-in Ralink/MediaTek **HNAT v2.50** driver from
`net/nat/hw_nat` (`ra_nat.c`, `foe_fdb.c`, `hwnat_ioctl.c`, `mcast_tbl.c`), together
with the MT7621 Ethernet driver and the MT7530 switch driver. It is not a loadable
module. The control interface is `/proc/mt7621/hw_nat`; `system offload hwnat enable`
writes `1` to it, which installs `PpeTxHandler`/`PpeRxHandler`, enables GMAC -> PPE
forwarding and enables the PPE flow bits.

## Does the shipping implementation support native IPv6 acceleration?

**At the code level, yes.** `PpeParseLayerInfo` handles EtherType 0x86DD and IPv6 over
PPPoE; it assigns `IPV6_5T_ROUTE` to direct TCP/UDP, `IPV6_3T_ROUTE` to other next
headers, `IPV4_DSLITE` to IPIP and `IPV6_6RD` to IPv6-in-IPv4. `PpeFillInL3Info` writes
the 16-byte source/destination addresses into the 80-byte entry. `PpeSetFoeEbl(1)`
enables the IPv6 3T/5T/6RD flow bits. The Ethernet hooks are called for all frames, not
just IPv4.

**At the functional level, 5T is not established.** The parser extracts IPv6 TCP/UDP
ports, but no shipping code writes `ipv6_5t_route.sport`, `ipv6_5t_route.dport` or
`ipv6_3t_route.prot`. The table is zero-initialized at allocation and on disable, so those fields are zero
unless another writer exists; no other writer was found. Code
presence is not hardware execution; a lab test is required to determine whether the PPE
accepts the completed entry.

The IPv6-specific CLI subtree (`system offload ipv6 ...`) is a Cavium/ADK path; it is
gated by `hasAdk` and writes `/proc/cavium/...`. On ER-X, the only enable is the
`hwnat` knob, which enables IPv6 bits unconditionally in the kernel.

## What did the shipping firmware reveal that was absent from the public source?

- The shipping implementation is the `net/nat/hw_nat` HNAT v2.50 driver in the vendor
  GPL tree, not the previously inspected `mtk_offload.c` lineage.
- The FOE table is 16,384 x 80 bytes (0x140000), not 4K x 64 bytes; `PPE_FOE_CFG` bit
  3 selects the 80-byte mode.
- The reservation list is exactly `{12,25,38,51,76,89,102}` per 128-entry block.
- The shipping kernel has native IPv6 packet types and an IPv6 parser.
- The MT7530 ACL path is present through `/sbin/switch` and `fe_do_ioctl`; the HNAT
  ACL policy engine is not built under `CONFIG_HNAT_V2`.
- `PPE_HASH_SEED` is fixed at `0x12345678`.

## What hardware resources are apparently unused or restricted?

- **IPv6 5T L4 fields:** the entry fields exist, but the software never populates
  them. This is the strongest actionable restriction.
- **MT7530 ACL block:** the utility and VTCR/ioctl path are present, but EdgeOS does not
  install ACL rules; the utility does not expose IPv6-address rules.
- **HNAT ACL/accounting/meter policy:** excluded from the build by
  `CONFIG_HNAT_V2=y`.
- **IPv6 flow-label hashing:** `BIT_IPV6_HASH_FLAB` is defined but disabled.
- **IPv6 CLI nodes:** ADK-gated, not usable on ER-X.

Established facts are separated from candidate interpretations in the FOE and ACL
reports.

## What useful modern IPv6 capability could we unlock first?

Complete the IPv6 L4 population in the vendor driver. It is the smallest change that
could turn the already-present IPv6 parser and 80-byte entry into functional native
IPv6 5-tuple hardware forwarding. The second track is MT7530 ACL-based IPv6 service
classification.

## What evidence or intervention is still required?

The smallest next step is a lab-only experiment on a recoverable ER-X: build an
experimental driver with the IPv6 L4 fill, install it in the lab, create controlled
IPv6 TCP/UDP flows, and observe entry readback plus PPE hit/bind behavior. Before that,
the offline codec can generate expected entries and test the representation. No
production-router mutation is authorized.

## What should we stop investigating?

- The older `mtk_offload.c` `AF_INET6` rejection as if it were shipping behavior; it is
  a different lineage.
- The presence of an HNAT ACL policy engine in the shipping kernel; it is not built.
- The idea that an 80-byte entry alone proves IPv6 5T hardware execution; the L4 gap
  contradicts that inference.
- The missing index 115 as a shipping-specific workaround; the shipping list is
  identical.
- Broad synthetic benchmarking or generic Ethernet performance work.

## What did we actually accomplish?

We established the exact shipping source-to-binary correspondence for the HNAT driver,
resolved the historical IPv6 discrepancy, discovered the missing IPv6 L4 population,
recovered the real 16K x 80-byte FOE geometry and boundary reservation, reconstructed
the MT7530 VTCR/ACL access path and its locking limitations, updated the register atlas
and reclamation ledger, and produced an offline IPv6 FOE codec with tests. No router was
mutated and no vendor binary was executed.
