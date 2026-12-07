# Publication and licensing audit

## What is published

This branch publishes original analysis: artifact hashes, binary addresses, source
function names and line ranges, register/bit tables, behavioral descriptions and an
original offline codec with tests. It does not publish the firmware archive, extracted
vendor binaries, the root filesystem, complete proprietary decompilations or a live
write backend.

## Licensing boundaries

- The vendor GPL source (`net/nat/hw_nat`) is attributed by tree and function. The
  reservation list is recorded as factual values, not reproduced as code. The
  seven-value array is a functional fact, and the surrounding prose is a paraphrase.
- No GPL source file is copied into the repository. The codec and tests are original
  and use the repository's existing license.
- Binary addresses and instruction fragments are evidence references, not
  redistributed vendor code. The excerpts are minimal and necessary for verification.
- The existing `docs/publication-readiness.md` policy is preserved. This audit
  supplements it for Phase V-A; it does not rewrite the earlier publication record.

## Sensitive-data audit

- No absolute host paths, credentials, private keys, device-specific identifiers or
  production configuration are included.
- The firmware is stored privately outside the repository.
- During Phase V-A, no vendor binary was executed, no module was loaded, no register/FOE/ACL
  write was performed and no live router was contacted.

## Residual risk

- The source line ranges and binary addresses are evidence pointers; a reader with the
  private artifacts can reproduce them. They are not a redistribution of the vendor
  implementation.
- The R0 manifest is a proposal. The only admitted command is the read-only
  `/proc/mt7621/hw_nat` status read; it was not executed.
