# Secondary state 17 — outer -44 mode-2 paginated item catalog/purchase panel

**Status:** corrected static reconstruction of the narrow-layout secondary panel created by the outer -44 mode-2 response.  
**Target:** Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode 292.  
**Original APK SHA-256:** `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
**Evidence source:** GitHub Actions artifact 16726140042, workflow run 49224363174, decoded original APK.  
**Method:** static Smali only; no runtime, live server, traffic capture or APK modification.

## 1. Correct packet identity and state ownership

The secondary panel is **not** an outer -47 response. In `a0/a.n(LY/a;)`, the relevant parser is the `:pswitch_14` entry in a packed-switch whose base is signed `-0x2F`. The table index for this entry is 3, so the actual outer opcode is:

`-0x2F + 3 = -0x2C = -44 (0xD4)`.

The parser reads a signed mode byte and an unsigned category count. The mode-2 branch is the one that creates the secondary `b0/y` controller. It builds the primary category/item data first, then creates `f0/a.d0`, calls `b0/y.d1()`, and initializes the secondary controller. Therefore D=17 is a **secondary view of the same outer -44 response**, not a separately fetched list and not an independent -47 protocol family.

The main state is initialized through `b0/y.k1(mode)` as D=1. The narrow-layout mode-2 branch creates the secondary controller and calls `d1()`, which sets:
- `D = 17`;
- `n0 = 2`;
- `E = 0`;
- the secondary panel's row, scroll and selection setup.

This is why the state index alone is insufficient to identify the feature: D=1 and D=17 are two coordinated views built from one category/item payload.

## 2. Mode-2 category and item data shape

The outer -44 parser allocates:
- `b0/e.x0` as a category-indexed two-dimensional array of `Z/l` item records;
- `b0/y.M` as the parallel category-label presentation data;
- mode-2-specific category arrays `b0/y.N` and `b0/y.O`.

It also sets the panel heading field `b0/y.N2` to `Z/Y.i4` (“What do you want to buy?”). Only mode 1 overwrites that heading with `Z/Y.j4` (“What do you want to learn?”). Since D17 is created exclusively by mode 2, its heading is explicitly the buy prompt; this independently confirms the catalog/purchase classification.

Category labels arrive as modified UTF and are split through `b0/C.n` into one or two display strings according to the active width/layout branch. Mode 2 also reads the category value/flags used by the primary category view.

For each item in a category, the mode-2 record parser consumes the following fields in order:

1. signed short item-definition ID; non-sentinel IDs resolve through `Z/r.a(short)` into `Z/q`;
2. signed short stored in `Z/l.d`;
3. int32 stored in `Z/l.j`;
4. int32 stored in `Z/l.k`;
5. signed byte stored in `Z/l.o`;
6. int32 stored in `Z/l.g`;
7. signed byte stored in `Z/l.s`;
8. unsigned-byte nested-part count, followed by that many `Z/o` records through the shared `a0/a.u(LY/a;)` parser;
9. signed-byte flag converted to `Z/l.t`;
10. a further signed-byte presence flag; when it equals 1, four signed shorts are read into `Z/l.u`, `v`, `w`, and `x`;
11. for mode 2, one additional modified UTF string stored in `Z/l.y`.

The parser's conditional tail is important: the four optional shorts are not unconditional fields, and the final UTF is mode-dependent. Do not flatten this into a single universal `Z/l` wire schema for other outer -44 modes. The nested `Z/o` record format is a shared parser dependency and is not redefined here.

## 3. D17 renderer and pagination

The state renderer dispatch in `b0/y.T(La0/b;)` maps D=17 to `b0/y.p0(La0/b;)`. The renderer reads the selected category's `Z/l` entries from `b0/e.x0` and draws them as a paginated panel.

The localized pagination resources are:
- `Z/Y.G5` and `Z/Y.H5`: previous/next page prompts;
- `Z/Y.F5`: page indicator/label.

For each visible record, `p0()` draws the item template text and nested option/quantity information. It also reads `Z/l.y`, compares it to the local player's name, and then draws the string. The boolean result of `String.equals()` is not captured or used, so no filtering or special ownership styling can be attributed to that comparison. The exact domain meaning of the UTF field `y` remains unknown. A separate pre-dispatch branch in `M/a.V()` for outer signed -100 also writes `Z/l.y` (the `:pswitch_8` entry in its packed-switch base -0x67); this is another producer of the same auxiliary text field, not evidence that the field means seller, owner or player name.

## 4. D17 mode-2 action menu: receive free, buy with gold, buy with gem

The input/update dispatcher `b0/y.o1()` maps D=17 to `:pswitch_e`, obtains the selected `Z/l` item, and calls the shared `b0/y.A()` action builder. The single `A()` call-site serves both D=1 and D=17, so active state and `n0` guards matter. D17's initializer `d1()` sets `n0=2`.

### 4.1. “Receive Free” — callback 0x0BB8

When the selected record has `j==0`, `k==0`, and `i==0`, the shared builder creates a callback `0x0BB8` with label assembled from:
- `Z/Y.e2` = “Receive”;
- `Z/Y.e4` = “Free”.

The callback handler `b0/y.e(int,Object)` casts the payload to `Z/l`, resolves its `Z/q` template, and calls `a0/b.g(0, Z/q.a)`. The serializer `a0/b.g(BI)` constructs outer **+6** with body:

```
outer +6
byte 0
short itemDefinitionId
```

This is the statically verified D17 “Receive Free” request path for records satisfying the exact zero guard. It does not prove server acceptance, item delivery, or the server-side conditions for a free receive.

### 4.2. “Buy with [value] gold” — callback 0x2720

For D17 (`n0==2`), if `Z/l.j != -1`, the builder creates callback `0x2720`. Its label combines:
- `Z/Y.m4` = “Buy with”;
- formatted `Z/l.j`;
- `Z/Y.u1` = “gold”.

The callback handler calls `a0/b.U(3, Z/l.d, 0, Z/l.j, -1)`. The serializer `a0/b.U(BIBII)` uses outer **-100** and, for subcommand 3, writes:
```
outer -100
byte 3
short itemField_d
byte 0       // gold selector
int32 j      // displayed amount
```
The final argument `-1` is not serialized by the mode-3 branch.

### 4.3. “Buy with [value] gem” — callback 0x2721

For D17 (`n0==2`), if `Z/l.k != -1`, the builder creates callback `0x2721`. Its label combines:
- `Z/Y.m4` = “Buy with”;
- formatted `Z/l.k`;
- `Z/Y.v1` = “gem”.

The callback handler calls `a0/b.U(3, Z/l.d, 1, Z/l.k, -1)`. The serializer writes outer **-100** with body:
```
outer -100
byte 3
short itemField_d
byte 1       // gem selector
int32 k      // displayed amount
```

The guards are exact: the menu excludes the relevant Buy option only when the field equals `-1`; zero is not excluded by this check. Do not silently rewrite the guard as “positive price”. The localized labels and sender establish gold/gem purchase options; they do not prove that the server charges that amount or that the transaction succeeds.

## 5. Separate “Learn with potential” branch is not D17 mode 2

The same shared `A()` builder also contains a “Learn with [value] potential” option guarded by `Z/l.j==0`, `Z/l.k==0`, and `Z/l.i!=0`. Here `Z/l.i` is a 64-bit long (descriptor `J`), not the separate template field `Z/q.i`.

The outer -44 mode-2 parser creates fresh `Z/l` records and reads `d/j/k/o/g/s`, nested parts, `t`, optional `u/v/w/x`, and `y`; it does **not** assign `Z/l.i`. The constructor leaves it at Java's default zero. A whole-tree scan of all 580 original Smali files found only one writer to `Z/l.i:J`: `a0/a.smali:23450`, in the outer -44 **mode-6** branch, which reads a long. That mode-6 parser populates the primary D=1 path; it does not create D17 (the secondary D17 initializer is specific to mode 2).

Therefore fresh D17 mode-2 records have `i==0`; the “Learn with potential” guard fails. Its callback `0x0BBC` is **not** a D17 action. The mode-6 writer can provide a candidate primary D=1 context for that option when the server-supplied long is nonzero and `j/k` remain zero, but runtime reachability was not tested.

If callback `0x0BBC` is created from that other producer, its handler resolves `Z/l.b` and passes `Z/q.a` to `a0/b.g(3, itemDefinitionId)`, producing outer +6 with body `[byte 3][short itemDefinitionId]`. This is a separate packet path from D17's “Receive Free” mode-0 request.

### Field provenance matrix for shared action guards

| Field | Descriptor | Outer -44 mode 2 (D17) | Other writer found in original 580-file scan | Effect on D17 menu |
|---|---|---|---|---|
| `j` | int | read from payload | — | “Buy with [j] gold” appears when `j != -1` |
| `k` | int | read from payload | — | “Buy with [k] gem” appears when `k != -1` |
| `i` | long (`J`) | not assigned; remains 0 | outer -44/mode 6 reads a long | `0x0BBC) Learn-with-potential guard is false |
| `p` | boolean | not assigned; constructor default false | outer -44/mode 3 sets true | `0x0BBD) branch is false |
| `l` | int | not assigned; remains 0 | outer -44/mode 3 reads an int | `0x0BBD) also requires `l > 0` |
| `y` | String | populated from mode-2 UTF | outer -100 pre-dispatch `M/a.V()` also writes it | rendered as text by `p0()`; semantic label unknown |

