# NR_dart projectile flight, trails and entity hit completion

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali.

## Prior-document reconciliation

This report follows, rather than duplicates, the existing resource and entity work:
- `protocol-baseline.md` sections 49–50 and 187 already summarize the NR_dart schema and m/n projectile path, but explicitly label the underlying REA #38 source as the optimized APK. This report independently cross-checks the same path against the original APK hash above and adds the exact target callback, sentinel branches, audio and render/particle path. It is an original-APK validation supplement, not a claim that the concept was undocumented.
- `protocol-baseline.md` section 189 separately describes the entity-owned `Z/E` NR_dart consumer. That is a different consumer/lifecycle from the global `m/n` object documented here and remains a separate cross-check target.
- `versioned-resource-bundle-and-ready-ack.md` sections 1–2: outer -87 writes `NR_dart` and the version gate invokes `b0/l.w0()`.
- `nr-effect-transient-frame-animations-m-o-m-g.md`: `m/n` can spawn `m/o` impact animations, whose NR_effect frame table and lifecycle are documented there.
- `entity-lifecycle-movement-and-action-updates.md`: documents transient action-object opcodes and the broader `b0/u` model, but not the complete `m/n) projectile flight.
- `audio-subsystem.md`: identifies the relevant packaged sound IDs and the generic playback path.

The projectile's main sprite/trail definitions come from `NR_dart`, not `NR_effect`. Its impact visuals may then use `m/o` and `NR_effect`. These are connected but distinct resource formats. Also keep this global `m/n` projectile distinct from the separate entity-owned `Z/E` path that consumes the same `NR_dart` table (protocol-baseline section 189).

## 1. Resource pipeline: NR_dart → Z/d[]

The versioned resource bundle stores `NR_dart` as one of its six inner 32-bit-length blobs. After the four version comparisons pass, `b0/l.y0()` calls `b0/l.w0()`.

`b0/l.w0()` reads `NR_dart` through `LM/a.C("NR_dart")` and parses a signed-short group count. Each group creates one `Z/d` record. The parser consumes:
1. signed short: consumed and discarded;
2. signed short → `Z/d.h`;
3. signed short × 256 → `Z/d.i`;
4. signed short → `Z/d.g`;
5. signed short count + that many signed shorts → `Z/d.c`;
6. signed short count + that many signed shorts → `Z/d.d`;
7. signed short count + that many signed shorts → `Z/d.e`;
8. signed short count + that many signed shorts → `Z/d.f`;
9. signed short outer count; for each entry, a signed-short length and that many signed shorts → `Z/d.a[][]`;
10. signed short outer count; for each entry, a signed-short length and that many signed shorts → `Z/d.b[][]`.

The parser stores the resulting objects in static `b0/l.w1:Z/d[]`, closes the stream on the normal path and catches parsing exceptions. The discarded leading short is not used as the runtime array index in the inspected consumer: `m/n.c(..., groupIndex)` indexes `w1[groupIndex]` directly. Thus this consumer's group index is zero-based.

The raw table fields are retained as `Z/d` names. Their exact server-authoritative semantic labels are not present in the client.

## 2. Creation entry and instance state

`m/n.c(int x, int y, long valueA, long valueB, b0/e target, int groupIndex)`:
- selects `b0/l.w1[groupIndex]` without an explicit bounds/null guard;
- stores the group in `h`, initial position in `k/l`, long values in `n/o), and target entity in `p);
- copies `Z/d.i` into movement-speed field `g);
- calculates the initial angle `i` from the vector between the supplied starting point and the target's current entity coordinates using `b0/C.b(dx,dy)`;
- calculates initial horizontal velocity `j` from that angle and speed using fixed-point trigonometric helpers;
- initializes the local particle vector `q` and subpixel remainders `r/s);
- appends the projectile to `m/d.b).

