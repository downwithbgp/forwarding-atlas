# Literature review

**Status:** Phase I preliminary systematic review. Search completed 2026-12-06. No claim of
exhaustiveness or novelty is made.
**Bibliography:** [`references.bib`](references.bib) — 71 entries, each checked against a DOI, RFC
record or public source.
**Matrix:** [`matrix.csv`](matrix.csv) — 58 structured rows covering the most directly relevant
works.
**Search log:** [`search-log.md`](search-log.md).
**Gap analysis:** [`gap-analysis.md`](gap-analysis.md).

---

## 1. Purpose

This review asks what is already known about (a) characterising network devices from outside, (b)
learning stateful behaviour from queries, (c) inferring packet-classification and flow-table
behaviour, (d) measuring forwarding paths with defensible uncertainty, and (e) reproducing systems
research. It then asks whether any existing work closes the specific gap Forwarding Atlas proposes
to investigate.

The review is deliberately structured around **what each literature can and cannot establish**, not
around a list of citations. A paper that measures throughput does not answer a question about
flow-table eligibility. A paper that verifies a known model does not discover an unknown one.

## 2. Method

### 2.1 Sources

- **Standards:** RFC Editor and IETF Datatracker (BibTeX records fetched directly).
- **Scholarly metadata:** Crossref REST API, OpenAlex API, publisher landing pages and public PDFs
  where available.
- **Systems venues:** USENIX, ACM SIGCOMM/IMC/NSDI, IEEE/ACM journals and conferences, via metadata
  and public abstracts.
- **Public implementation sources:** Linux kernel source, OpenWrt, vendor documentation and
  datasheets (used primarily in the platform inventory; selected entries appear in the bibliography
  and [`primary-sources.md`](primary-sources.md)).

DBLP and Semantic Scholar were attempted but returned server errors or rate limits during the
search window. They were not relied upon for the final reference set. This is a coverage limitation,
not a claim that those indexes contain nothing relevant.

### 2.2 Inclusion criteria

A work was included if at least one of the following held:

1. it defines a measurement or benchmarking method for network devices;
2. it treats a network device or protocol as a black-box system to be characterised or learned;
3. it provides an active automata-learning algorithm or an application to network protocols;
4. it studies packet classification, flow-table hashing, occupancy or eviction;
5. it verifies or differentially tests forwarding behaviour;
6. it investigates hardware/software offload architecture or observability;
7. it provides a measurement-uncertainty, fingerprinting or tomography method relevant to external
   inference;
8. it provides reproducibility or artifact practices that the project should adopt.

### 2.3 Exclusion criteria

- Purely wireless, cellular, optical or application-layer work with no transferable inference or
  measurement method.
- Machine-learning intrusion detection, traffic classification or anomaly detection that does not
  characterise forwarding behaviour.
- Vendor marketing without a technical claim.
- Work that could not be verified from a primary or stable public source.

### 2.4 Verification

- Every DOI-backed entry in `references.bib` was fetched from a DOI resolver or Crossref with
  `application/x-bibtex` metadata; the citation key was normalised but the bibliographic fields were
  not invented.
- Every RFC entry was fetched from the IETF Datatracker BibTeX endpoint.
- USENIX papers without DOIs are cited with their public proceedings URLs.
- The matrix is cross-checked against the bibliography by `tests/test_literature.py` (implemented in
  the software phase).
- Where a metadata field could not be verified, the entry uses a note or omits the field rather than
  guessing.

One correction is worth recording: the initial brief listed **RFC 9004** among references that
might be read as SRv6 material. RFC 9004 is actually *Updates for the Back-to-Back Frame Benchmark in
RFC 2544*. It is retained as a benchmarking source. SRv6/SRH are covered by RFC 8754 and RFC 8986.
This is exactly the kind of error the verification step is meant to catch.

## 3. What the literatures establish

### 3.1 Benchmarking standards: rigorous performance, not behavioural inference

