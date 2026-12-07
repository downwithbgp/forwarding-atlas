# MT7530 ACL RFC recovery and supersession

**Status:** Phase IV-B.1 source recovery. Offline only; no register, table, classifier or router
access.
**Scope:** DENG Qingfang's 2021-07-28 RFC, the follow-up discussion and the v2 series that replaced
it. The RFC is evidence of a proposed register/field model, not proof of merged functionality, a
physical TCAM or arbitrary IPv6 classification.

## 1. Source identity

| Item | Value |
|---|---|
| Subject | `[RFC net-next 2/2] net: dsa: mt7530: trap packets from standalone ports to the CPU` |
| Author | DENG Qingfang (address obfuscated in the archive) |
| Date | 2021-07-28 (LKML header: Wed Jul 28 2021 13:53:57 EST; Openwall: Thu 29 Jul 2021 01:53:26 +0800) |
| Primary archive | https://lkml.rescloud.iu.edu/hypermail/linux/kernel/2107.3/04948.html |
| Alternative archive | https://lists.openwall.net/linux-kernel/2021/07/28/1013 |
| Message-ID | Not exposed by either inspected archive; identity is the archive URL, subject and date |
| Patch blob indexes | `drivers/net/dsa/mt7530.c: 69f21b71614c..6b5c85446e6f`; `drivers/net/dsa/mt7530.h: b19b389ff10a..10cb278d7c36` |
| SHA-256 (primary HTML) | `e1e8d81be19b29e7a67f9c3a5d62bb340ef037325c198cd59cf7d2793597dccb` |
| SHA-256 (alternative HTML) | `b6e1a1c8fac087bc49acdc2cb5f6f618d983ad7f2f0b4241ff762b6c090aa814` |
| SHA-256 (extracted primary text) | `c2cc5799278838c835dd686179184e92cb04a93f47ce1cd429ee8f38f1729a60` |
| SHA-256 (extracted alternative text) | `27d1c389ef044159b6fecfa9116ac4dce2c3f918c5ed45be3f416587519eb662` |
| Retrieved | 2026-12-07 |
| Licence | Kernel patch, GPL-2.0-only; cited and hashed, not redistributed |

The patch is 84 added lines across `mt7530.c` and `mt7530.h`. The archive does not state an exact
base commit; the blob indexes pin the pre/post file contents. The applicable tree is net-next as of
2021-07-28. Do not turn the blob abbreviations into a kernel-version claim.

## 2. Follow-up and supersession

| Item | Value |
|---|---|
| Follow-up | Vladimir Oltean, `Re: [RFC net-next 2/2] ...`, 2021-07-30 |
| URL | https://lists.openwall.net/netdev/2021/07/30/145 |
| Message-ID | `20210730173511.ulsv7wfogk5cpx5j@skbuf` |
| SHA-256 | `f909018d4009592d208fee49c853ed37625868fcc10a077e909f875ad6c11073` |
| Key quoted author reply | "I just found a cleaner solution: Leaving standalone ports in port matrix mode. As all bridges use independent VLAN learning, standalone ports' FDB lookup with FID 0 won't hit." |

The replacement series is `[RFC net-next v2 0/4] mt7530 software fallback bridging fix`, DENG
Qingfang, 2021-07-31/08-01, message ID `20210731191023.1329446-1-dqfext@gmail.com`, URL
https://lists.openwall.net/netdev/2021/07/31/72, SHA-256
`c8fbbc5e7112c0b8be4fdbb92f2cdab1da4227fce3d7a73fe8a783651b5e99cc`. It uses assisted learning,
independent VLAN learning, STP state on filter ID 1 and a revert; it contains no ACL patch.

**Why the ACL approach was superseded.** The author found a simpler FID/VLAN-learning fix. The
inspected record contains no hardware rejection, no statement that the ACL block is absent and no
silicon erratum. Supersession is an application decision, not a capability verdict.

**Merge status.** The inspected current upstream `mt7530.c`/`mt7530.h` has no ACL rule/action engine;
the RFC itself is an RFC, not a merge. Do not describe it as merged functionality.

## 3. What the patch specifies

### 3.1 Table commands

The patch extends the VLAN-table command enum:

| Function | Operation |
|---:|---|
| 4 | read ACL rule pattern |
| 5 | write ACL rule pattern |
| 8 | read ACL rule mask |
| 9 | write ACL rule mask |
| 10 | read ACL rule action |
| 11 | write ACL rule action |

The shared `MT7530_VTCR` register is at offset `0x90`; `MT7530_VAWD1` is `0x94` and `MT7530_VAWD2`
is `0x98` in the upstream header. The command word uses the existing busy/function/index layout; the
current upstream `mt7530_vlan_cmd()` writes `VTCR_BUSY | VTCR_FUNC(cmd) | VTCR_VID(index)` and polls
the busy bit. That is the same access shape the utilities use, so an ACL table read is a write-risk
operation on a shared command register.

### 3.2 Pattern entry

`VAWD1`:

