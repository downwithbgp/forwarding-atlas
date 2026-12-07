# MT7621 FOE entry, lifecycle and lookup atlas

**Status:** Phase III source-derived atlas. No live evidence, no FOE write. The machine-readable
format registry is in the codec (`tools/foe_codec.py`, added with P3-T11); the register context is
[`registers.yaml`](registers.yaml).

## 1. What "FOE" means here

FOE is the **flow table and entry format** used by the PPE. It is not a separate execution block, a
parser, or a cache. The PPE reads the table over DMA; software allocates it, programs
`PPE_TB_BASE`, and inserts/invalidate entries. The hardware performs the lookup and, on a hit, the
configured transformation/dispatch.

The sources describe two related but different formats:

| Format ID | Provenance | Size | Local table config | Status |
|---|---|---:|---|---|
| `hnat-sdk-v1-64` | Vendor/OpenWrt 4.14.54 IPv4 HNAPT/HNAT | 64 B | 4K entries | SOURCE-DERIVED; MT7621 applicability not measured |
| `mtk-v1-80` | Upstream Linux V1 (MT7621/MT7623/MT7622) | 80 B union (IPv4 variant 64 B) | 16,384 driver constant | SOURCE-DERIVED; MT7621 data declaration |
| `mtk-v2-96` | Upstream V2 (MT7981/MT7986) | 96 B | generation-dependent | Not MT7621 evidence |
| `mtk-v3-128` | Upstream V3 (MT7988) | 128 B | generation-dependent | Not MT7621 evidence |

MT7622 uses `offload_version 2` but the V1 80-byte entry; MT7629 has no PPE init in the inspected
driver. Do not infer the entry size from the offload version.

The actual MT7621/EdgeOS entry size and table size are **UNKNOWN**. The local vendor code selects
64 B/4K; upstream declares V1 80 B/16K; the SDK lineage reports an 8K default. These are source
configurations, not silicon measurements.

## 2. Packet-type numbering

Packet-type values are **format-specific**. A decoder must take the format and must not infer it
from the type value alone.

| Value | Vendor/legacy (`hnat-sdk-v1-64`) | Upstream V1 (`mtk-v1-80`) |
|---:|---|---|
| 0 | IPv4 HNAPT | IPv4 HNAPT |
| 1 | IPv4 HNAT | IPv4 route |
| 2 | IPv6 1T route (debugfs name only) | Bridge (software-only entry; later removed) |
| 3 | IPv4 DS-Lite | IPv4 DS-Lite |
| 4 | IPv6 3T route | IPv6 3T route |
| 5 | IPv6 5T route | IPv6 5T route |
| 6 | (unassigned) | (unassigned) |
| 7 | IPv6 6RD | IPv6 6RD |

The vendor implementation in the local 4.14.54 tree only **writes** IPv4 HNAPT/HNAT. The IPv6 and
DS-Lite/6RD names appear in debugfs but the local `mtk_flow_offload` rejects `AF_INET6` and the local
`struct mtk_foe_entry` has no IPv6 layout. The upstream V1 implementation writes IPv4 and IPv6
variants; its MT7621 applicability is not measured.

## 3. Information block 1 (IB1)

### 3.1 Vendor bind/unbind layout

`struct mtk_foe_bind_info_blk` and `struct mtk_foe_unbind_info_blk` are 32-bit packed bitfields:

| Bits | Bind field | Unbind field | Meaning |
|---:|---|---|---|
| 14:0 | timestamp | — | Bind timestamp (15 bits) |
| 7:0 | — | timestamp | Unbind timestamp (8 bits) |
| 23:8 | — | pcnt | Packet count |
| 24 | — | preb | Prebind flag |
| 15 | ka | — | Keepalive |
| 18:16 | vlan_layer | — | VLAN layer count |
| 19 | psn | — | Egress PPPoE session |
| 20:21 | vpm (RALINK build) or vpm 20 + ps 21 | — | VLAN/remark mode or packet sampling |
| 22 | cah | — | Cacheable |
| 23 | rmt | — | Remove tunnel IP header (6RD/DS-Lite only) |
| 24 | ttl | — | TTL handling |
| 27:25 | pkt_type | pkt_type | Packet type |
| 29:28 | state | state | FOE state |
| 30 | udp | udp | UDP flow |
| 31 | sta | sta | Static entry |

