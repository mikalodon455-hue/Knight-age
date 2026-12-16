# Entity lifecycle, movement and transient action updates

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 APK, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

Primary code:
- `a0/a.n(LY/a;)` — inbound gameplay opcode dispatch.
- `b0/l.D(int)` and `b0/l.D1` — entity lookup and active entity collection.
- `b0/e.Z(int,int,int)`, `j1(short,short)` — movement/position state methods.
- `b0/u.smali` — transient world/action object.
- `m/o.c(...)` and `m/e` — visual effects.

## 1. Entity removal: outer opcode -6 (0xFA)

The inbound branch reads one integer entity ID, searches `b0/l.D1`, and compares it against each `b0/e.y`.

When found:
- if the entity is neither in the `R0` state nor flagged `f`, the client invokes `m/o.c(5, entity.p, entity.q, 1)` to create a local visual effect at its current position;
- if the entity is not flagged `f`, it removes the entity from `b0/l.D1`;
- the handler returns after the matching entry.

This is a confirmed server-driven entity removal/despawn path with conditional local visual feedback. The exact visual effect represented by the `m/o.c` arguments remains to be mapped.

## 2. Entity coordinate update: outer opcode -7 (0xF9)

The handler reads:
1. entity ID as int;
2. x coordinate as short;
3. y coordinate as short.

It finds the entity in `b0/l.D1` and calls `b0/e.Z(x,y,0)`.

The `Z(int,int,int)` method:
- compares the new coordinates with the entity's current `p/q`;
- for movement within configured distance thresholds, creates/interpolates a local `Z/y` movement/path record in the entity's `F1` collection;
- updates target/position state including `d3`, `w`, `v`, `g`, `h`, `p` and `q`;
- has a separate fallback branch for larger displacement or a special mode, which resets the path collection and snaps/initializes the position state.

This establishes that opcode -7 is a server-directed coordinate update, while the client performs local interpolation/path bookkeeping.

## 3. Entity auxiliary movement/state update: outer opcode -8 (0xF8)

The handler reads:
1. entity ID as int;
2. one byte into `b0/e.A0`;
3. two shorts passed to `b0/e.j1(short,short)`.

The `j1` method stores the shorts in `h3` and `i3`. Their semantic labels are not established. This packet updates a compact auxiliary state alongside the main position message; do not assume these shorts are coordinates without further consumers.

## 4. Transient action-object list

Several adjacent opcodes address `b0/l.G1`, a vector of `b0/u` objects. The class `b0/u` has fields for:
- links to `b0/e` entity objects;
- multiple integer and long-valued state fields;
- byte and boolean state;
- integer arrays;
- references to other `b0/u` objects;
- a bitmap/effect-related reference.

This is a transient world/action model rather than the primary persistent entity registry. The exact user-visible category (skill cast, projectile, status animation, interaction or a mix) remains unresolved.

## 5. Action-object opcodes -9 through -13

The inbound dispatcher uses these handlers:

| Outer opcode | Main read shape | Observed action |
|---:|---|---|
| -9 | unsigned-byte index, long, long, boolean, byte | Looks up a `b0/u` in `G1`, updates its long state, invokes `E()` and `B()`, optionally creates an `m/e` effect, and updates a local text/feedback entry through `b0/l.J0(...)`. |
| -10 | unsigned-byte index, int entity ID, long, optional long | Looks up a `b0/u`, resolves a `b0/e` by ID, computes a long delta from the entity's `L` field, stores it on the `b0/u`, updates the entity's `K` field when present, and invokes `u.z(entity)` or `entity.z(...)` depending on a flag. |
| -11 | unsigned-byte index, long, long, boolean, byte, then additional fields | Looks up a `b0/u`, updates the current entity/global action flags and long-valued state; may create effect objects and text feedback. Full tail schema requires continued branch tracing. |
| -12 | unsigned-byte index, long, boolean, byte, then multiple shorts/ints | Looks up a `b0/u`, invokes its completion/state methods and updates one or more local world objects. |
| -13 | unsigned-byte index, byte, byte, long, unsigned-byte, long, int, UTF and further fields | Looks up a `b0/u` and applies a larger state transition involving entity/action references and additional parameters. Full tail schema remains open. |

The table intentionally gives only what is directly visible from the relevant branches. It does not assign skill names or damage semantics to the long values without a complete consumer map.

## 6. Confirmed vs unresolved

**Confirmed statically**
- -6 removes an entity from the active entity collection by ID, with conditional local visual effect.
- -7 reads an entity ID and two short coordinates, then calls the entity movement method.
- -8 updates a byte and two short-valued fields on an entity.
- -9 through -13 operate on the separate `b0/u` action-object collection and update entity/action state, long values, effects and local feedback.

**Unresolved**
- exact semantics of `b0/u` (projectile, skill-cast, hit, status or generic transient action object);
- complete field names and binary payload schemas for opcodes -9 through -13;
- which long fields are timestamps, damage, resource quantities or counters;
- exact visual meaning of `m/o.c` and `m/e` effect invocations;
- how server-side authoritative combat results map onto the client-side animation/state changes.

No APK or game code was modified. These are client-side update contracts, not proof of server-side combat rules.
