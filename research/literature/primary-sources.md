# Primary sources

This page lists the standards, source-code artifacts and other primary sources used by Forwarding
Atlas, with stable identifiers and access dates. It is not a second bibliography; the machine-readable
bibliography is [`references.bib`](references.bib).

## 1. Standards and RFCs

| Identifier | Title | Why it matters | Link |
|---|---|---|---|
| RFC 1242 | Benchmarking Terminology for Network Interconnection Devices | Defines benchmarking vocabulary | <https://www.rfc-editor.org/rfc/rfc1242> |
| RFC 2544 | Benchmarking Methodology for Network Interconnect Devices | Baseline performance methodology | <https://www.rfc-editor.org/rfc/rfc2544> |
| RFC 2889 | Benchmarking Methodology for LAN Switching Devices | Switch-specific benchmarking | <https://www.rfc-editor.org/rfc/rfc2889> |
| RFC 4814 | Hash and Stuffing: Overlooked Factors in Network Device Benchmarking | Hash/traffic-pattern effects | <https://www.rfc-editor.org/rfc/rfc4814> |
| RFC 5180 | IPv6 Benchmarking Methodology for Network Interconnect Devices | IPv6 benchmarking | <https://www.rfc-editor.org/rfc/rfc5180> |
| RFC 6815 | Applicability Statement for RFC 2544: Use on Production Networks Considered Harmful | Safety boundary for benchmarking | <https://www.rfc-editor.org/rfc/rfc6815> |
| RFC 9004 | Updates for the Back-to-Back Frame Benchmark in RFC 2544 | Benchmarking update (not SRv6) | <https://www.rfc-editor.org/rfc/rfc9004> |
| RFC 2330 | Framework for IP Performance Metrics | Measurement framework | <https://www.rfc-editor.org/rfc/rfc2330> |
| RFC 7679 | A One-Way Delay Metric for IP Performance Metrics (IPPM) | Delay metric | <https://www.rfc-editor.org/rfc/rfc7679> |
| RFC 7680 | A One-Way Loss Metric for IP Performance Metrics (IPPM) | Loss metric | <https://www.rfc-editor.org/rfc/rfc7680> |
| RFC 5481 | Packet Delay Variation Applicability Statement | Delay variation | <https://www.rfc-editor.org/rfc/rfc5481> |
| RFC 5905 | Network Time Protocol Version 4 | Clock synchronization | <https://www.rfc-editor.org/rfc/rfc5905> |
| RFC 7011 | Specification of the IP Flow Information Export (IPFIX) Protocol | Observation/record vocabulary | <https://www.rfc-editor.org/rfc/rfc7011> |
| RFC 8200 | Internet Protocol, Version 6 (IPv6) Specification | IPv6 packet semantics | <https://www.rfc-editor.org/rfc/rfc8200> |
| RFC 8754 | IPv6 Segment Routing Header (SRH) | SRv6 header semantics | <https://www.rfc-editor.org/rfc/rfc8754> |
| RFC 8986 | Segment Routing over IPv6 (SRv6) Network Programming | SRv6 semantics | <https://www.rfc-editor.org/rfc/rfc8986> |
| RFC 4861 | Neighbor Discovery for IP version 6 (IPv6) | Neighbour state and control traffic | <https://www.rfc-editor.org/rfc/rfc4861> |
| RFC 4862 | IPv6 Stateless Address Autoconfiguration | Address configuration | <https://www.rfc-editor.org/rfc/rfc4862> |
| RFC 8415 | Dynamic Host Configuration Protocol for IPv6 (DHCPv6) | Address/prefix configuration | <https://www.rfc-editor.org/rfc/rfc8415> |
| RFC 9099 | Operational Security Considerations for IPv6 Networks | Operational safety context | <https://www.rfc-editor.org/rfc/rfc9099> |

All RFC links were checked on 2026-12-06. BibTeX records were fetched from the IETF Datatracker
BibTeX endpoint and included in `references.bib`.

## 2. Foundational papers and standards

