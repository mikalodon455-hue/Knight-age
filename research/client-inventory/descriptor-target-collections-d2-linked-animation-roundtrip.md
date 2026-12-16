# Descriptor target collections, D2 linked animations and selection roundtrip

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali.

## Prior-document reconciliation

This report expands the original-APK path behind existing protocol findings:
- `protocol-baseline.md` section 99 describes `b0/e.u0()` local selection and outbound 0x36/-60 messages, including the combined -4/0x43 branch that is coded but unreachable from the local exclusive construction.
- `protocol-baseline.md` section 160 describes inbound outer 0x36 and its target-object indices.
- `protocol-baseline.md` sections 190–195 describe the `NR_skill` / `Z/M` activation family.
- `entity-owned-nr-arrow-helper-z-b-descriptor-lifecycle.md` and `entity-owned-nr-dart-projectile-z-e-descriptor-lifecycle.md` show that both projectile helper completions call `b0/e.u0()`.
- `nr-effect-transient-frame-animations-m-o-m-g.md` documents the `NR_effect` frame table used by the linked `Z/g` entries and the transient `m/o` effects.

This report closes the remaining attachment layer: who populates the target arrays, how `u0()` turns them into `D2/Z/g` entries, what each entry triggers/updates/draws, and how the small `/e/sp*.png` marker animation is queued.

## 1. Target collections and their producers

The entity `b0/e` has two arrays:
- `L0:b0/u[]`: selected transient action objects;
- `M0:b0/e[]`: selected entity targets.

They are populated by two inbound outer-message branches in the original dispatcher `a0/a.n()`:

### Outer 0x36 (54): action-object target list

The `a0/a.n()` sparse-switch maps outer `0x36` to `sswitch_4`. Its payload handling is:

1. read owner entity ID (int32), resolve it through `b0/l.D(id)`; if absent, release/return;
2. read unsigned-byte skill index and resolve `b0/l.u1[skillIndex]` (`Z/M`);
3. inspect map-cell flag mask `2` at the owner's current position and call `owner.G0(Z/M,0)` or `owner.G0(Z/M,1)` according to that bit;
4. read up to ten signed-byte indices into global action-object registry `b0/l.G1`;
5. collect the successfully resolved `b0/u` objects into `owner.L0`;
6. clear `owner.I0` and set `owner.E0` to the first collected object.

The handler also updates the owner's facing `x` from the first selected action object's X relative to the owner. The fixed ten-entry loop is not preceded by a count field; parsing is guarded by a local exception path, and the final `L0` array contains the successfully collected prefix.

### Outer -60: entity target list

The `a0/a.n()` packed-switch maps outer `-60` to `pswitch_45`. Its payload is:

| Order | Wire type | Use |
|---:|---|---|
| 1 | int32 | owner entity ID |
| 2 | unsigned byte | `Z/M` skill index |
| 3 | signed byte | number of target entity IDs |
| 4 | repeated int32 | target entity IDs, count times |

The handler resolves the owner, applies a pending `N1` waypoint adjustment to its current position state when present, checks map-cell flag mask `2` and calls `G0(Z/M,0/1)`, then resolves the listed entity IDs through the local-player singleton or `b0/l.D(id)`. It stores valid targets in `M0`, clears `E0`, sets `I0` to the first target and updates owner facing from the first target's X coordinate.

These are inbound response/assignment layouts. They are not the same payload shapes as the outbound local selection requests below, despite reusing the same outer IDs.

## 2. Local selection and outbound request branch in u0()

`b0/e.u0()` first resolves the descriptor to use: `C2`, unless an active `z2:Z/E` exists, in which case it uses `z2.l`.

For the local player (`f0 == true`), it constructs two temporary vectors with an exclusive choice:
- if `I0` exists, it adds that entity to the entity vector;
- otherwise, if `E0` exists, it adds that action object to the object vector.

It then creates `D2:Z/g[]` entries for the selected target(s), each referencing the descriptor's `NR_effect` group `b0/l.y1[Z/M.b-1]`. The local branch does not add both `I0` and `E0` to the temporary vectors.

If the local entity is not in the excluded `W()` state and `L2` is false, it sends one of these outbound messages through `g0/b.j(packet)`:

| Local target | Outbound outer ID | Payload written by u0 |
|---|---:|---|
| `E0` action object only | `0x36` | `E0.w` as a byte; if `E0.J` is true, byte `-1` followed by int32 `E0.w`; then local entity `x` byte |
| `I0` entity only | `-60` | int32 `I0.y` then local entity `x` byte |

No count is written in these local request forms because the local vector is exclusive and holds one selected target. The `u0()` body also contains a combined `-4/0x43` branch that would write both lists with counts, but that branch requires both temporary vectors to be nonempty; the local construction above makes that condition unreachable in the inspected code. This matches the caveat already recorded in protocol-baseline section 99.

After the send attempt, `L2` is set true to prevent repeated sends from this completion path until another state transition resets it.

For nonlocal entities, `u0()` does not send this local request. It consumes server-populated arrays instead:
- if `L0` is non-null, it creates one `Z/g` per action object, binds `Z/g.b`, then clears `L0`;
- otherwise, if `M0` is non-null, it creates one `Z/g` per entity, binds `Z/g.c`, then clears `M0`.

Each `Z/g` also stores the same `NR_effect` animation group in `Z/g.d`. The two arrays are therefore target associations; `D2` is their render/update representation.

## 3. D2/Z/g record and one-shot activation

`Z/g` is a data holder with:
- `a`: current animation frame index;
- `b`: associated `b0/u` action object, if any;
- `c`: associated `b0/e` entity, if any;
- `d`: `La0/b` wrapper for the selected `NR_effect` group;
- `e`: one-shot activation flag.

