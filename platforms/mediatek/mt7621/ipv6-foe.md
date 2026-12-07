# MT7621 IPv6 FOE entry, parser and lifecycle atlas

**Status:** Phase IV-A source-derived atlas. Offline only: no register read, FOE write, hardware
access or live observation.
**Pins:** Linux v5.19 (`3d7cb6b0…`) and commit `817b2fdf…`; vendor `kernel_e50`
`3df72f15…`; OpenWrt 22.03/23.05 IPv6 patches.
**Companion:** `research/ipv6-native/evidence.md` and `research/ipv6-native/implementation-map.md`.

## 1. What is established

Upstream Linux v5.19+ defines three IPv6 V1 entry types:

| Value | Type | Purpose |
|---:|---|---|
| 4 | `MTK_PPE_PKT_TYPE_IPV6_ROUTE_3T` | IPv6 source/destination + next-header route |
| 5 | `MTK_PPE_PKT_TYPE_IPV6_ROUTE_5T` | IPv6 source/destination + transport ports route |
| 7 | `MTK_PPE_PKT_TYPE_IPV6_6RD` | IPv6 6RD transformation |

The flow-offload path selects **5T only** for `FLOW_DISSECTOR_KEY_IPV6_ADDRS`. The 3T type is
defined and encodable, but no caller in the inspected upstream tree selects it. No inspected source
implements IPv6 NAT/mangling; the upstream commit states that the PPE cannot mangle IPv6.

The vendor-compatible 4.14.54 tree names the same debugfs types but implements only IPv4 HNAPT/HNAT;
`mtk_flow_offload()` rejects `AF_INET6` at `mtk_offload.c:232` and its `mtk_ppe_start()` enables only
the IPv4 flow-configuration bits.

## 2. V1 IPv6 byte map

All offsets are entry-relative bytes in the 80-byte V1 union.

| Bytes | Field | Notes |
|---:|---|---|
| 0–3 | `ib1` | Information block 1 |
| 4–19 | `src_ip[4]` | Four host-order 32-bit words |
| 20–35 | `dest_ip[4]` | Four host-order 32-bit words |
| 36–39 | union | 3T protocol or 5T ports |
| 40–51 | `_rsv[3]` | Reserved; preserve |
| 52–55 | `udf` | Plain IPv6 body only; 6RD reuses |
| 56–59 | `ib2` | Queue/destination/accounting/DSCP |
| 60–79 | `l2` | 20-byte V1 `mtk_foe_mac_info` |

L2 tail: `vlan1` 60–61, `etype` 62–63, `dest_mac_hi` 64–67, `vlan2` 68–69, `dest_mac_lo` 70–71,
`src_mac_hi` 72–75, `pppoe_id` 76–77, `src_mac_lo` 78–79.

### 2.1 3-tuple body

The 32-bit union at 36 carries `0xa5a5a500 | protocol`:

- byte 36 = IPv6 next-header value;
- bytes 37–39 = `0xa5` padding;
- ports are **not** matched.

The 3-tuple therefore matches the full 128-bit source and destination plus the next-header protocol.
It is not a prefix, wildcard or longest-prefix match.

### 2.2 5-tuple body

The union at 36 is a `u16` pair:

- `dest_port` at 36–37, host order after `be16_to_cpu`;
- `src_port` at 38–39, host order after `be16_to_cpu`;
- no full protocol byte is present.

The IB1 `udp` bit (bit 30) is the only protocol distinction in the 5-tuple entry: it is set for UDP
and clear otherwise. The hardware therefore cannot distinguish TCP from other non-UDP protocols in
the 5T body; the Linux flow-offload path is TCP/UDP-oriented. This is a source-derived semantic, not
a measured packet-class result.

### 2.3 6RD body

| Bytes | Field |
|---:|---|
| 36–37 | `dest_port` |
| 38–39 | `src_port` |
| 40–43 | `tunnel_src_ip` |
| 44–47 | `tunnel_dest_ip` |
| 48–49 | `hdr_csum` |
| 50 | `dscp` |
| 51 | `ttl` |
| 52 | `flag` |
| 53 | `pad` |
| 54 | `per_flow_6rd_id` (one byte) |
| 55 | `pad2` |
| 56–59 | `ib2` |
| 60–79 | `l2` |

6RD is a transformation format, not plain IPv6 routing. It is out of the native-IPv6 objective
except as evidence about reusable parser/transformation primitives.

### 2.4 Endianness

`mtk_foe_entry_set_ipv6_tuple()` converts each 32-bit address word with `be32_to_cpu`; the codec must
model four host-order words, not a single 128-bit big-endian blob. Ports are `be16_to_cpu`. MAC halves
are stored as the big-endian field value returned by `get_unaligned_be32`/`be16`, inserted into the
little-endian field. The encoder must preserve the
reserved words and only change named bits.

