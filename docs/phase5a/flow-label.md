# Dormant IPv6 flow-label mode

## Register and control bit

`BIT_IPV6_HASH_FLAB` is bit 18 of `PPE_FLOW_SET` in the shipping vendor
`frame_engine.h`. Under `CONFIG_HNAT_V2`, `PPE_FLOW_CFG`/`PPE_FLOW_SET` is
`RALINK_PPE_BASE + 0x204` = KSEG1 `0xbe100e04`; the non-V2 `PPE_BASE + 0x14` map is
not the shipping path. The header defines bit 18 as the IPv6 5T/6RD flow-label hash
selector and provides a read helper that tests the bit in `PPE_FLOW_SET`.

The source `PpeSetFoeEbl(1)` ORs `BIT_IPV4_DSL_EN | BIT_IPV6_6RD_EN |
BIT_IPV6_3T_ROUTE_EN | BIT_IPV6_5T_ROUTE_EN` and `BIT_IPV6_HASH_GREK`, but the
flow-label line is commented out. The historical `rt-n56u` `PpeSetFoeEbl` does the
same; its disable path explicitly clears the bit. The shipping binary's observed
`PPE_FLOW_SET` value `0x1a007700` has bit 18 clear **and bit 20 clear**; the source's
GREK line does not match the observed value, and the high `0x1a000000` bits are not in
the HNAT_V2 flow-set map. **Shipping EdgeOS 3.0.1 does not enable the flow-label
mode; the exact GREK/high-bit mapping is unresolved.**

## What the mode changes

The source comment is explicit: for IPv6 **5-tuple and 6RD** flows, use the flow
label instead of the transport source/destination ports **as the HASH input**. The
5-tuple entry's 32-bit port field is the same storage used by the diagnostic code:

- `IS_IPV6_FLAB_EBL() == 0`: dump prints `sport` and `dport`.
- `IS_IPV6_FLAB_EBL() == 1`: dump prints
  `((sport << 16) | dport) & 0xFFFFF` as the flow label.
- `FoeGetAllEntries`/`hwnat_ioctl` exports an `ipv6_flowlabel` flag and the same
  field values.

This establishes a **hash-input selector** and a diagnostic field reinterpretation.
It does **not** establish that the hardware replaces the lookup-key match with the
flow label. The hardware could use the flow label only for hash selection while still
matching transport ports, or it could store/match the 20-bit label in the same field.
That distinction is unresolved and requires physical observation.

## Interaction with GRE-key hashing

`BIT_IPV6_HASH_GREK` (bit 20) adds the GRE key to the hash for **IPv6 3-tuple**
flows. `BIT_IPV6_HASH_FLAB` applies to **IPv6 5-tuple and 6RD**. They are different
packet-type selectors and can coexist in the source; the shipping build enables GREK
and disables FLAB. No source evidence shows a conflict when both are set, but the
silicon interaction is unverified.

## What it does not establish

- It is not a parser mode that makes arbitrary IPv6 packets 5-tuple eligible.
  The 5T/6RD path still depends on the hardware identifying a 5-tuple/6RD packet;
  `IPV6_5T_6RD_WITHOUT_TCP_UDP` is a CPU exception reason.
- It does not enable transport-independent forwarding for ESP, extension headers,
  or arbitrary next headers.
- It does not prove MT7621 silicon support. The bit is defined in the MT7621 vendor
  header, but both the shipping and historical drivers leave it disabled; no
  physical test was performed.
- The 20-bit flow label is not a unique or trusted identifier. RFC 6437 defines the
  flow-label semantics; RFC 6438 discusses flow-label-based ECMP. A zero label, label
  reuse and untrusted labels can collapse or misclassify flows.

## Applications if the mode is real

- Flow-label-aware hashing/ECMP for IPv6 5-tuple and 6RD traffic.
- Service/tenant differentiation for flows that carry a meaningful label.
- Reduced dependence on transport ports **for hash selection**, not for eligibility.
- Possible interaction with encapsulated/6RD traffic where the outer flow label is
  meaningful; the inner/outer semantics must be established.

Do not claim SRv6 endpoint, VXLAN/EVPN, authentication, isolation or security
properties from this bit. A flow-label hash is not an SRv6 SID operation.

## Experiment (future, lab only)

1. Build a lab kernel with `BIT_IPV6_HASH_FLAB` enabled and GREK unchanged.
2. Generate controlled IPv6 TCP/UDP flows with distinct nonzero flow labels and
   identical address/port tuples; compare FOE index/assignment and hash distribution
   with the bit off.
3. Repeat with flow label zero and with colliding labels.
4. Dump the 5T/6RD entry before and after binding; determine whether the port field
   holds ports, the 20-bit label, or both under different modes.
5. Test 3T/GREK interaction and extension-header/ESP behavior.
6. Do not enable the bit on the production router; no live authorization is granted.

## Verdict

The mode is a **disabled, source-defined IPv6 hash selector** with a diagnostic
flow-label interpretation. Its silicon applicability and whether it changes lookup
matching are unresolved. It is a legitimate low-cost lab experiment, not an
established transport-independent forwarding capability.
