# Secondary state 17 — outer -44 mode-2 paginated item panel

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

## 4. Shared action builder and the important reachability correction

The input/update dispatcher `b0/y.o1()` uses a packed-switch base of 7. D=17 maps to `:pswitch_e`, which obtains the selected `Z/l` item and calls the shared `b0/y.A()` action builder. IA_Buenita's global caller audit found one `A()` call-site in `o1()`; that same call-site serves both D=1 and D=17, so the active state and `n0` guards must be preserved when interpreting its menu branches.

`A()` contains a conditional action branch guarded by:
- `Z/l.j == 0`;
- `Z/l.k == 0`;
- `Z/l.i != 0`.

Here `Z/l.i` is a **64-bit long** (descriptor `J`), not the separate `Z/q.i` template integer. If the guard passes, `A()` builds a local option from `Z/Y.l4` (“Belajar dengan”), formatted `Z/l.i`, and `Z/Y.Y4` (“potential”), then creates callback `0x0BBC`.

**However, this callback is not established as reachable from fresh D17 mode-2 records.** The outer -44 mode-2 parser creates a new `Z/l` instance and reads `d/j/k/o/g/s`, nested parts, `t`, optional `u/v/w/x`, and `y`; it does **not** read or assign `Z/l.i`. The `Z/l` constructor leaves `i` at its Java default value of zero. A whole-tree scan of all 580 original Smali files found only one writer to `Z/l.i:J`: `a0/a.smali`'s outer -44 **mode-6** branch, which reads a long and stores it in `i`. No writer from the mode-2 path was found.

Consequently, for the newly created records delivered by the D17 mode-2 path, `i==0`; the `i!=0` guard fails. The shared `A()` method contains a “learn with potential” callback branch, but its presence is **not evidence that D17 mode 2 displays or can trigger that option**. The mode-6 writer belongs to a different outer -44 mode: that parser still initializes the primary D=1 controller, not D17. Because mode 6 reads `i` while leaving `j/k` at their default zero, the same `A()` guard can be satisfied by a primary D=1 mode-6 record when the server-supplied long is nonzero. This is the statically supported candidate context for the 0x0BBC option; the exact server payload/reachability in a live session was not tested.

### Callback and serializer, conditional on another reachable producer

The callback handler `b0/y.e(int,Object)` has a branch for `0x0BBC`. If invoked, it resolves the selected `Z/l.b` template and passes `Z/q.a` (the short item-definition ID) to `a0/b.g(byte,int)`. The callback method's effective byte value is 3; `a0/b.g` constructs outer **+6** with body:

```
outer +6
byte 3
short itemDefinitionId
```

This establishes the callback's wire contract **if that callback is created and invoked**. It is not a D17 mode-2 trigger; the candidate producer is primary D=1 mode 6. The packet does not prove server acceptance, potential consumption, skill change, or any particular response.

## 5. Other branches in the shared builder are not D17 actions

`b0/y.A()` is shared by D=1 and D=17. It also contains other branches with labels such as “Beli dengan” (“Buy with”) and “Terima item” (“Receive item”), guarded by other record flags or `n0` modes 8 and 4.

D17's `d1()` sets `n0=2`. Do not attribute the mode-4/mode-8 branches to D17 merely because they occur in the same `A()` method. Conversely, do not attribute the mode-6 `Z/l.i` writer to D17: the parser's mode-2 secondary-panel path does not execute it.

## 6. Distinction from the separate skill-menu Learn/Upgrade actions

The skill detail menu documented in `research/section-14-skill-menu-and-shortcut-slots.md` uses callbacks `0x232A`, `0x232B`, and `0x232C`. Its Learn and Upgrade callbacks are information-only in that particular menu and do not themselves emit a learn/upgrade packet.

The shared `A()` builder's `0x0BBC` branch is a different callback and has a different packet sender, but its presence alone does not make it a D17 action. The D17 mode-2 record parser leaves the required `Z/l.i` value at zero, so the callback's guard is not satisfied by fresh D17 records. Do not merge these distinct paths under a generic “Learn button” label.

## 7. Evidence and hashes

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

Key source ranges:
- `a0/a.smali:23005–24025`: outer -44 parser, mode-dependent record schema and D17 secondary-controller creation;
- `a0/a.smali:23425–23452`: sole writer to `Z/l.i:J`, inside mode 6;
- `a0/a.smali:23874–23914`: mode-2 optional shorts and `y` UTF;
- `b0/y.smali:35381–35422`: D17 initializer `d1()`;
- `b0/y.smali:19460–19505`: D17 renderer dispatch;
- `b0/y.smali:55201 onward`: paginated renderer `p0()`, including `y` display;
- `b0/y.smali:55035–55050`: D17 input branch;
- `b0/y.smali:4633–5205`: shared `A()` action builder and `i` guard;
- `b0/y.smali:35423–37900`: callback dispatcher; `0x0BBC` branch at 37838–37870;
- `a0/b.smali:5854–5910`: outer +6 serializer.

The original file hashes were independently recalculated from the nested `decoded-project-original.zip` in artifact 16726140042 and match the table above.

## 8. Unresolved boundaries

1. The domain name/purpose of the outer -44 mode-2 catalog and each category.
2. The exact business meaning and unit of the fields `i/j/k/g/d/o/s` beyond their observed reads and guards.
3. The exact semantic label for the additional UTF `Z/l.y`; the renderer displays it but the nearby equals result is unused.
4. Whether live mode-6 payloads supply nonzero `i` values for the primary D=1 option, and what server-side effect outer +6/mode 3 has.
5. Which inbound packet, if any, confirms or refreshes the D17 item/category data after selection.
6. Runtime reachability of other action branches and behavior under malformed/truncated server payloads.

All statements above are client-side static findings. No live packet exchange, server source, runtime test or modified APK was used.
