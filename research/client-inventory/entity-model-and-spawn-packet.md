# Entity model and first-pass spawn/update packet

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 APK, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

Primary code:
- `b0/e.smali` — large shared entity/model class.
- `b0/s.smali` and `Z/z.smali` — two direct subclasses of `b0/e`.
- `a0/a.n(LY/a;)` — inbound outer-opcode dispatcher.
- `a0/a.p(Lb0/e,LY/a;)` — shared entity-record parser.
- `b0/l.D(int)` — entity lookup by integer identifier.
- `b0/l.D1` — active entity collection used by the spawn branch.

## 1. Entity class hierarchy

Static class hierarchy confirms:
- `b0/e` is the shared base class used for world entities.
- `b0/s` extends `b0/e` and adds fields for an associated entity, arrays of entities/long values, effect references and additional integer/byte state.
- `Z/z` also extends `b0/e` and adds a reference to a `Z/A` template plus several integer/long state fields.

The exact user-visible identities of the two subclasses are not established solely by their names or fields. Do not label them as player, pet, NPC or monster without tracing their constructors and rendering callsites.

The base class has hundreds of fields and methods, and is referenced by thousands of Smali instructions. It is a central model for world state, rendering, movement, effects and server updates.

## 2. Outer opcode -5: entity creation/update path

The inbound dispatcher maps signed opcode `-5` (`0xFB`) to a branch that:
1. reads an integer entity identifier;
2. reads an integer entity type/class marker;
3. if the type is `-100`, constructs `b0/s`; otherwise constructs `b0/e`;
4. stores the two integers in base fields `b0/e.y` (identifier) and `b0/e.Y` (type);
5. if type equals `-2`, sets flag `w3`;
6. invokes `a0/a.p(entity, packet)` to parse the common record;
7. on a successful parse, reads an additional byte and may create a visual/effect object;
8. checks whether an entity with the same ID already exists through `b0/l.D(id)`; if absent, adds the object to `b0/l.D1`;
9. reads further per-entity state values, including one byte and a short, and updates status flags on the entity.

This establishes `-5` as an entity-record creation/update path. Whether it is a complete spawn, a re-entry snapshot or a generic upsert depends on runtime state and must be validated.

## 3. Shared entity-record parser: `a0/a.p(entity, packet)`

The parser consumes these fields in order:

| Order | Wire type | Destination / use |
|---:|---|---|
| 1 | byte | `b0/e.G` |
| 2 | boolean | `b0/e.R0` |
| 3 | byte | `b0/e.B0` |
| 4 | byte | index into `b0/l.J1[]`, stored as `b0/e.k0` |
| 5 | byte | `b0/e.z` |
| 6 | short | `b0/e.e2` |
| 7 | UTF | `b0/e.X` |
| 8 | long | `b0/e.L` and `b0/e.Q3` |
| 9 | long | `b0/e.M` |
| 10 | short | `b0/e.g2` |
| 11 | short | `b0/e.f2` |
| 12 | short | `b0/e.h2` |
| 13 | byte | consumed, not stored in this method |
| 14 | short | `b0/e.p` |
| 15 | short | `b0/e.q`; copied to `W2` and `X2` |
| 16 | short | `b0/e.I` |
| 17 | short | `b0/e.J` |
| 18 | byte | optional extension count |

The parser has special local logic:
- If the long stored in `L` is zero, it sets `w = 14`.
- If the entity's `q` value is at least a threshold derived from `b0/J.d - 100`, it sets `d1`.
- It sets `S0=true` after reading the three metadata shorts.
- If `g2` or `f2` equals -1, it calls local fallback methods `x0()` or `y0()`.
- If the extension-count byte is non-positive, it returns true immediately.
- If the extension-count byte is positive, the current Smali path reads a byte, two ints and a short, then throws a null reference inside the try block; the catch returns false. This is an unusual path and must be rechecked against the original bytecode/decompiler output before assigning a normal extension schema.

Several field meanings are not yet proven. The pair `p/q` is used as the entity's position in other code, and `W2/X2` are initialized from those same values here; `X` is a string label/name candidate, but its semantic role should be confirmed from UI consumers. Other fields remain opaque IDs, counters or flags until traced.

## 4. Post-record visual and status data

After the shared parser returns true, the `-5` caller reads a byte that selects additional local visual handling:
- when the entity's `q` coordinate is at most 10 and the byte is nonzero and not 2, it constructs a `Z/V` object using the entity's position, `e2`, `x` and a selector derived from the byte or `z`; the object is associated with the entity ID and added to `Z/V.u`;
- when the byte equals 2, it clears `U1` and creates a local `m/e` effect at the entity position;
- it scans `b0/l.G1` for a related `b0/u` object with matching entity ID and links it to the entity;
- it then adds the entity to `b0/l.D1` only if no entity with that ID is already present.

The caller then reads a byte into `b0/e.v3` and a short. The short controls local flags:
- -1 clears `f1`;
- several exact values in the `0x15A`–`0x15F` range set `g1` to a boolean;
- `0x18C` sets `h1`;
- `0x214` sets `i1`;
- values at or above the static threshold `b0/e.M4` are stored in `e1`.

These numeric values are client-side constants, not yet named status effects.

## 5. Entity lookup and collection semantics

The spawn branch calls `b0/l.D(id)` before inserting into `b0/l.D1`. The same lookup method is used across the inbound dispatcher to retrieve existing entities for movement, combat and state-update packets. This supports an entity registry keyed by integer ID.

The base entity class also contains fields for:
- position and interpolation/target coordinates;
- references to other entity/model objects;
- effect objects (`m/e`);
- status flags and short-valued status identifiers;
- arrays/vectors of related entities and UI data;
- animation/rendering state.

This is a broad structural grouping, not a complete field-name map.

## 6. Confirmed vs unresolved

**Confirmed statically**
- `b0/e` is a shared world-entity base class with two direct subclasses in the original Smali tree.
- opcode `-5` reads entity ID and type, chooses a base/subclass object, parses a common record and conditionally inserts it into the active entity collection.
- the common parser reads the field sequence tabulated above.
- the post-record path associates local effects/related objects and updates status flags.

**Unresolved**
- exact identities/roles of `b0/s` and `Z/z`;
- semantic names for most entity fields and the status short IDs;
- whether opcode `-5` is spawn-only or a general entity upsert;
- the positive extension-count path that currently throws and returns false;
- the full movement interpolation and animation state machine;
- the server messages that remove entities and the exact lifecycle of `b0/l.D1`.

No APK or game code was modified. These are client-side expectations; server authority and persistence behavior remain unknown.
