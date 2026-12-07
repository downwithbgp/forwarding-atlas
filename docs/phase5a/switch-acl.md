# Shipping switch/ACL interface

## Kernel switch driver

The shipping kernel contains the MT7530 switch driver. The relevant functions are:

| Function | Address | Role |
|---|---:|---|
| `mt7530_vtcr` | `0x81332a4c` | VTCR command write + busy poll |
| `mt7530_w32` | `0x81332514` | indirect register write |
| `mt7530_r32` | `0x81332610` | indirect register read |
| `mt7530_mdio_w32` | `0x81338904` | MDIO register write |
| `mt7530_mdio_r32` | `0x81338a28` | MDIO register read |
| `fe_do_ioctl` | `0x81334008` | Ethernet ioctl surface |
| `sw_ioctl` | `0x81332268` | switch ioctl helper |

`mt7530_vtcr` writes `REG_ESW_VLAN_VTCR` (0x90) with bit 31 and the command/value,
then polls the same register up to 20 times with `udelay(1000)`. It contains **no
VTCR-specific mutex or spinlock**. `mt7530_w32/r32` reach `mdiobus_write/read`, which
lock the MDIO bus per access; the write-then-poll sequence is therefore not atomic
against another VTCR user.

The vendor source has the same structure: `mt7530_vtcr` has no lock. Shipping did not
add one.

## Userspace ioctl path

`fe_do_ioctl` is compiled with `CONFIG_NET_REALTEK_RTL8367_PLUGIN=y` and
`CONFIG_NET_MEDIATEK_SOC=y`. It handles:

- `RAETH_MII_READ` / `RAETH_MII_WRITE` (0x89F3/0x89F4): copy a `ra_mii_ioctl_data`
  structure and call `mt7530_mdio_r32/w32`.
- `RAETH_SW_IOCTL` (0x89F0): copy `ra_switch_ioctl_data`, call `sw_ioctl`, copy back.

For `RAETH_MII_WRITE` to register 0x90 (VTCR), the kernel polls bit 31 up to 20 times
with `usleep_range(1000, 1100)` and prints `ACL table busy - timeout` on failure. The
string is present in the shipping vmlinux, so this path is built, not dead source.

The `/sbin/switch` utility uses a socket plus `ioctl` (strings: `socket`, `ioctl`,
`Open socket failed`) and exposes:

- `acl etype add [ethtype] [portmap]` — drop by EtherType;
- `acl dip add/modify/meter/trtcm [dip] [portmap] ...` — IPv4 destination-address
  drop/rate-limit;
- `acl port add [sport] [portmap]` — drop by source port;
- `acl L4 add [2bytes] [portmap]` — drop by L4 payload;
- `table`, `vlan`, `reg r/w/d`, `phy`, `mii` commands.

These are direct MT7530 ACL/VTCR operations, not a policy engine.

## HNAT ACL policy is not built

The Makefile in `net/nat/hw_nat` includes `acl_policy.o`, `acl_ioctl.o`,
`ac_policy.o`, `ac_ioctl.o`, `mtr_policy.o` and `mtr_ioctl.o` only when
`CONFIG_HNAT_V2` is **not** set. The shipping config has `CONFIG_HNAT_V2=y`, so the
HNAT pre/post ACL, accounting and meter policy engines are absent from the shipping
kernel. The only ACL surface is the userspace MT7530 utility plus the MII/switch
ioctl path.

## IPv6 ACL exposure

The shipping `/sbin/switch` ACL commands expose IPv4 DIP/SIP, EtherType and L4
payload matching. No IPv6-address or IPv6-next-header ACL command is evident in the
utility strings. The MT7530 ACL grammar documented in Phase IV includes an
IPv6-header offset type, but the shipping utility does not exercise it. Therefore the
shipping software does **not** establish an operational IPv6 ACL policy path; it
establishes only that the VTCR/indirect table access and the IPv4-oriented utility are
present.

## Locking and risk

- VTCR command and poll are not protected by a dedicated lock.
- Each MDIO access is bus-locked, but a command/read pair can interleave with another
  user.
- Any ACL table read or write is write-risk because the shared VTCR register is the
  command interface.
- The shipping utility's `reg w`, `acl ...`, `table clear` and `vlan set` commands are
  R3-class; `table dump`, `reg r`, `phy` and `mii` reads are still indirect-table or
  shared-register operations and remain outside R0 authorization.

No switch utility was executed and no VTCR access was performed.