When the initial X coordinate lies within the current world horizontal bounds, the factory plays sound ID 14 for group index 13, otherwise sound ID 16, at volume 0.2, and increments the associated `h0/c` counter. These are packaged sound IDs; see `audio-subsystem.md`.

Relevant `m/n` state fields:
- `g`: speed magnitude derived from `Z/d.i`;
- `h`: selected `Z/d` record;
- `i`: current direction angle;
- `j`: horizontal fixed-point velocity component;
- `k/l`: current world X/Y position;
- `m`: substep/time counter;
- `n/o`: two opaque long values carried to the hit callback;
- `p`: target entity;
- `q`: local `m/p` trail-particle vector;
- `r/s`: fixed-point fractional remainders for X/Y movement.

## 3. Direction and fixed-point movement helpers

The relevant `b0/C` methods are ordinary math utilities, not a separate gameplay subsystem:
- `b0/C.b(dx,dy)` computes a 0–359 degree direction using a lookup table and quadrant correction.
- `b0/C.e(angle)` wraps the angle into the 0–359 range.
- `b0/C.d(angle)` returns a signed fixed-point sine component from a lookup table.
- `b0/C.m(angle)` returns the corresponding fixed-point cosine component.
- `b0/C.j(min,max)` returns a pseudorandom integer in the half-open interval.
- `D/a.b(target,current,2,current)` is an integer half-step interpolation helper: `(target-current)/2 + current`.

The movement loop uses 10-bit fixed-point arithmetic: it multiplies the speed by the sine/cosine component, shifts by 10, accumulates the low ten bits into `r/s), and adds the integer part to `k/l). This preserves fractional movement between ticks rather than rounding every substep independently.

## 4. Update: substeps, homing and termination

`m/n.b()` is called by the shared `m/d.b` manager from `b0/l.g()`. It performs up to `Z/d.h` substeps in one update call.

For each substep:
1. If `Z/d.c` is non-empty, it appends a new `m/p` trail particle at the current `k/l) position.
2. It computes the delta from the current projectile position to the target entity's current `p/q) (or zero when no target is present).
3. It increments `m), then selects a lifetime threshold: 600 when `b0/J.q == 0`, otherwise 60.
4. If there is no target, or the target entity's animation/state `w` is 5 or 14, it half-steps `k/l` toward the target's current position before recalculating the delta.
5. It terminates when both absolute coordinate deltas are below 16 pixels, or when the substep counter exceeds the selected lifetime threshold.
6. Otherwise it recalculates the direction toward the target, advances the angle by at most 15 degrees along the shorter turn direction, derives updated fixed-point velocity components and advances the projectile position.

The turn direction uses a 180-degree wrap check; angle normalization uses `b0/C.e()`. The velocity update uses the `Z/d.i` speed and `b0/C.d/m()` lookup components.

### Trail-particle aging

After the substep loop, `m/n.b()` iterates the `q) vector:
- increments each `m/p.a` age;
- removes the particle when its age reaches the length of `Z/d.c`.

`m/p` is a small holder with mutable age `a` and immutable spawn coordinates `b/c`. It does not own its own thread, timer or resource loader.

## 5. Completion and target-side effect

On arrival/timeout, the projectile is removed from `m/d.b`. The two opaque long values are then handled with explicit sentinels:

- If a target entity exists with nonnegative entity ID and `o` is neither `-1` nor `-100`, the projectile calls `target.z(n,o,false,true)`.
- If `o == -100`, it instead spawns `m/o.d(80,target,1)`.
- If `o != -100`, it spawns `m/o.d(81,target,1)`. Thus `o == -1` skips the long-value callback but still reaches the group-81 visual branch.
- If the original projectile X coordinate is inside the current world horizontal bounds, the non-`-100` branch plays sound ID 17 at volume 0.5 and increments the audio counter.

