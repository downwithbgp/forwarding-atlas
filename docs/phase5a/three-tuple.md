# IPv6 three-tuple capability reassessment

## Format

The 80-byte `IPV6_3T_ROUTE` entry carries:

- source IPv6 address (16 bytes),
- destination IPv6 address (16 bytes),
- an 8-bit protocol/next-header field (`prot`) plus reserved bits,
- action/L2/IB2 fields.

There are no transport ports. The hardware must therefore match on addresses and the
protocol/next-header value.

## Software classification

`PpeParseLayerInfo` assigns `IPV6_3T_ROUTE` to every native IPv6 packet whose direct
next header is not TCP, UDP or IPIP, and to the non-TCP/UDP/6RD paths. This is a
**software parser classification**, not proof that the hardware parser created a 3T
entry.

`PpeFillInL3Info` writes the IPv6 source/destination addresses and DSCP for 3T, but
does not write `ipv6_3t_route.prot`. `PpeFillInL4Info` has a "do nothing" branch for
3T. Under the hardware-owned model, `prot` is a hardware-created lookup key and the
CPU preserves it. If the hardware did not create a 3T entry, the CPU would not have a
valid key to bind.

## Hardware acceptance

The shipping CPU-reason table exposes the relevant boundaries:

| Reason | Meaning | Consequence |
|---|---|---|
| `HAS_OPTION_HEADER` | IPv4/IPv6 option or extension header | Hardware exception; no evidence of a 3T entry |
| `IPV6_5T_6RD_WITHOUT_TCP_UDP` | 5T/6RD parser could not find TCP/UDP ports | Hardware exception; 3T fallback not established |
| `NO_FLOW_IS_ASSIGNED` | no flow assigned | CPU path |
| `HIT_UNBIND` | hardware hit an unbound entry | entry exists; not yet rate-reached |
| `HIT_UNBIND_RATE_REACH` | unbound entry reached the bind rate | CPU binds the existing entry |
| `HIT_PRE_BIND` | pre-bind completion | CPU transitions to BIND (PREBIND unset in shipping) |

`PpeTxHandler` binds only on `HIT_UNBIND_RATE_REACH` (with a valid magic tag and
`FOE_ALG == 0`). If the hardware reports `HAS_OPTION_HEADER` or
`IPV6_5T_6RD_WITHOUT_TCP_UDP`, the normal bind path is not entered. Therefore:

- Extension headers are **not established** as a usable hardware 3T path. The
  `HAS_OPTION_HEADER` reason suggests the hardware parser stops or raises an
  exception; software's 3T classification is not enough.
- ICMPv6 and other non-TCP/UDP packets are **unresolved**. The hardware may create a
  3T entry for a packet with no extension header, or may raise
  `IPV6_5T_6RD_WITHOUT_TCP_UDP`. The 3T route-enable bit exists, so a 3T path is
  plausible, but it is not proven.
- Fragmented IPv6 (Fragment Header) is an extension header; the same
  `HAS_OPTION_HEADER` caveat applies. Do not claim fragment offload.
- ESP/AH and SRv6 routing headers are extension headers; no 3T offload claim.

## Is 3T useful?

If hardware accepts a non-TCP/UDP, no-extension-header packet, 3T can provide
address/protocol-based hardware forwarding without ports. That is useful for
ICMPv6 and selected protocol traffic, but it is not a substitute for 5T and does not
provide transport-independent forwarding for arbitrary encrypted traffic.

The software parser's `IPV6_3T_ROUTE` assignment is a necessary but not sufficient
condition. The decisive evidence is a hardware-created 3T entry whose raw source address,
destination address and `prot` exactly equal the controlled ingress tuple, observed at the
same entry generation before and after CPU binding, with independent hit evidence. A nonzero
`prot` alone is not enough.

## Smallest observation

On a recoverable lab ER-X, send ICMPv6, a Hop-by-Hop packet, a Fragment Header packet
and an ESP packet; capture the CPU reason and the FOE entry at `HIT_UNBIND` before
binding:

- if the reason is `HAS_OPTION_HEADER`, the hardware did not create a usable 3T entry;
- if the reason is `HIT_UNBIND_RATE_REACH` and the raw entry has
  `pkt_type=IPV6_3T_ROUTE` with source address, destination address and `prot` exactly equal
  to the controlled ingress tuple, and the same generation survives the CPU bind, the 3T
  entry exists; hit evidence is still required before claiming forwarding;
- if the reason is `IPV6_5T_6RD_WITHOUT_TCP_UDP` and no entry is created, the 3T
  fallback is absent.

A nonzero `prot` alone is not sufficient. The full acceptance and inconclusive rules are in
`physical-verification.md`.

No production-router test is authorized.
