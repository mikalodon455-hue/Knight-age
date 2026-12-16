# Staged progress/dialogue state: Z/T, outer 40/41/43 and world consumers

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali.

## Prior-document reconciliation

`protocol-baseline.md` section 163 already records outer 40/41/43 and the `Z/T` state object. This report validates those handlers in the original APK and follows the state into its text UI, NPC appearance, map-zone gates and entity overlay. Sections 389–390 already document `b0/l.t0()` context-menu actions (Challenge, Practice and Invite clan); those progression gates consume the same `b0/l.M/N()` accessors traced here. It does not rename the system as a quest/tutorial because the client does not provide an authoritative feature label.

Related reports:
- `dialogue-popup-choice-ui-m-b-and-network-callbacks.md` — `m/b` text/popup renderer used by the stage message path.
- `world-touch-target-selection-and-click-movement.md` — `Z/X` map rectangles and the `b0/e.O/P()` zone tests that are gated by this state.
- `entity-model-and-spawn-packet.md` — `Z/z` is a specialized `b0/e` entity subclass.
- `nr-effect-transient-frame-animations-m-o-m-g.md` — NPC/attachment visuals use the separate `NR_effect` frame table.

## 1. Z/T state object and outer 40 payload

`Z/T` is a compact state holder stored as `b0/e.q0` on the local-player entity. Its fields:
- `c:S`: mode/type selector;
- `a:I`: current stage/index;
- `d/e:String[]`: two primary text strings wrapped into line arrays by the constructor using `h0/j` fonts;
- `f:String[]`: one per-entry string array;
- `b:short[]`: per-entry short values/thresholds;
- `h:S`: current progress value;
- `g:String[]`: per-stage message strings.

Inbound outer 40 (`0x28), handler `pswitch_41`, constructs the object from this exact payload:

| Order | Wire type | Destination |
|---:|---|---|
| 1 | signed short | `Z/T.c` |
| 2 | signed byte | `Z/T.a` |
| 3 | UTF | sanitized input string wrapped by the constructor into `Z/T.d:String[]` using `h0/j.r` |
| 4 | UTF | sanitized input string wrapped by the constructor into `Z/T.e:String[]` using `h0/j.v` |
| 5 | signed byte | entry count `n` |
| 6 | repeated UTF | `Z/T.f[i]` |
| 7 | repeated signed byte | static `b0/e.Q1[i]` |
| 8 | repeated signed short | static `b0/e.R1[i]` |
| 9 | repeated UTF | `Z/T.g[i]`; empty strings are stored as null |
| 10 | signed short | `Z/T.h` |
| 11 | repeated signed short | `Z/T.b[i]` |

Before the final repeated short values are read, each `b[i]` is initialized to -1. The repeated array length is the same count `n`. The handler stores the new `Z/T` in the local entity's `q0`, refreshes NPC state through `Z/z.k1()` when a current NPC exists, calls `b0/e.M0()` to apply the stage, and sets `f0/a.N=150`.

The parser uses a signed byte count and allocates arrays from it; malformed negative or oversized counts are not proven safe by the static code.

## 2. Outer 41 and 43 updates

### Outer 41 (`0x29`): advance stage

Handler `pswitch_40`:
- increments `q0.a` by one;
- resets `q0.h=0`;
- calls `Z/z.k1()` when the current NPC exists;
- calls `b0/e.M0()` to apply the new stage's text and mode;
- sets `f0/a.N=100`.

This is a stage transition, not a replacement of the full `Z/T` object.

### Outer 43 (`0x2B`): progress and auxiliary entity values

Handler `sswitch_6`:
- reads a signed short into `q0.h`;
- refreshes the current NPC through `Z/z.k1()` when present;
- reads two more signed shorts into local entity fields `A1` and `B1`;
- sets `f0/a.N=50`.

The `A1/B1` pair is consumed by `b0/e.c0()) to draw a small two-value overlay above the entity. The exact semantic label of this indicator is not named by the client.

## 3. Applying the current stage: b0/e.M0()

`b0/e.M0()` is the local stage-application routine called after outer 40 and 41.

### Stage message selection

It reads `q0.g[q0.a]` when the current index is within the array:
- If the string begins with `#`, it removes the leading marker, creates/reuses a temporary `Z/z` owner (template key 5 and the current dialogue context), and sends the remaining text through `m/b.f()`. If another multi-page `m/b.H` flow is active, it stores the next text/owner in `m/b.J/K` for deferred display.
- Otherwise it sends the string to the separate `b0/q.a(0,text)` message panel.

This is why the staged state can feed either the `m/b` dialogue overlay or the independent `b0/q` world message panel.

### Mode-dependent world/UI flags

