# m/d transient-object manager: concrete subclasses, vectors and screen dispatch

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali and full Smali reference search.

## Prior-document reconciliation

This is a manager-level index of the concrete classes already studied:
- `data-driven-effect-instance-lifecycle-and-world-render.md` — `m/e/m/f`, a separate data-driven effect engine that does not extend `m/d`.
- `nr-effect-transient-frame-animations-m-o-m-g.md` — `m/g` and `m/o`.
- `nr-dart-projectile-flight-and-impact-callback.md` — `m/n`.
- `dialogue-popup-choice-ui-m-b-and-network-callbacks.md` — `m/b`.

The goal is to show which lists actually hold which objects and how the different screen controllers update/draw them, rather than treating all transient visuals as one effect system.

## 1. Base contract and concrete class census

`m/d` is an abstract base with two virtual operations:
- `a(La0/b;)`: draw the object into the game canvas;
- `b()`: advance/update the object.

A full original-Smali superclass search found four direct concrete subclasses:
- `m/g`: short fixed-position animation using the `NR_effect` frame table;
- `m/o`: repeatable fixed-position, entity-following or action-object-following animation using `NR_effect`;
- `m/n`: target-oriented projectile using `NR_dart`, with its own trail particles and impact callback;
- `m/b`: dialogue/popup UI object with text wrapping, scrolling and callbacks.

There is no direct `m/e` inheritance relationship: `m/e) extends a different base/uses its own `m/c) manager and `m/f) definitions.

## 2. Six static vectors and actual producers

`m/d` initializes six static `h0/g` vectors `a` through `f`. The original static callsite search found additions only to two vectors:

| Vector | Confirmed additions | Meaning in the inspected client |
|---|---|---|
| `m/d.a` | `m/g.c()` | Fixed-position two-pass `NR_effect` animation |
| `m/d.b` | `m/o.c/d/f/g()`, `m/n.c()`, `m/b.d()` | Mixed transient animation, projectile and dialogue/popup objects |
| `m/d.c` | No producer found | Deferred-removal queue: `b0/l.g()` removes each queued object from vector `b`, then removes it from `c`; no code that adds to `c` was found |
| `m/d.d` | No producer found | Initialized/traversed; cleared by UI reset paths and referenced by `m/b` cleanup |
| `m/d.e` | No producer found | Initialized and traversed; cleared by world reset |
| `m/d.f` | No producer found | Initialized and traversed; cleared by world reset |

“No producer found” is a static call-graph statement for the decoded APK, not proof that reflection or a runtime-generated path is impossible.

## 3. Update dispatch

The world screen `b0/l.g()` loops over all six vectors and calls `m/d.b()` on each object. This is the main world tick path for `m/g`, `m/o), `m/n) and `m/b`.

The same `m/d.b` vector is also advanced by:
- `b0/B.g()` in its screen/controller update;
- `h0/d.g()` in the corresponding login/selection UI update.

These are not different object types or copied lists: all three controllers read the same static vector `m/d.b`. Each child retains its own update rules, so an `m/b` dialogue page, an `m/n` projectile and an `m/o` animation can coexist in that list but behave differently.

## 4. Render dispatch

The same vectors are drawn through different screen paths:

- `b0/l.d(canvas)` has world render passes over `m/d.f`, `m/d.b`, `m/d.e) and `m/d.d`. The `m/d.b` pass skips `m/b`, because dialogue is drawn by the overlay path. This is where the world-attached `m/o` and `m/n` objects are rendered.
- `b0/y.T(canvas)` draws `m/d.a`; this is the `m/g` fixed-position UI animation path.
- `g0/e.onDraw(canvas)` draws the shared `m/d.b` list for the Android SurfaceView path, with its own skip for the active dialogue object.
- `m/b` is drawn through `b0/y.Z(canvas)` / `g0/e.onDraw(canvas)` using `m/b.a(canvas)`, and through `b0/A.d(canvas)` using its text-only `m/b.g(canvas,offset)` path.

The fact that one class is stored in `m/d.b` does not mean it is rendered by every screen's generic list pass. The dialogue object is deliberately routed through dedicated overlay drawing.

## 5. Reset and cross-screen cleanup

Observed list cleanup:
- `b0/l.A0()` clears vectors `a,b,d,e,f`; it does not clear the deferred-removal queue `c` in the inspected body.
- `b0/l.s0()` clears vector `b` during its own world/UI transition path.
- `b0/t.c()` clears vectors `b) and `d) when the choice-list UI is activated.
- `Z/c.d()` clears vectors `d) and `b) on the relevant callback branch.
- `m/b.b()` removes the dialogue object from vectors `b) and `d) when its completion/lifetime conditions are met.
- Individual `m/g`, `m/o` and `m/n` instances also remove themselves from their owning vectors on their own completion branches.

Vector `d` is therefore part of the dialogue/choice cleanup surface despite no static producer for it being found. Vectors `c/e/f` have no producer in the inspected original APK; `c` is also not cleared by `A0()`.

## 6. Important boundaries

Keep these systems separate even though they may render in the same frame:

| System | Manager/storage | Definition/resource |
|---|---|---|
| `m/g` | `m/d.a` | `NR_effect → b0/l.y1` |
| `m/o` | `m/d.b` | `NR_effect → b0/l.y1` |
| `m/n` | `m/d.b` | `NR_dart → b0/l.w1` |
| `m/b` | `m/d.b` plus dedicated overlay refs | Wrapped text, `Z/z`, `Z/c`, `Z/J` |
| `m/e` | `m/c.a` and entity `V3/P1/Q1` | `effectdata/{id}/data + img.png` |
| `Z/E` / `Z/b` | Owner entity fields `z2/y2` | `NR_dart` / `NR_arrow` via `Z/L` descriptors |

The `m/d` manager is an object-list dispatcher, not a universal effect-definition loader.

## 7. Confirmed vs unresolved

**Confirmed statically**
- Four direct `m/d` subclasses exist in the original APK: `m/g`, `m/o`, `m/n), `m/b`.
- Additions found: `m/g` → vector a; `m/o/m/n/m/b` → vector b.
- The world tick drains `c` as a deferred-removal queue and updates five vectors (`a,b,d,e,f`); separate UI/screen controllers also update vector b.
- World, UI and SurfaceView renderers consume different vectors and deliberately special-case `m/b`.
- The reset/cleanup methods listed above have different vector coverage; `m/d.c` is not cleared by `b0/l.A0()`.

**Unresolved**
- Whether the no-producer vectors `c/e/f` and the clear-only vector `d` are legacy remnants or have a dynamic/reflection producer.
- Whether iteration order/removal during update causes skipped entries under particular runtime conditions, and why the deferred-removal vector `c` has no producer in the static graph.
- Exact lifecycle interactions when multiple screen controllers update the shared vector b during transitions.
- Runtime verification of overlay draw order and list reset timing.

No APK, Smali or workflow code was changed. This closes the original-APK static inventory of the `m/d` manager and its four direct subclasses; it does not collapse the independent `m/e`, `Z/E` or `Z/b` effect/projectile systems into it.
