# Security policy

## Scope

Forwarding Atlas is a research repository. The Phase I code is intended to run against synthetic
devices and isolated Linux network namespaces. It is **not** a production network service, and it
must not be used to probe, load, reconfigure or disrupt a router or network you do not own or have
explicit permission to test.

Security-relevant areas include:

- the synthetic DUT and inference code (for example, resource exhaustion from crafted inputs);
- JSON Schema validation and experiment file parsing;
- run-manifest generation and accidental disclosure of local information;
- the isolated network-namespace integration test;
- documentation that could enable unsafe testing against production infrastructure.

The production EdgeRouter X is **out of scope**. Do not test the device, its management interface,
its forwarding plane or its neighbours.

## Reporting a vulnerability

Please report suspected vulnerabilities privately to:

**Vadim Petrov** — `vadim@vadimpetrov.com`

Use the subject prefix `[forwarding-atlas security]`. If the repository has GitHub private
vulnerability reporting enabled, you may use that channel instead. Do not open a public issue for a
security-sensitive report.

Please include:

- the affected version or commit;
- a minimal reproduction, if safe to provide;
- the impact you believe is possible;
- whether the issue could affect a real device or only the synthetic/namespace path;
- any suggested mitigation.

Do not include credentials, private keys, production addresses, packet captures or other sensitive
material in the first message. If such material is necessary, say so and wait for a secure exchange
method.

## What to expect

- Acknowledgement within 7 calendar days.
- An initial assessment within 30 calendar days.
- A coordinated disclosure target of 90 calendar days after acknowledgement, adjusted for severity
  and the availability of a fix.
- Credit in the fix or advisory if you want it, unless you prefer to remain anonymous.

This is a personal research project, not a company. I will act in good faith on reports, but I cannot
offer a formal legal safe-harbour commitment or a bug-bounty payment. Do not interpret this policy as
authorization to test third-party systems.

## Safe research practice

- Use the synthetic DUT or a disposable Linux namespace you control.
- Never point a scanner, packet generator or capture at production infrastructure.
- If you discover a security-sensitive behaviour in commodity hardware, stop, preserve minimal
  evidence, and follow responsible disclosure with the vendor or network owner. Do not publish an
  exploit or a production topology.
- Remove secrets and personal data from logs, manifests and commits before sharing.

## Out of scope

- Vulnerabilities in third-party dependencies that are already publicly known and fixed upstream
  (report them upstream, but tell me if Forwarding Atlas pins an affected version).
- Social engineering, physical access, denial of service against production networks, or testing
  without authorization.
- Reports that consist only of a scanner output without a plausible impact or reproduction.