The original scan found no additional writers for `i`, `p`, or `l` beyond the branches listed. IA_Buenita's independent global read/write cross-check agrees that `i` has only the mode-6 writer and readers in `A()/p0()`, while `y` is written by outer -44 selector 2 and outer -100 `M/a.V()`, with `p0()` as its reader. This corroborates the state/mode separation; it does not assign business meaning to the numeric fields.

## 6. Other branches in the shared builder are not D17 actions

The shared `b0/y.A()` method also contains other branches that are not D17 actions:
- The `0x0BBD` “Buy with [value]” branch is guarded by `Z/l.p==true` and `Z/l.l>0`. The outer -44 **mode-3** parser sets `p=true`, reads `n` and `l`; the D17 mode-2 parser does not set `p/l`, so fresh D17 records retain `p=false` and `l=0`.
- Other branches are guarded by `n0` modes 4 and 8. D17's `d1()` sets `n0=2`.

Only the branches described in §§4.1–4.3 are assigned to the D17 action menu. Do not attribute other branches to D17 merely because they occur in the same builder.


## 7. Distinction from the separate skill-menu Learn/Upgrade actions

The skill detail menu documented in `research/section-14-skill-menu-and-shortcut-slots.md` uses callbacks `0x232A`, `0x232B`, and `0x232C`. Its Learn and Upgrade callbacks are information-only in that particular menu and do not themselves emit a learn/upgrade packet.

