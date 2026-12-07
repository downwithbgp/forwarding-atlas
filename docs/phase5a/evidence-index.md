# Phase V-A evidence index

## Immutable firmware artifact

| Property | Value |
|---|---|
| Artifact | `ER-e50.v3.0.1.5862409.tar` |
| Source | `https://dl.ui.com/firmwares/edgemax/3.0.1/ER-e50.v3.0.1.5862409.tar` |
| Size | 73,891,840 bytes |
| SHA-256 | `e3d3fe0697bc01d8d9347f3df2b38ce093c2db69f6fa8ea65170270d59a8fb3d` |
| Version | `v3.0.1.5862409.250924.1407` |
| Compatibility | `21001:10` |
| Storage | private, outside the public repository; not committed |

Member identities:

| Member | Identity |
|---|---|
| `vmlinux.tmp` | 2,139,459 bytes; SHA-256 `9de4a286cd4f1480252ccb5707d38e200ca05fb1b41ca2a3aa6053ddc3621975`; embedded MD5 `3993586438e35115889e442106c7c4a1` |
| `squashfs.tmp` | 71,745,536 bytes; SHA-256 `fcf78aa2340c292e14c9416fe6b4e0429c9cad9b1693f42e35a3e09b6c709944`; embedded MD5 `28f6e9d54af839d5cedc4d4739704e42` |
| `version.tmp` | `v3.0.1.5862409.250924.1407` |
| `compat` | `21001:10` |

The embedded `.md5` files contain bare digests rather than `md5sum`-formatted lines;
they were verified by parsing the digest value. Embedded hashes establish artifact
integrity, not manufacturer authenticity.

## Kernel image

Legacy U-Boot uImage header:

| Field | Value |
|---|---|
| Magic | `0x27051956` |
| Header CRC | `0xd7784bd8` (verified) |
| Data CRC | `0x68ddd0b6` (verified) |
| Data size | 2,139,395 bytes |
| Load address | `0x81001000` |
| Entry point | `0x814b5730` |
| OS / arch / type / compression | 5 (Linux) / 5 (MIPS) / 2 (kernel) / 3 (LZMA) |
| Build string | `Linux version 4.14.54-UBNT (ubnt@...) #1 SMP Wed Sep 24 14:13:28 UTC 2025` |
| Compiler | `gcc version 6.3.0 20170516 (Debian 6.3.0-18)` |

LZMA decompression produces 7,536,239 bytes with SHA-256
`d3e8d7ff2463d504041a21bed4e7b326533c3f513df9e6555bbc2507fd74a701`. The result is
a raw MIPS32r2 little-endian image, not an ELF. It begins with a 0x400-byte
header/trampoline region; at file offset 0x400, `_stext` is `j 0x814b5730`, and the
DTB header is at 0x408. The main code body begins at file offset 0x40000.

### Mapping proof

- `_stext` 0x81001400 / file 0x400: `j 0x814b5730` (`cc d5 52 08`), then `nop`.
- `kernel_entry` 0x814b5730 / file 0x4b4730: `mfc0 $t0, $12`; `lui $at,0x1000`;
  `ori $at,$at,0x1f`; the CP0 entry sequence.
- `PpeParseLayerInfo` 0x8149a374 / file 0x499374: `addiu $sp,$sp,-0x50` prologue.
- `mt7530_r32` 0x81332610 / file 0x332610: `addiu $sp,$sp,-0x20` prologue.
- `start_kernel` 0x815f277c / file 0x5f177c: `addiu $sp,$sp,-0x48` prologue.

The vendor link order places `kernel_entry` near the end of `.text`; the `_stext`
instruction is a jump to it. This is empirical, not an assumption about the generic
MIPS `head.S` layout.

## Address mapping and symbols

The verified mapping is:

```
virtual address = 0x81001000 + file offset
```

Anchors:

| Symbol | Virtual address | File offset |
|---|---:|---:|
| `_stext` | `0x81001400` | `0x400` |
| `kernel_entry` | `0x814b5730` | `0x4b4730` |
| `_etext` | `0x814bc074` | `0x4bb074` |
| `start_kernel` | `0x815f277c` | `0x5f177c` |
| `mt7530_r32` | `0x81332610` | `0x332610` |
| `PpeParseLayerInfo` | `0x8149a374` | `0x499374` |

Kallsyms recovery found 20,609 symbols. `kernel_entry` matches the uImage entry point
exactly, and the listed functions decode as coherent MIPS32r2 prologues under the
mapping, so the base is not a guess.

## Source correspondence

