# Hardware-aware IPv6 addressing for fixed-width classifiers

**Scope:** Phase IV-B. Design hypothesis; no hardware claim and no address-plan deployment.
**Question:** Can structured IPv6 addresses let inexpensive fixed-width comparators express complex
service classifications?

## 1. Problem

A fixed-width pattern/mask comparator matches a small slice of a packet at a configurable offset.
It is not a general longest-prefix-match engine. A flat 128-bit IPv6 address offers no semantic
structure to such a comparator unless the operator imposes one.

## 2. Proposed address grammar

Within a controlled local prefix (documentation example `2001:db8:xxxx::/48`), reserve word-aligned
fields:

| Bits (within the /64) | Field | Purpose |
|---|---|---|
| 63:48 | `service` | Service/function class (e.g. transit, SID function, tenant) |
| 47:32 | `tenant` | Tenant/segment identifier |
| 31:16 | `instance` | Instance/queue/policy identifier |
| 15:0 | `reserved` | Host/instance bits; not used for classification |

Example:

```
/64 prefix: 2001:0db8:1000:0100
service:    0200  (bits 63:48)
tenant:     0300  (bits 47:32)
instance:   0400  (bits 31:16)
reserved:   0500  (bits 15:0)
```

The exact boundaries are a design choice. The requirement is that each semantic field is
word-aligned and matched by a 16-bit comparator at a known offset.

## 3. Classifier mapping

If the MT7530 ACL engine supports 16-bit pattern/mask rules at configurable word offsets (UNVERIFIED),
a rule could match:

- `service == 0x0200` with mask `0xffff`;
- `tenant == 0x0300` with mask `0xff00`;
- a combination of service+tenant via multiple rules and a defined precedence.

A prefix is approximated by a set of masked rules. This is not longest-prefix matching; the
precedence/combination semantics must be known before claiming correctness.

## 4. IPv6-native uses

| Use | Field | Potential (unverified) |
|---|---|---|
| SID function classification | `service` | Steer SRv6 functions without a full SID lookup |
| Tenant/service steering | `tenant` | Hardware policy classification |
| Queue/priority preselection | `instance` | Service differentiation candidate |
| Exception class | `service` | Send selected classes to CPU/PPE |

The address plan must not break routing, Neighbor Discovery, source-address selection, ingress
filtering or provider-assigned prefixes. It is only applicable within an administratively controlled
prefix; it is not a general Internet addressing scheme.

## 5. Verification requirements

1. Confirm the ACL comparator width, offsets, mask semantics, rule combination and action table.
2. Confirm which IPv6 header words the classifier can select (source/destination, extension headers,
   transport).
3. Build an offline rule/precedence model and test it against packet fixtures.
4. On a recoverable platform, a bounded R3/R4 classifier experiment with independent packet evidence;
   no live rule installation in Phase IV-B.
5. Verify that ordinary forwarding, ND and firewall policy are unaffected.

## 6. Verdict

**Hypothesis.** Structured IPv6 addresses can make fixed-width classification tractable, but the
benefit depends on unverified MT7530 ACL semantics. Do not deploy or claim a classifier capability
before the hardware model is established.
