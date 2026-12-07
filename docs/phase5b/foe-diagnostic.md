# FOE diagnostic qualification and first hardware-state observation

## Status

**OFFLINE QUALIFICATION COMPLETE — NO DIAGNOSTIC EXECUTED, NO P1 TRAFFIC.**
The shipping kernel contains `FoeGetAllEntries`, but the shipping system does **not**
expose a usable userspace interface to it. There is no device node, no udev rule and no
shipped utility that opens the character device or issues the get-all ioctl. The interface
also has no buffer bounds check, no `copy_to_user`/`access_ok`, and no synchronization with
the PPE.

The first hardware-state observation therefore requires a new, root-only, read-only helper
and a temporary device node under a separate R3 authorization. It cannot be performed with
an existing shipping command.

## 1. Sources inspected

| Source | Use |
|---|---|
| `kernel_e50_v3rc9` GPL tree, `net/nat/hw_nat` | shipping-lineage source |
| `kernel_e50` GPL tree, `net/nat/hw_nat` | matching reference source |
| shipping `.config` | table size, IPv6, accounting, binding and aging defaults |
| `kernel_e50_v3rc9/kernel/kernel/System.map` | symbol presence/absence |
| `ER-e50.v3.0.1.5862409.tar` → `squashfs.tmp` rootfs | device nodes, udev rules, userspace utilities |
| `docs/phase5a/evidence-index.md` | binary/source correspondence and build identity |

No vendor binary was executed. No router command was run for this qualification.

## 2. Exact kernel interface

### Character device

- Major: `220` (`HW_NAT_MAJOR`).
- Name: `hwnat0` (`HW_NAT_DEVNAME`).
- Registration: `register_chrdev(HW_NAT_MAJOR, HW_NAT_DEVNAME, &hw_nat_fops)` in
  `PpeRegIoctlHandler`, called from `PpeInitMod`.
- File operations: `unlocked_ioctl` only; no read/write handler.
- Shipping `System.map` contains `FoeGetAllEntries` (`0x8149c694`),
  `PpeRegIoctlHandler` (`0x8149d190`) and `HwNatIoctl` (`0x8149d444`).

### The node is not created by shipping

The source that would create the class device is compiled out:

```c
#if 0   //we cannot use GPL-only symbol
    hnat_class = class_create(THIS_MODULE, "hnat");
    class_device_create(hnat_class, NULL, MKDEV(220, 0), NULL, "hwnat0");
    ...
#endif
```

`ra_nat.c:4098-4104`. The block is compiled out. The driver has no other
`device_create`/`misc_register`/`cdev_add` node-creating path. The extracted rootfs
contains:

- no `/dev/hwnat0`;
- no udev rule for `hwnat`;
- no executable containing `hwnat0` or `/dev/hwnat` (macro identifiers do not survive
  compilation, so those were not used as a search criterion).

A root user could create a node manually (`mknod -m 600 /tmp/hwnat0 c 220 0`), but that is
a new system intervention, not an existing diagnostic. The running router's `/dev` was not
inspected under R0; a manually created node or private helper is not ruled out by this
shipping-rootfs evidence.

### ioctl ABI

- Command: `HW_NAT_GET_ALL_ENTRIES = 0x04` (`hwnat_ioctl.h:19`). This is a raw command
  number, not `_IOC`-encoded.
- Dispatch: `HwNatIoctl` switches on `cmd` and calls `FoeGetAllEntries(opt)`
  (`hwnat_ioctl.c:65-68`).
- Argument: a user pointer cast directly to `struct hwnat_args *`; there is no
  `copy_from_user`, `copy_to_user` or `access_ok` in the path.
- Header: `struct hwnat_args` is 12 bytes on the 32-bit o32 ABI:
  `debug:3`, `entry_state:2`, `result`, `entry_num:16`, `num_of_entries:16`,
  then `entries[0]`.
- Entry: `struct hwnat_tuple` is 120 bytes on the same ABI.
- Maximum result: `12 + 16,384 × 120 = 1,966,092` bytes.
- `entry_state`: 0 = invalid, 1 = unbind, 2 = bind, 3 = fin.
- State filtering is in the kernel (`entry->bfib1.state == opt->entry_state`). Packet-type
  filtering is not: the caller receives `pkt_type` and filters in userspace.
- `num_of_entries` is an output. The kernel does not use an input capacity value and does
  not bounds-check `count` against the caller's allocation.

