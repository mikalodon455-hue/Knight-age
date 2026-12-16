# Timed world-scene event object: Z/u and outer opcode -34

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali. This is not based on the optimized test APK and no game code was modified.

## Scope and naming

This report closes one specific world-scene branch: the special entity class `Z/u`, its label/hit target, its timed progress state, the option prompt it can open, and the related client/server messages.

The code does not establish the feature's official in-game name. I call it a **timed scene-event object** only as a neutral description of its observable client behavior. Do not infer that it is a quest, minigame, reward, or particular activity without server-side or runtime evidence.

Prior-document reconciliation: the concise actor/protocol summaries already exist in `research/protocol-baseline.md` sections 375–377 (and the scene parser in `research/server-selection-control-plane.md` section 41). This report is a **deep-dive supplement**, not a claim that those earlier findings were absent. It adds the exact shared-label hit-test/countdown path, timer/progress state transitions, render dependencies, reset behavior and the `b0/t` option-selection callback chain.

This report complements, rather than replaces:
- `world-entry-map-cache-fallback-and-screen-transition.md` — the outer `-24` scene-tail path that creates scene records;
- `entity-model-and-spawn-packet.md` and `entity-lifecycle-movement-and-action-updates.md` — the shared `b0/e` / `Z/z` entity model and world lifecycle;
- `game-surface-frame-tick-f0-a.md` — frame update and render dispatch;
- `dynamic-image-and-effect-resource-protocol.md` — the effect-resource side of the visual feedback;
- `server-selection-control-plane.md`, especially the map-scene and world-state sections 39–41 and the later action/UI sections.

## 1. Creation from the scene packet

The object is created inside `a0/a.g(LY/a;)`, the shared scene-tail parser reached from the outer `-24` world-entry packet. After the parser reads a scene record's type byte and applies the map/player-mode filters, the `type == 4` branch:

1. Constructs `Z/u(IIIIII)` from the current record index and the five record values already read by the parser.
2. Stores the new instance in the world singleton field `b0/l.w`.
3. Sends outer opcode `-34` (`0xde`) with one-byte subcommand `2`, through `a0/b.X(2)`.
4. Adds the same object to `b0/l.H1`.

The class hierarchy is `Z/u -> Z/z -> b0/e`; `Z/u` also implements `Z/i`. It is therefore a specialized world entity, not a member of the ordinary `D1` entity registry. The world-entry parser can create other scene record types as well; this report covers only the type-4 `Z/u` branch.

The constructor calls `Z/z(IIIIII)`, initializes its local counter `J5`, creates a separate `Z/G` label object at a temporary origin with empty text, attaches a `Z/c` callback targeting this `Z/u` with callback ID `1`, and adds that label to the shared static `Z/G.m` collection.

## 2. World update, render and reset lifecycle

The object is advanced and drawn through the ordinary world-screen loops:

- `b0/l.g()` iterates `b0/l.H1` and invokes `Z/z.O0()` virtually. For a `Z/u`, this reaches `Z/u.O0()`.
- `b0/l.d(La0/b;)` iterates the same collection and invokes `Z/z.c0(La0/b;)` virtually. For a `Z/u`, this reaches its custom `Z/u.c0(La0/b;)` renderer.
- `Z/u.O0()` finishes by invoking `Z/z.O0()`, preserving the parent entity update path.
- `Z/u.c0()` is a custom renderer; it does not simply delegate all drawing to the base entity renderer.

World reset clears the object through two coordinated operations:
- the outer `-24` scene-entry handler sets `b0/l.w = null`;
- `b0/l.A0()` clears `b0/l.H1`, while the same scene-entry handler clears `Z/G.m` and the map-scene record collection `b0/J.y`.

This prevents a prior scene's `Z/u` pointer and its label from being reused as the new scene is parsed. The next type-4 record, if present, creates and installs a new object.

The static visibility flag `Z/u.L5` is controlled by `b0/e.M0()`, which also updates local-player UI state and the world screen's inherited buttons. `Z/u.O0()` copies that flag into its label's `Z/G.k` visibility/activation state.

