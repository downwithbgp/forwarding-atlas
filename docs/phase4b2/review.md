# Phase IV-B.2 independent review — findings and disposition

**Date:** 2026-12-07
**Review context:** fresh read-only subagent
`sa_20261207_182425_000000000_8c28447b2a59` (15,976 characters). It did not see this conversation. It
read the committed Phase IV-B.1 diff, the local `linux-net-next` and `kernel_e50` trees, the
research/experiment/tool/test files and the ledger/corpus; it ran the 47 Phase IV-B.1 tests. This is
an independent agent context, not the previously unavailable provider.

**Scope:** ACL encoding/byte order, mask polarity, pattern-selection semantics, silicon
applicability, register/table ownership, pattern sharing, counter-only action semantics, FOE
arithmetic and physical experiment safety.

## 1. Verdict

The review accepted the offline arithmetic and most evidence scoping, but found **four blocking
pre-authorisation errors**: the experiment named the wrong target driver, had no counter readout, used
a null result as proof of absence, and attributed compare-mask polarity to the wrong RFC write. It also
found a material 64-bit-selection generalisation and a mis-cited FOE fallback. The blocking errors are
corrected; the remaining model-only issues are explicitly deferred and are not load-bearing for
physical readiness.

## 2. Blocking findings and disposition

| # | Finding | Disposition |
|---|---|---|
| A1 | The experiment called the upstream DSA `mt7530` driver the target and assumed `priv->reg_mutex`/`regmap`. The EdgeOS-generation vendor tree uses swconfig `mt7530_probe(dev, NULL, priv->mii_bus, 1)`, MDIO-indirect VTCR access and **no VTCR lock**. | **Fixed.** The experiment now separates upstream reference from the actual target, records the vendor probe/MDIO path, the no-lock hazard and the config-gated raw ioctl. The experiment is blocked until the target driver/key/access mechanism is recorded. |
| A4 | The primary observable was “ACL counter readback”, but no readout path or counter register is established (HR-012). Every falsification criterion was inert. | **Fixed.** MIB counters and independent capture are primary; the ACL counter is secondary and blocked until readout is established. If no non-disruptive independent observation exists, the experiment is blocked. |
| A5 | H0 treated “no counter movement” as proof of absence. Wrong encoding, offset, polarity, port enable, action, readout or silicon definition all produce the same null. | **Fixed.** H0 is no longer falsifiable by a single null. The experiment lists the competing explanations and requires independent positive controls. |
| C1 | Six documents attributed “zero mask = match-all” to the RFC. The RFC writes the **mask/selection entry** (function 9, no `WR_PATTERN` step); compare-mask polarity 1=compare is inferred from the utilities. | **Fixed.** RFC memo, utility lineage, IPv6 grammar, offline model, ledger and Phase IV-B.1 design now distinguish the selection entry from the compare mask. |

## 3. Should-fix findings and disposition