The 12-byte and 120-byte sizes were checked with a 32-bit ABI compile of the exact
structures. The shipping kernel is MIPS o32 little-endian.

## 3. What the get-all path returns

`FoeGetAllEntries` walks all `FOE_4TB_SIZ = 16,384` entries (`foe_fdb.c:398-506`) and
copies a reconstructed `hwnat_tuple` for each entry whose **state** matches the request.

| Observation | Supported? | Detail |
|---|---|---|
| Aggregate FOE occupancy | **No direct count** | Must be derived by per-state scans; state 0 is unreliable as a free-slot count because the type checks still run on invalid entries. |
| Entry counts by state | **Yes, per state** | Call with state 1, 2 or 3 and count `num_of_entries`; each call is a full 16K scan. Counts cover recognized packet types only; unknown type values are skipped. |
| Entry counts by packet type | **Yes, userspace filter** | Count `pkt_type` in the returned tuples. |
| IPv6-specific entries | **Yes, userspace filter** | Types 1T/3T/5T/6RD are returned with their fields. |
| Individual IPv6 lookup keys | **Partial** | Addresses and ports are returned; 5T transport protocol/`udp` bit is **not** returned; 3T `prot` is returned; 1T returns destination only. |
| UNBIND entries | **Yes** | state 1. |
| BIND entries | **Yes** | state 2. |
| Hardware hit / accounting evidence | **No** | `hwnat_tuple` has no `pcnt`, timestamp, hit count or MIB value. `HW_NAT_GET_AC_CNT` is a separate per-accounting-group ioctl, not a per-entry hit observable. |
| Raw 80-byte entry | **No** | Fields are reconstructed into `hwnat_tuple`; the raw entry is not returned. |
| MAC/VLAN/PPPoE | **No** | The get-all path does not populate these tuple fields. |
| IPv6 flow-label value | **Partial** | Returned as raw `sport`/`dport` words plus the boolean `ipv6_flowlabel`; a 20-bit label is reconstructible as `((uint32_t)sport << 16 | dport) & 0xFFFFF` when the flag is 1. There is no decoded label field. |

### Operational limitations

- `hash_index` is set by the kernel loop to the scanned table slot (0–16,383). The returned
  array is compacted; array position is not the table index. Use the tuple's `hash_index`
  field for index continuity.
- The 5T `pkt_type` does not distinguish TCP from UDP, and the `udp` bit is not copied.
  P1 O3 can verify addresses and ports exactly, but cannot verify the transport protocol
  from this diagnostic alone.
- The caller cannot ask for aggregate counts only; the kernel copies every matching tuple
  (up to 1.9 MiB) to userspace. A helper can discard the keys and print only counts, but
  the copy still happens.
- The function does not lock the table and does not synchronize with PPE DMA writes. A
  snapshot can be torn, mixed across generations, or internally inconsistent. Two reads
  can disagree.
- `FoeGetAllEntries` itself does not write the FOE table, but the same character device
  exposes the whole ioctl surface: `0x03` dump entry (prints keys/MACs to the kernel log),
  `0x05` bind, `0x06` unbind, `0x07` invalidate, `0x08` debug level, `0x16` bind threshold
  (`PpeSetBindThreshold` register write), `0x17` entry limits, `0x18` rule sizes,
  `0x19`–`0x1D` keepalive/aging/VLAN configuration, and `0x20`/`0x21` multicast
  insert/delete. A device node exposes all of them to any opener with permission. The helper
  must issue only `0x04`, and the node must be root-only (0600).

## 4. Safety assessment

**The interface is not safe as a generic diagnostic.**

- **No bounds check.** The kernel writes up to 16,384 tuples regardless of the caller's
  buffer size. A correct caller must allocate the full 1,966,092 bytes. A short buffer is a
  kernel/user memory corruption risk.
- **No user-copy hardening.** The argument is dereferenced as a kernel pointer; there is no
  `access_ok` or `copy_to_user`. The ABI relies on the vendor kernel's user-address access
  behavior and is not a normal Linux ioctl contract.
- **No synchronization.** The FOE table is DMA-written by the PPE; the scan can race with
  creation, binding, aging and reuse.
- **Flow-data exposure.** State 1/2 returns source/destination addresses and ports. A BIND
  scan of production traffic is a production flow-table read. Only aggregate counts may be
  published; keys must never be printed, logged or committed.
