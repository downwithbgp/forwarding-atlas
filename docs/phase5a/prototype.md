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

**Objective.** Determine whether the PPE accepts and matches a completed IPv6 5T entry,
and whether the missing L4 writes are the only barrier to native IPv6 5-tuple
hardware forwarding.

**Platform.** A recoverable lab ER-X, not the production router. No production
configuration change.

**Steps (future, authorized lab only).**

1. Confirm the lab unit is recoverable and isolated.
2. Enable HNAT with the normal `system offload hwnat enable` path or the proc write.
3. Generate controlled IPv6 TCP and UDP flows between two lab hosts.
4. Read `/proc/mt7621/hw_nat` to confirm hooks are installed (R0).
5. Use a lab-only, read-only FOE dump (not present in shipping; would require an
   instrumented build) to observe whether the 5T entry has zero ports.
6. Build an experimental driver with the IPv6 L4 fill and repeat.
7. Compare entry readback, hit/bind behavior, CPU utilization and forwarding path.

**Success criteria.** The completed 5T entry contains the expected ports, the PPE
reports a hit/bind for the flow, and traffic is forwarded without per-packet CPU
processing.

**Falsification.** The entry still has zero ports after the patch; the PPE does not
hit/bind; traffic falls back to CPU; or the hardware drops/misroutes the flow. Any of
these rejects the "incomplete software" explanation and points to a hardware or
firmware restriction.

**Safety.** No live driver installation, no module load, no register/FOE/ACL write and
no production-router change is authorized in this phase. The codec is the only
implemented prototype.
