# Actual FOE layout

## Geometry

| Property | Value | Evidence |
|---|---:|---|
| Table entries | 16,384 | `CONFIG_RA_HW_NAT_TBL_16K=y`; `FOE_4TB_SIZ` |
| Entry size | 80 bytes | `CONFIG_HNAT_V2`; `sizeof(struct FoeEntry)` |
| Table bytes | 1,310,720 (0x140000) | binary DMA allocation and clear size |
| Allocation | one coherent table, with retry loop | `FoeAllocTbl`; binary `dma_alloc_from_dev_coherent` |
| Table base register | `PPE_FOE_BASE` = `0x1e100e20` | `RALINK_PPE_BASE + 0x220`; binary `sw ... 0xe20` |
| Entry-size mode | `PPE_FOE_CFG` bit 3 = 1 (80 bytes) | `PpeSetFoeHashMode` |
| Table-size field | `PPE_FOE_CFG` bits 0–2 = 4 (16K) | `FoeTblSize_16K` |
| Hash seed | `PPE_HASH_SEED` = `0x1e100e44`, value `0x12345678` | `HASH_SEED`; binary `sw 0x12345678, 0xe44` |
| Hash mode | `DFL_FOE_HASH_MODE` at `PPE_FOE_CFG` bits 14–15 | `PpeSetFoeHashMode` |

The legacy `FOE_ENTRY_SIZ 128` constant in `foe_fdb.h` is not the allocation stride;
the allocation uses `sizeof(struct FoeEntry)`, which is 80 under `CONFIG_HNAT_V2`. The
binary's TX path multiplies the 14-bit hash index by 0x50 (80), and its table clear
uses 0x140000, confirming 80 bytes.

## Boundary reservation

`FoeAllocTbl` defines a seven-element boundary-offset array with the values 12, 25,
38, 51, 76, 89 and 102, described in the source as entries that are bad every 128
entries. The values are recorded as facts; the GPL source is attributed to the vendor
`net/nat/hw_nat` tree and is not reproduced as code.

For each 128-entry block it marks those seven entries `udib1.sta = 1` (static). The
binary contains the same seven words at virtual address `0x814f3420`; the
`PpeInitMod` reservation loop uses a 0x80 block stride and a 0x50 entry stride.

There is **no 115-specific handling** in the shipping source or binary. The list is
identical to the upstream-list evidence already recorded. Shipping evidence therefore
does not explain the missing index 115; the existing maintainer inquiry remains
unchanged and no hardware defect is asserted.

## Entry layout (80 bytes, `CONFIG_HNAT_V2`)

| Offset | Size | Field |
|---:|---:|---|
| 0x00 | 4 | information block 1 (`bfib1` or `udib1`) |
| 0x04 | 16 | IPv6 source address (four host-order words) |
| 0x14 | 16 | IPv6 destination address (four host-order words) |
| 0x24 | 4 | 3T: `prot:8` + reserved; 5T: `dport` (2) + `sport` (2) |
| 0x28 | 4 | reserved |
| 0x2c | 4 | reserved |
| 0x30 | 4 | reserved |
| 0x34 | 4 | `resv4:26` + `act_dp:6` |
| 0x38 | 4 | information block 2 |
| 0x3c | 2 | VLAN1 |
| 0x3e | 2 | EtherType |
| 0x40 | 4 | DMAC[47:16] |
| 0x44 | 2 | VLAN2 |
| 0x46 | 2 | DMAC[15:0] |
| 0x48 | 4 | SMAC[47:16] |
| 0x4c | 2 | PPPoE session ID |
| 0x4e | 2 | SMAC[15:0] |

Information block 1 (`bfib1`) bit layout: `time_stamp:15` [0:14], `ka:1` [15],
`vlan_layer:3` [16:18], `psn:1` [19], `vpm:2` [20:21] (MT7621), `cah:1` [22],
`rmt:1` [23], `ttl:1` [24], `pkt_type:3` [25:27], `state:2` [28:29], `udp:1` [30],
`sta:1` [31]. The unbind view uses `time_stamp:8`, `pcnt:16`, `preb:1`,
`pkt_type:3`, `state:2`, `udp:1`, `sta:1`.

Information block 2 on MT7621: `qid:4` [0:3], `fqos:1` [4], `dp:3` [5:7],
`mcast:1` [8], `pcpl:1` [9], `mlen:1` [10], `alen:1` [11], `port_mg:6` [12:17],
`port_ag:6` [18:23], `dscp:8` [24:31].

## Address-word convention

The source assigns `ntohl(ip6h.saddr.s6_addr32[i])` to a `uint32_t` entry field. On a
little-endian MIPS host this stores the network-order 32-bit word as a little-endian
integer. The codec reproduces that bit pattern exactly. Whether the PPE interprets
those words as IPv6 addresses is a hardware question; the source convention alone is
not physical proof.

## Relationship to existing codecs

The existing `tools/foe_codec.py` describes the historical 64-byte vendor layout,
upstream `mtk-v1-80`, and upstream IPv6 3T/5T/6RD bodies. This analysis adds
`tools/shipping_foe.py` as a distinct, versioned 80-byte shipping layout. It does not
change the existing codec's assumptions or reinterpret the historical findings.
