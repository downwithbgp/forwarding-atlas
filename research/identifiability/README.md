# Identifiability

**Status:** Formal research workstream. Synthetic evidence only. **No physical experiment has been
performed.**

This page fixes what "identifiable" means in this project, so that a claim of identifiability or
non-identifiability can be checked rather than asserted. The machine-checked form of these definitions
is [`../../src/forwarding_atlas/identifiability/interface.py`](../../src/forwarding_atlas/identifiability/interface.py);
the experiments are in [`../../src/forwarding_atlas/identifiability/pairs.py`](../../src/forwarding_atlas/identifiability/pairs.py)
and their results in [`../../analysis/identifiability-results.md`](../../analysis/identifiability-results.md).

## 1. The question

Given only external observations, which statements about a device are forced by the evidence, and
which are consistent with it but not determined by it?

Four achievements are commonly conflated. This project keeps them apart:

1. **Identifying a member of a predefined hypothesis class** — the device's behaviour is assumed to be
   representable in a chosen family, and the learner returns one member.
2. **Learning an observationally equivalent behavioural model** — the model predicts the same
   observations on the tested domain without claiming the device is built that way.
3. **Predicting previously unseen behaviour** — the model generalises beyond the stimuli used to
   build it.
4. **Identifying the actual physical implementation** — claims about mechanism, tables, counters or
   silicon blocks.

Achievement 1 does not imply 2; 2 does not imply 3; and none of 1–3 implies 4. Everything in this
workstream concerns 2 and 4, and specifically the gap between them.

## 2. Definitions

Let `D` be a device (a deterministic black box with a reset input), and let `Ω` be the set of
observations it can emit.

**Observable input alphabet (Σ).** The finite set of stimuli an experimenter may apply. In this
project a stimulus is one of `SendPacket(packet)`, `AdvanceTime(ticks)`, `SetOffload(enabled)`,
`FlushFlows()`. A concrete experiment declares its own finite `Σ`, for example
`{Send(A), Send(B), AdvanceTime(1), AdvanceTime(2), SetOffload(False)}`.

**Observable output alphabet (O).** The projection of an observation that the experimenter may read:
`(outcome, egress_port, latency_bucket)`. Apparatus metadata — `observer_id`, `note`, `uncertainty`,
`path_class_source` — is deliberately **excluded**, because two devices must not be distinguishable
merely because of how they were instrumented. `Observation` in the code carries that metadata; the
identifiability search projects it away by construction.

**Permitted intervention (σ).** A finite word over `Σ`, `σ ∈ Σ*`, applied after a reset. The
experimenter observes the whole output word `D(σ) ∈ O^|σ|`.

**Hidden state (H).** Everything about `D` that is not in `O`: table contents, timers, counters,
flags, internal representation and the order in which updates happen. Hidden state is what a
mechanism claim is about.

**Reset semantics.** `reset()` restores `D` to a designated initial hidden state `h₀`. The
identifiability search resets before every trial, so each trial is independent and the results do not
depend on trial ordering. This is a **modelling assumption**: a real device may retain state across
reset (a stale flow table entry, a warm ASIC cache), and that assumption is one of the things the
physical programme must test. A device whose reset is not total would break the search's
independence assumption and could appear equivalent to another device when it is not.

**Experimental interface (I).** The triple `(Σ, O, k)` where `k` is the maximum permitted sequence
length: the experimenter may present any word over `Σ` with `|σ| ≤ k`, and nothing longer. In code
this is `ExperimentalInterface`. Every claim below is relative to one of these.

**Observational equivalence under I.** `D₁ ≡_I D₂` iff `D₁(σ) = D₂(σ)` for every `σ ∈ Σ*` with
`|σ| ≤ k`.

**Behavioural identifiability.** A behavioural predicate `P` (one that refers only to input–output
behaviour) is behaviourally identifiable under `I` iff `P` has the same truth value for all devices
consistent with the observations. Behavioural predicates are usually identifiable by construction,
because they are defined on the very map the experimenter can see.

