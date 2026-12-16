# Data-driven effect instance lifecycle, update modes and render integration

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali.

## Prior-document reconciliation

This report is a lifecycle/render supplement, not a replacement for existing findings:
- `map-tile-and-effect-asset-formats.md` sections 4–6 already describe packaged `effectdata` roots, the `m/f` binary parser, image pairing and the data-driven frame/offset format.
- `dynamic-image-and-effect-resource-protocol.md` sections 3–4 already close the local-miss → outer `-66` request → outer `-66` response path.
- `entity-lifecycle-movement-and-action-updates.md` already records the entity/action callsites that create `m/e` and `m/o` effects.
- `entity-effect-sprite-group-opcode-minus-63.md` documents the separate `h2/-63` sprite-ID sequence. That protocol is not this `m/e` effect-definition cache.

The missing layer was how a parsed effect definition becomes an active instance, how its update modes advance/finish, how instances attach to entities or the world layer, and how the world/entity renderers consume them.

## 1. Two effect-instance constructors, one shared definition cache

`m/e` is an effect **instance**. `m/f` is the parsed, reusable **definition** (sprite rectangles, frame sequences, timing/variant arrays and bitmap). The static `m/e.z` vector stores `m/f` definitions keyed by `m/f.f` (effect ID); `m/e.b(id)` performs a linear lookup.

There are two distinct constructors:

| Constructor | Field mapping established from assignments | Storage / role |
|---|---|---|
| `m/e(int id, int x, int y, int layer, int repeat, int delay)` | `a=id`, `i=x`, `j=y`, `o=layer`, `k=repeat`, `l=delay`; initial update mode `b=1), except ID 78 selects mode 5 | Caller usually inserts it into global `m/c.a`; world-layer effect |
| `m/e(int id, b0/e owner, int layer, int repeat, int delay, byte mode)` | `a=id`, `f=owner`, `o=layer`, `k=repeat`, `l=delay`, `p=mode`; initial `b=4), except ID 78 selects mode 5 | Attached to an entity-owned effect collection or a dedicated entity slot |

Both constructors share the same definition lookup/load path. A definition is loaded once into `m/e.z`; instances reference it by ID rather than duplicating the parsed frame tables.

### Definition cache and eviction bookkeeping

- `m/e.z`: vector of `m/f` definitions. A constructor searches it before opening assets or requesting the server.
- `m/e.A`: string IDs used as an eviction-order queue by the global constructor. When this queue exceeds 20 entries, the constructor finds the oldest ID in `z`, removes that definition if present, removes the oldest queue entry, then appends the new ID.
- `m/e.B`: unique string IDs used during the current world/session effect usage. The constructor adds an ID only if it is not already present. `f0/a.g()` clears this list together with the global effect-instance vector on its reset path.
- `m/e.C`: a vector referenced by the frame/timer method in `f0/a`; no producer or consumer that establishes its semantic role was found in the traced paths. It is intentionally left unnamed.

The inbound resource/update dispatcher also trims `m/e.z` when it exceeds 15 entries by removing the first five entries. Thus there are two observed cache-pressure paths: constructor-side bookkeeping through `A`, and inbound-dispatch cleanup. Their combined runtime policy is not established.

## 2. Definition resolution and resource request dependency

On a cache miss, the constructors:
1. create `m/f` and retain the original effect ID in `m/f.f`;
2. build `/x{scale}/effectdata/{pathId}/data`, where scale comes from `La0/b.h`;
3. for IDs 42–46 inclusive, substitute path ID 106; other IDs use their own numeric directory;
4. load the data stream locally, selecting `m/f.d(path)` for IDs 101–199 and `m/f.c(path)` otherwise;
5. load `/x{scale}/effectdata/{pathId}/img.png` into `m/f.a`;
6. if the data stream is absent, request outer `-66` with the original effect ID as a short;
7. insert the `m/f` definition into `m/e.z`.

The request/response binary schema and alternate response parser are already documented in `dynamic-image-and-effect-resource-protocol.md`; this report does not duplicate that schema.

A definition can therefore exist in `z` while its parsed arrays or bitmap are still absent. The instance update and draw methods check those dependencies separately; an instance may be present but not advance or draw until the required definition data arrives.

## 3. Global world effects: creation, update and layer rendering

`m/c.a(Lm/e;)` appends a global instance to the static `m/c.a` vector. The original client has many producers across `b0/l`, `b0/e`, `b0/s`, `b0/u`, `b0/y`, `b0/c`, `b0/d`, `b0/i`, `Z/z`, `Z/V`, `a0/a` and `M/a`. Their exact gameplay trigger remains in each caller; this is a shared rendering/timing engine rather than a single skill.