RFC 1242 defines terminology; RFC 2544 and RFC 2889 define throughput, latency, loss and
back-to-back tests; RFC 4814 highlights hash and stuffing effects; RFC 5180 adapts benchmarking to
IPv6; RFC 6815 warns that RFC 2544 traffic can harm production networks; RFC 9004 updates a
back-to-back procedure. These documents provide:

- a vocabulary for performance claims;
- repeatable test patterns and reporting expectations;
- the important insight that traffic patterns and hash distributions can change results;
- a safety warning that benchmarking is not a production activity.

They do **not** provide a method for inferring whether a packet took a hardware or software path,
which packet features determine eligibility, how long flow state persists, or how a configuration
change affects established state. They measure the device as a performance black box, not as a
stateful behavioural system.

### 3.2 Black-box and grey-box switch characterisation

OFLOPS (Rotsos et al., 2012) and its successors (Rotsos et al., 2014; Oudin et al., 2018) are the
closest methodological precedents. They use packet-level measurements to characterise OpenFlow
switch behaviour, including performance limitations and feature-dependent behaviour. They establish
that a switch can be treated as an experimental object and that measured behaviour can diverge from
nominal specifications.

Their focus, however, is OpenFlow-programmable switches with an exposed control plane. The
experimenter can install rules, read counters and vary the match/action space. Forwarding Atlas's
first specimen is an opaque commodity router whose acceleration rules are not exposed in the same
way. The question is not "does this OpenFlow switch implement the spec?" but "what eligibility and
state rules does this closed forwarding pipeline appear to follow?"

SwitchV (Dak Albab et al., 2022) is a strong example of differential switch validation: it compares
a switch against a P4 model and generates tests to expose discrepancies. It presupposes a model and
a programmable target. That is the inverse of the Forwarding Atlas problem, where the model is the
unknown.

Lumina (Yu et al., 2023) studies the micro-behaviour of hardware-offloaded network stacks with
instrumentation. It is valuable Track B evidence and a warning about observer effects, but it is not
a black-box method for an opaque router.

### 3.3 Active automata learning: mature algorithms, adjacent applications

The theory is mature. Angluin's L\* algorithm (1987) introduced learning from membership and
equivalence queries. Steffen et al. (2011) made the practical assumptions explicit. TTT (Isberner et
al., 2014), LearnLib (Raffelt et al., 2009), Mealy-machine learning (Aarts et al., 2013), I/O
automata (Aarts & Vaandrager, 2010), abstraction for infinite-state protocols (Aarts et al., 2015),
and timer extensions (Vaandrager et al., 2023; Bruyère et al., 2025) provide a toolbox for learning
stateful input/output behaviour.

Applications to network protocols exist: Aichernig et al. (2022) compare active and passive learning
for protocol implementations. Symbolic and register learning (Drews & D'Antoni, 2017; Isberner et
al., 2013; Dierl et al., 2024) addresses large or structured input domains. Most directly, Moeller
et al. (2025) learn symbolic NetKAT automata, bringing active learning into a network-semantics
setting.

What is missing is not the learning algorithm. It is the **measurement interface**: how to turn an
opaque forwarding device into a membership oracle with reliable resets, observable outputs,
calibrated time, controlled packet features and an explicit uncertainty model. The network-learning
papers generally assume a software system, a protocol implementation, a programmable data plane or a
symbolic model. They do not solve the physical measurement problem.

### 3.4 Packet classification and flow tables: design knowledge, not inference

The packet-classification literature (Taylor, 2005; Taylor & Turner, 2007; Qi et al., 2009;
Matoušek et al., 2022) explains the design space: trie-based, decision-tree, decomposition and
hardware-oriented classifiers, with trade-offs in memory, update cost and worst-case lookup. The
flow-table literature studies occupancy, eviction and hashing (Pagh & Rodler, 2004; Challa et al.,
2016). This literature is essential for generating candidate eligibility predicates and resource
models.