**Architectural identifiability.** A predicate `A` over hidden state — "the table is a hash table",
"expiry uses an absolute timestamp", "there is a second table" — is architecturally identifiable
under `I` iff `A` has the same truth value on **every** device observationally equivalent to the
device under test. This is strictly stronger than behavioural identifiability. If two devices with
different `A` are observationally equivalent, then `A` is **not** architecturally identifiable, and
no amount of inference can recover it from that interface.

**Finite experimental distinguishability.** `D₁` and `D₂` are distinguishable under `I` iff some
`σ ∈ Σ*` with `|σ| ≤ k` separates them; the shortest such `σ` is the cheapest discriminating
experiment. Indistinguishability under `I` is a statement about `I`, not proof of identity: enlarging
`k` or `Σ` can dissolve it.

The asymmetry matters. Distinguishability is established by exhibiting one intervention. Equivalence
is not established by failing to find one — a finite search can only corroborate it. Every equivalence
claim in this project therefore also carries an **argument**, and the runner refuses to record one
without it.

## 3. The pairs

Two pairs of synthetic devices were constructed. Each pair differs in hidden state; the question is
whether the difference is externally visible.

### Pair 1 — `countdown-vs-timestamp`

| | Device A (`CountdownExpiryDut`) | Device B (`TimestampExpiryDut`) |
|---|---|---|
| Hidden state | `{flow → remaining ticks}` + offload flag; **no clock** | `{flow → last-seen tick}` + a clock + offload flag |
| Expiry | eager: `AdvanceTime` decrements every entry and drops those reaching zero | lazy: a packet purges entries at least `idle_ticks` old |
| Update timing | state changes while time advances | state changes only when a packet arrives |

**Verdict: unbounded equivalence.** The pair agreed on all 780 interventions of the defined interface
and all 66,429 interventions of the extended interface, and a state-mapping argument shows no
intervention could separate them: mapping `remaining = idle_ticks − (now − last_seen)` commutes with
every stimulus, and the only difference — *when* stale entries are physically removed — is
unobservable because no stimulus reads table contents.

**Implication.** The internal representation of time is not architecturally identifiable from external
observations. A model that reports a countdown and a model that reports timestamps are equally
supported by the evidence. Reporting either as "the" mechanism is an overclaim.

### Pair 2 — `idle-vs-absolute-timer`

| | Device A (`IdleOnlyDut`) | Device B (`AbsoluteLifetimeDut`) |
|---|---|---|
| Hidden state | `{flow → last-seen tick}` | `{flow → (created, last-seen)}` |
| Timers | idle expiry, 3 ticks | idle expiry 3 ticks **plus** absolute lifetime 6 ticks |

**Verdict: bounded equivalence.** The pair agreed on all 1,092 interventions of the defined interface
(one flow, time steps of 1 and 2 ticks, `k = 6`) and separated at the shortest extension: a
7-stimulus word that keeps one flow continuously active past tick 6.

**Implication.** An equivalence that disappears when the experiment is extended is a statement about
the *experimental budget*, not about the devices. This is the concrete reason the project reports
"equivalent on this domain" rather than "equivalent", and the reason a held-out stimulus set is not
optional.

## 4. What follows for the physical programme

- **Behavioural equivalence is the realistic target.** Because architectural identifiability fails for
  at least two natural implementation differences, a physical result should be phrased as a
  behavioural model with a stated domain, not as a mechanism.
- **Interface must be stated with every claim.** "The ER-X does X" is incomplete; "on this alphabet,
  up to this sequence length, the ER-X is consistent with X and Y" is a claim that can be checked.
- **Negative results are first-class.** Showing that two mechanisms cannot be separated on an
  available interface is a result about what the instrumentation can buy, and it is cheaper to obtain
  than the positive version.
- **Reset assumptions need physical testing.** The search assumes `reset()` is total. Stale state
  surviving a flush or a configuration change would violate that, and the physical plan must test it
  explicitly rather than inherit the assumption.

## 5. Limits

- Both pairs are synthetic devices written by the project. That they are observationally equivalent is
  a statement about these implementations and these interfaces, not about any real device.
- The equivalence argument for pair 1 is a hand proof plus corroborating search; the search alone
  would not suffice, and the argument has been reviewed only by the project.
- The pairs cover two axes (time representation, timer set). Table structure, hashing, queueing and
  contention are not yet represented.
- No claim here transfers to the MT7621, EdgeOS or any production device.