Update:
- `b0/l.g()` iterates the global `m/c.a` vector and calls `m/e.e()` on each instance during the world tick.
- The loop is index-based over a vector whose members can remove themselves on completion. Static code shows that removal can occur inside `e()`; runtime behavior when an element is removed during iteration is not established beyond the actual loop order.

Draw:
- `f0/a`'s scene-layer render loop calls `m/c.b(canvas, xOffset, yOffset, layerIndex)`.
- `m/c.b` scans the global vector and draws only instances whose `m/e.o == -layerIndex).
- It skips instances with `n == false), then looks up the definition and requires a non-null `m/f.a` bitmap.
- The renderer passes current frame `h`, position `i/j` plus camera offsets, orientation/variant `q`, and layer `o` into `m/f.a(...)`.

This gives the global effect path end-to-end:
`producer → m/c.a vector → b0/l.g → m/e.e update → f0/a layer pass → m/c.b → m/f.a → La0/b bitmap draw`.

## 4. Entity-attached effects: owner state, update and draw

The entity constructor overload stores its owner in `m/e.f`. The common entity effect collection is `b0/e.V3`; `b0/e.N0()` iterates that vector and calls `m/e.e()` for every instance. `b0/e.O0()` invokes `N0()` as part of the entity update sequence. The world update loop calls `O0()` for active entities, including the specialized `b0/s` and `Z/z` subclasses through their superclass path.

The entity renderer `b0/e.c0(canvas)` has dedicated loops over entity effect instances and calls `m/e.d(canvas)` under per-instance conditions. For the `V3` collection, the draw branch checks the effect's `o` and `p` fields and the entity's current animation/state `w`; another loop draws only IDs at or above 201. This is separate from the global `m/c.a` layer pass.

There are also two dedicated entity slots:
- `b0/e.P1`: a locally generated effect created when entity flag `B3` is active. The entity update calls `e()` and then follows the entity's current `p) and computed Y position.
- `b0/e.Q1`: created from the entity-keyed `Lf0/a.q0` string table when `C3` is active. The two parsed comma-separated shorts select the effect ID and a duration in seconds; the code converts the duration to milliseconds and stores an absolute deadline in `m/e.r`. Each update follows the entity position; when the deadline has passed, the slot is cleared and the keyed table entry is removed.

The full semantics of entity flags `B3/C3` and the server/gameplay names of those two effects are not established by this renderer trace.

### Entity h2 refresh/reset path

Static `m/e.a(b0/e)` is called after entity appearance/effect updates, including the outer `-64` h2 setter. It:
1. loops through IDs 201–1999 and calls the entity's `p0(0,id)` reset helper;
2. if `h2` is in the half-open interval [201, 2000), constructs an owner-attached `m/e` using that h2 ID;
3. changes the instance to update mode 5, clears the corresponding part slot for that ID, and appends the instance to `b0/e.V3`.

