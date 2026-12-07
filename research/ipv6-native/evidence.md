# Reconciled native IPv6 evidence report

**Status:** Phase IV-A offline report. No live observation, binary-derived claim or firmware artifact.
**Sources:** pinned in `research/silicon-discovery/source-corpus.yaml` and in §7 below.
**Claim scopes:** S1 silicon, S2 upstream-generic, S3 upstream-mt7621, S4 historical EdgeOS,
S5 EdgeOS 3.0.1, S6 owner device.

## 1. Summary

The evidence supports a clear but limited conclusion:

- **Upstream Linux** has a real IPv6 routing-offload implementation: V1 3T/5T/6RD entry formats, an
  IPv6 tuple encoder, an IPv6 hash, and a flow-offload path that selects IPv6 5T routing. It does not
  support IPv6 NAT because the PPE cannot mangle IPv6. This is **S2**.
- **MT7621-specific upstream data** selects the V1 format and one PPE; `mtk_ppe_start()` enables the
  IPv6 3T/5T/6RD flow bits for V1. OpenWrt 22.03 and 23.05 carry the IPv6 routing patch; 21.02 does
  not. This is **S3**, not a hardware measurement.
- **MT7621 silicon** IPv6 capability remains **S1 UNKNOWN**. No datasheet, register test, firmware
  artifact or live observation establishes that the parser, table or transformation block implements
  these entries.
