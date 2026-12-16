# World-entry packet and scene initialization

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 APK, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

This document extends:
- [Account bootstrap and login](account-login-request-response.md), which left character/world entry after credential submission unresolved.
- [Versioned resource bundle](versioned-resource-bundle-and-ready-ack.md), which described the six delivered blobs and readiness gate.
- [Map and effect assets](map-tile-and-effect-asset-formats.md), which documented the packaged map files and tile records.
- [Entity lifecycle](entity-lifecycle-movement-and-action-updates.md), which documented the active world entity collections.

Primary source:
- `a0/a.n(LY/a;)` — main inbound opcode dispatcher.
- `b0/l.R()` — local `NR_part` and `NR_image` table loading.
- `b0/j.f()` — scene/map manager entry/reset.
- `b0/j.i()` — selects the active map metadata from the loaded map data.

## 1. Inbound outer opcode 2: world/scene entry transition

The main inbound dispatcher `a0/a.n` branches on the packet's outer opcode. For opcode `0x02`, it performs this sequence:

1. Clears the local-player/world transition flag `b0/e.c5`.
2. Checks the world manager's initialization flag `b0/l.V0`.
3. If the manager is not in the already-initialized state, obtains/initializes the singleton `b0/l` and calls `b0/l.R()`.
4. Clears transient UI/message state through `Lf0/a.j()`.
5. Sets `b0/j.o = true`.
6. Obtains the singleton scene/map manager `b0/j` and calls `b0/j.f()`.

This is a confirmed server-driven transition into the client world/scene initialization path. It is not, by itself, a full character-spawn schema: the actual entity records are handled by other opcodes, including the spawn packet documented separately.

The code does not show a length-prefixed payload being consumed in this opcode-2 branch before the initialization sequence. Treat it as a control/transition packet in the observed branch, not as the complete world-state payload.

## 2. World manager local table loading: NR_part

During `b0/l.R()`, the client reads the app-private cached file `NR_part` using a `DataInputStream`.

Observed structure:
1. A signed short record count.
2. For each record:
   - one byte passed to the `La0/b` constructor;
   - a constructor-defined fixed-size array of `Z/D` entries;
   - for each entry, one short stored in `Z/D.a`, followed by two bytes stored in `Z/D.b` and `Z/D.c`.

The parser stores the resulting array of `La0/b` objects in `b0/l.x1`. The exact meaning of the record type byte and the three fields in each `Z/D` record is not established yet. The constructor for `La0/b` determines the per-type array size; this should be decoded before naming the table as body parts, costumes, equipment or another category.

## 3. World manager local table loading: NR_image

The same `b0/l.R()` method then reads `NR_image`.

Observed structure:
1. A signed short count.
2. For each record:
   - one unsigned byte;
   - four signed shorts.

The parser allocates `h0/h.a` as a two-dimensional integer array with five columns and one row per record, then stores those five values in order. This gives a concrete five-field record shape, but the client code inspected here does not establish semantic labels for the fields.

These files belong to the resource bundle described in the resource protocol document, but their runtime parsing is deferred until the opcode-2 world-entry path. This adds an important distinction: receiving and acknowledging the six resource blobs is not the same operation as loading every table into the active world model.

## 4. Scene/map manager entry

`b0/j.f()` performs the scene entry/reset sequence:
- clears `h0/d.C`;
- clears the active flag on the global `b0/t` helper;
- calls `Lf0/a.j()` to clear transient UI/message state;
- invokes the superclass scene reset `h0/k.f()`;
- computes and stores two map-related values in `b0/j.q` and `b0/j.r` through `b0/C.j(0,3)`;
- calls `b0/j.i()` to apply the selected map data to the scene manager;
- clears `b0/e.c5` again;
- if a scene UI object exists, updates its text from `Z/Y.p0`;
- conditionally creates a scene interaction/menu entry from the current `b0/E` selection when the corresponding global UI flag is enabled.

The map manager's constructor and map-table loaders are covered in the existing map asset document. Here the key new finding is the explicit handoff from inbound opcode 2 into that scene manager.

## 5. Relation to entity and character initialization

The opcode-2 path initializes world/scene state and local resource tables. Entity records are separate:
- outer opcode `-5` constructs/updates entity objects (see entity model and spawn packet);
- outer opcodes `-6`, `-7` and `-8` update entity lifecycle and movement (see entity lifecycle document);
- opcodes `-9` through `-13` update transient action objects.

The client therefore has a staged world-entry architecture:
1. Resource blobs are received and version-checked.
2. The client sends the resource-ready acknowledgement.
3. The server sends a world-entry/control packet (opcode 2).
4. The client loads the `NR_part` and `NR_image` local tables and resets/initializes the scene manager.
5. Entity and transient action packets populate/update the live world state.

This ordering is statically consistent with the call paths, but a live packet capture is still needed to verify the exact server send order and whether every session follows the same sequence.

## 6. Confirmed vs unresolved

**Confirmed statically**
- Inbound opcode 2 invokes the world manager initialization path and the scene/map manager entry method.
- `b0/l.R()` parses `NR_part` and `NR_image` into in-memory structures.
- `NR_part` has a short count followed by typed records containing a fixed number of short/byte/byte tuples.
- `NR_image` has a short count followed by records of one unsigned byte and four shorts.
- `b0/j.f()` resets scene/UI state and calls `b0/j.i()` to apply map selection.
- Entity spawn and movement packets are separate from opcode 2.

**Unresolved**
- Semantic names for the `NR_part` record type and `Z/D` fields.
- Semantic labels for the five `NR_image` columns.
- Full ordering/conditions for all post-login packets and whether opcode 2 always precedes the first entity spawn.
- The exact relationship between the opcode-2 transition and character selection, if any; the observed branch assumes the local player/world manager already exists.
- Runtime verification against a live server.

No APK or game code was modified.
