# Phase II-B architectural attribution controls

**Status:** Synthetic, off-device only. No physical experiment has been performed.
**Branch:** `phase2b/oracle-free-inference`. **Baseline:** `629e693`.
**Command:** `.venv/bin/python -m forwarding_atlas.phase2b.attribution`

This tests a hierarchy the inference stack must not collapse: a timing cluster is not proof of a
forwarding path, and a forwarding path is not proof of a physical hardware component. Five controls
construct the confusions; three intervention probes test what could, in principle, separate competing
explanations.

## 1. The three levels and what licenses each

| Claim | Level | Required evidence |
|---|---|---|
| Performance description | PERFORMANCE | Observation under a stated workload. Always licensed. |
| Statistical variation | LATENT_STATE | Controlled apparatus + validated structural analysis. |
| Discrete states | LATENT_STATE | The above + a transition-shape test, not an assumption. |
| Forwarding path | ARCHITECTURE | The above + a discriminating intervention + competing alternatives eliminated. |
| Physical component | ARCHITECTURE | The above + component-isolating evidence. |

The gates are conjunctive. A missing prerequisite refuses the claim rather than lowering it to prose:
"a regime was found, but the apparatus changed" is a performance observation, not a device-state
finding. This is a licensing policy, not a proof system; it encodes what the Phase II-B interface can
support, not what a different experiment might support.

## 2. Controls and results

| Control | Architectures | Result | Tempting claim | Licensed? |
|---|---|---|---|---|
| identical-observations | single-path vs dual-path, identical latency law | traces exactly equal; inference `inconclusive` | forwarding path | no |
| one-architecture-multiple-regimes | one cache, cold then warm | `multiple-regimes`, count 2 | forwarding path | no |
| overlapping-architectures | software vs dedicated, 20 ns apart at 20 % CV | best-case nearest-mean accuracy at the oracle midpoint 0.529; per-device `inconclusive`; sample-mean permutation p=0.082 | forwarding path | no |
| apparatus-change | one device regime, 20 % clock-drift step mid-run | method reports `multiple-regimes`, count 2; device never changed | discrete states | no |
| gradual-transition | one device, monotone ramp, no boundary | method reports `multiple-regimes`, count 2 | discrete states | no |

All five tempting claims are refused, and all five controls preserve the ambiguity they were built to
preserve. The refusals are not the method's output: the method is allowed to report a partition, and
the attribution policy independently asks whether that partition supports the claim.

### Identical observations

A single-path architecture and a dual-path architecture whose paths have the same latency behaviour
emit byte-for-byte identical traces by construction. No passive observation in this interface can
separate them. The control records the trace equality and refuses the architecture claim. This is the
central negative result: **observational equivalence is a property of the interface, not evidence of
one mechanism**.

### One architecture, multiple regimes

A cache that starts cold and becomes warm produces a slow group followed by a fast group. The method
correctly finds two regimes. The control asserts that both architectures are the same object: two
statistical states of one mechanism. A regime count of two is therefore not a count of forwarding
paths, and the policy refuses the path claim even though the structural analysis succeeded.

### Overlapping architectures

Two different architectures, a software path at 3.0 µs and a dedicated path at 3.02 µs, with 20 %
per-packet variation. A nearest-mean classifier using the oracle midpoint assigns a single packet correctly 52.9 % of the time; a real classifier does not know the midpoint, so this is an upper bound,
against a 50 % chance baseline. At 120 packets per architecture the sample means are not separated at
the 1 % level (permutation p=0.082), and the structural method returns `inconclusive` for each device
individually. The control does not choose the more flattering label; it records that the interface
cannot say which architecture produced a packet, even though the architectures differ by construction.

### Apparatus-induced change

One device regime, a 20 % clock-drift step in the apparatus at mid-run, no device change at all. The
committed structural method reports **two regimes**. This is the false-positive case that motivates the
policy: the observed variation is real, but it belongs to the measurement channel. With
`controlled_apparatus=False`, every device-state claim is refused and only the performance description
survives. The control demonstrates both that the method can be fooled and that the policy catches it.

### Gradual transition

This reuses the exact `gradual-transition` environment committed in p2b_05, where the declared
expectation was `inconclusive` and the observed result was `multiple-regimes`. The failure is
preserved rather than tuned away. Without a transition-shape test, a discrete-state claim is not
licensed even when the method asserts a partition; a piecewise-constant model can approximate a ramp.

## 3. Interventions: what could separate the candidates

| Probe | Baseline | Result | Path claim | Component claim |
|---|---|---|---|---|
| cache-priming | first packet identical (5 µs) | separated, p=0.0025, 5.0× effect | licensed | refused |
| burst-sharing | single packet identical (1 µs) | separated, p=0.0025, 2.94× effect | licensed | refused |
| reset-negative | identical stateless architectures | not separated, p=1.0 | refused | refused |

**Cache priming.** Before the intervention both architectures answer the first packet of a flow in
5 µs. After five primed packets the cache serves in 1 µs while the stateless architecture still takes
5 µs. Repetition is mechanism-sensitive: it changes the state the candidates react to. It licenses a
forwarding-path claim for these two alternatives, and it still does not license a component claim.

**Burst sharing.** A single packet costs 1 µs on both a shared-engine and an independent-engine
architecture. Under an eight-packet burst the shared engine's later packets slow down (median 2.94×
the independent architecture) while the independent one stays flat. Load is the intervention; the
shared queue is invisible to single-packet timing.

**Reset negative control.** Two identical stateless architectures remain identical after a reset
(p=1.0). The probe licenses nothing. This matters: the gate is evidence-driven, not a count of
experiments performed. Running an intervention is not itself evidence of a distinction.

Both positive probes license a forwarding path for the **modelled pair of alternatives only**. Neither
licenses a physical component: a path is behaviour, a component is a part. Component attribution needs
evidence that isolates the part — a boundary this synthetic work does not cross.

## 4. What this establishes and does not

**Establishes:** the three claim levels are separable and the gates are testable; two architectures can
be observationally identical while differing internally; one architecture can produce multiple
statistical regimes; overlapping distributions are preserved as ambiguity rather than resolved by
assumption; an apparatus change can fool the structural method and is caught by the attribution policy;
a gradual transition is not licensed as a discrete state; and mechanism-sensitive interventions can
separate some candidates while a null intervention separates none.

**Does not establish:** any physical architecture, forwarding path or component. All devices here are
synthetic. The interventions are demonstrations of the licensing logic, not measurements on a DUT. The
control set does not prove that the enumerated alternatives are exhaustive in a real experiment; it
shows what eliminating them would require.

## 5. Residual ambiguity and threats

- **The interface is the boundary.** Identical observations under this interface are not proof of
  identical mechanisms; they are proof that this interface cannot tell them apart.
- **Intervention coverage.** A discriminating intervention separates only the alternatives it was
  designed against. An unmodelled architecture that reacts identically remains indistinguishable.
- **Apparatus calibration.** The apparatus-change control uses a known drift. In a physical experiment
  the channel change may be unknown, which weakens the `controlled_apparatus` flag itself.
- **Transition shape.** The committed method has no transition-shape test. The policy refuses the
  discreteness claim, but a future test would need its own power analysis before it could license one.
- **Synthetic mechanisms.** The cache and burst models are simplified. They establish that the claims
  are distinct, not that any real device behaves this way.
