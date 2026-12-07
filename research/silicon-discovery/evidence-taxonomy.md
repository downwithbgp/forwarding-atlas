# Phase III evidence and capability taxonomy

This taxonomy extends the repository's [`../evidence-policy.md`](../evidence-policy.md) for
silicon-specific claims. It separates **what kind of evidence** supports a statement from **what
status a capability has on the target**. Both must be stated.

## 1. Evidence labels

| Label | Definition | Minimum provenance |
|---|---|---|
| **DOCUMENTED** | Stated in applicable manufacturer documentation, a standard, or a primary vendor document. | Document identity, revision and access date. Marketing terms are not block diagrams. |
| **SOURCE-DERIVED** | Inferred from attributable public source code, patches or build configuration. | Repository, pinned commit/tag, file path and line range. |
| **BINARY-DERIVED** | Inferred from offline analysis of a specific binary artifact. | Artifact hash, architecture, tool and version, and whether the statement is an instruction observation or a decompiler interpretation. |
| **LIVE-OBSERVED** | Observed through authorized read-only inspection of the target. | Time, boot identity, firmware identity, command manifest, concurrent campaigns, observer effects. |
| **EXPERIMENTALLY-VERIFIED** | Established by a controlled physical experiment with positive and negative controls. | Frozen prediction, run manifest, raw observations, analysis, uncertainty, recovery record. |
| **INFERRED** | Supported indirectly by multiple independent observations or sources, without a single decisive source. | The supporting set and the inference step. |
| **HYPOTHESIZED** | Plausible but unverified; a falsification test is named. | Hypothesis ID and test. |
| **CONTRADICTED** | Reliable evidence conflicts with the claim. | The conflicting evidence; preserve the disagreement. |
| **UNKNOWN** | Insufficient evidence. | The named source or experiment that would resolve it. |

### 1.1 Rules

- A source-defined field does not establish that the field exists on MT7621. Label the definition
  `SOURCE-DERIVED` and the applicability `UNKNOWN` until the silicon-generation matrix supports it.
- A register offset is meaningless without its addressing context: physical address, block-relative
  offset, virtual mapping, indirect register or table memory. Never mix bases.
- A binary-derived decompiler interpretation is not an instruction observation. State which one it is.
- A live observation does not establish the mechanism. It can support an `INFERRED` mechanism only
  when competing explanations are excluded.
- An experiment that shows an unexpected effect does not prove the intended mechanism; it creates a
  new hypothesis.

### 1.2 Mapping to the repository's existing labels

The repository already uses `Documented`, `Source-derived`, `Experimentally supported`, `Synthetic`,
`Hypothesised`, `Contradicted`, `Unknown` and `Owner-reported` (README and CONTRIBUTING). The Phase III
labels are extensions, not a replacement:

| Existing label | Phase III label |
|---|---|
| Documented | `DOCUMENTED` |
| Source-derived | `SOURCE-DERIVED` |
| Experimentally supported | `EXPERIMENTALLY-VERIFIED` |
| Synthetic | retained for synthetic evidence; not a silicon label |
| Hypothesised | `HYPOTHESIZED` |
| Contradicted | `CONTRADICTED` |
| Unknown | `UNKNOWN` |
| Owner-reported | retained for owner-supplied EdgeOS/kernel identity and equipment facts |

`BINARY-DERIVED`, `LIVE-OBSERVED` and `INFERRED` are new silicon-specific extensions. `Owner-reported`
must not be promoted to `LIVE-OBSERVED` without an actual observation.

## 2. Capability status

These are independent of the evidence label and of each other.

| Status | Meaning |
|---|---|
| **Exposed by stock EdgeOS** | A supported EdgeOS interface or default behaviour uses the capability. Requires EdgeOS-specific evidence, not just Linux upstream. |
| **Implemented elsewhere** | A public implementation (upstream Linux, OpenWrt, vendor GPL, another OS) implements it. Does not establish MT7621 applicability or EdgeOS exposure. |
| **Present but apparently unused** | Source or documentation shows the field/block, but no applicable implementation configures it. Could be reserved, dead, or simply unexercised. |
| **Potentially dormant** | The capability appears representable on applicable silicon but no current software enables it. Requires a discriminating experiment. |
| **Potentially undocumented** | Behaviour is suggested by fields, modes or implementation evidence but is absent from adequate documentation. Higher evidence bar. |
| **Potentially composable** | Known primitives could be combined into a new operation. No claim that the combination is supported. |
| **Unsupported by the current driver** | The current applicable driver rejects or cannot express the state. This is a software limit, not necessarily a silicon limit. |
| **Demonstrably unsupported by silicon** | Evidence shows the hardware cannot perform the operation. Preserve the evidence. |
| **Applicability uncertain** | The evidence is from another silicon generation or an unresolved source. Default for shared definitions. |

## 3. Compound claims

Split compound statements. Example:

> The vendor FOE entry defines a 6-bit destination-port field (`SOURCE-DERIVED`), but whether the
> MT7621 routes an entry to that port in the same way is `UNKNOWN`.

Do not write "the MT7621 supports hardware QoS" from a field definition. Do not write "the PPE
cannot do IPv6" from a vendor driver that simply rejects `AF_INET6`.

## 4. Candidate lifecycle

```
lead discovered
  → evidence collected
  → silicon applicability assessed
  → mechanism hypothesised
  → offline representation validated
  → physical experiment designed
  → experiment authorized
  → experimentally verified or rejected
```

No candidate may skip a transition. A candidate that fails at any stage is retained with the reason.
The ledger is `capability-ledger.yaml` (planned: P3-T14).

## 5. Publication and licensing

- The repository is triple-licensed: Apache-2.0 for software, CC BY 4.0 for documentation and
  CC0-1.0 for original publishable data (`LICENSES/README.md`). A new artifact follows the licence of
  the directory it is committed to.
- Third-party source code, firmware, datasheets and decompiled material are cited, not reproduced at
  length. Short attributed quotations are used for identification or scholarly comment.
- If GPL-derived code is ever copied rather than cited, it must live in a separately identified
  GPL-2.0-only component with its own notices. The Apache-2.0 licence does not cover it.
- Publish original observations, independently authored descriptions, register/field facts and
  lawful interoperability findings. Do not redistribute proprietary firmware or vendor binaries.
- Record provenance and licensing decisions with the artifact.
