# Phase IV-B.2 tasks

## P4B2-T01 — Independent review closure

- Run a fresh independent read-only review of Phase IV-B.1.
- Record blocking/should-fix/nit findings and dispositions.
- Verification: review transcript reference, no hardware claims promoted.

## P4B2-T02 — FOE maintainer inquiry

- Verify commit `ba37b7caf1ed`, current behavior, stride/alignment, applicability, reachability and
  subsequent changes.
- Identify recipients with MAINTAINERS/`scripts/get_maintainer.pl`.
- Prepare the plain-text draft; do not send or patch.
- Verification: geometry and sources cited; no bug assertion.

## P4B2-T03 — Correct the ACL experiment

- Separate upstream DSA from the actual EdgeOS vendor target.
- Add target-specific locking/access, counter-readout, footprint, null-result, recovery, interrupt and
  FDB/default hazards.
- Verification: blocked status explicit; no counter-only harmlessness claim.

## P4B2-T04 — Physical execution blockers and single-device feasibility

- Inspect D2/H7-P/EVPN records; do not modify or acquire locks.
- Assess isolation, console, recovery image, backups, household impact and shared state.
- Verification: precise blocker and responsible owner identified.

## P4B2-T05 — Minimum equipment checklist

- Use the authorized local inventory only.
- List only genuinely unresolved items.
- Verification: no network scan, no purchase, no assumed Raspberry Pi.

## P4B2-T06 — Rank physical campaigns A–E

- Compare question, information, intervention, footprint, recovery, blockers, IPv6 value and
  authorization.
- Choose the smallest materially useful campaign.
- Verification: no throughput-benchmark recommendation.

## P4B2-T07 — PR integration plan

- Read PRs #2–#5 base/head/checks.
- Plan merge-commit order preserving signed history.
- Verification: no merge, no rebase/squash/force-push.

## P4B2-T08 — Qualification

- Fresh tests, Ruff, format, data, docs, manuscript and publication checks.
- Signed commit, push, PR #5 update; no merge.