The shared `A()` builder's `0x0BBC` branch is a different callback and has a different packet sender, but its presence alone does not make it a D17 action. The D17 mode-2 record parser leaves the required `Z/l.i` value at zero, so the callback's guard is not satisfied by fresh D17 records. Do not merge these distinct paths under a generic “Learn button” label.

## 8. Additional catalog-refresh path: outer -100 pre-dispatch

The main inbound handler `a0/a.n(LY/a;)` calls `M/a.V(LY/a;)` before its own opcode dispatcher. Inside `M/a.V()`, the `:pswitch_8` entry belongs to a packed-switch with base `-0x67`; its index is 3, so this is signed outer **-100**.

That branch is a second server-fed catalog path:
- It derives a width flag from the same `Lf0/a.T > 2 * b0/y.L2` threshold.
- It reads a signed category index and returns early if negative.
- It reads per-category values into `b0/y.N[category]` and `O[category]`.
- It sets the shared heading `b0/y.N2` to `Z/Y.i4` (“What do you want to buy?”).
- It reads an unsigned-byte item count and replaces that category's `b0/e.x0[category]` array with newly constructed `Z/l` records. The records resolve their template short through `Z/r.a`, then read `d`, `j`, `k`, `o`, `g`, `s`, nested `Z/o` parts, an optional `u/v/w/x` tail, and `y` UTF.
- After parsing, it calls secondary `d0.I0()` when the width flag is true, calls primary `c0.M0()`, and resets the primary controller's `h/i` scroll fields.

This branch also writes `Z/l.y`, but it does not write `Z/l.i`; the whole-tree writer scan still finds only the outer -44/mode-6 `iput-wide` for `i:J`. The branch refreshes shared catalog arrays/controllers; it does not itself assign D=17. Its existence does not establish that it is an ACK for a particular outer -100/subcommand-3 purchase request, nor does it prove a completed purchase or item delivery.

## 9. Evidence and hashes

The following original decoded Smali files were hashed in artifact 16726140042:

| File | SHA-256 |
|---|---|
| `a0/a.smali` | `6b1d39420b65a585bd983c5ec3746e274ab0ac11c31f4b5120a0a84c554c18b2` |
| `a0/b.smali` | `10e58bb269a7464dcbe18c8e111091a98fde87cab9b1f6ebf1558d164c9d16e4` |
| `b0/y.smali` | `e116912758c791358c1f184a677a7cbf122a9339e4cfe8d2d636a99b9681f714` |
| `b0/e.smali` | `069485f2600afcb0cd0ad2c61dfc6e218440f1e65be7aa1f93ec56c938d12e0b` |
| `Z/l.smali` | `4d8a0b4e2dd883d2e97acd02f89faa40ba2cc0eaa9cb0960bc37b3f0b33cf108` |
| `Z/q.smali` | `84926afd37b6b594e022b0b10407d3573fe4ee78f1b94acd6629525c2e9e020d` |
| `Z/o.smali` | `b51a927532509aa8903007a5ee994d6237a756f985a408457f5dc43f0e83676c` |
| `Z/Y.smali` | `449357c979e6031720e87d5dd6a46bdc652806d75dccd124fa0dde2004267858` |
| `Z/S.smali` | `84b3e7b56338d9d9f991f17cd5f92070e96280895c3934d292bfaf80a0d9f1b7` |
| `M/a.smali` | `69fb8c7887b2f8e9c7417ef2513cce61ce3bfe1ade2ab4984e09cbb4f77ee9d0` |