| Bits | Field | Meaning |
|---|---|---|
| 31:16 | `BIT_CMP(x)` | 16-bit compare mask |
| 15:0 | `CMP_PAT(x)` | 16-bit compare pattern |

`VAWD2`:

| Bits | Field | Meaning |
|---|---|---|
| 19 | `ACL_TABLE_EN` | pattern-entry enable |
| 18:16 | `OFST_TP(x)` | offset type |
| 15:8 | `ACL_SP(x)` | ingress-port bitmap |
| 7:1 | `WORD_OFST(x)` | 16-bit word offset |
| 0 | `CMP_SEL` | compare-select bit; semantics unresolved |

Offset types:

| Value | Name | Interpretation |
|---:|---|---|
| 0 | `MT7530_ACL_MAC_HEADER` | MAC header |
| 1 | `MT7530_ACL_L2_PAYLOAD` | L2 payload |
| 2 | `MT7530_ACL_IP_HEADER` | IP header |
| 3 | `MT7530_ACL_IP_DATAGRAM` | IP datagram |
| 4 | `MT7530_ACL_TCP_UDP_HEADER` | TCP/UDP header |
| 5 | `MT7530_ACL_TCP_UDP_DATAGRAM` | TCP/UDP datagram |
| 6 | `MT7530_ACL_IPV6_HEADER` | IPv6 header |
| 7 | reserved | unknown |

The RFC does not define a byte-order rule, a wider comparator or the meaning of `CMP_SEL`. The
comparison is modelled as a 16-bit masked equality because the utilities write
`0xffff << 16 | value`, which supports a 1=compare compare-mask reading. The RFC's zero step writes
the **mask/selection entry** (function 9), not a zero compare mask; compare-mask polarity is inferred
from the utilities, not from the RFC.

### 3.3 Action entry

`VAWD1`:

| Bit(s) | Field | Interpretation |
|---|---|---|
| 29 | `ACL_MANG` | mangle |
| 28 | `ACL_INT_EN` | interrupt enable |
| 27 | `ACL_CNT_EN` | counter enable |
| 26:24 | `ACL_CNT_IDX(x)` | counter index (0-7) |
| 23 | `VLAN_PORT_EN` | VLAN port action enable |
| 22 | `DA_SWAP` | destination-MAC swap |
| 21 | `SA_SWAP` | source-MAC swap |
| 20 | `PPP_RM` | PPPoE header removal |
| 19 | `LKY_VLAN` | lock VLAN |
| 18:16 | `ACL_EG_TAG(x)` | egress-tag mode |
| 15:8 | `ACL_PORT(x)` | destination-port bitmap |
| 7 | `ACL_PORT_EN` | destination-port action enable |
| 6:4 | `PRI_USER(x)` | user priority |
| 3 | `ACL_MIR_EN` | mirror enable |
| 2:0 | `ACL_PORT_FW(x)` | forwarding mode |

Forwarding modes: `0` default, `4` exclude CPU, `5` include CPU, `6` CPU only, `7` drop; values 1-3
are unassigned. The RFC does not define `VAWD2`; the utilities use it for trTCM colour/drop
precedence.

### 3.4 Per-port enable and the demonstrated rule

`MT7530_PCR_P(port)` is `0x2004 + port*0x100`; the patch adds `PORT_ACL_EN` at bit 10. It sets this
bit for standalone user ports and clears it on bridge join.

The setup sequence is:

1. Write pattern mask `0` (`VAWD1=0`, `VAWD2=0`) and issue `WR_ACL_MASK` index 0.
2. Write an action with `ACL_PORT_EN | ACL_PORT(BIT(cpu_port)) | ACL_EG_TAG(consistent)` and issue
   `WR_ACL_ACTION` index 0.
3. Enable `PORT_ACL_EN` on the standalone ports.

This is an **unconditional CPU-redirection rule**: the RFC writes a zero mask/selection entry (no
pattern selected) and presents it as matching every frame. It does not write a zero compare mask; the
compare-mask polarity is inferred from the utilities. The action sends the frame to the CPU. It does not demonstrate a source/destination IPv6 match,
an IPv6 prefix, a rule precedence, a mask width beyond 16 bits or a physical table capacity.

## 4. Reconciliation with the Phase IV-B ledger

- The missing-source blocker is **resolved**: the full patch, follow-up and v2 series are pinned.
- The hardware-verification blocker **remains**: no MT7621 device executed the rule, no capacity or
  comparator width was measured, and no TCAM/physical implementation is established.
- HR-001/HR-002 move from `UNKNOWN` to `SOURCE-DERIVED`; HR-009/HR-010/HR-011/HR-012 record the
  pattern, mask, rate/trTCM and counter resources.
- The RFC's demonstrated unconditional CPU trap is preserved as a negative result: it is not
  evidence of arbitrary IPv6 classification.

## 5. Reproduction

The archive URLs, retrieval date and SHA-256 values above are sufficient to re-fetch and compare the
same pages. The extracted text hashes cover the article body after HTML stripping; the HTML hashes
cover the archive response. The patch blob indexes are the pre/post `mt7530.c`/`mt7530.h` contents.
No archive copy is redistributed in this repository.
