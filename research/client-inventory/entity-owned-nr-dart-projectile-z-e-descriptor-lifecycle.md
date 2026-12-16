# Entity-owned NR_dart projectile: Z/E, descriptor selection and owner completion

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali.

## Prior-document reconciliation

This is an original-APK validation supplement to `protocol-baseline.md` sections 51 and 189–195. The baseline explicitly identifies its REA #38 evidence as the optimized APK; this report independently verifies the entity-owned `Z/E` consumer in the original APK and adds its exact descriptor source, owner slot, update/draw calls, completion callback and input gates.

Related original-APK reports:
- `nr-dart-projectile-flight-and-impact-callback.md` — the other `NR_dart` consumer, global `m/n`, with its own lifetime, impact sentinels and target callback.
- `nr-effect-transient-frame-animations-m-o-m-g.md` — the `NR_effect` frame table used by related impact/attachment visuals.
- `versioned-resource-bundle-and-ready-ack.md` — six-blob package and version gate, including `NR_dart` and `NR_skill`.

The two NR_dart consumers must remain separate: `m/n` is a global `m/d.b` object; `Z/E` is stored in one entity field `b0/e.z2` and is driven by an active `NR_skill` descriptor.

## 1. Descriptor source: NR_skill → Z/M → Z/L

The original `b0/l.z0()` parser reads `NR_skill` into `b0/l.u1:Z/M[]`. Each `Z/M` record contains:
- a short key `Z/M.a` (with the observed special remap for key `0x0457`);
- a short `Z/M.b` (defaulted to 80 when nonpositive);
- two arrays `Z/M.c` and `Z/M.d` of `Z/L` descriptor records.

Each `Z/L` descriptor stores one signed byte `a` followed by twelve signed shorts `b) through `m`. The active descriptor array is returned by `b0/e.H0()`: it selects `Z/M.c` or `Z/M.d` according to the entity's `E2` state, but returns null unless both active descriptor pointers `B2/C2` exist.

The entity's `b0/e.e1()` examines the current descriptor at `l2`. Several descriptor fields select the ordinary `NR_effect` animation groups; field `Z/L.k` selects a different projectile resource family:
- `Z/L.k == 0`: no projectile selected by this field;
- `1 <= Z/L.k < 100`: separate `NR_arrow` / entity-owned `Z/b) path (protocol-baseline section 188; not this report);
- `Z/L.k >= 100`: entity-owned `NR_dart` path described below.

For the NR_dart branch, the selected definition index is `Z/L.k - 100`, directly into `b0/l.w1:Z/d[]`. The table itself is loaded by the already documented `b0/l.w0()` parser.

## 2. Creation in b0/e.e1()

`b0/e.e1()` is called from the entity update `b0/e.O0()` in multiple state branches. When the current `Z/L.k` is at least 100, it:
1. resolves the active `Z/L` descriptor and calculates the selected `Z/d` index as `k-100`;
2. resolves the current target from `b0/e.E0` first, otherwise `b0/e.I0`; these target types implement the shared `b0/n` coordinate/size interface;
3. calculates a spawn point from the owner entity's current X and the descriptor's `Z/L.l/m` offsets, including a target/facing-dependent Y adjustment;
4. creates a new `Z/E` object, stores the owner in `Z/E.a`, the selected `Z/d` definition in `Z/E.b`, a fresh trail vector in `Z/E.c`, the active `Z/M` descriptor in `Z/E.l`, the starting coordinates in `g/h`, and the definition speed in `f`;
5. calculates the initial angle from the spawn point to the selected target using `b0/C.b(dx,dy)`;
6. sets `Z/E.k=true` and stores the object in the owner's single `b0/e.z2` field.

This is not a network packet parser. It is a client-side consequence of the entity's active `NR_skill` descriptor state, which itself is activated/updated through the separate outer -45 control path documented in protocol-baseline sections 190–195.

## 3. Owner slot and lifecycle integration

Unlike `m/n`, `Z/E` is not inserted into `m/d.b`. It is stored as the single `b0/e.z2` reference on its owner entity.

Update chain:
- `b0/l.g()` advances the entity world update.
- `b0/e.O0()` invokes `e1()` to refresh descriptor-driven state and, when `z2` is present, invokes `Z/E.b()`.
- `Z/E.b()` returns immediately when `Z/E.k) is false.

Draw chain:
- `b0/l.d(canvas)` renders active entities.
- `b0/e.c0(canvas)` checks the owner's `z2` slot and draws it when `Z/E.k) is true.
- The draw code uses the same `Z/d` frame/particle arrays and `m/n.d()` direction-sector mapping as the global `m/n` renderer, but reads the position and particle vector from the `Z/E` instance.

Input/state gates:
- `b0/l.h()` checks the local player's `z2` slot before ordinary world target/movement handling; an active `Z/E` therefore suppresses that normal input branch.
- `b0/e.G0(Z/M,index)` refuses a new local-player descriptor activation while `z2` is already present.
- Other entity state guards in `b0/e.A()` and `b0/l.g()` also check the active `z2` slot before continuing certain action/target paths.

## 4. Update and steering in Z/E.b()

`Z/E.b()` is structurally similar to `m/n.b()`, but it is a separate implementation and has no `m/n` global timer counter.

Target selection:
- If the owner has `E0`, it takes priority; otherwise it uses `I0`.
- If neither target exists, it calls the completion method `Z/E.a()`.
- Target coordinates come from `b0/n.c/g/f`. The projectile aims toward a point offset horizontally by 10 pixels from the target and vertically toward the target's upper half.

