# Phase V-A executive report

## Phase V-A.1 correction

The earlier inference that `ipv6_5t_route.sport/dport` and `ipv6_3t_route.prot` are
zero because the CPU never writes them is **withdrawn**. The CPU's silence is not
evidence of a zero value. Hardware creates the UNBIND entry and its lookup keys; the CPU
binds the same entry and preserves them. The shipping and historical HNAT bind paths both
omit IPv6 port/protocol writes, and upstream `c4f033d9` documents hardware flow
detection/entry creation with software supplying egress routing. The field-write patch is
withdrawn. The next observation is a raw, generation-checked lab snapshot before and
after binding; it must show exact equality with the controlled ingress keys, not merely
nonzero values.

**Scientific history preserved.** The original hypothesis — that the missing CPU writes
left the IPv6 lookup fields zero and that a CPU fill patch was therefore required — is
recorded as the original claim in `review.md`; the withdrawal and corrected interpretation
are in `candidates.md` and `lifecycle.md`. Those records are history, not current claims.

## What actually implements Ubiquiti hardware offload?

The ER-X shipping image uses the built-in Ralink/MediaTek **HNAT v2.50** driver from
`net/nat/hw_nat` (`ra_nat.c`, `foe_fdb.c`, `hwnat_ioctl.c`, `mcast_tbl.c`), with the
MT7621 Ethernet and MT7530 switch drivers. It is not a loadable module. The control
interface is `/proc/mt7621/hw_nat`; `system offload hwnat enable` writes `1`, installs
`PpeTxHandler`/`PpeRxHandler`, enables GMAC -> PPE forwarding and enables the PPE flow
bits.

## Does the shipping implementation support native IPv6 acceleration?

**At the code level, yes.** `PpeParseLayerInfo` handles EtherType 0x86DD and IPv6 over
PPPoE; it assigns `IPV6_5T_ROUTE` to direct TCP/UDP, `IPV6_3T_ROUTE` to other next
headers, `IPV4_DSLITE` to IPIP and `IPV6_6RD` to IPv6-in-IPv4. `PpeFillInL3Info` writes
the route addresses/DSCP, and `PpeSetFoeEbl(1)` enables the IPv6 3T/5T/6RD bits.

**At the functional level, the earlier zero-port conclusion is superseded.** The CPU
does not write `ipv6_5t_route.sport/dport` or `ipv6_3t_route.prot`; hardware is the
presumed writer. `HIT_UNBIND_RATE_REACH` proves the hardware created/counted an UNBIND
entry and supplied its index; the CPU binds that same entry and writes only L2/action
fields. The exact pre-bind values still require physical observation. Code presence
alone is not hardware proof, and the absence of CPU writes is not evidence of zero
fields.

The IPv6-specific CLI subtree (`system offload ipv6 ...`) is a Cavium/ADK path; it is
gated by `hasAdk` and writes `/proc/cavium/...`. On ER-X, the only enable is the
`hwnat` knob, which enables IPv6 bits in the kernel.

## What did the shipping firmware reveal that was absent from the public source?

- The shipping implementation is the `net/nat/hw_nat` HNAT v2.50 driver in the vendor
  GPL tree, not the previously inspected `mtk_offload.c` lineage.
- The FOE table is 16,384 x 80 bytes (0x140000); `PPE_FOE_CFG` bit 3 selects 80-byte
  mode and bits 0-2 select 16K.
- The reservation list is exactly `{12,25,38,51,76,89,102}` per 128-entry block.
- The shipping kernel has native IPv6 packet types and an IPv6 parser.
- The CPU binds a hardware-created UNBIND entry; it does not allocate or hash-search.
- The MT7530 ACL path is present through `/sbin/switch` and `fe_do_ioctl`; the HNAT
  ACL policy engine is not built under `CONFIG_HNAT_V2`.
- `PPE_HASH_SEED` is fixed at `0x12345678`.
- `BIT_IPV6_HASH_FLAB` is defined but disabled. `PpeSetFoeEbl` also ORs
  `BIT_IPV6_HASH_GREK` in the source, but the observed `0x1a007700` value has bit 20
  clear; the exact GREK/high-bit mapping is unresolved. The high `0x1a000000` bits are
  not in the HNAT_V2 flow-set map.

