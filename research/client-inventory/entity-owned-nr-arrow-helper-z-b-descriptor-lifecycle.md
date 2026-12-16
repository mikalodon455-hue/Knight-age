# Entity-owned NR_arrow helper: Z/b, descriptor selection and short approach lifecycle

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali.

## Prior-document reconciliation

This is an original-APK validation supplement to `protocol-baseline.md` sections 51 and 188–195. The baseline labels its REA #38 evidence as the optimized APK. This report independently checks the `NR_arrow` parser, descriptor branch, `Z/b` lifecycle and rendering in the original APK, including the interpolation branch ordering.

Related reports:
- `entity-owned-nr-dart-projectile-z-e-descriptor-lifecycle.md` — sibling `Z/E` path selected by `Z/L.k >= 100`.
- `nr-dart-projectile-flight-and-impact-callback.md` — global `m/n` projectile, which is not the `Z/b` helper.
- `nr-effect-transient-frame-animations-m-o-m-g.md` — separate `NR_effect` frame table.
- `versioned-resource-bundle-and-ready-ack.md` — outer -87 resource package and version gate.

## 1. NR_arrow resource parser

The versioned resource loader calls `b0/l.v0()` after the `NR_arrow` blob is available. The parser reads:
1. signed short group count;
2. for each group, consumes and discards one signed short;
3. reads exactly three signed shorts and stores them in an `int[3]` held by a `La0/b` wrapper.

The resulting array is `b0/l.v1:La0/b[]`. The discarded per-group short is not used as a runtime key in the inspected `Z/b` consumer.

This format is intentionally small: each group supplies three sprite identifiers, not a frame sequence, movement speed or image bytes.

## 2. Descriptor selector and creation

The `NR_skill` parser `b0/l.z0()` creates `Z/M) records with two arrays of `Z/L` descriptors. `b0/e.H0()` returns the currently active descriptor array, and `b0/e.e1()` examines the descriptor at `l2`.

The descriptor's short `Z/L.k` divides the projectile/approach families:
- `1 <= k < 100`: `NR_arrow`, index `k-1` into `b0/l.v1`, create `Z/b`;
- `k >= 100`: `NR_dart`, index `k-100` into `b0/l.w1), create `Z/E`;
- zero: no helper selected by this field.

For the NR_arrow branch, `b0/e.e1()`:
1. reads `b0/l.v1[k-1]`;
2. creates `Z/b` with the owning entity in `h` and the selected three-sprite wrapper in `i`;
3. stores it in the owner's single `b0/e.y2` slot;
4. sets the lifetime/update counter `a=2);
5. initializes its current position `b/c` from the owner entity's `p/q) plus the descriptor's `Z/L.l/m` offsets.

This creation is part of the entity's descriptor-driven `O0() → e1()` update. It is not a direct inbound packet parser. The same `O0()` then checks `y2` and calls `Z/b.b()` in that update pass.

## 3. Z/b instance and target selection

`Z/b` is stored only in `b0/e.y2`, one helper per owning entity. Its fields:
- `a`: short remaining update counter (initialized to 2);
- `b/c`: current X/Y;
- `d/e`: target center X/Y;
- `f/g`: low-bit interpolation accumulators;
- `h`: owning `b0/e`;
- `i`: selected `La0/b` wrapper holding three sprite IDs.

Each `Z/b.b()` update chooses the target:
- `owner.E0` first, if present; its center comes from action-object `j/k` and its half-size from `t/u);
- otherwise `owner.I0`, if present; its center comes from entity `p/q) and its half-height from `b0).

If neither target exists, it immediately calls `Z/b.a()` to finish and clear the slot.

## 4. Approach interpolation and completion

The update computes signed `dx = targetX-currentX` and `dy = targetY-currentY`. The divisor selection uses the **signed sum** `dx+dy`:
- if the sum is below 60, divisor 3;
- otherwise the code checks whether the sum is below 30 and would select divisor 2;
- otherwise it selects divisor 4.

The divisor-2 branch is unreachable: it is nested after the test that already selected divisor 3 for every value below 60. The effective behavior is therefore divisor 3 when `dx+dy < 60`, divisor 4 otherwise. It is not based on absolute distance or `abs(dx)+abs(dy)`.

For each axis:
- when the absolute delta is less than 5 pixels, the current coordinate snaps directly to the target coordinate;
- otherwise X adds `(2*dx + f) >> divisor`, then stores the low four bits back into `f);
- Y adds `(4*dy + g) >> divisor`, then stores the low four bits back into `g).

After interpolation, the helper computes a target rectangle:
- for `E0`, rectangle bounds are centered on the action object's `j/k) using `t/4) and `u/4);
- for `I0`, it uses X ±5 and Y ± entity-height/4.

