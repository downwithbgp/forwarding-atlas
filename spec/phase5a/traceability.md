# Phase V-A traceability

| Requirement | Evidence | Deliverable | Status |
|---|---|---|---|
| Verify immutable firmware | archive/member SHA-256, uImage CRC, SquashFS superblock | `docs/phase5a/evidence-index.md` | complete |
| Inventory shipping components | kernel symbols, rootfs, modules, userspace | `docs/phase5a/component-inventory.md` | complete |
| Recover kernel target | LZMA decompression, raw MIPS, kallsyms, address mapping | `docs/phase5a/evidence-index.md` | complete |
| Map offload control path | config node, `/proc/mt7621/hw_nat`, hook registration, `PpeSetFoeEbl` | `docs/phase5a/control-path.md` | complete |
| Native IPv6 analysis | parser, packet types, L3 fill, absent CPU L4 writes, corrected hardware-owned-key interpretation, eligibility matrix | `docs/phase5a/ipv6-analysis.md` | complete |
| Actual FOE layout | 16K x 80B, `PPE_FOE_CFG`, reservation list, missing 115 | `docs/phase5a/foe-layout.md` | complete |
| Switch/ACL reconstruction | `mt7530_vtcr`, MII/ioctl path, `/sbin/switch`, locking | `docs/phase5a/switch-acl.md` | complete |
| Differential analysis | shipping `ra_nat`, older `mtk_offload`, upstream | `docs/phase5a/differential.md` | complete |
| Register atlas update | shipping-only registers and bits | `platforms/mediatek/mt7621/shipping-registers.yaml`, `docs/phase5a/atlas-and-ledger.md` | complete |
| Reclamation ledger update | ACL/FOE/geometry evidence | `research/hardware-reclamation/ledger.yaml`, `docs/phase5a/atlas-and-ledger.md` | complete |
| Ranked candidates | A–F with falsification | `docs/phase5a/candidates.md` | complete |
| R0 manifest | `/proc/mt7621/hw_nat` read; exclusions | `docs/phase5a/r0-manifest.md` | complete |
| Prototype | 80-byte IPv6 codec + tests | `tools/shipping_foe.py`, `tests/test_shipping_foe.py`, `docs/phase5a/prototype.md` | complete |
| Independent review | review disposition | `docs/phase5a/review.md` | complete |
| Publication/licensing audit | data and license boundaries | `docs/phase5a/publication-audit.md` | complete |
| Public PR, unmerged | branch/PR | https://github.com/downwithbgp/forwarding-atlas/pull/6 | opened |
