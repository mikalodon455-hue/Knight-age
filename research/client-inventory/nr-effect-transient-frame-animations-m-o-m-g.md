# NR_effect frame-table consumers: transient m/o and m/g animations

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali.

## Prior-document reconciliation

This report follows dependencies already present in the research:
- `versioned-resource-bundle-and-ready-ack.md` sections 1–2: outer -87 writes `NR_effect`; `b0/l.y0()` invokes `b0/l.x0()` after the four version comparisons pass.
- `entity-lifecycle-movement-and-action-updates.md`: records `m/o` as a transient visual family used by despawn/action/entity updates, but leaves the exact effect arguments and lifecycle open.
- `data-driven-effect-instance-lifecycle-and-world-render.md`: documents the separate `m/e/m/f` data-driven effect-definition engine.
- `audio-subsystem.md`: records the shared per-frame effect counter's adjacent sound callsites only where applicable.

The `NR_effect` frame table is not the `effectdata/{id}/data + img.png` format used by `m/e/m/f`. It is a compact frame-sequence table consumed by the `m/g` and `m/o` classes.

## 1. Resource path and binary table

The resource pipeline is:

`outer -87 bundle → app-private NR_effect file → b0/l.y0 version gate → b0/l.x0() → b0/l.y1:La0/b[]`.

`b0/l.x0()` reads `NR_effect` through `LM/a.C("NR_effect")) into a `DataInputStream`. The parser reads:
1. signed short: number of animation groups;
2. for each group:
   - signed short: consumed and discarded by this parser;
   - signed byte: number of frame records;
   - for each frame: signed short into `Z/e.c`, signed byte into `Z/e.a`, signed byte into `Z/e.b`.

Each group is represented by a `La0/b` wrapper whose `a` field contains a `Z/e[]) frame array. The parser closes the stream on the normal path and catches parsing exceptions. It does not expose a named semantic for the discarded per-group short.

The consumers index `b0/l.y1` with `effectGroupId - 1`. Their first argument is therefore a **one-based group selector**, not an outer network opcode or an `m/e` effectdata ID.

## 2. Shared transient-animation manager

`m/d` is an abstract manager base with six static `h0/g` vectors (`a` through `f`). It defines two abstract operations:
- `a(canvas)`: draw one instance;
- `b()`: advance/update one instance.

The world controller `b0/l.g()` iterates the six vectors and invokes `m/d.b()` on their members. The world renderer `b0/l.d(canvas)` has separate passes that invoke `m/d.a(canvas)` on selected vectors. The two classes in this report occupy different manager vectors:
- `m/g` instances are stored in `m/d.a`;
- `m/o` instances are stored in `m/d.b`.

The world reset helper `b0/l.A0()` clears vectors `m/d.a`, `m/d.b`, `m/d.d`, `m/d.e` and `m/d.f`. It does not clear `m/d.c` in the observed body. `A0()` is called from the surface reset path `f0/a.g()` and from an inbound transition branch in `a0/a.n()`.

## 3. m/o: flexible transient sprite animation

### Instance fields and creation entry points

`m/o` extends `m/d`. Its relevant fields are:
- `g`: selected `La0/b` frame group from `b0/l.y1`;
- `h`: current frame index;
- `i/j`: draw position;
- `k`: optional owning `b0/e` entity;
- `l`: optional owning `b0/u` action object;
- `m`: signed-short repeat count;
- `n`: extra integer passed into the sprite draw helper.

The static factory methods are distinct creation modes:

| Factory | Arguments stored | Owner/follow behavior |
|---|---|---|
| `m/o.c(group,x,y,repeat)` | group `group-1`, fixed `i=x,j=y,m=repeat` | Fixed world position |
| `m/o.d(group,entity,repeat)` | group `group-1`, `k=entity,m=repeat` | Follows entity position |
| `m/o.f(group,action)` | group `group-1`, `l=action,m=1` | Follows `b0/u` action-object position |
| `m/o.g(group,x,y,extra)` | group `group-1`, fixed position, `m=1,n=extra` | Fixed position with extra draw parameter |

Each factory creates an `m/o` and appends it to `m/d.b`. The factories do not check that `b0/l.y1` exists or that the one-based group index is in range; correctness depends on valid IDs and resource initialization by their callers.

### Update and lifetime

`m/o.b()`:
1. increments `h);
2. compares it with the selected group's `Z/e[]) length;
3. when the final frame has passed, decrements repeat count `m);
4. removes the instance from `m/d.b` if the repeat count is now zero or negative, otherwise resets `h=0) for another loop.

There is an additional stale-entity cleanup check every 11 global frames (`Lf0/a.M % 11 == 0)). If `k) is non-null, is not the local player, and is no longer contained in `b0/l.D1`, the animation is removed from `m/d.b`. The code does not perform that same check for the optional `b0/u` owner `l`; its lifetime is governed by the other action-object lifecycle.

### Position following and drawing