- **Mutation surface.** The same device exposes the dump, bind/unbind/invalidate, debug,
  configuration and multicast commands listed above. A helper must use only 0x04; a node
  must not be world-accessible.

A root-only helper that allocates the maximum buffer, issues only 0x04, counts in memory
and prints only aggregates is the minimum responsible use. It is still a non-atomic
snapshot.

### Disclosure note

The device node is not created in shipping and the interface is root-only. This report
documents the ABI and safety limitations for the owner's lab; it does not provide an exploit.
Any further security testing or public advisory follows `SECURITY.md` and vendor
coordination.

## 5. Actual userspace callers

No shipped utility in the extracted rootfs invokes `FoeGetAllEntries`.

- `ubnt-hal hasHwnat` is a platform capability query (it uses the `PlatClient` symbols and
  is used by the offload configuration template); it is not a get-all caller and does not
  contain the `hwnat0` device string.
- `ubnt-adk` contains `/proc/mt7621/hw_nat` and `ipoffload-on/off`,
  `ip6offload-on/off`, `ipoffload-flush` and `ip6offload-flush` strings. Those are procfs
  controls, not the get-all ioctl.
- The `system offload hwnat` template writes `/proc/mt7621/hw_nat` (`echo 1`/`echo 0`);
  it does not open the character device.
- The rootfs contains no `/dev/hwnat0`, no udev rule and no executable with `hwnat0` or
  `/dev/hwnat`.

**Exact existing executable/invocation: none in the shipping rootfs.** The interface is
dormant by default. A private/manual binary on the running router was not inventoried;
R0 did not list `/dev` or process paths.

## 6. First hardware-state observation — minimum intervention

### Objective

Obtain bounded aggregate evidence, with no traffic:

- counts of entries in UNBIND and BIND state;
- counts by `pkt_type`, including IPv6 1T/3T/5T/6RD;
- whether any IPv6 3T or 5T state exists;
- whether the get-all call succeeds, and how stable two snapshots are.

Do not dump or publish addresses, ports, MACs or individual flow keys.

### Minimum intervention (requires separate R3 authorization)

1. Build a static MIPS32r2/o32 read-only helper with two modes:
   - **aggregate mode** for the first observation: opens the `hwnat0` character device;
     allocates `1,966,092` bytes and zeroes it; sets only `entry_state` (1 or 2), leaving
     `debug`, `entry_num` and `num_of_entries` zero; issues exactly
     `ioctl(fd, 0x04, &args)`; reads `args.result` and `args.num_of_entries`; counts
     `pkt_type` and IPv6 type values in memory; prints only counts, result and snapshot
     time; never addresses, ports, hash indices or raw tuples; zeroes the buffer before
     free.
   - **controlled-match mode** for P1: the same full-buffer read, but compares each returned
     tuple against one controlled ingress key in memory and prints only match metadata
     (matched/not matched, `hash_index`, `pkt_type`, state, field-equality bitmask, match
     count). It never prints keys or non-matching entries. The 5T transport protocol is
     marked unverified because the tuple does not return it.
2. Create a temporary root-only node on the router:
   `mknod -m 600 /tmp/hwnat0 c 220 0`.
3. Run the helper for state 1 and state 2, twice each, separated by a short interval.
4. Remove the helper and node; no configuration, FOE or register write.

Proposed lab-only command sequence (not executed, not authorized):

```text
mknod -m 600 /tmp/hwnat0 c 220 0
/tmp/fa_foe_counts 1
/tmp/fa_foe_counts 2
/tmp/fa_foe_counts 1
/tmp/fa_foe_counts 2
rm -f /tmp/hwnat0 /tmp/fa_foe_counts
```

The helper must not issue any other ioctl. The node and helper are new userspace
interventions; they are not covered by the completed R0 grant and must not be deployed
without R3 admission.

### Expected output shape

```text
state=1 result=0 entries=N
  pkt_type=...
  ipv6_1t=... ipv6_3t=... ipv6_5t=... ipv6_6rd=...
state=2 result=0 entries=M
  ...
snapshot_delta=...
```

If `result=2` (`HWNAT_ENTRY_NOT_FOUND`), there is no recognized-type entry in that state. If
the two snapshots differ, both are reported and the result is marked non-atomic. If the
node/helper cannot be deployed, the observation is blocked; there is no alternative shipped
access method.

### 6.1 Controlled-match mode for P1