The target callback `b0/e.z(long,long,boolean,boolean)`:
1. stores the supplied booleans into entity flags `V/U);
2. subtracts the first long from entity field `L` and the second from entity field `K`;
3. clamps either field at zero if subtraction would make it negative;
4. sets the world's associated status/update flags and clears its two long timer fields;
5. when the first long is positive, sets entity byte `F2=6`;
6. may create a floating text entry through `b0/l.J0()` (the displayed text is the first long prefixed with a minus sign; a separate localized string is used for the zero/nonpositive branch);
7. creates `m/o.d(80,entity,1)` as an entity-following impact animation.

Therefore the two longs are not interpreted by `m/n` itself. The projectile forwards them unchanged to the target entity's resource/state callback; the entity callback subtracts them from fields `L/K`. The official server-side names/meaning of those fields are not established here.

## 6. Render path

`m/n.a(canvas)` draws the projectile and its trail using the selected `Z/d` definition:
1. Computes a direction sector from `360 - angle` using `m/n.d(angle)`.
2. Uses static lookup arrays `u/v/w` to map the sector to a frame-column and two variant selectors.
3. Draws one half of the `m/p` trail particles from `Z/d.d[age]`.
4. Draws the main projectile layer from `Z/d.b[frame][variant]` at `k/l`.
5. Draws the other half of the particles from `Z/d.c[age]`.
6. Draws the second main projectile layer from `Z/d.a[frame][variant]`.
7. Iterates the particles again and, according to random chance compared with `Z/d.g`, draws a secondary sparkle using `Z/d.e[age]` or `Z/d.f[age]`; the selected array alternates by the global frame parity.

All sprite draws use `h0/h.b(...)`. The renderer is called through the same `m/d` world render pass as `m/o`; the projectile is updated by the corresponding world tick pass.

## 7. Producer inventory and wire/action inputs

A full callsite search found eight `m/n.c` calls:

| Producer | Calls | Visible argument source |
|---|---:|---|
| `b0/u.D()` | 2 | Two action branches use group index 25 and pass both long values as `-100`; target entity is resolved from the action state. |
| `b0/u.F()` | 2 | Action-object paths pass stored long fields `E/F` and a group index taken from a `Z/x.g` byte. |
| `b0/c.F()` | 1 | Uses a stored long array entry, a zero second long, target entity from a parallel array and group index 24. |
| `b0/d.F()` | 1 | Parallel form to `b0/c.F()`, with its own stored long array and group index 24. |
| `a0/a.k(LY/a;)` | 2 | Inbound packet branch constructs the projectile toward the local player, passes long sentinels `-1/-1` and group index 29. |

The producer inventory confirms that the projectile is used by action-object state and by an inbound server-dispatch branch. It does not assign combat/skill names to the opaque group indices or long fields.

## 8. Boundaries and confirmed vs unresolved

**Confirmed statically**
- `NR_dart` is parsed into `b0/l.w1:Z/d[]` after the versioned-resource gate.
- `m/n.c` creates a target-oriented projectile instance in `m/d.b`, using a zero-based `Z/d` group index.
- `m/n.b` performs multi-substep fixed-point movement, target steering, trail creation/aging and arrival/timeout completion.
- `m/n.a` renders two projectile layers, two particle layers and optional randomized sparkle sprites from `Z/d`.
- Completion can forward two long values to `b0/e.z()`, create impact groups 80/81 through the already documented `m/o` engine, and play packaged sound IDs 14/16/17.
- The eight static producer callsites and their directly visible argument patterns are listed above.

**Unresolved**
- Official meaning of the discarded leading short and each `Z/d` array.
- Semantic names for the two long values and entity fields `K/L`; only the subtraction/callback behavior is proven.
- Whether timeout thresholds 60/600 correspond to particular game modes or world states beyond the observed `b0/J.q` condition.
- Runtime verification of the projectile steering, arrival radius, particle cadence and sound behavior.
- Whether all eight producer callsites are reachable in ordinary play.

No APK, Smali or workflow code was changed. This closes the `NR_dart → m/n → target callback/impact` projectile path statically; it does not close every `b0/u` combat/action producer or the remaining `m/d) subclasses.
