# PSE SRAM — U-Boot, BootROM and OpenOCD evidence

**Scope:** Phase IV-B. Offline source inspection; no SRAM access, mapping or write.
**Question:** What is the MT7621 PSE SRAM size, ownership, addressability and possible allocation?

## 1. U-Boot evidence

Pinned U-Boot v2024.01 (`866ca972…`):

`arch/mips/mach-mtmips/mt7621/sram_init.S` (excerpt, SHA-256 pinned in the corpus):

```
LEAF(mips_sram_init)
    li  t0, KSEG1ADDR(FE_BASE)
    li  t1, FE_PSE_RESET
    sw  t1, FE_RST_GLO_REG(t0)

    li  t1, (FE_PSE_RAM | FE_PSE_MEM_EN)
    sw  t1, FE_RST_GLO_REG(t0)
    jr  ra
    END(mips_sram_init)
```

`arch/mips/mach-mtmips/mt7621/mt7621.h` (excerpt, SHA-256 pinned in the corpus):

```
#define FE_SRAM_BASE1       0x8000
#define FE_SRAM_BASE2       0xa000
#define BOOT_SRAM_BASE_REG  0x20
#define DMA_ROUTE_REG       0x000c
#define FE_RST_GLO_REG      0x0004
#define FE_PSE_RAM          0x04
#define FE_PSE_MEM_EN       0x02
#define FE_PSE_RESET        0x01
```

`arch/mips/mach-mtmips/mt7621/spl/launch.c` writes the SPL `_start` address to
`SYSCTL_BASE + BOOT_SRAM_BASE_REG`.

### What this establishes

- The FE/PSE reset register at `FE_BASE + 0x4` has PSE RAM reset/disable and PSE memory-enable bits.
- U-Boot performs a reset then enables PSE memory during SRAM initialization.
- The BootROM/SPL uses a boot SRAM base register; this is not evidence that PSE SRAM is free or
  reclaimable.

### What it does not establish

- PSE SRAM size, bank organization or physical implementation.
- Whether `FE_SRAM_BASE1/2` are PSE SRAM windows, sizes, or other FE SRAM regions.
- Ownership after boot, access permissions, DMA capability or cache coherency.
- Whether PSE SRAM is used for packet buffering, queue state, descriptors or other forwarding data.
- Whether any region is unused and safe to repurpose.

## 2. OpenOCD/BootROM

The inspected mainline OpenOCD tree did not expose an MT7621 target/config in the search performed.
A MediaTek/vendor OpenOCD configuration may exist, but it was not obtained. A DMA route register
exists at `DMA_CFG_ARB_BASE + 0xc`; who configures it, and whether it concerns PSE SRAM, is unknown.
The inspected U-Boot code does not show a PSE SRAM mapping or a reclaimable region.

## 3. Reclamation hypotheses

| Hypothesis | Evidence | Risk |
|---|---|---|
| PSE SRAM is packet-buffer/queue memory | PSE reset/enable in U-Boot; name | Reclaiming it could break forwarding |
| PSE SRAM is partially unused after boot | None | Unknown; no safe boundary |
| FE SRAM windows can host classifier/state tables | Base macros only | Addressability/ownership unknown |
| BootROM DMA route can be changed | `DMA_ROUTE_REG` exists | Boot/recovery risk; out of scope |

Do not treat a register name as a free memory region. Do not write or remap SRAM in Phase IV-B.

## 4. Verification requirements

1. Obtain the MT7621 datasheet or a lawful vendor register/memory map.
2. Inspect a vendor OpenOCD target config and U-Boot SPL/TPL for PSE SRAM size/ownership.
3. On a recoverable platform only, a separately authorized read-only mapping gate (R0 as defined
   forbids register/FOE reads); no writes or remapping in Phase IV-B.
4. Prove a proposed region is unused by forwarding and recoverable before any allocation experiment.

## 5. Verdict

**UNKNOWN.** U-Boot establishes a PSE RAM reset/enable sequence and FE SRAM base macros, not a
reclaimable SRAM region. PSE SRAM remains a research lead, not a capability.