After selecting text, `M0()`:
- sets the local world interaction flag `b0/l.N1`;
- updates the local entity's `d0` state according to `q0.c`;
- clears/sets world UI callbacks and helper state according to the mode;
- for `q0.c == 0`, resets selected `Z/v` state and applies stage-specific gates around `q0.a < 4`, `q0.a == 4` and `q0.a >= 5`;
- for `q0.c == 1`, installs a different local callback/state path;
- when `q0.c >= 0`, enables the relevant `b0/y.O2` panel state;
- selects a localized string family from `Z/Y` based on whether `q0.c < 12), then stores the selected value in the `b0/y` UI state;
- for `q0.c > 10`, writes the observed marker file `fake/aa` through the existing internal file helper.

The exact user-facing meaning of each mode value is not established by the client strings/obfuscated identifiers alone.

## 4. Progress readers and display

`b0/l.M()` and `b0/l.N()` expose the current per-stage parameters:
- `M()` returns `b0/e.R1[q0.a]` as a signed short;
- `N()` returns `b0/e.Q1[q0.a]` as a byte;
- if `q0` is null, both return -1.

These are not the `Z/T.b[]` progress thresholds; they are the parallel static per-stage arrays populated by outer 40. They are also consumed by `b0/l.t0()` when it builds the context menu for a secondary entity; the Challenge/Practice/Invite-clan packet branches and callbacks are already documented in protocol-baseline sections 389–390.

`b0/y.r0(canvas)` renders the staged panel from `q0`:
- wrapped primary text lines `d[]/e[]`;
- per-entry strings `f[]`;
- stage text `g[]) where consumed by the local stage routine;
- current stage index `a`;
- progress `h` and the per-entry short values `b[]`.

The renderer uses the existing `h0/j` bitmap-font helpers and wraps/layouts the strings within the `b0/y` panel. Where a `b[i]` value is not -1, it builds a progress string containing the current progress `h` and that entry's target value. It is a client-rendered progress display; the server remains the source of the current progress short in outer 43.

## 5. World-zone gates: q0 → O()/P() → Z/X callbacks

The local entity methods `b0/e.O()` and `b0/e.P()` resolve active `Z/X` map-zone records:
- if `q0` exists, `q0.c == 0) and `q0.a < 6), they return null before scanning zones;
- otherwise they iterate `b0/J.y`, require the corresponding `Z/G` label to be active, test the local player's coordinates against the `Z/X` rectangle, and require `Z/X.e == true`;
- `O()` returns records whose `f == true); `P()` returns records whose `f == false).

The world touch report already traces how `Z/X.e(2)` uses these two queries before sending outer -33 or -23 and showing the local prompt. This report supplies the missing upstream gate: for mode `c==0`, those map zones remain unavailable until stage index reaches 6.

## 6. NPC visual refresh and stage-dependent entity behavior

`Z/z.k1()` iterates the active NPC/entity registry `b0/l.H1` and resets the specialized `Z/z` visual cache fields `k2/j2`. Outer 40/41/43 call it so the entities re-evaluate their stage-dependent appearance.

`Z/z.O0()` reads:
- the NPC template key `k5.a`;
- the current local `q0` object and stage `q0.a);
- the current per-stage byte returned by `b0/l.N()).

It selects specialized `NR_effect` animation groups for certain template/stage combinations (including observed group indices 57 and 62) and resets its animation index. The group is read from the shared `b0/l.y1` table loaded from `NR_effect`; this is not the `m/e/m/f` effectdata path and not the `NR_dart/NR_arrow` projectile tables.

Thus stage transitions have a visual consequence for the NPC entities as well as a text/progress consequence for the UI.

## 7. Confirmed vs unresolved

**Confirmed in the original APK**
- Outer 40 creates `Z/T` with the eleven ordered payload fields/arrays described above.
- Outer 41 increments stage `a`, resets progress `h), refreshes NPC visuals and reapplies stage UI/text.
- Outer 43 updates progress `h` and the local entity's auxiliary shorts `A1/B1`.
- `b0/e.M0()` routes the current `g[a]` string either to `m/b.f()` (leading `#`) or `b0/q`, then configures mode-dependent world/UI state.
- `b0/l.M/N()` expose the parallel `R1/Q1` per-stage arrays.
- `b0/y.r0()` renders stage text and progress values.
- `b0/e.O/P()` gate map-zone records based on `q0.c/a`, and the world-touch report traces their consumers.
- `Z/z.k1/O0()` refresh NPC visual state and select `NR_effect` groups based on the staged state.

**Unresolved**
- Official user-facing name of the `Z/T` mode and each `c` value.
- Semantic names of `Q1/R1`, `b[]), and the auxiliary `A1/B1` overlay values.
- Full meaning of all `M0()` mode branches and the `fake/aa` marker.
- Runtime verification of the stage text, progress display, map-zone gate and NPC appearance transitions.
- Whether every array/count branch from outer 40 is reachable and valid for all server versions.

No APK, Smali or workflow code was changed. This closes the original-APK outer 40/41/43 → Z/T → stage text/progress/NPC/zone-gate path statically; it does not assign a canonical game feature name to the state machine.
