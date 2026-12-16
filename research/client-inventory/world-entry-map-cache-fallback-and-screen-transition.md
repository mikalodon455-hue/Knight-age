# World entry: local map cache, server fallback, and screen transition

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali in `decoded-project-original.zip`. No optimized APK is used for the findings below.

## Scope and correction

This note closes a control-flow gap in the world-entry/map-bootstrap path. It complements (rather than repeats) the packet field inventories in `research/server-selection-control-plane.md`, especially sections 35–41, and the packaged map formats in `map-tile-and-effect-asset-formats.md`.

**Correction to the earlier reading of section 39:** outer `-28` (`0xe4`), subcommand `10`, is not the normal source of the initial player coordinates/scene records. It is the fallback path used after the client cannot load the selected local `/mymap/{id}` file. It supplies the missing grid and then replays the retained outer `-24` packet. The coordinates and scene metadata are parsed from that retained `-24` packet.

## 1. Dispatcher routing in the original APK

The main inbound dispatcher is `a0/a.n(LY/a;)`.

| Outer ID | Dispatch path | Confirmed action |
|---:|---|---|
| `-30` / `0xe2` | `:pswitch_a` → `a0/a.k(LY/a;)` | Local-player/session initialization, including server ID binding and state arrays. |
| `-28` / `0xe4` | `:pswitch_8` → `a0/a.j(LY/a;)` | Subcommand dispatcher; subcommand 10 handles a server-supplied map grid for the deferred-map path. |
| `-24` / `0xe8` | `:pswitch_5` in `a0/a.n` | Map identity/metadata, local map-cache attempt, and scene-tail parsing or deferred retention. |

The distinction between the outer message and its inner subcommand matters: `-28` is the outer message; `10` is the signed-byte subcommand read by `a0/a.j`.

## 2. Normal path: local map asset is present

The outer `-24` branch first clears transient map/world state, then reads the map identity and associated metadata into `b0/J`. The leading fields include the unsigned map ID (`b0/J.q`), signed-byte selectors/flags (`w/e/t`), a consumed byte, a modified-UTF map-associated string (`p`), and another signed byte (`s`). It also compares the received map ID with the current one and records the result in `b0/l.t4`.

It then calls `b0/J.j()`, which:

1. Opens `/mymap/{mapId}` through the app resource loader.
2. Reads the first two bytes as width and height.
3. Allocates the tile-value array `b0/J.g`.
4. Reads width × height cell values.
5. Allocates the parallel `b0/J.h` array.

If that succeeds, the same outer `-24` message is passed to `a0/a.g(LY/a;)` for the remaining scene payload. That shared parser reads the initial local-player coordinates and the counted scene-associated records described in the existing world-entry sections. It then reads the map-associated tail values, including `b0/J.u`, and passes the next byte to `a0/a.f(byte)`. After the shared parser returns, the outer `-24` branch reads its final map flag into `b0/J.o` and sets the delayed map-image scheduling state (`f0/a.w0 = 2`, deadline approximately one second later).

Thus, on the normal path, **the local packaged map grid comes from `/mymap/{id}`, while the spawn coordinates and scene records are carried in the same outer `-24` packet**.

## 3. Missing local map: request, retain, and replay

The `b0/J.j()` call is inside a dedicated exception path. If local map loading fails, the client does not continue parsing the remaining `-24` payload as if the grid existed.

Instead, the catch path:

1. Calls `La0/b.k0(mapId)`.
2. `La0/b.k0(int)` constructs outer message **10** (`0x0a`) and writes the map ID as one byte.
3. Stores the original `-24` message object in the singleton `La0/a.a` field.
4. Returns from this branch without consuming the retained packet's scene tail.

This is a deferred-replay design: the original map/scene packet remains available while the client requests the missing grid.

### 3.1 Outer -28, subcommand 10 — fallback grid response

In `a0/a.j(LY/a;)`, the subcommand-10 branch:

1. Clears the current `b0/J.g` and `b0/J.h` arrays and requests garbage collection.
2. Reads signed-byte width and height.
3. Allocates `b0/J.g` for width × height cells.
4. Reads each cell as a signed byte and adds 256 to negative values, storing the resulting unsigned 0–255 value.
5. Allocates `b0/J.h` with the same length.
6. Retrieves the retained original message from `La0/a.a` and passes **that retained message**, not the current grid-response message, to `a0/a.g(LY/a;)`.
7. Reads the trailing map flag from the retained message, closes/releases the retained message, and clears `La0/a.a`.
8. Calls `b0/l.J().f()` to activate the world screen.

This confirms the fallback packet's role: it provides the grid required to resume processing the previously retained map-entry packet.

### 3.2 Which packet contains which data

| Data | Normal path | Missing-map fallback |
|---|---|---|
| Map ID and map metadata | Outer `-24` | Retained outer `-24` |
| Base grid dimensions/cells | Local `/mymap/{id}` | Outer `-28`, subcommand `10` |
| Initial local-player coordinates | Outer `-24` shared scene tail | Retained outer `-24` shared scene tail |
| Scene-associated records | Outer `-24` shared scene tail | Retained outer `-24` shared scene tail |
| Final map flag | Outer `-24` | Retained outer `-24` |

