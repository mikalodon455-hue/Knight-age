# Evidence — outer -44 mode-2 secondary state 17 learning/catalog panel

**Source:** GitHub Actions artifact 16726140042, workflow run 49224363174; decoded-project-original.zip.

## Source-file SHA-256

| File | SHA-256 |
|---|---|
| a0/a.smali | 6b1d39420b65a585bd983c5ec3746e274ab0ac11c31f4b5120a0a84c554c18b2 |
| a0/b.smali | 10e58bb269a7464dcbe18c8e111091a98fde87cab9b1f6ebf1558d164c9d16e4 |
| b0/y.smali | e116912758c791358c1f184a677a7cbf122a9339e4cfe8d2d636a99b9681f714 |
| b0/e.smali | 069485f2600afcb0cd0ad2c61dfc6e218440f1e65be7aa1f93ec56c938d12e0b |
| Z/l.smali | 4d8a0b4e2dd883d2e97acd02f89faa40ba2cc0eaa9cb0960bc37b3f0b33cf108 |
| Z/q.smali | 84926afd37b6b594e022b0b10407d3573fe4ee78f1b94acd6629525c2e9e020d |
| Z/o.smali | b51a927532509aa8903007a5ee994d6237a756f985a408457f5dc43f0e83676c |
| Z/Y.smali | 449357c979e6031720e87d5dd6a46bdc652806d75dccd124fa0dde2004267858 |

## 1. Outer -44 mode-2 parser and D17 creation

- **a0/a.smali:23005-24025** — `:pswitch_14`, mapped to outer -44 by the packet packed-switch entry (base -0x2F + index 3). Reads signed mode byte and unsigned category count; constructs `M[][]` strings and `b0/e.x0[][]` `Z/l` records. Mode 2 reads category flags/counts and extended `Z/l` fields including nested `Z/o` records and optional short fields/UTF.
- **a0/a.smali:23940-24025** — mode 2 creates secondary `f0/a.d0`, calls `b0/y.d1()`, then `n1()`; the primary controller also receives the main category array.
- **b0/y.smali:35381-35422** — `d1()` sets D=17, `n0=2`, E=0 and initializes the secondary layout.

## 2. D17 renderer and pagination

- **b0/y.smali:19460-19505** — render dispatch maps D=17 to `p0(La0/b)`.
- **b0/y.smali:55201 onward** — `p0()` renders category `Z/l` entries from `b0/e.x0` and the page/navigation prompts.
- **Z/Y.smali:2890-2925** — G5/H5 page prompts, F5 page label; l4 = “Belajar dengan”; Y4 = “potential”.

## 3. D17 input and learning option

- **b0/y.smali:55105-55122** — `o1()` packed-switch base 7; D=17 maps to `:pswitch_e`.
- **b0/y.smali:55035-55050** — D17 slot invokes `A()`.
- **b0/y.smali:4633-5205** — `A()` handles selected `Z/l`; the eligible `j==0 && k==0 && i!=0` branch creates callback 0x0BBC with “Belajar dengan [i] potential”.
- **b0/y.smali:37838-37870** — callback 0x0BBC sends mode byte 3 and item definition short through `a0/b.g`.
- **a0/b.smali:5854-5910** — `g(BI)` constructs outer +6, writes byte and short.

## 4. Limits

The client labels the eligible action as learning with potential, but the catalog category and server-side meaning of outer +6/mode 3 are not established. Do not call this a confirmed skill tree, store, mailbox, or quest shop.
