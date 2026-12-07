# Phase V-B tasks

## T01 — Focused closure review

- Compare PR #6 with base `2fafd23`.
- Check the PR description, executive report, capability ledgers and README for the
  corrected field-ownership interpretation.
- Remove current-facing zero-value claims; preserve the hypothesis and withdrawal.
- Record review findings and dispositions in `docs/phase5b/closure-review.md`.
- **Verification:** no current-facing statement equates missing CPU writes with zero
  hardware fields; historical withdrawal is still present.

## T02 — Correct the physical-verification protocol

- Rewrite `docs/phase5a/physical-verification.md` around exact equality, flow identity and
  generation, aging/reuse/collision, raw-versus-decoded evidence, ioctl ABI/bounds/state
  filtering, snapshot consistency and inconclusive handling.
- Document the minimum lab instrumentation if the shipping diagnostic is insufficient.
- **Verification:** every observation in the protocol has an acceptance and an
  inconclusive condition; no path claim is allowed from delivery or BIND alone.

## T03 — Coordination and observation-window request

- Identify the H7-P shared lock, its owner and the sibling-project confirmations.
- Record the current observed host-lock state without treating it as clearance.
- Prepare a concrete, bounded R0 request with start/end placeholders and the exact
  confirmation required.
- **Verification:** no lock is acquired or cleared; the request is actionable by the owner.

## T04 — R0 record

- Restate the admitted manifest and its limitations.
- Record either actual results or the precise blocker.
- State that R0 needs no dedicated specimen, second host or recovery console.
- **Verification:** only the four admitted commands appear; no table/register/switch
  command is included.

## T05 — P1 execution package

- Define the five P1 questions, topology options, traffic matrix, observations, controls,
  stop conditions, evidence bundle and authorization gates.
- Use the actual shipping binding-rate configuration and do not change it.
- **Verification:** delivery, creation, binding and hit are separate observations; exact
  equality is required; no authorization is claimed.

## T06 — P2 specification

- Define the 3-tuple question, packet classes, baseline and extension-header deferral,
  sharing test and controls.
- **Verification:** no eligibility-check modification; no flow-label combination.

## T07 — P3 specification

- Define the four outcome classes, the port/label matrix, zero and colliding labels,
  cross-match tests and the no-legacy-tunnel constraint.
- **Verification:** a different FOE index is explicitly insufficient; no global
  parser-mode change is authorized.

## T08 — Readiness record

- Record confirmed equipment, candidate endpoints, recovery prerequisites and unresolved
  items.
- Investigate the owner's Linux VM and Raspberry Pi 4 records without contacting or
  reconfiguring them.
- **Verification:** no purchase; no isolation performed; high-risk work gated on a
  recoverable isolated platform.

## T09 — Full qualification and signature verification

- Run the full pytest suite, ruff check, ruff format check, validate-data and the optional
  namespace probe.
- Verify every branch commit is signed.
- **Verification:** all checks green; no unsigned commit in the PR range.

## T10 — Merge and record

- Push the closure commit, wait for CI, verify the PR is mergeable and merge with a merge
  commit only.
- Do not squash, rebase, force-push, tag or release.
- Record the merge commit in the final report.
- **Verification:** remote `main` contains the merge commit and the PR is closed as merged.
