# Phase V-B requirements — V-A closure and physical campaign admission

## Goal

Close the Phase V-A / V-A.1 work with the corrected hardware-owned field interpretation,
convert the physical-verification proposal into an exact observation protocol, establish
whether a bounded observation window is currently admissible, and admit a minimal
physical campaign design (P1) plus the follow-on P2/P3 specifications.

This phase is **documentation and offline qualification only** until an observation
window is explicitly granted. No new physical authorization is created here.

## Required outcomes

| ID | Requirement |
|---|---|
| R-01 | Close PR #6 with a focused review. The PR description, executive report, capability ledger and README must reflect the corrected field-ownership interpretation. Superseded claims that missing CPU writes imply zero-valued hardware lookup fields must be removed from current-facing text; the original hypothesis and its withdrawal must remain preserved as scientific history. |
| R-02 | Replace the physical-verification proposal with an exact protocol: byte/numeric equality between controlled ingress lookup fields and observed hardware fields; flow identity and generation; aging, reuse and collision handling; the actual behaviour of `FoeGetAllEntries`; ioctl ABI, buffer sizing, output bounds and state filtering; snapshot consistency while the PPE writes DMA memory; separation of hardware-owned fields from diagnostic reconstruction; inconclusive handling for missing or inconsistent snapshots; and no path claim from delivery or BIND state alone. |
| R-03 | Identify the existing owner/coordination mechanism for a bounded ER-X observation interval and prepare a concrete R0 request. Do not infer clearance from silence, an absent marker or a historical lock release. Do not clear locks or modify another project's state. |
| R-04 | Once admitted, execute only the verified R0 manifest: kernel identity, firmware identity and the supported HNAT hook-status read. Verify correspondence with the acquired shipping firmware. No table dumps, arbitrary register reads or switch commands. R0 must not require a dedicated specimen, a second measurement host or a physical recovery console. |
| R-05 | Design P1, a minimal native-IPv6 hardware-lifecycle campaign on the existing ER-X and available hosts. It must address the five P1 questions, use controlled IPv6-only traffic with known distinct addresses/ports, require independent packet-semantic validation, separate delivery / entry creation / entry binding / hardware hit as distinct observations, use the shipping binding-rate configuration without changing it, and remain an execution package rather than an authorization. |
| R-06 | Design P2, the IPv6 three-tuple capability campaign. Start with simple well-formed IPv6 packets without extension headers; investigate ICMPv6 and justified next-header values; consider extension headers only after the baseline; investigate sharing of hardware state; do not modify eligibility checks before establishing existing hardware behaviour; do not combine P2 with flow-label mode. |
| R-07 | Design P3, the flow-label mode discrimination campaign. Defer execution until P1 establishes baseline learning. Distinguish hash-input changes, lookup-key changes, parser changes and no meaningful change; use independently varied transport ports and flow labels, including zero and deliberately colliding labels; do not use legacy tunnel protocols; treat a different FOE index as insufficient evidence of different match semantics; authorize no global parser-mode change. |
| R-08 | Record hardware readiness using existing equipment. Investigate the owner's Raspberry Pi 4 systems and existing Linux VM as endpoints. Do not require hardware timestamping for basic packet-semantic verification. State that high-risk instrumentation or hardware-state changes require an independently recoverable and physically isolated platform. Determine whether the ER-X can eventually be temporarily isolated and recovered in a maintenance window; do not isolate it now. No purchases. |
| R-09 | Preserve the safety boundary: no new R1/R2/R3/R4/R5 authorization; no active experimental traffic, register writes, FOE writes, ACL installation, parser-mode change, kernel replacement or module loading; no interference with EVPN, VXLAN, SRv6, SADR or Legacyless. The owner's current instruction keeps the existing conditional R0 authorization in force; R0 executes only after the owner records the interval and the four admitted commands. |
| R-10 | Stop at the physical-evidence boundary. Return the PR integration result, corrected protocol, exact observation-window blocker or R0 results, P1 package, P2/P3 specifications, minimum unresolved equipment/recovery requirements and the precise owner action. Do not commission additional speculative modelling, build a general-purpose forwarding compiler or rescue the withdrawn IPv6 field-write patch. |

## Acceptance criteria

- [x] A focused closure review records the corrected claims, the preserved withdrawal and
  the merge gate.
- [x] The PR description, executive report, capability ledgers and README carry the
  corrected ownership interpretation.
- [x] `docs/phase5a/physical-verification.md` is a corrected exact protocol and includes
  the minimum lab instrumentation needed if shipping diagnostics are insufficient.
- [x] The coordination record names the H7-P shared-lock mechanism, the owner action and
  the exact confirmation required; it does not claim clearance before the grant.
- [x] The R0 record states the actual results and limitations.
- [x] P1 is an execution package; P2 and P3 are experiment specifications; none claims
  authorization.
- [x] The readiness record names confirmed equipment, candidate endpoints, recovery
  prerequisites and unresolved items.
- [x] Full repository qualification passes; branch commits are signed; PR #6 is merged
  with a merge commit only.
- [x] No live router contact beyond the single authorized R0, no experimental traffic,
  register/FOE/ACL write, parser-mode change, kernel replacement or module load occurred.

## Constraints

- Documentation and offline analysis, except for the single owner-authorized R0 execution
  recorded in `docs/phase5b/r0-record.md`.
- Do not modify, clear or bypass another project's coordination state.
- Do not add production-kernel instrumentation.
- Do not commit private firmware, captures, production addressing or host paths.
- Preserve the historical hypothesis and its withdrawal; do not rewrite the negative
  result as if it had never existed.
