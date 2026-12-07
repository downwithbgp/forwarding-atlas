# Offload control path

## Configuration surface

`system offload hwnat enable` is implemented by
`opt/vyatta/share/vyatta-cfg/templates/system/offload/hwnat/node.def`. The update
action is:

```
echo 1 > /proc/mt7621/hw_nat
```

Disable writes `0`. The node's syntax check calls `ubnt-hal hasHwnat`; on ER-X this
gate passes. No vendor binary is executed by this analysis.

The `system offload ipv6` subtree exists, but every IPv6 node is gated by
`ubnt-hal hasAdk` and writes `/proc/cavium/...` (flow lifetime, cache flushing,
table size). Those nodes are for Cavium/ADK platforms, not the MT7621 ER-X. On ER-X,
`system offload ipv6 forwarding enable` fails the `hasAdk` validation. This is a
platform gate, not evidence that the MT7621 driver lacks IPv6 code.

## Kernel interface

`PpeInitMod` (0x8149bb88) runs at boot. Under `CONFIG_DTB_UBNT_ER` it:

1. Calls `SetGdmaFwd(0)` — GMAC forwards to CPU, not PPE.
2. Leaves `ra_sw_nat_hook_tx` and `ra_sw_nat_hook_rx` NULL.
3. Calls `proc_mkdir("mt7621", NULL)` and
   `proc_create("hw_nat", 0644, mt7621_dir, &hwnat_proc_fops)`.

The proc file operations are at `0x814f3458`:

| Operation | Function |
|---|---|
| `.open` | `hwnat_proc_open` 0x81499bc8 |
| `.read` | `seq_read` |
| `.llseek` | `seq_lseek` |
| `.write` | `hwnat_proc_write` 0x8149babc |
| `.release` | `single_release` |

`hwnat_proc_show` (source line 3993) prints `1\n` when both hooks are non-NULL and
`0\n` otherwise. It performs no hardware access.

## Enable and disable semantics

`hwnat_proc_write` accepts a one-character command:

- `'1'` (0x31):
  - sets `ra_sw_nat_hook_tx = PpeTxHandler`;
  - sets `ra_sw_nat_hook_rx = PpeRxHandler`;
  - calls `SetGdmaFwd(1)`;
  - calls `PpeSetFoeEbl(1)` through the PPE engine start path.
- any other byte:
  - calls `SetGdmaFwd(0)`;
  - clears both hook pointers;
  - `memset`s the 0x140000-byte FOE table to zero.

`SetGdmaFwd` (0x8149ba94) reads/writes `FE_GDMA1_FWD_CFG` at `0xbe100500`. Enable
sets bits `0x4444`; disable clears them under mask `0xffff8888`. This selects
GMAC -> PPE forwarding.

`PpeSetFoeEbl` (0x8149ba48) reads/writes `PPE_FLOW_SET` at `0xbe100e04`. On enable
it sets the IPv4 NAT/NAPT and the IPv6 3T/5T/6RD/DS-Lite flow bits; on disable it
clears them. The source's `BIT_IPV6_HASH_FLAB` (flow-label hashing) is deliberately
commented out.

## Hook invocation

The Ethernet driver calls the hooks for all frames:

- TX: `fe_start_xmit` locks `hwnat_mutex`, calls `ra_sw_nat_hook_tx(skb, 1)` and
  drops the skb if the hook returns 0. The hook is called without an IP-family test.
- RX: `fe_poll` calls `ra_sw_nat_hook_rx(skb)` after `eth_type_trans`; a 1 return
  continues to the stack, a 0 return forwards without `netif_rx`.

This is the reachability bridge: once `'1'` is written to `/proc/mt7621/hw_nat`,
IPv6 frames reach the same `PpeTxHandler` as IPv4 frames.

## Control-flow map

```
config.boot
  system offload hwnat enable
        |
        v
vyatta offload/hwnat/node.def
        |  echo 1
        v
/proc/mt7621/hw_nat  (hwnat_proc_write)
        |
        +--> ra_sw_nat_hook_tx = PpeTxHandler
        +--> ra_sw_nat_hook_rx = PpeRxHandler
        +--> SetGdmaFwd(1)       [FE_GDMA1_FWD_CFG 0xbe100500]
        +--> PpeSetFoeEbl(1)     [PPE_FLOW_SET 0xbe100e04]
                    |
                    v
             PpeEngStart: 16K x 80B FOE table,
             PPE_FOE_CFG, PPE_FOE_BASE, hash seed,
             aging/keepalive registers
                    |
                    v
             fe_start_xmit / fe_poll
                    |
                    v
             PpeTxHandler -> PpeParseLayerInfo
                    |
                    v
             PpeFillInL2/L3/L4Info -> PpeSetEntryBind
                    |
                    v
             PPE/FOE hardware
```

## Confidence

The config-to-proc path is `SOURCE-CORRESPONDED` and `BINARY-OBSERVED`. The
hardware forwarding effect of `SetGdmaFwd` and `PpeSetFoeEbl` is inferred from the
source and register definitions; it was not physically executed.
