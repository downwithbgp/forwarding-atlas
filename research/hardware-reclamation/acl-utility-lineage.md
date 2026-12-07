# Historical switch-utility lineage and ACL capabilities

**Status:** Phase IV-B.1 source recovery. Offline only; no utility was executed and no register was
accessed.
**Scope:** The Ralink/OpenWrt `switch_gsw.c` lineage and the MediaTek `switch_fun.c`/`switch_753x.c`
lineage. These are implementation leads, not verified capacities of the MT7621 integrated switch.

## 1. Two lineages

| Lineage | Source | Licence | Chip scope | What it adds |
|---|---|---|---|---|
| Ralink/OpenWrt | `hynnet/openwrt-mt7620`, `package/ralink-utils/src/switch_gsw.c` | GPL-2.0 repository; file has no SPDX header | Compile-time `CONFIG_RALINK_MT7620` or `CONFIG_RALINK_MT7621`; `MAX_PORT=7` for those | High-level ACL commands implemented through VTCR/VAWD |
| MediaTek feed | `mediatek/mtk-openwrt-feeds`, `feed/app/switch/src/switch_fun.c` | SPDX `GPL-2.0-only`, Copyright (C) 2021 MediaTek Inc. | MT7530, MT7531, MT7988 chip IDs | Direct pattern/mask/action/rate/trTCM table-add commands and index-limit checks |

Ralink source pin: commit `10753fb52891` (2014-09-12), SHA-256
`42d6fea2c91438765f35f46b0819f706d7241b0b013150713992bbcf0c997012`.
MediaTek source pin: `switch_fun.c` SHA-256
`a0fed60802e501a328fe09eb575650da68eb748717a45fdaf839748f46b7e31f`; `switch_753x.c` SHA-256
`467b17cbdce576e2df8c4842d80a407c9b0a2ad08762e121d2f12c76bc197c82`; `switch_extend.h` SHA-256
`7d5a406400f280d99aab3b96ac2eb526be8e099b52de33ef2a0be074bb4e76e9`.

## 2. Ralink `switch_gsw.c`

The file implements `acl etype`, `acl dip add`, `acl dip meter`, `acl dip trtcm`, `acl port` and
`acl L4` commands. It writes the shared VLAN/ACL table registers directly:

| Operation | VTCR value | Meaning |
|---|---|---|
| pattern entry 0 | `0x80005000 + 0` | busy, function 5, index 0 |
| mask/rule-control 0 | `0x80009000 + 0` | busy, function 9, index 0 |
| action 0 | `0x8000b000 + 0` | busy, function 11, index 0 |
| rate control 0 | `0x8000d000 + 0` | busy, function 13, index 0 |
| trTCM 0 | `0x80007000 + 0` | busy, function 7, index 0 |

Pattern assembly:

```text
VAWD1 = 0xffff0000 | compare_value   # compare mask in bits 31:16, pattern in 15:0
VAWD2 = portmap<<8 | enable<<19 | offset_type<<16 | word_offset<<1
```

Examples in the source:

- EtherType: offset type 0 (MAC header), word offset 6 (byte 12), port map bits 15:8.
- IPv4 destination: two pattern entries, offset type 2 (IP header), word offsets 8 and 9, mask
  entries `0x1`/`0x3` selecting one/two patterns.
- Action drop: `ACL_PORT_FW=7`, interrupt enable, hit count; counter group 2.
- Rate/trTCM: separate 32-entry rate and trTCM tables; action `VAWD2` carries the colour/drop
  precedence.

The file is **source-implemented** for the MT7620/MT7621 compile-time path. It does not state the
MT7621 table capacity, does not use offset type 6 (IPv6 header) and does not exercise rule
precedence or simultaneous rules.

## 3. MediaTek `switch_fun.c`

The utility exposes:

| Command | VTCR function | Maximum index |
|---|---:|---|
| `acltbl-add` | 0x05 | 64 on 7530-class; 256 on 7531/7988 |
| `masktbl-add` | 0x09 | 32 on 7530-class; 128 on 7531/7988 |
| `ruletbl-add` | 0x0B | 32 on 7530-class; 128 on 7531/7988 |
| `ratetbl-add` | 0x0D | 32 |
| trTCM table | 0x07 | 32 |

The index check is explicit:

```c
if (chip_name == 0x7531 || chip_name == 0x7988)
    max_index = 256;
else
    max_index = 64;
```

The mask table is named `Rule_mask_tbl`; the action table is named `Rule_control_tbl` (or
`Rule_action_tbl` in the rate writer). The command word is
`VTCR_BUSY | function<<12 | index`; the busy bit is polled after each write. The utility writes
`VAWD1` and `VAWD2` as a 64-bit payload.

