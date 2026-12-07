# Phase V-A tasks

## Evidence and extraction

- [x] Verify archive SHA-256 and both member SHA-256 values.
- [x] Verify uImage header CRC and data CRC; record load/entry addresses.
- [x] Inspect SquashFS superblock and extract safely into scratch.
- [x] Record tool versions and analysis provenance.

## Kernel and control path

- [x] Decompress the LZMA payload and determine that it is a raw MIPS image.
- [x] Recover 20,609 kallsyms symbols and establish the address mapping.
- [x] Identify the shipping HNAT driver (`ra_nat`/`foe_fdb`/`hwnat_ioctl`).
- [x] Match `CONFIG_DTB_UBNT_ER`, `CONFIG_HNAT_V2`, `CONFIG_RA_HW_NAT_IPV6` and
  `CONFIG_PPE_MCAST` against the shipping GPL `.config`.
- [x] Map `system offload hwnat enable` to `/proc/mt7621/hw_nat`, the hook registration,
  `SetGdmaFwd(1)` and `PpeSetFoeEbl(1)`.

## IPv6 and FOE

- [x] Confirm native IPv6 parsing and 5T/3T/DSLite packet-type assignment.
- [x] Record the eligibility boundary (TCP/UDP, extension headers, fragments, multicast,
  VLAN/PPPoE).
- [x] Identify the absence of CPU IPv6 port/protocol writes and record the original
  zero-value hypothesis; V-A.1 withdraws it and replaces it with hardware-owned-key
  verification. The exact values are unobserved.
- [x] Recover 16,384 x 80-byte geometry, 0x140000 bytes and the 80-byte mode bit.
- [x] Recover the exact reservation list `{12,25,38,51,76,89,102}` and the missing-115
  disposition.

## Switch/ACL and differential

- [x] Reconstruct `mt7530_vtcr`, the MDIO access path and the ioctl handler.
- [x] Confirm `CONFIG_NET_REALTEK_RTL8367_PLUGIN=y` and the ACL-busy poll in the binary.
- [x] Confirm that HNAT `acl_policy.c`/`acl_ioctl.c` are excluded by `CONFIG_HNAT_V2`.
- [x] Compare shipping `ra_nat` with the older `kernel_e50` `mtk_offload.c` and upstream.

## Deliverables

- [x] Write evidence index, inventory, control path, IPv6 analysis, FOE layout,
  switch/ACL, differential, candidates, R0 manifest and prototype documents.
- [x] Implement the distinct shipping 80-byte codec and tests.
- [x] Run the project test/lint gates.
- [x] Run independent review and disposition blocking findings.
- [x] Commit signed, push the branch and open an unmerged public PR.