## What hardware resources are apparently unused or restricted?

- **IPv6 5T L4 fields:** not a CPU-owned restriction. Hardware creates the lookup keys;
  the absence of CPU writes is expected. Verify pre-bind values before treating it as a
  gap.
- **MT7530 ACL block:** the utility and VTCR/ioctl path are present, but EdgeOS does not
  install ACL rules; the utility does not expose IPv6-address rules.
- **HNAT ACL/accounting/meter policy:** excluded by `CONFIG_HNAT_V2=y`.
- **IPv6 flow-label hashing:** `BIT_IPV6_HASH_FLAB` is defined but disabled.
- **IPv6 CLI nodes:** ADK-gated, not usable on ER-X.

## What useful modern IPv6 capability could we unlock first?

Do not start with a CPU field-write patch. The strongest sequence is:

1. Verify the hardware-owned IPv6 key model (candidate B2).
2. If confirmed, evaluate flow-label-aware hashing (`BIT_IPV6_HASH_FLAB`) as a
   hash-input selector for 5T/6RD.
3. Pursuing MT7530 ACL-based IPv6 service classification remains the concrete
   dormant-resource opportunity.

Precomputed software intent with hardware-triggered binding (model 2) is the most
promising proactive extension; direct FOE table writing (model 1) is not supported by
the evidence.

## What evidence or intervention is still required?

The smallest next step is a lab-only raw snapshot of one 80-byte UNBIND entry at
`HIT_UNBIND_RATE_REACH`, before and after `PpeSetEntryBind`, on a recoverable ER-X. It
must show exact equality between the controlled ingress lookup fields and the observed
hardware fields, preserve the same entry generation across the bind, and provide
independent hit evidence. A nonzero value, packet delivery or a BIND state alone is not
sufficient. No production instrumentation, module load or router mutation is authorized.
The exact protocol is in `physical-verification.md`.

## What should we stop investigating?

- The inference that the absence of CPU port/protocol writes proves zero fields; the
  hardware is a DMA writer and the CPU preserves its keys.
- The older `mtk_offload.c` `AF_INET6` rejection as shipping behavior; it is a
  different lineage.
- The presence of an HNAT ACL policy engine in the shipping kernel; it is not built.
- The idea that an 80-byte entry alone proves IPv6 5T hardware execution.
- The missing index 115 as a shipping-specific workaround; the shipping list is
  identical.
- Broad synthetic benchmarking or generic Ethernet performance work.

## What did we actually accomplish?

We established the exact shipping source-to-binary correspondence for the HNAT driver,
resolved the historical IPv6 discrepancy, corrected the L4-gap inference to a
hardware-owned key model, reconstructed the hardware-created UNBIND -> CPU bind
lifecycle and field-ownership matrix, recovered the 16K x 80-byte FOE geometry and
reservation list, reconstructed the MT7530 VTCR/ACL path and its locking limitations,
pinned the upstream `c4f033d9` and historical HNAT v2 ancestors, and extended the
offline codec/tests. No router was mutated and no vendor binary was executed.

## Direct answers

- **Does hardware populate IPv6 lookup fields autonomously?** Strongly supported by the
  architecture and the shipping bind pattern: hardware creates the UNBIND entry and
  reports its index; the CPU preserves ports/protocol. Exact values require lab
  observation.
- **Is the missing-port-write patch justified?** No. It is withdrawn; it would
  overwrite hardware-owned keys or be a no-op.
- **What does the dormant flow-label mode do?** It is a source-defined hash-input
  selector for IPv6 5T/6RD, disabled in shipping. It is not established as a
  transport-independent lookup mode.
- **Could it enable useful operations?** Potentially flow-label-aware ECMP/service
  differentiation for 5T/6RD; not security, isolation or SRv6 endpoint processing.
- **Which programming model is strongest?** Hardware-managed lookup keys with
  software-supplied actions (model 3), with precomputed intent (model 2) as the
  proactive extension.
- **Smallest physical observation?** One lab pre/post-bind raw 80-byte UNBIND entry
  snapshot at `HIT_UNBIND_RATE_REACH`, with exact ingress-key equality, entry generation
  tracking and independent hit evidence; the full acceptance and inconclusive rules are in
  `physical-verification.md`.