It does not, however, provide a method for inferring which classifier or table design a closed
device uses from external packets. It mostly assumes visibility into the rules, the table or the
implementation. The inference problem is the inverse problem.

### 3.5 Network verification: a model is assumed, not discovered

Header-space analysis (Kazemian et al., 2012), Libra (Zeng et al., 2014), Minesweeper (Beckett et
al., 2017) and Batfish-style configuration analysis (Fogel et al., 2023) are powerful because they
reason symbolically about all packets. They answer questions such as "can host A reach host B under
this configuration?" or "is there a forwarding loop?"

They assume a model of forwarding semantics. If the model is wrong, the verification result is
wrong. Forwarding Atlas asks how to obtain and validate that model for a device whose internal
semantics are not documented. The verification literature is a consumer of models, not a producer of
them from black-box observations.

### 3.6 Fingerprinting and tomography: external inference at a different granularity

Remote physical device fingerprinting (Kohno et al., 2005), TTL-based router signatures (Vanaubel et
al., 2013), SNMPv3 fingerprinting (Albakour et al., 2021) and network tomography (Castro et al.,
2004; Duffield, 2006) demonstrate that external observations can reveal properties that are not
directly visible. They establish the general feasibility of inverse inference under uncertainty.

Their targets are different: device identity, clock skew, coarse path characteristics or link-level
performance. They do not infer per-flow acceleration eligibility, flow-table lifecycle or
configuration-transition semantics. They are conceptual precedents, not direct solutions.

### 3.7 Measurement science and reproducibility: necessary, often missing

The IPPM framework (RFC 2330), one-way delay and loss metrics (RFC 7679, RFC 7680), delay-variation
guidance (RFC 5481), NTP (RFC 5905), one-way delay surveys (De Vito et al., 2008), IPDV uncertainty
(Angrisani et al., 2013) and the GUM (JCGM 100:2008) provide the vocabulary for measurement claims.
Reproducibility work (Collberg et al., 2014; Jimenez et al., 2015; Frachtenberg, 2022; ACM Artifact
Review and Badging) provides the artifact practices.

Network device characterisation papers often report performance numbers without a full uncertainty
budget, and without distinguishing device limits from measurement-host limits. Forwarding Atlas
treats this as a first-class gap: a path inference is only as good as the calibrated observation
that supports it.

### 3.8 Hardware offload: architecture and performance, mostly white-box

The offload literature covers programmable hardware flow offload (Deri et al., 2024), partial
offload of OpenFlow rules (Miano et al., 2017), measurement-driven flow selection for Open vSwitch
(Wu et al., 2022), automatic kernel offload with BPF (Shahinfar et al., 2023) and offloaded-stack
micro-behaviour (Yu et al., 2023). It explains why offload exists, what it can accelerate and what
constraints it imposes.

It generally assumes white-box access to the offload API, the rule set or the implementation. It
does not answer the black-box question: given only packets in and packets out, what does this
device accelerate, and under which conditions?

## 4. What is established, contested, and missing

### Established

- Standard performance benchmarking is well defined and reproducible when properly isolated.
- Active automata learning can recover finite-state models from queries under explicit assumptions.
- Packet classification and flow-table designs have well-studied trade-offs.
- Network verification can prove properties when a faithful model is available.
- External fingerprinting and tomography can infer some hidden properties under uncertainty.
- Measurement uncertainty and reproducibility practices are mature in adjacent fields.

### Contested or context-dependent

- Whether a latency difference reliably identifies a hardware path at low load.
- Whether a device's flow table is effectively finite for a given workload.
- Whether upstream Linux/OpenWrt behaviour predicts vendor firmware behaviour.
- Whether a learned finite-state model generalises beyond the training stimulus domain.
- How much observer effect is acceptable in instrumented inference.

### Missing (provisional)

- A reproducible method for treating an **opaque commodity router** as a stateful black-box system
  and inferring its **acceleration eligibility predicates**, **flow-table lifecycle** and
  **configuration-transition semantics** from external observations.