## 3. IB1 and IB2 for IPv6

### 3.1 IB1

| Bits | Field | IPv6 relevance |
|---:|---|---|
| 14:0 | timestamp | Bind timestamp |
| 15 | keepalive | Liveness |
| 18:16 | vlan_layer | VLAN depth |
| 19 | pppoe | PPPoE egress |
| 20 | vlan_tag | VLAN tag mode |
| 21 | pkt_sample | Sampling |
| 22 | cache | Cacheable |
| 23 | tunnel_decap | Tunnel header removal |
| 24 | ttl | TTL/hop-limit handling |
| 27:25 | packet_type | 4/5/7 for IPv6 |
| 29:28 | state | INVALID/UNBIND/BIND/FIN |
| 30 | udp | UDP flow bit |
| 31 | static | Static/boundary entry |

`mtk_foe_entry_prepare()` sets `state = BIND`, the packet type, `udp` when `l4proto == UDP`, `cache`,
`ttl`, and `l2->etype = ETH_P_IPV6` for types ≥ 4.

### 3.2 IB2

| Bits | Field | IPv6 relevance |
|---:|---|---|
| 3:0 | qid | Queue ID |
| 4 | pse_qos | Force PSE QoS |
| 7:5 | dest_port | PSE/GMAC/DSA destination |
| 8 | multicast | Multicast flag |
| 10 | mib_cnt | MIB/accounting enable |
| 17:12 | port_mg | Port meter group |
| 18:17 | rx_idx | RX index |
| 23:18 | port_ag | Port accounting group |
| 31:24 | dscp | DSCP value |

The IPv6 body uses the same IB2 position at byte 56; it does **not** use the IPv4 body's IB2 at byte
16. A decoder that applies the IPv4 field table to an IPv6 body will read the wrong bytes.

## 4. Parser and flow-configuration registers

| Register | Field | Effect |
|---|---|---|
| `MTK_PPE_FLOW_CFG` (0x204) | `IP6_3T_ROUTE` bit 8 | Enable IPv6 3-tuple route parsing |
| | `IP6_5T_ROUTE` bit 9 | Enable IPv6 5-tuple route parsing |
| | `IP6_6RD` bit 10 | Enable IPv6 6RD |
| | `IP4_NAT`/`IP4_NAPT`/`IP4_DSLITE` bits 12–14 | IPv4 paths; not the objective |
| | `IP6_HASH_GRE_KEY` bit 20 | GRE-key hash input, not decapsulation |
| `MTK_PPE_IP_PROTO_CHK` | IPv4/IPv6 bits | Protocol-check selection |
| `MTK_PPE_TB_CFG` (0x21c) | `ENTRY_NUM` 2:0 | Table-size selector |
| | `ENTRY_80B` bit 3 | 1 = 80-byte entry, 0 = 64-byte |
| | `HASH_MODE` 15:14 | Hash mode |
| | `SCAN_MODE` 17:16 | Scan/age mode |
| | `INFO_SEL` bit 20 | V2+ information-block select |
| `MTK_PPE_TB_BASE` (0x220) | base | DMA table base |
| `MTK_PPE_HASH_SEED` (0x244) | seed | Hash seed |
| `MTK_PPE_CACHE_CTL` (0x320) | enable/clear | Flow cache |
| `MTK_PPE_GLO_CFG` (0x200) | `EN`, `TTL0_DROP`, `MCAST_TB_EN`, `BUSY` | Global enable/exception |

**Vendor versus upstream initialization.** The vendor `mtk_ppe_start()` writes only
`IPV4_NAT_FRAG_EN | IPV4_NAPT_EN | IPV4_NAT_EN | IPV4_GREK_EN` to `MTK_PPE_FLOW_CFG` (lines
409–412). Upstream v5.19 writes `IP4_TCP_FRAG | IP4_UDP_FRAG | IP6_3T_ROUTE | IP6_5T_ROUTE |
IP6_6RD | IP4_NAT | IP4_NAPT | IP4_DSLITE | IP4_NAT_FRAG` (lines 758–767). The upstream write is
generic for all V1 SoCs; it is not guarded by an MT7621-specific flag.

## 5. Hash and lookup

The v5.19 V1 hash for IPv6 3T/5T:

```
hv1 = src_ip[3] ^ dest_ip[3] ^ ports
hv2 = src_ip[2] ^ dest_ip[2] ^ dest_ip[0]
hv3 = src_ip[1] ^ dest_ip[1] ^ src_ip[0]
hash = (hv1 & hv2) | ((~hv1) & hv3)
hash = (hash >> 24) | ((hash & 0xffffff) << 8)
hash ^= hv1 ^ hv2 ^ hv3
hash ^= hash >> 16
hash <<= 1
hash &= 0x3fff
```