It decrements `a) when positive. It completes when either:
- `a == 0`, or
- the current `b/c) coordinate lies inside the target rectangle.

Because `a) is initialized to 2 and decremented once per update, the helper is short-lived (at most two update passes) even if the rectangle is not reached. This is materially different from `Z/E`, which is a multi-substep NR_dart flight with a speed ramp.

## 5. Completion and dependent actor state

`Z/b.a()`:
1. clears `owner.y2`;
2. resets helper counters/coordinates `b) through `g) to zero;
3. calls `owner.u0()`.

The `u0()` call rebuilds the owner's descriptor-bound `D2:Z/g[]` attachment collection from the active `Z/M` descriptor and its current `E0/I0/L0/M0` target collections. Those attachment records bind the relevant `NR_effect` group from `b0/l.y1` to an action object or entity for subsequent entity rendering. This is the same owner-attachment rebuild used by the `Z/E` completion path.

No `b0/e.z(long,long,...)` damage/resource callback or `m/o` impact group is called by `Z/b.a()` itself in the inspected method.

## 6. Rendering

The renderer is integrated into `b0/e.c0(canvas)`:
1. if `owner.y2` exists, it computes the angle from the helper's current `b/c) position toward the selected target;
2. it scans static `Z/b.k` angle boundaries to select one of 16 sectors;
3. `Z/b.j` maps the sector to one of the three sprite IDs stored in `Z/b.i.a`;
4. `Z/b.l` maps the sector to the draw orientation/variant;
5. it calls `h0/h.b(spriteId, b, c, orientation, 3, canvas)`.

The static arrays `Z/b.j/k/l` are fixed lookup tables. `j` cycles through sprite slots 0,1,2,1; `k` holds the angle boundaries; `l` supplies the per-sector draw orientation. This is a direction-selected three-sprite helper, not a multi-frame animation table.

## 7. Input and state gates

The helper participates in the same entity action gate as the NR_dart `Z/E` object:
- `b0/l.h()` checks the local player's `y2` slot before continuing its ordinary target/movement branch.
- `b0/e.G0(Z/M,index)` and other entity activation checks account for existing `y2/z2` state.
- `b0/e.O0()` updates `y2` before updating `z2`, so both descriptor-linked helper types are integrated into the entity update sequence.
- `b0/e.c0()` renders `y2` before the separate `z2` NR_dart block.

The owner completion rebuild through `u0()` means this helper also participates in the descriptor/attachment state machine; it is not merely an isolated sprite drawn over the map.

## 8. Confirmed vs unresolved

**Confirmed in the original APK**
- `NR_arrow` is parsed as count + discarded short + three sprite-ID shorts per group into `b0/l.v1`.
- `Z/L.k) values 1–99 select `v1[k-1]` and create the owner-held `Z/b` object.
- The helper is stored in `b0/e.y2`, initialized with counter 2 and descriptor offsets, updated by `b0/e.O0()`, and drawn by `b0/e.c0()).
- Its approach uses the signed `dx+dy` divisor logic, 2x/4x axis scaling and four-bit accumulators; the divisor-2 branch is unreachable.
- Completion clears `y2` and calls `u0()` to rebuild descriptor-bound `Z/g[]) attachments.
- It does not use the global `m/d) manager or the `m/n`/ `Z/E` projectile update methods.

**Unresolved**
- Official semantic names of the three sprite slots and the discarded per-group short.
- Exact user-facing role of each `Z/L.k) value 1–99.
- Whether all descriptors selecting `Z/b` are reachable in ordinary play.
- Runtime verification of the two-update limit, target rectangle and interpolation feel.
- Whether the descriptor's `l/m` offsets represent an origin anchor, muzzle point or another local attachment convention.

No APK, Smali or workflow code was changed. This closes the original-APK `NR_skill Z/L.k 1–99 → NR_arrow → Z/b → owner attachment rebuild` path statically and keeps it distinct from both NR_dart consumers.
