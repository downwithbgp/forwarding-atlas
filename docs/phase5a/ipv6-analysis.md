# Native IPv6 acceleration analysis

## Verdict in one paragraph

The shipping kernel contains native IPv6 HNAT code. `PpeParseLayerInfo` recognizes
EtherType 0x86DD (and IPv6 over PPPoE), copies the 40-byte IPv6 header, and assigns
`IPV6_5T_ROUTE` to direct TCP/UDP, `IPV4_DSLITE` to IPIP, and `IPV6_3T_ROUTE` to all
other next headers. `PpeFillInL3Info` writes the 16-byte source/destination addresses
into the 80-byte FOE entry, and `PpeSetFoeEbl(1)` enables the IPv6 3T/5T/6RD flow bits.
However, the L4 population is incomplete: no shipping code writes
`ipv6_5t_route.sport`, `ipv6_5t_route.dport` or `ipv6_3t_route.prot`, so a 5T entry
The table is zero-initialized at allocation and on disable, so those fields are zero
unless another writer exists; no other writer was found. Code presence
therefore establishes an IPv6-capable parser and entry format, not functional 5T
hardware acceleration.

## Packet-type enum

From `foe_fdb.h` (shipping GPL source):

| Value | Type | Meaning |
|---:|---|---|
| 0 | `IPV4_HNAPT` | IPv4 NAPT |
| 1 | `IPV4_HNAT` | IPv4 NAT |
| 2 | `IPV6_1T_ROUTE` | IPv6 1-tuple route |
| 3 | `IPV4_DSLITE` | DS-Lite |
| 4 | `IPV6_3T_ROUTE` | IPv6 3-tuple route |
| 5 | `IPV6_5T_ROUTE` | IPv6 5-tuple route |
| 7 | `IPV6_6RD` | IPv6 6RD |

The 3-bit type field is at bit 25 of information block 1 of the 80-byte entry.

## Parsing path

`PpeParseLayerInfo` (source line 1151; binary 0x8149a374):

- Sets `eth_type = skb->vlan_proto` and handles VLAN/PPPoE gaps.
- For IPv4 (`ETH_P_IP` or PPPoE `PPP_IP`): TCP/UDP only, sets `IPV4_HNAPT`; IPv4
  fragments (`IP_MF|IP_OFFSET`) are rejected. GRE is rejected when
  `CONFIG_RA_HW_NAT_PPTP_L2TP` is off (it is off in the shipping config).
  - IPv4 protocol 41 (IPv6-in-IPv4) copies the inner IPv6 header, parses the TCP/UDP
    next header and sets `IPV6_6RD`.
- For IPv6 (`ETH_P_IPV6` or PPPoE `PPP_IPV6`):
  - direct TCP next header -> copy TCP source/dest, set `IPV6_5T_ROUTE`;
  - direct UDP next header -> copy UDP source/dest, set `IPV6_5T_ROUTE`;
  - next header IPIP (4) -> copy inner IPv4 header, set `IPV4_DSLITE`;
  - every other next header -> `IPV6_3T_ROUTE` (under `CONFIG_HNAT_V2`).
- The parser does not call `ipv6_find_hdr` or `ipv6_skip_exthdr`; extension headers
  are not walked before the next-header test.

`PpeFillInL3Info` (source line 1600; binary 0x8149ad30):

- For `IPV6_3T_ROUTE` and `IPV6_5T_ROUTE`, it writes eight IPv6 address words
  (`ntohl(ip6h.saddr.s6_addr32[i])` / `daddr`) into the `ipv6_3t_route` view.
- It also writes `iblk2.dscp` from the traffic class and the top nibble of the flow
  label.
- It does not write `ipv6_3t_route.prot`.

`PpeFillInL4Info` (source line 1714; binary 0x8149b010):

- Handles IPv4 `IPV4_HNAPT` and sets `new_sport`/`new_dport` from the TCP/UDP header.
- For `IPV6_1T_ROUTE`, `IPV6_3T_ROUTE` and `IPV6_5T_ROUTE`, the branches are
  explicitly "do nothing".
- No other function in `net/nat/hw_nat` writes `ipv6_5t_route.sport` or
  `ipv6_5t_route.dport`; the fields are only read by the dump/ioctl code.

