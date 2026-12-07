# Binary-derived R0 command manifest

## Execution status

**Executed once — 2026-12-07T21:56:58Z to 21:57:06Z**, inside the owner-granted interval
`2026-12-07T21:55:00Z–22:25:00Z`. The H7-P admission probe returned `free`; the union lock
was acquired and released normally; all four commands returned 0. Results and limitations
are in `docs/phase5b/r0-record.md`.

## Admitted R0 commands

### `cat /proc/mt7621/hw_nat`

| Property | Assessment |
|---|---|
| Interface | procfs file created by `PpeInitMod` |
| Implementation | `hwnat_proc_open` 0x81499bc8 -> `single_open(file, hwnat_proc_show, ...)`; `hwnat_proc_show` source line 3993 |
| Intended read | `seq_puts(seq, (ra_sw_nat_hook_rx && ra_sw_nat_hook_tx) ? "1\n" : "0\n")` |
| Hardware accesses | none; reads two function pointers |
| Writes | none |
| Clear-on-read | no |
| Locking | none; the hook pointers are read without a lock |
| Resource consumption | negligible (one page of seq_file output) |
| Information gained | whether both HNAT hooks are installed |
| Safety class | **R0** |

This is the only admitted acceleration-specific R0 command. Its limitation is
important: it reports hook installation, not IPv6 eligibility, FOE entries, hit
counters or hardware state.

### Context commands (not acceleration-specific)

`uname -r`, `cat /proc/version` and `cat /etc/version` are R0 context commands. They
identify the kernel/firmware and do not touch the acceleration block.

## Deferred or excluded

| Command | Reason | Class |
|---|---|---|
| `echo 1 > /proc/mt7621/hw_nat` | Installs hooks, enables GDMA/PPE, changes forwarding | R2 |
| `echo 0 > /proc/mt7621/hw_nat` | Clears hooks, disables GDMA, zeroes the FOE table | R2 |
| `/sbin/switch table dump` | Indirect VTCR/table read; shared command register | R2/R3 |
| `/sbin/switch reg r [offset]` | User-controlled indirect register read; may race VTCR users | R2/R3 |
| `/sbin/switch phy` / `mii` | MDIO reads; may perturb link/PHY state | R2 |
| `/sbin/switch acl ...` | ACL table writes | R3 |
| `/sbin/switch reg w ...` | Arbitrary switch register write | R3 |
| `/sbin/switch table clear` | Table destructive operation | R3 |
| `devmem` / `/dev/mem` | Arbitrary hardware memory access; not authorized | R5 |
| `insmod`/`modprobe` | Module loading; not authorized | R4 |

The `/sbin/switch` ACL commands are present in shipping, but the utility is an
indirect-table writer. Its read commands still use the shared VTCR command register;
they are not admitted as R0 without a locking/atomicity proof.

## Why this is narrow

The mission requires a high-value read-only inspection plan grounded in the shipping
implementation, not a list of commands whose names contain `show`, `get`, `read` or
`dump`. The proc read is admitted because its show function is a pure `seq_puts` of two
pointer checks and performs no MMIO. The switch utility commands are excluded because
their read paths can write the VTCR command register and can interleave with another
VTCR user.

## Future R0 candidates (not admitted)

- A read-only FOE summary exposed by a lab-only driver patch; not present in shipping.
- `ubnt-hal hasHwnat` / `hasAdk`: platform capability queries. Their implementation was
  not fully reverse-engineered; do not admit until the read path and side effects are
  established.
- `/sys/class/net/*/statistics` and `ethtool -S`: generic interface counters, not FOE
  hit counters; useful context but not acceleration-specific.

## Safety statement

The four commands in this manifest were executed once, on 2026-12-07 between 21:56:58Z and
21:57:06Z, inside the owner-granted interval and under the H7-P union lock. No other
router-side command was run. The hook-status read reports only whether the HNAT hooks are
installed; it does not establish IPv6 offload, entry creation, binding or forwarding.
Results are in `docs/phase5b/r0-record.md`.
