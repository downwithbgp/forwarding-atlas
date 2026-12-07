# Phase III design — evidence pipeline and artifact architecture

## 1. Research pipeline

```
source corpus (pinned)
  → driver-lineage map
  → silicon-applicability matrix
  → architecture model
  → register atlas + FOE atlas
  → primitive catalog
  → discrepancy analysis
  → capability ledger (ranked)
  → offline representation / validator
  → experiment design (R0–R5)
  → independent review
```

The pipeline is deliberately evidence-first. A candidate enters the ledger only after a source or
observation establishes a mechanism worth testing. A field name alone is not a mechanism.

## 2. Source corpus

Three lineages are tracked separately, with their shared ancestry traced:

1. **Upstream Linux**: the modern `mtk_eth_soc`/`mtk_ppe` driver and its history, including the
   commit that added MT7621 PPE support and the changes that introduced v2/v3 entry formats.
2. **Vendor-compatible 4.14.54**: the locally available `kernel_e50` tree and the vendor GPL source
   bundle. These contain vendor HNAT/PPE code (`mtk_offload.c`, `mtk_offload.h`, `soc_mt7621.c`,
   `gsw_mt7621.c`) that upstream 4.14.54 does not. The bundle establishes source provenance; it
   does **not** establish that EdgeOS 3.0.1 runs this exact code or configuration.
3. **OpenWrt/LEDE history**: the legacy ramips Ethernet driver, the 2018 hardware-NAT patch series,
   the 2020 removal/transition and the hardware QoS structures. The 2018 series is itself a
   MediaTek-SDK-derived port; it is not independent confirmation of a field or mechanism.

Additional community/vendor-derived implementations are recorded only after their lineage is traced.
Upstream `mtk_ppe` and the vendor HNAT code share field definitions and naming; authorship is not
evidence. Independence is claimed only where the derivation path is actually broken.

Every source entry records: repository or bundle identity, pinned commit/tag or tarball SHA-256, file
path, line range where stable, file SHA-256, licence, access date and what it does **not** establish.

## 3. Artifact layout

```
docs/phase3/
  relationship.md                            branch/base/PR relationship
  review.md                                  independent technical review (P3-T25)
  audit.md                                   regression/provenance/publication audit (P3-T27)
research/silicon-discovery/
  charter.md                                 revised mission
  evidence-taxonomy.md                       evidence + capability status
  coexistence-assessment.md                  live-access decision
  source-corpus.md                           pinned corpus index
  live-reconnaissance.md                     deferred live record (P3-T24)
  capability-ledger.yaml                     ranked candidates
  candidates.md                              strongest-candidate deep dives
  qos-feasibility.md                         hardware QoS assessment
  ipv6-proactive-feasibility.md              proactive IPv6 forwarding assessment
  integration-opportunities.md               EVPN/VXLAN/SRv6/SADR memo
  programming-model.md                       constrained match-action IR
  hardware-execution-verification.md         proof-of-execution methodology
platforms/mediatek/mt7621/
  driver-lineages.md                         lineage map
  silicon-applicability.yaml                 generation matrix
  architecture-acceleration.md               Phase III architecture model
  registers.yaml                             register atlas
  foe.md                                     FOE atlas
  primitives.yaml                            primitive catalog
  discrepancies.md                           discrepancy analysis
  edgeos-offload.md                          vendor/EdgeOS implementation inventory
schemas/
  register-atlas.schema.json
  silicon-applicability.schema.json
  hardware-primitive.schema.json
  capability-ledger.schema.json
tools/
  foe_codec.py                               offline codec + CLI
  capability_validate.py                     offline validator
experiments/hardware/
  proposed/apparatus.md                      R0–R5 apparatus
  proposed/next-campaign.md                  first experiment proposal
  safety/phase3-plan.md                      safety/recovery
spec/phase3/                                 requirements/design/tasks
```

No empty directory hierarchy is created. Files are added only when they contain substantive content.

The existing `platforms/mediatek/mt7621/architecture.md` remains the Phase I inventory; the Phase III
deep model is `architecture-acceleration.md`. `sources.md` remains the Phase I source register; the
Phase III pinned corpus is `source-corpus.md`. Phase III cites, and does not silently replace, the
Phase I record. `platforms/mediatek/mt7621/README.md` and `open-questions.md` are updated by P3-T28
to point at the new artifacts and to retire questions that this phase resolves.

## 4. Register and FOE representation

### 4.1 Register atlas

Each entry records:

- `block` (FE, PPE, QDMA, switch, PSE, GDMA);
- `identifier` and optional `alias`;
- `offset` plus `base` (`ppe_base` + offset, `fe_base` + offset, physical, indirect, table);
- `width`, `access`, `reset`/`observed` values where established;
- `fields` with bit ranges, masks and meanings;
- `reserved` ranges;
- `generations` and `conditions`;
- `evidence` label and source pins;
- `conflicts` and `confidence`;
- `side_effects` and `safety` notes.

The atlas explicitly forbids offset comparison across bases. The local vendor driver sets
`ppe_base = fe_base + 0xe00` and uses `cr_set_field(ppe_base + PPE_TB_CFG, ...)`; modern upstream
maps a separate PPE base at `fe_base + 0xc00` and uses `MTK_PPE_TB_CFG` at `0x21c` relative to that
base. The two expressions denote the same physical register: `0xc00 + 0x21c = 0xe1c`, which is the
vendor's `0xe1c` offset. The atlas stores both the raw offset and the base expression, never the
offset alone.

### 4.2 FOE atlas and codec

