# Source-pinned IPv6 offload implementation map

**Scope:** Campaign A. Linux v5.19 (`3d7cb6b0…`) and commit `817b2fdf…`.
**Status:** Source-derived. No live observation and no claim of MT7621 execution.
**Companion:** `platforms/mediatek/mt7621/ipv6-foe.md`.

## 1. Layers

| Layer | Responsibility | Evidence |
|---|---|---|
| nftables flowtable | Classify an established flow and request offload | Linux netfilter; source-derived |
| Linux flow-offload core | Build `flow_rule`, resolve route/neighbour/output device, manage rule lifetime | Linux netfilter; source-derived |
| MediaTek driver | Convert the rule into a V1 FOE entry, hash it, own the shadow entry | `mtk_ppe_offload.c`, `mtk_ppe.c` |
| PPE hardware | Exact-match lookup, L2 rewrite, TTL handling, egress | SOURCE-DERIVED candidate; S1 UNKNOWN |

The first three layers are software architecture. The fourth is the only silicon claim.

## 2. Call graph

### 2.1 Control-plane rule

An nftables flowtable rule reaches `nf_flow_offload_ipv6_hook()` in
`net/netfilter/nf_flow_table_ipv6.c`. The hook builds a `flow_offload_tuple` from the packet/flow
state and the flowtable's route/neighbour information. The offload core then produces a `flow_rule`
with:

- `FLOW_DISSECTOR_KEY_META` (ingress interface);
- `FLOW_DISSECTOR_KEY_CONTROL` (address type);
- `FLOW_DISSECTOR_KEY_BASIC` (L4 protocol);
- `FLOW_DISSECTOR_KEY_IPV6_ADDRS` (source/destination);
- `FLOW_DISSECTOR_KEY_PORTS` (source/destination);
- actions: mangle, redirect, checksum, VLAN push/pop, PPPoE push.

The flowtable and conntrack own rule creation, direction, timeout and teardown. The MediaTek driver
does not create the route or neighbour state.

### 2.2 Driver replace path

`mtk_flow_offload_replace()` (`mtk_ppe_offload.c:222` in v5.19):

1. rejects a duplicate cookie;
2. requires meta, control and basic keys;
3. maps `FLOW_DISSECTOR_KEY_IPV6_ADDRS` to `MTK_PPE_PKT_TYPE_IPV6_ROUTE_5T`;
4. requires `FLOW_DISSECTOR_KEY_PORTS` for non-bridge offload;
5. copies the IPv6 addresses via `mtk_flow_set_ipv6_addr()` (`:64`);
6. processes mangle/VLAN/PPPoE actions and resolves the output device;
7. calls `mtk_foe_entry_prepare()` (`mtk_ppe.c:159`);
8. calls `mtk_foe_entry_set_ipv6_tuple()` (`:265`);
9. calls `mtk_flow_set_output_device()` (`:189`) to set DSA/GMAC/WDMA destination and queue;
10. calls `mtk_foe_entry_commit()` (`:540`).

No 3T branch exists: the address-type switch selects 5T only.

### 2.3 Entry preparation

`mtk_foe_entry_prepare()`:

- zeroes the entry;
- writes IB1 `state = BIND`, packet type, UDP bit, cache, TTL;
- writes IB2 destination 0, port group `0x3f`, accounting group `0x1f`;
- writes L2 source/destination MACs and `etype = ETH_P_IPV6` for types ≥ 4;
- for 3T, writes the protocol padding `0xa5a5a500 | l4proto`.

`mtk_foe_entry_set_ipv6_tuple()` writes the four source and four destination words. For 5T it writes
`dest_port`/`src_port`; for 3T it leaves the protocol word; for 6RD it writes the tunnel endpoints.

### 2.4 Software commit

`mtk_foe_entry_commit()` (`mtk_ppe.c:540`):

- computes `mtk_ppe_hash_entry()` (`:91`);
- sets `entry->hash = 0xffff`;
- inserts the entry into `ppe->foe_flow[hash / 2]` under `ppe_lock`.

It does **not** write `ppe->foe_table`. This is a software shadow entry awaiting a packet exception.

### 2.5 Hardware write on first packet

When a packet is exceptioned with the relevant reason, `mtk_ppe_check_skb()` calls
`__mtk_ppe_check_skb()` (`:597`):

- if the hardware entry is already `BIND`, return;
- walk the shadow-entry hlist for the hash;
- match the packet's tuple against the shadow entry;
- call `__mtk_foe_entry_commit()` (`:503`) for the first match;
- write the timestamp, copy the body, `wmb()`, `dma_wmb()`, clear the PPE cache.

`mtk_foe_entry_commit_subflow()` is a second `__mtk_foe_entry_commit()` caller for L2 subflows.

### 2.6 Hardware lookup, exception and aging

After the write, the PPE can hit the entry. The driver observes exceptions through the RXD4 CPU
reason and FOE index. `mtk_foe_entry_clear()` (`:524`) invalidates the entry and clears the cache.
Idle-time checks use the IB1 timestamp and the age registers.

## 3. Software-architecture versus silicon

| Step | Layer | Why it matters |
|---|---|---|
| Flowtable classification | Software | Only flows the kernel considers eligible reach the driver |
| Conntrack/flowtable lifetime | Software | Hardware state inherits rule lifetime unless separately owned |
| Route/neighbour resolution | Software | The entry stores the resolved L2 rewrite, not the FIB |
| Firewall eligibility | Software | A stale entry can outlive a policy change |
| Tuple match/hash | Driver + silicon candidate | The driver computes the hash; hardware performs the lookup |
| L2 rewrite | Silicon candidate | FOE stores MAC/VLAN/PPPoE fields |
| TTL/hop-limit decrement | Silicon candidate | IB1 `ttl` bit; exact behavior unmeasured |
| Egress selection | Silicon candidate | IB2 destination/queue |
| Aging | Silicon candidate | Timestamp/keepalive/age registers |
| Exception reasons | Silicon + software | RXD4 reason is hardware; the driver decides what to do |

## 4. What Linux imposes

- **Flow direction:** the flowtable installs rules per direction; the driver does not synthesize a
  reply entry. A unidirectional entry is representable, but bidirectional forwarding requires both
  directions to be represented or the return path to miss to software.
- **First-packet binding:** the current design intentionally defers the hardware write to the first
  packet exception. This is not a silicon requirement; it is the driver architecture.
- **Neighbour validity:** the entry captures a resolved L2 rewrite. A neighbour change after install
  is not automatically reflected.
- **Firewall/policy:** the entry does not carry a rule/table identity. A policy change is not visible
  to the hardware.
- **MTU/fragments:** the flowtable/driver path is TCP/UDP-oriented; IPv6 fragments and extension
  headers need separate treatment.

## 5. What is not in the map

- No 3T caller; 3T is defined and encodable only.
- No IPv6 NAT/mangling; the upstream commit says it is unsupported.
- No flow-label or traffic-class match.
- No route/neighbour notification to the PPE.
- No proactive hardware-write API.
- No MT7621-specific IPv6 quirk, test or counter in the inspected source.

## 6. Open questions

1. Does the MT7621 parser accept the upstream `IP6_3T_ROUTE`/`IP6_5T_ROUTE`/`IP6_6RD` bits?
2. Does the MT7621 hardware perform the 5T lookup and L2 rewrite as the V1 entry suggests?
3. Which packet classes reach the 5T path, and which are exceptioned before the PPE?
4. Can a BIND entry be written before the first packet without violating cache/coherence/ownership?
5. What is the actual table/entry size and hash behavior on EdgeOS 3.0.1?
