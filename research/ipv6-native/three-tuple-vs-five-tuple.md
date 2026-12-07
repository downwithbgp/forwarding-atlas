# IPv6 three-tuple versus five-tuple capability analysis

**Scope:** Campaign B. Source-derived from Linux v5.19 and the V1 entry layout.
**No claim:** neither mode is established on MT7621 silicon.

## 1. What the two modes are

| Mode | Packet type | Match fields | Body |
|---|---:|---|---|
| 3-tuple | 4 | 128-bit source, 128-bit destination, next-header protocol | `protocol` byte at 36, `0xa5` padding 37–39 |
| 5-tuple | 5 | 128-bit source, 128-bit destination, source port, destination port | `dest_port` 36–37, `src_port` 38–39 |

Both are **exact-match** entries in the FOE flow cache. Neither is a prefix, wildcard or
longest-prefix match table.

## 2. Field participation

| Field | 3T | 5T | Evidence |
|---|---|---|---|
| IPv6 source (128 bit) | Yes | Yes | `mtk_foe_entry_set_ipv6_tuple`, hash |
| IPv6 destination (128 bit) | Yes | Yes | same |
| Next-header protocol | Yes, byte at 36 | Only IB1 `udp` bit | 3T union vs 5T union |
| Source port | No | Yes, 38–39 | struct order |
| Destination port | No | Yes, 36–37 | struct order |
| Flow label | No | No | no field in the route body |
| Traffic class/DSCP | No | No | no match field; IB2 DSCP is action-side |
| Hop limit | No | No | IB1 TTL bit is action-side |
| VLAN/MAC | No | No | L2 rewrite fields, not lookup key |
| Extension headers | Unknown | Unknown | parser behavior not established |

The 5T body has no full protocol byte. The IB1 `udp` bit is set for UDP and clear otherwise; the
hardware cannot distinguish TCP from another non-UDP protocol in the 5T body. The Linux flowtable
path is TCP/UDP-oriented.

## 3. Hash participation

The v5.19 V1 hash covers:

```
src_ip[3] ^ dest_ip[3] ^ ports
src_ip[2] ^ dest_ip[2] ^ dest_ip[0]
src_ip[1] ^ dest_ip[1] ^ src_ip[0]
```

- For 3T, `ports` contains the protocol byte; the protocol participates.
- For 5T, `ports` contains the two ports; the ports participate.
- All four address words participate.
- Flow label, traffic class, hop limit and L2 fields do not participate.

This is a hash input, not a guarantee that the hardware lookup compares every field. The lookup
semantics are a hardware hypothesis; the codec/atlas must not present the hash as a match proof.

## 4. Coexistence and precedence

Both packet types are defined and could coexist in the table. The inspected source does **not**
establish:

- whether hardware gives 3T or 5T precedence for the same packet;
- whether a 3T entry can match a packet that also has a 5T entry;
- whether the parser selects 3T or 5T from a configuration bit, the packet, or both;
- whether a 3T entry can match non-TCP/UDP classes without ports.

Do not infer a precedence relationship. A future experiment would need controlled overlapping
entries and packet captures.

## 5. Dynamic versus proactive

- The Linux flow-offload path installs **5T** entries dynamically from flowtable rules.
- No inspected upstream caller selects 3T.
- The vendor path builds original and reply entries for IPv4 only; it has no IPv6 layout.
- A 3T entry can be encoded offline; installing it proactively would require the same new write path
  as 5T and a parser that accepts protocol-only entries.

## 6. Potential applications (hypotheses, not claims)

| Application | Mode | Why it might help | Why it is unproven |
|---|---|---|---|
| IPv6 TCP/UDP transit | 5T | Exact flow cache | S1 silicon unknown; parser/hash unmeasured |
| Non-TCP/UDP protocol classes (e.g. ESP, GRE, ICMPv6) | 3T | Protocol-only match avoids ports | No upstream 3T caller; parser unknown; ICMPv6 has no ports |
| Selected encapsulation transit | 3T/5T | Outer IPv6 flow could be cached | Encapsulation headers may trigger extension-header exceptions |
| Proactive exact-match policy cache | 3T/5T | Preserve a policy decision per flow | No proactive write path; invalidation unresolved |

Do not equate 3T forwarding with longest-prefix or arbitrary wildcard matching. A 3T entry still
matches a full source and destination address; it only drops the transport ports.

## 7. What would discriminate

1. Offline: codec fixtures for 3T/5T, hash model, and a parser state model.
2. R1: matched IPv6 TCP/UDP flows (5T) versus protocol-only classes (3T hypothesis), with controls.
3. A driver-side experiment (not authorized) to select 3T for a protocol-only flow.
4. A parser test with extension headers before the transport header.

## 8. Verdict

- **5T:** implemented in upstream and OpenWrt; the strongest IPv6 routing candidate, but S1 silicon
  execution is unproven.
- **3T:** defined and encodable, but unwired in the inspected Linux path; a research lead, not a
  capability.
- **Flow label/traffic class:** not part of the V1 IPv6 route match or hash.
