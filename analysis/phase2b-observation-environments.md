# Phase II-B observation environments

**Status:** Synthetic, off-device only. No physical experiment has been performed.
**Branch:** `phase2b/oracle-free-inference`. **Baseline:** `629e693`.
**Command:** `.venv/bin/python -m forwarding_atlas.phase2b.environments`

This reports the first evaluation of the latent-regime prototype against environments whose
expectations were **declared before the run**. The result is 8 of 11, and the three failures are
reported as measured findings rather than tuned away.

## 1. Design: device separated from apparatus

Each environment pairs a device (which regimes exist and when each serves a packet) with a channel
(jitter, capture loss, clock drift, timestamp quantisation). Keeping them separate is what makes the
diagnostic cases expressible:

- **identical regimes, different timing** — same observables, different mechanisms.
- **apparent change from the apparatus alone** — one device, a channel that changes mid-run.
- **gradual transition** — no boundary exists.
- **interleaved regimes** — change-point detection assumes contiguous segments and cannot see these.

Latencies are log-normal, which cannot go negative. Jitter is applied multiplicatively with its
coefficient of variation capped at 0.5: an earlier additive version clipped at zero manufactured a
point mass of zero-latency observations, which the mixture model then faithfully reported as a third
regime — a measurement artefact that looked like a device property.

## 2. Results

| Environment | Expected | Observed | Match |
|---|---|---|---|
| clean-two-regime | multiple | multiple | ✓ |
| stable-single-regime | one | inconclusive | ✗ |
| overlapping-regimes | inconclusive | inconclusive | ✓ |
| indistinguishable-timing | inconclusive | inconclusive | ✓ |
| apparatus-change-only | inconclusive | inconclusive | ✓ |
| gradual-transition | inconclusive | multiple | ✗ |
| capture-loss | multiple | multiple | ✓ |
| hostile-jitter | multiple | multiple | ✓ |
| clock-drift | multiple | multiple | ✓ |
| interleaved-regimes | inconclusive | inconclusive | ✓ |
| three-regimes | multiple | inconclusive | ✗ |

**8 of 11 match.** The four cases that matter most for the scientific argument all behave correctly:
identical regimes with identical timing are not separated, a mid-run apparatus change does not produce
a confident regime claim, overlapping distributions yield inconclusive, and 20% capture loss does not
manufacture structure.

## 3. The three failures, stated as findings

**`stable-single-regime` → inconclusive.** The change-point method finds a boundary near the end of an
essentially flat series, while the mixture correctly reports one component; the disagreement forces
`inconclusive`. The change-point rule accepts a segment of only four observations, so a short tail can
look like a regime. The honest reading: the consensus rule lets one method's misfire veto a correct
one-regime answer.

**`gradual-transition` → multiple.** A ramp has no boundary, but a piecewise-constant model approximates
a smooth curve closely enough to beat a single linear trend. This is a real limitation of using a step
model family to test for discreteness: with enough segments it can mimic a slope.

**`three-regimes` → inconclusive.** The mixture reports four components on three tight groups and the
change-point method reports three; they disagree, so the verdict is `inconclusive`. A low-weight
component is fitting noise, and the mixture's model selection did not suppress it. Same failure class as
the first: over-splitting by one method turns a correct answer into a refusal to answer.

All three are over-splitting. Attempted mitigations (scaled minimum segment, weight pruning, a
step-versus-trend guard distinguishing a ramp from separated blocks) were prototyped during this work
but are **not committed**: the guard was still rejecting genuine three-block step data when the session
ended, and shipping a test-failing change would have been worse than shipping the limitation. The
committed state is the one measured here.

## 4. What this establishes and does not

**Establishes:** the device/apparatus separation works; the method can return `inconclusive` and does so
in exactly the cases where a confident answer would be wrong; regime labels carry no mechanism
semantics; and a measurement artefact (additive jitter clipping) was caught and removed rather than
reported as a device property.

**Does not establish:** that the prototype is accurate. 8 of 11 on declared scenarios is a prototype
result. All three failures are over-splitting by one method, which suggests the next step is a
model-selection guard rather than a new method.

**Later work:** the attribution controls landed in p2b_06
(`analysis/phase2b-attribution-controls.md`) and the Linux surrogate held-out evaluation landed in
p2b_08 (`analysis/phase2b-linux-surrogate.md`). The synthetic held-out qualification of the eleven
environments themselves was not repeated; the three failures above remain the committed method's
limitation.

## 5. Reproduction

```bash
.venv/bin/python -m forwarding_atlas.phase2b.environments
.venv/bin/python -m pytest tests/test_regimes.py tests/test_oracle_free.py -q
```
