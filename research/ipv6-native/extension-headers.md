# IPv6 extension-header research matrix

**Scope:** Campaign D. Offline hypothesis and experiment design; no packet is sent.
**No claim:** parser recognition, traversal or port extraction is not established on MT7621.

## 1. Why this matters

The IPv6 header is fixed at 40 bytes, but extension headers can sit between it and the transport
header. A fixed-function parser that only reads the first next-header may:

- fail to find transport ports;
- exception the packet to the CPU;
- treat the first next-header as the protocol;
- reject the flow from hardware offload.

The inspected source has no IPv6 extension-header traversal code. The parser behavior is therefore a
hardware question, not a source-derived fact.

## 2. Matrix

Stages: **P** parser recognition, **T** traversal, **X** transport-port extraction, **L** lookup
eligibility, **F** ordinary transit, **E** endpoint processing, **M** header mutation, **C** CPU
exception.

| Packet class | P | T | X | L | F | E | M | C | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| IPv6, no extension header | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | baseline hypothesis |
| Hop-by-Hop Options (0) | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | `OPTION_HEADER` candidate | CPU reason 0x03 |
| Destination Options (60) | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | `OPTION_HEADER` candidate | CPU reason 0x03 |
| Routing Header / SRH (43) | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | `OPTION_HEADER`/tunnel candidate | no SRH-specific reason |
| Fragment Header (44) | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | no IPv6 fragment reason | only IPv4 fragment reasons |
| Authentication Header (51) | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | no AH-specific reason |
| ESP (50) | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | encrypted transport |
| Multiple extension headers | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | no traversal evidence |
| Unknown next-header | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | `OPTION_HEADER` candidate | reason vocabulary |

The only source anchors are the CPU reasons:

- `MTK_PPE_CPU_REASON_OPTION_HEADER = 0x03`;
- `MTK_PPE_CPU_REASON_TUNNEL_OPTION_HEADER = 0x17`;
- `MTK_PPE_CPU_REASON_IPV6_6RD_NO_TCP_UDP = 0x0b`;
- `MTK_PPE_CPU_REASON_TTL_EXCEEDED = 0x02`, `HIT_TTL_1 = 0x11`;
- `MTK_PPE_CPU_REASON_EXCEED_MTU = 0x1c`;
- `MTK_PPE_CPU_REASON_HIT_BIND_VLAN_VIOLATION = 0x12`;
- `MTK_PPE_CPU_REASON_TCP_FIN_SYN_RST = 0x0c`, `HIT_BIND_TCP_FIN = 0x10`;
- `MTK_PPE_CPU_REASON_MULTICAST_TO_CPU = 0x18`, `MULTICAST_TO_GMAC1_CPU = 0x19`;
- `MTK_PPE_CPU_REASON_PACKET_SAMPLING = 0x1b`, `HIT_PRE_BIND = 0x1a`, `INVALID = 0x1f`.

The names imply option-header exceptions, but they do not distinguish Hop-by-Hop, Destination
Options, Routing/SRH, AH or ESP. Do not map a reason name to a specific header without evidence.

## 3. Driver-side eligibility

Even if the parser could traverse an extension header, the Linux flow-offload path may not offer the
flow:

- `mtk_flow_offload_replace()` requires `FLOW_DISSECTOR_KEY_PORTS` for non-bridge offload;
- the flow dissector may or may not extract ports after extension headers;
- nftables flowtable eligibility may exclude the class;
- IPv6 fragments and ICMPv6/ND/RA have special handling;
- SRv6/SRH is an endpoint operation, not ordinary transit.

The driver therefore has two gates: what the kernel offers, and what the PPE parses.

## 4. Transit versus endpoint

- **Ordinary transit:** the router forwards an IPv6 packet whose destination is not local. Extension
  headers must be traversed or exceptioned.
- **Endpoint processing:** the router is the destination (SRv6 SID, firewall, ICMPv6, ND/RA). The
  local stack must process the header; the PPE is not the endpoint.
- **Header mutation:** SRv6 segment processing, hop-by-hop option processing and fragment handling
  are endpoint/mutation operations, not transit lookup.

Accelerating transit is not implementing endpoint behavior.

## 5. Bounded future experiment matrix

No packet is sent in Phase IV-A. A future authorized experiment should use explicitly defined,
bounded packet formats:

| Class | Packet | Expected hypothesis | Falsification |
|---|---|---|---|
| Baseline | IPv6/TCP, no EH | 5T candidate | no difference from software control |
| HBH | IPv6 + Hop-by-Hop + TCP | exception or software | hardware forwards identically |
| Dest Opt | IPv6 + Destination Options + TCP | exception or software | hardware forwards identically |
| SRH | IPv6 + Routing/SRH + inner IPv6/UDP | exception/software | hardware forwards the outer flow |
| Fragment | IPv6 Fragment + UDP | exception/software | hardware forwards fragments |
| AH/ESP | IPv6 + AH/ESP | exception/software | hardware forwards encrypted flow |
| Unknown | IPv6 next-header 253 + payload | exception/software | hardware forwards |
| Multiple | HBH + Dest Opt + TCP | exception/software | hardware traverses |

All packets must be well-formed and bounded. Malformed-packet exploration requires a separately
authorized isolation/recovery envelope.

## 6. What would change the assessment

- A source patch or register description showing extension-header traversal.
- A controlled R1 test with per-class captures and exception reasons.
- A parser readback/test showing which next-header values are accepted.
- Evidence that the driver never offers a class (then the PPE question is moot).

## 7. Verdict

The extension-header behavior is **UNKNOWN**. The CPU-reason vocabulary suggests option-header
exceptions, but it does not prove traversal or rejection for each header type. The driver's
ports-required 5T path is a second gate. Extension headers are a high-priority R1 research axis, not a
capability claim.
