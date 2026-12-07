# Phase IV-A continuation record

**Purpose:** Durable handoff for the native IPv6 silicon-exploration programme.

## 1. Position

- Repository: `forwarding-atlas`
- Branch: `phase4a/native-ipv6-silicon`
- Base: Phase III `664cc39` (PR #3, open/unmerged), itself based on `main` `e137f25`
- Phase II-C: `phase2c/real-data-inference` `69386b4` (PR #2, open/unmerged)
- Phase IV-A commits: `007331d`, `6f02566`, `239769a`, `adaf67d`, `7de62bd`, `46ca74e` plus the
  qualification commit
- Working tree: clean after qualification; no live contact or hardware write

## 2. Completed workstreams

| Workstream | Artifact |
|---|---|
| Charter/closure/plan | `research/ipv6-native/charter.md`, `docs/phase4a/closure-and-dependencies.md`, `spec/phase4a/` |
| Evidence reconciliation | `research/ipv6-native/evidence.md`; source-corpus pins |
| IPv6 FOE atlas | `platforms/mediatek/mt7621/ipv6-foe.md`; claim-scoped applicability |
| Campaign analyses | `research/ipv6-native/implementation-map.md`, `three-tuple-vs-five-tuple.md`, `proactive-state.md`, `extension-headers.md`, `srv6.md`, `evpn-vxlan.md`, `sadr.md`, `observability-multicast-qos.md`, `composition.md` |
| Ranked ledger | `research/ipv6-native/ledger.yaml` |
| Offline prototype | `tools/foe_codec.py`, `tools/ipv6_intent.py` |
| Experiments | `experiments/hardware/proposed/ipv6-r1.md`, `ipv6-r3.md` |
| Coexistence/review/audit | `research/ipv6-native/coexistence.md`, `docs/phase4a/review.md`, `audit.md` |

## 3. Principal findings

1. **Six claim scopes are now separate.** MT7621 silicon (S1), upstream-generic (S2),
   upstream-MT7621 (S3), historical EdgeOS (S4), EdgeOS 3.0.1 (S5) and owner device (S6).
2. **Upstream has a real IPv6 routing-offload path.** Linux 5.19+ defines V1 3T/5T/6RD, the IPv6
   tuple/hash and a 5T flow-offload path; it does not support IPv6 NAT/mangling.
3. **MT7621-specific upstream selection is present.** The V1 80-byte path is selected and
   `mtk_ppe_start()` enables the IPv6 flow bits; OpenWrt 22.03/23.05 carry the patch, 21.02 does not.
   This is S3, not a silicon measurement.
4. **`offload_version` is not the entry size.** v5.19/v6.1 use `2` as a gate; v6.12+ uses `1` with a
   separate hardware `version` field. The V1 entry is 80 bytes in all three.
5. **The current Linux path is reactive.** `mtk_foe_entry_commit()` creates a software shadow;
   `__mtk_foe_entry_commit()` writes the table on the first-packet exception (or L2 subflow).
6. **OpenWrt #10572 is a software crash** in `nf_flow_offload_ipv6_hook`, not a PPE erratum and not a
   hardware success.
7. **EdgeOS 3.0.1 remains UNKNOWN.** The vendor-compatible 4.14.54 path rejects `AF_INET6`; the
   official download returned HTML, not firmware.
8. **No live observation exists.** S1, S5 and S6 remain UNKNOWN.

## 4. Candidate ranking

1. IPv6 5T route offload (C-101)
2. IPv6 3T protocol-only offload (C-102)
3. Proactive exact-match state (C-103)
4. Post-decapsulation IPv6 forwarding (C-104)
5. SADR exact-match policy cache (C-105)
6. IPv6 queue selection/QoS (C-106)
7. IPv6 accounting/observability (C-107)
8. IPv6 multicast L2 replication (C-108)
9. Extension-header parser exploitation (C-109)
10. EVPN/VXLAN outer underlay acceleration (C-110)

## 5. Outstanding questions

1. Does MT7621 silicon execute the V1 IPv6 5T/3T/6RD entries?
2. What is the actual EdgeOS 3.0.1 entry/table configuration and offload path?
3. Does the parser traverse any extension header, and which exceptions occur?
4. Can a proactive BIND entry be written safely before a packet?
5. Which invalidation/ownership model preserves SADR/firewall correctness?
6. Are IPv6 QoS, accounting or multicast-routing primitives usable on MT7621?

## 6. Next executable actions

Offline:

1. Attempt lawful acquisition of the exact EdgeOS 3.0.1 ER-X firmware/source; if unavailable, keep
   S5 UNKNOWN.
2. Extend the offline parser/exception model and R1 packet-class manifest.
3. Add independent fixtures for any newly pinned EdgeOS/vendor layout.

Live (only after the gate):

1. D2 recovery cleared by its owner; H7-P free; fresh baseline.
2. R1 IPv6 path discrimination with matched controls and an offload-enabled baseline.
3. R3 only on a recoverable/dedicated MT7621; never the shared production ER-X.

## 7. Checkpoint

- All Phase IV-A commits are SSH-signed.
- Full regression: 321 collected, 5 skipped, exit 0; Ruff/format clean; 36 artifacts validated;
  manuscript build successful.
- PR #2 and PR #3 remain open and unmerged; Phase IV-A PR is stacked on PR #3 and unmerged.
- No merge, tag, release, router contact, module load, register write or FOE write.