The RALINK build uses a 2-bit `vpm` at bits 20–21 and has no packet-sample bit; the non-RALINK build
uses `vpm` at bit 20 and `ps` at bit 21. This is a compile-time layout difference, not a silicon
difference.

### 3.2 Upstream V1 layout

| Bits | Field | Meaning |
|---:|---|---|
| 14:0 | timestamp | Bind timestamp |
| 15 | keepalive | Keepalive |
| 18:16 | vlan_layer | VLAN layer count |
| 19 | pppoe | Egress PPPoE session |
| 20 | vlan_tag | VLAN tag |
| 21 | pkt_sample | Packet sampling |
| 22 | cache | Cacheable |
| 23 | tunnel_decap | Remove tunnel IP header |
| 24 | ttl | TTL handling |
| 27:25 | pkt_type | Packet type |
| 29:28 | state | FOE state |
| 30 | udp | UDP flow |
| 31 | static | Static entry |

The V1 bind positions match the vendor non-RALINK layout for timestamp, keepalive, VLAN layer, PPPoE,
packet type, state, UDP and static. Bits 19–23 are renamed: vendor `psn`/`vpm`/`ps`/`cah`/`rmt`
become upstream `pppoe`/`vlan_tag`/`pkt_sample`/`cache`/`tunnel_decap`. The field **names** differ;
the bit **positions** align except for the RALINK 2-bit `vpm` variant.

### 3.3 State values

| Value | State | Meaning |
|---:|---|---|
| 0 | INVALID | Not usable |
| 1 | UNBIND | Installed but not bound |
| 2 | BIND | Bound/usable |
| 3 | FIN | TCP FIN/teardown |

## 4. Information block 2 (IB2)

### 4.1 Vendor layout (`struct mtk_foe_info_blk2`)

| Bits | Field | Meaning |
|---:|---|---|
| 3:0 | qid | Queue ID in the QoS port |
| 4 | fqos | Force to PSE QoS port |
| 7:5 | dp | Destination: 0 PSE, 1 GSW, 2 GMAC, 4 PPE, 5 QDMA, 7 DROP |
| 8 | mcast | Multicast to CPU |
| 9 | pcpl | OSBN |
| 10 | mlen | 0 post / 1 pre packet length in meter |
| 11 | alen | 0 post / 1 pre packet length in accounting |
| 17:12 | port_mg | Port meter group |
| 23:18 | port_ag | Port accounting group |
| 31:24 | dscp | DSCP value |

### 4.2 Upstream V1 layout

| Bits | Field | Meaning |
|---:|---|---|
| 3:0 | qid | Queue ID |
| 4 | pse_qos | Force PSE QoS |
| 7:5 | dest_port | Destination port |
| 8 | multicast | Multicast |
| 10 | mib_cnt | MIB/accounting enable |
| 17:12 | port_mg | Port meter group |
| 18:17 | rx_idx | RX index |
| 23:18 | port_ag | Port accounting group |
| 31:24 | dscp | DSCP |

Bits 9–11 differ: vendor uses `pcpl`/`mlen`/`alen`; upstream uses bit 10 as `mib_cnt` and bits
18:17 as `rx_idx`. This is a format-level conflict; do not share a decoder without the format.

### 4.3 V2/V3

V2 moves QID/destination fields and adds WDMA/WED fields; V3 adds more WED/AMSDU fields. They are not
MT7621 evidence and are not implemented in the initial codec.

## 5. IPv4 HNAPT body (`hnat-sdk-v1-64`)

The vendor `struct mtk_foe_ipv4_hnapt` is 64 bytes:

| Offset | Size | Field | Notes |
|---:|---:|---|---|
| 0 | 4 | IB1 | Bind/unbind info block |
| 4 | 4 | sip | Original source IPv4, host-order integer |
| 8 | 4 | dip | Original destination IPv4 |
| 12 | 2 | dport | Original destination port |
| 14 | 2 | sport | Original source port |
| 16 | 4 | IB2 | Queue/destination/accounting/DSCP |
| 20 | 4 | new_sip | Translated source IPv4 |
| 24 | 4 | new_dip | Translated destination IPv4 |
| 28 | 2 | new_dport | Translated destination port |
| 30 | 2 | new_sport | Translated source port |
| 32 | 4 | resv1 | Reserved |
| 36 | 4 | resv2 | Reserved |
| 40 | 4 | resv3:26 + act_dp:6 | Reserved plus action destination |
| 44 | 2 | vlan1 | First VLAN |
| 46 | 2 | etype | Ethertype (network order in the struct) |
| 48 | 4 | dmac_hi | Destination MAC high 32 bits, byte-swapped |
| 52 | 2 | vlan2 | Second VLAN |
| 54 | 2 | dmac_lo | Destination MAC low 16 bits, byte-swapped |
| 56 | 4 | smac_hi | Source MAC high 32 bits, byte-swapped |
| 60 | 2 | pppoe_id | PPPoE session ID |
| 62 | 2 | smac_lo | Source MAC low 16 bits, byte-swapped |

