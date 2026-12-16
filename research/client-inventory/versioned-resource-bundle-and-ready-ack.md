# Versioned resource bundle, skill tables and readiness acknowledgement

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 APK, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

Relevant code:
- `a0/a.n(LY/a;)` — main inbound opcode dispatcher.
- `a0/a.a(DataInputStream)` — parser/writer for the versioned resource bundle.
- `b0/l.y0()` — version equality gate and post-load transition.
- `b0/l.w0()`, `v0()`, `x0()`, `z0()` — parsers for local resource tables.
- `a0/b.a0(byte)` and `a0/b.o()` — small outbound control packet.
- `a0/a.k(LY/a;)` — additional subcommand-driven resource/skill updates.

## 1. Inbound versioned resource bundle: opcode -87 (0xA9)

The main inbound dispatcher maps signed opcode `-87` (`0xA9`) to a branch that:
1. marks the packet stream and invokes `a0/a.a(DataInputStream)`;
2. resets the stream and copies the full remaining payload into a temporary byte array (the copy is not otherwise used in the observed branch);
3. persists the current received resource-version byte as `NRdataVersion`;
4. clears the resource-transition flag `h0/d.E`;
5. invokes `b0/l.y0()`.

### Bundle payload parser

`a0/a.a(DataInputStream)` reads:
1. one signed byte into `b0/l.Z1`;
2. six blobs, each parsed by `LM/a.P(DataInputStream)`, which reads a signed 32-bit length followed by that many bytes.

The six blobs are written to app-private named files:
- `NR_dart`
- `NR_arrow`
- `NR_effect`
- `NR_image`
- `NR_part`
- `NR_skill`

After writing, it attempts to delete a file named `NRdata`. This parser therefore defines a versioned resource package with six separately length-prefixed components. The outer transport frame has its own length field; each of the six inner blobs has an independent 32-bit length.

## 2. Version equality gate and local resource loading

`b0/l.y0()` compares four pairs of byte-valued version fields:
- `d2` against received `Z1`;
- `e2` against `a2`;
- `f2` against `b2`;
- `g2` against `c2`.

Only if all four pairs match does the method execute the local reload sequence:
1. `b0/l.w0()` — opens cached `NR_dart` and parses it;
2. `b0/l.x0()` — opens cached `NR_effect` and parses it;
3. `b0/l.v0()` — opens cached `NR_arrow` and parses it;
4. `b0/l.z0()` — opens cached `NR_skill` and parses it;
5. obtains the network singleton and invokes `La0/b.o()`.

The four methods parse binary data into the client's local tables (dart/projectile, effect, arrow and skill-related state). The exact semantic field names within every binary table remain a separate reverse-engineering task.

The other two bundle files, `NR_image` and `NR_part`, are written by the bundle parser but are not consumed by those four methods in this exact equality-gate sequence. Their consumer paths must be mapped independently.

## 3. Readiness/control packet

`La0/b.o()` creates a packet through `La0/b.a0(13)`.

The factory `a0/b.a0(byte)` creates outer opcode `-28` (`0xE4`) and writes the supplied byte. Therefore the packet emitted after all four version comparisons match is:

| Field | Value |
|---|---|
| outer opcode | `-28` (`0xE4`) |
| payload | one byte: `13` |

No other payload fields are written by this method.

This is direct evidence of a client-side readiness/control message emitted after the local resource reload sequence. The client code does not prove what the server does with it, whether the server blocks a later phase pending receipt, or whether every session takes this path. It is nevertheless an important packet to preserve in any compatible protocol implementation.

## 4. Additional skill-data updates: outer opcode -30 (0xE2)

The main dispatcher maps outer opcode `-30` (`0xE2`) to `a0/a.k(LY/a;)`. That handler begins with a subcommand byte and contains multiple branches.

One branch reads:
- a UTF resource/table name;
- a 32-bit byte count;
- that many bytes.

The names `KSkill`, `OSkill` and `CSkill` select three distinct parsers:
- `KSkill` → `b0/l.a0(byte[])`;
- `OSkill` → `b0/l.b0(byte[])`;
- `CSkill` → `b0/l.Z(byte[])`.

Other subcommands handle additional UI/game state updates; they are not all resource files. The full subcommand table still needs to be catalogued before this outer opcode can be specified exhaustively.

This is a second resource-data mechanism, distinct from the six-blob `0xA9` package: named skill tables are delivered as individual length-prefixed payloads.

## 5. Confirmed vs unresolved

**Confirmed statically**
- opcode `0xA9` carries a version byte and six inner 32-bit-length blobs;
- the blobs are stored as six named app-private resource files;
- four version-pair comparisons gate the local parser/reload sequence;
- four local resource tables are parsed before the client sends outer opcode `0xE4` with payload byte 13;
- outer opcode `0xE2` carries subcommand-specific updates including three named skill-table blobs.

**Unresolved**
- source/meaning of all four version pairs and whether they correspond to four independent package revisions;
- full binary schemas of `NR_dart`, `NR_arrow`, `NR_effect`, `NR_image`, `NR_part` and `NR_skill`;
- consumers of `NR_image` and `NR_part`;
- complete subcommand catalog for opcode `0xE2`;
- whether the server waits for `0xE4 / 13` before proceeding, and what state transition follows it;
- failure/retry behavior when version pairs do not match or one blob is absent/corrupt.

This evidence supports documenting a client-side readiness packet, but not inventing server-side timeout or acknowledgement semantics. No APK or code was modified.
