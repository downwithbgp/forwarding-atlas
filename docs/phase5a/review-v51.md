# Phase V-A.1 independent review disposition

## Verdict

The independent review found **two blocking documentation claims** and nine
should-fix items. All blocking and should-fix items were addressed before commit;
nits were addressed or recorded. No blocking findings remain.

## Blocking findings

| Finding | Disposition |
|---|---|
| `executive-report.md` said `BIT_IPV6_HASH_GREK` was enabled while the observed `0x1a007700` has bit 20 clear | Corrected: the source ORs GREK, but the observed value has bits 18/20 clear; the exact GREK/high-bit mapping is unresolved |
| `lifecycle.md` asserted the flow label is stored in the 32-bit ports field; `flow-label.md` says storage/match semantics are unresolved | Changed the ownership row to `?`/mode-dependent and pointed to the flow-label report |

## Should-fix findings

| Finding | Disposition |
|---|---|
| Flow-label register path used the non-V2 `PPE_BASE + 0x14` map | Corrected to `RALINK_PPE_BASE + 0x204` = KSEG1 `0xbe100e04` |
| BIND transition described as overwriting all UNBIND count/prebind bits | Documented that bits 15 (`ka`) and 23 (`rmt`) are not written and alias UNBIND `pcnt` bits 7/15 |
| Overlay test used a BIND base, so UNBIND-to-BIND was untested | Added an UNBIND base with `pcnt` bits 7/15 set; verifies `ka`/`rmt` preservation |
| Codec ownership comment said the CPU must not replace fields, but address/type fields have CPU writers | Reworded to distinguish lookup-key interpretation from route/type mirroring |
| `decode_hardware_view` fabricated IPv6 addresses for IPv4/1T entries | Gated addresses to 3T/5T/6RD; added a 1T test |
| `FoeGetAllEntries` described as an indirect table path | Corrected to a direct `PpeFoeBase[hash_index]` walk with a state filter; classified R3 and noted as the first lab attempt |
| B2/3T risk tiers used R1/R2 | Changed to R3, consistent with the physical-execution gate |
| `HR-013` still prescribed building the withdrawn IPv6 L4 fill | Updated to hardware-owned-key verification; the speculative patch is withdrawn |
| Source corpus said Padavan implementations were uninspected | Closed: `rt-n56u` `32a93db4` is pinned/inspected; other variants remain uninspected |

## Nits addressed

- The vendor C excerpt in `flow-label.md` was replaced with a paraphrase.
- The diagnostic masking distinction (`foe_fdb.c` masks to 20 bits; `FoeDumpPkt` prints
  the full 32-bit field) is recorded.
- `HIT_PRE_BIND` now notes that PREBIND is unset in shipping.
- `FoeBindEntry` is recorded as a second CPU bind site (ioctl, not the normal path).
- `packet_type`/`entry_state`/`entry_view` validate the 80-byte size.
- The key-preserving overlay documents `0x04-0x33`; `act_dp` at 0x34 is CPU-owned.
- The lifecycle notes the IPv4 no-CPU-write analogy and the
  `IPV6_5T_6RD_WITHOUT_TCP_UDP` hardware-port evidence.

## Preserved uncertainty

The review challenged the hardware-ownership inference. The documents do not claim a
direct DMA observation: they label the model `INFERRED`/`UNRESOLVED` and require a
lab pre/post-bind snapshot. The review could not verify the SHA-256 pins or the vendor
vmlinux because they are outside the public repository; the local analysis verified
them. No absolute host paths are present.

## Regression results

- Full `pytest`: passed.
- `ruff check` and `ruff format --check`: passed (293 files formatted).
- `forwarding_atlas.cli validate-data`: passed.
- Focused V-A.1 tests: 33 passed.
- No vendor binary executed, no module loaded, no register/FOE/ACL write and no router
  mutation.

## Conclusion

No blocking findings remain. The remaining uncertainty is physical: whether the
hardware UNBIND entry already contains the IPv6 ports/protocol and whether the CPU bind
preserves them. That is the B2 experiment, not a code patch.
