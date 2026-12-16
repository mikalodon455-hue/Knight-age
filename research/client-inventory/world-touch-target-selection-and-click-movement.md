# World-surface touch routing, target selection and click-to-move

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: static inspection of the original decoded Smali.

## Scope and reconciliation with existing research

This report closes the world-surface input branch that routes a touch/drag to (a) a map label/hotspot, (b) a message/interaction panel, (c) a selectable world object, or (d) a movement waypoint. It does not claim to close every branch of `b0/l.h()`: the skill/action state machine and its server messages are already treated in `server-selection-control-plane.md` sections 68–70.

Before adding this report, I checked:
- `server-selection-control-plane.md` sections 39–41 for map-scene records, registries and world-entry state;
- sections 68–70 for the existing action/skill path;
- `protocol-baseline.md` sections 78–80 for server-directed `Z/y` waypoints and entity updates;
- `protocol-baseline.md` sections 198 and 263–265 for empty transition messages and the `b0/q` / `Z/j` world-message feed;
- `timed-world-event-z-u-opcode-34.md` for the shared `Z/G` label click/countdown path used by the `Z/u` scene event;
- `local-player-movement-packet.md` for the outbound movement packet.

The aim here is to document the missing local input → hit test → target/waypoint → entity update flow, not repeat the already documented packet schemas.

## 1. Input entry and gesture routing

`b0/l.h()` is the world screen's touch/input override. The frame/surface controller dispatches input to the active screen; the world override reads the shared touch coordinates and state from `f0/a`.

The method has early gates for global transition/input flags, the local player's state, `b0/H.f` modal state, text/keyboard input, the `h0/b` overlay and the active `b0/t` choice menu. It also calls the world's `Q0()` state handler before processing the ordinary world-surface gesture. These gates mean a coordinate landing over the map is not sufficient by itself to guarantee a movement or target action.

The world-surface branch distinguishes a fresh touch from a continued/dragged gesture using stored pointer coordinates, a timestamp and a 300 ms comparison. The first release/click path tries the hit targets in this order:

1. `b0/l.r(x,y)`: shared `Z/G` scene-label hit test;
2. `b0/l.s(x,y)`: the `F2` message/interaction panel hit test;
3. `b0/l.p(x,y)`: ordinary click-to-move waypoint creation.

The held/dragged path uses `b0/l.G(x,y)` to resolve a target object, then applies special eligibility and obstruction checks before choosing `b0/l.w(target)` or falling back to `p(x,y)`. A second target pass uses the current adjusted pointer position and the same target interface. This is a gesture state machine, not a single unconditional tap handler.

## 2. Shared target interface and registry priority

The target resolver `b0/l.G(int,int)` searches four separate registries in this order:

| Search order | Registry | Typical object family |
|---:|---|---|
| 1 | `b0/l.G1` | `b0/u` transient action/scene objects |
| 2 | `b0/l.H1` | `Z/z` scene entities, including `Z/u` |
| 3 | `b0/l.E1` | `Z/m` world-render objects |
| 4 | `b0/l.D1` | ordinary `b0/e` entities |

All four implement `b0/n`, whose contract is:
- `a()`: horizontal hitbox width;
- `c()`: world X coordinate;
- `d()`: exclude this object from target selection;
- `f()`: hitbox height;
- `g()`: world Y coordinate;
- `b()`: object-specific activation/reset callback.

Observed implementations:
- `b0/e`: fixed width 24 and height 32, position `p/q`, never excluded, no-op `b()`.
- `b0/u`: width/height `t/u`, position `j/k`; `d()` excludes states `n == 0` and `n == 1`; `b()` changes state 5 to 2 and resets its local counters.
- `Z/m`: fixed 20×20 hitbox at `a/b`, never excluded, no-op `b()`.
- `Z/z` inherits the `b0/e` target contract; `Z/u` inherits through `Z/z`.

For each candidate, `G()`:
1. skips it if `d()` is true;
2. additionally skips a `b0/u` whose `J` flag is true and which is the local player's current `F0` object;
3. constructs a hit rectangle from the interface width/height and center, with an extra 30-pixel margin on each side;
4. computes a Manhattan-distance score `abs(touchX-objectX) + abs(touchY-objectY)`.

The first hit in registry `H1` is returned immediately. Otherwise the closest hit among the scanned candidates is retained. Thus registry priority is not a simple global nearest-object ordering: H1 has an explicit early-return preference.

This resolver does **not** search `b0/J.y` map records. Those `Z/X` records are separate rectangular scene hotspots with their own `Z/G` labels, described in section 5 below.

## 3. Special b0/u eligibility and target activation

