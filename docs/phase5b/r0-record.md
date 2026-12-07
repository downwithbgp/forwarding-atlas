# R0 reconnaissance record

## Status

**BLOCKED — not executed.** No observation window has been granted; see
`observation-window.md`. This record restates the admitted manifest, the expected
correspondence and the limitations. It contains no router output.

## 1. Scope

R0 is a short, read-only identity and hook-status inspection. It does not require a
dedicated specimen, a second measurement host or a physical recovery console. It does
require an owner-granted observation interval and the H7-P shared lock.

R0 answers only:

- which kernel is running;
- which firmware build is running;
- whether `/proc/mt7621/hw_nat` reports both HNAT hooks installed.

R0 does **not** answer whether IPv6 is offloaded, whether a FOE entry exists, whether an
entry is bound or whether the PPE forwards the tested packets.

## 2. Admitted commands and expected correspondence

| Command | Expected on the acquired shipping firmware | Limitation |
|---|---|---|
| `uname -r` | `4.14.54-UBNT` | A different kernel is a firmware mismatch; stop. |
| `cat /proc/version` | Linux 4.14.54-UBNT build string consistent with the acquired vmlinux | Build-string differences must be recorded, not assumed away. |
| `cat /etc/version` | `v3.0.1.5862409.250924.1407` | A different build is a firmware mismatch; stop. |
| `cat /proc/mt7621/hw_nat` | `1` if both hooks are installed, `0` if not | Hook status only; not IPv6 eligibility, entry state or forwarding. |

The acquired shipping artifact is the EdgeOS 3.0.1 ER-e50 archive with SHA-256
`e3d3fe0697bc01d8d9347f3df2b38ce093c2db69f6fa8ea65170270d59a8fb3d`; the kernel is
`4.14.54-UBNT`, build `v3.0.1.5862409.250924.1407`. The identity check is a correspondence
check, not proof that the running image is byte-identical to the acquired vmlinux.

## 3. Execution record

| Item | Value |
|---|---|
| Window start/end (UTC) | not granted |
| Lock holder | none |
| H7-P owner record | none |
| `uname -r` | not executed |
| `cat /proc/version` | not executed |
| `cat /etc/version` | not executed |
| `cat /proc/mt7621/hw_nat` | not executed |
| Transcript SHA-256 | not applicable |
| Result | blocked: no observation window |

## 4. Interpretation rules

- If `uname -r` and `/etc/version` match the acquired shipping firmware, record
  **correspondence established at the identity level**. Do not upgrade this to a claim
  about the FOE, IPv6 or the PPE.
- If either differs, record the mismatch and stop. Do not run further commands or draw
  conclusions about the acquired image.
- If `/proc/mt7621/hw_nat` is absent, record the absence. It may mean a different kernel,
  a different driver build or a missing proc entry; do not infer that offload is absent.
- If the read returns `0`, both hooks are not installed. It does not prove that the
  hardware cannot offload IPv6; it only reports the current hook state.
- If the read returns `1`, both hooks are installed. It does not prove that any IPv6 flow
  was learned, bound or forwarded.

## 5. Limitations

R0 is one read-only snapshot. It does not observe:

- FOE entries, keys, states or counters;
- IPv6 parser eligibility or exception reasons;
- the bind path or the binding threshold;
- packet delivery or hardware hits;
- aging, reuse or collisions.

Those require the exact protocol in `docs/phase5a/physical-verification.md` and a separate
R3 authorization. R0 must not be used to support a path or capability claim.

## 6. Safety

No command in this record was executed. No router was contacted. The record is a proposal
for a future authorized observation and is not a claim of current clearance.
