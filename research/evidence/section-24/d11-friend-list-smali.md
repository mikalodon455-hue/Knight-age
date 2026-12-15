# Evidence — outer -80 D11 friends list

**Artifact:** GitHub Actions artifact 16726140042, workflow run 49224363174.  
**Source archive:** `decoded-project-original.zip`.  
**Cross-check:** corresponding D11 files in `decoded-project-optimized.zip`.

## Source-file SHA-256 (original decoded tree)

| File | SHA-256 |
|---|---|
| a0/a.smali | 6b1d39420b65a585bd983c5ec3746e274ab0ac11c31f4b5120a0a84c554c18b2 |
| a0/b.smali | 10e58bb269a7464dcbe18c8e111091a98fde87cab9b1f6ebf1558d164c9d16e4 |
| b0/y.smali | e116912758c791358c1f184a677a7cbf122a9339e4cfe8d2d636a99b9681f714 |
| b0/l.smali | aa6840500ca34b1874ea14fcc4c2c4ab277917871030b32f0326a0fe5a48d01d |
| b0/p.smali | 9c67b3587ca04c1c152b73f50148229864c7e59e028358f4bfe4b8a8cc96a5be |
| b0/e.smali | 069485f2600afcb0cd0ad2c61dfc6e218440f1e65be7aa1f93ec56c938d12e0b |
| Z/c.smali | ae0ce04668d3d800d0815fb97c91ff74073fcdd15692545372be6ca85ccb4609 |
| Z/Y.smali | 449357c979e6031720e87d5dd6a46bdc652806d75dccd124fa0dde2004267858 |
| h0/b.smali | dbf13443e2cddb48f5e3fd82df3edfc8565145b51fb7c739e60f1e62100173b5 |
| h0/i.smali | 408e1d02b0f99cc016dd5dc864e40fd129a8258d232c7d28d9be35a11ffc8ee4 |
| g0/b.smali | 1cd620e49a755c9cd6772a4cc1d5a7c7499114ce70c10e80854bc2ca8e30527e |

## 1. Inbound outer -80

**a0/a.smali:27144-27480** — `:pswitch_1d`, selected by signed outer byte -80 through packed-switch base -0x58:
- reads signed mode byte;
- mode 0 clears `Lf0/a.c0.c0`, reads unsigned-byte count, then each entity ID int32, five signed shorts, UTF name, boolean status, UTF Power value;
- creates `b0/p`, stores entity in `p.c`, status in `p.e`, display string in `p.a`;
- mode 0 calls `a1()` and `n1()`;
- mode 3 reads peer ID + boolean and updates the matching `p.e`;
- mode 2 reads peer ID and removes the matching wrapper.

## 2. State initializer, renderer and empty state

- **b0/y.smali:29398-29448** — `a1()` writes `D=11`, calls `S0(0)`, sets row spacing and calls `F0()`.
- **b0/y.smali:11617-11675** — `F0()` derives row count/scroll geometry from `c0.size()`.
- **b0/y.smali:18423-19712** — `T()` state switch: index 11 dispatches to `c0(La0/b)`.
- **b0/y.smali:32045-32664** — `c0()` renders `Vector<b0/p>`, entity name and Power field.
- **b0/y.smali:32116-32140** — empty-state branch reads `Z/Y.G1`.
- **Z/Y.smali:4305-4309** — `G1 = "Tidak ada teman"`.
- **Z/Y.smali:4721-4757** — `D2="Online"`, `E2="Offline"`, `F2="Berteman"`, `G2="Chat dengan pemain"`, `H2="Chat dengan"`.
- **Z/Y.smali:4825-4829** — `Q2="Power"`; **Z/Y.smali:3373-3377** — `c6="bergeser ke"`; **Z/Y.smali:4149-4153** — `j1="Chat"`.

## 3. Status/detail row

**b0/y.smali:47256-47364**, `l(b0/p)`:
- appends player name;
- branches on `p.e` to append Online or Offline;
- appends Power label and `p.a`.

This establishes the mode-0/mode-3 boolean as online/offline status.

## 4. Add-friend request

- **b0/l.smali:46738-46747** — D10 menu creates callback `0x2B68` with `Z/Y.F2` (“Berteman”).
- **Z/c.smali:2130-2147** — built-in callback branch passes mode byte 1 and peer ID to `a0/b.C(BI)`.
- **a0/b.smali:904-949** — `C(BI)` creates outer -80, writes mode byte and int32 ID unless -1.

Wire body: `[mode 1][peerId:int32]`.

## 5. D11 row actions and listener dispatch

- **b0/y.smali:51892 onward, around 54621-54700** — `o1()` D11 input branch takes selected `b0/p` and builds three listener-bound callbacks: 1F41, 1F42, 1F44.
- **Z/c.smali:1190-1250** — `d()` calls `listener.e(id,payload)` when listener exists, before the built-in switch.
- **b0/y.smali:36216-36254** — 1F42 sends outer -80 mode 2 + peer ID; 1F44 creates outer 0x12 and writes peer ID.
- **b0/y.smali:36404-36570** — 1F41 creates chat input dialog with title “Chat dengan [name]”.
- **b0/y.smali:29450-30450** — D11 branch of `b(String,String)` selects peer from `c0` and calls `a0/b.j(peerId,message)`.
- **h0/b.smali:634-~760** — input submit forwards text through `b0/m.b(String,String)`, with a one-second throttle.
- **a0/b.smali:6795-6835** — `j(ILjava/lang/String;)` creates outer -72 and writes int32 peer ID + modified UTF message.
- **g0/b.smali:1026-1035** — `j(LY/a;)` enqueues packet object.

Wire body for chat: `[peerId:int32][message:modified-UTF]`.  
Wire body for the third action: outer `0x12` + `[peerId:int32]`; semantic purpose unknown.

## 6. State 14/16 string disambiguation

- **b0/y.smali:17471-17550** — tab renderer uses `Z/Y.E1` when `D=11`, and `Z/Y.F1` when `D=16`.
- **b0/y.smali:32120-32140** — `Z/Y.G1` is read by D11 renderer only.
- **Z/Y.smali:4305-4309** — G1 “Tidak ada teman”.
- Therefore “Teman”, “Musuh” and “Tidak ada teman” belong to states 11/16, not state 14. Outer -91 state14 remains a two-string list with unknown category.

## 7. Original/optimized cross-check

- `b0/y.smali`, `a0/b.smali`, `b0/l.smali`, `Z/c.smali`, `Z/Y.smali`, `h0/b.smali`, and `g0/b.smali` are byte-identical between original and optimized decoded trees.
- `a0/a.smali` differs in the resource-download/cache branch, but the full `:pswitch_1d` outer -80 handler block is byte-identical between the two trees.
- `b0/e.smali` has a sprite-cache optimization elsewhere; no D11 protocol/controller change was identified.