Before activating a selected `b0/u`, the input handler calls `b0/l.T(b0/u)`:
- null target → false;
- local-player `B0 == 5` → true immediately;
- if the local player is in `J()` mode and the target's `J` flag is false → false;
- if the target equals the local player's current `F0` → false;
- resolve the target's `w` entity ID through `b0/l.D(int)`;
- if no associated entity exists, or its `B0 == 5`, return true;
- otherwise use `b0/e.S(entity)` as the final eligibility result.

A failed `T()` check converts the gesture into ordinary movement rather than activating the object.

The resolver also calls `b0/l.q(b0/n)`. When the target is above the local player's Y coordinate, this method scans the vertical interval in 5-pixel increments and tests the map flag mask `0x2000` at the local player's X coordinate. If a matching flagged cell is found, it clears the world target state `P`, clears the local player's `N1` waypoint and returns true (blocked); otherwise it returns false. The precise gameplay meaning of mask `0x2000` is not named by the code.

When a target passes the checks, `b0/l.w(b0/n)`:
- ignores the local player's current H0 target and certain already active object references;
- applies a 10-tick interaction cooldown through `s0`;
- calculates a distance band from the local player to the selected object (thresholds 80, 200 and 400 pixels);
- creates a local visual marker through `m/o.c(0x87 or 0x88, targetX, targetY, distanceBand)`;
- clears the current waypoint and movement counters, calls the target's `b()`, sets the world target/action state and invokes `x(true)`;
- stores the target coordinates in the world controller and sets the related movement flags.

No `LY/a` packet is constructed directly inside `w()`. Its side effects enter the existing world action/update path; any resulting local movement packet is handled by the already documented local-player movement sender. The effect IDs `0x87/0x88` are visual selectors here, not outer network opcodes.

## 4. Blank-surface click-to-move and waypoint consumption

If the touch is not claimed by a scene label, the message panel or a valid target, `b0/l.p(x,y)` prepares a local waypoint:

1. It rejects touches inside the active on-screen control region, using `Lf0/a.F/G` and the `Lf0/b` bounds.
2. It clamps X near the left/right map edges to the corresponding map boundary.
3. It stores the destination in world-controller fields `J/K`, resets path/target flags and the local player's movement counter `O1`.
4. It scans vertically in 24-pixel steps using map flag mask `2`; if the intended Y line is blocked, it adjusts the destination using `b0/J.s(y)`. A second scan checks the opposite direction.
5. It marks the world movement request active, creates `new Z/y(J,K)` and stores it in the local player's `b0/e.N1`, sets the player's facing direction from the destination X, clears any pending `l0` callback and resets the tap/drag latch.

`Z/y` is only a small endpoint holder: it stores integer `a` and `b` (X/Y); its third field remains default-initialized. It is not a route-node list or path graph.

The consumer is the base entity update `b0/e.O0()`, called through the world update loop. When `N1` is present, it compares current `p/q` with the endpoint, advances the entity toward it, and consults `b0/J.p(x,y,mask)` to correct or stop movement when the relevant map-cell bit masks are present. The observed masks in this path include `14`, `4` and `8`; the input-side vertical scan uses `2`. `b0/J.p` maps pixel coordinates to the 24-pixel cell grid and returns true exactly when `(cellFlags & mask) == mask`.

When the entity reaches the endpoint within the method's coordinate tolerance, `O0()` clears `N1`, resets the movement flags/counters, updates the world movement latch and calls `b0/e.t()`. That callback helper clears `l0` and invokes its `Z/c` callback if one is installed. This completion hook is also used by map-hotspot approach paths.

This is a direct waypoint-plus-collision-correction system in the inspected methods; no A* or graph-search data structure is present in `Z/y` or the traced `p()/O0()` path. Do not generalize that to every autonomous/entity movement routine.

The outbound movement packet is still the separate client opcode `-7` builder `a0/b.i()`, already documented in `local-player-movement-packet.md`. Server-directed inbound waypoints also use `Z/y` through `b0/e.Z(x,y,0)` (protocol-baseline section 78); that is a different producer from local tap input.

## 5. Z/X scene rectangles and their Z/G labels

The scene-tail parser `a0/a.g(LY/a;)` creates `Z/X` records from map-scene data. Each record stores four signed shorts `a/b/c/d` (the rectangle bounds), two booleans `e/f`, and a decoded label string. The constructor applies map-ID and local-entity-state filters; some records return without a label, while eligible records create a `Z/G` label and register:
- the label in shared `Z/G.m`;
- the `Z/X` record in `b0/J.y`.

The constructor selects a label callback ID (1 or 2) and initial label activation flags based on the map/mode branch. This is why not every `Z/X` rectangle is necessarily visible or clickable. The shared label collection also contains labels from `Z/u`; do not assume every `Z/G` belongs to `Z/X`.

