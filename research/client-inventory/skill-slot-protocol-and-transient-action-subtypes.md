# Skill-slot protocol and transient action-object subtypes

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 APK, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

This document extends, rather than repeats:
- [TCP transport and opcode index](tcp-transport-framing-and-opcode-index.md) — frame format and outer opcode catalog.
- [Entity lifecycle and action updates](entity-lifecycle-movement-and-action-updates.md) — `b0/u` collection and opcodes -9 through -13 at a first-pass level.
- [Entity model and spawn packet](entity-model-and-spawn-packet.md) — entity construction and shared entity model.

Primary source:
- `a0/a.k(LY/a;)` — skill-related inbound subcommand dispatcher for outer opcode -30 (0xE2).
- `b0/l.a0([B)`, `b0/l.b0([B)`, `b0/l.Z([B)` — skill-slot selection and current-skill matching.
- `b0/l.D0()`, `b0/l.E0()` — serialize selected slot arrays and send them through `a0/b.h([B)`.
- `a0/b.h([B)` — outbound opcode -113 (0x8F) byte-array packet.
- `a0/a.g(LY/a;)` — creation of specialized subclasses from a parsed transient `b0/u` record.

## 1. Named skill configuration payloads

The inbound method `a0/a.k` begins by reading a subcommand byte. In the branch that handles named skill tables, it then reads:
1. a modified UTF-8 name;
2. a signed 32-bit byte-array length;
3. that many bytes.

The name selects one of three handlers:

| Name | Handler | Result |
|---|---|---|
| `KSkill` | `b0/l.a0(byte[])` | Rebuilds the 10-entry `b0/l.V2` selection array. |
| `OSkill` | `b0/l.b0(byte[])` | Rebuilds the 10-entry `b0/l.W2` selection array. |
| `CSkill` | `b0/l.Z(byte[])` | Matches the first supplied byte against the local player's skill list and sets the current-skill reference. |

The three handlers are not general binary skill-record decoders. They primarily map server-provided skill ID bytes onto already-instantiated local skill objects in the local player's `b0/e.n0` collection.

### KSkill / OSkill mapping

For `KSkill` and `OSkill`, the client allocates a fixed 10-element array of `Z/K` references. For each byte in the received data, it scans the local player's `n0` vector and compares the byte with `Z/K.a.Z/N.a` (the skill identifier). A match places that existing `Z/K` object at the corresponding slot index.

If the payload is null, the client fills the array from the first available local skill entries, up to the array capacity. The handler then calls `D0()` or `E0()` respectively to serialize the resulting selection back to the server.

This establishes the mapping contract but not the complete semantic distinction between the names KSkill and OSkill. The code treats them as two independent ten-slot arrays; UI and gameplay consumers must be followed before assigning labels such as “hotbar”, “learned skills” or “quick skills”.

### CSkill current selection

`b0/l.Z(byte[])` uses the first byte as a skill identifier. It scans the local player's `n0` vector for a `Z/K` whose nested `Z/N.a` matches. If found, it stores that object in the local player's `p0` field. If no payload or no match is available, it falls back to the first entry when one exists.

After choosing the current skill, it calls `a0/b.r0(int)` with the selected skill identifier. That builder sends outer opcode `0x22` (decimal 34) with the skill identifier as one signed short. This is a separate outbound notification from the slot-array serialization.

## 2. Outbound slot serialization

`b0/l.D0()` converts `V2` into a byte array:
- each non-null slot becomes its skill identifier (`Z/K.a.Z/N.a`);
- each null slot becomes byte `-1`.

`b0/l.E0()` performs the same operation for `W2`.

Both pass the byte array to `a0/b.h(byte[])`. That builder creates outer opcode `-113` (`0x8F`) and writes the byte-array elements as individual bytes. The transport framing is documented separately in the TCP inventory.

The local UI event handler `Z/c` manipulates entries in `V2` and `W2` by removing a selected object from its old position, placing it at the requested index, and invoking the matching serializer. Thus the arrays are editable client-side slot layouts, not simply read-only mirrors of the incoming data.

## 3. Skill object boundary

The local skill objects are `Z/K` instances, each containing a reference to a `Z/N` definition plus additional primitive and string fields. The skill identifier used for network matching is specifically `Z/K.a.Z/N.a`.

The skill definition `Z/N` itself contains:
- byte identifier `a`;
- string `b`;
- integer fields `c` through `f`;
- string array `g`;
- `Z/K[]` reference array `h`;
- another string `i`.

These are structural observations only. The meanings of the numeric fields, strings and nested references are not yet established. Do not equate any particular field with damage, mana cost, cooldown, range or skill level without tracing its consumers.

## 4. Specialized transient action-object subclasses

The earlier action-object document correctly identified `b0/u` as a transient object family but left its concrete subclasses unresolved. The inbound parser `a0/a.g` first parses a base `b0/u` record, then selects specialized subclasses using the base record's `C` field:

| Base `b0/u.C` value | Concrete class | Additional static asset evidence |
|---:|---|---|
| `0x46` | `b0/d` | Loads `/mainImage/shadowBig.png`. |
| `0x47` | `b0/a` | Has dedicated fixed-size integer arrays and its own update/render methods. |
| `0x48` | `b0/c` | Loads `/mainImage/myTexture2dmobHP.png` and has its own update/render methods. |
| Base flag `b0/u.I == true` | `b0/x` may also be created | Also loads `/mainImage/shadowBig.png`; creation is flag-driven, not solely selected by C. |

The parser copies shared position-like values, two long-valued fields and other base state into these subclass constructors. This narrows the previous “generic transient action object” model: at least three server-selected concrete variants exist, and a fourth shadow-related companion object can be created by a boolean flag.

The asset names suggest visual roles (shadow and mob HP texture), but they do not prove exact gameplay categories. In particular, do not label `b0/a`, `b0/c` or `b0/d` as a projectile, skill, monster, hit or status effect until their render/update methods and packet callsites are fully traced.

## 5. Confirmed vs unresolved

**Confirmed statically**
- The named `KSkill`, `OSkill` and `CSkill` payloads are UTF name + int length + byte array after the relevant inbound subcommand.
- `KSkill` and `OSkill` map up to ten server-provided skill IDs onto existing local `Z/K` objects.
- `CSkill` selects the local current-skill reference by ID and notifies the server through a separate outbound builder.
- Slot arrays are serialized as individual bytes in outbound opcode `-113` (`0x8F`); empty slots are represented as `-1`.
- Local UI code reorders both arrays and invokes serialization.
- Transient `b0/u` records with C values `0x46`, `0x47`, and `0x48` instantiate `b0/d`, `b0/a`, and `b0/c`; the base flag `I` can additionally instantiate `b0/x`.

**Unresolved**
- Exact user-facing distinction between KSkill and OSkill.
- Full schema and semantics of each `Z/N` and `Z/K` field.
- Meaning of outbound `a0/b.r0(skillId)` in server-side terms.
- Exact render/update semantics of `b0/a`, `b0/c`, `b0/d` and `b0/x`.
- Complete mapping of all `b0/u.C` values and all base-flag combinations.
- Whether the server always sends all three named skill records during login/world entry, or only when the skill state changes.

No APK or game code was modified. These findings extend the static client inventory and do not establish server-side combat rules.