The vendor `mtk_foe_set_mac` uses `swab32`/`swab16`; IP addresses/ports are stored as host-order
integers after `ntohl`/`ntohs`. The codec therefore treats IP/port fields as little-endian host
integers and MAC halves as raw byte-swapped chunks; it does not pretend the whole entry is uniformly
network order.

## 6. IPv6 and DS-Lite/6RD (upstream V1)

Phase IV-A expands this section in [`ipv6-foe.md`](ipv6-foe.md): exact byte maps, 3T/5T/6RD
semantics, parser bits, hash participation and the software-shadow versus hardware-write distinction.
The summary below remains the Phase III record.

Upstream V1 defines:

- `struct mtk_foe_ipv6`: 16-byte source and destination addresses, a 4-byte ports/protocol union,
  reserved words, UDF, IB2 and MAC info (80-byte union).
- `struct mtk_foe_ipv6_6rd`: IPv6 addresses, ports, tunnel source/destination IPv4, header checksum,
  DSCP, TTL, flags, per-flow 6RD ID, IB2 and MAC info.
- `struct mtk_foe_ipv4_dslite`: IPv4 tuple, IPv4 tunnel endpoints, flow label/priority, UDF, IB2 and
  MAC info.

The upstream hash uses source/destination IPv6 words and ports; it does not include a flow label in
the V1 hash. The vendor local code has none of these layouts; its debugfs names are not an
implementation.

## 7. Lifecycle

### 7.1 States and transitions

```
INVALID --software install--> UNBIND --bind--> BIND --TCP FIN/aging--> FIN
   ^                             |                |                     |
   |                             +----software----+-----invalidate------+
   |                                              |
   +------------------ software stop / flush -----+
```

- **INVALID**: entry not usable; software initialises the table to this state.
- **UNBIND**: entry installed but not bound. The vendor code writes `BIND` for both directions; the
  upstream `mtk_foe_entry_prepare` also starts at `BIND`. The `UNBIND` state is used by hardware/driver
  bookkeeping.
- **BIND**: usable; hardware may hit and update timestamp/keepalive.
- **FIN**: TCP teardown; aged separately.

### 7.2 Insertion ordering

Vendor `mtk_flow_offload`:

1. Reject non-TCP/UDP.
2. Build original and reply entries with a 15-bit timestamp from FE register `0x0010`.
3. Compute a hash for each direction.
4. If the primary slot is not `BIND`, check `hash+1`; if both are occupied, fail.
5. Mark the chosen slot `BIND`.
6. Write both entries with `memcpy`.

The local code does **not** add the flow to a software flow table; it relies on hardware aging and
the debugfs table. A failed second-direction allocation restores the first slot to `UNBIND`.

### 7.3 Aging, keepalive and static entries

- Timestamp field width differs: vendor bind 15 bits, vendor unbind 8 bits, upstream V1 15 bits.
- Keepalive: vendor `KA` register; upstream `KEEPALIVE` time fields and `TB_CFG.KEEPALIVE` mode.
- Aging: `UNBIND_AGE`, `BIND_AGE0/1`, `TB_CFG` age bits. The units are not established.
- Static: IB1 bit 31. Upstream sets it on the MT7621 boundary entries; the vendor code uses a `sta`
  field but does not show a complete static-entry policy.
- Cache: `cah`/`cache` bit and `CAH_CTRL`/`CACHE_CTL`; cache size and invalidation are unknown.

### 7.4 Route/neighbour dependency

The FOE entry stores a fixed L2 rewrite and a next-hop/destination selection. It does **not** encode
the full FIB or neighbour state. If a route, neighbour, VLAN or MAC changes, software must invalidate
the affected entries. The hardware has no known notification to software on a FIB/neighbour change.
This is the central safety problem for proactive or persistent entries.

