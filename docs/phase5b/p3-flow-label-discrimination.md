# P3 — IPv6 flow-label mode discrimination specification

## Status

**Design only. Deferred.** P3 executes only after P1 establishes baseline 5-tuple hardware
learning. It requires a lab-only mode change, a separate R3/R4 authorization and a
recoverable, isolated platform. No global parser-mode change is authorized. No P3 traffic
has been sent.

## 1. Question

When `BIT_IPV6_HASH_FLAB` is enabled in a lab build, what changes?

The experiment must distinguish four outcomes:

| Outcome | Meaning |
|---|---|
| **H — hash-input change** | The flow label changes the hash/index distribution but not the lookup match. |
| **K — lookup-key change** | The flow label participates in the match, replacing or extending the transport-port key. |
| **P — parser change** | The packet classification or exception behavior changes (for example, 5T becomes 3T or an exception). |
| **N — no meaningful change** | No reproducible difference beyond noise. |

A different FOE index is **not** evidence of different match semantics. A different index
can be a hash-distribution change, a collision, an entry reuse or a different flow. The
decisive evidence is cross-match behavior: whether a packet with a changed label or port
matches an entry created by a different label or port.

## 2. Why this is subtle

The source defines the bit as a hash-input selector for IPv6 5T/6RD. The diagnostic code
reinterprets the 32-bit port field as a 20-bit flow label when the bit is set. That does not
establish whether the hardware:

- uses the label only to choose a hash bucket while still matching the transport ports;
- stores and matches the label in the port field;
- changes the parser's packet classification;
- ignores the bit on this silicon.

The experiment therefore varies transport ports and flow labels independently and observes
both the entry key and cross-matching.

## 3. Experimental design

### Platform

- A recoverable, physically isolated ER-X or an equivalent lab unit.
- A lab-built kernel or a documented lab-only mode control; no production kernel and no
  production register write.
- The shipping parser/flow configuration is the baseline; only the flow-label bit is
  varied.
- The H7-P shared lock and an owner-granted interval.
- Raw-entry observation under R3; the shipping get-all diagnostic returns raw `sport`/
  `dport` words plus the boolean `ipv6_flowlabel`, so a label is reconstructible only when
  the flag is 1. The decoded label/match semantics remain unresolved; a dedicated raw-entry
  observation may be required. The lab mode change is under a separate R4 authorization.

### Traffic matrix

Use documentation addresses `2001:db8:fa01::1` and `2001:db8:fa02::1`, native IPv6 TCP or
UDP, no extension headers, no fragmentation, no tunnel.

| Flow | Addresses | Ports | Flow label | Purpose |
|---|---|---|---|---|
| B0 | fixed | PA | 0 | baseline, label off |
| B1 | fixed | PA | 1 | same tuple, nonzero label |
| B2 | fixed | PA | 2 | same tuple, different label |
| Q1 | fixed | PB | 1 | same label as B1, different ports |
| Q2 | fixed | PB | 0 | zero label, different ports |
| X1 | fixed | PC | 1 | same label as B1, third port |
| X2 | fixed | PA | 0xFFFFF | maximum 20-bit label |

Ports PA, PB and PC are distinct and known. Labels are chosen to include zero, small
distinct values and a deliberately colliding value. Do not use 6RD, DS-Lite or another
legacy tunnel protocol as the research objective; the object is native IPv6 5T behavior.

### Cross-match tests

These tests, not the index alone, decide the outcome:

1. **Label cross-match.** After B1 binds, send a packet with the same addresses and ports
   but label B2. It may create a separate entry under both H and K, because a hash-input
   change also changes the bucket. A separate entry is therefore **not** decisive by
   itself. Record the index, the key field and the state.
2. **Port cross-match.** After B1 binds, send a packet with the same addresses and label
   but ports PB (flow Q1).
   - If Q1 matches B1's entry, the ports are no longer in the lookup key (K or P).
   - If Q1 creates a separate entry, the ports remain in the key (H or N).
   - If Q1 becomes an exception or a different packet type, the parser changed (P).
