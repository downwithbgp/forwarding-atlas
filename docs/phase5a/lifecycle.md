# Shipping FOE lifecycle and field ownership

## Sources and confidence

| Source | Identity | Use |
|---|---|---|
| Shipping source | `net/nat/hw_nat` in the v3.0.0-rc9 GPL bundle | Direct source correspondence |
| Shipping binary | ER-e50 v3.0.1 vmlinux, `PpeTxHandler`/`PpeRxHandler`/`PpeSetEntryBind` | Instruction and symbol evidence |
| Historical HNAT v2 | `andy-padavan/rt-n56u` master `32a93db4026cc2cff585d7008373432d888fc1aa` | Comparison implementation |
| Upstream rework | Linux commit `c4f033d9e03e99fb024b2300d61e099aa7646bb7` | Architectural proof of hardware flow creation |

The upstream commit states that the hardware was designed to detect flows and create
flow entries by itself, with software primarily filling egress routing information.
That is architectural evidence, not proof that every vendor generation behaves
identically. The shipping source/binary are the primary evidence; physical observation
remains the final arbiter.

## Lifecycle reconstruction

| Stage | Shipping behavior | Evidence |
|---:|---|---|
| 1 | Allocate one 16,384 x 80 B coherent FOE table, zero it, program `PPE_FOE_BASE`, mark seven boundary entries static per 128 | `FoeAllocTbl`, `PpeSetFoeHashMode`; binary `PpeInitMod` |
| 2 | Enable PPE flow types and parser; set 80-byte mode, 16K table, hash seed `0x12345678`; set search-miss action `FWD_CPU_BUILD_ENTRY = 3` | `PpeEngStart`, `PpeSetFoeEbl`, `PpeSetFoeHashMode` |
| 3 | First ingress packet is parsed by hardware and looked up in the FOE table | Hardware parser; no CPU instruction required |
| 4 | On miss, the configured action forwards to CPU and builds an entry; the hardware creates an UNBIND entry with lookup keys | `PPE_FOE_CFG` miss action; `HIT_UNBIND`/`HIT_UNBIND_RATE_REACH` reasons; upstream commit |
| 5 | Hardware counts packets in the UNBIND entry; when the minimum rate is reached it reports `HIT_UNBIND_RATE_REACH` | `ShowCpuReason`; `PpeTxHandler` condition |
| 6 | RX descriptor carries the FOE entry index (`FOE_Entry`) and CPU reason (`FOE_AI`); `PpeRxHandler` takes a direct pointer to `PpeFoeBase[FOE_ENTRY_NUM(skb)]` | `PpeRxHandler`; `ra_nat.h` descriptor macros |
| 7 | `PpeRxHandler` returns 1 for the normal unbind/rate-reached path; the packet continues through the stack | `PpeRxHandler` |
| 8 | On TX, `PpeTxHandler` sees the same descriptor metadata, takes the same direct entry pointer, and binds that existing entry | `PpeTxHandler` |
| 9 | `PpeParseLayerInfo` parses the packet; `PpeFillInL2Info` writes egress L2/VLAN/PPPoE and IB1 layer fields; `PpeFillInL3Info` writes addresses/DSCP/tunnel fields; `PpeFillInL4Info` writes only IPv4 NAT ports | `ra_nat.c` fill functions |
| 10 | `PpeSetForcePortInfo` writes `act_dp` and IB2 queue/account/DSCP; `PpeSetEntryBind` writes timestamp, TTL/cache and state=BIND | `ra_nat.c`; binary `PpeSetEntryBind` |
| 11 | With pre-bind off (shipping config), the transition is direct BIND; with pre-bind on, `udib1.preb` is set and `HIT_PRE_BIND` completes the transition | `PpeSetEntryBind`; `.config` has no pre-bind gate |
| 12 | Subsequent packets hit the BIND entry; hardware forwards and applies the action fields | Hardware; BIND state |
| 13 | Exceptions (TTL, option header, no TCP/UDP, TCP FIN/SYN/RST, keepalive, force-CPU, multicast, MTU) are reported to the CPU | `ShowCpuReason`; `PpeRxHandler` |
| 14 | Aging, keepalive and invalidation are hardware-assisted; software configures timers and can clear the table on disable | `PpeSetAgeOut`, `PpeSetFoeKa`, `PpeSetFoeBindRate`, `FoeTblClean` |

### What the CPU does not do

- It does **not** allocate a new entry in `PpeTxHandler`.
- It does **not** hash-search for a free/best entry; the hardware supplies the index.
- It does **not** copy the entry into a temporary structure and replace it wholesale.
- It does **not** clear the 80-byte entry before binding.
- It does **not** replace the IPv6 lookup keys (`sip`, `dip`, `sport`, `dport`, `prot`).
  The only key-like writes are the IPv6 address writes in `PpeFillInL3Info`, which
  write the same route addresses from the packet; NAT/DSLite/6RD actions are separate.
- It does **not** write `ipv6_5t_route.sport/dport` or `ipv6_3t_route.prot` at all.

### What the CPU does write

- L2 egress: DMAC, SMAC, VLAN1/VLAN2, EtherType, PPPoE session.
- IB1 BIND fields: timestamp, TTL/cache flags, VLAN layer, PPPoE-session flag, VPM,
  state=BIND.
- IPv6 route addresses and DSCP; DS-Lite/6RD tunnel fields.
- IPv4 NAT new tuple and ports; UDP/TCP flag.
- IB2/action: queue, force-port, accounting, metering, DSCP; `act_dp`.
- It preserves the hardware-owned lookup fields.

The ioctl `FoeBindEntry` (`foe_fdb.c` 507-518) is a second CPU bind site; it writes
timestamp/state but is not the normal packet path.

