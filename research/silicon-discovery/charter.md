# Forwarding Atlas Phase III — silicon-discovery charter

**Version:** 1.0.0 (Phase III-A/B foundation)
**Date:** 2026-12-07
**Owner and maintainer:** Vadim Petrov
**Status:** Offline research. No physical experiment, router mutation, register write or FOE write
is authorized or performed. No production ER-X contact is made in this session.

## 1. Mission

Discover and characterise the maximum useful network-processing capability physically present in
the MediaTek MT7621 acceleration subsystem, including capabilities that are undocumented, dormant,
underutilised, artificially restricted by existing software, or only realisable by composing
fixed-function primitives in a new way.

The unit of analysis is the **silicon and its programming model**, not the current EdgeOS feature
set. Existing drivers, vendor documentation, SDK-derived code and community knowledge are evidence
to investigate, not specifications of the limit.

The first specimen is the Ubiquiti EdgeRouter X (ER-X) with an MT7621 and EdgeOS 3.0.1. The EdgeOS
and kernel identity is owner-reported; the local 4.14.54 vendor source establishes source provenance,
not the runtime EdgeOS configuration. The programme remains useful only if it produces actionable
hardware knowledge and falsifiable candidate capabilities.

## 2. Central questions

1. What networking operations does the MT7621 acceleration subsystem physically implement?
2. Which of those operations are exposed by stock EdgeOS, implemented elsewhere, present but unused,
   dormant, potentially composable, or demonstrably unsupported?
3. Which apparent capabilities are artefacts of a different silicon generation, dead code, misleading
   naming, vendor-specific board code, or software validation rather than a silicon limit?
4. Can the PPE/FOE table and the embedded switch be programmed as a constrained match-action
   substrate for useful operations beyond conventional connection-tracking offload?
5. Which candidate capabilities can be tested by a low-risk, falsifiable physical experiment, and
   what recovery envelope would each require?

## 3. Scope

### 3.1 In scope

- Lawful source archaeology across Linux upstream, OpenWrt/LEDE history, vendor GPL source and
  community implementations.
- Offline analysis of locally available EdgeOS-compatible kernel source and binaries.
- Register-map and FOE entry-format reconstruction with explicit addressing context.
- A machine-readable silicon-applicability matrix that separates MT7621 from MT7620, MT7623,
  MT7622, MT798x and other MediaTek generations.
- An offline FOE entry codec with round-trip and reserved-bit tests.
- A hardware-primitive catalog, discrepancy analysis and ranked capability-discovery ledger.
- Offline capability validation and an experimental programming-model proposal.
- Design of a future physical apparatus, safety/recovery plan and hardware-execution verification
  methodology.
- Bounded read-only reconnaissance only if a verified observation interval and the owner's
  coexistence contract permit it.

### 3.2 Out of scope

- Physical experimentation, router configuration changes, module loading, register/FOE writes,
  traffic generation, reboots, firmware changes or hardware purchases.
- Rescuing the failed Phase II-C classifier or making generic statistical-inference claims.
- Optimising ordinary MIPS CPU forwarding, USB, SATA, crypto or other unrelated peripherals.
- Treating a source-defined field as an MT7621 capability without silicon-generation evidence.
- Publishing proprietary firmware, decompiled vendor code or production identifiers.

## 4. Evidence discipline

Every substantive claim carries two independent classifications:

1. **Evidence label:** `DOCUMENTED`, `SOURCE-DERIVED`, `BINARY-DERIVED`, `LIVE-OBSERVED`,
   `EXPERIMENTALLY-VERIFIED`, `INFERRED`, `HYPOTHESIZED`, `CONTRADICTED`, `UNKNOWN`.
2. **Capability status:** exposed by stock EdgeOS, implemented elsewhere, present but apparently
   unused, potentially dormant, potentially undocumented, potentially composable, unsupported by the
   current driver, demonstrably unsupported by silicon, applicability uncertain.

The labels are not interchangeable. A source-defined FOE field is `SOURCE-DERIVED`; its applicability
to the actual MT7621 may still be `UNKNOWN`. A live observation of unexpected behaviour is
`LIVE-OBSERVED` but does not establish the mechanism. An inference from multiple observations is
`INFERRED`, not `EXPERIMENTALLY-VERIFIED`.

Full taxonomy: [`evidence-taxonomy.md`](evidence-taxonomy.md).

## 5. Silicon-generation discipline

MediaTek networking drivers share definitions across generations. Every feature in the atlas must
record:

- source implementation and pinned revision;
- compatible strings and SoC-specific capability flags;
- PPE/offload version, FOE entry size and register-map selection;
- compile-time and runtime conditions;
- silicon-revision or erratum conditions;
- evidence for and against MT7621 applicability;
- unresolved questions.

The default for a feature shared with MT7623/MT7622/MT798x is **not applicable until shown**. The
matrix is `platforms/mediatek/mt7621/silicon-applicability.yaml` (planned: P3-T6).

## 6. Safety and coexistence

- The ER-X is a shared production and experimental resource, not an expendable lab unit.
- Local records show an external D2 `RECOVERY_REQUIRED` state and a fail-closed physical-mutation
  lock. Live reconnaissance is deferred until the D2 owner clears recovery, a fresh baseline is
  accepted and the H7-P wrapper reports free.
- No competing lock is created and no other project's coordination file is modified.
- Offline research continues when live access is unavailable.
- Any future live observation records time, boot identity, firmware identity, concurrent campaigns,
  environment state, observer effects and sanitisation.

Details: [`coexistence-assessment.md`](coexistence-assessment.md).

## 7. Deliverables and success

The phase deliverables are the owner's items, mapped in
[`../../spec/phase3/tasks.md`](../../spec/phase3/tasks.md); the artifact-to-task mapping there is
authoritative. Completion is not measured by document count or commit count. The primary outputs are:

- established hardware facts with explicit evidence;
- a ranked set of previously unused or undocumented candidate capabilities;
- an offline representation and validation path for the strongest candidates;
- a low-risk, falsifiable first physical experiment with a recovery envelope.

A candidate that is rejected with evidence is a valid result. A negative finding about MT7621
applicability is a valid result. An unsupported claim is not.