3. **Key-field content.** Decode the raw 32-bit field. If it holds the transport ports, H or
   N is supported. If it holds a 20-bit label, K or P is supported. This is the primary
   discriminator when a forced-index collision is unavailable.
4. **Forced-index collision.** If the diagnostic can predict or force the index, choose a
   label that maps to B1's index and send a same-address/same-port packet with that label.
   - If it matches B1's entry despite the different label, the label is not in the key (H or
     N).
   - If it misses or creates a new entry, the label is in the key or the hash changed (K or
     P); combine with the key-field content.
   - If a forced-index collision cannot be produced, do not use entry count as evidence.
5. **Zero-label and maximum-label cross-match.** Repeat with label 0 and 0xFFFFF. A zero
   label is a valid controlled value, not "no label".
6. **Collision matrix.** Use two different port pairs with the same label, and the same port
   pair with different labels. Record whether they share, collide or replace entries.
7. **Reverse direction.** Repeat the decisive tests with source and destination reversed;
   do not assume symmetry.

### Measurements

- raw 80-byte entry, entry index, table generation and state;
- source/destination addresses, ports and `prot`/packet type;
- whether the 32-bit field holds ports or a 20-bit label;
- CPU reason and exception class;
- bind success/failure and hit evidence;
- egress packet semantics and delivery;
- hash/index distribution over the label and port matrix;
- aging and reuse of the observed indices.

## 4. Outcome classification

| Observation | H hash-input | K lookup-key | P parser | N no change |
|---|---|---|---|---|
| index distribution changes with label | yes, reproducible | possible | possible | no |
| same ports + different label creates a separate entry | yes | yes | maybe exception | no |
| different ports + same label cross-matches | no | yes | maybe exception | no |
| entry 32-bit field holds label | no (ports remain) | yes | mode-dependent | no |
| forced-index same-port/different-label cross-matches | yes | no | maybe exception | yes |
| packet type/exception changes | no | no | yes | no |
| delivery semantics change | no | possible | possible | no |

A result that mixes rows is reported as mixed or inconclusive; do not force it into one
class. A single index difference, or a separate entry for a different label, is not enough
for H, K or P. Use the key-field content and the port cross-match as the primary
discriminators, and use a forced-index collision only if one can be produced and verified.

## 5. Controls

- Bit-off baseline B0 for every run.
- Same hardware, firmware, topology and packet sizes across bit states.
- A zero-label flow and a nonzero-label flow with the same ports.
- A same-label/different-port flow and a different-label/same-port flow.
- Capture-completeness and sequence validation.
- Generation tracking so an aged/reused index is not mistaken for a match.
- Repeat each decisive cross-match at least three times.

## 6. Authorization and constraints

- P1 baseline must be complete and accepted.
- Lab-only mode change; separate R4 authorization; recoverable isolated platform.
- No production router, no production parser-mode change, no global mode change.
- No legacy tunnel protocols as research objectives.
- Do not combine P3 with P2 eligibility changes.
- Do not claim a lookup-key change from a different FOE index.
- Do not claim security, isolation or SRv6 properties from the flow label.

## 7. Stop conditions

- any production or non-isolated platform;
- an unrecoverable mode change or a missing rollback;
- a parser-mode change that affects traffic outside the experiment;
- a torn or generation-mismatched snapshot;
- a cross-match result that cannot be reproduced;
- any request to change the shipping configuration instead of the lab build.

## 8. What P3 cannot establish

- that flow-label hashing is useful for ECMP or service differentiation in production;
- that the label is trustworthy or unique;
- that the mode is safe under colliding or adversarial labels;
- that the mode enables transport-independent forwarding;
- behavior on a different firmware or silicon revision.

## 9. Safety

No mode change, register write, traffic or table read is authorized by this document. P3 is
a specification for a future gate.