Do not parse the fallback grid-response payload as if it also contained the initial player coordinates or the `Z/X` / `b0/u` scene records.

## 4. Shared scene-tail parser and initialization subroutine

The shared `a0/a.g(LY/a;)` parser is called from both paths:
- directly on the current outer `-24` message when the local map asset loads; or
- on the retained outer `-24` message after outer `-28`/subcommand `10` supplies the missing grid.

At the end of its successful parse, `a0/a.g` calls `a0/a.f(byte)`. This subroutine is a larger scene/player reset-and-initialization path, not merely a screen setter. The inspected operations include:

- reset of world/UI flags and transient references on `b0/l`, `b0/j`, `b0/y`, and the local `b0/e` singleton;
- conditional loading through `b0/l.R()` of the `NR_part` table when the relevant existing-resource and map flags permit it;
- `b0/J.i()` tile-set selection/loading, including the selected `/t/{tileSetId}$1.png` resource path and associated tile-resource state;
- derivation of map pixel extents from grid width/height using 24-pixel cells;
- construction of map-side auxiliary state from the selected tile metadata;
- clearing local-player transient references such as the active skill/action/target-related fields;
- `b0/l.X()` initialization of three `/e/sp{0,1,2}.png` resources and associated screen/layout arrays;
- map-edge handling that can adjust the local player's position and call the connection helper's movement-send path;
- initialization of world timing/camera values and eventual call to `b0/l.f()`.

The byte passed to `a0/a.f` has branch-dependent consequences. The method distinguishes value 1 (uses the current local-player X coordinate when calling `b0/l.W`), value 0 (uses the default `-1,0` pair), and value 2 (also follows a special transient-effect/animation branch). These are observed control values; their server-side business names are not established here.

A notable guard is that the local-player `o0` collection is expected to be empty at the point where this routine reaches the screen-transition section. A nonempty collection enters an explicit `ClassCastException` path rather than being normalized. This should be preserved as an observed exceptional branch, not dismissed as harmless.

## 5. Screen activation and repeated call

`b0/l.f()` performs world-screen activation work and then calls `h0/k.f()`. The superclass method:

- runs the common screen cleanup/update helpers;
- assigns the active screen reference `f0/a.a0 = this`;
- enables full-screen mode on the game surface.

The `b0/l.f()` override also resets selected input/player flags, enables its two world helper objects, and, when its guard permits, queues an empty outer message `-39`. The packet's server-side meaning is not established by this inspection.

**Repeated invocation in the fallback path:** `a0/a.g` calls `a0/a.f(byte)`, and that subroutine can call `b0/l.f()`. After the retained message has been processed and released, the outer `-28`/subcommand-10 handler also explicitly calls `b0/l.f()`. The static call path therefore contains two screen-activation calls in the fallback route. This is a confirmed call sequence, but its runtime effect (idempotent reinitialization versus a meaningful second activation) has not been tested.

## 6. Failure and recovery boundaries

- **Local `/mymap/{id}` unavailable:** request outer 10 with the map ID, retain the original outer `-24` message, and wait for the `-28`/10 grid path.
- **Shared scene-tail parse fails:** `a0/a.g` has a catch path that calls `f0/a.g()`, sets `b0/E.y`, and calls `f0/a.j()`; it then clears the temporary transition flag. The precise user-facing recovery screen is not inferred here.
- **Fallback grid/replay fails:** the `a0/a.j` handler's outer exception path releases the current message and exits; no successful world activation is proven for that failed parse.
- **Conditional resource reload:** `a0/a.f(byte)` does not unconditionally reload `NR_part`; its guards include the existing world/resource flags.
- **No server implementation is available:** the outer-10 request and outer-`-28`/10 response relationship is inferred from the client request, retained packet, response parser, and replay call chain. It does not reveal the server's internal cache or file-serving implementation.

## 7. Relationship to the other world reports

- `server-selection-control-plane.md` sections 35–38: remote-entity registry and local-player/session initialization.
- `server-selection-control-plane.md` sections 39–41: map grid, tile flags, local coordinates, and scene metadata schemas. Apply the correction in this document to the packet ownership/order for the fallback path.
- `map-tile-and-effect-asset-formats.md`: packaged map resource formats.
- `game-surface-frame-tick-f0-a.md`: active-screen frame hooks and deferred image-request scheduling.
- `entity-model-and-spawn-packet.md` and `entity-lifecycle-movement-and-action-updates.md`: entity creation/update after the world scene is active.

## 8. Coverage status

The normal local-map path and missing-map fallback path are now traced through dispatch, grid acquisition, retained-packet replay, shared scene parsing, local-player reset, and active-screen assignment in the original APK. This closes the **world-entry/map-cache branch**; it does not mean the entire world runtime is complete. The world screen's full `b0/l.g()` update, `b0/l.d()` rendering, `b0/l.h()` input, and their entity/effect subfunctions remain a separate end-to-end system to finish.

No APK, Smali, build workflow, or runtime code was modified.