The click path is shared:
1. `b0/l.r(x,y)` tests the point against each `Z/G` rectangle. There is an additional guard: if the label's stored height `d` is at most 24 pixels, `b0/J.c()` is true and the local player's `B0` byte is nonzero, the hit is rejected before checking the label's `k` activation flag.
2. If the label is active (`k == true`), it sets `i = 10`.
3. `Z/G.c()`, called by the world update, decrements positive `i`; at zero it calls the attached `Z/c.d()`.
4. For a `Z/X` label, the callback reaches `Z/X.e(1 or 2,Object)`.

The `Z/X.e` branches are:
- **Callback 1:** calculates a target X at the rectangle midpoint. Its target Y is the rectangle's lower bound unless the rectangle is taller than 24 pixels, in which case it uses the vertical midpoint. It sets world action state `P = 3`, installs a `Z/y` waypoint on the local player, sets facing direction and calls `a0/b.i()` (outbound movement opcode `-7`).
- **Callback 2:** first asks the local entity for `O()` and `P()` zone matches. If `O()` matches, it sends movement opcode `-7`, calls `b0/H.c()` to show the local prompt and sends empty outer `-33` through `a0/b.M()`. If `P()` matches, it sends movement opcode `-7`, sends empty outer `-23` through `a0/b.h0()`, resets the relevant local flags/UI and calls `b0/H.c()`. If neither zone query matches, it installs a waypoint to the rectangle midpoint/lower bound and a completion callback ID 4.
- **Callback 4:** the path-completion helper `b0/e.t()` invokes `Z/X.e(4,...)`, but `Z/X.e` only handles IDs 1 and 2; ID 4 falls through without another action. This is an observed no-op completion callback, not a server acknowledgement.

The zone queries `b0/e.O()` and `b0/e.P()` both:
- apply a local player `q0` state gate (when `q0.c == 0` and `q0.a < 6`, return null);
- iterate `b0/J.y`;
- check the corresponding `Z/G.k) label state;
- test whether local-player `p/q` lies inside the record's `[a,c] × [b,d]` rectangle;
- require `e == true`, then distinguish `f == true` (`O()`) from `f == false` (`P()`).

The two outbound empty messages `-33` and `-23` are already catalogued in `protocol-baseline.md` section 198. No receiver was found in the inspected `M/a.V` or `a0/a.n` dispatchers, so their server-side meaning remains unknown. The upstream stage gate in `b0/e.O/P()` is now traced in `staged-progress-dialogue-state-z-t-outer-40-41-43.md`: when `q0.c == 0`, these zone records are withheld until `q0.a >= 6`.

## 6. Message-panel hit testing is a separate route

`b0/l.s(x,y)` checks the world panel `b0/l.F2`, not the scene-label collection. It refuses the hit when the relevant modal world panel `C0` is active. Otherwise it uses `F2`'s `Z/j` layout and its `b0/p` owner record to derive the panel rectangle, offsets the screen point by the current world scroll offsets, and sets `F2.n = 10` on a hit.

The panel/feed itself is already covered by `protocol-baseline.md` sections 263–265: outer +94 and +92 populate `b0/q` / `Z/j` world messages, including the owner-entity path. This report only records its place in touch routing so that panel taps are not mistaken for map movement.

## 7. Confirmed vs unresolved

**Confirmed statically**
- `b0/l.h()` routes ordinary world-surface input through label, panel, target and movement tests, with modal/IME/gesture gates.
- The `b0/n` contract and the four target registries are distinct; H1 has explicit early-return priority.
- `b0/u` has extra eligibility checks and an object-specific state reset on activation.
- Blank-surface movement creates a two-coordinate `Z/y` waypoint; `b0/e.O0()` consumes it with map-bit collision corrections.
- `Z/X` map rectangles and `Z/G` labels are a separate map-hotspot path from ordinary entity target selection.
- `Z/X` callback IDs 1/2 lead to local movement, prompt and empty outbound -33/-23 commands; ID4 is a no-op in the inspected callback implementation.
- Outbound movement remains the already documented outer `-7` path.

**Unresolved**
- Runtime timing/feel of the 300 ms gesture branch and the ten-update label/panel delay.
- Semantic meanings of the map flag masks and object state bytes.
- Server-side meaning of empty outer -33/-23.
- Whether every map-specific `Z/X` constructor branch is reachable in ordinary play.
- The remaining non-surface branches of `b0/l.h()`, including all inherited button callbacks and the complete skill/action controller, remain cross-referenced to the existing action/UI reports rather than declared closed here.

No APK, Smali or workflow code was changed. All conclusions are static client-side findings.