Substeps and movement:
1. Performs up to `Z/d.h` substeps per update.
2. If `Z/d.c` is nonempty, creates an `m/p` trail particle at the current position.
3. Computes the target delta and terminates when both absolute X and Y deltas are below 20 pixels.
4. Otherwise calculates the desired angle using `b0/C.b()`, turns by at most 15 degrees along the shorter direction, and normalizes through `b0/C.e()`.
5. Increases speed `f` by `0x400` per substep until it reaches `0x2000`.
6. Uses `b0/C.d/m()` fixed-point trigonometric components and a 10-bit fractional accumulator (`i/j`) to advance `g/h`.

The turn adjustment includes the same 90-degree / squared-distance shortcut found in `m/n`; it is not a different pathfinding algorithm. No explicit 60/600 lifetime counter is present in this `Z/E.b()` implementation. Completion is based on the near-target test or loss of the target reference.

Trail particles are aged after the substep loop and removed when their age reaches `Z/d.c.length`, matching the shared `m/p` holder semantics.

## 5. Arrival callback and owner reset: Z/E.a()

When the projectile arrives:
- If the target is `I0` and that entity's `f0` flag is true, the code calls `I0.z(I0.T, 0, I0.V, I0.U)`. This reuses the already inspected entity callback: it subtracts the first long from entity field `L`, subtracts zero from `K`, applies the stored boolean flags, and runs its associated local feedback/impact effects.
- If the target is `E0` (`b0/u`), this specific entity-long callback is not invoked by the shown branch.
- The completion method may play sound ID 17 at volume 0.5 when the owner's X is within the current world horizontal bounds and the owner's `G2` flag is false.
- It calls `owner.u0()`, which rebuilds the owner's `D2:Z/g[]` attachment list from its active `Z/M` descriptor and current `E0/I0/L0/M0` target collections. Those `Z/g` entries bind the descriptor-selected `NR_effect` group from `b0/l.y1` to an action object or entity for subsequent rendering.
- It clears or adjusts owner flags `G2/G1` according to the local-player and animation-state conditions.
- If owner state `z == 2`, it checks the local player's `D0` value; values 77–83 suppress the world movement callback. Otherwise, and for other owner `z` values, it calls `b0/l.j(g,h)` with the projectile endpoint.
- Finally it clears `owner.z2`, `A2`, `B2` and `C2`, then calls `owner.L0()` to complete the actor-state reset.

Thus the projectile's completion is also an owner-action transition, not just removal of a sprite. It can rebuild descriptor-bound `NR_effect` attachments and optionally resume world movement.

## 6. Exact separation from global m/n

| Property | Global `m/n` | Entity-owned `Z/E` |
|---|---|---|
| Source | Explicit factory `m/n.c(...,groupIndex)` | Current `Z/M → Z/L` descriptor in `b0/e.e1()` |
| NR_dart index | Direct zero-based `w1[groupIndex]` | `Z/L.k - 100` |
| Storage | `m/d.b` vector | Single owner field `b0/e.z2` |
| Update | `b0/l.g() → m/d.b → m/n.b()` | `b0/e.O0() → Z/E.b()` |
| Render | `b0/l.d() → m/d.b → m/n.a()` | `b0/e.c0() → Z/E` draw block |
| Arrival | Optional two-long `b0/e.z(n,o,false,true)`; sentinels -1/-100; m/o groups 80/81 | If target I0 is local, `I0.z(T,0,V,U)`; then owner action reset and optional world `j(g,h)` |
| Timeout | 60 or 600 substep counter depending on `b0/J.q` | No equivalent counter found in `Z/E.b()`; near-target or missing-target completion |

They share the same `Z/d` table, fixed-point math helpers, `m/p` trail holder and renderer primitives. They do not share an instance object, manager vector, update method or completion policy.

## 7. Confirmed vs unresolved

**Confirmed in the original APK**
- `NR_skill` parser `b0/l.z0()` creates `Z/M` records with two `Z/L[]` descriptor arrays.
- `b0/e.H0()` returns the active descriptor array; `b0/e.e1()` recognizes `Z/L.k >= 100` as the NR_dart branch and selects `w1[k-100]`.
- The projectile is stored in `b0/e.z2`, updated by `b0/e.O0()`, and drawn by `b0/e.c0()).
- `Z/E.b()` follows `E0/I0`, creates/ages trail particles, steers in 15-degree increments, accelerates to `0x2000` and uses 10-bit fixed-point movement.
- Arrival can invoke `I0.z(T,0,V,U)`, then `Z/E.a()` performs owner action cleanup, `u0()` attachment rebuilding and optional world movement.
- World input and local descriptor activation are gated while this slot is active.

**Unresolved**
- Official meaning of `Z/L.k` and the semantic names of each NR_dart group selected by `k-100`.
- Full semantic mapping of owner flags `G1/G2/A2`, state `z), and the `D0) exclusion range 77–83.
- Whether every `Z/L.k >=100` descriptor branch is reachable in ordinary play.
- Runtime verification of the 20-pixel arrival test, speed ramp, audio and owner reset.
- The separate `NR_arrow/Z/b` entity-owned path for `1 <= Z/L.k < 100` remains a sibling branch requiring its own original-APK trace.

No APK, Smali or workflow code was changed. This closes the original-APK `NR_skill descriptor → Z/E → NR_dart → target/owner completion` path statically; it does not merge it with `m/n` or declare the NR_arrow sibling complete.