The first observation is aggregate and no-traffic. P1 additionally needs to know whether the
controlled TCP/UDP key appears in state 1 and state 2. The same helper, in controlled-match
mode, scans the full table in memory and compares each tuple with the controlled ingress key
(source address, destination address, source port, destination port and packet type). It
prints only:

```text
state=1 matched=0/1 matches=N hash_index=... pkt_type=... equality=0x...
state=2 matched=0/1 matches=N hash_index=... pkt_type=... equality=0x...
```

It must not print any address, port, MAC, unrelated hash index or non-matching tuple. The
5T transport protocol is not returned by the diagnostic; it is marked unverified rather
than inferred. The helper must not issue any ioctl other than 0x04 and must not fall back to
a full dump on failure.

## 7. P1 implications

P1's O2–O5 evidence requires the get-all observation. Since the interface is not exposed,
**P1 is blocked on the R3 helper/node admission**. A traffic-only P1 run under R1 could
provide O0/O1 delivery only; it would not answer the hardware-created-entry, key, binding or
hit questions and should not be presented as the P1 lifecycle experiment.

The first P1 execution remains two flows:

1. one native IPv6 TCP flow;
2. one native IPv6 UDP flow.

Use distinct known lookup keys, independent reception evidence and the shipping binding
configuration. Do not change the binding threshold. Do not disable IPv4. Expand to the
six-flow matrix only after O0–O5 works for the first two flows.

The shipping `.config` has `CONFIG_RA_HW_NAT_BINDING_THRESHOLD=30`,
`CONFIG_RA_HW_NAT_UNB_DLTA=3`, `CONFIG_RA_HW_NAT_TCP_DLTA=5`,
`CONFIG_RA_HW_NAT_UDP_DLTA=5` and `CONFIG_RA_HW_NAT_FIN_DLTA=5`. These are compile-time
defaults, not a runtime measurement. The actual `PPE_BIND_LMT_0`/`PPE_BIND_LMT_1` values
must be recorded under R3; do not assume 30 and do not change them. If the runtime values
are not readable, record the observed packet count at `HIT_UNBIND_RATE_REACH`.

The get-all diagnostic cannot return a decoded flow-label value. In FLAB mode the 32-bit
`sport`/`dport` words are the label storage, so a label is reconstructible from those raw
words when `ipv6_flowlabel=1`; whether that is the lookup match semantics remains the P3
question. P1 O3 can require exact address/port equality and packet-type equality; it cannot
require exact 5T protocol equality from this diagnostic. If raw bytes or the 5T protocol are
required, a lab-only raw-entry snapshot is a separate instrumentation proposal.

## 8. P2 implications

No P1 execution has occurred, so there are no actual `IPV6_3T_ROUTE` findings to incorporate.
P2 remains the prepared specification in `docs/phase5b/p2-ipv6-three-tuple.md`; it is not
admitted and is not executed. The get-all diagnostic can count 3T entries and return
address/`prot` fields if they exist, but it cannot itself create them or prove forwarding.

## 9. Smallest next intervention and owner action

The smallest next intervention is **not** another readiness document. It is:

1. **Authorize R3** for the lab-only, root-only, read-only FOE count helper and temporary
   device node described above, with aggregate-only output.
2. **Authorize the P1 isolated path**, or provide an existing isolated native IPv6 path.
   The existing H4/H5 lab VXLAN is an overlay, not a native IPv6 path, and is not a
   substitute. A production VLAN alone is not assumed sufficient.
3. After the R3 observation is admitted and the topology is approved, record the R1 window
   for the two-flow P1 first execution.

If the R3 helper/node is not authorized, P1 and P2 stop at this boundary. Do not invent an
alternative access method and do not deploy the helper without admission.

## 10. Evidence and limitations

- All findings are source-, binary-symbol- and rootfs-derived; no router command was run.
- `System.map` symbol addresses: `FoeGetAllEntries` `0x8149c694`,
  `PpeRegIoctlHandler` `0x8149d190`, `HwNatIoctl` `0x8149d444`.
- The node-creating block is `#if 0`; the driver has no other device-node path.
- The chrdev major is registered by the same init path that created the `/proc/mt7621/hw_nat`
  file observed in R0; `mknod c 220 0` should therefore bind. This does not prove a node
  currently exists.
- The ABI sizes are verified by a 32-bit compile of the exact structures, not by a target
  execution.
- The get-all path has no buffer bounds check, no user-copy hardening and no table lock.
- No actual FOE entry, IPv6 key, state count or hit counter has been observed. The first
  actual observation remains pending R3 admission.
