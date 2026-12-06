# Glossary

Terms are defined for this project. Where a term has a broader meaning in networking or machine
learning, the project's working definition is stated explicitly.

| Term | Definition |
|---|---|
| **Accelerated path** | A forwarding mechanism whose externally observable behaviour differs from the baseline software path under matched conditions. The label does not prove which silicon block, if any, handled the packet. |
| **Active automata learning** | A family of methods that infer a state machine by querying a system with inputs and observing outputs, often using membership and equivalence queries. |
| **Ambiguity set** | The set of models or hypotheses consistent with all observations so far. An ambiguity set of size greater than one is an honest result, not a failure to be hidden. |
| **Black-box inference** | Inference that uses only externally observable inputs and outputs, without internal counters, registers, debug logs or source code as evidence. |
| **Control (negative)** | A stimulus or observation intended not to produce the effect under test, used to detect false positives, capture errors or leakage. |
| **Control (positive)** | A stimulus or observation intended to produce the effect under test, used to demonstrate that the measurement path can observe it. |
| **DUT** | Device under test. In Phase I, the synthetic DUT is a software article; the physical DUT is the production EdgeRouter X, which is not contacted. |
| **Eligibility predicate** | A predicate over packet, ingress, configuration and state that determines whether a packet or flow is eligible for an accelerated path. |
| **Evidence track** | One of three separated investigation modes: A (black-box), B (instrumented), C (implementation archaeology). |
| **Flow** | A set of packets the device treats as sharing forwarding state, provisionally identified by a stated key. The true key is a hypothesis. |
| **Flow table** | A finite state structure that maps flow keys to forwarding actions or metadata. Its size, associativity, hash function and eviction policy may be unknown. |
| **Forwarding behaviour** | The externally observable relationship between a packet stimulus, ingress, configuration, history and time, and the resulting outputs, drops, transformations and timing. |
| **Hardware offload** | A broad term for handing forwarding work to a hardware engine. It is not a single mechanism and should be qualified (for example, "flow-based IPv6 routing offload"). |
| **Hypothesis** | A falsifiable statement about behaviour, with a stated observation that would count against it. |
| **Implementation archaeology** | The study of public source code, patches, documentation and version history to generate or constrain hypotheses about a system. |
| **Mealy machine** | A finite-state machine whose output depends on the current state and the input. Used here as an abstract behavioural model, not as a claim about the device's physical structure. |
| **Measurement uncertainty** | The range within which a measured quantity is believed to lie, including statistical and systematic contributions. |
| **Model** | A mathematical object mapping histories and stimuli to predicted observations with uncertainty. |
| **Model misspecification** | The situation in which the true system is not representable by the chosen model family. A good inference method should detect this rather than return a confident wrong answer. |
| **Observer effect** | A change in the system's behaviour caused by the measurement apparatus or the act of observation. |
| **Path class** | A discrete label assigned to an observation (for example, accelerated, software, drop, unknown) by a model or classifier. It is not a physical location. |
| **PPE** | Packet Processing Engine. A MediaTek term used in public Linux driver code; its exact boundaries and capabilities must be established from sources, not assumed. |
| **Predictive equivalence** | Two models produce the same predictions on the tested domain. It is not proof of physical identity. |
| **Pre-registration** | Freezing a hypothesis, stimuli, controls, analysis and stopping conditions before execution, with a timestamp and commit hash. |
| **Run manifest** | A machine-readable record of the code, environment, experiment, seed and result hashes for a run. |
| **Synthetic DUT** | A deterministic software device with hidden rules, used to test the inference methodology. It is not a model of the MT7621. |
| **Track A / B / C** | See evidence track. |
| **Unidentifiability** | A property that cannot be determined from the available observations, even with unlimited repetitions, because the observation map is not injective or the property is outside the observable domain. |
| **Unknown observation** | An explicitly modelled failure to observe an outcome. It is not treated as a negative outcome. |
| **Version space** | The set of hypotheses consistent with the observations. The rule learner reports a version space when it cannot identify a unique hypothesis. |