`m/o.a(canvas)`:
- when `k) is present, refreshes `i/j` from entity `p/q), adding the current vertical render offset to Y;
- when `l) is present, refreshes `i/j` from action-object `j/k), also adding that vertical offset;
- gets the current `Z/e` frame at index `h);
- adds frame offsets `Z/e.a` and `Z/e.b` to the stored position;
- calls `f0/a.n(x,y)` as a visibility/onscreen gate;
- passes the frame's `Z/e.c` value, adjusted coordinates, `n` and the canvas to `h0/h.b(...)` for the actual sprite draw.

The renderer also shares the world frame's draw-budget counter `b0/l.R2`. At scale 1, each `m/o.a()` increments the counter and draws only while it remains below 11. Since `b0/l.d()` resets `R2=0` at the start of the world render, this path permits at most ten `m/o` draws per frame, subject to earlier consumers of the same counter. At other scales the `m/o` method does not increment the counter.

## 4. m/g: fixed two-pass transient animation

`m/g` is a smaller sibling class using the same `b0/l.y1` table and the same `m/d) lifecycle:
- factory `m/g.c(group,x,y)` indexes `group-1`, stores a fixed position, sets repeat count `k=2), and appends the instance to `m/d.a);
- `m/g.b()` advances the frame index, decrements `k) at the end of the sequence, and either removes the instance or resets its frame index for the second pass;
- `m/g.a(canvas)` adds the selected `Z/e) frame offsets and calls `h0/h.b(...)` to draw.

At scale 1, `m/g.a()` shares `b0/l.R2` and draws only while the counter is below 8. This cap is stricter than the `m/o` threshold and is shared with other consumers in the same frame. The only two direct `m/g.c` callsites found are in `b0/y.p1()`; the two branches create this two-pass animation at their supplied UI coordinates.

## 5. Producer inventory for m/o

A full original-Smali callsite search found 79 calls across the four factories:

| Factory | Calls | Producer classes/methods with calls |
|---|---:|---|
| `m/o.c` | 50 | `b0/e.O0()` (22), `a0/a.n()` (8), `b0/l.w()` (2), `b0/u.D()` (2), `b0/c.F()` (2), `b0/d.F()` (2), `b0/a.F()` (2), `M/a.V()` (2), plus `b0/l.O0()`, `b0/x.F()`, `b0/c.D()`, `b0/d.D()`, `b0/a.D()`, `b0/e.G0()`, `Z/u.O0()`, `Z/m.i()` (one each) |
| `m/o.d` | 22 | `b0/e.g1()` (7), `b0/e.O0()` (4), `a0/a.k()` (3), `m/n.b()` (2), `b0/l.z()` (2), and `b0/e.Y()`, `b0/e.y()`, `b0/e.z(JJZZ)`, `M/a.V()` (one each) |
| `m/o.f` | 3 | `b0/u.H()` (3) |
| `m/o.g` | 4 | `Z/V.b()` (3), `b0/e.S0()` (1) |

The table is an exhaustive static callsite count for these four methods, not a full semantic interpretation of every caller's group ID. Existing entity/action and protocol reports retain the gameplay context for many of those producers. `m/n.b()` is a separate producer family and is not declared fully understood by this report.

## 6. Boundaries from the other effect systems

Do not merge these three mechanisms:

1. **`m/g` / `m/o`:** compact `NR_effect` frame table, `Z/e[]` frame entries, six `m/d) manager vectors; `m/o` supports fixed/entity/action-object anchors.
2. **`m/e/m/f`:** `effectdata/{id}/data + img.png`, parsed rectangle/sequence definitions, shared definition cache and per-instance update modes; see `data-driven-effect-instance-lifecycle-and-world-render.md`.
3. **`h2/-63`:** server-supplied short sprite-ID arrays cached in `La/b.g`; see `entity-effect-sprite-group-opcode-minus-63.md`.

All three can contribute to one scene, but their loaders, payload schemas, caches and lifetimes differ.

## 7. Confirmed vs unresolved

**Confirmed statically**
- `NR_effect` is written by the -87 resource package and parsed by `b0/l.x0()` into one-based `b0/l.y1` animation groups.
- Each frame record contains a short plus two signed bytes stored in `Z/e.c/a/b`.
- `m/o` and `m/g` consume the shared table but use separate vectors, factories, update logic and draw budgets.
- `m/o` can follow a world entity or transient action object; its entity-owner cleanup checks membership in the active entity registry.
- `b0/l.g()) updates the manager vectors, `b0/l.d()) renders them, and `b0/l.A0()) clears the `m/d.a) and `m/d.b) lists among its reset operations.
- The four `m/o` factories have 79 static callsites in total; `m/g.c) has two.

**Unresolved**
- Meaning of the discarded per-group short in `NR_effect`.
- Official names/visual meaning of group IDs and frame IDs.
- Whether the `R2` draw caps are performance limits, prioritization rules or legacy throttles.
- Exact behavior if a factory runs before `NR_effect` has been parsed or receives an out-of-range group ID.
- Full semantic interpretation of every `m/o` producer and the separate `m/n` producer/particle system.
- Other `m/d) subclasses/vectors (`m/n`, `m/b` and remaining vector types) are not declared closed here.

No APK, Smali or workflow code was changed. This closes the `NR_effect → m/g/m/o` frame-table consumer path statically; it does not close the entire transient visual/UI manager family.