In v5.19 the `<<= 1` is the MT7621 `hash_offset = 2` hard-coded; later releases use
`ffs(hash_offset) - 1`.

- All four 32-bit words of both addresses participate.
- The 3T protocol byte participates through the `ports` word.
- The 5T ports participate through the `ports` word.
- No flow label, traffic class, hop limit, VLAN, MAC or egress field participates.
- The table is an **exact-match flow cache**, not a prefix/ternary/wildcard table.
- The driver uses a 16,384-entry constant (`MTK_PPE_ENTRIES_SHIFT = 4`). This is a driver constant,
  not an MT7621 capacity measurement.
- Upstream marks entries 12/25/38/51/76/89/102 in every 128-entry block `STATIC` when
  `CONFIG_SOC_MT7621`; the comment says they cross a 1024-byte boundary. The vendor source does not
  show the same skip list. Whether this is a silicon requirement or a driver workaround is unknown.

## 6. Lifecycle and ownership

### 6.1 Preparation

`mtk_foe_entry_prepare()`:

1. zeroes the entry;
2. writes IB1 state `BIND`, packet type, UDP bit, cache and TTL bits;
3. writes IB2 destination 0, port group `0x3f`, accounting group `0x1f`;
4. writes the L2 MACs and `etype = ETH_P_IPV6`;
5. for 3T, writes the protocol padding into the union.

`mtk_foe_entry_set_ipv6_tuple()` then writes the four source/destination words and, for 5T, the two
ports. For 6RD it writes the tunnel endpoints.

### 6.2 Software shadow versus hardware write

This is the critical distinction:

- `mtk_foe_entry_commit()` (v5.19 `mtk_ppe.c:540-555`) computes the hash, sets `entry->hash = 0xffff`
  and inserts the entry into `ppe->foe_flow`. It does **not** write the hardware table.
- `__mtk_foe_entry_commit()` (v5.19 `:503-522`) writes the timestamp, copies the entry body, executes
  `wmb()`/`dma_wmb()` and clears the PPE cache.
- The ordinary IPv6 path reaches the writer from `mtk_ppe_check_skb()` on a first-packet exception.
- `mtk_foe_entry_commit_subflow()` is a second writer for L2 subflows.

Consequences:

- The current Linux flow-offload path is **reactive**: a control-plane rule creates a software
  shadow entry, but the hardware entry is programmed only when a packet is exceptioned.
- Installing hardware state before the first packet requires a new, explicitly owned write path. The
  existing `mtk_foe_entry_commit()` alone is not enough.
- The path also inherits flowtable/conntrack lifetime. Proactive state must be created outside that
  lifetime, or it must be kept in sync with it.

### 6.3 States, aging and persistence

| State | Meaning |
|---|---|
| INVALID | Not usable |
| UNBIND | Installed but not bound |
| BIND | Usable |
| FIN | TCP teardown |

- The bind timestamp is 15 bits; the writer refreshes it.
- Aging uses `MTK_PPE_TB_CFG` age bits and the bind/unbind age registers.
- The `static` bit is used by upstream for MT7621 boundary entries; it is not a general persistent
  forwarding API.
- No inspected source implements a route/neighbour-change notification to the PPE. Software must
  invalidate affected entries.
- Upstream creates one entry per flow rule; the vendor path builds original and reply entries
  separately. A unidirectional entry is representable in the format; whether a single entry is
  sufficient for a useful unidirectional intent is a lifecycle/ownership question, not a field
  question.

## 7. Entry and table size reconciliation

| Source | Entry size | Table configuration | Meaning |
|---|---:|---|---|
| Vendor `kernel_e50` 4.14.54 | 64 B | 4K (`TBL_SZ_4K`) | IPv4 HNAPT/HNAT body only |
| Linux v5.19 | 80 B | `MTK_PPE_ENTRIES_SHIFT 4` = 16K | V1 union; `ENTRY_80B` set |
| Linux v6.1 | 80 B | 16K | `sizeof(struct mtk_foe_entry) - 16` = 80 because the struct grew to 96 with V2-only fields |
| Linux v6.12 | 80 B | 16K | `MTK_FOE_ENTRY_V1_SIZE` |
| Current master | 80 B | 16K | V1 size, `offload_version 1` |

The 64-byte vendor size is the IPv4 body; the 80-byte V1 size is the union that includes the IPv6
body and the full L2 tail. They are not competing measurements of the same silicon field. The
**actual MT7621/EdgeOS entry size and table capacity remain UNKNOWN**.

### 7.1 `offload_version` is not the entry size

