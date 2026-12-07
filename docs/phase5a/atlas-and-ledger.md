# Register atlas and reclamation-ledger update

## Shipping-only register findings

The vendor HNAT base is `RALINK_PPE_BASE = 0x1e100c00` in the shipping source, so the
PPE block is at physical `0x1e100e00` (KSEG1 `0xbe100e00`). The shipping binary uses
the KSEG1 alias.

| Register | Physical | KSEG1 | Shipping use |
|---|---:|---:|---|
| `PPE_GLO_CFG` | `0x1e100e00` | `0xbe100e00` | PPE global enable/busy |
| `PPE_FLOW_SET` | `0x1e100e04` | `0xbe100e04` | IPv4/IPv6 flow-type bits |
| `PPE_FOE_CFG` | `0x1e100e1c` | `0xbe100e1c` | table size, 80-byte mode, hash mode, aging |
| `PPE_FOE_BASE` | `0x1e100e20` | `0xbe100e20` | FOE table DMA base |
| `PPE_BIND_LMT_0` | `0x1e100e2c` | `0xbe100e2c` | bind threshold |
| `PPE_BIND_LMT_1` | `0x1e100e30` | `0xbe100e30` | bind threshold |
| `PPE_KA` | `0x1e100e34` | `0xbe100e34` | keepalive interval |
| `PPE_UNB_AGE` | `0x1e100e38` | `0xbe100e38` | unbind aging |
| `PPE_BND_AGE_0` | `0x1e100e3c` | `0xbe100e3c` | bind aging |
| `PPE_BND_AGE_1` | `0x1e100e40` | `0xbe100e40` | bind aging |
| `PPE_HASH_SEED` | `0x1e100e44` | `0xbe100e44` | fixed seed `0x12345678` |
| `FE_GDMA1_FWD_CFG` | `0x1e100500` | `0xbe100500` | GMAC -> PPE forwarding (`0x4444`) |

### `PPE_FOE_CFG` (0x1e100e1c)

- bits 0–2: table size; shipping writes `4` (`FoeTblSize_16K`).
- bit 3: entry size; shipping writes `1` (80 bytes). `0` selects 64 bytes.
- bits 14–15: hash mode (`DFL_FOE_HASH_MODE`).
- bits 18–19: hash debug select (disabled in the inspected configuration).
- bit 6: pre-bind age enable (only if pre-bind is configured).
- bits 7–11: non-TCP/UDP, unbind, TCP, UDP and FIN aging enables.
- bits 4–5: FOE search-miss action (`FWD_CPU_BUILD_ENTRY = 3`).

### `PPE_FLOW_SET` (0x1e100e04)

Source-defined shipping bits:

| Bit | Name | Shipping state |
|---:|---|---|
| 8 | `BIT_IPV6_3T_ROUTE_EN` | enabled by `PpeSetFoeEbl(1)` |
| 9 | `BIT_IPV6_5T_ROUTE_EN` | enabled |
| 10 | `BIT_IPV6_6RD_EN` | enabled |
| 12 | `BIT_IPV4_NAT_EN` | enabled |
| 13 | `BIT_IPV4_NAPT_EN` | enabled |
| 14 | `BIT_IPV4_DSL_EN` | enabled |
| 17 | `BIT_IPV4_NAT_FRAG_EN` | source-defined; **not set** in observed `0x1a007700` |
| 18 | `BIT_IPV6_HASH_FLAB` | **defined but disabled**; committed atlas names bit 18 `IP4_HASH_FLOW_LABEL` for a different view |
| 19 | `BIT_IPV4_HASH_GREK` | source-defined; **not set** in observed `0x1a007700` |
| 20 | `BIT_IPV6_HASH_GREK` | source-defined; **not set** in observed `0x1a007700` |

The binary's enable value at `0xbe100e04` is `0x1a007700`; the low 16 bits `0x7700`
match bits 8, 9, 10, 12, 13 and 14. The high `0x1a000000` bits are also set by the
shipping build, but the vendor header contains alternate bit definitions for a
different register view; the exact field name for every high bit is therefore
`UNRESOLVED`. The functional conclusion is stable: IPv6 3T/5T/6RD are enabled, and
flow-label hashing is not.

### `FE_GDMA1_FWD_CFG` (0x1e100500)

`SetGdmaFwd` reads the register, masks with `0xffff8888`, and on enable ORs `0x4444`.
On disable it clears those bits. This is the GMAC -> PPE forwarding selector.

## Reclamation ledger update

The shipping evidence refines the existing ledger as follows.

### HR-001 / HR-002 — MT7530 ACL classifier and action table

- **New evidence:** `/sbin/switch` exposes `acl etype`, `acl dip`, `acl port`, `acl L4`
  commands; `fe_do_ioctl` (0x81334008) implements `RAETH_MII_READ/WRITE` and
  `RAETH_SW_IOCTL` with `mt7530_mdio_r32/w32`; the kernel polls VTCR 0x90 and prints
  `ACL table busy - timeout`; `CONFIG_NET_REALTEK_RTL8367_PLUGIN=y` in the shipping
  config and the string is present in vmlinux.
- **What this establishes:** the MT7530 ACL/VTCR access path is present and reachable
  from userspace on ER-X. The ACL hardware is not used by EdgeOS configuration; no
  EdgeOS template installs ACL rules.
- **What it does not establish:** MT7621 ACL capacity, comparator width, precedence,
  action combination, or IPv6-address matching. The utility exposes IPv4 DIP/SIP and
  EtherType/L4, not IPv6 address rules.
- **Risk:** unchanged R3. VTCR command/poll is not atomic; table reads are write-risk.
- **Status:** `shipping-observed` for the access path; `source-derived` for capacity and
  semantics.

### HR-003 / FOE resources

- **New evidence:** 16,384 entries x 80 bytes, `PPE_FOE_CFG` 80-byte mode,
  `PPE_FOE_BASE` 0x1e100e20, reservation list `{12,25,38,51,76,89,102}` per 128.
- **What this establishes:** the shipping software selects 16K/80B, not the historical
  4K/64B; the same seven boundary offsets are reserved; IPv4 and IPv6 use the same
  physical table and type field.
- **What it does not establish:** whether unused IPv4 capacity can be reassigned to
  IPv6, or whether the reserved entries are a silicon defect or a software workaround.
- **Status:** `shipping-observed` for geometry; `unresolved` for capacity reallocation.

### HR-012 — ACL counter groups

No new shipping evidence. The HNAT ACL policy code is not built under
`CONFIG_HNAT_V2`; the MT7530 counter path remains source-derived and unverified.

## Atlas and ledger artifacts

- New machine-readable supplement: `platforms/mediatek/mt7621/shipping-registers.yaml`.
- Existing atlas `platforms/mediatek/mt7621/registers.yaml` is not rewritten; the
  supplement records the shipping-only addresses and states without changing the
  historical entries.
- Existing ledger `research/hardware-reclamation/ledger.yaml` receives a
  `shipping_evidence` block; the original resource entries are preserved.
