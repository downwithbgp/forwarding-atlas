# IPv6 hardware-classification grammar and capability matrix

**Status:** Phase IV-B.1 candidate grammar. Offline only; no packet, register or classifier test.
**Scope:** What the recovered ACL model could express for IPv6, and what remains hypothetical,
unsupported or unresolved. This is a grammar under a working model, not a claim that MT7621
implements it.

## 1. Working model and assumptions

The RFC provides an offset type named `MT7530_ACL_IPV6_HEADER` (value 6). No inspected utility
exercises it. The grammar below assumes:

- offset type 6 anchors at the start of the fixed IPv6 header;
- `WORD_OFST` is a 16-bit word offset from that anchor (the utilities use 2-byte units for the MAC
  and IPv4 bases);
- one pattern entry compares one 16-bit word, with a 16-bit compare mask;
- the mask is AND-equality (`(word & mask) == pattern`);
- the pattern and mask are written in network-order 16-bit words.

Every assumption after the first is a model assumption, not a hardware fact. In particular, a /64
prefix does **not** necessarily cost exactly four patterns in the actual hardware: `CMP_SEL` might
select a wider comparison, the offset base might differ, or the parser might normalize headers
before the ACL block.

## 2. IPv6 fixed-header word map

For an untagged IPv6 packet, relative to the IPv6 header start:

| Field | Bytes | 16-bit words | Candidate pattern |
|---|---:|---:|---|
| Version / traffic class / flow label | 0-3 | 0-1 | field-specific |
| Payload length | 4-5 | 2 | full 16-bit |
| Next header / hop limit | 6-7 | 3 | `0xff00` / `0x00ff` |
| Source address | 8-23 | 4-11 | prefix-dependent |
| Destination address | 24-39 | 12-19 | prefix-dependent |

Candidate encodings:

| Field | Pattern | Mask | Word(s) | Scope |
|---|---|---|---|---|
| EtherType `0x86dd` | `0x86dd` | `0xffff` | MAC header word 6 | source-implemented at the MAC base |
| IPv6 source /64 | four 16-bit words | `0xffff` each | 4-7 | hypothetical IPv6 base |
| IPv6 destination /64 | four 16-bit words | `0xffff` each | 12-15 | hypothetical IPv6 base |
| IPv6 source/destination /128 | eight words | `0xffff` each | 4-11 / 12-19 | hypothetical |
| Prefix not a multiple of 16 | boundary word | partial mask | last prefix word | hypothetical |
| Next header | `nh << 8` | `0xff00` | 3 | source-defined, utility-untested |
| Traffic class | `tc << 4` | `0x0ff0` | 0 | bit order unresolved |
| Flow label | high nibble / low 16 bits | `0x000f` / `0xffff` | 0 / 1 | bit order unresolved |
| Word-aligned service/tenant | administrative 16-bit value | `0xffff` | chosen fixed word | hypothetical |
| SID function | SID bits at a fixed address offset | prefix-dependent | chosen fixed word | hypothetical; classification only |

## 3. Frame-form capability matrix

| Frame form | Address/next-header fields | Transport/upper-layer fields | Verdict |
|---|---|---|---|
| Untagged IPv6 | Fixed-header words are reachable under the model | Only if the transport header is at a fixed offset and no extension header intervenes | **Hypothetical** for IPv6; the EtherType guard alone is source-implemented |
| Single VLAN tag | The MAC/IPv6 offset may shift by 4 bytes; whether the parser strips the tag before ACL is unknown | Same | **Unresolved** |
| Double VLAN tag | Two tags can shift the offset by 8 bytes; normalization unknown | Same | **Unresolved** |
| Extension headers | The fixed header's next-header field names the first extension header; address fields remain at fixed offsets | The upper-layer header is at a variable offset; there is no established extension-header traversal | **Unresolved**; a next-header guard matches the immediate field, not the final protocol |
| Fragmented IPv6 | The fixed header and addresses are still matchable; the next-header field is the Fragment header | Non-first fragments do not carry the transport header | **Hypothetical** for address classification; **unsupported** for transport-field classification |
| IPv6-in-IPv6 / 6in4 / tunnels | The outer IPv6 header is matchable if offset type 6 anchors there | The inner header offset depends on encapsulation; no recursive parser is established | **Unsupported/unresolved** for inner-header classification |
| SRv6 with SRH | The IPv6 destination address may hold the SID; the SRH may hold segment identities elsewhere | SRH parsing, endpoint behaviors and decapsulation are not established | **Classification only**; endpoint execution is **unsupported** |

A header-relative offset does not automatically handle every encapsulation or extension-header
combination. The matrix keeps those cases unresolved rather than assuming a recursive parser.

## 4. Classification versus SRv6 endpoint execution

- **Classification** means matching bits in an IPv6 address, next-header byte, traffic-class field,
  flow label or a word-aligned service identifier. The candidate ACL model can express such matches
  under the working assumptions.
- **SRv6 endpoint execution** means parsing an SRH, processing a SID, applying an endpoint behavior,
  decapsulating, or rewriting the outer header. There is no evidence that the ACL block performs any
  of that. A SID-function match is a classification, not SRv6 execution.
- If the SID is carried in the SRH rather than the IPv6 destination address, the fixed-header word
  map does not reach it; that case is unresolved.

## 5. Mask, byte order and boundary conditions

- **Mask polarity.** The utilities write `0xffff` in the upper half of `VAWD1` and the compare value
  in the lower half. The RFC writes the mask/selection entry to zero and presents that as an
  unconditional match; it does not write a compare mask. The model uses 1=compare, inferred from the
  utilities. The inverse polarity is not supported by the inspected examples.
- **Byte order.** The Ralink utility parses an IPv4 address into a host-order 32-bit value, then
  writes the high and low 16-bit halves at IP-header word offsets 8 and 9. That is consistent with
  network-order 16-bit words, but the IPv6 path is untested. Do not assume the same byte order for
  IPv6 extension headers or for the traffic-class/flow-label split without measurement.
- **Boundary masks.** A prefix such as /56 uses a full mask on three words and `0xff00` on the
  fourth. A prefix such as /60 uses `0xfff0`; the codec derives the mask from the prefix length.
- **Word-offset limit.** The 7-bit field covers 0-127 words (0-254 bytes). The IPv6 fixed header
  occupies words 0-19; source/destination addresses fit, but inner or deeply encapsulated headers
  may not.

## 6. What would falsify the grammar

1. The ACL offset type 6 anchors somewhere other than the IPv6 header start.
2. One pattern entry compares 32 bits, or `CMP_SEL` changes the word selection.
3. The parser strips or inserts VLAN tags before the ACL block, shifting the MAC/IPv6 base.
4. The hardware traverses extension headers or normalizes the transport header, changing the
   fixed-offset assumption.
5. Mask polarity or byte order differs from the utility's IPv4 examples.

Until those are measured, the IPv6 grammar is a **precise hypothesis**, not a capability claim.