## Field-ownership matrix

Legend: **HW** = hardware-origin/owner; **CPU** = software write; **HW→CPU** =
hardware origin, CPU mirrors/preserves; **?** = unresolved.

| Field | UNBIND view | BIND view | CPU write site | Ownership / notes |
|---|---|---|---|---|
| `ib1.time_stamp` / `pcnt` / `preb` | HW timestamp, packet count, prebind | CPU timestamp; bits reinterpreted | `PpeSetEntryBind` | **HW→CPU**; BIND view overwrites the UNBIND count/prebind bits |
| `ib1.pkt_type` | HW parser result | HW for 3T/5T; CPU for DS-Lite/6RD | `PpeFillInL3Info` (DS-Lite/6RD) | **HW→CPU**; preserve for IPv6 3T/5T |
| `ib1.state` | HW UNBIND | CPU BIND; HW FIN/age | `PpeSetEntryBind` | **HW→CPU→HW** |
| `ib1.udp` | HW for IPv6; CPU for IPv4 HNAPT | same | `PpeFillInL4Info` (IPv4) | **HW→CPU**; preserve for IPv6 |
| `ib1.sta` | table-init static for reserved; HW? | preserved | `FoeAllocTbl` | **HW/static**; CPU does not clear |
| `ib1.vlan_layer`, `psn`, `vpm` | not meaningful | CPU egress metadata | `PpeFillInL2Info` | **CPU** |
| `ib1.ttl`, `cah` | not meaningful | CPU TTL/cache policy | `PpeSetEntryBind` | **CPU**; hardware decrements/uses |
| IPv6 `sip`/`dip` | HW lookup key | same for route; CPU mirrors same addresses | `PpeFillInL3Info` | **HW→CPU**; NAT/DSLite/6RD actions differ |
| IPv6 `prot` (3T) | HW lookup key | HW | none | **HW**; preserve; must not be zeroed by software |
| IPv6 `sport`/`dport` (5T) | HW lookup key | HW | none | **HW**; preserve; absent CPU write is expected |
| IPv6 flow label (FLAB mode) | ? — source/diagnostic interpretation uses the 32-bit ports field; storage/match semantics unresolved | ? | none | **UNRESOLVED, mode-dependent**; see flow-label report |
| `iblk2` queue/account/meter/DSCP | not meaningful / reset | CPU action | `PpeSetForcePortInfo`, `PpeFillInL3Info` (DSCP) | **CPU** |
| `act_dp` | not meaningful / reset | CPU egress selection | `PpeSetForcePortInfo`, `PpeSetExtIfNum` | **CPU** |
| DMAC/SMAC/VLAN/PPPoE | not meaningful | CPU egress L2 | `PpeFillInL2Info` | **CPU** |
| Reserved fields | preserve | preserve | none | **UNKNOWN**; do not assume zero |

The BIND writes cover timestamp bits 0-14, VLAN layer 16-18, PSN 19, VPM 20-21, CAH
22, TTL 24 and state 28-29. Bits 15 (`ka`) and 23 (`rmt`) are not written by the
shipping bind path, so they alias UNBIND `pcnt` bits 7 and 15 after the transition; a
lab snapshot should record this. The CPU also never writes IPv4
`sip/dip/sport/dport`, yet shipping IPv4 HNAT works, which is an additional analogy
for hardware-owned keys. `IPV6_5T_6RD_WITHOUT_TCP_UDP` explicitly says the hardware
parser could not find TCP/UDP ports, supporting hardware port extraction.

## Original ingress versus transformed egress keys

- For IPv6 **3T/5T route**, the entry has one address tuple and no new tuple. The
  hardware-created keys and the egress tuple are the same; `PpeFillInL3Info` rewrites
  the same addresses from the packet. The ports/protocol are hardware keys and are
  preserved.
- For IPv4 **HNAPT**, the hardware key is the original tuple; software writes
  `new_sip/new_dip/new_sport/new_dport` for the egress rewrite.
- For **DS-Lite/6RD**, the tunnel addresses and header fields are software action
  fields; they are not the original IPv6 route keys.
- The upstream rework encodes this split explicitly: `mtk_flow_entry_match()` compares
  the lookup-key prefix, and `__mtk_foe_entry_commit()` writes the action data while
  preserving the hardware-created entry index.

## Candidate B implication

The absence of CPU writes to `ipv6_5t_route.sport/dport` and
`ipv6_3t_route.prot` is **not evidence that those fields are zero**. It is consistent
with intentional hardware ownership:

1. Hardware creates the UNBIND entry and its lookup keys.
2. Hardware reports the entry index on `HIT_UNBIND_RATE_REACH`.
3. The CPU binds that existing entry and writes only L2/action fields.
4. The historical HNAT v2 bind function also omits IPv6 port/protocol writes.
5. The upstream rework explicitly says hardware handles flow detection/entry creation
   and software supplies egress routing.

The proposed CPU field-write patch is therefore **withdrawn** pending physical
observation. Writing packet-derived ports/protocol over a hardware-owned entry could
overwrite the hardware's key representation, disturb the hash/collision state, or be
a no-op; none of those outcomes justify a speculative patch.

## Remaining uncertainty

- Hardware DMA writes cannot be identified by scanning CPU instructions. The
  hardware-ownership conclusion is architectural and source-correlated, not a direct
  observation of a DMA write.
- The exact silicon behavior for MT7621 and this 4.14.54 vendor driver is not
  physically verified. A lab snapshot of the UNBIND entry before and after binding is
  the smallest decisive observation.
- The 3-tuple hardware eligibility and flow-label mode are separate questions; see
  `flow-label.md`, `three-tuple.md` and `physical-verification.md`.