| Work | Identifier | Why it matters |
|---|---|---|
| Angluin, *Learning regular sets from queries and counterexamples* | DOI 10.1016/0890-5401(87)90052-6 | L\* algorithm |
| Steffen, Howar & Merten, *Introduction to Active Automata Learning from a Practical Perspective* | DOI 10.1007/978-3-642-21455-4_8 | Practical assumptions and pitfalls |
| Isberner, Howar & Steffen, *The TTT Algorithm* | DOI 10.1007/978-3-319-11164-3_26 | Redundancy-free learning |
| Raffelt et al., *LearnLib* | DOI 10.1007/s10009-009-0111-8 | Learning framework |
| Aarts & Vaandrager, *Learning I/O Automata* | DOI 10.1007/978-3-642-15375-4_6 | Input/output learning |
| Aarts et al., *Generating models of infinite-state communication protocols* | DOI 10.1007/s10703-014-0216-x | Abstraction for infinite-state systems |
| Vaandrager, Ebrahimi & Bloem, *Learning Mealy machines with one timer* | DOI 10.1016/j.ic.2023.105013 | Timed Mealy learning |
| Bruyère et al., *Active Learning of Mealy Machines with Timers* | DOI 10.1007/978-3-032-05792-1_3 | Multi-timer learning |
| Aichernig, Muškardin & Pferscher, *Active vs. Passive* | DOI 10.4204/eptcs.371.1 | Active/passive comparison for protocols |
| Moeller et al., *Active Learning of Symbolic NetKAT Automata* | DOI 10.1145/3729295 | Network-specific symbolic learning |
| Drews & D'Antoni, *Learning Symbolic Automata* | DOI 10.1007/978-3-662-54577-5_10 | Symbolic input domains |
| Taylor, *Survey and taxonomy of packet classification techniques* | DOI 10.1145/1108956.1108958 | Packet classification design space |
| Taylor & Turner, *ClassBench* | DOI 10.1109/tnet.2007.893156 | Classification benchmark |
| Pagh & Rodler, *Cuckoo hashing* | DOI 10.1016/j.jalgor.2003.12.002 | Hash-table placement |
| Challa, Lee & Choo, *Intelligent eviction strategy for flow tables* | DOI 10.1109/netsoft.2016.7502427 | Flow-table eviction |
| Beckett et al., *A General Approach to Network Configuration Verification* | DOI 10.1145/3098822.3098834 | Model-based verification (Minesweeper) |
| Rotsos et al., *OFLOPS* | DOI 10.1007/978-3-642-28537-0_9 | Switch characterisation |
| Oudin et al., *OFLOPS-SUME and the Art of Switch Characterization* | DOI 10.1109/JSAC.2018.2871235 | Switch characterisation follow-up |
| Dak Albab et al., *SwitchV* | DOI 10.1145/3544216.3544220 | Differential switch validation |
| Yu et al., *Understanding the Micro-Behaviors of Hardware Offloaded Network Stacks with Lumina* | DOI 10.1145/3603269.3604837 | Offload observability |
| Deri, Cardigliano & Fusco, *Advancements in Traffic Processing Using Programmable Hardware Flow Offload* | DOI 10.1109/HPSR62440.2024.10635975 | Programmable offload |
| Kohno, Broido & Claffy, *Remote Physical Device Fingerprinting* | DOI 10.1109/SP.2005.18 | External fingerprinting |
| Castro et al., *Network Tomography: Recent Developments* | DOI 10.1214/088342304000000422 | External inference |
| Chaloner & Verdinelli, *Bayesian Experimental Design: A Review* | DOI 10.1214/ss/1177009939 | Experiment selection |
| MacKay, *Information-Based Objective Functions for Active Data Selection* | DOI 10.1162/neco.1992.4.4.590 | Information-gain selection |
| De Vito, Rapuano & Tomaciello, *One-Way Delay Measurement: State of the Art* | DOI 10.1109/TIM.2008.926052 | Delay measurement |
| Angrisani et al., *IP Packet Delay Variation measurements...* | DOI 10.1016/j.measurement.2013.03.007 | Measurement uncertainty |
| Jimenez et al., *The Role of Container Technology in Reproducible Computer Systems Research* | DOI 10.1109/IC2E.2015.75 | Reproducibility |
| Frachtenberg, *Research artifacts and citations in computer systems papers* | DOI 10.7717/peerj-cs.887 | Artifact practice |
| JCGM 100:2008 | GUM | Uncertainty framework |
| ACM Artifact Review and Badging 2.0 | ACM policy | Artifact review |

## 3. Platform sources

Platform-specific sources (MediaTek MT7621, Ubiquiti EdgeRouter X, EdgeOS, Linux drivers, OpenWrt
patches) are listed with version/commit identity and evidence labels in
[`../../platforms/mediatek/mt7621/sources.md`](../../platforms/mediatek/mt7621/sources.md). They are
kept there because their interpretation depends on the platform inventory, not on the general
literature review.

## 4. Source-access notes

- RFC text and BibTeX: IETF Datatracker, accessed 2026-12-06.
- DOI metadata: Crossref/DOI resolver, accessed 2026-12-06.
- USENIX papers: public proceedings pages, accessed 2026-12-06.
- Vendor and kernel sources: pinned versions/commits in the platform inventory.
- No paywalled full text was copied into this repository. Summaries are based on public abstracts,
  metadata and the author's reading of publicly available material where accessible.
