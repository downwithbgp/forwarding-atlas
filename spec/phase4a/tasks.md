# Phase IV-A tasks

**Status legend:** `pending`, `in_progress`, `done`, `blocked`.
**Verification gate:** each done task must pass its listed check before commit.

## P4A-T01 — Frame, branch, charter and PR dependency assessment

- Create `phase4a/native-ipv6-silicon` from signed Phase III `664cc39`; do not rewrite published
  history.
- Write `research/ipv6-native/charter.md` as the IPv6-native governing charter.
- Record the PR graph: PR #2 independent; PR #3 base `main`; PR #4 base `phase3` branch (stacked).
- Record that no PR is merged without owner approval, and that a squash/rebase merge of PR #3 would
  invalidate the stack; the fallback is an owner-approved re-base or a fresh `main`-based PR.
- Add the charter-section → requirement → task → artifact traceability table.
- Verification: `git merge-base --is-ancestor origin/main HEAD`; clean tree; signed commit.

## P4A-T02 — Phase III closure correction

- Affirm Phase II-C negative findings and Phase III false leads F-001–F-008.
- Replace the single "IPv6 unproven" statement with the six-claim separation.
- State that the vendor `AF_INET6` rejection is an implementation limitation, not silicon proof.
- State that OpenWrt #6999 is not confirmation (closed as duplicate; reporter claim unverified).
- State that #10572 is a netfilter flow-table crash, not a PPE erratum or a hardware success.
- Verification: cross-links to Phase III audit/review; no claim exceeds its evidence label.

## P4A-T03 — Evidence reconciliation

- Pin the sources: OpenWrt #6999, OpenWrt `e3166643`, linux-mediatek 2022-April/038380,
  Linux `817b2fdf` (5.19 cycle), OpenWrt #10572, OpenWrt 21.02/22.03/23.05 patch presence, vendor
  `kernel_e50`.
- Add each new source to `research/silicon-discovery/source-corpus.yaml` with URL/commit/tag,
  access date and, where applicable, file hashes.
- Produce a six-claim table with evidence for/against, explicit claim scope and unknowns.
- Verification: every source has a stable pin and access date; no binary-derived claim.

## P4A-T04 — Native IPv6 FOE architecture

- Document IB1/IB2, IPv6 3T/5T/6RD body layouts, offsets, endianness and reserved words.
- Document parser/flow-config registers (`IP6_3T_ROUTE`, `IP6_5T_ROUTE`, `IP6_6RD`) and the vendor
  versus upstream initialization difference.
- Resolve 64-byte vendor vs 80-byte V1 as a **format/layout** difference, not a proven silicon
  difference; preserve actual MT7621/EdgeOS size as UNKNOWN.
- Verification: schema/offset tests; independent byte fixtures.

## P4A-T05 — Source-pinned implementation map

- Trace control-plane rule → `mtk_flow_offload_replace` → `mtk_foe_entry_prepare` →
  `mtk_foe_entry_set_ipv6_tuple` → output device → `mtk_foe_entry_commit` (software shadow + hash) →
  first-packet `mtk_ppe_check_skb` → `__mtk_foe_entry_commit` (hardware table write + cache clear) →
  hardware lookup/exception/aging. Note the L2-subflow path as a second writer.
- Correct Phase III's shorthand: "commit" must name which function is meant; only
  `__mtk_foe_entry_commit` writes `ppe->foe_table`.
- Mark every step as software-architecture or silicon-candidate.
- Verification: line/function pins at `817b2fdf`; no claim that `mtk_foe_entry_commit` alone writes
  hardware.

## P4A-T06 — 3T versus 5T analysis

- Document exact match fields: 3T = src/dst + protocol; 5T = src/dst + ports + IB1 UDP bit.
- Document that upstream flow offload selects 5T only; 3T is defined/encodable but has no upstream
  caller in the inspected tree.
- Document flow label absence, traffic class absence, extension-header uncertainty and protocol-class
  eligibility.
- Verification: codec tests for both bodies; no wildcard/prefix claim.

## P4A-T07 — Extension-header and exception-reason matrix

- Enumerate no-EH, Hop-by-Hop, Destination Options, Routing/SRH, Fragment, AH, ESP, multiple/unknown
  next headers.
- Separate parser recognition, traversal, port extraction, lookup eligibility, transit, endpoint,
  mutation and exception.
- Map CPU reasons `OPTION_HEADER` and `TUNNEL_OPTION_HEADER`; do not over-interpret them.
- Add the exception-reason coverage table: TTL/hop-limit, IPv6 fragments, MTU/PMTU, VLAN violation,
  TCP FIN/SYN/RST, multicast, sampling, pre-bind, invalid. Classify each acceptable/unsafe/UNKNOWN.
- Verification: matrix has no "supported" claim without source/live evidence; future packet classes
  are bounded.

## P4A-T08 — Proactive-state feasibility

- Establish that the current Linux path installs a software shadow entry and defers the hardware write
  until a packet exception.
- Assess proactive write via internal/static path, ownership, timestamp, cache, table slot and
  invalidation.
- Define mandatory invalidation events and fail-closed rules.
- Verification: implementation-map cross-check; no live write.

## P4A-T09 — SRv6 memo

