# Offline IPv6 FOE prototype

## What was built

`tools/shipping_foe.py` is a distinct, versioned codec for the shipping 80-byte
`CONFIG_HNAT_V2` entry. It is an analysis/representation tool, not a driver:

- no MMIO, DMA, `/dev/mem`, netlink, socket or module-loading backend;
- no table writer;
- no vendor binary execution;
- no hardware access of any kind.

It does not modify the existing `tools/foe_codec.py` assumptions. The historical
64-byte vendor, upstream `mtk-v1-80` and upstream IPv6 formats remain separate.

## Encoded formats

| Item | Value |
|---|---|
| Entry size | 80 bytes |
| Table entries | 16,384 |
| Table bytes | 1,310,720 (0x140000) |
| IPv6 3T body | SIP[16] at 0x04, DIP[16] at 0x14, `prot` at 0x24 |
| IPv6 5T body | SIP[16] at 0x04, DIP[16] at 0x14, `dport` at 0x24, `sport` at 0x26 |
| Info block 1 | `pkt_type` bits 25–27, `state` bits 28–29, `udp` bit 30, `sta` bit 31; bind/unbind views |
| L2 tail | VLAN1/EtherType at 0x3c, split DMAC, VLAN2, split SMAC, PPPoE at 0x4c |
| Reservation | 7 indices per 128-entry block: `{12,25,38,51,76,89,102}` |

The codec reproduces the source's `ntohl(s6_addr32[i])` word pattern on a
little-endian MIPS host. It does not claim that the PPE physically interprets those
words as IPv6 addresses; that is a lab question.

## CLI

```
python tools/shipping_foe.py layout
python tools/shipping_foe.py encode --type 5t \
  --sip 2001:db8::1 --dip 2001:db8::2 --sport 12345 --dport 443
python tools/shipping_foe.py decode <160-hex-digit-entry>
```

## Tests

`tests/test_shipping_foe.py` covers:

- constants and table geometry;
- the exact reservation list and its 128-entry periodicity;
- 200 random IPv6 5T roundtrips;
- 200 random IPv6 3T roundtrips;
- bitfield positions for type/state/udp/sta;
- the source-derived address-word byte order;
- the unbind information-block view;
- rejection of non-IPv6 types and wrong-sized entries.

## Experiment proposal (not executed)

**Objective.** Determine whether the PPE creates an IPv6 UNBIND entry with hardware-owned
lookup keys, whether those keys equal the controlled ingress tuple exactly, and whether the
CPU bind preserves them. The withdrawn CPU field-write patch is not part of this proposal.

**Platform.** A recoverable lab ER-X, not the production router. No production
configuration change.

**Steps (future, authorized lab only).**

1. Confirm the lab unit is recoverable and isolated, and record the kernel, firmware and
   table generation.
2. Enable HNAT with the normal `system offload hwnat enable` path.
3. Generate controlled IPv6 TCP and UDP flows between two lab hosts with known, distinct
   addresses and ports.
4. Read `/proc/mt7621/hw_nat` to confirm hooks are installed (R0).
5. Qualify the table diagnostic: establish whether it returns raw or decoded entries, its
   ioctl ABI and bounds, its state filter, and its consistency under concurrent PPE writes.
6. Capture the raw 80-byte UNBIND entry at `HIT_UNBIND_RATE_REACH` before the CPU bind and
   the BIND entry after `PpeSetEntryBind`, using the same entry index and generation.
7. Compare the observed key fields with the controlled ingress tuple for exact equality, not
   merely nonzero values.
8. Record independent hit evidence and the aging/invalidation disposition. If no hit
   evidence exists, report delivery only, not a hardware-path claim.

**Success criteria.** A hardware-created UNBIND entry exists; its key fields equal the
controlled ingress tuple exactly; the BIND entry preserves the same keys; the BIND entry is
used for forwarding with independent hit evidence.

**Falsification.** No hardware-created entry; a key mismatch; a key change at bind; a torn or
generation-mismatched snapshot; or no hit evidence. These are inconclusive or negative for the
specific model, not a justification for a CPU fill patch.

**Safety.** No live driver installation, no module load, no register/FOE/ACL write and no
production-router change is authorized in this phase. The codec is the only implemented
prototype.