- **Historical EdgeOS** evidence is a single unverified reporter claim (OpenWrt #6999), closed as a
  duplicate of an unrelated IPv6 address-assignment bug. It is **S4 UNVERIFIED**, not confirmation.
- **EdgeOS 3.0.1** remains **S5 UNKNOWN**. The locally inspected vendor-compatible source rejects
  `AF_INET6` and implements only IPv4 flow types; its correspondence to the shipping firmware is not
  established. No firmware artifact was obtained.
- **Owner device** remains **S6 UNKNOWN**. No live contact was made.

The OpenWrt #10572 panic is a software crash in `nf_flow_offload_ipv6_hook` (`nf_flow_table`), not a
PPE fault or a demonstrated hardware erratum. It is not evidence that IPv6 offload works, and not
evidence that the silicon is broken.

## 2. Six-claim assessment

| Claim | Verdict | Evidence for | Evidence against / limits |
|---|---|---|---|
| S1 MT7621 silicon | **UNKNOWN** | V1 declarations and the OpenWrt patch are consistent with a V1 IPv6 parser; the historical report claims ER-X vendor IPv6 offload works. | No register test, datasheet, firmware binary or live observation. The vendor source is IPv4-only. A shared V1 declaration does not prove MT7621 silicon. |
| S2 Upstream generic | **SOURCE-DERIVED, high confidence** | Linux 5.19+ defines V1 IPv6 3T/5T/6RD, `mtk_foe_entry_set_ipv6_tuple`, IPv6 hash inputs and the `FLOW_DISSECTOR_KEY_IPV6_ADDRS → IPV6_ROUTE_5T` path. | The implementation is routing-only; IPv6 NAT/mangling is unsupported. Definitions do not prove any SoC's silicon. |
| S3 Upstream MT7621 | **SOURCE-DERIVED, medium confidence** | `mt7621_data` selects the V1 80-byte entry path and one PPE (`offload_version` is 2 in v5.19/v6.1 and 1 in v6.12+; it is not the entry size); `hash_offset 2`; `mtk_ppe_start()` sets `IP6_3T_ROUTE`, `IP6_5T_ROUTE`, `IP6_6RD`; OpenWrt 22.03/23.05 carry the patch. | No MT7621-specific test or quirk gate is present; the driver enables the bits for all V1 SoCs. OpenWrt 21.02 lacks the patch. Implementation selection is not execution. |
| S4 Historical EdgeOS | **UNVERIFIED-HISTORICAL, low confidence** | OpenWrt #6999 reporter states ER-X with vendor OS forwards IPv6 with offload; another MT7621 device fails under OpenWrt. | Issue closed as duplicate of FS#1763 (IPv6 address assignment), not as confirmed offload. No firmware version, configuration, logs or replication. |
| S5 EdgeOS 3.0.1 | **UNKNOWN** | The vendor-compatible 4.14.54 source contains the legacy PPE path, but rejects `AF_INET6`. | No EdgeOS 3.0.1 firmware/binary; source correspondence unproven. The vendor path is IPv4-only, 64-byte/4K, and enables only IPv4 flow bits. |
| S6 Owner device | **UNKNOWN** | None. | No live contact; D2/H7-P gate. |

## 3. Source-by-source analysis

### 3.1 OpenWrt issue #6999 (2018-10-29 — 2019-03-01)

The reporter (`jordipalet`) states:

- OpenWrt 18.06.1 on a ZBT-WG3526 (MT7621 ver:1 eco:3) hardware-offloads IPv4 but not IPv6.
- "Tested with other MT7621 devices, such as Ubiquiti ER-X, with their own OS and it works, so
  clearly the SoC is allowing it, but OpenWRT is failing to properly enable it."
- The same failure is claimed for CLAT/464XLAT and lw4o6.

A second commenter (`tridays`) reports the same problem on a Phicomm K2P (MT7621, OpenWrt 18.06.1).
The issue was closed on 2019-03-01 as a duplicate of FS#1763, "18.06 doesn't obtain IPv6 address on
mt76". That closure is about IPv6 address assignment, not about hardware offload.

**Assessment:** S4 only. The ER-X claim is unverified and has no version, configuration, counters or
capture. The issue cannot carry the claim that EdgeOS 3.0.1 offloads IPv6.

### 3.2 OpenWrt February 2022 commit `e3166643`

Commit `e3166643fbc9f3cf67948c660a76b5cc60bf0ef8` (committed 2022-02-19; authored 2021-12-30) adds:

`target/linux/generic/pending-5.10/701-net-ethernet-mtk_eth_soc-add-ipv6-flow-offloading-support.patch`

The patch:

- adds `struct in6_addr` source/destination addresses to `struct mtk_flow_data`;
- adds `mtk_flow_set_ipv6_addr()` calling `mtk_foe_entry_set_ipv6_tuple()`;
- maps `FLOW_DISSECTOR_KEY_IPV6_ADDRS` to `MTK_PPE_PKT_TYPE_IPV6_ROUTE_5T`;
- copies the IPv6 addresses and sets the tuple.

The commit message is explicit:

> Add the missing IPv6 flow offloading support for routing only. Hardware flow offloading is done by
> the packet processing engine (PPE) of the Ethernet MAC and as it doesn't support mangling of IPv6
> packets, IPv6 NAT cannot be supported.

The 22.03 branch carries the 5.10 patch as
`target/linux/generic/pending-5.10/701-05-net-ethernet-mtk_eth_soc-add-ipv6-flow-offload-suppo.patch`
(79 lines, SHA-256 `1df88ae7…`). The 23.05 branch carries a 5.15 backport as
`target/linux/generic/backport-5.15/702-v5.19-05-net-ethernet-mtk_eth_soc-add-ipv6-flow-offload-suppo.patch`
(79 lines, SHA-256 `7f6732e7…`). The 21.02 generic pending tree does not contain the IPv6 offload
patch.

**Assessment:** S3 implementation presence in 22.03/23.05. It is not a hardware measurement and not
an EdgeOS claim.

### 3.3 linux-mediatek April 2022 series

Message `2022-April/038380.html` is `[PATCH v2 09/14] net: ethernet: mtk_eth_soc: add ipv6 flow
offload support`, dated 2022-04-05, from David Bentham, signed off by Felix Fietkau. The 28-line
change is the upstream form of the OpenWrt patch:

- `struct mtk_flow_data` gains `v6.src_addr`/`v6.dst_addr`;
- `mtk_flow_set_ipv6_addr()` calls `mtk_foe_entry_set_ipv6_tuple()`;
- `FLOW_DISSECTOR_KEY_IPV6_ADDRS` selects `MTK_PPE_PKT_TYPE_IPV6_ROUTE_5T`;
- the replace path copies IPv6 addresses and sets the tuple.

The commit message repeats the routing-only/no-IPv6-NAT statement.

**Assessment:** S2 source definition and the upstream review trail. The series is not a test report on
MT7621.

### 3.4 Upstream Linux `817b2fdf` and v5.19

Commit `817b2fdf166766b462a034a8cc87d0b53c0054ec` (2022-04-05, David Bentham; signed-off by Felix
Fietkau and David S. Miller) is the merged 28-line change. It is present in v5.19 and absent from
v5.18 (the same `mtk_ppe_offload.c` has zero `FLOW_DISSECTOR_KEY_IPV6_ADDRS` occurrences in v5.18).

The v5.19 V1 implementation:

- `enum` values: `MTK_PPE_PKT_TYPE_IPV6_ROUTE_3T = 4`, `IPV6_ROUTE_5T = 5`, `IPV6_6RD = 7`.
- `struct mtk_foe_ipv6`: four 32-bit source words, four destination words, a union (3T protocol /
  5T ports), three reserved words, UDF, IB2, MAC info; 80-byte union.
- `struct mtk_foe_ipv6_6rd`: IPv6 addresses/ports, IPv4 tunnel endpoints, header checksum, DSCP, TTL,
  flags and per-flow 6RD ID.
- `mtk_foe_entry_set_ipv6_tuple()`: for 5T, sets `src_port`/`dest_port`; for 3T, uses the protocol
  padding; then converts four address words.
- `mtk_ppe_hash_entry()`: for both IPv6 route types, hashes `src_ip[3]^dest_ip[3]^ports`,
  `src_ip[2]^dest_ip[2]^dest_ip[0]`, `src_ip[1]^dest_ip[1]^src_ip[0]`; no flow label.
- `mtk_ppe_start()`: enables `IP6_3T_ROUTE`, `IP6_5T_ROUTE`, `IP6_6RD`, plus the IPv4 bits.
- `mtk_flow_offload_replace()`: selects 5T for `FLOW_DISSECTOR_KEY_IPV6_ADDRS`; requires a ports key
  for non-bridge types; no 3T caller in the inspected tree.
- `mtk_foe_entry_commit()`: hash + software shadow entry only.
- `__mtk_foe_entry_commit()`: hardware table write, timestamp, barriers, cache clear; called from the
  first-packet exception path and the L2-subflow path.

**Assessment:** S2 high confidence; S3 because `mt7621_data` selects V1. It is not S1. The driver
does not contain an MT7621-specific IPv6 quirk or test.

### 3.5 OpenWrt issue #10572 (2022-09-01 — 2022-11-16)

The report: enabling hardware offload with IPv6 causes a kernel panic after some time on MT7621,
kernel 5.15.60. The trace:

- `Unable to handle kernel paging request at virtual address 00000108`
- `epc: nf_flow_offload_ipv6_hook+0x8cc/0x133c [nf_flow_table]`
- workqueue `nf_ft_offload_del`, `nf_flow_table_offload_setup`
- `Comm: kworker/u8:1`, MIPS 1004Kc.

Comments on 2022-09-09 ask whether other IPv6 users are affected; on 2022-11-16 the reporter says it
"seems to have been fixed incidentally, from the commits on November 9th/10th". The issue was closed
the same day.

OpenWrt's November 2022 kernel work includes 5.15.79 (2022-11-16) and 5.15.80 (2022-11-26) bumps and
a netfilter hardware-flow-offloading locking fix (2022-11-21). The exact causative upstream commit is
not pinned by the issue.

**Assessment:** the fault domain is the netfilter flow-table software path, not `mtk_ppe` and not a
demonstrated MT7621 hardware erratum. The report does not prove IPv6 hardware offload works; it
shows the software stack around it was unstable. The exact fix remains an open pin.

### 3.6 Vendor-compatible `kernel_e50` 4.14.54

The local tree is HEAD `3df72f1526676aa5d9b4013048ed06a7dac2accb`. Its offload path:

- `mtk_flow_offload()` accepts only TCP/UDP.
- `switch (otuple->l3proto)` handles `AF_INET`; `case AF_INET6: return -EINVAL;` at
  `mtk_offload.c:232`.
- `mtk_ppe_start()` sets only `MTK_PPE_FLOW_CFG_IPV4_NAT_FRAG_EN`, `IPV4_NAPT_EN`, `IPV4_NAT_EN`,
  `IPV4_GREK_EN` (lines 409–412).
- It allocates a 4K table and configures 64-byte entries.
- `mtk_debugfs.c` still names `IPV6_1T_ROUTE`, `IPV6_3T_ROUTE`, `IPV6_5T_ROUTE`, `IPV6_6RD`.
- `mtk_offload.h` defines `MTK_CPU_REASON_IPV6_6RD_NO_TCP_UDP` and the shared CPU reasons, but no
  IPv6 entry layout.

**Assessment:** S5 source provenance only. It proves that this vendor-compatible implementation is
IPv4-only; it does not prove the silicon lacks IPv6. It also does not prove EdgeOS 3.0.1 runs this
tree or configuration.

### 3.7 EdgeOS 3.0.1 firmware acquisition

Official-source attempts on 2026-12-07:

- `https://dl.ui.com/firmwares/edgemax/v3.0.1/` — connection reset.
- `https://dl.ubnt.com/firmwares/edgemax/v3.0.1/ER-e50.v3.0.1.tar` — HTTP 200, but the retrieved
  609,861-byte body is an HTML document (SHA-256 `7ad86817…`), not a firmware archive.
- `https://fw-download.ubnt.com/...` — 404.
- The Ubiquiti download page is JavaScript-driven; no direct artifact URL was exposed in the fetched
  HTML.

No EdgeOS 3.0.1 firmware image, kernel, vmlinux or package was obtained. No hash or version identity
is claimed. The HTML response hash is recorded only to prevent it being mistaken for firmware.

**Assessment:** S5 remains UNKNOWN. This is an unresolved acquisition blocker, not a licence to
substitute another firmware version.

## 4. What the evidence changes

Phase III's statement "MT7621 IPv6 hardware support is unproven" remains true, but Phase IV-A
sharpens it:

- The upstream driver has a complete IPv6 routing-offload path, so the absence of IPv6 in the vendor
  source is an implementation gap, not a driver-wide impossibility.
- The MT7621-specific upstream selection is present and the OpenWrt patch is shipped for 22.03/23.05,
  so a future physical test is technically meaningful.
- The silicon, EdgeOS 3.0.1 and owner-device claims remain unproven. The strongest next step is an
  IPv6-native R1 path-discrimination experiment, not a proactive FOE write.

## 5. Preserved negatives

- No inspected source implements IPv6 NAT/mangling; the PPE cannot mangle IPv6.
- No inspected source makes IPv6 3T reachable from the Linux flow-offload path; only 5T is selected.
- No flow label or traffic class participates in the V1 IPv6 route hash.
- The vendor path is IPv4-only and uses a 64-byte/4K configuration.
- No evidence establishes the actual MT7621/EdgeOS table size or entry size.
- No evidence establishes IPv6 multicast routing, SRv6 endpoint, VXLAN/EVPN or QoS offload.
- No live observation exists.

## 6. What would change the conclusions

| Evidence | Would change |
|---|---|
| A lawful EdgeOS 3.0.1 firmware/binary with an IPv6 offload path and symbols | S5, possibly S4 |
| A controlled R1 IPv6 path-discrimination result with converging evidence | S1, S6 |
| A recoverable R3 proactive-entry test | S1, S6, proactive feasibility |
| A register/parser test showing IPv6 flow bits accepted | S1 |
| A parser test showing extension-header rejection | Campaign D limits |
| An independent replication of the ER-X historical claim | S4 |

## 7. Source pins

| Source | Pin |
|---|---|
| OpenWrt #6999 | <https://github.com/openwrt/openwrt/issues/6999> |
| OpenWrt `e3166643` | `e3166643fbc9f3cf67948c660a76b5cc60bf0ef8` |
| OpenWrt 22.03 patch | `701-05-…ipv6-flow-offload-suppo.patch`, SHA-256 `1df88ae7…` |
| OpenWrt 23.05 patch | `702-v5.19-05-…ipv6-flow-offload-suppo.patch`, SHA-256 `7f6732e7…` |
| linux-mediatek 038380 | <https://lists.infradead.org/pipermail/linux-mediatek/2022-April/038380.html>, SHA-256 `d2bc41d2…` |
| Linux commit | `817b2fdf166766b462a034a8cc87d0b53c0054ec` |
| Linux v5.19 | tag object `2c1ad8d2…`, commit `3d7cb6b0…`; `mtk_ppe.c` SHA-256 `49fd9509…`, `mtk_ppe.h` `1e97af8d…`, `mtk_ppe_offload.c` `45cb7cc4…`, `mtk_eth_soc.c` `8e4b47ab…` |
| OpenWrt #10572 | <https://github.com/openwrt/openwrt/issues/10572>, opened 2022-09-01, closed 2022-11-16 |
| Vendor `kernel_e50` | HEAD `3df72f1526676aa5d9b4013048ed06a7dac2accb` |
| EdgeOS firmware attempt | `dl.ubnt.com/.../ER-e50.v3.0.1.tar` returned HTML, SHA-256 `7ad86817…`; no firmware obtained |
