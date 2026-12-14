# Evidence — D=10 local action callback map

**Source:** GitHub Actions artifact 16722836875, workflow run 49224363174; decoded-project-original.zip.

## Source-file SHA-256

| File | SHA-256 |
|---|---|
| b0/l.smali | aa6840500ca34b1874ea14fcc4c2c4ab277917871030b32f0326a0fe5a48d01d |
| b0/y.smali | e116912758c791358c1f184a677a7cbf122a9339e4cfe8d2d636a99b9681f714 |
| Z/c.smali | ae0ce04668d3d800d0815fb97c91ff74073fcdd15692545372be6ca85ccb4609 |
| Z/Y.smali | 449357c979e6031720e87d5dd6a46bdc652806d75dccd124fa0dde2004267858 |
| a0/a.smali | 6b1d39420b65a585bd983c5ec3746e274ab0ac11c31f4b5120a0a84c554c18b2 |
| a0/b.smali | 10e58bb269a7464dcbe18c8e111091a98fde87cab9b1f6ebf1558d164c9d16e4 |

## 1. D=10 local rows

- b0/l.t0(): 0x7D3 uses Z/Y.F0[0]; 0x7D4 uses Z/Y.F0[3]; 0x2B68 uses Z/Y.F2; 0x2B69 uses Z/Y.B3; 0x1AF37 uses Z/Y.F0[4] under its target/clan guard; 0x2EE4 is built from a Z/K record.
- Z/Y.F0 values include index 0 “Tantangan”, index 1 “Praktek”, index 2 “PK”, index 3 “Tambah teman”, index 4 “Undang clan”.
- Therefore 0x7D4 label is “Tambah teman”, not “Praktek”.

## 2. 7D3 and 7D4 wire bytes

**Z/c.smali:3040-3090** — 7D3 uses v4=0, v7=3, peerId; 7D4 uses v4=0, v6=0x7D0, peerId.

**a0/b.smali:5986-6055**, g0(BBI), constructs outer -0x3b (-59) and writes p1 byte, p2 byte, p3 int32. Java DataOutputStream.writeByte truncates 0x7D0 to 0xD0.

Thus:
- 7D3: [-59][0][3][peerId]
- 7D4: [-59][0][0xD0][peerId]

No inbound -59 branch is present in a0/a.n. M/a.V uses -0x59 (-89), not -0x3b (-59).

## 3. Berteman and Bertukar

- b0/l.t0() creates 0x2B68 “Berteman”; Z/c.d() dispatches it to a0/b.C(1, peerId); C(BI) sends outer -80 with byte 1 + int32 peerId.
- b0/l.t0() creates 0x2B69 “Bertukar”; Z/c.d() dispatches it to a0/b.R(0, peerId, -1, -1); R(BIBI) sends outer -86 with byte 0 + int32 peerId.

## 4. Clan invite dialog

- b0/l.t0() creates 0x1AF37 “Undang clan” under the observed target/clan guard.
- Z/c.d() dispatches it to a0/b.l(0, peerId, -1, -1), outer -57 byte 0 + peerId.
- Inbound -57 reads UTF text + two int32 values and calls b0/l.u(a,b,text).
- u() creates callbacks 0x2EE2 and 0x2EE3 with Yes/No labels.
- packed-switch base 0x2EE0 maps 0x2EE2 to subcmd 1 and 0x2EE3 to subcmd 2. Both serialize La/d.a and La/d.b, the two values supplied by the inbound packet.

## 5. Separate 2B1E death/respawn popup

- b0/l.h() and b0/y builders add 0x2B1E only under the observed y3 condition.
- Z/c.d() creates rows 1AF2D/E/F using Q0.
- Q0 includes “Darah habis”, “Kembali ke rumah”, and “Revive sekarang (1 gem)”.
- Dispatcher has no 1AF2D branch; 1AF2E sends outer -15; 1AF2F sends outer -16.
- This is separate from D=10 and from 1AF37 clan invite.