The shipping driver is `net/nat/hw_nat` in the local vendor GPL tree
(`kernel_e50_v3rc9`, GPL bundle `GPL.mtk.v3.0.0-rc.9.5753457.tar.bz2`). Its `.config`
matches the binary's gates: `CONFIG_DTB_UBNT_ER=y`, `CONFIG_RA_NAT_HW=y`,
`CONFIG_HNAT_V2=y`, `CONFIG_RA_HW_NAT_IPV6=y`, `CONFIG_PPE_MCAST=y`,
`CONFIG_RA_HW_NAT_PPTP_L2TP` off and `CONFIG_RA_HW_NAT_TBL_16K=y`.

| Binary symbol | Address | Source function | Confidence |
|---|---:|---|---|
| `PpeInitMod` | `0x8149bb88` | `PpeInitMod` | exact/strong |
| `PpeParseLayerInfo` | `0x8149a374` | `PpeParseLayerInfo` | exact/strong |
| `PpeFillInL2Info` | `0x8149abb4` | `PpeFillInL2Info` | exact/strong |
| `PpeFillInL3Info` | `0x8149ad30` | `PpeFillInL3Info` | exact/strong |
| `PpeFillInL4Info` | `0x8149b010` | `PpeFillInL4Info` | exact/strong |
| `PpeSetEntryBind` | `0x8149b5bc` | `PpeSetEntryBind` | exact/strong |
| `PpeTxHandler` | `0x8149b614` | `PpeTxHandler` | exact/strong |
| `PpeRxHandler` | `0x8149a0ec` | `PpeRxHandler` | exact/strong |
| `PpeSetFoeEbl` | `0x8149ba48` | `PpeSetFoeEbl` | exact/strong |
| `hwnat_proc_write` | `0x8149babc` | `hwnat_proc_write` | exact/strong |
| `mt7530_vtcr` | `0x81332a4c` | `mt7530_vtcr` | exact/strong |

The binary's `PpeInitMod` matches the `CONFIG_DTB_UBNT_ER` branch: it calls
`SetGdmaFwd(0)`, leaves the TX/RX hooks NULL and creates
`/proc/mt7621/hw_nat`. The reservation list `{12,25,38,51,76,89,102}` is present in
binary rodata at virtual address `0x814f3420`.

## Phase V-A.1 pinned architecture sources

| Source | Revision | Files / SHA-256 |
|---|---|---|
| Upstream Linux PPE rework | `c4f033d9e03e99fb024b2300d61e099aa7646bb7` | `mtk_ppe.c` `6077594e...`; `mtk_ppe.h` `6fd7a5ae...`; `mtk_ppe_offload.c` `1296682d...`; `mtk_eth_soc.c` `5477a109...` |
| Historical HNAT v2 | `andy-padavan/rt-n56u` `32a93db4026cc2cff585d7008373432d888fc1aa` | `ra_nat.c` `b19959f0...` |
| Shipping HNAT v2.50 | v3.0.0-rc9 GPL bundle, `net/nat/hw_nat` | `ra_nat.c` `1ff559cc...`; `foe_fdb.c` `035a1f05...`; `foe_fdb.h` `bcaca860...`; `frame_engine.h` `b2523b25...`; `hwnat_ioctl.c` `d3f30c42...`; `.config` `c2008b1d...` |

The upstream patch states that the hardware performs flow detection and entry
creation by itself and that software primarily supplies egress routing. The
implementation handles `MTK_PPE_CPU_REASON_HIT_UNBIND_RATE_REACHED` through
`mtk_ppe_check_skb`, matches a software flow entry against the hardware entry's
lookup-key prefix, and commits the action data to that same hardware entry. The
historical and shipping HNAT bind paths both omit CPU IPv6 transport-port/protocol
writes. This is the basis for the hardware-owned key model, not a physical DMA
observation.

## Tools and assumptions

| Tool | Version / use |
|---|---|
| `unsquashfs` | 4.6.1, SquashFS 4.0 xz extraction |
| GNU binutils | 2.42, ELF/header inspection |
| `vmlinux-to-elf` | 1.4.0, kallsyms extraction |
| Capstone | 5.0.7, MIPS32r2 disassembly |
| Python | 3.11+ for the offline codec and tests |

Architecture assumptions: MIPS32r2, little-endian, o32 ABI, Linux 4.14.54-UBNT.
The instruction analysis uses Capstone with `CS_MODE_MIPS32 + CS_MODE_LITTLE_ENDIAN`.

## Evidence labels and limitations

- `BINARY-OBSERVED`: the instruction, string or table is present at the recorded
  address.
- `SOURCE-CORRESPONDED`: the GPL source has the matching function/constant/control flow.
- `INFERRED`: a consistent interpretation that was not executed or physically verified.
- `UNRESOLVED`: competing explanations remain.

Code presence is not hardware proof. During Phase V-A, no vendor binary was executed, no
module was loaded, no register/FOE/ACL write was performed and no live router was contacted.
The later owner-authorized read-only R0 inspection is recorded in
`docs/phase5b/r0-record.md`; it does not change these Phase V-A evidence limits.
Hardware acceptance and physical semantics remain unverified.
