# Phase IV-A design — native IPv6 silicon exploration

**Status:** Planned design. Offline only; no hardware backend.

## 1. Branch and publication model

Phase IV-A is stacked on Phase III because it extends the Phase III source corpus, FOE codec and
capability model:

```
origin/main e137f25
  └─ phase3/mt7621-silicon-discovery 664cc39  (PR #3, open, unmerged)
       └─ phase4a/native-ipv6-silicon          (PR #4, base = phase3 branch)
```

The Phase II-C branch (`69386b4`, PR #2) remains independent and unmerged. Phase IV-A does not
rebase, merge, rewrite or force-push any published branch. If the owner merges PR #3 first, PR #4 can
be retargeted to `main` without changing its commits; if PR #3 is rejected, the Phase IV-A artifacts
still stand as a correction but their base must be re-established explicitly.

## 2. Evidence model

Every claim uses the existing two-axis model:

- **Evidence label:** DOCUMENTED, SOURCE-DERIVED, BINARY-DERIVED, LIVE-OBSERVED,
  EXPERIMENTALLY-VERIFIED, INFERRED, HYPOTHESIZED, CONTRADICTED, UNKNOWN.
- **Capability status:** exposed by stock EdgeOS, implemented elsewhere, present but unused,
  potentially dormant, potentially undocumented, potentially composable, unsupported by the current
  driver, demonstrably unsupported, applicability uncertain.

Phase IV-A adds a **claim-scope** axis so the six claims cannot be conflated:

| Scope | Question |
|---|---|
| `silicon` | Does the MT7621 block physically implement the operation? |
| `upstream-generic` | Does the upstream MediaTek driver/model define it? |
| `upstream-mt7621` | Does the MT7621-specific upstream data/selection use it? |
| `edgeos-historical` | Is there credible historical evidence that a vendor EdgeOS build used it? |
| `edgeos-3.0.1` | What does the exact shipping firmware do? |
| `owner-device` | What has been observed on the owner's ER-X? |

A statement is only as strong as its scope. "Upstream V1 defines IPv6 5T" is `upstream-generic`, not
`silicon`. "OpenWrt 22.03 carries the patch" is `upstream-mt7621` implementation presence, not a
measurement.

## 3. Artifact architecture

| Area | Artifact | Purpose |
|---|---|---|
| Charter | `research/ipv6-native/charter.md` | IPv6-native mission, scope, evidence rules, priorities |
| Closure | `docs/phase4a/closure-and-dependencies.md` | Phase III corrections, PR graph, merge order |
| Evidence | `research/ipv6-native/evidence.md` | Six-claim reconciliation of the cited sources |
| Applicability | `platforms/mediatek/mt7621/silicon-applicability.yaml` | IPv6 features with claim scope |
| Implementation | `research/ipv6-native/implementation-map.md` | Source-pinned Linux path and architecture boundary |
| FOE format | `platforms/mediatek/mt7621/ipv6-foe.md` | V1 3T/5T/6RD layout, lifecycle, hashing, layout conflict |
| 3T/5T | `research/ipv6-native/three-tuple-vs-five-tuple.md` | Match semantics and eligible protocol classes |
| Extension headers | `research/ipv6-native/extension-headers.md` | Parser matrix and bounded future packet classes |
| Proactive state | `research/ipv6-native/proactive-state.md` | Feasibility, lifecycle, ownership, invalidation |
| Composition | `research/ipv6-native/composition.md` | Compatibility matrix and modern-protocol acceleration matrix |
| Integration | `research/ipv6-native/srv6.md`, `evpn-vxlan.md`, `sadr.md` | Operation-level memos |
| Observability | `research/ipv6-native/observability-multicast-qos.md` | Accounting, multicast and QoS findings |
| Ledger | `research/ipv6-native/ledger.yaml` | Ranked IPv6-specific candidates and false leads |
| Prototype | `tools/foe_codec.py`, `tools/ipv6_intent.py` | Offline representation and intent validation |
| Experiment | `experiments/hardware/proposed/ipv6-r1.md`, `ipv6-r3.md` | IPv6-native R1 and recoverable R3 designs |
| Qualification | `docs/phase4a/review.md`, `audit.md`, `continuation.md` | Review, audit and handoff |

## 4. Codec design

The existing `tools/foe_codec.py` format `mtk-v1-80` models the **IPv4** `struct mtk_foe_ipv4` body:
IB1 at byte 0, the IPv4 tuple at 4–15, IB2 at byte 16, and L2 at byte 44. That flat field table is
not a generic V1 layout and must not be reused for IPv6 bodies, whose IB2 and L2 are at different
offsets.

Phase IV-A adds three separate 80-byte formats, each with its own body field table:

- `mtk-v1-80-ipv6-3t` — IPv6 3-tuple route (upstream packet type 4).
- `mtk-v1-80-ipv6-5t` — IPv6 5-tuple route (upstream packet type 5).
- `mtk-v1-80-ipv6-6rd` — IPv6 6RD transformation (upstream packet type 7).

The format names state provenance and do not imply MT7621 silicon support.

### 4.1 Common IPv6 body map (entry-relative bytes)

| Bytes | Field | Notes |
|---:|---|---|
| 0–3 | `ib1` | Common IB1 |
| 4–19 | `src_ip[4]` | Four host-order 32-bit words |
| 20–35 | `dest_ip[4]` | Four host-order 32-bit words |
| 36–39 | union | 3T protocol or 5T ports |
| 40–51 | `_rsv[3]` | Reserved; preserved |
| 52–55 | `udf` | Plain IPv6 body; 6RD reuses this range |
| 56–59 | `ib2` | Queue/destination/accounting/DSCP |
| 60–79 | `l2` | 20-byte `struct mtk_foe_mac_info` |

The L2 tail is: `vlan1` 60–61, `etype` 62–63, `dest_mac_hi` 64–67, `vlan2` 68–69, `dest_mac_lo`
70–71, `src_mac_hi` 72–75, `pppoe_id` 76–77, `src_mac_lo` 78–79.

### 4.2 Body-specific semantics

- **3T (bytes 36–39):** `protocol` is a one-byte value at 36; bytes 37–39 are `0xa5` padding. The
  little-endian word is `0xa5a5a500 | protocol`. Ports are not matched.
- **5T (bytes 36–39):** `dest_port` is a host-order `u16` at 36–37; `src_port` is a host-order `u16`
  at 38–39 (`struct mtk_foe_ipv6` union order). There is no full protocol byte; only the IB1 `udp`
  bit distinguishes UDP from non-UDP. No flow label or traffic class is present.
- **6RD (bytes 36–55):** `dest_port` 36–37, `src_port` 38–39, `tunnel_src_ip` 40–43,
  `tunnel_dest_ip` 44–47, `hdr_csum` 48–49, `dscp` 50, `ttl` 51, `flag` 52, `pad` 53,
  `per_flow_6rd_id` 54 (one byte), `pad2` 55. It is a transformation format, not plain IPv6 routing.
- Reserved words are preserved byte-for-byte; an encoder only changes named bits. A decoder for a
  non-matching packet type must not reinterpret the body.
- Endianness: IPv6 addresses are stored as four host-order 32-bit words after per-word
  `be32_to_cpu`; ports after `be16_to_cpu`; MAC halves as the big-endian field value returned by
  `get_unaligned_be32`/`be16`, inserted into the little-endian field. Tests pin the 5T
  `dest_port`/`src_port` positions at 36/38 and the IPv6 IB2/L2 positions at 56/60.
- The IPv4 `mtk-v1-80` behavior (IB2 at 16, L2 at 44) stays unchanged; a regression test pins it.

## 5. IPv6 intent prototype design

`tools/ipv6_intent.py` accepts a JSON intent with an explicit schema:

```json
{
  "schema_version": 1,
  "platform": "MT7621",
  "entry_format": "mtk-v1-80-ipv6-5t",
  "entry_layout": "upstream-v1",
  "claim_scope": "upstream-mt7621",
  "packet": {
    "family": "ipv6",
    "src": "2001:db8:1::1",
    "dst": "2001:db8:2::1",
    "next_header": 6,
    "src_port": 12345,
    "dst_port": 443,
    "flow_label": 0,
    "traffic_class": 0,
    "hop_limit": 64
  },
  "match": "5tuple",
  "egress": {
    "kind": "gmac",
    "index": 1,
    "index_provenance": "source-derived; port numbering is not verified on MT7621"
  },
  "state": {"kind": "bind", "static": false, "lifecycle": "reactive_first_packet"},
  "l2": {"src_mac": "02:00:00:00:00:01", "dst_mac": "02:00:00:00:00:02"}
}
```

`entry_format` is unambiguous and selects the body table. `claim_scope` is one of
`upstream-generic` or `upstream-mt7621`; it is never `silicon`. `lifecycle` is
`reactive_first_packet` or `proactive_proposed`; `static: true` is rejected unless the lifecycle is
`proactive_proposed` and the report lists mandatory invalidation events.

The result is a report, never hardware bytes written:

- accepted/rejected with a reason code;
- required packet format and entry type;
- exact match fields and fields ignored by hardware;
- field encoding table with byte offsets and provenance;
- egress requirements and unsupported combinations;
- resource dependencies (table slot, boundary reservation, cache);
- mandatory invalidation events;
- evidence scope for both the format definition and the MT7621 selection;
- verification requirements;
- explicit `no_hardware_write: true`.

The interface rejects: IPv4 addresses, NAT/NAPT, unknown entry layouts, 3T with ports, 5T without
ports, 6RD as plain routing, flow-label/traffic-class matching claims, static state without a
lifecycle, and any request that would imply an MT7621 silicon guarantee.

## 6. Implementation-map design

The map is pinned to upstream commit `817b2fdf166766b462a034a8cc87d0b53c0054ec` (Linux 5.19) and
walks:

1. nftables flowtable / `nf_flow_offload_ipv6_hook` control-plane rule.
2. `flow_rule` keys: meta, control, basic, IPv6 addresses, ports, actions.
3. `mtk_flow_offload_replace`: rejects anything but one `MTK_PPE_PKT_TYPE_IPV6_ROUTE_5T` path.
4. `mtk_foe_entry_prepare`: IB1 state/packet type/cache/TTL; IB2 destination/port group; L2 etype.
5. `mtk_foe_entry_set_ipv6_tuple`: four address words, ports, 3T protocol padding.
6. `mtk_flow_set_output_device`: DSA/GMAC/WDMA egress and queue.
7. `mtk_foe_entry_commit` (v5.19 line 540): hash, `entry->hash = 0xffff`, hlist insert — **software
   shadow only; no hardware table write**.
8. First packet exception: `mtk_ppe_check_skb` → `__mtk_foe_entry_commit` (v5.19 line 503) → table
   write, timestamp, `wmb`/`dma_wmb`, `mtk_ppe_cache_clear`. The L2-subflow path
   (`mtk_foe_entry_commit_subflow`) is a second caller of the same writer.
9. Hardware lookup, exception reasons, aging and invalidation.

Phase III's shorthand that "the driver commits entries" is corrected here: only
`__mtk_foe_entry_commit` writes `ppe->foe_table`. This distinction is the basis of the proactive-state
analysis.

The boundary between Linux flow-table architecture and silicon is explicit: conntrack/flowtable
lifetime, neighbour resolution, firewall eligibility and rule direction are software; tuple match,
L2 rewrite, TTL handling, egress selection and aging are hardware candidates.

## 7. Experiment design

R1 is IPv6-native and uses converging evidence:

- controls: direct Ethernet, switch-only L2 path, routed IPv6 path, fresh vs established flows;
- matched IPv6 TCP/UDP flows, packet sizes, offered load and measurement conditions;
- parser-hypothesis packet classes (no extension header, Hop-by-Hop, Destination Options, Fragment,
  Routing/SRH) only where safely bounded;
- existing supported counters/exception observations where available;
- no inference from latency alone, CPU load alone or throughput alone;
- explicit statement if traffic-only evidence cannot distinguish hardware from software, plus the
  smallest additional intervention.

R3 is a proactive IPv6 entry-programming proposal with exact silicon applicability, driver
ownership, entry-layout identity, register identity, table allocation, cache coherence, lifecycle,
topology, expected semantics, negative controls, independent hardware-execution evidence,
route/neighbour invalidation, firewall preservation, failure detection, independent recovery access
and restoration. A global table flush is not a rollback. No R3 step is executed.

## 8. Safety and coexistence

- The D2 `RECOVERY_REQUIRED` state and H7-P fail-closed lock are external and active.
- Phase IV-A performs no live action; all R1/R3 material is a proposal.
- No lock is created, cleared or substituted.
- No other project's files are modified; SRv6, VXLAN and SADR are read-only inputs.
- Any future live step needs the owning project's recovery clearance, a free H7-P lock, a fresh
  baseline, owner authorization and an isolated topology.

## 9. Verification strategy

- Unit/property tests for codec round-trip, reserved bits, length, body/type mismatch, endianness and
  independent fixtures.
- Schema tests for the IPv6 applicability matrix and ledger.
- Golden tests for intent reports: accepted, unsupported, unknown, invalid.
- Negative tests: no `/dev/mem`, no `mmap`, no `open(` write path, no IPv4/NAT in the IPv6 interface.
- Documentation link checks and publication grep.
- Full `pytest`, Ruff, format, data validation and manuscript build before the qualification commit.
