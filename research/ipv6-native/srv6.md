# Hardware-assisted SRv6 — operation-level memo

**Scope:** Campaign E. Read-only inspection of `edgeos-srv6`; no modification, load, traffic or
hardware access.
**Question:** Can MT7621 acceleration contribute to SRv6 forwarding without implementing every SRv6
operation in hardware?

## 1. Relevant project evidence

The `edgeos-srv6` project implements a standalone GPL SRv6 data plane for EdgeOS 3.0.1 / MT7621. Its
records report:

- an exact vendor-ABI module build;
- software `seg6local` End.DT6 and End.X forwarding on generic x86-64, MIPS Malta and the physical
  ER-X in an isolated H3 experiment;
- H6-P physical qualification of End.DT6 and End.X/End.DT6 forwarding **PASS**, with rate limiting
  **FAIL**, security/lifecycle/reboot **PARTIAL/NOT_TESTED**, and production readiness **false**;
- H5 performance measurements that are partial, transport-constrained and not a native MT7621 SRv6
  capacity claim;
- no HWNAT/hw_nat/mtk diagnostic module or `/proc` interface, no `ethtool`, and HWNAT coexistence
  **NOT_TESTED**;
- no acceleration assumed from module presence or throughput.

This is software SRv6 evidence. It does not show any SRv6 operation executing in the PPE.

## 2. Operation decomposition

| # | Operation | Required semantics | Hardware primitive candidate | Verdict |
|---:|---|---|---|---|
| 1 | Ordinary IPv6 transit of an SRH packet | Forward the outer IPv6 packet without processing the SID | 5T/3T lookup; extension-header parser | **Unproven.** 5T requires ports; SRH is a routing header; 3T is not wired; parser unknown |
| 2 | Local SID recognition | Match a local SID/prefix and select an SRv6 behavior | FOE exact-match on full destination; no prefix | **Software.** FOE cannot express SID prefix matching |
| 3 | SRH parsing | Walk segments, segments-left, TLVs | None | **Software** |
| 4 | Active-segment processing | Select the active segment | None | **Software** |
| 5 | Destination-address replacement | Write the next SID into the IPv6 DA | FOE L2/L3 rewrite is fixed; no SRH-aware mutation | **Software** |
| 6 | Segments-left decrement | Mutate SRH | None | **Software** |
| 7 | Encapsulation | Add outer IPv6/SRH | No generic encap primitive | **Software** |
| 8 | Decapsulation | Remove outer IPv6/SRH | `tunnel_decap` bit for DS-Lite/6RD-like headers only; not SRH | **Software / unproven reuse** |
| 9 | Subsequent IPv6 forwarding | Forward the inner packet after endpoint processing | 5T/3T exact-match | **Possible after CPU processing; unproven** |
| 10 | L2 egress processing | Rewrite MAC/VLAN and select egress | FOE `l2`/IB2 | **Source-derived candidate** |

Operation 9 is the only plausible hardware contribution. It is **post-processing transit**, not SRv6
endpoint acceleration.

## 3. Behavior decomposition

| Behavior | Operations | Hardware-only? | Partial-acceleration possibility |
|---|---|---|---|
| End | 2–6 | No | None beyond post-decap transit |
| End.X | 2–6 + L2 adjacency | No | Post-decap L2 egress candidate |
| End.DX6 | 2–6 + IPv6 forwarding | No | Post-decap 5T/3T transit candidate |
| End.DT6 | 2–6 + table lookup + forwarding | No | Post-decap 5T/3T transit candidate |
| Encapsulation | 7 + outer forwarding | No | Outer 5T transit candidate after CPU encap |
| Reduced encapsulation | 7 + outer forwarding | No | Same |

A single expressible constituent operation (e.g. L2 rewrite or outer transit) does **not** justify a
claim that the behavior is accelerated. The CPU still performs SID recognition, SRH parsing, DA
replacement, SL decrement and encap/decap per packet.

## 4. What partial acceleration would mean

A meaningful partial acceleration would reduce CPU operations, memory copies or software forwarding
stages. The evidence does not show that:

- the SRH-bearing outer packet is eligible for PPE lookup;
- the parser traverses a Routing Header;
- the inner packet can be handed to the PPE after decapsulation;
- the PPE can forward the inner packet without a second CPU pass;
- the per-packet CPU work is reduced rather than shifted.

The `edgeos-srv6` H5 data is transport-constrained and does not isolate HWNAT. No claim is made.

## 5. Verdict

**No SRv6 hardware acceleration is established.** The only defensible statement is that an
SRv6-encapsulated packet might be forwarded as ordinary IPv6 transit if its outer flow is eligible;
the SRH parser and 3T/5T semantics are unproven. All endpoint behaviors remain software. Preserve
exact RFC semantics; do not replace the SRv6 project or modify its artifacts.

## 6. What would change the assessment

- A source/register description of Routing Header traversal.
- A controlled parser test with SRH before a transport header.
- Evidence that a post-decap inner flow is offered to the PPE and hits an entry.
- A measured CPU/copy reduction with independent hardware-execution evidence.

None is available in Phase IV-A.