## 3. Shared label and click pipeline

`Z/G.m` is a shared collection of world-scene label/hit-target objects, not a collection owned exclusively by `Z/u`. It also receives `Z/G` objects created by `Z/X` scene records. The `Z/X` path has its own callback behavior and should not be conflated with the `Z/u` event protocol.

For the `Z/u` label, the static interaction path is:

1. The world input method `b0/l.h()` tests the screen point through `b0/l.r(x,y)`.
2. `b0/l.r` walks `Z/G.m`, tests the active label's hit rectangle and, on a hit, sets that label's countdown field `i = 10`.
3. Each world update calls `Z/G.c()`. For each label, it updates visibility/eligibility and decrements a positive `i).
4. When `i) reaches zero, `Z/G.c()` invokes the attached `Z/c.d()` callback.
5. The `Z/u` label's callback ID `1` reaches `Z/u.e(1,Object)`, which sends `a0/b.X(1)`: outer opcode `-34` with one byte, value `1).

The ten-count delay is statically visible; its real-time duration depends on the world update cadence and is not established by static code alone.

`Z/G.a(La0/b;)` is the world-label drawing pass. It uses the label's visibility and layout state and the bitmap-font/render helpers. The label is therefore a separate UI hit target attached to the entity, not the entity's own collision rectangle.

## 4. Outer opcode -34: inbound subcommands

The primary inbound dispatcher `a0/a.n(LY/a;)` maps signed outer opcode `-34` (`0xde`) to its `pswitch_d` branch. The first payload byte selects a subcommand.

### Subcommand 0 — event state and progress snapshot

This branch applies only when `b0/l.w` is non-null. It reads the following fields in order:

| Order | Wire type | Destination / action |
|---:|---|---|
| 1 | short | `Z/u.v5` |
| 2 | UTF | `Z/u.z5`, then normalized through `b0/C.c(String)` |
| 3 | short | consumed, not stored in this branch |
| 4 | short | consumed, not stored in this branch |
| 5 | byte | consumed, not stored in this branch |
| 6 | short | `Z/u.w5` |
| 7 | short | `Z/u.y5` |
| 8 | UTF | consumed, not stored in this branch |
| 9 | int | `Z/u.G5` |
| 10 | byte | count for two arrays |
| 11 | repeated byte pairs | fills `Z/u.B5[]` and `Z/u.C5[]` |
| 12 | boolean | `Z/u.A5` |

After reading the payload, the handler sets `H5 = currentTimeMillis()` and `E5 = true`, scheduling a UI/progress refresh in the object's next update.

The field names above are storage aliases, not official server meanings. In particular, do not rename `w5`, `y5`, `G5` or the two byte arrays as a specific quest/reward schema.

### Subcommand 1 — server-supplied choice list

This branch reads UTF strings until the packet's `DataInputStream.available()` reaches zero. For each string it creates a `Z/c` callback with ID `0xd8e48`, targeting the global `f0/a` callback object, and appends it to a temporary `h0/g` vector. It then passes the vector to `f0/a.b0`'s `b0/t.c(Lh0/g;)` menu setup.

The menu behavior is confirmed in `b0/t`:
- it stores the option vector and initializes the selected index `c`;
- if the vector contains exactly one option whose text equals `Z/Y.u2`, it invokes that option immediately and closes the menu;
- otherwise it prepares the selectable menu state;
- `b0/t.g()` processes menu navigation/input;
- `b0/t.f()` obtains the selected `Z/c` from the vector and invokes `Z/c.d()`.

The callback ID `0xd8e48` is handled by `f0/a.e(ILjava/lang/Object;)`. It sends `a0/b.Y(4, b0/t.c, 0)`, which constructs outer opcode `0x16` with exactly three payload bytes: `4`, the selected option index, and `0`.