- A method that explicitly separates Track A, B and C evidence and reports when the tracks disagree.
- A method that reports **ambiguity and model misspecification** instead of forcing a path label.
- A measurement design that calibrates the observer and distinguishes device limits from
  measurement-host limits for this class of inference.
- A public artifact that makes such experiments reproducible and comparable across platforms.

## 5. Mapping to Forwarding Atlas questions

| Question | What the literature provides | What remains open |
|---|---|---|
| Q1: distinguish switching/accelerated/software | Benchmarking, OFLOPS, Lumina, software dataplane work | A calibrated, low-load and load-dependent discrimination method for an opaque router |
| Q2: infer eligibility predicates | Packet classification, offload architecture, NetKAT learning | Black-box inference of the predicate from packet features and state |
| Q3: model flow establishment/expiration | Mealy/timer learning, flow-table management | A measurement oracle for flow state and timeout under real timing |
| Q4: resource constraints/hashing | Cuckoo hashing, eviction, RFC 4814 | Inference of capacity/collision structure from external interference |
| Q5: protocol semantics vs implementation | RFC 8200/8754/8986, parser/classification literature | Differential stimulus design that separates semantic drops from offload declines |
| Q6: configuration transitions | Verification, configuration analysis | Prediction of established-state invalidation under real commits |
| Q7: unidentifiability | Learning theory, tomography, measurement uncertainty | A rigorous statement of what this instrumentation cannot identify |
| Q8: generalisation | Learning frameworks, switch testing | Portable schemas and methodology across platforms |
| Measurement validity | IPPM, GUM, reproducibility | A calibration and uncertainty budget for path inference |
| Model selection | Active learning, Bayesian design | Ambiguity reporting and discriminating-experiment selection for forwarding models |

## 6. Provisional gap statement

The searched literature contains mature methods for **performance benchmarking**, **stateful
software/protocol learning**, **packet-classification design**, **model-based verification** and
**coarse external inference**. It does not contain, in the searched corpus, a directly equivalent
study that:

1. treats an opaque commodity forwarding device as a stateful black-box system;
2. infers acceleration eligibility and flow-table lifecycle from external packet observations;
3. explicitly separates black-box, instrumented and source-derived evidence;
4. calibrates the observer and reports ambiguity/model misspecification; and
5. publishes a reproducible artifact for the method.

This is a **provisional research-gap hypothesis**, not a novelty claim. The absence of a directly
equivalent study in the searched corpus is not proof that none exists. The gap analysis in
[`gap-analysis.md`](gap-analysis.md) states what would falsify it and what would count as a
sufficient contribution even if the method turns out to be an integration of known techniques.

## 7. Limitations of this review

- The search is not exhaustive. DBLP and Semantic Scholar were unavailable during the search
  window; paywalled and non-English work is underrepresented.
- Some entries are cited from metadata and abstracts rather than full-text reading. The matrix
  distinguishes scope and relevance; it does not claim a full systematic-review-grade extraction.
- Vendor internal research, unpublished operational experience and grey literature are not covered.
- The author is not a neutral systematic-review team; selection and interpretation are subjective.
- The gap analysis may be falsified by a paper that was not indexed or not found.
- The bibliography includes public source code and vendor documentation in a separate
  [`primary-sources.md`](primary-sources.md); those sources are not peer-reviewed literature.

## 8. Conclusion

The literature gives Forwarding Atlas a strong methodological foundation but not a ready-made
answer. The most promising ingredients are active automata learning, switch-characterisation
measurement discipline, packet-classification/flow-table models, and measurement-uncertainty
practice. The missing ingredient is their combination into a reproducible, uncertainty-aware
inference method for an opaque commodity forwarding device.

That combination is the Phase I research hypothesis. It may prove less novel than expected, more
difficult than expected, or partly unidentifiable. Any of those outcomes is a legitimate research
result if it is reported honestly.
