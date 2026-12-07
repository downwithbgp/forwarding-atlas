# Phase V-A design — evidence-first binary analysis

## Method

1. **Immutable acquisition.** Verify the archive and both member hashes, the uImage
   header/data CRCs and the SquashFS superblock before analysis.
2. **Safe extraction.** Extract into session scratch as an unprivileged user; do not
   follow symlinks out of the root, execute extracted files or preserve privileged
   ownership.
3. **Kernel recovery.** Parse the legacy uImage, LZMA-decompress the payload, determine
   the image format rather than assuming ELF, and recover the kallsyms symbol table.
4. **Address mapping.** Establish the file-offset-to-virtual-address mapping against
   known symbols and coherent function prologues before attributing any instruction to a
   hardware access.
5. **Source correspondence.** Locate the matching GPL source tree, compare build gates,
   function names, constants and control flow, and only then label correspondence.
6. **Differential analysis.** Keep three evidence tracks: historical vendor source,
   shipping binary, and upstream/OpenWrt source.
7. **Candidate ranking.** Prefer three deeply investigated opportunities over a long
   list; attach falsification criteria to each.
8. **Publication.** Publish original analysis, not firmware or complete vendor
   decompilations; run independent review before opening the PR.

## Address mapping

The decompressed image is a raw MIPS32r2 little-endian image, not an ELF. The mapping

```
virtual address = 0x81001000 + file offset
```

was verified by decoding coherent functions at `_stext` (0x81001400), `kernel_entry`
(0x814b5730, exactly the uImage entry), `mt7530_r32` (0x81332610),
`PpeParseLayerInfo` (0x8149a374) and `start_kernel` (0x815f277c). The image begins
with a 0x400-byte header/trampoline region: at file offset 0x400, `_stext` is
`j 0x814b5730`; `kernel_entry` is at file offset 0x4b4730 and its first instructions
are the CP0 entry sequence. The DTB header is at 0x408; the main code body begins at
0x40000. The vendor link places `kernel_entry` near the end of `.text`, not directly
after `_stext`; `_stext` is a trampoline to it.

## Evidence labels

- **BINARY-OBSERVED** — instruction/string/table present at a recorded address.
- **SOURCE-CORRESPONDED** — the shipping GPL source has matching function names,
  constants and control flow; the binary was compiled from that lineage.
- **INFERRED** — a consistent interpretation not directly executed or physically
  verified.
- **UNRESOLVED** — competing explanations remain.

Code presence proves only that the binary contains the operation. It does not prove
reachability, hardware acceptance or physical semantics. The report keeps those
distinctions explicit.

## Safety boundary

All analysis is off-device. The only proposed live command is the read-only
`/proc/mt7621/hw_nat` status read; table/register/ACL operations remain outside R0
authorization. No hardware write backend is implemented.

## Deliverable structure

- `spec/phase5a/` — requirements, design, tasks, traceability.
- `docs/phase5a/` — evidence index, inventory, control path, IPv6 analysis, FOE layout,
  switch/ACL, differential, candidates, R0 manifest, prototype, review, continuation.
- `tools/shipping_foe.py` — distinct 80-byte shipping-layout codec (offline only).
- `tests/test_shipping_foe.py` — roundtrip, bitfield, reservation and layout tests.
