# MT7530 ACL engine — source and hypothesis assessment

**Scope:** Phase IV-B. Offline only; no register write, classifier installation or live access.
**Lead:** DENG Qingfang, July 2021 RFC, "net: dsa: mt7530: trap packets from standalone ports to
the CPU".

## 1. What was searched

- Mainline Linux v6.12 and current `drivers/net/dsa/mt7530.c/h`.
- Patchwork `netdev`/`netdevbpf` queries for `mt7530`, `ACL`, `trap`, `standalone`.
- `lore.kernel.org` queries for the RFC subject.
- GitHub code search for `MT7530_ACL`, `mt7530_acl` and the RFC subject.
- A downstream Android MT7530 header surfaced by code search.

The unmerged RFC's full patch text was **not retrieved** from the inspected public archives in this
session. No claim about its exact comparator/offset/action model is made.

## 2. What the inspected sources establish

| Evidence | What it establishes | What it does not establish |
|---|---|---|
| `MT7530_VAWD1` (0x94) is documented as "Register for setup vlan and acl write data" | The switch has an ACL write-data register in the same table-access block as VLAN writes | Does not establish a rule format, comparator width, offsets or actions |
| `REGMAP_IRQ_REG_LINE(31, 32), /* ACL */` | The switch exposes an ACL interrupt line | Does not establish classifier behavior |
| Mainline `mt7530.c/h` has no ACL rule/action implementation | Mainline does not expose the RFC's classifier | Does not prove the hardware lacks it |
| Downstream Android header has the same `VAWD1` comment and no ACL rule model | The downstream lineage does not add a public ACL rule model | Not a hardware proof |
| ESP MT7530 README lists "QoS and ACL" as future work | ACL is an acknowledged gap in that project | Not a capability statement |

## 3. Architectural hypothesis (not a fact)

If the RFC's classifier exists, a plausible model is:

- a table of rules, each with a 16-bit pattern and 16-bit mask;
- a configurable word offset selecting a 16-bit slice of the frame;
- several rules combined (precedence/AND/OR unknown);
- an action table selecting trap/redirect/drop/priority (unknown).

This is a **hypothesis**. The inspected sources do not establish:

- whether the comparators are 16-bit, 32-bit or wider;
- whether offsets are byte/word/frame-relative or IPv6-relative;
- whether IPv6 address words can be selected directly;
- how multiple rules combine or which rule wins;
- whether actions can redirect to a port/CPU/queue;
- whether the implementation is TCAM, SRAM-based exact/masked matching, or another structure.

## 4. IPv6 use hypotheses

| Use | Why it might fit | Required unknown |
|---|---|---|
| SID function / service classification | Match fixed address/function bits | Address-bit offset selection, mask semantics |
| Tenant/segment steering | Match a structured 16-bit field | Rule combination/action table |
| Policy pre-classification | Match source/destination words before PPE | Interaction with DSA/PPE path |
| IPv6 prefix classification | Multiple masked rules could approximate a prefix | Rule count, mask width, precedence |

A fixed-width comparator is not a longest-prefix-match engine. Prefix classification would need
multiple rules and a defined precedence, not an assumed TCAM.

## 5. Verification requirements

1. Retrieve the exact RFC patch and any vendor datasheet/register description.
2. Confirm the ACL register block, comparator width, offsets, rule format, precedence and actions.
3. Determine whether the block is reachable from the DSA/MT7530 driver on MT7621 without replacing
   the switch driver.
4. On a recoverable platform only, a separately authorized read-only inventory gate (R0 as defined
   forbids register/FOE reads; R1 is traffic-only); classifier rule installation is R3/R4, not R1.
5. Independent packet evidence that a classifier action executed in hardware, not software.

## 6. Verdict

**Unverified.** The ACL engine is a high-value reclamation lead because it could classify IPv6
address fields without PPE state, but the RFC's comparator model is not established here and must not
be promoted to a capability. No TCAM assumption is made.