| # | Finding | Disposition |
|---|---|---|
| B1 | The 64-bit pattern-selection payload was generalised to a silicon limit; MT7531 has 256 patterns, so bank/group selection or multiple entries are unrecovered. | **Fixed in wording.** The model now says “under the recovered 64-bit utility entry”; MT7531 bank/group selection is unresolved. No bank-select mechanism was found in the inspected utility. The limitation is not generalised to silicon. |
| A2 | Recovery assumed a VTCR/VAWD snapshot could restore table entries; the values are registers, not table contents, and indirect reads are prohibited. | **Fixed.** The experiment requires source-proven-unused indices or a separately authorized bounded read; otherwise it is blocked. A VTCR/VAWD snapshot is explicitly not a table backup. |
| A3 | The footprint omitted guards and understated T1/T2; zero `VAWD2` action semantics are unknown. | **Fixed.** The experiment has a per-test footprint table (T1=2, T2/T3=5 entries), exact candidate words and a zero-VAWD2 stop rule. Counter-only is labelled undemonstrated. |
| A6 | The ACL interrupt/status hazard was missing; the atlas said “register 31, bit 32”. | **Fixed.** Atlas now says `SYS_INT_STS 0x700c` bit 31; the vendor handler handles bits 0–4/17 only. The experiment records STS/IMR and stops on a latched ACL bit or spurious IRQ. |
| A7 | FDB learning, default disposition and rule precedence were not observed. | **Fixed.** T7 adds FDB/default/forwarding observation; the experiment states the no-match default and precedence are unknown. |
| A8 | The vendor raw switch-register ioctl and its ACL-busy poll were not recorded. | **Fixed as a hazard/lead.** The experiment notes `RAETH_MII_WRITE` behind `CONFIG_NET_REALTEK_RTL8367_PLUGIN`, the `0x90` busy poll and the unverified shipping gating/ABI. It is not authorized. |
| C2 | Empty-selection semantics is load-bearing but unmodelled. | **Accepted as a model caveat.** The codec preserves a zero bitmap; the RFC presents it as match-all, but this is inferred. No zero-bitmap rule is authorized on hardware. |
| E1 | Actions were deduplicated while hardware rule/action tables may be 1:1; the 16-tenant table printed 16 actions but the tool reported 8. | **Deferred, documented.** The policy model now states actions are model-deduplicated and hardware may be 1:1; action counts are optimistic. Not load-bearing for physical readiness. |
| E2/E3/E5 | Counter/rate/meter capacity is not enforced; sharing assumptions and hand-computed traffic-class/flow-label costs need caveats. | **Deferred with caveats.** Shared counts assume cross-rule sharing is permitted; counter/meter capacity is a model limitation. No hardware policy is installed. |
| F1 | The upstream FOE commit has no `hash+1` fallback; the fallback is in the vendor 4.14.54 two-way hash. | **Fixed.** FOE memo, capacity note, tool question and inquiry now cite the vendor two-way hash; upstream writes the exact hash entry. |
| F2 | The 1 KiB crossing arithmetic is specific to 80-byte V1; the vendor 4K/64-byte layout has no crossings. Parity does not explain omission (25/51/89 odd). | **Fixed.** The memo records the empty 64-byte crossing set and the parity counterexample. |
| F4 | Page alignment of `dmam_alloc_coherent` was assumed. | **Fixed.** The memo says alignment is not documented; the brute-force no-fixed-offset result is the stronger evidence. |
| G1 | The vendor MT7621 VLAN path uses the same `0x90/0x94/0x98` block; this was omitted. | **Fixed.** Architecture memo adds the vendor VLAN function 0/1 evidence and the no-ACL-ownership caveat. |
| G3 | The “ACL before FDB” sentence was attributed without a quote. | **Fixed.** ACL/PPE memo quotes the RFC sentence and labels it a source claim. |
| H1/H2 | `acl-sources.yaml` was named but does not exist; R-13 had no traceability row. | **Fixed.** References point to `source-corpus.yaml`; R-13 is in the traceability table. |
| H3 | Data tests were shallow (no schema/referential validation; weak no-hardware check). | **Deferred with a note.** Existing `test_phase4b_data.py` covers ledger schema/references; the Phase IV-B.1 data test remains artifact-oriented. No hardware claim depends on it. |

## 4. Nits accepted or deferred

- D1: the mask-entry upper 32 bits are inferred from the utility payload; labelled as such.
- D2: IPv4 parsing/byte-order wording was tightened where it affects the argument; IPv6 byte order
  remains untested.
- D3: the codec tests are self-consistent; a byte-derived vector test is desirable. No hardware claim
  depends on it.
- D4/D5: VTCR `invalid=True` and non-enum offset values are preserved but not rejected. They are
  model guards, not hardware conclusions.

## 5. Offline versus hardware validation

Offline validation is genuine: the codec round-trips every field including reserved regions; the FOE
arithmetic is independently re-derivable; the policy counts are deterministic. **No test in this
increment validates a hardware claim.** A wrong polarity, byte order or VAWD half-assignment would
pass the self-consistent tests. MT7621 capacity, comparator width, `CMP_SEL`, offset base, precedence,
action combination and counter readout remain unverified.

## 6. Residual blockers

The experiment remains blocked at target-driver ownership, table access/locking, counter readout,
D2 closure and H7-P clearance. No physical action is authorized.
