# MediaTek MT7621 platform

This directory contains the Phase I architectural inventory for the MediaTek MT7621 platform and the
Ubiquiti EdgeRouter X (ER-X) specimen.

**Status:** source-derived and documented only. No physical experiment has been performed on the
specimen. The production ER-X remains untouched.

## Start here

| Document | Purpose |
|---|---|
| [`architecture.md`](mt7621/architecture.md) | Layered architectural inventory with per-claim evidence labels |
| [`diagram.md`](mt7621/diagram.md) | Conceptual diagram with explicit uncertainty boundaries |
| [`sources.md`](mt7621/sources.md) | Pinned vendor, kernel and OpenWrt sources |
| [`open-questions.md`](mt7621/open-questions.md) | Platform questions that Phase II must resolve |

## Key distinctions

- The **embedded switch** and the **PPE flow-offload engine** are different blocks. A low-latency
  `eth1↔eth2` path may be switch fabric, not PPE.
- The **ER-X port topology is asymmetric**: OpenWrt's device tree models `eth0` as a direct GMAC and
  `eth1`–`eth4` through the embedded switch.
- The **mainline v6.12 PPE driver is not the EdgeOS 3.0.1 driver**. The v4.14.54 upstream tree does
  not contain the modern `mtk_ppe.c`; EdgeOS may carry vendor code that is not public here.
- A **path label** is a model variable, not a silicon attribution.
