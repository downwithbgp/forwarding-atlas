# Identifiability results

**Status:** Synthetic, off-device evidence only. **No physical experiment has been performed.**
**Run date:** 2026-12-06
**Command:**

```bash
.venv/bin/python -m forwarding_atlas.cli identifiability --root .
```

Raw output: [`results/identifiability.json`](results/identifiability.json) and
[`results/identifiability.manifest.json`](results/identifiability.manifest.json). The definitions are
in [`../research/identifiability/README.md`](../research/identifiability/README.md).

**Experiment hash:** `9e50275292594ebe…`
**Result hash:** `1611fbaa87df6b71…`

76,940 sequences were executed in total. The run is reproducible and involves no learner and no
random sampling: it is an exhaustive search of each declared interface, so repeated runs are
identical rather than merely similar.

---

## 1. What was searched

Each pair is evaluated under a **defined interface** and, where declared, an **extended interface**
that deliberately adds stimuli or sequence length. The search is exhaustive over the finite space and
enumerates by increasing length, so the first distinction found is the shortest one.

The observation alphabet is `(outcome, egress_port, latency_bucket)`. Apparatus metadata
(`observer_id`, `note`, `uncertainty`, `path_class_source`) is projected away, so two devices cannot be
separated merely because they were instrumented differently. A test enforces this.

## 2. Pair 1: countdown vs timestamp expiry

**Verdict: unbounded equivalence.**

| | Countdown device | Timestamp device |
|---|---|---|
| Hidden state | `{flow → remaining ticks}`, no clock | `{flow → last-seen tick}` plus a clock |
| Expiry | eager, during `AdvanceTime` | lazy, on packet arrival |

| Interface | Alphabet | Max length | Space | Tested | Distinction |
|---|---:|---:|---:|---:|---|
| defined | 5 | 4 | 780 | 780 | none |
| extended | 9 | 5 | 66,429 | 66,429 | none |

The extended interface exercises three flows, time steps of 1, 2 and 4 ticks, both offload
directions and an explicit flush. No intervention separated the pair.

**Why failing to find a distinction is not the result.** A finite search cannot establish
equivalence. The claim rests on a state-mapping argument: mapping
`remaining = idle_ticks − (now − last_seen)` commutes with every stimulus, and the only residual
difference — *when* stale entries are physically removed — is unobservable because no stimulus reads
table contents. The search corroborates the argument; it does not replace it. The runner **refuses to
record an equivalence verdict without an argument**, and a test checks that refusal.

**Implication.** The internal representation of time is not architecturally identifiable from external
observations. A model reporting a countdown and one reporting timestamps are equally supported by the
evidence. "The device keeps a countdown" is an overclaim on this interface.

## 3. Pair 2: idle-only vs idle-plus-absolute timer

**Verdict: bounded equivalence.**

| | Idle-only device | Idle-plus-absolute device |
|---|---|---|
| Hidden state | `{flow → last-seen tick}` | `{flow → (created, last-seen)}` |
| Timers | idle expiry, 3 ticks | idle expiry 3 ticks + absolute lifetime 6 ticks |

| Interface | Alphabet | Max length | Space | Tested | Distinction |
|---|---:|---:|---:|---:|---|
| defined | 3 | 6 | 1,092 | 1,092 | none |
| extended | 3 | 8 | 9,840 | 1,639 | **length 7** |

The separating intervention is seven stimuli: send, advance 2, send, advance 2, send, advance 2,
send. It keeps one flow continuously active while its absolute age passes 6 ticks:

- idle-only: `software, —, hardware, —, hardware, —, hardware`
- idle-plus-absolute: `software, —, hardware, —, hardware, —, software`

The flow never idles for 3 ticks, so only the absolute timer can explain the fourth packet falling back
to software `.` The search stops at 1,639 of 9,840 sequences because the first distinction at length 7
is found before the space is exhausted.

**Implication.** This pair is the counterweight to pair 1. Equivalence under a declared interface is a
statement about the *experimental budget*, not about the devices. The same two devices that are
indistinguishable at length 6 are trivially separated at length 7. Any claim of the form "X and Y are
observationally equivalent" must therefore carry its interface, or it is unfalsifiable.

## 4. What this establishes and what it does not

**Establishes.**

- Two concrete, independently implemented device pairs with different hidden state.
- A machine-checkable interface definition and an exhaustive search procedure with a minimum-length
  guarantee.
- One genuine architectural non-identifiability result (time representation) with a proof, and one
  bounded-equivalence result (timer set) that shows the budget dependence directly.
- A guard against the most likely abuse: recording "equivalent" because a search happened to find
  nothing.

**Does not establish.**

- Any claim about the MT7621, EdgeOS or a production EdgeRouter X. These are synthetic devices.
- That pair 1 is equivalent on *every* conceivable interface. The argument covers interfaces that
  cannot observe internal table contents; an interface with, say, a counter-reading stimulus could
  break it — and that is exactly the kind of instrumentation the physical programme does not have.
- That the two axes explored (time representation, timer set) are the important ones. Table structure,
  hashing, queueing and contention are not yet represented as pairs.
- That real devices honour the reset assumption. The search resets between every trial; stale state
  surviving a flush would violate the independence assumption and could make two devices look
  equivalent when they are not.

## 5. Consequences for the physical programme

1. **Phrase results behaviourally.** Architectural identifiability fails for two natural
   implementations, so a physical report should state a behavioural model with a domain, not a
   mechanism.
2. **State the interface with every claim.** "Consistent with X on alphabet Σ up to length k" is
   checkable; "uses X" is not.
3. **Treat negative results as deliverables.** Pair 1 costs 66,429 executions and returns "cannot be
   distinguished" — that is a result about what the instrumentation can buy, and it is cheaper than
   the positive version.
4. **Test the reset assumption physically.** It is inherited silently by every identifiability claim.