This is the entity-bound `h2) / `m/e` path. It is distinct from the render-triggered `h2/-63` short sprite-ID lookup described in `entity-effect-sprite-group-opcode-minus-63.md`; both can be driven by the same entity field.

## 5. Instance update state machine

`m/e.e()` is the per-instance update method. It uses obfuscated integer `b` as an update mode, `g` as the current sequence index, `h` as the selected frame/value, `m` as a delay/repeat counter, `k` as a repeat/control count, `l` as an interval/control value, and `n` as the active/drawable flag. These are descriptive aliases only; the original field names are retained.

### Definition and sequence selection

- For effect IDs 42–46, update bypasses the normal definition/bitmap gate and calls `c()`, which selects `h` from one of five hard-coded ten-entry arrays (`s/w` family) according to the effect ID, increments `g`, and wraps `g` to zero after ten entries.
- For other IDs, update requires an `m/f` definition and a non-null bitmap.
- In mode 5, the sequence comes from `m/f.e[owner.w]`; out-of-range owner state falls back to index 0, and a null variant falls back to a one-element zero array.
- Other modes use `m/f.d` as the sequence/timing array.

### Observed mode behavior

| `b` mode | Behavior directly visible in `e()` |
|---:|---|
| 0 | Uses `c/d` as an index interval and checks the local player against a 100×100 region around the instance position. It advances/wraps the index and toggles `e` when the region condition is met. |
| 1 | Advances the selected sequence; on terminal frame, `k == 1` disables the instance. Other repeat values use the repeat/delay branch. |
| 2 | Advances the sequence and increments `m`; when `m == l`, resets `m` and selects a small random `q` value. On terminal frame it resets `g` and returns, preserving the looping instance. |
| 3 | Advances the sequence and disables the instance on terminal frame. |
| 4 | Follows the owner entity's current `p/q` position and advances the selected sequence. It uses `k/l` to repeat or decrement the remaining count; terminal completion can call owner `p0(0,effectId)`. |
| 5 | Selects the owner animation-state variant, positions the effect relative to the owner's facing and `v3` byte, advances the sequence, and applies the repeat/termination rules shared with mode 4. |

The state machine includes special sound behavior: when the selected index reaches half the sequence length for effect IDs 62–65, it plays sound ID 30 at volume 0.5. The packaged audio inventory and missing sound IDs are documented in `audio-subsystem.md`.

When an instance reaches the end:
- modes 0 and 3 set `n=false`;
- instances with `l == -1` are removed from the global `m/c.a` vector;
- mode 2 resets its sequence index and returns as a loop;
- modes 1, 4 and 5 use the configured repeat/control values to reset or decrement their state;
- exception handling prints an `Effect.update` diagnostic and removes the instance from the global vector.

These terminal branches are static behavior. Whether every mode is used by ordinary play is not runtime-verified.

## 6. Rendering one effect instance

`m/e.d(canvas)`:
1. returns immediately if `n == false);
2. looks up the shared `m/f` definition by `a);
3. returns if the definition or its bitmap is missing;
4. calls `m/f.a(h, i, j, q, o, canvas)` inside an exception guard.

The `m/f.a` renderer:
- selects the `LH/b` frame sequence at index `h);
- iterates its frame entries;
- resolves each frame's byte sprite key against the `m/k[]` source-rectangle table;
- draws the matching source rectangle from the effect bitmap;
- adds the per-frame signed-short X/Y offsets to `i/j);
- branches on `q` to apply orientation/mirroring/position adjustment;
- uses `o` to choose the drawing branch, including the special no-flip path when `o == -1).

The parser layout and rectangle/sequence record formats are already documented in the map/effect asset report; this section closes the instance-to-render connection.

## 7. Reset, cleanup and cache boundaries

- `f0/a.g()` clears the global `m/c.a` effect-instance vector and the `m/e.B` used-ID vector during its screen/game reset path. It does not clear `m/e.z` in the observed code.
- The inbound dispatcher has a separate cache-pressure cleanup for `m/e.z`, removing five oldest entries after the cache size exceeds 15.
- The global instance removes itself from `m/c.a` on selected terminal modes. Entity-owned instances live in `b0/e.V3`; their update/render lifetime is tied to the owning entity collection and its reset path.
- The h2 refresh helper resets the owner's part slots before appending the new instance; it does not globally clear unrelated entities' effect instances.
- The `m/e.A/B/C` vectors are bookkeeping vectors, not parsed frame data. Do not conflate them with `m/e.z` or `m/c.a`.

## 8. Confirmed vs unresolved

**Confirmed statically**
- `m/e` instances and `m/f` definitions are separate objects with a shared effect-ID cache.
- The constructors map world coordinates/layer/repeat/delay or owner/layer/repeat/delay/mode into distinct instance forms.
- Local definition loading, path alias 42–46 → 106, and missing-definition outer -66 request behavior.
- Global instances are updated by `b0/l.g()` and drawn by `f0/a` layer calls through `m/c.b()`.
- Entity-attached instances are updated through `b0/e.O0() → N0() → m/e.e()` and drawn through `b0/e.c0() → m/e.d()`.
- h2 refresh creates an owner-attached mode-5 effect for IDs 201–1999; this is distinct from outer -63 sprite-group retrieval.
- The update method has six observed mode values, frame/repeat state, a special 42–46 updater and an audio trigger for IDs 62–65.

**Unresolved**
- Authoritative semantic names for effect IDs and update modes.
- Full meaning of every `m/e` field, especially `o/p/k/l` across all producers.
- Runtime behavior when an effect definition is requested while multiple instances are created before its response arrives.
- Whether all constructor callsites/modes are reachable in ordinary sessions.
- Full semantic mapping of all effect-producing callsites across combat, UI, scene events and server handlers.
- The exact producer/consumer role of `m/e.C`.
- Runtime verification of cache eviction order, animation timing and owner-removal cleanup.

No APK, Smali or workflow code was changed. This closes the data-driven `m/e/m/f` effect-instance lifecycle path statically; it does **not** close the separate `m/o` transient visual-effect family or every effect producer.
