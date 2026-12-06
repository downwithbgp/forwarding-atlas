# Responsible disclosure policy

**Status:** Policy defined. No security-sensitive physical finding has been produced in Phase I.
**Scope:** security-sensitive behaviour discovered while studying forwarding hardware, drivers,
firmware or measurement infrastructure.

---

## 1. Purpose

Research on forwarding behaviour can reveal correctness bugs, policy bypasses, stale-state
behaviour, resource-exhaustion paths or other security-sensitive properties. The project must not
turn a research finding into an exploit or a public hazard. This policy defines how to handle such
findings responsibly.

It complements [`../../SECURITY.md`](../../SECURITY.md), which covers vulnerabilities in this
repository's software. This page covers findings about **third-party devices or networks**.

## 2. What counts as security-sensitive

Examples include, but are not limited to:

- a forwarding or offload path that bypasses an intended firewall, ACL or routing policy;
- stale accelerated state that continues to forward after a policy change;
- a packet that reaches a port or network it should not reach;
- a crash, hang, memory corruption or resource-exhaustion condition caused by a crafted packet;
- a parser bug that enables denial of service or policy evasion;
- exposure of credentials, keys or management access through a device behaviour;
- a measurement or telemetry interface that leaks sensitive traffic or topology.

A performance limitation, a documented protocol drop or an expected MTU behaviour is not, by
itself, a security vulnerability. The project does not label a behaviour "vulnerable" without a
plausible impact and a reproducible observation.

## 3. Principles

1. **Do not exploit.** Stop at the minimum observation needed to establish the finding. Do not build
   a weaponised exploit, persistence mechanism or lateral-movement tool.
2. **Do not test production.** Do not reproduce the finding on a production device or network. Use
   an isolated device or a synthetic/emulated environment.
3. **Minimise data.** Preserve only the packets, logs and configuration needed to explain the
   finding. Do not retain third-party payloads, credentials, personal data or production topology.
4. **Notify privately.** Contact the device vendor and, where relevant, the network owner through a
   private channel before public disclosure.
5. **Coordinate.** Agree a disclosure timeline and a technical description with the vendor/owner.
   Give them a reasonable opportunity to fix or mitigate the issue.
6. **Publish defensively.** After coordination, publish a description that helps defenders and
   researchers without providing an operational exploit. Credit the vendor/owner if they wish.
7. **No pressure.** Do not threaten disclosure, demand payment or use the finding for leverage.

## 4. Process

### Step 1 — Stop and contain

- Stop the experiment.
- Disconnect test traffic if it could affect a live network.
- Preserve the minimum evidence: device identity/version, configuration, packet captures, logs and
  the run manifest.
- Do not reboot, reflash or reconfigure the device unless required for safety and authorized.

### Step 2 — Assess

- Is the finding reproducible on an isolated device or a synthetic/emulated equivalent?
- What is the plausible impact (confidentiality, integrity, availability, policy bypass)?
- Is the finding already public or fixed?
- Is the affected device/network owned by someone else?

### Step 3 — Notify

- Contact the vendor's security channel and/or the network owner privately.
- Use the contact in [`../../SECURITY.md`](../../SECURITY.md) for repository issues.
- Provide a concise technical description, affected versions, reproduction preconditions and
  suggested mitigation.
- Do not include third-party secrets or production addresses.

### Step 4 — Coordinate

- Agree a disclosure date, typically 90 days after acknowledgement, adjusted for severity and fix
  availability.
- Share updates and a draft advisory with the vendor/owner.
- If the vendor does not respond, document the attempts and consider a limited defensive disclosure
  after the coordination window, without an exploit.

### Step 5 — Publish

- Publish a defensive summary: affected behaviour, versions, impact, mitigation and detection.
- Do not publish an operational exploit, production topology or third-party data.
- Link the finding to the relevant experiment and evidence, with uncertainty and limitations.
- Update the repository's security notes and any affected platform inventory.

## 5. Timelines

| Stage | Target |
|---|---|
| Acknowledgement of a private report | 7 calendar days |
| Initial assessment | 30 calendar days |
| Coordinated disclosure | 90 calendar days after acknowledgement, adjusted for severity and fix availability |
| Repository correction | As soon as practicable after the finding is confirmed |

These are targets, not guarantees. A personal research project cannot offer a formal legal
safe-harbour commitment or a bug bounty.

## 6. What not to do

- Do not test the production ER-X or any third-party network.
- Do not publish an exploit, a weaponised proof of concept or step-by-step attack instructions.
- Do not include credentials, private keys, personal data, production addresses or sensitive
  captures in a report or commit.
- Do not use the finding to gain access, disrupt service or extract data.
- Do not describe a finding as a vendor vulnerability without evidence and a plausible impact.

## 7. Current status

Phase I is synthetic and off-device. No security-sensitive physical finding has been produced. If a
future authorized experiment produces one, this policy applies immediately. The production ER-X
remains untouched.

## 8. Related documents

- [`../../SECURITY.md`](../../SECURITY.md) — repository security policy.
- [`physical-execution-gate.md`](physical-execution-gate.md) — physical experiment authorization and
  stop conditions.
- [`../publication-readiness.md`](../publication-readiness.md) — publication audit.
- [`../../research/charter.md`](../../research/charter.md) — scientific and ethical commitments.
