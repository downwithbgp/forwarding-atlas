# Resource-constrained IPv6 policy compilation

**Status:** Phase IV-B.1 transparent cost model. Offline only; no classifier installation.
**Implementation:** [`tools/acl_policy.py`](../../tools/acl_policy.py).
**Tests:** [`tests/test_acl_policy.py`](../../tests/test_acl_policy.py).

## 1. Provisional capacities

| Configuration | Pattern slots | Rule/mask slots | Action slots | Source |
|---|---:|---:|---:|---|
| MT7621 candidate | 64 | 32 | 32 | provisional MT7530-class utility figure; **unverified for MT7621** |
| MT7530 | 64 | 32 | 32 | utility help/index checks |
| MT7531 | 256 | 128 | 128 | utility help/index checks |
| Pattern-selection bitmap | 64 | - | - | recovered 64-bit utility entry; MT7531 selection unresolved |

The capacities are configuration inputs, not claims. The model reports a policy that exceeds them
as `fits=False` rather than hiding the overflow. The recovered utility encodes a 64-bit selection
entry; a rule that needs pattern index 64 or above is `encodable=False` under that entry even if the
nominal pattern table is larger. This is not a silicon limit: MT7531's bank/group selection or
multiple-mask mechanism is unresolved.

## 2. Cost model

A compiled policy counts:

- **patterns**: one 16-bit compare word per pattern entry (the working model);
- **rules**: one mask entry and one action entry per rule;
- **actions**: model-deduplicated action entries; hardware rule/action indices may be 1:1 (unresolved);
- **mask bits**: total pattern references across rule masks;
- **unique patterns referenced**: the shared working set.

Guards:

- EtherType `0x86dd` costs one pattern per distinct ingress-port map; it can be shared across every
  IPv6 rule that uses the same port map.
- A next-header guard costs one pattern per distinct port map; it classifies the immediate
  Next Header field, not an extension-header chain.
- A prefix costs one pattern per 16 bits of prefix length under the working model; a partial final
  word uses a partial mask.
- A word-aligned service/tenant identifier costs one pattern per distinct 16-bit value.
- A flow label costs two patterns (the 20-bit value spans two words).

## 3. Strategies

### 3.1 Independent full-prefix comparisons

Every rule allocates its own guard and prefix words. This is the simplest model and the least
resource-efficient. It is useful as the baseline.

### 3.2 Shared common-prefix patterns

Identical `(pattern, mask, offset type, word offset, port map, table-enable, cmp_sel)` tuples are
deduplicated. Common prefix words and the EtherType guard are shared; the varying tenant/service
word remains per-rule. The rule mask selects the shared patterns plus its own varying word.

### 3.3 Word-aligned service identifiers

The policy encodes the tenant/service in a fixed 16-bit word rather than matching a full /64 per
rule. The common prefix is shared and each service adds one pattern. This is the most efficient
strategy when the addressing plan is under administrative control.

### 3.4 Hierarchical policy factoring

A broad class rule matches the common prefix; specific service rules add the service word. This is
only viable if a broad rule does not shadow specific rules (first-match) or if the hardware combines
matching actions. The recovered sources do not establish either, so the model labels this strategy
**hypothetical**.

## 4. Worked examples

All counts below are produced by `tools/acl_policy.py` or by the same cost rules; they are model
counts, not hardware measurements.

### 4.1 Eight /64 tenants under a common /48

| Strategy | Patterns | Rules | Actions | Mask bits | Fits 64/32/32 |
|---|---:|---:|---:|---:|---|
| Independent | 40 | 8 | 8 | 40 | yes |
| Shared | 12 | 8 | 8 | 40 | yes |

Savings: **28 patterns (70%)**. Shared patterns: one EtherType guard, three common prefix words and
eight tenant words.

### 4.2 Sixteen /64 tenants

| Strategy | Patterns | Rules | Actions | Fits 64/32/32 |
|---|---:|---:|---:|---|
| Independent | 80 | 16 | 8 (model-deduplicated) | no (pattern overflow) |
| Shared | 20 | 16 | 8 (model-deduplicated) | yes |

Savings: **60 patterns (75%)**. The independent policy exceeds the provisional 64-pattern budget;
the shared policy fits. This is the concrete argument for common-prefix sharing. The action column is
optimistic: hardware may require one action entry per rule, in which case it is 16 for both rows.

### 4.3 Eight word-aligned services

Common /48 plus a 16-bit service word at destination word 15:

| Strategy | Patterns | Rules | Actions | Fits 64/32/32 |
|---|---:|---:|---:|---|
| Independent /64 per service | 40 | 8 | 8 | yes |
| Shared common prefix + service word | 12 | 8 | 8 | yes |

Savings: **28 patterns (70%)**. This is the same arithmetic as the tenant example, with the service
word explicitly carrying the tenant/service identity.

### 4.4 Eight traffic classes

| Strategy | Patterns | Rules | Fits 64/32/32 |
|---|---:|---:|---|
| Independent guard + class | 16 | 8 | yes |
| Shared guard + class patterns | 9 | 8 | yes |

Savings: **7 patterns (44%)**. Traffic-class bit order is unresolved; this is a model cost only.

### 4.5 Eight flow labels

| Strategy | Patterns | Rules | Fits 64/32/32 |
|---|---:|---:|---|
| Independent guard + two words | 24 | 8 | yes |
| Shared guard + label words | 17 | 8 | yes |

Savings: **7 patterns (29%)**. The 20-bit flow label spans two words; bit order is unresolved.

### 4.6 The MT7531 nominal-capacity trap

With 16 independent tenants and a 256/128/128 configuration:

- pattern count: 80 (fits 256);
- rules: 16 (fits 128);
- but the 13th rule references pattern index 64, and the recovered utility mask entry is 64 bits;
- the model reports `encodable=False` and `fits=False`.

The shared policy uses 20 patterns and every rule stays below index 64, so it fits. The lesson is
not "MT7531 has 256 usable patterns"; it is "the recovered 64-bit selection entry constrains how a
large pattern table can be referenced." The actual MT7531 mask-entry semantics for indices 64+ are
unresolved; bank/group selection must not be ruled out.

## 5. Labels

| Strategy | Label | Reason |
|---|---|---|
| EtherType guard, MAC-header offsets, 16-bit masked compare | source-supported | RFC + utility implementation |
| Shared pattern deduplication | hypothetical | Structure permits it; cross-rule sharing not demonstrated |
| IPv6 fixed-header offsets and prefix words | hypothetical | Offset type 6 is source-defined but utility-untested |
| Word-aligned service/tenant | hypothetical | Administrative encoding plus untested IPv6 base |
| Traffic class / flow label | unresolved | Bit order and field split not measured |
| Hierarchical factoring | hypothetical | Rule precedence/action combination unknown |
| Range policies | unsupported as a single pattern | No range field; multiple rules need precedence |

## 6. What would falsify the resource model

1. The comparator is wider than 16 bits, changing the per-word cost.
2. `CMP_SEL` selects a different word or width than assumed.
3. The IPv6 offset base moves with VLAN tags or extension headers.
4. Cross-rule pattern sharing is not actually allowed by the mask table.
5. The MT7621 pattern/rule/action capacities differ from 64/32/32.

Until then, the model is a transparent way to compare policy shapes, not a capacity claim. It is not
a P4 compiler and does not attempt general match-action compilation.