The file also contains the same high-level `acl dip`, `acl mac`, `acl ethertype`, `acl L4`,
`acl sp` and `acl dip modup` commands as the Ralink lineage. It has no IPv6 ACL command.

## 4. Ancestry and licensing

- The Ralink file is a 2014 OpenWrt/Ralink SDK utility. The repository is GPL-2.0; the file has no
  SPDX header, so the repository licence is the pin. It is cited and compared, not copied into the
  Apache-2.0 software tree.
- The MediaTek file is explicitly SPDX `GPL-2.0-only`, Copyright (C) 2021 MediaTek Inc. It is a
  public GPL feed, not a restricted manufacturer bundle.
- No restricted datasheet, NDA document or proprietary firmware was obtained or redistributed.
- No utility was executed; in particular, nothing was run against the production router.

## 5. Capability matrix

| Capability | Evidence | Scope | Caveat |
|---|---|---|---|
| Multiple pattern comparisons per rule | Ralink `acl dip add` writes patterns 0/1 and mask `0x3`; action 0 applies | source-implemented | Demonstrates AND of two 16-bit words for an IPv4 address; not arbitrary rule composition |
| Shared comparison patterns between rules | Mask-table bitmap selects pattern indices; the structure permits reuse | source-defined / structurally supported | The utilities install one rule at a time; cross-rule sharing is not demonstrated |
| Packet-field masking | `VAWD1` upper 16 bits are the compare mask; utilities use `0xffff`; the RFC zeroes the mask/selection entry, not a compare mask | source-implemented | Compare-mask polarity inferred as 1=compare from the utilities; a zero compare mask is modelled as match-all |
| IPv6-relative offsets | RFC enum value 6 `MT7530_ACL_IPV6_HEADER` | source-defined | No utility command exercises it; offset base and extension-header handling are unverified |
| Range comparisons | No range field or command in either utility | unsupported by a single pattern | Ranges would need multiple masked patterns/rules; precedence is unknown |
| Ingress-port constraints | `ACL_SP` bits 15:8 in `VAWD2`; utilities write the port map | source-implemented | Port-map width/normalization on the integrated switch is unverified |
| Destination-port overrides | RFC action `ACL_PORT`/`ACL_PORT_EN`; direct table utility can encode any action | source-defined | High-level utility commands do not exercise a destination-port override |
| Rate limiting | Ralink `acl dip meter`; rate table function 13 | source-implemented | Meter ownership/accuracy and interaction with PPE/QoS are unknown |
| Two-rate three-color metering | Ralink `acl dip trtcm`; trTCM table function 7; action `VAWD2` colors | source-implemented | The utility's colour/drop encoding is not hardware-verified |
| Priority assignment | RFC `PRI_USER`; Ralink `acl dip modup`; QoS base `acl-based` | source-implemented | Priority propagation through the switch/PPE path is unverified |
| Mirroring | RFC `ACL_MIR_EN`; per-port ACL mirror bit in the utility header | source-defined / utility-adjacent | Action-based mirroring and accelerated-traffic mirroring are not demonstrated |
| Counter groups | RFC `ACL_CNT_EN`/`ACL_CNT_IDX` (0-7); utility uses group 2 and comments 0-3 | source-defined | Counter readout, ownership and saturation are unverified |
| VLAN transformations | RFC `VLAN_PORT_EN`, `DA_SWAP`, `SA_SWAP`, `PPP_RM`, `LKY_VLAN`, `ACL_EG_TAG`; utility uses `ACL_EG_TAG` and PPPoE/MAC swap in one command | source-defined / source-implemented in part | Field semantics and interaction with the VLAN table are unverified |

## 6. What the utilities do not establish

- The MT7621 integrated switch's actual pattern/mask/action capacities.
- Whether the block is TCAM, SRAM-based masked match or another structure.
- Whether one pattern entry can compare more than 16 bits; `CMP_SEL` is unused.
- Rule precedence, simultaneous-rule combination, default behaviour and counter/meter ownership.
- That every command works on every supported chip; the utility itself branches on chip ID.
- That the MT7621 follows the MT7530 or MT7531 capacity branch. The Ralink path is the only
  MT7621-specific compile-time evidence and it does not print a capacity.

## 7. Verdict

The utilities turn the ACL block from an unretrieved lead into a **source-implemented** table model:
16-bit masked patterns, a 64-bit pattern-selection mask, a 64-bit action entry, ingress-port
constraints, drop/priority/counter actions, rate/trTCM tables and per-port enable. They do not turn
it into a verified MT7621 capability. The MT7621 capacity and physical implementation remain
unknown, and the RFC's IPv6 offset type remains untested by any utility.