## 8. Lookup semantics

### 8.1 Vendor hash and collision

`mtk_flow_hash_v4` in the local vendor code:

```
ports = ntohs(src_port) << 16 | ntohs(dst_port)
src = ntohl(dst_v4.s_addr)
dst = ntohl(src_v4.s_addr)
hash = (ports & src) | ((~ports) & dst)
hash = ports ^ src ^ dst ^ (((hash & 0xffffff) << 8) | ((hash & 0xff000000) >> 24))
hash = ((hash & 0xffff0000) >> 16) ^ (hash & 0xfffff)
hash &= 0x7ff
hash *= 2
```

For a 4K table, this yields 2048 candidate buckets of two adjacent slots; the code checks `hash` and
`hash+1`. That is a **source-derived hypothesis** about the local driver, not a measured MT7621 hash
or associativity.

### 8.2 Upstream hash

`mtk_ppe_hash_entry` combines the tuple words and applies `hash_offset`:

```
hash = (hv1 & hv2) | ((~hv1) & hv3)
hash = (hash >> 24) | ((hash & 0xffffff) << 8)
hash ^= hv1 ^ hv2 ^ hv3
hash ^= hash >> 16
hash <<= (ffs(hash_offset) - 1)
hash &= MTK_PPE_ENTRIES - 1
```

For `mt7621_data`, `hash_offset = 2` and `MTK_PPE_ENTRIES = 16384`. The upstream hash covers IPv4
and IPv6 tuples; it warns for DS-Lite/6RD and returns the mask. The relationship to the vendor hash is
not established.

### 8.3 What the table is

- An **exact-match flow cache** over the configured tuple, with a fixed set of packet types and
  actions.
- **Not** an arbitrary masked, prefix or ternary match table. No source shows wildcard or prefix
  matching in the FOE.
- Directional: the vendor inserts original and reply entries separately. A unidirectional entry is a
  hypothesis, not an established mode.
- VLAN and PPPoE are part of the entry/L2 rewrite, not a general encapsulation match.
- Multicast, fragments, option headers, TTL exceptions, MTU and TCP flags can force the CPU path.

### 8.4 MT7621 boundary reservation

Upstream `mtk_ppe_init_foe_table`, when `CONFIG_SOC_MT7621`, marks entries at indices
`12, 25, 38, 51, 76, 89, 102` in every 128-entry block as `STATIC`, "skip all entries that cross the
1024 byte boundary". The vendor 4.14.54 code does not show the same skip list. Whether this is a
silicon requirement or a driver workaround is unknown. The codec/atlas must model reserved slots and
must not treat every index as usable.

## 9. Unsupported or unknown combinations

- IPv6 3T/5T, DS-Lite and 6RD on the local vendor path: **not implemented**; names only.
- QoS queue selection on MT7621: **gated**; the field exists, the Kconfig does not enable it.
- Per-flow accounting on MT7621: **not enabled upstream**; the vendor UBNT path is separate.
- FOE cache size/invalidation: **unknown**.
- Arbitrary wildcard/prefix/ternary matching: **not supported by any inspected source**.
- Encapsulation offload for VXLAN/GRE/SRv6: **not established**.
- Extension-header parsing beyond the CPU-reason labels: **unknown**.
- Flow-label participation in the IPv6 hash: **not present in the inspected V1 hash**.
- Entry/table size: **conflicting sources**; do not assume.

## 10. Open questions

1. What is the actual MT7621/EdgeOS entry size and table capacity?
2. Is the vendor 2048-bucket/two-slot hypothesis correct? What is the real associativity?
3. Does MT7621 hardware implement IPv6 3T/5T/6RD, or is the upstream V1 support for another SoC?
4. Can a valid entry be installed before a packet arrives, and can it be unidirectional?
5. Which state transitions occur autonomously in hardware?
6. How does a route/neighbour/VLAN change invalidate or stale an entry?
7. What does the cache actually cache, and how is it flushed?
8. Which boundary entries are reserved on MT7621, and why?
9. Can queue selection coexist with IPv6 offload on MT7621?
10. Which FOE fields are reserved or ignored on MT7621?

These questions are carried into the primitive catalog and capability ledger; none is answered by the
atlas.