Phase III's canonical map says MT7621 has `offload_version 1`. That is true for v6.12/current master,
where `.version = 1` and `.offload_version = 1` are separate fields. In v5.19 and v6.1,
`mt7621_data.offload_version = 2` and the field is used as a boolean gate for PPE/flow-offload
setup; v5.19 hard-codes `mtk_ppe_init(..., 2)` and never reads `ppe->version`. The V1 entry size is
80 bytes in all three releases. Do not use `offload_version` as an entry-format or silicon-version
proof.

## 8. MT7621 applicability

| Claim | Verdict | Evidence |
|---|---|---|
| S1 silicon | **UNKNOWN** | No datasheet, register test, firmware artifact or live observation. The driver enables the bits; that is not proof the parser implements them. |
| S2 upstream generic | **SOURCE-DERIVED, high** | V1 structs, tuple encoder, hash, flow-config bits and 5T selection in Linux 5.19+. |
| S3 upstream MT7621 | **SOURCE-DERIVED, medium** | `mt7621_data` uses V1/one PPE/80-byte entries; `mtk_ppe_start()` enables IPv6 bits; OpenWrt 22.03/23.05 carry the patch, 21.02 does not. |
| S4 historical EdgeOS | **UNVERIFIED-HISTORICAL, low** | OpenWrt #6999 reporter claim; closed as a duplicate of an unrelated IPv6 address bug. |
| S5 EdgeOS 3.0.1 | **UNKNOWN** | Vendor-compatible source rejects `AF_INET6`; no firmware artifact; correspondence unproven. |
| S6 owner device | **UNKNOWN** | No live contact; D2/H7-P gate. |

## 9. Unsupported or unknown combinations

- IPv6 NAT/mangling: explicitly unsupported by the upstream commit.
- 3T selection from the Linux flow-offload path: absent; 3T is defined and encodable only.
- Flow label/traffic class in match or hash: absent from the V1 IPv6 route entry.
- Extension-header traversal and port extraction: not established; see
  `research/ipv6-native/extension-headers.md`.
- IPv6 multicast routing: the IB2 multicast bit exists, but no IPv6 multicast-routing offload is
  established.
- Per-flow QoS on MT7621: the IB2 `qid`/`pse_qos` fields exist, but the inspected Kconfig gates QoS on
  MT7623; no IPv6-specific MT7621 evidence.
- Per-flow accounting on MT7621: upstream `.has_accounting` is not set for MT7621; the vendor
  `AC_BASE` path is UBOONT-specific and unresolved.
- Proactive/static persistent IPv6 state: the format can represent it; no current API writes it
  before a packet, and no route/neighbour invalidation mechanism is established.
- Actual table/entry size, hash seed, associativity and cache behavior: UNKNOWN.

## 10. Verification requirements

Offline:

1. Codec fixtures must pin the 3T/5T/6RD bodies, 5T port order at 36/38, IPv6 IB2 at 56 and L2 at 60.
2. A hash model must reproduce the v5.19 combiner and show that flow label/traffic class do not
   participate.
3. The register model must distinguish the vendor IPv4-only `FLOW_CFG` write from the upstream V1
   write.
4. The intent prototype must report `upstream-generic`/`upstream-mt7621` scope and never `silicon`.

Future physical (not authorized):

1. R1 IPv6 path discrimination with matched TCP/UDP flows and controls.
2. R3 proactive-entry test on a recoverable platform only, with route/neighbour invalidation,
   firewall preservation and independent execution evidence.
3. Parser tests for extension headers, fragments, hop-limit and MTU exceptions.

## 11. Source pins

- Linux commit `817b2fdf166766b462a034a8cc87d0b53c0054ec`; tag v5.19 `3d7cb6b0…`.
- v5.19 `drivers/net/ethernet/mediatek/mtk_ppe.c`: hash `mtk_ppe_hash_entry`, tuple
  `mtk_foe_entry_set_ipv6_tuple`, writer `__mtk_foe_entry_commit`, shadow `mtk_foe_entry_commit`,
  start `mtk_ppe_start`.
- v5.19 `mtk_ppe.h`: packet types 4/5/7, `struct mtk_foe_ipv6`, `struct mtk_foe_ipv6_6rd`.
- v5.19 `mtk_ppe_offload.c`: `FLOW_DISSECTOR_KEY_IPV6_ADDRS → IPV6_ROUTE_5T`.
- v5.19 `mtk_eth_soc.c`: `mt7621_data`, `mtk_ppe_init` call.
- Vendor `kernel_e50` `mtk_offload.c:232` and `mtk_ppe_start` IPv4-only `FLOW_CFG` write.
- OpenWrt `e3166643…`; 22.03 patch `701-05-…`; 23.05 patch `702-v5.19-05-…`.