The local vendor 4.14.54 `struct mtk_foe_entry` is a 64-byte IPv4 HNAPT/HNAT layout with a packed
information block. The broader SDK-derived HNAT lineage uses an 80-byte entry union and selects
`PPE_TB_CFG.TB_ENTRY_SIZE = ENTRY_80B`; upstream Linux MT7621 declares the V1 80-byte format and sets
`MTK_PPE_TB_CFG_ENTRY_80B`. The 64-byte local layout is the IPv4 portion of the 80-byte union, not
proof that the MT7621 hardware entry is 64 bytes. The actual MT7621/EdgeOS entry size and table size
are `UNKNOWN`; the codec records the source format explicitly and does not label either as the
silicon truth.

Formats are named by provenance, not generation:

- `hnat-sdk-v1-64` — local vendor 4.14.54 IPv4 HNAPT/HNAT layout (64 bytes). IP addresses, ports and
  information blocks are host-endian; MAC address halves and `etype` are stored byte-swapped /
  network order; bitfields are LSB-first. In the non-RALINK build the information block matches the
  upstream V1 positions (timestamp 14:0, keepalive 15, VLAN layer 18:16, PPPoE 19, VLAN tag 20,
  packet sample 21, cache 22, tunnel decap 23, TTL 24, packet type 27:25, state 29:28, UDP 30,
  static 31). The RALINK build uses a 2-bit `vpm` at bits 20–21 and has no packet-sample bit.
- `mtk-v1-80` — upstream Linux V1 union (80 bytes; the IPv4 variant is 64 bytes). The V1
  information-block positions are the same as above, with bits 19–23 renamed. The union adds
  MAC/control space beyond the IPv4 tuple.
- `mtk-v2-96`, `mtk-v3-128` — upstream layouts. They are deferred because there is no MT7621
  applicability evidence, not because the layouts are unknown.

Packet-type numbering differs across formats: vendor 0 HNAPT, 1 HNAT, 3 DS-Lite, 4/5/7 IPv6;
upstream 0 HNAPT, 1 route, 2 software-only bridge, 3 DS-Lite, 4/5/7 IPv6. The decoder requires the
format and never infers it from the type alone.

The codec:

- decodes to a field map and preserves unknown bits;
- encodes from a validated field map;
- rejects out-of-range fields and unsupported combinations;
- round-trips byte-exactly;
- has no hardware-write interface.

## 5. Capability selection

Candidates are ranked by evidence quality, potential functionality, novelty, IPv6 relevance,
performance potential, implementation effort, verification difficulty, recovery risk, compatibility
with forwarding semantics and dependence on undocumented behaviour.

The first candidate set is drawn from concrete source-level discrepancies, not brainstorming:

- the local vendor 4.14.54 offload path implements IPv4 HNAPT/HNAT and rejects `AF_INET6`, while
  its debugfs packet-type table and the broader SDK-derived HNAT lineage include IPv6 3-tuple,
  5-tuple and 6RD types. Runtime IPv6 enablement is the question, not whether the names exist;
- local vendor configuration uses 4K entries and 64-byte entries; upstream MT7621 declares the V1
  80-byte format and a 16,384-entry driver constant; the SDK-derived HNAT lineage reports an 8K
  default and accepts 1K–16K. The actual MT7621/EdgeOS table and entry sizes are `UNKNOWN`;
- hardware QoS is gated by `CONFIG_NET_MEDIATEK_HW_QOS` and by offload-version data (the V1 entry
  format covers MT7621/MT7623/MT7622; the V2 96B format covers MT7981/MT7986; the V3 128B format
  covers MT7988; MT7629 has no PPE init in the inspected driver). The 2018 OpenWrt code's MT7623
  condition is a lead, not proof of an MT7621 silicon limit;
- FOE `qid`/`fqos`/`dscp`/`port_mg`/`port_ag`/`dp` fields and their actual use in the local vendor
  path, including the `CONFIG_NET_MEDIATEK_HW_QOS` block;
- static/bind/unbind states, timestamp/keepalive semantics and the MT7621 boundary-entry
  reservation (upstream skips entries 12/25/38/51/76/89/102 in every 128-entry block; the vendor
  lineage must be checked for the same or an extended set);
- hardware accounting groups and MIB counters: upstream MT7621 does not set `.has_accounting`; the
  local vendor path contains a UBNT-specific `AC_BASE` accounting timer, so the status is
  "present but driver-gated/possibly unused", not "available";
- switch/PPE composition and CPU-reason observability.

## 6. Validation and review

- JSON/YAML artifacts validate against schemas.
- Codec tests include round-trip, field-width, endianness, reserved-bit preservation and invalid
  combinations.
- The validator tests representable/unknown/rejected outcomes; unknown is never treated as supported.
- Documentation tests check relative links and sensitive-token rules.
- An independent review checks cross-generation assumptions, register bases, endianness, FOE layout,
  switch-vs-PPE confusion, licensing, safety and disclosure.
- The PR stops at the owner review gate; no merge, tag or release.

**Modelling abstraction.** The programming model treats the PPE as a constrained flow-table /
match-action substrate. This is a modelling abstraction. The hardware's matching semantics are a
fixed-function flow-table lookup; arbitrary masked, prefix or ternary matching is not established and
must not be assumed.

## 7. Session checkpoint

This session establishes the Phase III research frame: branch relationship, charter, evidence
taxonomy, coexistence assessment, requirements, design and tasks. The candidate ledger, atlases,
codec, validator and executable experiment design are the next workstreams and are not claimed as
complete. Live reconnaissance is deferred under the coexistence assessment. No physical experiment is
executed.