This is a source-level gap, not a compiler artifact: the shipping binary's
`PpeFillInL4Info` also lacks an IPv6 port-write path.

## Eligibility matrix

| IPv6 packet form | Shipping decision | Earliest cause | Notes |
|---|---|---|---|
| TCP, no extension headers | `IPV6_5T_ROUTE` | userspace/kernel parser | ports parsed but not written into entry |
| UDP, no extension headers | `IPV6_5T_ROUTE` | userspace/kernel parser | ports parsed but not written into entry |
| ICMPv6 | `IPV6_3T_ROUTE` | parser | no L4 ports; `prot` not written |
| Hop-by-Hop / Destination Options | `IPV6_3T_ROUTE` | parser | extension header not walked |
| Routing Header | `IPV6_3T_ROUTE` | parser | no final destination extraction |
| Fragment Header | `IPV6_3T_ROUTE` | parser | no fragment-specific rejection |
| ESP / AH | `IPV6_3T_ROUTE` | parser | no port extraction |
| SRv6 (Routing type 4) | `IPV6_3T_ROUTE` | parser | no SID-aware handling |
| IPIP (next header 4) | `IPV4_DSLITE` | parser | inner IPv4 header copied |
| IPv6-in-IPv4 (protocol 41) | `IPV6_6RD` | parser | 6RD tunnel transformation |
| IPv6 over PPPoE | same as native | parser | PPP protocol 0x0021 |
| VLAN-tagged IPv6 | same as native | parser | up to 2/3 VLAN layers |
| IPv6 multicast | allowed on MT7621 | parser | `is_mcast=1`, multicast table path |
| IPv4 fragments | rejected | parser | `IP_MF|IP_OFFSET` check |
| IPv6 fragments | not rejected | parser | treated as 3T route |

Flow label: `BIT_IPV6_HASH_FLAB` (1<<18) is defined but commented out in
`PpeSetFoeEbl`; the shipping code enables `BIT_IPV6_HASH_GREK` instead. Traffic class
is used for `iblk2.dscp`; the flow label is not used for hashing.

## Reachability

- `PpeInitMod` creates `/proc/mt7621/hw_nat`; under `CONFIG_DTB_UBNT_ER` the hooks are
  initially NULL and `SetGdmaFwd(0)` is set.
- `hwnat_proc_write` installs `PpeTxHandler`/`PpeRxHandler` on `'1'`, calls
  `SetGdmaFwd(1)` and enables the PPE flow bits.
- `fe_start_xmit` calls `ra_sw_nat_hook_tx` for all frames; `fe_poll` calls
  `ra_sw_nat_hook_rx` for all received frames. There is no IP-family test at the hook.
- Therefore IPv6 frames reach `PpeParseLayerInfo` after HNAT is enabled. The
  IPv6-specific CLI subtree is not required; it is ADK-gated and writes Cavium proc
  files.

## Discrepancy resolution

The previously inspected vendor source `kernel_e50/drivers/net/ethernet/mediatek/mtk_offload.c`
rejects `AF_INET6` and uses a 64-byte/4K FOE layout. That is a different driver lineage.
The shipping binary matches the newer `net/nat/hw_nat` HNAT v2.50 implementation in the
v3.0.0-rc9 GPL tree, which has an 80-byte/16K layout and IPv6 packet types. The earlier
"vendor source rejects IPv6" observation was correct for `mtk_offload.c`, but it is not
the shipping implementation.

## Confidence and unresolved questions

- `SOURCE-CORRESPONDED` + `BINARY-OBSERVED`: parser, packet types, address writing,
  IPv6 flow bits.
- `UNRESOLVED`: whether the hardware accepts a 5T entry with zero ports; whether the
  missing L4 writes are an intentional hardware restriction or an incomplete software
  path; whether a 3T route with zero `prot` matches traffic as intended.
- `INFERRED`: enabling HNAT on ER-X also enables IPv6 flow bits, but no live test was
  performed.

## Native IPv6 implication

The strongest actionable opportunity is not "add IPv6 parsing" — it already exists.
It is to complete the IPv6 L4 population (`sport`, `dport`, `prot`) in the vendor
driver and verify on recoverable hardware that the PPE accepts and matches the 5T/3T
entries. That is candidate B in the capability ranking.
