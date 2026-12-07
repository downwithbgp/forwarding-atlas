# Phase V-A requirements — shipping firmware analysis

## Goal

Analyze the exact shipping EdgeOS 3.0.1 ER-e50 firmware offline and determine what it
reveals about the MT7621 acceleration subsystem, with native IPv6 forwarding as the
highest-priority question. No live router mutation is authorized.

## Immutable inputs

| Input | Expected identity |
|---|---|
| `ER-e50.v3.0.1.5862409.tar` | 73,891,840 bytes; SHA-256 `e3d3fe0697bc01d8d9347f3df2b38ce093c2db69f6fa8ea65170270d59a8fb3d` |
| `vmlinux.tmp` | SHA-256 `9de4a286cd4f1480252ccb5707d38e200ca05fb1b41ca2a3aa6053ddc3621975` |
| `squashfs.tmp` | SHA-256 `fcf78aa2340c292e14c9416fe6b4e0429c9cad9b1693f42e35a3e09b6c709944` |
| Build identity | `v3.0.1.5862409.250924.1407`; kernel `4.14.54-UBNT` |

## Required questions

1. Which shipping components actually implement hardware offload, and how is offload
   enabled from the EdgeOS configuration?
2. Does the shipping implementation contain native IPv6 acceleration, and is it
   reachable on the ER-X?
3. What differs between the shipping implementation, the pinned vendor source and
   upstream Linux?
4. What is the actual FOE table geometry and boundary-reservation scheme?
5. Which software checks determine IPv6 eligibility, and where is the earliest cause of
   rejection or downgrade?
6. Which hardware resources are unused/restricted, and which register/bit differences
   are shipping-only?
7. What is the strongest evidence-supported native IPv6 opportunity, what is the
   smallest next step, and what should be rejected?

## Acceptance criteria

- [x] Artifact and member hashes verified; extraction and analysis tools recorded.
- [x] Shipping component inventory with architecture, ABI and responsibility.
- [x] Kernel image format, address mapping and symbol recovery documented.
- [x] Offload control path mapped from configuration template to driver state.
- [x] Native IPv6 implementation analysis with reachability and the CPU L4 write absence
  recorded; the earlier zero-value inference is withdrawn and the exact hardware values
  remain unobserved.
- [x] FOE geometry, reservation list and missing-115 disposition recorded.
- [x] Shipping-versus-source discrepancy report with evidence labels.
- [x] Switch/ACL interface and locking behavior reconstructed.
- [x] Register-atlas and reclamation-ledger updates.
- [x] Ranked capability candidates (A–F) with falsification criteria.
- [x] Binary-derived R0 command manifest.
- [x] Offline IPv6 FOE codec or concrete experiment proposal.
- [x] Independent review disposition and publication/licensing audit.
- [x] Signed checkpoint commits; public PR opened but not merged.

## Constraints

- Offline extraction and static analysis only. Do not execute vendor binaries, load
  modules, write registers/FOE/ACL, or access hardware memory.
- Do not commit firmware archives, extracted vendor binaries, complete root filesystems
  or complete proprietary decompilations.
- Preserve previous findings, negative results and evidence identities. Do not modify
  the existing FOE codec's assumptions; add a distinct, versioned layout.
- Do not contact the production ER-X for questions the firmware can answer.
- Do not merge the resulting PR.