The option text and selected index are client-observed. The server-side interpretation of opcode `0x16` and its three values is not established here. Also, `0x16` is a shared action envelope: protocol-baseline sections 378–380 document other menu/action families using the same opcode with different payload sources. The `[4, selectedIndex, 0]` form is specific to this `Z/u` choice-list callback, not the global meaning of `0x16`.

### Subcommand 2 — progress update

This branch reads:
1. a short into `Z/u.x5`;
2. an int into `Z/u.G5`.

It then refreshes `H5` and sets `E5 = true` and `F5 = true` on the current `b0/l.w` object. Unlike subcommand 0, this branch does not first check that `b0/l.w` is non-null; a missing object reaches the dispatcher's exception handling instead of a local no-op.

## 5. Timers, progress and visual feedback in Z/u.O0()

The update method uses wall-clock time and world ticks for different jobs:

- If at least 1,000 ms have elapsed since `H5`, it decrements `G5` by one, clamps negative values to zero, and refreshes `H5`.
- When the relevant `A5` / progress / `G5` conditions indicate a waiting state, it sets `I5`.
- While `I5` is true, it increments `J5` once per world update. At `J5 == 20`, it resets `J5` and `I5`, then sends outer `-34`, subcommand `2`.
- When `E5` is set, the method rebuilds the label text using localized strings `Z/Y.p2` or `Z/Y.z2`, the current progress counters, and `LM/a.t(G5)`. It positions the label relative to the entity and the sprite metadata in `h0/h.a[][]`.
- When `F5` is active, it hides the label while applying a progress animation. The code uses corresponding entries in `B5[]` and `C5[]` as positional offsets, invokes `m/o.c(0x62, x, y, 1)` for the visual effect, changes `w5` one step at a time, and restores the label / refresh flags when the `w5 == x5` condition is reached.

The names `waiting state`, `progress animation` and `counter` describe control-flow roles only. The server's business meaning for these values is unknown.

## 6. Z/u rendering dependencies

The custom `c0(La0/b;)` method:
- uses `h0/h.b(...)` and the `h0/h.a[][]` sprite metadata to draw the object's configured image;
- uses `h0/j` bitmap-font helpers for the event text;
- draws additional progress/icon data using `Z/u.K5`, `B5[]`, `C5[]` and the related `b0/u` image resource;
- can draw an attached `Z/e` visual when the inherited entity fields indicate one is active;
- emits the progress-step visual through `m/o.c(0x62,...)` from the update path.

These dependencies reuse the already documented sprite/font/effect renderers. They do not imply that the client owns the event's authoritative progress; the inbound `-34` messages overwrite the state fields.

## 7. Confirmed vs unresolved

**Confirmed statically**
- Scene record type 4 creates `Z/u`, stores it in `b0/l.w`, adds it to `b0/l.H1`, and sends outer `-34` with byte 2.
- `Z/u` is updated and rendered through the world screen's `H1` loops.
- Its separate `Z/G` label is registered in the shared label collection, hit-tested by `b0/l.r`, updated by `Z/G.c`, and dispatches a callback after its countdown reaches zero.
- Clicking that label sends outer `-34` with byte 1.
- Inbound outer `-34` has subcommands 0, 1 and 2 with the field behavior described above.
- Subcommand 1 builds a selectable `b0/t` menu; selecting an option invokes callback `0xd8e48`, which sends outer `0x16` with bytes `[4, selectedIndex, 0]`.
- World reset clears the object pointer and its world/label collections.

**Unresolved**
- Official user-facing name and purpose of the type-4 event.
- Server-side semantics of outer `-34` subcommands 1/2 and outer `0x16`.
- Business meanings and units for the short/int/boolean fields and the two offset arrays.
- Whether the 20-update `-34/2` signal is a poll, progress acknowledgement, keepalive or another server contract.
- Runtime visibility, timing and server-response behavior on a live session.
- The full independent `Z/X` hotspot callback branch sharing `Z/G.m` is outside this report.

No APK, Smali or workflow code was changed. All conclusions are static client-side findings.
