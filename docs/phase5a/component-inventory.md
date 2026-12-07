# Shipping acceleration component inventory

## Platform and build

| Property | Value |
|---|---|
| Device | EdgeRouter X / ER-e50 |
| Firmware | EdgeOS 3.0.1, build 5862409 |
| Kernel | 4.14.54-UBNT, SMP, MIPS32r2, little-endian, o32 ABI |
| Root filesystem | SquashFS 4.0, xz, 35,232 inodes, 128 KiB blocks |
| Module tree | `/lib/modules/4.14.54-UBNT`, 469 `.ko` files |

## What actually implements offload

The shipping acceleration implementation is **built into the kernel**, not a loadable
module. The relevant objects are linked from `net/nat/hw_nat`:

- `ra_nat.o` — HNAT v2.50 core: parser, entry fill, hooks, proc interface, register
  programming.
- `foe_fdb.o` — FOE table helpers, bind/unbind, dump and multicast entries.
- `hwnat_ioctl.o` — ioctl surface for table entry operations.
- `mcast_tbl.o` — multicast table support (`CONFIG_PPE_MCAST=y`).

The kernel also contains the MT7621 Ethernet driver (`mtk_eth_soc`, `fe_*`), the
MT7530 switch driver (`mt7530_*`) and the netfilter flow-table modules.

## Kernel-side components

| Component | Identity / evidence | Responsibility |
|---|---|---|
| HNAT core | `PpeInitMod` 0x8149bb88; `PpeTxHandler` 0x8149b614; `PpeRxHandler` 0x8149a0ec | Flow parsing, FOE entry construction, bind state, hooks |
| FOE helpers | `FoeBindEntry` 0x8149ca14; `FoeTblClean` 0x8149cac4; `FoeDumpEntry` 0x8149c5b0 | Table lifecycle and diagnostics |
| Proc interface | `hwnat_proc_write` 0x8149babc; `hwnat_proc_open` 0x81499bc8 | Enable/disable and status |
| MT7621 Ethernet | `fe_start_xmit`, `fe_poll`, `fe_do_ioctl` | Frame DMA and hook invocation |
| MT7530 switch | `mt7530_vtcr` 0x81332a4c; `mt7530_w32/r32` | Indirect switch table/VTCR access |
| Netfilter flow table | `nf_flow_table`, `nf_flow_table_hw`, `nft_flow_offload` modules | Generic software flow offload, separate from the vendor HNAT |

`CONFIG_DTB_UBNT_ER=y` changes initialization: the HNAT hooks are not installed at
boot. `PpeInitMod` leaves `ra_sw_nat_hook_tx/rx` NULL and calls `SetGdmaFwd(0)`; the
operator must enable HNAT through `/proc/mt7621/hw_nat`.

## Shipped modules worth noting

The module tree contains 469 modules. Presence is not proof of use on ER-X; the
following are relevant to offload or classification:

- `nf_flow_table_hw.ko`, `nf_flow_table.ko`, `nft_flow_offload.ko` — generic
  netfilter flow offload.
- `ubnt_nf_app.ko`, `ubnt_platform.ko` — Ubiquiti platform/netfilter integration.
- `tdts.ko` — traffic-detection/classification component.
- `mpls_fwdr.ko` — MPLS forwarding helper.
- `wireguard.ko`, `crypto_k.ko`, `ipsec`-related modules — not the HNAT data path.

No vendor module was loaded or executed.

## Userspace components

| Component | Evidence | Role |
|---|---|---|
| `/sbin/switch` | ELF32 MIPS PIE, stripped; `acl_*`, `table_*`, `reg_*` symbols/strings | MT7530 switch/VLAN/ACL utility |
| `/sbin/switch_rtk` | ELF32 MIPS PIE, stripped; Realtek QoS/VLAN commands | Realtek switch utility for other platforms |
| `ubnt-hal` | `hasHwnat`, `hasAdk`, `hasIpsecOffload` strings | Platform capability gates |
| `ubnt-*` tools | `ubnt-ifctl`, `ubnt-util`, `ubnt-fw-counters`, etc. | EdgeOS platform services |
| Config templates | `opt/vyatta/share/vyatta-cfg/templates/system/offload/` | CLI nodes for HNAT and IPv6 offload |
| Proc interface | `/proc/mt7621/hw_nat` | HNAT enable/disable and status |

## Architecture conclusion

The ER-X offload path is:

```
EdgeOS CLI -> /proc/mt7621/hw_nat -> ra_nat hooks -> PpeParseLayerInfo
           -> PpeFillInL2/L3/L4Info -> PpeSetEntryBind -> PPE/FOE hardware
```

The IPv6 CLI subtree (`system offload ipv6 ...`) is **not** part of the ER-X path. Its
nodes require `hasAdk`, which is a Cavium/ADK capability, and they write
`/proc/cavium/...`. On the MT7621 ER-X, HNAT is enabled solely by the `hwnat` node,
which writes `/proc/mt7621/hw_nat`.