- Read `edgeos-srv6` read-only.
- Decompose End, End.X, End.DX6, End.DT6, encapsulation and reduced encapsulation into operations.
- Separate outer IPv6 transit from local SID/SRH/DA/SL/decapsulation work.
- Verification: no offload claim from a single expressible operation; no modification of the SRv6
  project.

## P4A-T10 — EVPN/VXLAN memo

- Read `edgeos-vxlan` and any available EVPN artifacts read-only.
- Separate outer IPv6/UDP transit, VXLAN encap/decap, VNI/inner-frame recognition, L2 forwarding,
  remote-MAC/VNI state, mobility/withdrawal and split-horizon.
- Verification: no claim that UDP transit equals VXLAN offload; no modification of sibling projects.

## P4A-T11 — SADR/policy memo

- Read `edgeos-ipv6-sadr` read-only.
- Map exact-match FOE state to per-flow policy decisions; reject prefix/wildcard claims.
- Define invalidation on policy, provider, route, next-hop, neighbour, interface, firewall and BGP
  changes.
- Verification: offline correctness model; no bypass of firewall/neighbour/routing correctness.

## P4A-T12 — Observability, multicast and QoS

- Observability: accounting/MIB, CPU reasons, FOE index, sampling, occupancy; no assumption that a
  read is non-mutating; no NetFlow activation.
- Multicast: switch L2 replication versus IPv6 multicast routing; MLD/PIM are software.
- QoS: DSCP/traffic class, qid/pse_qos, queue selection versus bandwidth guarantee; MT7623 gate is not
  MT7621 proof.
- Verification: each finding labelled; no unsupported register access.

## P4A-T13 — Composition and acceleration matrix

- Build the compatibility matrix (proactive + invalidation, 3T + exceptions, SADR + egress, underlay
  + switch, forwarding + accounting, forwarding + QoS, CPU-assisted + hardware).
- Reject mutually exclusive fields/modes and unsupported recirculation.
- Produce the modern IPv6 protocol acceleration matrix.
- Verification: every composition has a hardware-executed benefit or is rejected.

## P4A-T14 — Codec extension

- Keep `mtk-v1-80` IPv4 behavior unchanged (IB2 at byte 16, L2 at byte 44).
- Add separate 80-byte formats `mtk-v1-80-ipv6-3t`, `mtk-v1-80-ipv6-5t` and `mtk-v1-80-ipv6-6rd`
  with body-specific field tables: IPv6 body IB2 at byte 56, L2 at byte 60; 5T `dest_port` at 36,
  `src_port` at 38; 3T protocol at 36; 6RD fields at 36–55.
- Refactor `FoeFormat` only as needed for per-format body fields; do not reinterpret an IPv6 body as
  IPv4 or expose a mixed flat field set.
- Add endianness, reserved-bit, type/body mismatch, truncation and random round-trip tests.
- Add independent fixtures not produced by the encoder.
- Verification: `pytest tests/test_foe_codec.py`; Ruff; no hardware backend.

## P4A-T15 — IPv6 intent prototype

- Implement `tools/ipv6_intent.py` with the design schema and deterministic JSON report.
- Use an unambiguous `entry_format` (`mtk-v1-80-ipv6-3t|5t`), one platform field, explicit lifecycle,
  source-derived egress indexing and claim scope.
- Reject IPv4/NAT/unknown/unsafe requests; no silent software fallback.
- Verification: accepted/unsupported/unknown/invalid golden tests; no `/dev/mem`, `mmap` or write
  backend; schema validation.

## P4A-T16 — Applicability matrix and ledger

- Extend the applicability schema with an optional `claim_scope` and add IPv6-specific features with
  evidence and next action; or provide a dedicated IPv6 matrix schema. Either way, test it.
- Rank candidates by evidence strength, practical value, novelty, risk and prerequisite.
- Preserve Phase III false leads and add IPv6-specific false leads.
- Verification: JSON Schema, unique IDs, ranks 1..N, source references exist.

## P4A-T17 — R1 IPv6-native proposal

- Replace the IPv4/IPv6 comparison with the R1 design in the charter.
- Define controls, matched flows, packet classes, metrics, converging evidence, falsification and
  limitations.
- Verification: no execution; explicit D2/H7-P prerequisites and recovery.

## P4A-T18 — R3 proactive IPv6 proposal

- Define silicon applicability, driver ownership, entry/register identity, table allocation, cache
  coherence, lifecycle, topology, semantics, negative controls, independent evidence, invalidation,
  firewall preservation, failure detection, recovery access and restoration.
- State explicitly that the shared production ER-X is not R3-eligible without owner-provided
  recoverable/expendable status and cleared D2/H7-P gates.
- Verification: no execution; global flush rejected as rollback; smallest recoverable footprint.

## P4A-T19 — Coexistence and recovery assessment

- Re-observe the local records read-only; record the external D2 state and H7-P lock as active.
- Confirm no competing lock or modification.
- Verification: no write to another project; no claim that the gate is clear.

## P4A-T20 — Qualification and PR

- Run full regression: `pytest`, Ruff, format, data validation, docs links, manuscript build.
- Run independent review; address must-fix/should-fix findings and record dispositions.
- Audit provenance, signatures, publication hygiene and deliverable traceability.
- Commit signed checkpoints; push; open stacked PR; do not merge.
- Record the required PR #3 merge strategy (merge commit preferred; squash/rebase requires an
  owner-approved re-base) and the fallback.
- Verification: all checks green; PR open/unmerged; continuation record current.