The owner update `b0/e.O0()` calls `b0/e.X0()` in the active descriptor branches. `X0()` iterates `D2`:
- For a `b0/u` child, if `Z/g.e` is false, it calls `child.B()`, sets `child.k0=owner`, computes a vertical offset from child height/type, and queues a small marker with `b0/l.K0(child.j, child.k-offset, owner.x)`.
- For a `b0/e` child, if the child's entity ID is nonnegative, it calls `child.y()`, then queues `K0(child.p, child.q-child.b0/2, owner.x)`.
- It sets `Z/g.e=true`, so these activation side effects occur once for that entry.
- Each update increments `Z/g.a`. When the index reaches the number of frames in `Z/g.d.a`, that entry is nulled in the `D2` array.

The child callbacks have their own side effects:
- `b0/u.B()` changes an eligible action object into state `n=7` / `v=4` and can adjust its X position.
- `b0/e.y()` sets world transition/timing flags, sets entity byte `F2=6`, creates an entity-following `m/o` group-8 animation, and updates `S1/R1`.

Thus a D2 entry is not only a sprite association: it triggers a child state transition once, emits a short marker, then advances through a finite `NR_effect` frame sequence.

## 4. D2 draw path in b0/e.c0()

The entity renderer iterates `D2` and draws each non-null entry using the current `Z/g.a` frame:
- For a `b0/u` child, it reads the current `Z/e.c` sprite ID and the child's position. It applies type-specific vertical offsets for `b0/a`, `b0/c` and `b0/d` subclasses before calling `h0/h.b(...)`.
- For a `b0/e` child, it reads the current `Z/e.c` sprite ID and draws it at the child's `p/q` position.
- The selected group is from `b0/l.y1` (the `NR_effect` frame table), not the `m/e/m/f` effectdata cache or the `NR_dart/NR_arrow` tables.

The `Z/e.a/b` per-frame offsets are not applied by this D2 branch in the same way as the `m/o` renderer; this path takes the child position and its explicit type offset as the draw anchor.

## 5. K0 → R0 → n0: two-slot moving marker

`b0/l.K0(x,y,direction)` manages a separate two-slot overlay marker:
- It chooses slot 0 if free, otherwise slot 1; if both are occupied, it returns without adding a marker.
- It initializes age `P3[slot]=0), stores `direction` in `R3`, X in `N3`, and Y in `O3`.

Resource initialization `b0/l.X()` loads three images `/e/sp0.png`, `/e/sp1.png`, `/e/sp2.png` into `S3` and initializes the two-slot arrays. The world-entry and transition callers of `X()` are already catalogued in the world-entry report.

Update `b0/l.R0()` is called from `b0/l.g()`:
- increments each active slot's age;
- moves X by `4*direction` and moves Y upward by one pixel per tick;
- decrements the stored duration/vertical coordinate field;
- frees the slot when age reaches six;
- sets the image index to `(age >> 1) % 3`, cycling the three images.

Draw `b0/l.n0(canvas)` is called from `b0/l.d(canvas)`. It draws the selected `S3` image at the stored coordinates, with a separate transformed path when direction is not +1.

This marker is a two-slot, six-update visual cue attached to the D2 activation event. It is not a map pin, an entity, or an `NR_effect` frame group.

## 6. Lifecycle and reset boundaries

- `D2` is created/rebuilt by `b0/e.u0()`; the source `L0/M0` arrays are cleared when consumed by the nonlocal branch.
- `X0()` advances and eventually nulls individual `D2` entries when their `NR_effect` sequence ends.
- `Z/E.a()` and `Z/b.a()` both call `owner.u0()` on projectile/helper completion, so this attachment builder is a shared completion dependency of both NR_dart and NR_arrow descriptor paths.
- `b0/l.K0()` has only two marker slots; `R0()` frees each after six updates.
- The world reset path initializes the `/e/sp*.png` marker arrays through `b0/l.X()`; entity descriptor reset/transition code can clear `D2` or replace it with a new array.

## 7. Confirmed vs unresolved

**Confirmed in the original APK**
- Inbound outer 0x36 populates `L0) from action-object registry indices; inbound outer -60 populates `M0) from entity IDs.
- The local `u0()` branch selects I0 first, otherwise E0, and sends direction-specific outbound 0x36 or -60 payloads. The combined -4/0x43 branch is encoded but unreachable from this exclusive construction.
- Nonlocal `u0()` converts `L0/M0) into `D2/Z/g[]` entries using `NR_effect` group `Z/M.b-1`.
- `X0()` performs one-time child activation, calls the child state callbacks, queues `K0` markers and advances/removes the D2 frame sequence.
- `b0/e.c0()) draws D2 using the associated `Z/e.c` sprite ID at the action-object/entity position.
- The marker pipeline is `K0 → R0 → n0`, with two slots, three local images and a six-update lifetime.

**Unresolved**
- Official user-facing meaning of the D2 attachment groups and each `Z/M.b` value.
- Server semantics of inbound/outbound 0x36 and -60 beyond the client-observed list/descriptor handling.
- Whether the two-slot marker is intentionally lossy when more than two D2 children activate in the same update.
- Runtime verification of the marker drift, D2 frame cadence and child state transitions.
- Full meaning of child-specific `B()` / `y()` side effects outside this attachment path.

No APK, Smali or workflow code was changed. This closes the original-APK `L0/M0 → u0 → D2/Z/g → X0/c0` attachment path and its two-slot marker dependency; it does not assign server-side semantic names to the selected actions or effect groups.
