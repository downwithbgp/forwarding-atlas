# Independent review disposition

## Review verdict

The independent review found **blocking issues** in the first draft. All blocking
findings were fixed before commit. The review's binary/source claims were checked for
internal consistency because the firmware and vendor source are not in the public
repository; the review could not re-derive the addresses.

## Blocking findings and dispositions

| Finding | Disposition |
|---|---|
| `shipping_evidence` root key violated the ledger schema (`additionalProperties: false`) | Removed the root key; added a schema-valid `HR-013` resource with the required fields and sources |
| Ledger contradicted itself on EdgeOS 3.0.1 FOE configuration | Updated `HR-003` and the root gap to record the shipping 16,384 x 80 B selection; hardware occupancy/cache remains unknown |
| Codec accepted `IPV6_1T_ROUTE`/`IPV6_6RD` while emitting a 3T/5T-shaped body | Added `SUPPORTED_IPV6_TYPES` (3T/5T only); added rejection tests for 1T/6RD/IPv4 |
| Address-mapping provenance was self-contradictory | Added a mapping-proof section with the actual `_stext` jump, `kernel_entry` CP0 sequence and coherent prologues; clarified the 0x400 header/trampoline region and the vendor link order |

## Should-fix findings and dispositions

| Finding | Disposition |
|---|---|
| `IPV6_6RD` claim missing from the IPv6 analysis | Added the IPv4 protocol-41 6RD path and an eligibility-matrix row |
| Bit 18 naming conflict with the committed atlas | Recorded the conflict (`BIT_IPV6_HASH_FLAB` vs `IP4_HASH_FLOW_LABEL`) in the supplement and atlas note; candidate E now states the conflict |
| Register supplement not conformant with the atlas schema | Declared it a `phase5a-shipping-supplement`, explicitly not validated by `register-atlas.schema.json`; the canonical atlas is unchanged |
| Bits 17/19/20 annotated "enabled" but absent from observed `0x1a007700` | Corrected to "source-defined; not set in observed value"; only bits 8/9/10 are confirmed enabled |
| Provenance missing source hashes/corpus entries | Added `kernel-e50-v3rc9-hw-nat` and `shipping-vmlinux-3.0.1` corpus entries with per-file SHA-256; the exact absence query is recorded in `HR-013` |
| GPL code excerpt in the FOE report | Replaced with a paraphrased factual statement and attribution |
| Codec did not preserve 0x28-0x34 / `act_dp` | Added `resv1`-`resv4` and `act_dp` fields; added a roundtrip test |
| "Zero ports" stated as fact | Qualified: the writer never sets the fields; the table is zero-initialized at allocation/disable and no other writer was found |

## Nits

- `requirements.md`/`tasks.md` checkboxes were reconciled with the completed work.
- `continuation.md` and `design.md` list `review.md`; it now exists.
- The unused codec constants are used in `table_layout`.
- `prot` now raises on out-of-range values.
- The README/open-questions supersession pointers are a follow-up; they do not affect
  the evidence or the codec.

## Preserved disagreement

The review assumed the generic MIPS `head.S` layout places `kernel_entry` immediately
after `_stext`. The shipping vendor link places `kernel_entry` near the end of `.text`
and uses `_stext` as a jump trampoline. The disassembly at both anchors, plus the uImage
entry matching `kernel_entry` exactly, is recorded in `evidence-index.md`; the analysis
follows the empirical layout, not the generic assumption.

## Conclusion

No blocking findings remain. The remaining nits are documentation pointers, not
evidence or safety defects.