Key source ranges:
- `a0/a.smali:23005–24025`: outer -44 parser, mode-dependent record schema and D17 secondary-controller creation;
- `a0/a.smali:23425–23452`: sole writer to `Z/l.i:J`, inside mode 6;
- `a0/a.smali:23595–23660`: mode-3-only `p=true`, `n` short and `l` int writes; D17 mode 2 does not execute this branch;
- `a0/a.smali:23874–23914`: mode-2 optional shorts and `y` UTF;
- `b0/y.smali:35381–35422`: D17 initializer `d1()`;
- `b0/y.smali:19460–19505`: D17 renderer dispatch;
- `b0/y.smali:55201 onward`: paginated renderer `p0()`, including `y` display;
- `b0/y.smali:74395 onward`: renderer `v0()` draws `N2` heading; outer -44 mode 2 sets it to “What do you want to buy?”;
- `b0/y.smali:55035–55050`: D17 input branch;
- `b0/y.smali:4633–5205`: shared `A()` action builder and the `i` guard;
- `b0/y.smali:5087–5141`: “Receive Free” option construction (`0x0BB8`);
- `b0/y.smali:5558–5752`: D17 `n0==2` gold/gem option construction (`0x2720/0x2721`);
- `b0/y.smali:35423–37900`: callback dispatcher; `0x0BB8` sender at 37544–37580 and `0x0BBC` at 37838–37870;
- `b0/y.smali:39727–39820`: `0x2720/0x2721` purchase callback senders;
- `a0/b.smali:4144–4314`: outer -100 serializer `U(BIBII)`;
- `a0/b.smali:5854–5910`: outer +6 serializer `g(BI)`;
- `Z/S.smali:1755–1763`: fallback English “gold” and “gem”; `2007–2063`: “Receive”, “Receive item”, and “Receive All”; `2955–3023`: “Free”, “What do you want to buy?”, “What do you want to learn?”, “Learn with”, and “Buy with”;
- `M/a.smali:5467–5998`: outer -100 pre-dispatch catalog refresh, including the second `Z/l.y` writer and calls to `d0.I0()` / `c0.M0()`.

The original file hashes were independently recalculated from the nested `decoded-project-original.zip` in artifact 16726140042 and match the table above.

### Original-versus-optimized cross-check

The nested optimized decode was compared against the original artifact for the exact D17 paths:

| Source | Original vs optimized |
|---|---|
| `a0/a.n(LY/a;)V` D17 parser slice (original lines 23005–24025) | byte-identical |
| `M/a.V(LY/a;)V` pre-dispatch parser method | byte-identical |
| `b0/y.smali` | byte-identical |
| `a0/b.smali` | byte-identical |
| `Z/l.smali`, `Z/q.smali`, `Z/o.smali`, `Z/Y.smali`, `Z/S.smali` | byte-identical |
| `b0/e.smali` | file differs only by added player-sprite cache fields/methods and their renderer call sites; the singleton accessor and `x0:[[LZ/l;` field declaration are unchanged |

The full `a0/a.n()` method differs elsewhere because the optimized build changes the resource-download path (complete `readFully`, local-resource comparison and delay skipping). That diff is outside the D17 parser slice above. `M/a.smali` has an added resource-comparison helper, but the complete `V(LY/a;)V` method is unchanged. Therefore the D17 parser, menu, callbacks and serializer conclusions above apply to both the original and optimized decoded client code for the inspected paths.

## 10. Unresolved boundaries

1. The domain name/purpose of the outer -44 mode-2 catalog and each category.
2. The exact business meaning and unit of the fields `i/j/k/g/d/o/s` beyond their observed reads and guards.
3. The exact semantic label for the additional UTF `Z/l.y`; the renderer displays it but the nearby equals result is unused.
4. Whether live mode-6 payloads supply nonzero `i` values for the separate primary D=1 option, and what server-side effect outer +6/mode 3 has.
5. The server-side acceptance, price validation, free-receive rules and request/response correlation for D17's outer -100/3 and outer +6/0 requests. The client has an outer -100 catalog refresh path in `M/a.V()`, but no direct inbound outer +6 branch was found in the main `a0/a.n()` or `M/a.V()` dispatch tables; a response under another opcode remains possible and unproven.
5. Which inbound packet, if any, confirms or refreshes the D17 item/category data after selection.
6. Runtime reachability of other action branches and behavior under malformed/truncated server payloads.

All statements above are client-side static findings. No live packet exchange, server source, runtime test or modified APK was used.
