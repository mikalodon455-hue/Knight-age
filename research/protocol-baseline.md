# Chú Bé Rồng 2.5.0 — client protocol baseline

Status: static client analysis with REA 4.1.0 / JADX headless MCP 0.7.1, cross-checked against the decoded Smali from the same optimized APK build. No live packet capture or server-side source has been obtained.

## Artifact identity and REA evidence

- Package: `com.bluedragonss.boysss`
- Version: 2.5.0 / versionCode 292
- minSdk 24; targetSdk 35
- REA reported 562 classes and 3,015 resources.
- REA/JADX engine: `jadx-headless-mcp 0.7.1`; pinned JAR SHA-256 verified by the workflow.
- Initial REA run completed 8/8 operations with exit code 0. It inspected `a0.a`, `g0.b`, `G.i`, `b0.E`, decompiled `a0.a.n`, and traced its references.
- REA reports mark the method body as complete, but JADX emits warnings about duplicated blocks and incorrect switch reconstruction in the large packet dispatcher. Cross-check important branches against Smali.
- Evidence is static and tied to the shipped APK; it does not establish runtime/server behavior.

## TCP transport and channels

- `androidx/activity/a.smali`, method `a(int, String)`, creates `new Socket(host, port)`, enables TCP keepalive, and wraps the socket streams in `DataOutputStream` and `DataInputStream`.
- No explicit `Socket.setSoTimeout` or custom connect timeout was found in the scanned client Smali. The constructor performs the connection synchronously.
- `g0/b.smali` owns the connection state, streams, key bytes, and counters. It has two static singleton references (`t` and `u`) and code paths selecting between them. Their exact semantic roles are not yet proven.
- The socket setup stores the socket and streams on the selected `g0.b` instance. The connection is not TLS in this code path.
- `G.i.run()` is a multi-purpose Runnable with switch-dispatched branches. One branch is the receive loop; a separate cleanup branch sleeps 20,000 ms before closing a connection if it is still marked active. Do not mistake this isolated cleanup delay for a confirmed resource-download timeout.

## Server-list configuration

- `b0/E.smali` contains built-in server-list strings. One configuration uses hostnames such as `dragon1.teamobi.com` through `dragon7.teamobi.com`, `dragon10.teamobi.com`, `dragon11.teamobi.com`, and `dragonwar.teamobi.com`; another branch contains literal IP-address entries.
- Common listed ports include 14445, with additional entries on 14446, 14447 and 20000. The strings also carry numeric flags after host/port; their full meaning is not yet mapped.
- The code chooses between the hostname and IP-based lists based on an application mode value (`LM/a.m`). This is client configuration evidence, not proof that every listed endpoint is currently online.
- The actual selected host/port is passed to the socket constructor. Next task: trace the server-list selection UI/parser and the two `g0.b` instances to determine channel purpose.

## Packet framing

- Outgoing packet writer: `g0/b.smali`, static method `a(Lg0/b;LY/a;)V`.
- Incoming packet parser: `G/i.smali`, method `b()LY/a;`.
- For ordinary packet types, the frame is: one-byte message type, two-byte unsigned payload length (big-endian), then that many payload bytes.
- The parser treats these message types specially: `-32`, `-66`, `11`, `-67`, `-74`, `-87`, `66`, and `12`. For these it reads three length bytes, adds 128 to each decoded byte, and combines them into a 24-bit payload length. These are not merely “some packets” with a larger ordinary 16-bit length; they use a distinct three-byte length branch.
- When key mode is active, the type byte, length bytes, and payload bytes are decoded through the inbound rolling XOR key. Outbound encoding uses a separate rolling index.
- Payload reads use a loop around `DataInputStream.read(byte[], off, len)`, not `readFully`, and the loop terminates when the stream returns -1. A truncated frame therefore deserves explicit error-path testing; do not assume the parser guarantees a complete payload.
- The writer flushes after each packet and updates a byte counter by payload length + 5.

## Key negotiation and rolling transform

- The connection setup sends message type `-27` with an empty payload (verified in `androidx/activity/a.smali`).
- The receive loop in `G.i.run()` detects incoming type `-27` and routes it to `G.i.a(LY/a;)`; ordinary messages are passed to `La0/a;->n(LY/a;)`.
- `G.i.a(LY/a;)` reads a one-byte key length, then that many key bytes. It applies the client's cumulative adjacent-byte XOR transform to the key array, stores it on `g0.b`, reads a UTF string and a 32-bit integer into `LH/g.d` and `LH/g.e`, and enables key mode.
- `g0.b.b(g0.b, byte)` decodes inbound bytes using key index `o`; `g0.b.k(byte)` encodes outbound bytes using key index `p`. Both indices wrap at the key-array length. The independent counters mean inbound and outbound streams advance separately.
- The UTF string and integer appear to be passed to a connection/server-selection callback in one branch; their semantics are still unknown. Do not label them as session credentials without evidence.
- The XOR layer is obfuscation, not modern authenticated encryption.

## Resource update flow

- Resource packet handling is in `a0/a.smali`, method `n(LY/a;)`.
- REA confirms that this method is called from `G.i.run()` via the ordinary-packet dispatch path.
- Previously established packet type 2 contains a UTF resource name, a byte length and the resource bytes. The client reads the expected number of bytes, compares against the local resource and saves if different. Packet type 3 carries the resource version/completion signal; the client stores `ResVersion` and finishes the update flow.
- The inspected handler has no per-file acknowledgement packet sent back to the server.
- V13 removed an artificial local `Thread.sleep(file_size / 100)` after a resource was received and saved. This does not prove or change any server-side deadline.
- The client has a separate connection cleanup branch with a 20-second sleep, but its relationship to the resource transfer path is not established.

## Confirmed vs unresolved

Confirmed from static client code:
1. TCP socket transport with Java data streams and keepalive.
2. Ordinary 1-byte type + 2-byte length framing; special type set uses a 3-byte length.
3. Rolling XOR key negotiation and independent inbound/outbound key indices.
4. Type -27 negotiation dispatch; ordinary packets reach the central packet dispatcher.
5. Resource packets are handled by `a0.a.n`; no per-resource ACK was identified.
6. Built-in hostname/IP server lists and several ports are embedded in `b0.E`.

Still unresolved:
1. The precise role of the two `g0.b` channels and whether both are always required.
2. Meaning of the UTF string/integer in the key negotiation response.
3. Complete semantics of all special three-byte-length message types.
4. Packet IDs and schemas for login, character selection, movement, combat, inventory, chat and world state.
5. Server-side timeout policy and why the client is prompted to restart during resource updates.
6. Any server implementation, database schema, account logic or live service behavior.

## Next analysis tasks

1. Complete expanded REA inspection of `G.i`, `g0.b` and `b0.E` methods; the expanded command set has been added to the workflow, but that second run has not yet been observed.
2. Trace the server-list parser from `b0.E` through the socket constructor and identify the role of each `g0.b` singleton.
3. Map every packet type dispatched by `a0.a.n` and identify request/response schemas.
4. Trace outgoing packet constructors and their call sites to recover client request schemas.
5. Correlate resource IDs and resource packet metadata with the asset/resource table.
6. If authorized runtime traffic is supplied, compare a sanitized capture with this static framing/negotiation model. Never collect or store passwords, session tokens or other account secrets.

## Evidence limitations

- These findings describe client code only; they do not reveal remote server source code or database contents.
- No live connection was intercepted, no server was probed, and no credentials were collected.
- Static decompilation may misrepresent large switch/exception blocks. Preserve unresolved disagreements and verify them against Smali.


## Follow-up REA / Smali trace — server-list cache (2026-12-09)

The expanded REA artifacts from runs #37 and #38 both completed successfully (31/31 selected method bodies available in each; all 68 REA exit records per run were zero). The two analyzed APK hashes differ, so findings are cross-checked across both runs but the binaries must remain separately identified.

### What `NRlink3` actually is

- `LM/a.C("NRlink3")` reads an app-private file named `NRlink3` + `2.5.0` using `Context.openFileInput`. It is a local cache read, not a network request.
- `b0/G.g()`, after its 30th update/tick and once per instance, attempts to load this cache. If it is absent, it calls `b0/E.m(E.v)` to build the cache from the built-in server-list string.
- When the cache exists, `b0/G.g()` parses it as: one configuration byte; one server-count byte; then, per server, UTF display name, UTF host, signed 16-bit port, and three config bytes; finally one trailing byte stored in `b0/E.m`.
- The parser tolerates missing second/third per-server config bytes by defaulting those entries to zero. A truncated/malformed file can still fail earlier reads; the broad IOException catch suppresses the failure.
- The parser applies the first byte through `Z/Y.a(byte)`, then fills the server arrays used by `b0/E`. It does not itself establish that the data came from a remote server.
- `b0/E.m(String)` serializes the parsed built-in string into the same cache format and saves it with `LM/a.Y("NRlink3", bytes)`. A separate serializer path saves `NRlink_extra`; this is distinct from the main server-list cache.
- Therefore, previous wording that could imply `NRlink3` is a remotely supplied dynamic list is too strong. What is proven is a versioned local cache with a built-in-string fallback. Whether a remote update can replace that cache remains unproven and needs a separate call-site/packet trace.

### Configuration byte

- `Z/Y.a(byte)` stores the value in static field `Z/Y.r5`.
- Value 2 selects the alternate base URL `http://dragonball.indonaga.com` and an alternate set of Indonesian UI strings/assets.
- Value 1 selects the default language/configuration branch; value 0 follows a separate branch. The full semantics and origin of the byte are not yet established.
- The cache's first byte is thus a client configuration selector, not evidence of a server port or protocol opcode.

### Runtime connection check in the list screen

- `b0/G.g()` checks the primary singleton `g0/b.t` after its tick counter reaches 150. If connected, it marks a state flag and invokes the server-selection screen's connected path; otherwise it initializes/uses the server-selection screen and invokes its connection path.
- This is UI/client lifecycle evidence. It does not reveal the remote server's timeout policy or prove a second resource socket is required.

### Corrected confidence statement

The static client evidence currently supports: **built-in server-list string -> serialized app-private cache -> parsed server arrays -> selected host/port -> TCP connection**. It does not yet support the stronger claim that the server list is dynamically pushed by the game server. Keep that as an open hypothesis until a distinct remote packet handler or runtime trace demonstrates it.


## Follow-up — remote server-list update packets confirmed (2026-12-09)

A further call-site trace now proves that the client can receive a server list remotely; this resolves the open question above.

- In `a0/a.smali`, a packet-dispatch branch checks packet type **2**, reads a UTF string from the packet payload, stores it in `b0/E.v`, invokes `LM/a.b()`, then calls `b0/E.m(E.v)` to parse and persist the received list into the `NRlink3` local cache. It then attempts to read one additional byte from the packet.
- In the same class, static method `r(byte, Y/a)` has an explicit branch for packet type **127** (`0x7f)). That branch also reads a UTF string, stores it as `b0/E.v`, invokes `LM/a.b()`, and passes it to `b0/E.m`; subsequent code reads a further byte and updates server-selection state.
- Thus `NRlink3` is indeed a local cache, but it can be populated from a server-supplied list via inbound packet handling. The cache's origin is not exclusively the built-in fallback. The earlier conclusion is refined: **local cache + built-in fallback + remote packet update path** are all present.
- The UTF payload itself is a comma-separated server-list string parsed by `b0/E.m`: each server entry has `name:host:port:flag1:flag2:flag3`; the final two comma-separated fields are configuration/trailing bytes. The exact semantic meaning of the flags is still unknown.
- Packet type 2 appears in the central incoming packet handler; packet type 127 is handled by the separate static dispatch method. Do not assume both are sent on the same connection or at the same stage until their caller and transport paths are traced.
- This is strong evidence of a control/configuration plane for server selection, distinct from the selected gameplay TCP connection. It does not disclose the remote server's implementation or prove which service emits either packet.

### Updated confidence

Remote server-list delivery is now **confirmed from client code** (inbound packet payload -> UTF string -> parser -> cache writer). The precise request/response handshake, which server endpoint sends it, and whether both packet types are used in normal startup remain unresolved.


### Dispatcher-level precision correction

The two values above are **subcommands inside higher-level messages**, not the outer TCP packet IDs. The Smali call chain establishes the enclosing IDs:

- In central dispatcher `a0/a.n(Y/a)`, outer message ID **-29** (`0xe3`) selects `a0/a.i(Y/a)`. That handler reads an inner byte; when it equals **2**, it reads the UTF server-list string and calls `b0/E.m`. The next byte is read but its meaning is not established.
- Outer message ID **0x18** selects `a0/a.y(Y/a)`. That handler reads an inner subcommand byte and passes it to `a0/a.r(byte, Y/a)`; when that subcommand is **127** (`0x7f`), the branch reads the UTF server-list string and calls `b0/E.m`. It then reads a further byte and may process per-server metadata.
- Therefore, the confirmed control-message paths are **outer -29 / inner 2** and **outer 0x18 / inner 0x7f**. Do not model 2 or 127 as top-level TCP packet IDs.
- The second path continues beyond the list string: it reads a count and then per-entry byte/short data into `b0/E.q` and `b0/E.r`. The purpose and schema of those additional fields are not yet mapped; preserve them as an unresolved extension rather than discarding them in a server emulator.


## Follow-up — request/response pair for the server list (2026-12-09)

The outbound half of the `-29 / inner 2` exchange is now identified:

- `a0/b.y0()` constructs a message with `a0/b.Z((byte)2)`. That helper creates outer message ID **-29** and writes inner subcommand **2** as the first payload byte.
- The method then writes, in order, the client-type preference (`LM/a.m`), `a0/b.h`, a boolean false, screen width and height as 32-bit integers, another boolean false, the `Lf0/a.u` boolean, and a UTF platform/version string formed as `getPlatformName() + "|2.5.0"`. It also attempts to include/use the bundled `res/info` resource in the same setup path; its exact contribution needs another pass because the decompiled branch is unusual.
- `a0/a.l(true)` invokes `a0/b.y0()` and then `a0/b.e()`, placing this request in the connection-start/login setup path.
- The matching inbound path is central dispatcher outer ID **-29** -> `a0/a.i()` -> inner subcommand **2** -> UTF server-list string -> `b0/E.m()` -> update the local `NRlink3` cache. The response handler consumes one additional byte, whose semantics remain unknown.
- This is now a confirmed request/response pair for server-list/config bootstrap on the main client channel. It gives a concrete message schema for implementing the control-plane response, while the exact extra byte and resource-info field remain unresolved.


## Follow-up — extended server-list/status response (outer 0x18)

The second inbound path carries more than a replacement list:

- Central dispatcher maps outer message ID **0x18** to `a0/a.y(Y/a)`. The first payload byte is a subcommand; subcommand **127** enters the server-list update branch.
- The branch first reads the UTF server-list string and feeds it to `b0/E.m`, replacing the parsed server arrays and writing the `NRlink3` cache.
- It then reads a count byte (N). For each entry it reads one signed status byte into `b0/E.q[i]`.
- If that status byte is greater than -1, it reads four signed 16-bit values into a per-server `b0/e` object (`e2`, `g2`, `f2`, `h2`) and one UTF string into `X`. If status is -1 or less, those extra fields are not read for that entry.
- After parsing, the handler calls `b0/E.p()`, clears several selection/UI flags, and then checks saved account/server preferences. It may proceed to the selected server's detail path or return to the server-selection screen.
- The field meanings (status, four shorts, trailing UTF text) are not yet established. Keep their order and conditional presence exactly as above in any protocol implementation; do not guess labels or omit the conditional record.
- Unlike the `-29 / inner 2` bootstrap response, this path is an extended server-list/status update that includes per-server metadata. The server-side trigger and normal timing remain unknown.


## Follow-up — adjacent startup message after server-list bootstrap

- The same `a0/a.l(true)` setup path calls `a0/b.e()` immediately after `a0/b.y0()`.
- `a0/b.e()` emits outer message ID **0x7e** with a single UTF string sourced from `LM/a.l`, then sends it through the wrapper's currently selected `g0/b` connection.
- The string's meaning is not established by this trace; do not call it a credential, token, or account identifier without further evidence. Its contents should be treated as potentially sensitive and excluded from logs/captures.
- This is a separate startup message adjacent to the `-29 / inner 2` server-list bootstrap. No evidence yet links the inbound `0x18 / inner 0x7f` extended status update directly to this `0x7e` message.


## Detailed server-selection control-plane analysis

A dedicated, line-by-line Smali report now exists at `research/server-selection-control-plane.md` (commit `46fcde7`). It expands the `0x18 / inner 0x7f` message schema and corrects the interpretation of its per-server metadata.

Key refinements:
- The per-server signed byte `q[i]` is used as an index into exactly three local `/iconHead_0.png`...`/iconHead_2.png` resources; `-1` is the no-icon sentinel. It is not proven to mean online/offline.
- If `q[i] > -1`, the next fields are four signed shorts `e2, g2, f2, h2` and one UTF string `X`; if q is negative, those fields are absent for that record.
- `e2/f2/g2` are used as indexes into the local `NR_part` appearance-part table. `h2`, under the renderer's conditions, is used as a dynamic part/resource key and can trigger outer packet `-63` with that short ID.
- The extension block is persisted separately as `NRlink_extra`; it is not part of `NRlink3`.
- The exact semantics of `X`, icon 0/1/2, and the trigger for inbound outer `0x18` remain unresolved.


The deep-dive was extended with byte-by-byte payload tables, parser pseudocode, signedness/conditional-field requirements, and the current negative result of the trigger search. Latest deep-dive commit: `0433426`. See `research/server-selection-control-plane.md`.


## Deep-dive update — dynamic appearance resource protocol

The dedicated report `research/server-selection-control-plane.md` now documents the complete client-side outer `-63` exchange. The client requests an appearance resource with a 16-bit ID; the server response carries the same 16-bit ID, a signed-byte count, and that many 16-bit sprite IDs. The client caches the returned list and the character renderer consumes each sprite ID through the normal sprite drawing path. This is a confirmed protocol exchange; the sprite pixel data itself is resolved separately by the client's resource system.

The same report now clarifies that metadata string `X` is rendered as presentation text beside the character/server preview, while its semantic label remains unknown. The exact trigger for inbound outer `0x18` and the mapping of `iconHead_0..2` remain open questions.


## Deep-dive update — login request layout

The dedicated server-selection report now documents the client-side login submission serializer and its call sites. The manual form path uses outer message ID `-29` with a caller-supplied inner subcommand byte, then modified-UTF account and password strings, fixed version string `2.5.0`, and a final caller-supplied signed byte. Saved-account and response-driven retry paths use the same serializer with different argument combinations. This is a client wire-layout finding only: the meanings of the subcommand/mode bytes, the full authentication response table, and the server-side verification behavior remain unresolved. Account/password values are excluded from the report. See `research/server-selection-control-plane.md`, section 22.


## Deep-dive update — authentication response branches

The server-selection deep-dive now maps outer response IDs -103 through -100 in the login response dispatcher. In particular, -102 reads a byte and can trigger a retry using locally stored account/password values; -101 reads a modified-UTF string, stores it under the selected server's `userAo<index>` preference, and resubmits using an empty password and a mode byte. The opaque string is deliberately not labeled as a token or credential because its semantic type is not proven. The complete response state machine and successful transition to character selection remain under investigation. See `research/server-selection-control-plane.md`, section 23.


## Deep-dive update — outer -103 selectable-list protocol

The detailed report now documents outer message `-103` as a request/response family. Its outbound builder writes a one-byte subcommand and, for nonzero subcommands, one extra byte. Inbound subcommand 0 supplies a count-prefixed list of appearance-bearing records and transitions the client into UI state 18; subcommands 1 and 2 update per-object state using an ID or category. The list strongly resembles character/preview selection, but exact record semantics and the selected-record-to-world transition are not yet proven. See `research/server-selection-control-plane.md`, section 24.


## Deep-dive update — -103/0 request trigger and nested list records

The detailed report now links a UI action (`b0/y.C`, selected index 3) to the outbound outer `-103` request with subcommand 0; the client then invokes its loading-state helper. The matching response populates the list UI. Each nested record component is a signed short plus signed int resolved through a local type table, with special remapping/scaling for types 22 and 23. The exact menu label and record semantics remain open. See `research/server-selection-control-plane.md`, section 25.


## Deep-dive update — UI-mode-dependent list request trigger

Section 26 of `research/server-selection-control-plane.md` refines the `-103/0` request trigger. In the normal UI branch (`b0/e.M1 == false`), selected index 3 sends outer `-103` with a one-byte zero payload. In the alternate branch (`M1 == true`), selected index 4 sends that same request, while index 3 sends a distinct outer `-107` message with an empty payload. The state-18 setup sets the screen state to 18, spacing to 24, and derives its visible record count from the received list. This mode-dependent mapping prevents incorrectly treating the UI index as a protocol subcommand. The selected-record action and world-entry packet remain unresolved. See `research/server-selection-control-plane.md`, section 26.


## Deep-dive update — state-18 record selection request

The server-selection deep-dive now traces the selected-record confirmation callback. The client stores the chosen `Z/l` record, opens a contextual menu, and callback `0x272e` sends outer `-103` with payload `[signed byte 1, signed byte selectedIndex]`; it then clears the transient UI overlay. Callback `0x272f` closes the primary connection instead. The inbound `-103/1` handler reads an int32 object ID plus a signed byte and updates an object's state; despite the matching subcommand number, it is not yet proven to be the selection acknowledgement. The transition into the world and its bootstrap packets remain open. See `research/server-selection-control-plane.md`, section 27.


## Deep-dive correction — state-18 menu label semantics

A localization pass refined section 27: callback `0x272e` is attached to `Z/Y.P3`, which is “Tinggalkan” (“Leave”) in the Indonesian string set; callback `0x272f` is attached to `Z/Y.t1`, “Kembali” (“Back”), and closes the primary connection. Therefore `-103/1 + selectedIndex` is a selected-record action request, but it should not be called a generic confirmation or character-selection packet. The underlying game action and record type remain unknown. See `research/server-selection-control-plane.md`, section 28.


## Deep-dive update — state-18 records reference `NRitem0` definitions

A further trace shows that the records returned by `-103/0` reference `Z/q` definitions through `Z/r.a`, a local table populated by `a0/a.h` and persisted through the `NRitem0` path. Each definition contains typed fields (two signed bytes, two modified-UTF strings, an int32, two shorts, and a boolean); the UI uses the definition strings and typed `Z/o` components to render row/detail information. This makes an item/object catalogue interpretation more likely than a player-character list, but does not yet prove whether state 18 is inventory, shop, group, or another screen. Keep the protocol labels neutral. See `research/server-selection-control-plane.md`, section 29.


## Deep-dive update — state-18 entries expose race and power requirements

The detail builder b0/y.m(Z/l) provides stronger semantics for the records returned by -103/0: the referenced Z/q.c byte selects a race restriction line (Earth, Namekian, or Saiyan); Z/q.i is displayed as **Power required** and compared with the player's b0/e.m value, which is displayed as **Your power** when the requirement is unmet; Z/q.e is shown as a description. This supports a skill/ability-like catalogue interpretation, but does not conclusively identify the state-18 screen or the -103/1 action. Do not call it a skill-learning or purchase packet until navigation and action semantics are traced. REA #37 decoded Smali evidence only. See research/server-selection-control-plane.md, section 30.


## Correction — outer -103/1 is “Change flag,” not “Leave”

The menu entry that sends -103/1 is localized as Z/Y.I1 = **“Ganti bendera”** (“Change flag”) and uses callback 0x272e. The distinct Z/Y.P3 = **“Tinggalkan”** (“Leave”) entry uses callback 0x7d6, not -103/1. The -103/1 response supplies an entity ID and signed-byte value that updates b0/e.z1; that field is passed to the sprite renderer. Treat the response value as an opaque flag/marker sprite selector. See sections 28 and 31 of research/server-selection-control-plane.md.


### Outer -107: alternate UI branch, empty outbound body

REA #37 shows the alternate branch in `b0/y.C()` constructing outer message -107 (`0x95`) with no payload bytes, then updating UI/loading state. The central receive dispatcher `M/a.V()` has no mapped case for -107 in its inspected switch ranges. This does not establish server-side behavior or prove no other receive path exists. Keep -107 separate from the -103 list and change-flag subcommands. See section 32 of `research/server-selection-control-plane.md`.


### Gameplay receive families -128 and -127

REA #37's M/a.V() dispatcher maps outer -128 to an entity-scoped event/effect handler: subtype + entity int32, with subtype 0 adding a structured m/e record, subtype 1 updating by short, subtype 2 clearing/resetting via b0/e.p0(-1,0). Outer -127 routes subtype 0 short-array + byte + int32 + short to b0/i.i(...); subtype 1 stores a short array in b0/i.H and sets its state byte to 3. Exact field meanings and relation to initial world entry remain unknown. See section 33 in research/server-selection-control-plane.md.


### Outer -128/-127 deeper trace

The -128 subtype-0 path creates entity-owned `m/e` animated-effect instances: they are advanced by the entity update loop, drawn by the entity/world render path, and removed individually by effect ID or cleared as a collection. Effect definitions are resolved through the client resource path `/x{clientType}/effectdata/{effectId}/data`. The -127 path feeds the separate `b0/i` singleton visual/UI subsystem; its short-array handler initializes screen-relative geometry and work arrays, while subtype 1 stores a short array and sets an internal state byte. Its exact user-facing purpose remains unresolved, so it is not identified as map/zone/spawn data. Neither packet proves world entry. See section 34 of `research/server-selection-control-plane.md`.


### Active world-entity lifecycle: outer -5, -4 and -3

REA #37's central inbound parser confirms an active entity registry at `b0/l.D1`. Outer -5 (0xfb) reads entity ID + entity type, parses the entity body (including appearance keys, two coordinate shorts `p/q`, and additional metadata), then registers the entity in D1 if its ID is not already present. The entity body parser's positive optional-tail marker reaches an exception/failure path after consuming its extra fields; preserve this behavior until clarified. Outer -6 reads an entity ID and removes the matching D1 entity (with conditional transition effect). Outer -3 reads entity ID + two signed shorts and calls `b0/e.Z(x,y,0)` to update position. `b0/l.D(id)` searches the same registry and the world renderer iterates it. This establishes entity create/move/remove, but not map bootstrap, local-player identity, or the screen transition into the world. Full wire-order notes are in section 35 of `research/server-selection-control-plane.md`.


### World scene frame and separate singleton entity

REA #37's scene loop confirms `b0/l.D1` is actively updated and rendered: `b0/l.g()` iterates the vector and calls `b0/e.O0()` per entity; `b0/l.d(La0/b)` conditionally draws each entity through `b0/e.j0(...,p,q,0)`. The draw path separately renders static singleton `b0/e.Y4` (returned by `b0/e.a0()`) using its own coordinates, outside the D1 loop. `b0/l.A0()` clears D1 and related transient collections. This suggests, but does not yet prove, Y4 is the locally controlled player; its network-ID assignment and scene/map initialization remain unresolved. See section 36 of `research/server-selection-control-plane.md`.


### Outer -30 (0xe2), subcommand 0 — local-player/session initialization

REA #37's `a0/a.n()` dispatcher maps outer -30 to `a0/a.k()`. Subcommand 0 clears prior scene/entity collections, aliases the `b0/e.a0()` singleton (`Y4`) into `b0/l.O1`, and reads a server-supplied int32 into `Y4.y`. This directly binds a network ID to the separately rendered singleton and strongly supports it being the local controlled entity. The following confirmed prefix reads signed bytes A/z, short e2, modified UTF X, bytes A0/B0, int64 m (then calls `Y4.n()`), shorts I/J, a byte index into `b0/l.J1`, a byte-counted short list resolved through `Z/O.a`, then int64 h0 and int32 j0/i0. It then builds `Y4.v0` from a byte-counted array of `Z/l` records referencing local `Z/q` definitions and `Z/o` parts. This is a strong local-player/session-state initialization message, but not yet a complete packet schema or proof of map/terrain bootstrap. The three `/tWater/` resources loaded in the branch are water textures only. Full prefix and caveats are in section 37 of `research/server-selection-control-plane.md`.


### Outer -30/0 continuation: player collections and trailing state

REA #37's full subcommand-0 parser continues beyond the previously recorded prefix with byte-counted arrays `t0` and `u0` (in addition to `v0`). Non-sentinel entries resolve a short ID through `Z/r.a`, read an int32 quantity/value, consume two modified UTF strings, and parse a byte-counted list of `Z/o` parts. `t0` and `u0` entries also receive derived values; `u0` is later merged/compacted by `b0/e.p()` when definitions have `Z/q.h=true`, indicating quantity/stack semantics without proving its UI category. The handler then sets `Y4.w=1`, reads paired short arrays `b0/e.H4/I4`, three per-mode shorts, a boolean-like byte, an int32 time offset converted to milliseconds, one extra byte, updates the mode UI through `La0/b.D().F0/e()`, and optionally reads a trailing short/byte/short triple. Its final `MainActivity.a()` call only invokes billing `InapV3.handleAllPurchases()`; it is not the scene transition. Thus -30/0 is broad local-player/session initialization, but it does not itself establish map loading or the switch to the world renderer. Full details are in section 38 of `research/server-selection-control-plane.md`.


### World map bootstrap and world-scene transition — outer -24 and -28/15

REA #37 confirms two distinct map-init messages. Outer -24 (0xe8) selects the map ID (unsigned byte `b0/J.q`), reads map/tile metadata, and loads local base-map file `/mymap/{id}`; that file starts with width/height bytes and a width×height cell grid. Outer -28 (0xe4), subcommand 10, supplies the live grid: signed-byte width/height, then width×height bytes normalized to unsigned 0–255 into `b0/J.g`, plus same-sized auxiliary flag array `b0/J.h`. Grid indexing is row-major and map cells are 24 px. The separate flag array is used as a bitfield (render code tests masks including 0x20/0x40/0x80/0x100); preserve it separately.

The -28/15 handler delegates scene metadata to `a0/a.g()`. Its first two signed shorts are assigned to local singleton `b0/e.Y4.p/q` (also mirrored to D1/E1 and W2/X2), establishing initial local-player coordinates. It then parses counted scene-associated records, including `Z/X` records and `b0/u` scene-object families; exact labels for every subtype remain unresolved. Tile images are loaded through `b0/J.i()`; background definitions use `/mapBackGround/{id}.png`, so tile atlas, cell flags, backgrounds and scene-object records are distinct components.

The exact active-screen transition occurs after -28/15's grid and scene data parsing: the handler calls `b0/l.J().f()`, whose superclass `h0/k.f()` assigns the world-scene object to `Lf0/a.a0` and enables full-screen mode. Thus -30/0 initializes local-player ID/state, -24 selects map/base data, and -28/15 supplies live grid + initial coordinates + scene records and activates the world screen. Full five-point trace and caveats are in section 39 of `research/server-selection-control-plane.md`.


### Deep-dive update — map auxiliary flag bitfield (section 40)

REA #37's Smali confirms that the map's auxiliary `b0/J.h` array is a row-major integer bitfield separate from tile values `b0/J.g`. The client tests individual masks to select renderer behavior: `0x20` and `0x80` draw animated 24×24 overlays; `0x10` and `0x200` route through a special overlay helper; `0x100` skips a rendering branch; and `0x40` gates a conditional rendering path. These are observed effects, not semantic names for terrain types.

The client also mutates this array locally: movement/position logic tests `0x400`, ORs `0x200` into nearby cells under a branch, and clears only `0x200` through `b0/J.h(pixelX,pixelY)`. Thus the auxiliary array is not necessarily a read-only copy of initial server data. Exact gameplay meanings and any separate incremental server update packet remain unresolved. See section 40 of `research/server-selection-control-plane.md`.


### Deep-dive update — counted scene metadata families (section 41)

REA #37's `a0/a.g()` parser now has a more precise scene-metadata layout. Following the local-player's two signed-short coordinates, it reads a signed-byte count of `Z/X` records (four signed shorts, two booleans, modified UTF), then a second signed-byte count of heterogeneous `b0/u` records. The latter records contain a fixed sequence of booleans, short/byte values, two int64 values and a final boolean; some fields are consumed without being retained, so their wire positions must still be preserved.

The `b0/u` parser dispatches subtype codes `0x46`, `0x47`, and `0x48` to different helper classes and conditionally creates another helper when a boolean is true. This proves the scene metadata contains multiple record families/subtypes, but does not identify them as NPCs, doors, portals, monsters, or decorations. See section 41 of `research/server-selection-control-plane.md`.


### Deep-dive update — background instances and independent scene-object passes (section 42)

REA #37 confirms that map scene metadata includes a separate count-prefixed background-instance family. Each instance reads three signed shorts: a local definition key and two tile coordinates. The key resolves through `b0/J.a`; the coordinates are multiplied by 24 and stored as pixel positions in a fresh `h0/a` instance. Its image resource is resolved through `/mapBackGround/{id}.png` in one mode or a local `{mode}bgItem{id}` byte asset in another, with shared caching and blend/type variants.

When a required local background asset is unavailable, the client can send outer -32 (`0xe0`) with one signed short resource ID via `La0/b.F`. The matching response schema is not yet established. Separately, the scene manager iterates `b0/l.G1` once per update calling `b0/u.D()`, and in the draw pass calling `b0/u.v(...)`. This confirms distinct background-instance and active scene-object systems. Exact semantic labels remain open. See section 42 of `research/server-selection-control-plane.md`.


### Deep-dive update — scene-object subtype families, updates and resource requests (sections 43–46)

REA #37's decoded Smali confirms that scene-record subtypes `0x46`, `0x47`, and `0x48` instantiate distinct helper classes `b0/d`, `b0/a`, and `b0/c`. Their resource paths include effect-data/image pairs 101, 108 and 109 respectively (the 0x46 helper also contains a second pair for effect 100). These are separate client implementations, but their in-game labels are still unknown.

The active `b0/l.G1` registry is updated through indexed records: the update helper reads a signed-byte index into G1. Selector 10 carries two signed-short positions and updates movement/target state; selectors 11–20 carry a count of int32 entity IDs plus int64 values and route them to the specialized `b0/x` helper; selector 21 supplies a target point; selector 23 clears its state. Keep this index distinct from entity IDs.

The missing-background path is now bounded: the client sends outer -32 (`0xe0`) with one signed short resource ID through `La0/b.F`. The client also has separate length-prefixed resource-bundle ingestion/persistence paths for `NR_dart`, `NR_arrow`, `NR_effect`, `NR_image`, `NR_part`, and `NR_skill`, but no matching inbound response to the -32 request has yet been proven.

G1 objects have independent per-frame update and render passes and remain separate from world entities (`D1`) and background instances (`h0/a`). Exact subtype semantics, resource-response pairing, and all insertion/removal opcodes remain open. Evidence is REA #37 only; see sections 43–46 in the detailed report.


### Deep-dive update — resource-file transfer and G1 reset boundary (sections 47–48)

REA #37 identifies an inbound generic file-transfer message: outer **-74 (0xB6)**, subtype byte **2**, modified-UTF path, int32 byte length, then exactly that many bytes. The client stores the file under a private name formed as `x{clientType}{basename}`, compares existing content to avoid redundant writes, and updates transfer progress counters. This is a concrete resource-ingestion schema.

The earlier outbound background-resource request remains outer **-32 (0xE0)** with one signed short resource ID. The -74 transfer is a plausible delivery path, but the client code does not prove a one-to-one response relationship or prove how the short ID maps to the returned path. A separate gameplay handler also interprets its own -32-related branch as a signed long for player/session state; connection/dispatcher context must be retained.

Also confirmed: `b0/l.A0()` clears `b0/l.G1` along with other scene registries. G1 indices therefore have scene lifetime only and must not be reused across a world reset as persistent object IDs. See sections 47–48 in the detailed report. Evidence REA #37 only.


### Deep-dive update — effect and dart resource schemas (sections 49–50)

REA #37's Smali reveals that `NR_effect` is a structured table: signed-short group count; per group, a consumed signed short, signed-byte entry count, and entries of (signed short, signed byte, signed byte), stored as `Z/e` records in `b0/l.y1`. Runtime factories select these groups by effect index and instantiate transient effects/animations. The exact semantic names of the three entry fields remain unknown.

`NR_dart` is a separate count-prefixed projectile/dart definition table. Each definition contains four initial signed shorts (one consumed, three stored; one stored value is multiplied by 256), followed by four flat count-prefixed short arrays and two nested count-prefixed short arrays. Definitions are stored in `b0/l.w1` and consumed by the dart runtime path. Preserve the discarded field, signed-short counts, nested array lengths and ×256 scaling. See sections 49–50 of the detailed report. Evidence REA #37 only.


- **NR_skill (section 51):** signed-short definition count; dictionary-sized `u1` lookup; each definition has a key (0x0457 remapped to count-1), a short with default 80 when nonpositive, one discarded byte, then two separately count-prefixed arrays of entries. Each entry is one signed byte plus 12 signed shorts. Client action/entity code resolves these definitions; exact field semantics remain open.
- **NR_part (section 52):** signed-short group count; each group has signed-byte count and an array of records, each signed short + two signed bytes. Stored in `b0/l.x1` and used by appearance/rendering lookups.
- **NR_image (section 53):** signed-short record count; fixed `[count][5]` table, first column unsigned byte and remaining four signed shorts. Consumed by image/rendering code; column semantics remain open. Evidence REA #37 only.


- **Outer -74 resource control (section 54):** resource dispatcher has four distinct subtypes: 0 reads an int32 and compares it with locally saved resource state; 1 reads a signed short and changes resource-channel mode; 2 transfers a named file (UTF path, int32 length, raw bytes); 3 persists an int32 and performs a resource/cache reset/reload sequence. Keep these schemas and side effects separate. Evidence REA #37 only.


- **Outer -28/subcommand 4 (section 55):** reads four signed version bytes plus one extra consumed byte. Each version is compared with a local expected byte; mismatches invoke distinct resource-channel operations, while matches permit cached resource parsing. A later gate loads NR_dart, NR_effect, NR_arrow and NR_skill only when all four versions match. Evidence REA #37 only.
- **NR_arrow (section 56):** signed-short count; each record consumes one short and stores three signed shorts in a wrapper table. Entity runtime code indexes the table and constructs a projectile/arrow visual helper using the selected definition and offsets from a skill/action entry. Exact field meanings remain unknown.


- **Outer -28/subcommands 6 and 7 (section 57):** subcommand 6 validates and stores the complete NRmap payload, with version byte and nested string/record tables; subcommand 7 validates and stores NRskill, with version byte, group placeholders, nested Z/N records and subordinate Z/K entries. Both persist the full payload after parser validation and call the resource reload gate. Evidence REA #37 only.


- **Outer -28/subcommand 8 (section 58):** invokes the item/resource parser with persistence enabled. Payload starts with version byte + mode byte; modes 0, 1, 100 and 101 have separate layouts and cache as NRitem0, NRitem1, NRitem100 and NRitem101 (mode 1 also persists NRitemVersion). Mode 1 rebuilds the Z/q dictionary used by selectable-list records. Evidence REA #37 only.


- **Outer -45 / 0xD3 (section 59):** common prefix is signed subtype byte + int32 entity ID + signed short. Subtype 0 and 6 resolve the short through the NR_skill table and invoke entity skill/action methods. Subtypes 20 and 21 carry extended entity action/effect descriptors. Subtypes 1–8 mutate separate entity state fields and timestamps. Subtype 0 also updates indexed G1 scene objects and entity references for skill IDs 0x2A–0x30. This is a client-observed entity skill/action-state family, not yet a proven damage protocol. Evidence REA #37 only.


- **Outbound outer -45 (section 60):** client serializer `a0/b.C0(byte)` writes only one signed-byte selector after outer ID -45. The skill/action method `b0/e.G0()` emits selectors according to the selected definition type (observed selectors 0, 1, 3, 4, 5, 6, 8 and 9). This is directionally different from the richer inbound -45 schema in section 59; keep separate parsers. Evidence REA #37 only.


- **Outer -45 consumer trace (section 61):** subtype 20 creates a timed entity-action state (10-second expiry) and updates internal resource/action counters; subtype 21 dispatches effect composition for common short values 24, 25 and 26 using the received descriptor/array. Neither consumer establishes an authoritative damage field or damage formula. Evidence REA #37 only.


- **Outer -45 subtype-20 lifecycle (section 62):** subtype 20 initializes an entity-local timed action with a game-clock deadline (+10,000 ms), three separate byte-array frame sequences, and counters. The entity update loop checks expiry and invokes a three-mode frame/update routine: one sequence clamps at its end, one loops and may dispatch subtype 21, and one clamps then clears the active state. Some modes also adjust entity position/state and consult map-cell flags. This is client-side action/animation behavior; it does not prove a damage value or formula. Evidence REA #37 only.


- **Outer -45 subtype-21 phase timer (section 63):** subtype 21 sets the entity's action mode, common short, descriptor, frame counter, and a client deadline computed as current milliseconds plus its signed-short delay parameter. Mode 1 composes effects for common short values 0x18–0x1A and loops through the separate `w4` frame sequence until the deadline. The update then switches to mode 2, which uses `x4` as an exit sequence and clears the active-action flag. This links subtype 20's frame arrays with subtype 21's timed phase transition, but does not establish a damage protocol or server-side timing rule. Evidence REA #37 only.


- **Outer -65 subtype-20 frame lookup (section 64):** the client constructs its three frame arrays locally from byte `t4` and boolean `r4`; they are not transmitted as arrays. Four `t4` values (1, 2, 4, 3) have explicit branches, each with distinct initial/loop/exit sequences. The updater writes the selected byte to `g0`, which is passed into the entity render path. Common-short values 24, 25 and 26 also dispatch paired effect-helper IDs (18/21, 19/22, 20/23). Unknown `t4` values have no explicit fallback in this consumer. Evidence REA #37 only.


- **Outer -86 / 0xAA trade-request flow (section 65):** outbound subcommand 0 + int32 player ID is invoked by the nearby-player “Bertukar” (trade) option. Inbound subcommand 0 + int32 ID opens a prompt whose text asks whether to accept a trade; “Ya” sends subcommand 1 + int32 ID. The inspected “Tidak” callback only closes the prompt and sends no explicit outer -86 rejection. Inbound subcommand 1 reads an entity ID and an optional tail of three signed shorts plus one signed byte, then updates entity/trade-related state. The full offer/lock/confirmation transaction is still open; do not treat acceptance as completed trade. Evidence REA #37 only.


- **Outer -86 trade-panel operations (section 66):** after subcommand 1, the client opens screen state 13 and requests peer-specific data through outer -79. The trade panel sends subcommand 2 + slot byte + int32 quantity to add/select an offered item; subcommand 4 + slot byte to remove one; subcommand 3 with no payload to cancel/exit before the final action; and subcommand 7 with no payload for a final/ready UI action. Inbound subcommand 6 rebuilds one or two item panes from count-prefixed definition/quantity/part records; inbound 2 removes a slot record; inbound 7 triggers a UI close/refresh path. Exact server-side lock/confirmation/completion semantics remain open. Evidence REA #37 only.


- **Outer -79 peer metadata (section 67):** after trade-panel entry, the client requests outer -79 with an int32 peer entity ID. The inbound handler consumes an int32, then—only if the trade UI's peer reference exists—reads an int64 into peer field `m` and modified UTF into `W0`. The trade UI displays the peer name and the long beside the localization label “Power”. The value's calculation and server-side meaning are unknown; it is not identified as currency, health or damage. Evidence REA #37 only.


- **Outer -45 / 0xD3 action-control message (section 68):** outbound serializer writes exactly one signed byte and no other payload. The entity action controller maps selected descriptor byte `Z/N.a` values to commands: 6→0; 8→1/3 toggle; 10/11→4; 12→4; 13→6; 14→7; 19→9; 21→10. These are observed client call-site mappings, not decoded server semantics. The same command 4 is also used by a separate local action-state routine. No dedicated receive branch was identified in the two inspected dispatchers; this is bounded negative evidence only. Evidence REA #37 only.


- **Outer -28 / 0xE4 subcommand 7 skill/action catalogue (section 69):** the client parses a version byte, a consumed string block, a counted group list, per-group `Z/N` descriptors and nested `Z/K` entries. Descriptor fields include byte/string/short values plus locale-resolved text and a nested count; each nested entry includes short, byte, int64, int32, additional shorts, and UTF fields, with two extra numeric values consumed but not retained. The parser caches the raw payload as `NRskill`, stores the version in `NRskillVersion`, and rebuilds the action UI. `Z/N.a` is the descriptor byte later inspected by the action controller; it is distinct from the one-byte command sent by outer -45. Exact gameplay meanings of nested fields remain unresolved. Evidence REA #37 only.


- **HP/KI action accounting (section 70):** entity fields `L/M` are current/max HP and `K/N` current/max KI (explicit UI labels HP and KI). Selected action options use `Z/K.e` as a client millisecond cooldown gate against last-use timestamp `Z/K.f`; `Z/K.i` is applied to KI according to parent mode `Z/N.d`: mode 2 sets KI to 1, nonzero other than 2 subtracts a fixed amount, and mode 0 subtracts `Z/K.i × maxKI / 100`. The client clamps negative KI to zero. A separate update path adds positive `I/J` to HP/KI and caps them at maxima; another path uses `Z/K.k` percent to restore HP/KI and displays the amounts. This reconstructs client resource handling, not server-authoritative damage or validation. Evidence REA #37 only.


- **Skill-option field consumers (section 71):** traced `Z/K` fields to their actual consumers. The short `b` is a lookup key; `c` is an option selector/index; `d` is shown as a progression/potential requirement; `e/f` are client cooldown duration/timestamp; `g/h` feed UI layout; `i` is KI cost; `k) is used as a recovery percentage; `l` is display text; `m` remains an additional local selector/state. Parent `Z/N` descriptor fields are also separated from outbound command bytes. Evidence REA #37 only.
- **Named combat attributes (section 71):** client labels confirm Attack=`O`, Armor=`P`, Crit=`E`, Crit Dame=`F`, Re.Dame=`D`, and Vitality=`t3`. The client receives these values in inbound player/entity update paths; their units and formulas are not established. Evidence REA #37 only.
- **Action/effect vs HP update separation (section 71):** outer -28/subcommand 7 loads the skill catalogue; outbound outer -45 sends a one-byte action command; inbound outer -45 drives action/effect state and animation; separate inbound player/entity updates synchronize HP and display HP deltas. No direct mapping from a specific skill option ID/command byte to an HP delta was found. Evidence REA #37 only.
- **Damage/defense/critical formula status (section 71):** no verified client arithmetic computes HP loss from Attack, Armor, Crit, Crit Dame, or Re.Dame in the inspected paths. Units, randomization, critical roll, rounding, buffs and mitigation order remain open. Do not invent a formula; preserve server-supplied stats and HP updates. Evidence REA #37 only.


- **Outer -30 HP/KI synchronization (section 72):** subcommand 5 carries one int64 absolute current HP for the local player; subcommand 6 carries one int64 absolute current KI. The client compares each with the previous value and constructs a signed floating popup labelled HP/KI; the packet does not carry a damage amount. Entity-addressed subcommands 9–15 update current/max HP and related fields. Evidence REA #37 only.
- **Outer -42 (0xD6) local-player snapshot (section 72):** fixed sequence of three int32 values; max HP/max KI/current HP/current KI as four int64; three bytes; Attack and Armor as int64; Crit as signed byte; one int64; one short; one int32; one byte; Re.Dame as signed byte; Crit Dame as signed short. The handler writes directly to the local-player singleton and refreshes UI. Unknown fields remain unnamed. Evidence REA #37 only.
- **Damage boundary clarified (section 72):** client derives HP/KI display deltas by comparing absolute resource values; negative HP delta is not proof of attack damage. Server-side damage/mitigation/critical formula remains unresolved. Evidence REA #37 only.


- **Outer -45 action request/response separation (section 73):** outbound a0/b.C0(byte) sends outer -45 with exactly one signed byte. Inbound outer -45 is a different schema: subcommand plus entity ID and action-catalogue index for subcommands 0–8, with extended subcommands 20/21. Do not reuse the outbound serializer as the inbound parser.
- **Inbound action-to-entity linkage (section 73):** outer -45 inbound carries int32 entity ID and signed-short index into loaded b0/l.u1 (Z/M action descriptors). Subcommand 0 can resolve the descriptor and invoke the entity action path; auxiliary arrays update scene-object/entity action flags and timestamps. The index is catalogue-relative, not proven globally stable.
- **Action/effect/resource separation (section 73):** inbound outer -45 subcommands 0–8 update action state/selection/timers; subcommand 20 invokes timed action/animation state and can apply local KI accounting; subcommand 21 stores timed effect descriptors and invokes visual helpers. These are separate from outer -30 HP/KI absolute updates and outer -42 player snapshots. Existing outer -128 remains the entity-scoped effect-record family.
- **Correlation limitation (section 73):** no one-to-one outbound skill-result correlation key was found. Outbound outer -45 carries only one byte, with no entity ID or nested Z/K.b option key. Inbound events have entity ID + catalogue index, but no demonstrated request nonce linking them to a particular tap. Damage formula remains unknown. Evidence REA #37 only.


- **Outer -95 (0xA1) subcommand 2 impact path (section 74):** reads source entity int32, target entity int32, int64 A, and a second int64 B. It resolves the source entity's active F0 effect object and target entity. On the ready path it calls target.z(A,0,false,true); b0/e.z subtracts A from current HP and clamps at zero. If the effect is not ready, it stores A and defers application until the effect animation completes. B is consumed but not used by this branch.
- **Deferred impact timing (section 74):** b0/u.z(target) binds the target to an effect object; b0/u.F() applies stored E/F values through target.z(...) when the animation reaches its terminal state. This is client-side presentation timing, not proof that the server delays damage calculation.
- **Outer -10/-11 resource paths (section 74):** both index active b0/u objects through b0/l.G1. Outer -11 can apply two int64 values as HP/KI decrements through z(first,second,false,true), immediately or after animation. Outer -10 combines a target entity ID, first int64, and optional second int64 assigned to current KI; its delayed E-field handling differs from the immediate branch and remains unresolved.
- **Impact correlation (section 74):** outer -95 subcommand 2 links source ID + target ID to the source entity's active F0 object. This is a per-entity temporal effect association, not a unique attack nonce or nested skill-option ID. Attack/Armor/Crit/Re.Dame fields are not used by z(JJZZ); damage formula remains unknown. Evidence REA #37 only.


- **Outer -9 (0xF7) effect-progress/state update (section 75):** reads an unsigned index into active `b0/u` objects, a signed int64 assigned to `h`, then recomputes `h*100/i` for a percentage display. It reads a second int64, boolean and signed byte; the boolean/byte tail is skipped when the second int64 equals 1. The second value drives additional state/feedback branches and is not an HP/damage amount. `b0/u.B()` may change effect-object state and position. Exact gameplay meaning of the progress metric remains unknown. Evidence REA #37 only.
- **Separate effect packet roles (sections 74–75):** outer -95 creates/links per-entity effect objects and carries source/target impact; -10/-11 stage or apply resource values through the effect registry; -9 updates progress/state and feedback. Keep their wire schemas and parser branches separate. No client-side damage formula is established.


- **Outer -13 (0xF3) effect-object reset (section 76):** reads a checked unsigned index into `b0/l.G1`, two signed bytes, conditionally randomizes `X), restores `j/k) from `r/s), sets `n=5), clears `l0), reads one int64 into both `h/i), recalculates progress through `E()), and enqueues an `m/o` visual/UI record. Exact field semantics remain unknown. Evidence REA #37 only.
- **Outer -8 (0xF8) entity update (section 76):** reads int32 entity ID, signed byte into `A0), and two signed shorts into `h3/i3) via `j1). Unknown entity causes early return before the remaining fields are consumed. These are state/field updates, not HP/KI or damage calculations. Evidence REA #37 only.


- **Outer -12 (0xF4) effect termination and transient world records (section 77):** reads an unsigned index into `b0/l.G1`; if the selected object's `n) is nonzero, calls `b0/u.C()`, reads an int64 + boolean for numeric feedback, then a signed-byte count of records. Each record contains four signed shorts and an int32 and creates a `Z/m` object appended to the separate `b0/l.E1` collection. E1 objects have independent update/draw loops and animated geometric rendering. A local proximity branch may clear the player's `I0` reference; its meaning is unresolved. The int64 is not proven to be damage. Evidence REA #37 only.
- **Effect registries remain distinct (sections 74–77):** `G1` stores `b0/u` effect/action objects; `E1` stores transient `Z/m` world-render records. Do not merge their indices, lifecycles, or packet roles.


- **Outer -7 (0xF9) movement update (section 78):** reads signed int32 entity ID, scans active registry `D1`, then reads two signed shorts and calls `b0/e.Z(x,y,0)` for a match. The shared method queues a `Z/y` waypoint when absolute deltas are within 100 horizontal / 300 vertical; otherwise it snaps coordinates, clears the waypoint queue, and resets movement state. Outer -3 also calls the same method but remains a separate wire ID/lookup path. Evidence REA #37 only.


- **Outer -6 (0xFA) entity removal (section 79):** reads one signed int32 entity ID and scans active registry D1. For the match, if R0 is false and f is false, it creates an m/o visual record using selector 7 at the entity's current coordinates. Independently, it removes the entity from D1 whenever f is false; f=true retains it. R0 gates only the visual record, while f gates removal. Exact flag meanings remain unknown. Evidence REA #37 only.
- **Distinct removal paths (section 79):** outer -6 is separate from previously documented outer -4; preserve both packet IDs and their individual conditions until their connection/context relationship is established.


- **Flags de entidad R0/f y outer -65 (sección 80):** `R0` se lee como booleano en el cuerpo compartido del registro outer -5; `f` se activa a true en el handler outer -65 (0xBF) para entidades encontradas por ID en D1 y subtipos 0, 1 o 3. En el handler outer -6, R0 solo controla la creación del efecto selector 7, mientras que f controla la retención (f=true evita retirar la entidad y también evita ese efecto). No se localizaron otras escrituras de esos campos en REA #37. Sus significados de gameplay siguen desconocidos.
- **Animación m/o (sección 80):** m/o es un registro visual con secuencia de frames Z/e, índice de frame y contador de repeticiones; avanza, reinicia si quedan repeticiones y se elimina de la colección cuando el contador llega a cero. La factory usada por outer -6 crea una instancia posicional con selector local 7 y una repetición. Otras factories permiten anclar el efecto a entidades u objetos de escena.
- **Relación de mensajes (sección 80):** -5 registra, -7 mueve, -6 elimina o retiene y -4 sigue siendo una ruta distinta. Una secuencia -5 → -7 → -65 → -6 es posible según el estado del cliente, pero no se ha observado como secuencia real de servidor ni se ha probado la semántica de -4 frente a -6.


- **Outer -65 ampliado (sección 81):** lee int32 entity ID + signed byte subtype. Para la entidad local aplica estado global/transición y crea Z/V en subtipos 0/1/3; subtype 2 llama a entity.I(). Para entidades remotas, subtipos 0/1/3 marcan f=true y crean Z/V ligado al ID; subtype 2 llama a entity.I(). Otros subtipos no activan esas ramas. entity.I() establece U1=true y crea un m/e visual. No reducir -65 a un simple paquete de retención.
- **R0 ampliado (sección 81):** además de controlar el efecto en -6, excluye entidades de pruebas rectangulares de proximidad/interacción cuando w!=15, y selecciona ramas especiales de orientación/render en c0/g0. No significa simplemente invisibilidad; semántica de juego aún desconocida.
- **NR_effect (sección 81):** tabla local con short de cantidad de entradas; cada entrada consume un short no retenido y un byte de cantidad de frames; cada frame tiene short de clave de recurso y dos signed bytes de offset X/Y. m/o recorre los frames, repite según contador y se elimina al agotarse. El selector 7 es índice local one-based en la tabla, no ID de red.


- **CORRECCIÓN outer -4 (sección 82):** se corrige la clasificación anterior: outer -4 (0xFC) NO retira entidades. Lee entity ID; si existe, selecciona una definición Z/M según el bit 0x02 de la celda, lee una lista de referencias a objetos b0/u y hasta diez IDs de entidades relacionadas; actualiza campos L0/E0/I0/M0/x y llama G0(definition,mode). Es una actualización relacional/visual de una entidad existente, significado final aún no identificado. Outer -6 (0xFA) sigue siendo la retirada condicional. No fusionar ambos mensajes.


- **Flag f, usos adicionales (sección 83):** además de retener la entidad en outer -6, f=true hace que `b0/e.Q()` devuelva false antes de comprobar regiones rectangulares Z/X del mapa y hace que `Z/v.f(renderer)` retorne inmediatamente cuando el singleton local tiene f=true. Esto apunta a un estado especial/exclusión de ciertas comprobaciones y acciones, pero no identifica su etiqueta funcional. No se encontró reset a false en el Smali recuperado.


- **Outer -65, detalle de ramas (sección 84):** para ID local establece estado global/limpia estado visual y procesa subtipos; subtipos 0/1/3 crean Z/V y 2 llama a entity.I(). Para IDs remotos, subtipos 0/1/3 establecen f=true y crean Z/V; subtipo 2 llama a I(). I() establece U1 y crea m/e en (p,q+25), no cambia f/R0.
- **Q() (sección 84):** consulta primero condición de mapa/posición; si no toma salida temprana, e=true o f=true producen false sin recorrer regiones Z/X. Con ambas banderas false, compara la posición con regiones, sujeto al modo de mapa. Preservar orden y excepción temprana.
- **Corrección Z/v.f (sección 84):** no se encontró ningún caller de Z/v.f en los 580 Smali recuperados; se retira la afirmación anterior de que g0/e la invoca. Su guarda f/e existe, pero el punto de entrada real no está localizado. No tratarla como comportamiento activo confirmado.
- **G0(Z/M,mode) (sección 84):** rutina de actualización de definición/relaciones, condicionada por O3, f0, tipo Z/N y estado de E0/I0; puede reajustar relaciones vía L0(). Semántica funcional exacta sigue pendiente.


- **G0(Z/M,mode) profundizado (sección 85):** aplica guardas por O3/f0 y relaciones E0/I0; actualiza un temporizador con System.currentTimeMillis y Z/K.e/f/i, ajusta K y U0 y puede reiniciar relaciones con L0(). Según Z/N.a ejecuta ramas específicas y llama al helper C0(byte) con valores 0,1,2,3,4,6,7 o 10, además de cambios en h0/c, contadores y flags locales. C0(byte) no se identifica como packet ID; su serialización exacta sigue pendiente.
- **Remapeos G0 (sección 85):** definiciones ID 0x80–0x86 y 0x6B–0x71 se sustituyen usando la tabla local b0/l.u1 y generan efectos m/o selector 60 o m/e tipo 23, respectivamente. Luego v0(definition,mode) guarda/aplica la definición. Los códigos permanecen opacos; no asignarles nombres de gameplay.


- **Ciclo b0/u (sección 86):** D() actualiza el objeto, llama e() y puede crear efectos m/o o m/e en intervalos de frame según flags. E() calcula porcentaje h*100/i y selecciona recurso UI por umbrales 30/60/100; no es HP/energía. v(renderer) dibuja variantes y overlays condicionados por estado/mapa. z(entity) guarda referencia a b0/e, reinicia estados y calcula dirección/relación espacial. Confirma objetos de escena activos vinculables a entidades, sin etiquetarlos como NPC/puerta/montura.
- **Relación -4/G0/G1 (sección 86):** -4 carga referencias a b0/u en L0 y puede seleccionar E0; G0 consulta E0/I0; b0/l.G1 actualiza con D() y dibuja con v(). Son objetos activos del ciclo de escena, no solo metadatos UI. Subtipos exactos y semántica de campos siguen pendientes.


- **Progreso b0/u profundizado (sección 87):** E() calcula `(h*100L)/i` con división entera truncada, sin clamp 0–100 ni guarda interna para i=0; conserva g0 al llegar a >=100 y selecciona N2/O2/Q2 en los umbrales 30/60. Los recursos son `tm-do.png`, `tm-vang.png`, `tm-xanh.png`; P2=`tm-xam.png` existe pero E() no lo usa.
- **Origen y sincronización h/i (sección 87):** el constructor recibe h e i como dos longs del registro inicial. Outer -84 (0xAC) actualiza i usando índice unsigned-byte + long, sin llamar E() inmediatamente. Outer -85 (0xAB) tiene subcomandos que actualizan h y llaman E(), y otras ramas ponen h=i al mismo valor. Faltan mapear todos los subcomandos/semánticas.
- **C0(byte) resuelto (sección 87):** emite outer -45 (0xD3) + un byte. Los valores 0,1,2,3,4,6,7,10 usados por G0() son subcódigos de acción, no packet IDs separados; su significado servidor sigue desconocido.


- **Corrección de progreso (sección 88):** las escrituras h no pertenecen a outer -85. El mapa confirmado es -95 (0xA1), subcmd 0/5 en operaciones de asociación; -9 (0xF7), actualiza h y procesa un long auxiliar; -13 (0xF3), asigna h=i y genera efecto; -84 (0xAC), actualiza i por índice. La sección 88 prevalece sobre la atribución errónea de -85 en §87.4. No interpretar el long auxiliar de -9 como i.


- **Subclases de escena con progreso compartido (sección 89):** los registros de escena con subtipo 0x46/0x47/0x48 crean `b0/d`, `b0/a` y `b0/c`, respectivamente; el parser puede crear además `b0/x` por una bandera adicional. Todas heredan `b0/u.h/i`, asignan los dos longs del constructor a h e i y llaman a `E()`. Tres clases cargan `myTexture2dmobHP.png`, pero eso no demuestra que h/i sea HP; b0/d comparte la fórmula sin cargar ese recurso en su inicializador inspeccionado. Evidencia REA #37 solamente.


- **Barra gráfica derivada de h/i (sección 90):** `b0/u.E()` calcula f0 y las subclases `b0/a`, `b0/c`, `b0/d`, `b0/x` convierten f0 en ancho de relleno `anchoTextura*f0/100`. El relleno usa N2/O2/Q2 por umbrales 30/60 y el fondo usa P2. `b0/x` añade una cola visual mediante g0/F0 al disminuir el valor. E() no limita f0 a 0–100 y el renderer puede segmentar anchos mayores que una textura. Esto confirma progreso visual cuantificado, no su etiqueta funcional (HP/XP/construcción/etc.). REA #37 solamente.


- **Procedencia completa de h/i (sección 91):** el barrido de escrituras en 580 Smali confirma constructores, -84→i, -95/0→crea con h=i, -95/5→h, -9→h, -13→h=i, y resets locales C()→h=0 y b0/u.D()→h=Z/x.d. Algunas escrituras no llaman E() inmediatamente; no asumir refresco instantáneo ni que i sea inmutable. REA #37 solamente.


- **Corrección prioritaria del modelo h/i (sección 92):** la ecuación usa división signed int64 truncada hacia cero, multiplica por 100 antes de dividir y convierte a int32; no es float ni redondeo. E() selecciona N2/O2/Q2 con umbrales 30/60, solo actualiza g0 cuando f0>=100 y no aplica clamp general. Matriz de escritura refinada: -84→i; -95/0 crea con h=i; -95/3 y -95/5 escriben h y llaman E(); -95/1 vincula objetos; -95/2 afecta E/asociación; -9 escribe h (el segundo long es auxiliar, no i); -13 iguala h=i. La sección 92 prevalece sobre resúmenes previos incompletos. REA #37 solamente.


- **h se presenta como magnitud temporal (sección 93):** la interfaz `b0/l.j0` muestra `Z/x.e` junto a `LM/a.r(h)`; el formateador divide por 1000 y representa segundos.milisegundos. `Z/x.d` inicializa h en una rama de reinicio de `b0/u.D()`. Esto sugiere un proceso temporizado cuya barra se calcula con h/i, pero no determina si h es restante/transcurrido ni qué representa i. No etiquetar aún como construcción/cooldown/HP. REA #37 solamente.


- **Procedencia del objeto temporizado (sección 94):** el arreglo `b0/u.r0:[Z/x]` se parsea desde outer -28/subcmd 6 por `a0/a.b` y se almacena como `NRmap`/`NRmapVersion`. Outer -28/subcmd 7 y `a0/a.c` son la ruta distinta `NRskill` (arreglo `LE/h`). Por tanto, h/i pertenece a instancias basadas en definiciones del catálogo NRmap, no se debe atribuir a NRskill. La mecánica exacta sigue abierta.


- **Ciclo de vida del objeto temporizado (sección 95):** outer -95/6 llama `b0/u.C()` (h=0 y reset de estado, sin recalcular E()); -95/7 elimina la instancia de `G1` y limpia `F0`. En outer -9, el primer long actualiza h y recalcula; el segundo long, si >1, puede invocar `B()`, que con h>0 y estados permitidos cambia n/v y puede ajustar posición. El segundo long no es i. REA #37 solamente.

- **Selección contextual de objetos de escena (sección 96):** b0/e.A() arma candidatos dentro de un rectángulo de mundo y examina por separado D1 (entidades), E1 (Z/m), G1 (objetos b0/u) y H1 (Z/z). Los objetos temporizados de G1 tienen una ruta especial de elegibilidad b0/l.T; el filtro considera estado local, bandera J, objeto actualmente asociado F0 y entidad propietaria w. b0/e.B(Object) guarda el objeto elegido en E0, pero estos métodos no construyen un paquete de red. Próximo paso: rastrear los consumidores de E0 y sus callbacks para identificar las acciones de interacción. REA #37 solamente.

- **Selección de objeto y movimiento (sección 97):** el ciclo b0/l.g() puede copiar j/k del objeto G1 seleccionado a las coordenadas objetivo p/q del jugador local y llamar a La0/b.i(). Este método construye outer -7 (0xF9), un paquete incremental: byte de condición de celda, short p y short q solo si q cambió, sujeto a varias banderas/condiciones de envío. No transporta aquí el ID del objeto ni demuestra una orden de interacción con su proceso temporizado. REA #37 solamente.


- **Transiciones locales adicionales de b0/u (sección 98):** `B()` no depende exclusivamente de outer -9: también se invoca desde rutas locales de actualización/animación y desde `b0/e.X0()`. `D()` tiene un reinicio autónomo separado de `C()`: al terminar su contador local, puede retirar entradas de `G1` bajo `J), restaurar `h=Z/x.d), poner `n=v=0) y no recalcular inmediatamente `f0`. Los enlaces `h(child)` y `z(owner)` establecen `n=3), `Y=true) y asociaciones entre instancias; no se hallaron llamadas directas en el árbol Smali recuperado. REA #37 solamente.


- **Selección contextual E0/I0 y paquetes de salida (sección 99):** al completar una secuencia de opciones, `b0/e.e1()` puede llamar a `u0()`. En modo `f0), la construcción local es excluyente: `I0` tiene prioridad; si no existe, se agrega `E0`. Solo objeto: outer 0x36 con `w) como byte o, si `J), byte -1 + int32 `w). Solo entidad: outer -60 con ID int32. La rama combinada -4/0x43 está codificada, pero no se demostró alcanzable por la construcción excluyente. Estos payloads no llevan h/i ni coordenadas; no confundirlos con movimiento -7 ni con el parser inbound de eliminación outer -4. Semántica servidor pendiente. REA #37 solamente.


- **Índice de serializers outbound a0/b (sección 100):** inventariados 51 métodos que construyen/devuelven `LY/a`, con outer IDs y tipos de escritura detectados. Es un mapa de navegación, no un catálogo semántico completo; hay ramas condicionales, payloads crudos, IDs reutilizados con formas distintas (notablemente outer -30) y mensajes construidos fuera de `a0/b). Cada serializer requiere rastreo de callsites, guardas y respuesta antes de asignar significado. REA #37 solamente.


- **Ampliación del índice outbound (sección 100.3):** además de los métodos que instancian `LY/a` directamente, se identificaron siete emisores que usan las fábricas `a0/b.Z()`/`a0/b.a0()`: H0→8 vacío, I0→6 vacío, J0→7 vacío, V→0 con tres UTF + byte, k0→10 con byte, o→13 vacío y y0→2 con configuración/dispositivo. Recuento de esta pasada: 56 métodos emisores en a0/b; no incluye mensajes construidos fuera de esa clase. REA #37 solamente.


- **Verificación cruzada completa REA #37/#38 (sección 101):** se recuperó el proyecto decodificado íntegro de #38 y se compararon 3814 archivos extraídos contra #37: 580 Smali y 3814 archivos totales, todos idénticos por contenido/hash y ruta; cero archivos exclusivos o modificados. Los SHA-256 de los APK originales sí difieren, por lo que la equivalencia demostrada aplica a los proyectos decodificados (código, manifiesto, recursos y assets), no a los contenedores APK ni al servidor. Las conclusiones estáticas anteriores basadas en esos archivos pueden considerarse contrastadas con ambas ejecuciones.


- **Índice global de emisores fuera de a0/b (sección 102):** se identificaron constructores outbound adicionales en Z/c, Z/u, a/b, b0/B, b0/K, b0/j, b0/l, b0/e, b0/y, a0/a, f0/a y m/l, con sus outer IDs y escrituras observadas. Es inventario de navegación, no semántica cerrada; los métodos con múltiples ramas o escrituras delegadas requieren análisis individual. Aplicable a #37/#38 por equivalencia decodificada verificada.


- **Esquema Z/x refinado (sección 103):** NRmap define cada Z/x en orden `c(byte), e(UTF), d(long), a(byte), b(byte), g(byte)`; `f) se carga de forma diferida. `d) restaura `h) en el reset local; `e) se muestra junto al tiempo; `a/b/c/g) alimentan tolerancias y ramas de movimiento/animación; `f) carga `/Mob/{id}/data` e `img.png`. Si falta el recurso raíz, `b0/u.n()` solicita outer 11 (0x0B) + short de índice. No confundir con -32 ni -74. Aplicable a #37/#38.


- **Request/response Mob cerrado (sección 104):** `b0/u.n()` solicita outer 11 (0x0B) + signed short índice Z/x; `a0/a.n()` recibe el mismo outer con short ID, byte mode, datos Mob en una de dos rutas (`Lm/f.e` o `Lm/f.b`), imagen length-prefixed, byte frameMode y tabla de grupos opcional. Actualiza dimensiones `t/u) de instancias G1, referencias F0 de entidades y F0 local con el mismo índice. Mismo outer, payload distinto por dirección. Aplicable a #37/#38.


- **Request/response de fondos cerrado (sección 105):** outer -32 (0xE0) outbound lleva signed short resourceId; inbound outer -32 lleva signed short ID, int32 length y bytes de imagen. El cliente decodifica y cachea en `h0/a.m`, persiste opcionalmente `{mode}bgItem{id}` y notifica el sistema de recursos. Es distinto de Mob outer 11 y del transfer genérico outer -74. Aplicable a #37/#38.


- **Formato interno Mob (sección 106):** el bloque outer 11 contiene una tabla de recortes `Lm/k` (N; signed byte a; b/c/d/e compactos), grupos `LH/b` (short x/y + byte índice de recorte) y una tabla final de shorts. El primer grupo calcula `Lm/f.h/i) como dimensiones del recurso y outer 11 las copia a `b0/u.t/u`. No confundir esos int32/dimensiones con los longs `b0/u.h/i` del progreso. Aplicable a #37/#38.


- **Contenedor Android y arranque (sección 107):** package `com.bluedragonss.boysss`, launcher `MainActivity` en `sensorLandscape), permisos de red/estado telefónico/billing, SurfaceView `f0/a`, UI inmersiva y factor de recursos por resolución. Billing se gestiona por `InapV3` y queda separado de la autenticación del juego. Aplicable a #37/#38.


- **Bootstrap res/info resuelto (sección 108):** `a0/b.y0()` solo comprueba `getResourceAsStream("res\\info")`. Ese recurso no existe en los 3814 archivos decodificados; por tanto toma la rama null y envía el request outer -29/subcomando 2 sin añadir bytes extra. `assets/info.txt` existe pero no se referencia. No incluirlo en el protocolo.


- **Outer 0x18 ampliado (sección 109):** el handler `a0/a.y` procesa subcomandos 0, 2, 3, 4 y 5 además de delegar 0x7F a `a0/a.r`. Se recorrieron 580 Smali: no existe petición outbound outer 0x18/subcmd 0x7F. El único constructor outer 0x18 hallado dentro del handler no escribe 0x7F y no se ha demostrado que sea la solicitud de la lista. El trigger de la actualización dinámica sigue sin identificar; mantenerla como push inbound.


- **Resultado principal de login identificado (sección 110):** outer 1 (0x01) inbound comienza con boolean. False → modified UTF de error y `f0/a.A()`; true → limpia `h0/d.y), vacía preferencia `userAo{serverIndex}), limpia overlays y recalcula formulario. No contiene ID de jugador/mapa ni ejecuta por sí solo -30/-24/-28: es aceptación de autenticación, no entrada al mundo. Aplicable a #37/#38.


- **Inventario de assets (sección 111):** 2842 archivos en assets, 2718 PNG, 26 WAV, 7 MP3 y 3 TTF; familias x1–x4, música, sonidos, fuentes y mapas base. Se relacionan las rutas effectdata, mapBackGround, t, tWater y mymap con loaders ya confirmados. `assets/info.txt` es un RAR v4 distinto de `res\\info`; no se halló referencia literal en Smali. Aplicable a #37/#38.


- **mapTable parseado (sección 112):** formato exacto `short count + count*(short resourceId, short tileX, short tileY)`; tablas 39/40/41 contienen 10/13/8 colocaciones. Los loaders resuelven definiciones h0/a, convierten tile coords a píxeles ×24, guardan en `Z/v.g[mapIndex]` y usan cache/outer -32 si falta el PNG. Separado del grid principal `b0/J.g/h` y de `/mymap/{id}). Aplicable a #37/#38.


- **Mapas base locales decodificados (sección 113):** `mymap/39`, `40`, `41` son cada uno 706 bytes: ancho 32, alto 22 y 704 celdas row-major. Se separan de mapTable39–41 (colocaciones de fondos) y del grid vivo recibido por outer -28/15. Aplicable a #37/#38.


- **Escala de fondos x3/x4 (sección 114):** los 265 mapBackGround PNG comparten nombres; x4 es la variante x3 a aproximadamente 4/3 de resolución (258 pares exactos y 7 con redondeo entero). Son variantes de escala de la misma familia. No extrapolar sin comprobar a otras carpetas. Aplicable a #37/#38.


- **Contrato aritmético h/i (sección 115):** `f0 = int32(trunc0(wrap64(h*100)/i))), signed longs, overflow de 64 bits, división truncada hacia cero, narrow a signed int32 y sin clamp. `i=0) lanza ArithmeticException; `g0) solo se actualiza si f0≥100 y puede quedar obsoleto; textura por umbrales 30/60. Incluye vectores de prueba y casos overflow. Aplicable a #37/#38.


- **Cacheo del progreso (sección 116):** `E()` no corre por frame; se llama en constructores y cinco rutas de `a0/a.n()` tras ciertos cambios de h. Hay ramas que actualizan solo i, y resets `C()`/`D()` que mutan h sin recalcular f0. Por tanto f0/h0 pueden quedar desfasados hasta la siguiente llamada E(); réplica fiel debe separar estado bruto y caché visual. Aplicable a #37/#38.


- **Outer -84 aislado (sección 117):** payload unsigned byte índice en `b0/l.G1) + signed long; asigna ese long a `b0/u.i) sin llamar a `E()). Es una actualización del denominador h/i con caché visual potencialmente obsoleta. No llamarlo duración total sin más evidencia. Aplicable a #37/#38.


- **Matriz de updates h/i (sección 118):** outer -84 cambia solo i sin E; outer -95/4 y /5 cambian h y recalculan; -95/6 llama C sin E; outer -9 cambia h/E y el segundo long actúa como sentinel/B trigger; outer -13 copia long a h e i y recalcula; outer -12 puede resetear C y mostrar `-long` sin E. Mantener payloads y side-effects separados. Aplicable a #37/#38.


- **Renderer de progreso (sección 119):** `b0/u.v()` solo dibuja la barra para la instancia seleccionada `E0), con `n!=1), `h>0) y `h0) cargado. Ancho lógico `W*f0/100). `g0/i0) animan una reducción hacia f0 por frames; no son otro porcentaje de servidor. El HUD puede mostrar además `Z/x.e) y el formato temporal de h, en una ruta separada. Aplicable a #37/#38.


- **Formateador temporal/textual M/a.r (sección 120):** algoritmo literal `iterations=trunc0(value/1000)+1), añade fragmentos `.mmm` y divide repetidamente; genera ceros a la izquierda para valores de varios miles (p. ej. 2000→`02.000`, 5000→`00005.000`). No es el cálculo h/i ni un formato MM:SS convencional. Conservar si se replica exactamente.


- **Estado 18 identificado (sección 121):** la pantalla `b0/y.D==18` dibuja el título localizado `Ganti bendera` (Cambiar bandera). Outer -103/0 llena la lista de opciones `Z/l); callback 0x272e envía -103/1 con índice; respuesta trae entity ID + signed byte y actualiza la bandera de la entidad. No es selección de personajes ni inventario general. La tabla semántica de valores de bandera sigue pendiente.


- **Catálogo visual de banderas (sección 122):** estado 18 resuelve cada `Z/l) contra `Z/r.a` (`Z/q)); usa `q.d` como texto y `q.f` como sprite ID, con `q.e) y otros campos en detalles/condiciones. Outer -103/0 transmite claves/records, no el catálogo completo; -103/1 envía índice de fila, no directamente `q.a) ni `q.f). Aplicable a #37/#38.


- **Sprite de bandera bajo demanda (sección 123):** -103/subcmd 2 outbound pide signed byte `flagValue`; respuesta devuelve ese byte + signed short `spriteIndex`, guarda `Z/B(flagValue,spriteIndex)` y actualiza `z1) de las entidades cuyo `y1) coincide. -103/1 cambia el valor de bandera; -103/2 resuelve su sprite. Aplicable a #37/#38.


- **Outer -127 identificado (sección 124):** alimenta un panel de tiradas/recompensas con slots, coste gold/gem, límite por cantidad de un item/ticket `N), autoacción de siete slots y respuesta con IDs de resultados. Submodo 0 configura prizes/currency/cost/ticket; submodo 1 entrega IDs de resultados. El outbound reutiliza dos bytes con formas distintas: `[k(),total]`, `[j,0]`, `[j,3]`. Probabilidades y algoritmo server-side siguen desconocidos. Aplicable a #37/#38.


- **Cobertura M/a.V (sección 125):** dispatcher gameplay/session contiene 40 outer IDs: 15 ramas directas y 25 en cinco packed-switch. Se registra la lista completa decimal/hex y se enlaza la cobertura funcional de -128, -127 y -103..-100. No confundir con `a0/a.n`; un ID ausente aquí puede pertenecer a otro dispatcher. Aplicable a #37/#38.


- **Cobertura a0/a.n (sección 126):** dispatcher inbound principal contiene 109 outer IDs: 16 comparaciones directas, un sparse-switch y 92 valores en 15 packed-switch. Se registra la cobertura completa por rangos y se enlazan login, Mob, fondos, apariencia, progreso, sesión, mapa y ciclo de entidades. No confundir con el dispatcher M/a.V. Aplicable a #37/#38.


- **Ranking y puntos activos (sección 127):** outer -99 entrega wrappers de jugadores/entidades y abre estado 16; -97 actualiza int32 Active point del jugador local; -96 entrega registros `Z/W) y abre estado 15 con título `Peringkat` (Ranking). Algoritmo de puntuación/orden server-side desconocido.
- **Temporizadores de estado (sección 128):** outer -94 lleva short statusId + int32 elapsed; ajusta `Z/K.f = now-(duration-elapsed)` para el estado coincidente.
- **Validación de assets (sección 129):** outer -93 entrega short count + bytes y llena `h0/a.r), usado para validar `bgItem{id}` mediante `length % 127`.
- **ClientType (sección 130):** outer -92 entrega signed byte, actualiza `La0/b.h` y preferencia `lastZoomlevel`, con chequeo de `ResVersion`.
- **Diálogo server (sección 131):** outer -98 entrega mode byte y, si cero, dos UTF; presenta confirmación Sí/No con callbacks concretos.


- **Outer -45: sincronización de habilidades (sección 132):** inbound lleva subtype signed byte + entityId int32 + skillIndex signed short. Subtipo 0 resuelve `NR_skill`/`Z/M` y aplica `b0/e.G0` con modo condicionado por el bit 0x02 de la celda; también consume dos bloques contados que actualizan instancias `b0/u` para índices 42–48. Subtipos 20 y 21 actualizan estado/estructura de la entidad mediante `h(...)` e `i(...)`. Outbound reutiliza outer -45 con un solo signed byte mediante `a0/b.C0`; en `G0` se observaron códigos 0,1,3,4,6,8,9,10 según tipo/estado. No se conoce aún la semántica exacta de cada código. REA #37/#38.


- **Catálogo NR_skill (sección 133):** signed short entryCount; cada registro usa signed short ID (0x0457 se remapea a entryCount-1), signed short parámetro b (fallback 80 si <=0), un byte descartado y dos arrays independientes c/d. Cada array tiene signed-byte count y registros Z/L formados por signed byte a + doce signed shorts b..m. Outer -45/subtype0 resuelve este catálogo por skillIndex y lo pasa a G0. Semántica individual de los campos pendiente. REA #38, con código idéntico a #37 según comparación integral.


- **NR_skill: consumidores de Z/L (sección 134):** Z/L.a es ID de sprite; b/e/h son referencias a tres secuencias locales de sprites; c/d, f/g e i/j son offsets X/Y de esas tres capas; k selecciona helper adicional en tabla v1 (1–99) o w1 (>=100); l/m son offsets del helper. `f0()` dibuja el sprite base y hasta tres capas; `e1()` avanza las etapas y crea `Z/b` (helper ligado a entidad) o `Z/E` (efecto móvil dirigido, con ajuste angular y velocidad de punto fijo). Es comportamiento de presentación/movimiento cliente-side; no demuestra cálculo de daño ni efecto servidor. REA #38/#37.


- **Outer -45 outbound (sección 135):** `C0(byte)` emite outer -45 + un byte. Auditoría de 19 callsites en `b0/e`: G0 (10), O0 (2), P0/Q0/U0/V0 (4), h1 (3). Códigos observados 0,1,2,3,4,6,7,8,9,10. Corrección de sección 132: tipo Z/N.a=14 emite 7 y llama h1(true); tipo 12 emite 8; tipo 21 emite 10 y tipo 19 emite 9. Otros métodos envían 2,3,4 en condiciones de estado/temporizador. Semántica servidor pendiente. REA #38/#37.


- **NR_skill por red y caché (sección 136):** outer -28/subcmd 7 entrega un catálogo versionado almacenado como `NRskill` (sin guion bajo). El cliente parsea un byte de versión, datos auxiliares, grupos `LG/y`, definiciones `Z/N` y acciones `Z/K`; persiste el payload íntegro como `NRskill` y el byte como `NRskillVersion`, después recarga tablas. `Z/N/Z/K` es una capa separada de `Z/M/Z/L` cargada por `b0/l.z0()`; no mezclar ambos catálogos. Request inicial y significado de campos pendientes. REA #38/#37.


- **Skillbar (sección 137):** dos arreglos locales independientes de 10 slots (`V2` y `W2`) se serializan por outer -113 como diez signed bytes con el código `Z/N.a` o -1 para vacío. Callbacks 0x2b71/0x2b70 modifican una u otra lista y emiten el paquete. La respuesta -113 devuelve diez bytes; el cliente reconstruye ambas listas y selecciona la habilidad activa desde el primer byte. Semántica exacta de las dos listas/modos pendiente. REA #38/#37.


- **Outer -30/subcmd 62: actualizaciones de habilidad (sección 138):** payload signed short `Z/K.b` + signed byte subtype. Tipo 0 lee short y actualiza `K.m`, que el panel representa como progreso 0–1000. Tipo 1 lee byte grupo y consulta/prepara 20 entradas de caché local `Skills_{N.a}_{grupo}_{0..19}`. Tipo 2 resuelve `Z/K` desde `Z/O.a` y reemplaza referencias por tipo en `m0`, `n0`, `W2`, `V2` y habilidad activa, mostrando nombre/nivel. No demuestra qué evento de usuario causó la actualización. REA #38/#37.


- **Outer -30/subcmd 61/63 (sección 139):** subcmd 61 recibe UTF kind + int32 length + bytes; KSkill→V2, OSkill→W2, CSkill→selección activa. Subcmd 63 recibe count byte y registros UTF label + UTF secondaryText + short actionValue, y crea un menú contextual para la entidad objetivo con callback 0x2B6B (consumidor aún no localizado). Diferente de -113 y -30/62. REA #38/#37.


- **Outer -30 subcomandos 1–23 y 4–15 (sección 140):** subcmd1 cambia grupo de habilidades y limpia colecciones; 2 restaura HP/KI a máximos y ordena habilidades; 19 compacta inventario; 21 suma delta a `h0` (gold); 23 añade una habilidad `Z/K` por ID corto. Subcmd4 snapshot `h0` (gold), `i0`, `L`, `K`, `j0` (la tienda usa `i0+j0` como gem); 5 actualiza HP actual; 6 actualiza KI actual. Subcmd7 refresca cuerpo de entidad existente; 8 actualiza byte C; 9–13 actualizan campos HP/otros shorts; 14 actualiza HP y dispara efectos según byte; 15 actualiza HP/posición/estado y efecto 109. Subcmd35 actualiza marcador de interacción/selección. HP `L/M`, KI `K/N` confirmados por HUD; otros campos siguen sin semántica. REA #38/#37.


- **Potential points (sección 141):** `b0/e.R` es el saldo llamado literalmente “potential points” por la UI. Outer -30/subcmd1 recibe grupo byte + int64 R. El menú ofrece invertir 3/10/100 puntos para aumentar HP o KI; outbound outer -30/subcmd16 lleva signed byte selector HP/KI + signed short cantidad. `R` no es `h0`. Respuesta inbound específica aún no emparejada. REA #38/#37.


- **Outer -42 (sección 142):** snapshot de estado local con int32 k3/l3/j3; int64 M/N/L/K; bytes C/o3/p3/q3; int64 O/P; byte E; int64 R; short u3; int32 m3; bytes n3/D; short F. HP L/M, KI K/N y potential R confirmados; k3/l3/j3/o3 alimentan el menú de inversión. Llama a b0/H.a() para refrescar UI. REA #38/#37.


- **Corrección ciclo de entidades (sección 143):** IDs verificados por packed-switch: -5 crear, -6 retirar, -7 mover. Outer -3 en el dispatcher secundario lee signed byte kind + int32 delta; kind 0 suma a `m` (Power), kind 1 suma a `R` (potential points), kind 2 suma a ambos. No es movimiento. REA #38/#37.


- **Outer -107/subcmd 2 (sección 144):** sparse-switch secundario de `a0/a.n`. Subcmd0/1 alternan `M1`; subcmd2 actualiza short e2, refresca partes, lee una lista de `Z/l` con definición `Z/q`, cantidad int32 y partes `Z/o`; luego L/M HP, K/N KI, O, X, W0, m, R potential, o, U0, t3, P; y un array `w0` de `Z/K` por short ID o placeholder UTF. Es snapshot de perfil/equipo/acciones y UI, distinto de outer -107 vacío outbound. REA #38/#37.


- **Outer -112 (sección 145):** subcmd0 lee signed-byte índice en `G1` y llama `b0/u.j()` (restaura animación normal); subcmd1 lee índice + signed short spriteId y llama `A(spriteId)` (activa sprite estático alternativo). El renderer conmuta entre la animación definida por `Z/x` y el sprite estático. Es estado visual de objetos `b0/u`, no movimiento. REA #38/#37.


- **Outer 56 / 0x38 (sección 146):** entityId int32 + newHP int64 + reportedAmount int64 + boolean opcional + effectId byte opcional. Actualiza `L` de jugador local o entidad remota; si amount != -1 llama `y()`, si effectId != -1 crea `m/e`, y puede mostrar texto flotante según `B0`/boolean. El cliente recibe el resultado; no calcula daño ni fórmula. REA #38/#37.


- **Outer 84 / 0x54 (sección 147):** entityId int32 + X/Y signed shorts; resuelve jugador local o entidad remota, copia HP/KI máximos a actuales, actualiza coordenadas y llama `Y()`, que reinicia estado/flags y dispara efecto local 109. Recuperación completa y reposicionamiento; etiqueta respawn aún no demostrada. REA #38/#37.


- **Outer -95 / 0xA1 (sección 148):** subcmd0 crea `b0/u` ligado a entidad; 1 enlaza dos objetos; 2/3 asocian objetivo y magnitudes/feedback; 4/6 cierran `F0`; 5 ejecuta definición `NR_skill` sobre objeto y recalcula progreso; 7 retira objetos por propietario. El ciclo `b0/u.D()` puede aplicar E/F a HP/KI mediante `b0/e.z()` en fase temporizada. El servidor proporciona las magnitudes; no hay fórmula local de daño demostrada. REA #38/#37.


- **Outer -8..-13 (sección 149):** -8 entityId + byte A0 + shorts h3/i3; -9 actualiza progreso de G1 y puede finalizar/mostrar feedback; -10 asocia objeto con entidad, calcula delta HP desde newHP y actualiza KI; -11 aplica deltas HP/KI y crea partículas Z/m; -12 cierra objeto y muestra amount + partículas; -13 actualiza flags y progreso h/i del objeto. Los índices son unsigned byte en G1. REA #38/#37.


- **Outer -74 (sección 150):** subcmd0 compara versión de conjunto; subcmd1 lee total de archivos y cliente responde -74/2; subcmd2 recibe UTF path + int32 length + bytes, guarda bajo clave `x{clientType}{basename}` y actualiza progreso; subcmd3 guarda versión final y cliente responde -74/3, recarga recursos. En build optimizado se usa readFully, skip de write idéntico y skip de delay artificial; equivalencia con original pendiente de REA pristine. REA #38/#37.


- **Outer -70 / 0xBA (sección 151):** signed short dialogCode + modified UTF messageText + signed byte type. Tipo0 crea un botón localizado callback1001. Tipo1 lee dos UTF y crea botón de acción callback1000 (pasa el String a `LH/g.d`) más botón callback1001 de cierre. Callbacks son UI, no packet IDs. REA #38/#37.


- **Outer -57 (sección 152):** outbound subcmd0 + entityId solicita confirmación para objetivo; inbound UTF mensaje + dos int crea diálogo “Ya/Tidak”; callback Sí envía subcmd1 + ambos ints, No envía subcmd2 + ambos ints. 
- **Outer -14 (sección 153):** entityId int32 + tres signed shorts; crea una instancia Z/m en E1 en la posición de la entidad con offsets/parámetro. No altera HP/KI ni entidades. REA #38/#37.


- **Aplicación de daño común (sección 154):** `b0/e.z(hpDelta,kiDelta,bool,bool)` resta HP/KI actuales, clampa a cero, reinicia timers de feedback, muestra `-hpDelta`/texto especial y dispara efecto 80. No calcula daño ni aplica defensa/crítico; consume deltas recibidos por red/controlador de objeto. REA #38/#37.


- **w0 UI (sección 155):** outer -107/subcmd2 `w0:[Z/K]` se dibuja en pantalla D=30 junto con `v0:[Z/l]`. Muestra nombre `Z/N.b`, nivel `Z/K.c`, icono `Z/N.f`; placeholders usan `Z/K.l`. Es lista de habilidades, separada de m0/n0, V2/W2 y p0. REA #38/#37.


- **Outer 112 / 0x70 (sección 156):** subcmd0 signed short + UTF → `b0/y.f2/e2`; su renderer consumidor `b0/y.q0()` se ejecuta en D=0/E=2 (detalle en Sección 20). subcmd1 recibe groupCount byte, por grupo UTF label (posible split en dos) + optionCount byte y pares short optionValue + UTF optionLabel; esa ruta está separada en Sección 19 y no se amplía aquí. REA #38/#37.


- **Outer 94 / 0x5E (sección 157):** un UTF; se añade al canal de sistema de chat (tipo 0), con deduplicación del último mensaje y límite de historial.
- **Outer 92 / 0x5C (sección 158):** UTF senderName + UTF message; si senderName no vacío, añade int32 entityId + cinco shorts e2/d2/g2/h2/f2 + byte descartado y crea avatar de chat. Si senderName vacío, se trata como mensaje de sistema. REA #38/#37.


- **Outer 90 / 0x5A (sección 159):** unsigned byte itemIndex + int32/byte descartados + secuencia sentinel-terminated de Z/o. Reemplaza `Z/l.c` del item `O1.v0[itemIndex]`; cada Z/o usa short type + int32 value, con remapeo de tipos 22/23. Es una actualización incremental de atributos del objeto. REA #38/#37.


- **Outer 54 / 0x36 (sección 160):** entityId int32 + unsigned byte skillIndex + hasta 10 signed-byte índices G1. Resuelve Z/M de NR_skill, llama G0 con modo por bit 0x02 de mapa y asigna objetos a L0/E0, limpia I0 y fija dirección. Secuencia de acción/animación, sin daño explícito. REA #38/#37.


- **Outer 50 / 0x32 (sección 161; complemento UI en Sección 18):** signed-byte count + registros short ID, UTF title, UTF description. Llena `P2` con `b0/k`; `d` es marcador local de lectura, consultado con `LM/a.D(String(id))`. D=23 muestra títulos y un indicador animado cuando `d=false`; al seleccionar marca `d=true`, persiste byte 1 y abre D=24 con el cuerpo dividido en líneas. La clave lógica es `String(id)`; `LM/a.C/Y` agregan internamente `2.5.0` al nombre del archivo privado. No se observa confirmación de lectura por red. Categoría exacta pendiente. REA #38/#37.


- **Comparación original/optimizado (sección 162):** 580 Smali por árbol; 571 idénticos y 9 clases modificadas (16 métodos). Solo `a0/a.n` cambia un método de protocolo y solo en outer -74/subcmd2 (read→readFully, evita write idéntico y delay). Serializadores `a0/b`, dispatcher `M/a.V`, `b0/l`, `b0/u`, `b0/y` y métodos de combate `b0/e` no cambiaron. Los demás handlers de red son idénticos al original. REA pristine + #37/#38.


- **Outer 40/41/43 (sección 163):** 40 crea Z/T con short/byte, UTFs, arrays de textos y parámetros/umbrales; 41 incrementa etapa `q0.a` y reinicia `h=0`; 43 actualiza progreso `h` y dos shorts opcionales A1/B1. Renderer muestra `h / b[i]` y cambia al completar. Panel progresivo; dominio exacto pendiente. REA #38/#37.


- **Outer 38 / 0x26 (sección 164):** signed short dialogId + UTF text + signed short opcional. Busca Z/z existente en H1 y actualiza con m/b.f; si no existe, crea diálogo con contexto E2 y refresca UI. Diálogo persistente server-driven, separado del chat común. REA #38/#37.


- **Outer 27 / 0x1B (sección 165):** inbound UTF descartado + signed-byte count + pares UTF label/signed-short optionValue. Crea botones callback UI 0x15AF3; al elegir, outbound outer27 + signed short optionValue. Menú genérico server-driven; acción final servidor. REA #38/#37.


- **Outer +29 / 0x1D (secciones 166/270):** signed-byte count; por entrada cuatro signed bytes n/o/p/q + byte hasExtra; si 1, UTF + int32 + UTF + int32. Reemplaza arrays paralelos en b0/l y cambia UI a D=3. El renderer b0/y.w0() y el título localizado Z/Y.J1 confirman una pantalla “Notification”; los ocho campos siguen sin semántica de dominio asignada. La selección puede emitir outer +21 + signed-byte índice bajo guardas locales (§270.6), sin ACK inbound identificado. REA #38/#37.


- **Outer 20 / 0x14 (sección 167):** primer byte 0, luego subtipo interno: 0 crea Z/k (mapId short, title/description UTF, int32 value, short threshold, byte state); 1 actualiza X/Y int32; 2 limpia y cambia estado de mapa; 4 actualiza flags h/i; 5 actualiza short m/timestamp. Es un marker/evento asociado a mapa, semántica específica pendiente. REA #38/#37.


- **Outer 20/subtipo 2, continuación (sección 168):** además de limpiar `b0/l.i4`, normaliza `mode` (1/2 se conservan; resto→0) y llama localmente a `b0/l.l(mode,-1,0,f0/a.V,f0/a.W (centro de pantalla),0,-1,0,null)`. Esto crea `Z/h`, inicializa `c()` y `a()`, y lo inserta en `Z/f.d` porque `r=0`. Las cuatro colecciones `Z/f` tienen ciclo de actualización (`f`), dibujo (`d`) y eliminación (`e`). No es un paquete outbound ni prueba que el objeto sea una ruta/portal/misión; su modo 0/1/2 se identifica en sección 169 como efecto animado de pantalla; no es una ruta del mapa. REA #38.


- **Outer 20/subtipo 2, identificación de Z/h (sección 169):** corrección: los argumentos `l/m` no son coordenadas de mapa; el handler pasa `f0/a.V/W`, inicializados como centro de pantalla `T/2,U/2`. El modo 0/1/2 carga respectivamente `/e/e_4.png`, `e_5.png`, `e_6.png`. El objeto se dibuja en X central y Y animada desde 0 hasta `U/3+10`, avanzando frame cada 5 ticks y terminando tras más de 100 ticks. Es un efecto visual local, no una ruta/portal/waypoint. REA #38.


- **Motor de efectos Z/h (sección 170, REA #38):** modos 16–26 catalogados con claves `Skills_{grupo}_{e}_{frame}`, fallbacks `/e/e_n.png`, ciclo update/draw por buckets `Z/f`, y activación inbound outer -45/subtipo 0x15. Códigos recibidos 0x18/0x19/0x1A crean pares locales 18/24, 19/25 y 20/26; el modo 26 puede aplicar posiciones/flags a objetivos `b0/u` o entidades `b0/e`. Modo 25 crea una secuencia escalonada de 15 proyectiles visuales. Nombres de habilidades y semántica server-side siguen sin probarse. Tabla exacta de recursos corregida en sección 170. REA #38.

- **Recursos ImageSource y blobs numéricos (sección 171, REA #38):** outer -111 (0x91) recibe catálogo `count + UTF name + signed byte type`, guarda `ImageSource2.5.0` y responde con un mensaje -111 vacío cuya serialización solo incluye count + nombres. Outer -110 (0x92) distingue modo 1 (consulta caché int32; respuesta con bytes o ID -1) y modo 0 (recibe ID + longitud + bytes y persiste). No se ha demostrado un vínculo entre ImageSource, blobs -110 y los sprites `Skills_`; mantenerlos como rutas separadas. REA #38.


- **Transferencia de recursos gráficos separada (sección 172, REA #38):** outer 0x42 solicita una imagen por modified UTF name; la respuesta trae UTF name + signed byte type + bloque binario decodificado y se guarda en memoria `m/l.a`, no se demuestra persistencia inmediata en disco. Outer -66/0xBE solicita por signed short ID una definición `effectdata` más imagen; resuelve localmente `/x{clientType}/effectdata/{id}/data` y `img.png`, con alias de disco ID 42–46→106. Outer -110/0x92 sigue siendo blob numérico separado. El lector `LM/a.O` lee int32 length y usa una sola llamada `read`, no `readFully`. REA #38.

- **Outer -95/0xA1 ampliado (sección 173, REA #38):** subcomandos observados 0/1 crean y enlazan objetos `b0/u`; 2 entrega impacto source→target y puede diferir decremento de `entity.L` hasta fin de animación; 3 actualiza progreso/feedback de `b0/u`; 5 aplica definición `Z/M`, relación `E0` y progreso; 6 ordena transición/terminación del objeto; 7 elimina objetos `G1` asociados al ID y limpia `F0`. No hay rama 4 en este handler. Subcomando 2 confirmado también en REA #38 respecto a la sección 74 de REA #37.

- **Separación de outer -9/-10/-11 (sección 174, REA #38):** -9 sincroniza `b0/u.h` y su porcentaje/feedback; -10 deriva un delta `entity.L - receivedValue`, lo aplica de inmediato o diferido para acercar L al valor recibido y asigna un long opcional directamente a K; -11 aplica dos decrementos a L/K del jugador local, inmediatos o aplazados hasta fin de animación. No fusionarlos en una única operación de daño. REA #38.


- **Habilidades/ranuras (sección 175, REA #38 optimizado):** outer -30/subcmd1/mode1 precarga hasta 20 nombres `Skills_{Z/N.a}_{resourceGroup}_{frame}` mediante `m/l.b`, que solicita missing images por outer 0x42. Outer -30/subcmd2 usa nombres UTF KSkill/OSkill/CSkill para actualizar dos arreglos de 10 ranuras V2/W2 o selección p0. Outer -113 (0x8F) emite diez bytes de type IDs/-1; outer 0x22 emite un signed short type ID de la skill seleccionada. No fusionar skillKey, skillType y resourceGroup. Comparación con APK original pendiente.

- **Definición effectdata (sección 176, REA #38 optimizado):** -66 entrega una definición binaria de tabla de sprites (ID + rectángulos), secuencias de frames con offsets y un segundo bloque de imagen-atlas. `m/e` son instancias que actualizan/dibujan usando una definición cacheada `m/f`. El renderer común aparece en diez clases de entidades/escena, no solo en skills. El análisis de `m/f.a` debe excluir la caché añadida por optimización descrita en sección 177.

- **Procedencia de REA #37/#38 (sección 177):** ambos artefactos tienen el mismo hash de entrada original `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`, pero REA decodificó APKs optimizados distintos (#37 `ba8e035a...`, #38 `02945b5e...`). En `m/f` de #38 se detecta el campo/cache nuevo `j` (256 posiciones) y lookup directo para spriteId. Tratar análisis #37/#38 como evidencia de build optimizado hasta comparar con el APK original. La caché no es protocolo y no se va a trasladar al servidor.


- **Byte type en outer 0x42 (sección 178, REA #38 optimizado):** el signed byte recibido junto a la imagen es el número de frames apilados verticalmente. `M/a.q` calcula `scaledBitmapHeight / type`; `g0/a` dibuja la franja vertical `frameIndex * frameHeight`. El loader 0x42 es compartido: lo usan nombres `Skills_...` y también `banner_{id}` solicitado desde outer 0x18/subtipo 2. No confundir nombre indexado 0..19 con el número interno de frames verticales. Original sin optimizar aún no contrastado.


- **Ciclo de vida m/e (sección 179, REA #37/#38 optimizados):** separar caché de definiciones `m/e.z`, lista global de instancias `m/c.a`, lista entity-bound `b0/e.V3` y slots individuales `P1/Q1`. `eff` de configuración de escena crea instancias globales con ID, layer, coordenadas, repeat/delay y parámetros opcionales. `b0/l.g` actualiza la lista global; `b0/l.d` y `m/c.b` la dibujan por capa; las listas V3 se actualizan/dibujan dentro del ciclo de cada entidad. La clase m/e es idéntica byte-for-byte en Smali entre REA #37 y #38, pero ambos son builds optimizados, no el original.

- **Outer -128 sobre efectos entity-bound (sección 180, REA #38):** subtipo 0 recibe entity ID + effectId short + byte layer + byte repeat + short delay + byte variant, reemplaza una coincidencia en `V3` y agrega la instancia `m/e`; subtipo 1 recibe entity ID + effectId y retira una coincidencia; subtipo 2 recibe entity ID y limpia toda `V3`. Los efectos se actualizan desde `b0/e.N0` y se renderizan dentro de `b0/e.c0`. ID 0x4E usa modo 5 especial; modo 4 sigue coordenadas del actor. Mantenerlo separado de efectos globales `eff` y del uso de h2.


- **Máquina m/e modos 0–5 (sección 181, REA #37/#38 optimizados):** constructor global inicia en modo 1, salvo ID 0x4E→modo 4; constructor ligado a entidad inicia en modo 4, salvo ID 0x4E→modo 5. Modo 0 prueba proximidad del jugador local dentro de rectángulo 100×100; modo 1 reproduce lineal; modo 2 repite con contador/intervalo y retardo aleatorio; modo 3 termina ocultándose; modo 4 sigue entity.p/q; modo 5 sigue entidad con secuencia `m/f.e[entity.w]` y offsets por facing/estado. Separar k (repeticiones), l (temporización/retirada), g/h (frame actual) y n (visible). La clase m/e coincide byte-for-byte #37/#38, pero ambos builds son optimizados; original pendiente.


- **Productores locales adicionales de efectos (sección 182, REA #38 optimizado):** `b0/e.O0()` crea ID 41 bajo `N3` cada 10 ticks, ID 39 bajo `K3` una vez, slot P1 ID 33 bajo `B3`, y slot Q1 desde un par de shorts en `f0/a.q0` bajo `C3`. `b0/u.D()` crea ID 41 cada 10 ticks con `p0`, y el ID dinámico `g` cada 2 ticks; también puede generar un `m/o` ID 0x71 (otro motor). `b0/l.d()` crea IDs 19/18 periódicamente cuando Q0 está activo. `b0/e.I()` crea ID 107 (0x6B) en `p,q+25`. Mantener `m/c.a`, `V3`, `P1/Q1` y `m/o` separados; son productores/clientes distintos y los IDs no reciben nombres de habilidad. REA #38 optimizado.


- **Doble uso de h2 (sección 183, REA #38 optimizado):** mismo signed short de entidad alimenta dos rutas: h2>=0 dispara lookup/request -63 (salvo entity.w==14) y recibe array de short sprite IDs; si 201<=h2<2000 y se invoca m/e.a(entity), también se crea efecto entity-bound effectdata con ID h2 en modo 5, posiblemente solicitando -66 con ese ID. Comparten el ID fuente, no el payload ni el cache; para 201..1999 el servidor puede necesitar responder ambos protocolos independientemente.


- **Alias effectdata 42–46→106 (sección 184, REA #38 optimizado):** el constructor conserva definición lógica f=42..46 pero busca `effectdata/106/{data,img.png}`. Los cuatro assets x1–x4 contienen definición idéntica de 227 bytes (SHA `b7602310...`) y atlas escalado distinto (156×22, 312×44, 468×66, 624×88). No existen carpetas locales 42..46. En funcionamiento normal el recurso local evita solicitud -66. El fallback que pediría ID106 tiene una posible incertidumbre de ID de respuesta porque handler -66 busca entrada exacta; no llamarlo bug sin evidencia server-side. REA #38.

- **h2 setter y refresh (sección 185, REA #38 optimizado):** outer -64/0xC0 recibe int32 entityId + signed short h2, asigna el campo y llama m/e.a(entity) para reemplazar/crear el efecto entity-bound 201..1999. Otros refresh de m/e.a se localizan en el inicializador outer -30, outer -90/0xA6 y outer -6/0xFA; esos tres reevalúan estado/efecto vigente, pero solo -64 se probó como setter explícito de h2. Mantener ruta -63 de apariencia separada de -66 effectdata.


- **Motor NR_effect / m/d (sección 186, REA #38 optimizado):** `NR_effect` se parsea como tabla de definiciones con frames `Z/e` (sprite ID + offsets signed bytes). `m/o` usa índices base 1 y sigue coordenadas fijas, entidad u objeto; `m/g` usa la misma tabla y dos repeticiones en otro bucket. `m/d` tiene seis vectores globales con update/draw separados; `m/o` y `m/g` tienen presupuestos R2 11/8. Es distinto de effectdata `m/e`, `Z/h` y NR_dart `m/n`.

- **Motor NR_dart / m/n (sección 187, REA #38 optimizado):** `NR_dart` se parsea en `Z/d` (arrays/frames/ángulos); `m/n` indexa directamente `w1[typeIndex]`, calcula ángulo y trayectoria a una entidad, gira en pasos de 15°, acelera en punto fijo 10-bit, genera cola de partículas y al terminar puede aplicar longs a L/K o crear efectos -0x50/-0x51. Tiempo máximo interno 600/60 según modo de mapa. Callers: b0/c.F type24, b0/d.F type24, b0/u.D type25, b0/u.F dynamic Z/x.g, a0/a.k outer -30 type29. Sentinels -1/-100 controlan el modo terminal; no son valores de daño ordinarios. No se asignan nombres de habilidades. REA #38 optimizado.


- **NR_arrow/Z/b (sección 188, REA #38 optimizado):** NR_arrow contiene count short y cada entrada descarta un short y conserva tres short IDs de sprite. Z/L.k 1..99 selecciona v1[k-1], crea helper entity-owned y2 con contador a=2. Se dirige a E0 (b0/u) o I0 (entidad). Corrección: interpolación elige divisor 3 si signed(dx+dy)<60, 4 de lo contrario; rama <30 tras >=60 es inalcanzable; no usa suma de valores absolutos. Dibujo usa tablas angulares j/k/l y frame global, renderer por entidad.

- **Z/E/NR_dart entity-owned (sección 189, REA #38 optimizado):** Z/L.k>=100 selecciona w1[k-100], crea helper z2. Apunta a E0 o I0, gira en tramos de 15°, acelera hasta 0x2000 y usa punto fijo 10-bit. Al llegar cerca (abs dx/dy<20) puede aplicar a I0 los valores T/0/V/U; cleanup limpia B2/C2 y puede crear m/effect local. Difiere de m/n global aunque ambos consumen NR_dart; no compartir lifecycle ni fórmula de impacto.

- **Activación de secuencia Z/M (sección 190, REA #38 optimizado):** outer -45/subcmd7 recibe prefijo byte+entityID int32+descriptorIndex short y llama entity.v0(u1[index],0), reiniciando B2/C2 y los pasos Z/L. Subcmd8 para local lee short Z0 + timestamp; para remoto también llama h1(true), refresca UI, y aplica descriptor v0. Subcmd20 actualiza acción vía h(...); subcmd21 usa targets y Z/h effects. Mantener separado.


- **Auditoría global outbound -45 (sección 191, REA #38):** 19 llamadas C0(B) en todo el árbol decodificado, todas en b0/e (G0×10, O0×2, P0/Q0/U0/V0×1 cada uno, h1×3). Bytes distintos: 0,1,2,3,4,6,7,8,9,10. Serializer outer -45 + un byte. Parser inbound central a0/a.n reconoce subtipos 0,20,21, por lo que no existe mapping numérico directo de C0 1..10 como ACK en ese parser. El código9 ya estaba documentado en sección135: la conversación lo llamó erróneamente nuevo; la revisión cierra la cobertura, no añade un nuevo valor.

- **Cadena de activación Z/K→Z/M→G0 (sección 192, REA #38 optimizado):** seleccionar Z/K transmite typeID Z/K.a.a por outer 0x22, guarda p0 y llama i1(); i1 usa Z/K.b como índice directo a NR_skill Z/M, toma modo de bit tile 0x02 y llama G0. G0 comprueba estado/objetivo/cooldown, calcula coste local desde Z/N.d y Z/K.i (flat, porcentaje de N, o K=1), actualiza U0/v0/u0 y puede emitir el comando -45 C0. Distinguir typeID wire de short de índice Z/M y de command byte.


- **Cobertura inbound outer -45 completa (sección 193, REA #38 optimizado):** handler a0/a.n recibe prefijo signed byte + entityId int32 + descriptorIndex short. Subcomandos reconocidos: 0,1,3,4,5,6,7,8,20,21; 2 no tiene rama. 1/3 encienden/apagan Y0; 4 actualiza Z0/b1 y h1 según mapa/entity.z, asimétrico (local short-1000, remoto short raw); 5 limpia estado L0; 6/8 asignan descriptor Z/M mediante v0 (subcmd8 solo remoto); 7 actualiza Z0/b1 y h1 remote; 20 actualiza parámetros de actor; 21 crea Z/F targets y efectos. Sección 132 era resumen incompleto; 193 prevalece. Outer -45 outbound C0(byte) es otra dirección/formato.


- **Outer -45/subcmd0 detallado (sección 194, REA #38 optimizado):** tail A = signed byte count + pares signed byte (G1 object index, seconds counter); para descriptor 42..48 activa b0/u.d/e/f. b0/u.D() emite m/o ID11 cada cinco ticks, decrementa e cada segundo y limpia tras e<0. Tail B = signed byte count + (entityID int32, counter byte); para 42..48, local player con H2/I2 false activa l.R, X0, a1, c1, G1; remoto activa X0,Z0,a1,c1. b0/e.O0() emite m/o ID11 cada 5 ticks y decrementa a1 cada segundo; al expirar limpia X0/Z0 y flags local. Counts e indexes signed; son estructuras distintas.

- **Outer -45/subcmd20 detallado (sección 195, REA #38 optimizado):** después del prefijo recibe bytes A,B, short, byte boolean, byte C y un byte final opcional descartado. Llama h(descIndex,bool,A,C,B,short). h activa q4 por 10s, configura arrays v4/w4/x4 según A=1/2/3/4 y booleano, crea pares effectdata IDs 0x12/15,0x13/16,0x14/17 para u4=0x18/19/1A. Si entidad local aplica el coste desde p0 como G0, lo que crea posible doble coste si server refleja evento al originador; fanout/compensación no probados. Diferente de subcmd21.


- **Outer -113 (0x8F), sección 196:** no tiene rama en el switch principal `a0/a.n`, pero sí receptor en el predespachador `LM/a.V` que se ejecuta antes. Lee diez bytes fijos, aplica el mismo vector a V2 y W2, y usa el primer byte para actualizar p0. Si p0 existe después, puede emitir outer 0x22 con un único signed short `Z/N.a`. No se identificó parser inbound para 0x22 en `LM/a.V` ni `a0/a.n`; conclusión acotada a esos dispatchers.
- **Outer -120 (0x88) y -121 (0x87), sección 197:** sondas vacías independientes. Se disparan juntas desde el comando local de texto `pingABCD`; sus handlers en `M/a.V` calculan `now-c` / `now-d`, registran e/f y reenvían el mismo outer sin payload. Un overlay muestra e como “check Controller” y f como “check Map”. El scheduler adicional compara literalmente `timestamp-now > 5000`, condición potencialmente invertida; mantenerlo como observación y no asumir frecuencia.

- **Outer -38 (0xDA), -33 (0xDF) y -23 (0xE9), sección 198:** tres mensajes vacíos emitidos por `a0/b.B()`, `M()` y `h0()`. -38 aparece en transiciones/timers de `h0/d` y `b0/E`; -33/-23 son salidas alternativas de los flujos `Z/X.e` y `b0/e.O0/U0` según guardas locales y el selector de mapa `b0/J.e()` (0x27–0x29). No se encontró receptor para esos IDs en `M/a.V` ni `a0/a.n`; no se asigna semántica server-side.

- **Doble TCP y framing, sección 199:** `g0/b.t` es el canal primario (`r=true)); `g0/b.u` el auxiliar (`r=false)). Cada uno tiene socket, streams, cola, threads, XOR key y cursores propios, pero ambos comparten el mismo singleton `La0/a` parser. El cliente abre t al host/puerto elegido (defaults locales 112.213.94.23:14445), envía -27 vacío, y el handshake -27 inbound entrega keyLength + key bytes + UTF host + int32 port; solo t usa ese endpoint para iniciar u. Cada socket obtiene su key vía prefix-XOR cumulativo, y el framing aplica XOR byte a byte con cursores independientes en cada dirección. La entrada normal usa longitud 16-bit big-endian; ocho outer especiales usan longitud 24-bit sesgada por +128, cuyo orden exacto es big-endian (corrección explícita; no little-endian). La salida observada conserva length 16-bit. No se observa TLS: el XOR es una ofuscación propietaria, no cifrado seguro. Los wrappers que prefieren u (con fallback t) son F/-32, G0/-87, H0/8, I0/6, J0/7, O/-74, S/-111 y j0/-67. Ambos canales comparten el dispatcher; la cola/transport son separadas. Watchdog de conexión: 20s, reintento cada 500ms, solo si sigue en estado connecting.

- **Cierre y colas, sección 200:** separar `g0/b.i()` (predicado conectado), `d()` (vacía el Vector de salida), `c()` (cierra socket/streams/hilos y reinicia clave/cursors) y `e()` (delegación a c). El writer `LG/m` reutiliza el Vector final de la instancia entre hilos/reconexiones. `M/a.H/I(role)` vacían cola de t/u, pero no cierran socket por sí solos. Varias rutas de UI cierran solo t; `f0/a.g()` cierra t y después u. Como `c()` no llama a `d()`, una cola residual es riesgo estático posible, no bug reproducido. Watchdog de apertura 20s y reintentos 500ms solo mientras `f) indique connecting.

- **Outer 0x7E, sección 201:** el único UTF outbound es `Context.getPackageName()` que MainActivity guarda como `LM/a.l`; no es token/credencial. Lo emiten `a0/b.e()` y `La0/a.l(role)` en el arranque; no se encontró receiver en `M/a.V` ni `a0/a.n`.
- **Negociación de versiones, sección 202:** outer -28/subcmd4 entrega cuatro bytes de versión: NRdata, NRmap, NRskill y NRitem. Mismatches disparan vacíos -87, 6, 7 y 8 respectivamente. -87 devuelve seis blobs (NR_dart/arrow/effect/image/part/skill) y marker NRdataVersion; -28/6 persiste NRmap; /7 persiste NRskill; /8 parsea variantes NRitem0/1/100/101 y marker de versión. Cache-hit carga los archivos locales con parsers equivalentes.
- **Corrección de sección 39:** el grid dinámico y su transición se reciben en outer -28/subcmd **10**, no 15; se corrigen 39.4/39.5/39.6. REA #38 Smali confirma el switch y coincide estructuralmente con #37 según comparación archivada.

- **Outer -77/-67, sección 203:** -77 entrega signed short count + bytes de longitud módulo 127 por ID. El cliente valida el blob local `Small{id}` comparando `len % 127`, y -67 solicita int32 ID. La respuesta -67 es ID + int32 length + bytes; para clientType>1 se cachea como `{clientType}Small{id}`. Si el ID falta fuera de la pantalla m1, entra en una cola FIFO que despacha como máximo uno por tick elegible.
- **Outer -74, sección 204:** anuncia versión remota int32 frente a `ResVersion`; si difiere, muestra “Download”. El callback de aceptación manda -74/1; server -74/1 entrega total short y cliente contesta /2; cada /2 server entrega UTF path + int32 length + bytes, el cliente guarda bajo `x{clientType}{basename}` y actualiza porcentaje; /3 server entrega versión final int32, cliente persiste ResVersion, contesta /3 y dispara -87 vacío para NRdata. Es una descarga distinta de NRdata/NRmap/NRskill/NRitem.
- **Outer -111, sección 205:** el cliente recibe catálogo name+type, lo persiste, pero los dos callsites outbound de `S(Vector)` mandan un vector siempre vacío (count=0). No llenar con el caché local por inferencia.

- **Outer -66/-32/11, sección 206:** -66 usa un short de efecto y responde con definición binaria + mode + atlas; -32 usa un short de recurso y devuelve bitmap, prefiriendo canal u; 11 usa short de tipo, mode + definición + atlas, actualiza `b0/u.r0` y propaga dimensiones a instancias activas. Se documentó posible alias 42–46 → 106 en -66 sin declararlo fallo reproducido.
- **Outer +12/+66, sección 207 (corregida):** +12/subcmd0 reutiliza `a0/a.h(...,true)` y actualiza NRitem con refresco UI. +66 (0x42) sí es request/response de imagen por nombre: outbound modified UTF name desde `m/l.b`; inbound UTF name + signed byte type + int32 length + blob en `a0/a.t`, caché `m/l.a`. Usa framing 24-bit entrante, con int32 length interno. Callers confirmados: precarga Skills_ de 20 frames, banner_{id} y lookup genérico M/a.q. La caché se actualiza en memoria; escritura de esta respuesta a disco no probada.

- **Outer +42 decimal (0x2A), sección 208:** respuesta server→client de un signed byte; crea/reutiliza `b0/B(mode)` y presenta el formulario “Cập nhật thông tin”. El submit callback 0x7D8 emite nueve modified UTF: día, campo nombre, año, cuatro vacíos, mes, teléfono. Cinco campos visibles están almacenados; hay una discordancia pendiente: el campo etiquetado nombre se valida como email o teléfono según `Z/Y.r5`. No interpretar el byte de respuesta como éxito/fracaso.

- **Outer -85 (0xAB), sección 209:** desafío de caracteres tipo CAPTCHA. Server mode0 = unsigned short image length + image bytes + modified UTF text; el cliente dibuja el reto con /mainImage/myTexture2dmobCapcha.png, permite tocar una celda y responde con writeChar (dos bytes UTF-16BE). Modes 1/2 cambian estado/cierran el panel, sin payload. Validación server-side desconocida.
- **Chat general/directo, secciones 210 y 214:** outbound +44 (0x2C) = modified UTF text; inbound +44 = int32 entityId del emisor + modified UTF, que se añade a la burbuja de esa entidad. Outbound -72 (0xB8) = int32 targetId + modified UTF; su formato inbound sigue sin identificar. El widget hace throttle local de 1000ms. pingABCD activa además 0x88/0x87 y continúa enviándose como texto +44 en chat no directo.
- **Outer -39/-114/-78, sección 211:** -39 vacío en entrada del screen de mundo salvo U0; -114 vacío desde update bajo guardas estrictas de estado; -78 lleva int32 segundos después de cada 100 paquetes de movimiento -7. No se identificó receptor para estos tres outer en M/a.V ni a0/a.n.

- **Outer -45 directo desde b0/l.y(Z/K), sección 212:** emisor adicional fuera de a0/b.C0(byte). Si la opción tiene Z/N.e==4 y pasan guards, envía 11 bytes: subcmd20, type byte, playerX/Y shorts, actorState byte, targetX/Y shorts. Target: I0 válido sobrescribe E0; si ninguno, -1/-1. Callers Q0 (toque), g (selección periódica) y x (revalidación). No confundir con -45 + byte de C0 ni con inbound -45/20 que usa entityId+descriptorIndex.

- **Outer -7 bidireccional, sección 213:** el cliente→servidor usa byte indicador de celda + X short + Y short condicional; el servidor→cliente usa entityId int32 + X/Y shorts. Mismo outer, payloads asimétricos. El emisor local a0/b.i() usa el canal primario g0/b.t, copia D1/E1 antes de enviar y solo incrementa M1 después de encolar. Código relevante idéntico en REA #37/#38 optimizados; no es contraste con APK original.

- **G1 progress fields, sections 215–216:** outer +45 (0x2D) reads index + int64 and updates b0/u.h (numerator), recalculates h/i percentage, selects one of three textures and queues localized “Meleset” floating text. Outer -84 (0xAC) reads index + int64 and updates b0/u.i (denominator) without directly recalculating. Both index into G1, not entity IDs. Domain meaning remains unresolved. Do not confuse +45 with outer -45.

- **Outer -95 (0xA1), sección 217, REA #37/#38:** subcmd0 crea/recupera objetos `b0/u` en `G1`, los asocia a la entidad local/remota mediante `F0`, y puede crear una entrada placeholder en coordenadas -100/-100 si la entidad no está presente. Subcmd1 resuelve una entrada por `b0/l.I(int)` (comparación con `b0/u.w`) y pasa esa referencia a `b0/u.h()`, que establece relación `m0` y ajusta estado/dirección. G1 se actualiza con `D()` y se dibuja con `v()`. Se conectan estas altas con los campos h/i de +45/-84 (secciones 215–216), sin asignar nombres de dominio al objeto ni a sus longs.
- **Identidad del APK original:** SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448` coincide con el adjunto y con `report/original-sha256.txt` de REA #37/#38. Los hashes `ba8e035a...` y `02945b5e...` citados en los registros previos son los APK optimizados de salida, no dos originales distintos.

- **Outer -95, sección 218, subcmd6/7:** subcmd6 llama `b0/u.C()` en el objeto `F0` de la entidad local/remota: pone `h=0`, `l0=true`, `n=1`, `o=-3`, `p=-l`, `q=0`, pero no elimina G1. Subcmd7 desvincula `F0` y elimina de `G1` todas las entradas cuyo `w` coincide con la clave int32. Diferenciar terminación de estado (6) de eliminación (7); subcmd2–5 siguen pendientes.


- **Outer -95 (0xA1), secciones 219–220, REA #37/#38:** subcmd2 recibe actorId + otherEntityId + dos longs; enlaza objetos G1/entidades o aplica la transición temporal `b0/e.z(JJZZ)`, según el estado `Y` del objeto. Subcmd3 recibe actorId + clave G1 + dos longs; enlaza mediante `F0.h()`, actualiza `b0/u.h`, recalcula `h/i` y muestra texto flotante seleccionado por el long auxiliar. Subcmd4 recibe actorId + clave G1 + dos longs; selecciona descriptor desde `u1` usando el byte del objeto, ejecuta `G0` con modo derivado del bit `0x02` de la celda, asigna `E0`, actualiza `h` y texto. Subcmd5 añade un signed byte descriptor explícito y un tercer long; ejecuta la variante equivalente de `G0`, asocia `E0` y actualiza progreso/texto. No asignar significado de gameplay a estos objetos ni a los longs. Se preservan formatos distintos por subcomando; sin tráfico real ni prueba server-side.

- **Sección 221, REA #37/#38:** la rutina común `b0/e.z(longA,longB,flags)` resta el primer long de `L` y el segundo de `K`, limita ambos a cero y genera texto flotante a partir del primer delta. `b0/e.k0` dibuja una barra de diez segmentos basada en `L/M`; el ciclo de actualización puede regenerar `L/K` mediante `I/J` bajo una guarda global y limita a máximos `M/N`. Se identifica `L` como recurso primario tipo vitalidad; `K` queda como recurso secundario sin etiqueta demostrada. La trayectoria `m/n` puede aplicar ambos deltas al destino. No se deriva fórmula autoritativa de daño del cliente.

- **Sección 222, REA #37/#38:** al llegar `L<=0`, el cliente puede ejecutar `b0/e.J0`: limpia flags, establece `w=5`, fuerza `L=0`, reinicia marcadores y, para el jugador local salvo guardas concretas, llama a `L0` para limpiar flags de acción. La excepción local `W=true` retorna antes de la transición. Es estado local observado; no demuestra la implementación server-side de muerte/respawn ni genera por sí mismo un paquete de red en esos métodos.

- **Sección 223, REA #37 optimizado:** las entidades de tipo -100 usan la subclase `b0/s`. Outer +127 (0x7F) lleva actorId, fase byte, destino X/Y shorts, count y N pares (targetEntityId int32, delta int64). La subclase ejecuta secuencias de movimiento/frames y puede aplicar cada delta a entidades objetivo mediante `b0/e.z(delta,0,...)`. Se documenta como secuencia multiobjetivo de actor especial, no se etiqueta como boss ni se infiere fórmula server-side de daño. Pendiente contraste #38/original.

- **Verificación adicional de sección 223:** `b0/s.smali`, `M/a.smali` y `a0/a.smali` fueron comparados byte a byte entre REA #37/#38 y resultaron idénticos. Sigue pendiente el contraste con el APK original; no es evidencia server-side.

- **Outer -45 (0xD3), sección 224, REA #37/#38:** `a0/b.C0(byte)` emite un outer -45 con exactamente un signed byte. La rutina local `b0/e.G0(Z/M,int)` puede emitirlo durante activación de habilidad: `Z/N.a` 6→0, 8→1/3 (alternancia gobernada por `Y0`), 10/11→4, 12→5, 13→6, 14→8, 19→9 y 21→10. Las guardas de entidad/objetivo/cooldown pueden impedir el envío. Mantener separado de outer -45/subcmd20 de 11 bytes descrito en sección 212; no se asigna semántica server-side a los bytes.

- **Outer -45 inbound, sección 225, REA #37/#38:** el receptor lee prefijo signed byte subcmd + int32 entityId + signed short skillIndex. Subcmd0 puede activar localmente una definición en entidad remota según bit 0x02 de la celda y luego lee dos listas: (count, N pares byte+byte) y (count, M pares int32 entityId+byte); para skillIndex 0x2A–0x30 actualiza G1 y flags/temporizadores de entidades. Subcmds1–8 actualizan Y0, Z0, flags y estado de habilidad/acción. Subcmd20 lee bytes/shorts de estado y llama entity.h(...); subcmd21 lee dos shorts de descriptor, dos shorts auxiliares, un byte, una lista tipada (type=0 → byte, otros → int32) y un byte final opcional, luego llama entity.i(...). No asumir correspondencia directa con outbound C0 bytes 0–10.


- **Sección 226, catálogo de habilidades (REA #37/#38):** handler de recursos `a0/a.k`, subtipo 7, llama `a0/a.c`; guarda versión `b2` y crea `b0/l.J1` con grupos `LG/y`, entradas `Z/N`, variantes `Z/K` y localización de cadenas. Cada `Z/K` se indexa en `Z/O.a` por short `b`. Separadamente, `b0/l.z0()` lee `NR_skill` a `b0/l.u1`: R registros `Z/M`, cada uno con ID (0x457 → R-1), short con fallback 80, byte descartado y dos arrays de `Z/L`; cada `Z/L` tiene byte + 12 shorts. `b0/l.y0()` carga los cuatro bloques locales solo si coinciden versiones data/map/skill/item. Los shorts de Z/L siguen sin semántica probada.
- **Sección 227, ejecución local (REA #37/#38):** `b0/e.G0` aplica guardas de estado/objetivo, cooldown local `now - Z/K.f >= Z/K.e` (milisegundos), actualiza la marca temporal y modifica el recurso secundario `b0/e.K` según `Z/N.d`: modo 2 lo fija en 1; modo distinto de 1 resta `Z/K.i`; modo 1 resta `Z/K.i × b0/e.N / 100`; limita el resultado a cero. Son predicciones/efectos locales, no fórmula ni autoridad server-side.

- **Sección 228, selección NR_skill (REA #37/#38):** `b0/e.v0(Z/M,int)` guarda la definición en `B2` y selecciona `C2` desde `b0/l.u1` para IDs 0–6, 14–20, 28–34, 63–69 y 107–109. Usa `b0/C.j(min,max)`, que genera un entero con límite superior exclusivo; resta 1, limita a 0..6 y suma la base del bloque. En IDs 28–34, `v3==1` fuerza `u1[105]`; otros IDs fuera de esos intervalos conservan el `Z/M` original. El significado de `v3` y los campos Z/L siguen abiertos.

- **Outer -113 (0x8F), sección 229, REA #37/#38:** dos arrays locales `V2[10]` y `W2[10]` almacenan referencias `Z/K`. Callbacks 0x2B71/0x2B70 quitan duplicados dentro del array destino, asignan una posición y serializan diez bytes: `Z/N.a` o -1 si está vacío. `a0/b.h` envía outer -113 con exactamente diez signed bytes. La respuesta inbound -113 lee diez bytes y reconstruye V2 y W2 buscando cada valor entre `b0/e.n0` por `Z/N.a`; luego `b0/l.Z` selecciona la variante que coincida con el primer byte, conserva la selección previa si no hay coincidencia, o usa la primera disponible solo si el array es nulo/vacío. Si queda una variante activa, envía outer +34 con un signed short `Z/N.a`. No asignar nombres funcionales a las dos listas sin más evidencia.

- **Sección 230, colecciones de habilidades (REA #37/#38):** `a0/a.B(Z/K)` añade cada variante a `b0/e.m0`; solo añade a `n0` si `Z/N.e ∈ {1,2,3,4}` y `N.c==0` o `N.c>0 && Z/K.c>0`. `m0` se consulta para buscar la variante por `N.a`; `n0` alimenta los dos arrays de diez posiciones V2/W2. Si no hay selección activa, la primera variante pasa a `p0`; si una nueva variante comparte la categoría de `p0`, puede sustituirla. Si el tipo coincide con `D0`, se envía outer +34 con ese tipo como signed short. outer -30/subcmd2 recibe signed-byte count + N signed shorts de claves de habilidad; cada clave se resuelve por `Z/O.a` y pasa a `a0/a.B`. Subcmd1 selecciona un grupo `J1` y reinicia las listas locales.

- **Sección 231, secuencias visuales NR_skill (REA #37/#38):** los arrays `Z/M.c/d` contienen etapas ordenadas `Z/L`; `b0/e.e1()` prepara cada etapa y `f0()` la dibuja y avanza `l2`. Cada etapa puede activar tres capas independientes desde `NR_effect`: selectores `b/e/h` (1-based, cero desactiva) y pares de offsets `c/d`, `f/g`, `i/j`. `NR_effect` contiene definiciones con frames `Z/e` (resource ID short + offsets X/Y signed bytes). `Z/L.k` separa efecto móvil local `Z/b` (1–99) de ruta orientada a objetivo `Z/E` (100+); `l/m` aportan offsets iniciales. No se infiere que una etapa visual sea un golpe ni daño. `b0/e.smali`, `b0/l.smali` y `Z/L.smali` coinciden byte a byte entre #37/#38.

- **Sección 232, catálogos de movimiento (REA #37/#38):** `NR_dart` se carga en `b0/l.w1:Z/d[]` con cuatro vectores short y dos matrices short por definición, además de campos `h/i/g`; `Z/E` usa `h`, `c[]` y movimiento orientado al objetivo. `NR_arrow` se carga en `b0/l.v1` con tres shorts por registro y se pasa a `Z/b`, pero sus elementos no se leen en los dos métodos inspeccionados. Se corrige sección 231: la ruta `Z/E` usa `b0/l.w1` desde `NR_dart`, no `u1`. No asignar significado a campos sin consumidor probado.

- **Sección 233, outer -60 (0xC4), REA #37/#38 optimizados:** lee actor ID int32, índice unsigned byte en `NR_skill`/`u1`, selecciona modo 0/1 según bit 0x02 del mapa y llama `G0`; después lee signed-byte count y lista de entity IDs, conserva el array `M0`, pone primer objetivo en `I0`, y puede leer un bloque opcional con long + dos booleans para guardar `T/W/V) y aplicar `z(T,0,V,false)` si applyMode=0. Si count>0, el ID temporal usado tras el bucle es el último, mientras I0 es el primero. Significado nominal de modos y semántica server-side aún pendientes.
- **Sección 234, ruta Z/E y NR_dart, REA #37/#38 optimizados:** `Z/E.b()` sigue dinámicamente a E0 o I0, recalcula ángulo, acelera en fixed-point 10-bit y genera partículas `m/p`; el renderer usa arrays `Z/d` para frames base, estela y extras aleatorios. Al acercarse a I0 puede aplicar `I0.z(T,0,V,U)`; `z` resta deltas de recursos L/K. Esto enlaza activación, target y posible delta de recurso, pero no define fórmula de daño. Comparación con APK original en curso.

- **Sección 235, integridad #37/#38:** ambos informan el mismo APK original SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`. Los APK optimizados tienen hashes diferentes, pero de 3.015 entradas ZIP solo difiere `META-INF/ANDROIDD.RSA`; 3.014 entradas son idénticas. Los dos árboles Smali contienen 580 archivos y los 580 coinciden byte a byte. Por tanto, #37/#38 no son dos revisiones independientes de código, sino el mismo contenido con firma RSA distinta. La comparación directa original vs optimizado está ejecutándose en el workflow actualizado.

- **Sección 236, NR_arrow/Z/b:** `NR_arrow` guarda tres signed shorts por registro como tres IDs de sprite. `Z/b` los consume en `b0/e.c0`: el ángulo selecciona uno de 16 sectores y `Z/b.j` mapea el sector a uno de los tres sprites (patrón 0,1,2,1); `Z/b.l` aporta parámetro de dibujo. `Z/b.b()` sigue suavemente E0/I0 y finaliza por contador o llegada a caja; no modifica L/K. Diferente de `Z/E`/NR_dart, que usa trayectoria angular, aceleración fixed-point y estela. Ambas se actualizan en `b0/e.O0()` y dibujan en `c0()`.


- **Outer -100 (0x9C), secciones 237–238, REA #440 original:** inbound M/a.V lee slot signed (negativo aborta), dos signed bytes guardados en b0/y.N/O[slot], un contador unsigned y registros Z/l referenciados por Z/q/Z/r. Cada registro incluye short/int32/int32/byte/int32/byte, array opcional de Z/o con sentinel -1, cuatro shorts opcionales si flag==1 y UTF final almacenado en Z/l.y; este branch no escribe Z/l.i. Sentinel definitionId -1 omite resto del registro. La rama refresca UI y reinicia scroll/índices. El serializador outbound a0/b.U usa el mismo outer ID, pero su cuerpo inicia con subcommand signed byte: 0→short+byte+int+int; 1/2/5→short; 3→short+byte+int; 4→byte+byte; otros solo subcommand. b0/y llama esos subcomandos desde handlers de lista y navegación por arrays N/O. No se asigna significado de negocio definitivo a la pantalla ni a los campos. En REA #440, métodos a0/b.U, M/a.V y b0/y.e coinciden byte a byte original/optimizado.


- **Outer -100, sección 239, REA #440 original:** b0/y.A() toma el registro activo de b0/e.x0[E][x0] como Z/l y construye localmente acciones Z/c según flags/campos (p, l, j, k, i) y modo n0. A() es invocado desde D=1 y D=17 (rama :pswitch_e); D17 se documenta en §453. El mapa de callbacks se completó en §§239.4, 240, 241 y 302; 0x271C puede enviar mode0 tras la entrada numérica, mientras 0x271D solo modifica/cierra UI en las rutas observadas. No se asigna semántica comercial a la pantalla ni a los campos.


- **Outer +6 (0x06), sección 240, REA #440 original:** outbound a0/b.g(byte,int) envía signed byte + signed short. Callbacks 0x7531/7532/7533 del menú n0==4 envían actionCode 0/1/2 y el índice x0 seleccionado; callback 0xBB8 usa actionCode 0 y Z/q.a (ID de definición), caso distinto. Inbound +6 tiene cuerpo independiente: int64→b0/e.h0, int32→i0, int32→j0; genera textos a/b/c y refresca UI con f0/a.j(). No se etiquetan como monedas/XP/saldo sin identificar sus etiquetas y consumidores.


- **Callbacks de menú, sección 241, REA #440 original:** 0xBB8/0xBB9 → outer +6 byte 0/1 + short definitionId (0xBB9 muestra confirmación local de 5 s); 0xBBA → outer +7 byte 0 + byte derivado de disponibilidad + short índice en v0; 0xBBB → outer +7 byte 1 + byte Z/n.c + short Z/n.a; 0xBBC/0xBBD → outer +6 byte 3 + short definitionId; 0xFA0 → outer -51 byte 2 + int32 La/a.a (sin UTF en mode 2); 0xFA1 → outer -50 int32 La/a.a. 0x271C/0x271D son diálogos numéricos de A(): 0x271C puede enviar outer -100 mode0 (short Z/l.d + byte0 + int32 valor + int32 1/Z/l.h); 0x271D no envía U en las rutas observadas. Véanse §§241.5/244.3. Son formatos y llamadas cliente; no se infiere el resultado server-side ni el significado comercial.


- **Outer -50 (0xCE), sección 242, REA #440 original:** parser inicia con signed byte mode. Mode0 lee signed-byte count y registros La/e (int32, cuatro shorts, UTF, byte, UTF, tres int32 y un int32 transformado a String), reemplaza b0/y.Y y refresca UI. Mode1 lee signed-byte index y elimina de b0/y.Z. Mode2 lee La/e completo y reemplaza en la misma posición por coincidencia de La/e.a; si el ID es local, actualiza b0/e.a0 desde g. Callback 0xFA1 solicita outer -50 con int32 La/a.a. No se asigna significado de negocio a los campos.
- **Outer -51 (0xCD), sección 243, REA #440 original:** parser crea La/c con prefijo byte type, int32 ID, int32, UTF, byte, int32+0x3B9ACA00→long. Type0 añade UTF multilínea y byte; type1 añade dos bytes y flag con comparación j/k; type2 puede adjuntar dos cadenas localizadas. La/c.m deduplica por ID, elimina entradas terminadas según j==k y limita la cola a 20. Callback 0xFA0 envía byte2 + int32 La/a.a (el argumento String se ignora en mode 2; no se escribe UTF). Se registra como cola tipada de eventos/avisos sin asignar producto o semántica comercial.


- **Vista de listas b0/y.Q(), sección 244, REA #440 original:** flags separan tres fuentes: B0→X:[La/a], D0→Y o Z:[La/e], C0→La/c.m. Outer -50/mode0 activa D0 y presenta La/e; outer -51 alimenta La/c.m, que C0 muestra con título Z/Y.Z. Se confirma que la cola La/c y la colección La/e son vistas separadas bajo el mismo controlador, no una sola lista. La/e y La/a mantienen propósito de dominio sin resolver.


- **La/e detalle, sección 245, REA #440 original:** b0/y.k(La/e) construye una ficha local: muestra f/h, valores l/k/i/j con etiquetas localizadas I2/J2/L2/M2/O2, texto m con R2 y copia b/d/e a b0/y.u0. No transmite datos; no se asigna significado comercial/estadístico a esos campos sin recuperar traducciones y consumidores.


- **La/c renderer, sección 246, REA #440 original:** a/c.b dibuja type0 como d + f multilínea compactada + i formateado/Z/Y.z3; type1 como d + j/k + N2 + i/Z/Y.z3; type2 como d + Z/Y.q3. El estilo visual h selecciona fuente por separado del type. Confirma que La/c.m es una cola de eventos tipados con plantillas distintas, no una lista de strings.


- **Outer +6 resource checks, sección 247, REA #440 original:** b0/y.p0 compara b0/e.h0 con Z/l.j y b0/e.i0 con Z/l.k para condicionar la presentación/disponibilidad del registro; b0/y.C suma i0+j0 y compara con un umbral, mostrando Z/Y.q4 si no alcanza. Los campos recibidos funcionan como valores de disponibilidad/requisito, compatibles con recursos/saldos, pero no se nombra moneda ni recurso sin recuperar las etiquetas.


- **Outer -43 (0xD5), sección 248, REA #440 original:** outbound K0 escribe tres signed bytes y solo agrega short si tercer byte == -1; se suprime cuando player.w==14. b0/l.Q0 envía variantes de 3 bytes por slot; b0/l.z encuentra primer t0 item con Z/q.b==6 y envía (0,1,-1,definitionId) con short, sujeto a guards y cooldown local 10 s. Inbound lee byte+byte+byte+UTF y abre diálogo b0/y.S con callbacks 0x7D4/0xFA5; 0x7D4 vuelve a enviar tres bytes (actionType 3 si c==0, si no 1; después b/a), 0xFA5 solo refresca UI. Solicitud/respuesta tienen formatos distintos.


- **Outer -44 (0xD4), sección 249, REA #440 original:** a0/a.n lee signed byte mode + unsigned byte slotCount, crea b0/e.x0[slot][item], textos M por slot (split newline), y N/O arrays en mode2. Cada Z/l referencia Z/q y tiene campos mode-specific: 0→j/k ints; 1→i long; 2→d short,j/k ints,o byte,g int,s byte,+UTF y extras; 3→p=true,n short,l int; 4→q UTF; 8→j/k/g ints. Todos tienen partCount unsigned con Z/o, flag t y opcional cuatro shorts u/v/w/x. Refresca pestañas/UI. Distinto del formato outer -100 aunque comparten x0/Z/l; request origen pendiente.


- **Outer -45 (0xD3), sección 250, REA #440 original:** prefijo signed byte subtype + int32 entityId + signed short baseValue. subtype20 lee byte,byte,short,byte→bool,byte y consume byte opcional; llama entity.h(base,bool,rawA,rawD,rawB,rawC). subtype21 crea Z/F principal y lista Z/F secundaria con byte type y valor byte o int32; llama entity.i(...). subtype0 lee dos listas (pares de bytes y pares int32+byte) y actualiza b0/u de escena y flags/timestamps de entidades para baseValue 0x2A–0x30. Subtypes1–8 cambian flags/estados, timestamps, L0 o v0 según entidad. No se asignan semánticas como stun/invisibilidad/cooldown sin rastrear consumidores.


- **Outer -46 (0xD2), sección 251, REA #440 original:** mode1/3 limpia La/b.f, lee signed short count y registros (short resourceId, UTF, int32, int32). Por cada ID no pendiente, La/b.a envía outer -62 (0xC2) con un único byte ID y añade La/b a la lista pending; duplicados actualizan b/d/e del objeto pendiente. La/b.c/b consultan solo pending, no caché completada. mode4 lee short + UTF en b0/e.Z.b/d. El handler de contenido/respuesta -62 sigue pendiente.


- **Outer -47 (0xD1), sección 252, REA #440 original:** signed-byte count; count0 limpia b0/y.X y asigna W0=Z/Y.y3; si no, lee La/a[] con int32 a (clan ID), UTF c (name), UTF d (slogan), short b (icon/profile ID), UTF f (Power), UTF i (leader name), unsigned byte g/h (member count/capacity) e int32 e (date/birthday). Activa vista B0 y refresca Q(). Los callbacks 0xFA0/-51 y 0xFA1/-50 reciben La/a y envían su campo a; véase §244.3 para el detalle de las vistas y las dos ramas de callbacks.


- **Outer -52 (0xCC), sección 253, REA #440 original:** signed-byte mode. mode0 lee La/e completo y agrega a b0/y.Z; mode1 lee signed-byte index y elimina; mode2 lee La/e y reemplaza por ID La/e.a, actualizando b0/e.a0 desde g si es ID local. A diferencia de outer -50, mode0 agrega a Z, no reemplaza Y.
- **Outer -53 (0xCB), sección 254, REA #440 original:** int32 profileId; -1 limpia el perfil de clan activo `b0/e.Z`, la cola La/c.m, las listas Y/Z y puede cerrar el panel. En otro caso actualiza el perfil La/a (ID, nombre, slogan, icon/profile short, Power, leader, miembros/capacidad, Level, Clan's Capsule y rol local), reemplaza Z con `La/a.g` registros La/e de miembros, y lee una cantidad unsigned-byte de notificaciones La/c mediante `a0/a.q`. La identidad del perfil como clan se confirma en §403; §401 corrige el opcode de -43 a -53 y §244.3 enlaza resultados de búsqueda -47 con el perfil activo.


- **Outer -62 (0xC2), sección 255, original REA workflow #440:** respuesta lee unsigned byte groupId + signed byte count; si count>0 y existe La/b pendiente para el ID, lee count signed shorts en La/b.c. Los IDs positivos se agregan como Strings a h0/h.d; el panel b0/I dibuja el primer short como miniatura y muestra nombre/counters del grupo. El handler no elimina el objeto de La/b.f; el manifiesto -46 siguiente limpia esa cola. Solicitud -62 envía un solo byte con ID truncado desde int.
- **Outer -67 (0xBD), sección 256, original REA workflow #440:** solicitud cliente envía int32 imageId. Respuesta lee int32 imageId + bloque LM/a.O: int32 length y una sola llamada DataInputStream.read(byte[]) (no readFully, no valida bytes recibidos); decodifica a bitmap en h0/h.c[imageId]. Para escala>1 persiste bytes como {scale}Small{id}2.5.0; caché local se intenta antes por /SmallImage/Small{id}.png o archivo privado {scale}Small{id}. -62 es índice de miniaturas; -67 es contenido de imagen.


- **Outer -66 (0xBE), sección 257, original REA workflow #440:** request H(short) from m/e constructor when /x{scale}/effectdata/{id}/data is absent; response reads short effectId + length-prefixed data block + signed byte dataMode + second length-prefixed image block. Applies to existing m/f in m/e.z; mode0 parses m/f.b(DataInputStream), nonzero parses m/f.e(mode,bytes); second block decodes bitmap m/f.a. Local aliases IDs 42–46 to path 106; IDs 101–199 use alternate local parser. m/f stores effect tables, sequences and atlas used by m/e renderer.
- **Outer -64 (0xC0), sección 258, original REA workflow #440:** int32 entityId + signed short effectKey; resolve local/remote entity, assign h2 and call m/e.a(entity). This clears effect slots 201–1999 and, for key in that range, creates an m/e instance in entity.V3; missing definition can trigger -66. Key30 with entity.f0 activates b0/l.x4.
- **Outer -65 (0xBF), sección 259, original REA workflow #440:** int32 entityId + signed byte transitionType. 0 no-op; local/remote paths differ. Types1/3 create Z/V transition object from current entity coordinates and add to global Z/V.u; type2 calls entity.I() (local also z1=50). Z/V has update/render lifecycle in b0/l and no destination coordinates in packet. Exact meanings of types unresolved.


- **Outer -70 (0xBA), sección 260, original REA workflow #440:** signed short dialogId + UTF bodyText + signed byte buttonMode. Crea modal m/b.I via m/b.c. Mode0 añade botón localizado c1/callback1001 (cerrar). Mode1 añade UTF actionUri + UTF actionLabel, botón que ejecuta ACTION_VIEW con ese URI y termina MainActivity (callback1000), más botón cerrar callback1001. El cliente no filtra dominios/URI schemes en ese handler.
- **Outer -68/-69 (0xBC/0xBB), sección 261, original REA workflow #440:** cada uno lee un signed short: -68→b0/e.U0 (int), -69→b0/e.t3 (short). b0/y muestra barra solo si t3>0; ancho = width(J2)×U0/t3 y etiqueta Z/Y.R4. Se documenta como numerador/denominador de progreso, significado de dominio sin resolver.


- **Outer +112 (0x70), sección 262, original REA workflow #440:** signed byte subcommand. 0→signed short `b0/y.f2` + UTF `b0/y.e2`; su consumo UI en `b0/y.q0()` (D=0/E=2) está documentado en Sección 20. 1→signed byte groupCount; por grupo UTF heading dividido en 1/2 columnas, signed-byte itemCount y filas (signed short rowKey + UTF rowText); guarda en `b0/e.y0`, `z0`, `b0/y.W1`, página `P[25]` y refresca `l1/n1` (ruta de modo 1 reservada por Sección 19).
- **Outer +94 (0x5E), sección 263, original REA workflow #440:** un modified UTF; añade texto general al feed mundial mediante b0/q.a(type0,text). Deduplica si coincide con el último, cuando hay >10 elimina los primeros 5, crea registro Lb0/p sin entidad y posiciona el primer mensaje respecto al jugador local. No es modal -70 ni chat atribuido a emisor.


- **Outer +92 (0x5C), sección 264, original REA workflow #440:** dos modified UTF (senderName y texto decodificado); refresca UI si la escena es b0/l.W0. Si senderName está vacío, agrega el texto al feed E2, la misma ruta type0 usada por outer +94. Si no está vacío, lee int32 senderEntityId + cinco signed shorts (e2,d2,g2,h2,f2) + signed byte relationFlag; crea b0/e auxiliar no registrado en D1, llama b0/H.a() y agrega a F2 como tipo 3 mediante b0/q.b. relationFlag==0 se convierte en true. Z/j crea registro b0/p con timestamp/anchura y puede insertarlo en el overlay flotante c0.a0 (máximo 20); si el panel F2 está abierto en estado 8, refresca b0/y.P(). No se etiqueta como whisper/PM sin evidencia de navegación.

- **Outer +90 (0x5A), sección 265, original REA workflow #440:** unsigned-byte slotIndex → b0/l.O1.v0 Z/l; consume int32 + signed byte sin guardarlos; reemplaza Z/l.c por vector nuevo y lee Z/o consecutivos (signed short type + int32 value) hasta type=-1 o excepción. Tipos 22/23 multiplican el valor por 1000 y se remapean a 6/7. Z/l.a() clona los Z/o del vector; no se ha hallado consumidor externo ni semántica de los subregistros.

- **Outer +54 (0x36), sección 266, original REA workflow #440:** int32 entityId + unsigned-byte actionIndex. Resuelve entidad, toma Z/M desde b0/l.u1 y llama entity.G0(Z/M,0/1) según bit 0x02 del mapa en sus coordenadas. Luego lee hasta diez signed-byte índices en b0/l.G1, asocia b0/u a entity.L0, ajusta entity.x comparando p con primer objeto.j y limpia I0. G0 conecta con el valor U0 de la barra de progreso; semántica Z/M aún no resuelta.


- **Outer +50 (0x32), sección 267, original REA workflow #440 (precisión UI en Sección 18):** signed-byte count; reemplaza P2 con registros (signed short id, UTF título, UTF cuerpo). `LM/a.D` recibe la clave lógica `String(id)` y devuelve el primer byte o -1; `LM/a.C/Y` añaden internamente `2.5.0` al nombre del archivo privado. `d` representa lectura local. D=23 dibuja la lista de títulos; al seleccionar, `o1` marca `d=true`, escribe byte 1 mediante `LM/a.Z(1,String(id))` y abre D=24, que muestra el cuerpo dividido en líneas. El short ID se usa como clave local y no se dibuja en esas dos vistas. No se observa paquete de confirmación de lectura.

- **Outer +27 (0x1B), sección 268, original REA workflow #440:** UTF inicial descartado + signed-byte optionCount + pares (UTF label, signed short optionValue); presenta menú b0/t.e. Callback 0x15AF3 devuelve outer +27 con solo el signed short optionValue, no el índice visual.


- **Outer +20 (0x14), sección 269, original REA workflow #440:** signed-byte mode (solo 0 continúa) + subtype. subtype0 lee short, UTF, UTF, int32, short, byte y crea LZ/k en b0/l.i4; subtype1 lee dos int32 y actualiza c/d; subtype2 lee byte status, limpia LZ/k y crea panel Z/h vía b0/l.l; subtype4 actualiza dos bytes; subtype5 short + timestamp. Contexto de interacción sin nombre de dominio resuelto.
- **Outer +29 (0x1D), sección 270, original REA workflow #440:** signed-byte count; reemplaza arrays n/o/p/q/r/s/t/u. Cada fila lee cuatro signed bytes y un signed-byte hasExtra; si ==1 lee UTF t + int32 r + UTF u + int32 s. Refresca pantalla local D=3, cuyo título/render se confirma como “Notification” (Z/Y.J1, b0/y.w0). Los campos individuales siguen sin semántica de dominio probada.
- **Outer +43 (0x2B), sección 271, original REA workflow #440:** signed short → local player q0.h; if H0/Z/z exists, calls Z/z.k1() to clear k2/j2 across H1; attempts two signed shorts → A1/B1. q0.h is rendered as h/b[10] when q0.a==10. A1/B1 are read by entity renderer b0/e.c0, compared with p/q to draw a directional edge arrow or nearby marker (sprites q3/c2); they do not mutate p/q. Global f0/a.N=50 is decremented by the update loop.

- **Outer +24 (0x18), sección 306, original REA workflow #440:** subcommand signed byte. 0 reads short into local player p4 and refreshes h0/c overlay; 2 reads entityId int32 + lifetime signed byte + bannerId short, loads/caches banner_{id} via m/l and maps entityId→bannerId,lifetime; entity renderer creates Lm/e at p,c3+73 and expires at now+lifetime*1000. 3 reads small imageId short, calls h0/h.a and sets m/a.O used by map renderer b0/J (may trigger -67). 4 reads UTF into r0 announcement queue, rendered as c1 overlay. 5 has modes 0–4 for progress/timer/list fields p4/q4/s4/r4/t4/u4/v4/y4/z4; mode3 sends +24 [5,3] and clears timer state. Do not merge subcommands into one payload schema.


- **Outer -74 (0xB6), sección 272, original REA workflow #440:** cliente mode1 inicia actualización; servidor mode0 envía int32 ResVersion y compara con archivo privado ResVersion UTF-8; servidor mode2 envía UTF path + int32 length + bytes (una sola read, no readFully), cliente guarda basename prefijado por escala y actualiza porcentaje; servidor mode3 envía int32 newVersion, cliente persiste ResVersion y responde mode3. La versión solo se confirma al finalizar; en modo local LM/a.m 3/5 hay sleep artificial length/100 ms.
- **Outer -57 (0xC7), sección 273:** UTF message + int32 x + int32 y; abre diálogo de dos botones g1/h1 con callbacks 0x2EE2/0x2EE3 y objeto La/d(x,y). Efecto de callbacks pendiente.
- **Outer -14 (0xF2), sección 274:** int32 entityId + cuatro signed shorts; crea Z/m desde posición inicial, posición actual de entidad y parámetros adicionales, agrega a E1. Z/m se actualiza y dibuja hasta condición terminal; no es spawn ni movimiento -3.
- **Outer -112 (0x90), sección 275:** signed-byte mode0→signed-byte índice de b0/u y j() (a=false); mode1→signed-byte índice + signed short y A(short) (a=true,b=value). Actualiza objeto de escena existente.


- **Outer -94 (0xA2), sección 276:** opcionalmente signed short skillKey + int32 remainingTime; busca Z/K en player.m0 y ajusta f = now - (duration - remainingTime) si remainingTime < duration. Sin contador ni entidad; sincroniza cooldown de slot local existente.
- **Outer -99 (0x9D), sección 277:** mode byte0 + unsigned-byte count; reemplaza y.g0 con registros entityId int32 + cinco shorts e2/d2/g2/f2/h2 + UTF name + UTF text + boolean; cada registro b0/p lleva entidad auxiliar y flag. UI Y0/n1; no registra spawns.
- **Outer -98 (0x9E), sección 278:** signed-byte mode0 + UTF bodyText + UTF actionData; diálogo dos botones g1/h1 con callbacks 0xD8E4D/0xD8E4C.
- **Outer -97 (0x9F), sección 279:** un int32 ampliado a long b0/e.S; UI lo muestra con etiqueta D1 y formatter de separadores de miles.
- **Outer -96 (0xA0), sección 280:** signed-byte mode + UTF title + signed-byte count; reemplaza y.f0 con Z/W: int32 h/g, cuatro signed shorts a–d, UTF e/f/i; refresca m1(mode)/n1.


- **Outer -95 (0xA1), sección 281, original REA workflow #440:** signed-byte mode 0/1/2/3/5/6/7. mode0 int32 entityId + short objectType + int64 timeValue: crea/adjunta b0/u en entidad local/remota (local añade efecto m/e ID18 y G0=30); mode1 int32 entityId + signed-byte objectIndex enlaza b0/u existente; mode2 int32 entityId + int32 objectIndex + dos longs actualiza timeA/timeB y muestra texto; mode3 entityId + actionIndex + objectIndex + dos longs, llama G0(Z/M) según bit mapa 0x02 y reasigna E0; mode5 llama b0/u.C; mode6/7 limpian asociación y remueven G1 por ID. No se asigna etiqueta montura/vehículo/mascota sin prueba.

- **Z/h + Z/f, sección 303, original REA workflow #440:** cuatro buckets estáticos a/b/c/d seleccionados por Z/h.r; renderer b0/l.d dibuja a, luego c/b y finalmente d; update b0/l.g avanza los cuatro mediante Z/f.f. Z/f incrementa ticks, actualiza según Z/h.f, marca G al completar tiempo/frames/contador y elimina; Z/f.e limpia un bucket completo. Z/h mantiene modo f, variante g, capa r, timestamps/duración, entidad opcional I, geometría Z/t y arrays de recursos.
- **Outer -45 subtype20 → b0/e.h, sección 304, original REA workflow #440:** guarda estado local q4/s4/u4/r4/t4/x y para baseValue 24/25/26 crea pares Z/h modes 18/21, 19/22, 20/23 en buckets 3/1. b0/l.m clona entidad y ajusta x ±15 según modo si v0 contiene definición Z/q.a=0x4F1. rawD llega a Z/h.e y rawC a Z/h.E; arrays v4/w4/x4 se preparan cuando t4=1/2/4.

- **b0/e.O0 → j, sección 305, original REA workflow #440:** q4 habilita la secuencia y s4 actúa como deadline; O0 desactiva por timeout o estado w=3/5 y llama j(). j() consume v4/w4/x4 según z4=0/1/2, asigna bytes a g0, puede desplazar q=-3, puede probar movimiento horizontal p−x contra b0/J.p, llama i(2,...) al vencer B4, y termina q4 en fase 2. Los arrays son generados por b0/e.h desde outer -45/20, no recibidos directamente por red.


- **Outer -93 (0xA3), sección 282:** signed short count + count signed bytes en h0/a.r; tabla de expected byte-residue por resourceId. h0/a valida caché con fileLength %127; si falla intenta asset alternativo y puede enviar -32 con short ID. No es hash criptográfico.
- **Outer -92 (0xA4), sección 283:** signed byte newClientType; si existe ResVersion, LM/a.e elimina archivos privados excepto 2.5.0, svselect, acc, pass y check; después guarda clienttype y lastZoomlevel. Si no existe ResVersion muestra Z/Y.C2.
- **Outer -91 (0xA5), sección 284:** signed-byte count + pares UTF/UTF; reemplaza b0/y.K y L, refresca g1/n1.
- **Outer -90 (0xA6), sección 285:** signed byte mode + int32 entityId; mode -1 limpia d/v3, otro mode lee tres shorts e2/g2/f2 + byte v3 y activa d. Llama m/e.a; si f0 true reconcilia flags A4/B4 con slots locales de definiciones 17/193.
- **Outer -32 (0xE0), sección 286:** inbound lee int64 newValue y actualiza b0/e.K, mostrando delta positivo + etiqueta O4. Outbound a0/b.F(short) envía resourceId para cargar ciertos recursos. Formatos direccionales distintos; no se empareja respuesta de recurso.


- **Outer -87 (0xA9), sección 287:** signed byte Z1 + seis bloques int32 length + bytes: NR_dart, NR_arrow, NR_effect, NR_image, NR_part, NR_skill; cada bloque LM/a.P usa una sola read() (no readFully). Guarda NRdataVersion como byte Z1 y elimina NRdata.
- **Outer -88 (0xA8), sección 288:** sin payload; llama f0/a.j y b0/E.f para refrescar pantalla de recursos.
- **Outer -84 (0xAC), sección 289:** unsigned-byte índice en G1 + int64 totalValue → b0/u.i, denominador de barra h×100/i.
- **Outer -82 (0xAE), sección 290:** signed-byte groupCount; por grupo signed-byte ruleCount; cada regla int32 flagMask + signed-byte tileCount + bytes tileValues. Recorre b0/J.g y OR-ea flagMask en b0/J.h cuando el valor de tile coincide.
- **Outer -81 (0xAF), sección 291:** selector de inventario/combinar D=12. Mode0 recibe dos UTF a c1/d1 y abre X0(); las pestañas estáticas son “Menggabungkan”/“Inventaris”. Mode1 reemplaza u por objetos Z/l de t0[] identificados mediante signed-byte slotKeys. Modes2–8 actualizan v1, U1/S1 y z0(0..4), con una cola final de shorts que ajusta x1/y1 y busca una entidad H1 por k5.a. En D=12, callbacks 0x1770/1771 agregan/quitan objetos de u; w() envía -81/1 con count + slotKeys. Separado de D=13/outer -86/2,/4. Sin inferir resultado/validación server-side.


- **Outer -80 (0xB0), sección 292:** signed-byte mode. mode0 reemplaza y.c0 con count unsigned-byte registros (int32 entityId + cinco shorts + UTF name + boolean + UTF text) como b0/p; mode3 actualiza boolean por entityId; mode2 elimina por entityId. Diferente de -99/y.g0.
- **Outer -79 (0xB1), sección 293:** consume int32 no guardado; si y.l0 existe, lee int64→entity.m y UTF→entity.W0.
- **Outer -86 (0xAA), sección 294:** signed-byte mode0 + int32 entityId abre diálogo entity.X+Z/Y.s4 con callbacks 0x2B6A/0x07D9; mode1 + int32 entityId abre ficha D=13 mediante b0/y.c1(entity).
- **Outer -85 (0xAB), sección 295:** signed-byte mode0 lee unsigned-short imageLength + bytes (una read no fully), decodifica b0/l.j3, asigna r0="-----", UTF l0, crea q0 y b0/u v, limpia h0/k.c. mode1 Z/w.m=true; mode2 Z/w.h=true y h0/k.c=b0/l.j.


- **Outer -83 (0xAD), sección 296, original REA workflow #440:** signed-byte mode0 lee short targetRegionX + short consumido + unsigned-byte targetRegionY + int32 targetEntityId + UTF consumido + dos shorts d0/e0 + signed byte U==(value==1). Guarda f0/g0. Si ID local, cierra panel y llama i(true), que activa flags y crea efecto m/e ID20; si región ya coincide llama i(false), si no y zoom>1 llama C(). mode1 compara J.q/s con f0/g0; si coincide llama P() para limpiar transición, si no limpia T/U. Handshake regional sin mapa/spawn nuevo.


- **Outer -37 (0xDB), sección 297:** signed-byte mode0; player.e2 short, recalcula x0/y0; unsigned-byte count reemplaza v0. Cada slot short definitionId (-1 null), Z/q, int32 quantity, dos UTF consumidos, unsigned-byte Z/o count + atributos, slot f; categorías q.b 0/2 actualizan g2/f2. Lista separada de t0.
- **Outer -36 (0xDC), sección 298:** signed-byte mode0 reemplaza t0 con unsigned-byte count y registros Z/l (short defId, int32 quantity, dos UTF consumidos, slot f, unsigned-byte Z/o count/atributos); calcula r, t1 y flags A4/B4 para defs 17/193. mode2 lee signed-byte slot + int32 newQuantity, ajusta t1, elimina slot si 0 y recalcula flags.
- **Outer -35 (0xDD), sección 299:** snapshot de player.h0 int64, i0 int32, L int64, K int64, j0 int32; deriva strings a/b/c desde h0/i0/j0. -34 y -32 actualizan L/K individualmente.
- **Outer -34 (0xDE), sección 300:** int64 newL; si supera oldL y B0!=6, muestra delta + etiqueta N4 en el mundo. K tiene ruta separada -32 y etiqueta O4.


- **Outer -31 (0xE1), sección 301, original REA workflow #440:** int32 entityId; si existe en D1, lee int32 entityClass→Y, activa w3 si -100, parsea cuerpo completo con a0/a.p y trailing short/byte/short d4/h4/p4, luego m/e.a(entity). Si no existe, no crea objeto ni procesa el resto. Distinto del spawn -5 y del movimiento -3.


- **Outer -100 (0x9C), sección 302, original REA workflow #440:** a0/b.U mode0→short+byte+int+int; mode1/2/5→short; mode3→short+byte+int; mode4→byte+byte. Callbacks de Z/l seleccionado: 0x271E→mode1, 0x271F→mode2, 0x2720/2721→mode3 con Z/l.j/k, 0x2722→mode5; 0x2AF8/2AF9→mode0 con Z/l.d/m y valores adicionales. mode4 se usa por navegación o1 con índices locales. Respuesta inbound -100 tiene parser separado.

- **Outer -30 subcommand 0x3E, sección 307, original REA workflow #440:** prefijo signed short skillKey + signed byte mode. mode0 lee short y actualiza Z/K.m del objeto m0 cuyo Z/K.b coincide; mode1 lee signed byte y precarga 20 recursos `Skills_{Z/N.a}_{level}_{0..19}` mediante m/l; mode2 consulta Z/O.a(skillKey), reemplaza la habilidad coincidente en m0/n0/W2/V2/p0 y agrega a E2 “Kamu baru saja mengupgrade [skill] ke [level]”. Distinguir Z/K.b (short skillKey) de Z/N.a (byte definitionId).
- **Outer -28 subcommand 7, sección 308, original REA workflow #440:** carga versionada del catálogo Z/N. Lee versión byte b2, grupos LE/h y categorías LG/y con Z/N[]; cada Z/N tiene ID byte, nombre UTF, bytes c/d/e, short f, plantilla UTF i, descripción dividida en g y niveles Z/K[]. Cada Z/K contiene short skillKey b, backref Z/N, byte nivel c, long d, short i, int e, shorts g/h, byte consumido, short k, short consumido y UTF l; se indexa en Z/O por Short(skillKey). Persiste bytes como NRskill y versión como NRskillVersion; distinto de NR_skill con guion bajo.

- **Z/K runtime/cooldown, sección 309, original REA workflow #440:** e es duración en ms (Z/K.a() la formatea a segundos), f es timestamp; gate local calcula now−f y bloquea si <e, poniendo j=false. Outer -94 (sección276) recibe remainingTime y reconstruye f=now−(e−remainingTime), por lo que sincroniza el temporizador sin modificar e. La ficha b0/y muestra nivel c/max N.c, coste KI i, duración e en segundos, requisitos d y plantilla N.i con # sustituido por k.

- **Outer -28 subcommand20, sección 310, original REA workflow #440:** lee cinco signed bytes: versiones NRdata/NRmap/NRskill/NRitem + un byte extra desconocido. Compara d2/e2/f2/g2 con Z1/a2/b2/c2; en mismatch envía NRdata outer -87 vacío, NRmap outer -28/[6], NRskill outer -28/[7], NRitem outer -28/[8]. Si coincide y V0 permite, carga NRmap, NRskill y NRitem0/1/100/101 desde caché. V0 es gate compartido.
- **Outer -28 subcommand8, sección 311, original REA workflow #440:** respuesta usa a0/a.h(stream,false) para parsear definiciones Z/q (signed short count; por registro ID short, dos signed bytes, dos UTF decodificados, dos shorts, boolean e int32) y actualizar Z/r en memoria. H0() solicita outer -28/[8] al detectar diferencia de NRitemVersion; esta rama no guarda directamente el payload en NRitem0/1/100/101.

- **NRmap catálogo, sección 312, original REA workflow #440:** parser a0/a.b lee versión signed byte a2; signed-short count de nombres UTF en b0/J.B; signed-byte count de definiciones Z/A (ID índice, UTF b, tres shorts c/d/e, matriz de strings f[][] con counts signed byte); signed-short count de Z/x (byte c, UTF e, int64 d, bytes a/b/g). Z/A se adjunta a Z/z.k5 y decodifica su nombre al instanciar; Z/x.r0 es consultado por b0/u y su campo f es caché local Lm/f. Outer -28/[6] persiste el cuerpo completo en NRmap y versión en NRmapVersion. Es catálogo distinto del grid activo b0/J.g/h.

- **NR_skill (underscore), sección 313, original REA workflow #440:** b0/l.z0 carga short count y registros Z/M indexados por ID; cada Z/M tiene escala b y dos arrays de frames Z/L (c/d). Cada Z/L lee byte a + doce shorts b–m. b0/e.H0 selecciona c o d según E2; e1 usa l2 y campos b/e/h como IDs de wrappers y l/m como offsets. k>=100 activa Z/E con Z/d indexado por k−100. Distinto del catálogo NRskill sin underscore.
- **Z/E, sección 314, original REA workflow #440:** e1 crea Z/E cuando Z/L.k>=100; Z/E combina entidad, atlas Z/M y definición NR_dart Z/d. b() genera/actualiza Lm/p desde Z/d y el objetivo; renderer dibuja segmentos y frame angular; a() limpia z2/A2/B2/C2 y llama L0 al terminar.

- **NR_effect, sección 315, original REA workflow #440:** b0/l.x0 carga short count; por wrapper consume short no retenido + signed-byte frameCount; cada Z/e lee signed short c (sprite ID) + signed bytes a/b (offsets x/y). Guarda b0/l.y1:La0/b[]. b0/e.e1 selecciona hasta tres wrappers con Z/L.b/e/h, los asigna a v2/w2/x2 y reinicia contadores; renderer dibuja cada Z/e.c con offsets a/b sobre p/q. Distinto de NR_skill (atlas Z/M/Z/L), NR_dart (Z/d para Z/E) y NRskill sin underscore (catálogo Z/N/Z/K).

- **NR_dart/Z/d, sección 316, original REA workflow #440:** b0/l.w0 lee signed-short count; por registro consume short descartado, short h, short i×256, short g, cuatro arrays short c/d/e/f y dos matrices short a/b con row/column counts signed short. Z/E usa h y c para componentes Lm/p; b0/e y m/n consumen arrays/matrices, i escalado y g en rama aleatoria. Es la definición que selecciona Z/L.k−100, distinta de NR_effect/NR_skill/NRskill.

- **Lm/n proyectil NR_dart, sección 317, original REA workflow #440:** constructor c(x,y,hpDelta,kiDelta,actor,dartIndex) registra en Lm/d.b y usa b0/l.w1[dartIndex]. Sigue al actor con ángulo suavizado, velocidad desde Z/d.i que aumenta 0x400/tick hasta0x2000, componentes fixed-point y límite de vida dependiente de b0/J.q. Al terminar: o=-1 no aplica callback; o=-100 llama m/o.d(80); otros valores llaman actor.z(n,o,true,false), que resta n de L (HP) y o de K (KI), limita a cero y muestra números flotantes; luego o!=−1 llama m/o.d(81). Renderer usa Z/d arrays/matrices y g como threshold aleatorio.

- **Outer -30 subcommands 5/6, sección 318, original REA workflow #440:** cada rama lee un int64 absoluto y actualiza L=HP (5) o K=KI (6); calcula localmente +/− delta y lo dibuja con N4=HP/O4=KI. En incremento, si el objeto activo Z/z tiene ID 0x138B (HP) o 0x1389 (KI), crea Lm/n desde (Z/z.h+15 si b==1, Z/z.e+10), con hpDelta=kiDelta=-1 y NR_dart index29; por sentinelas es visual y no vuelve a aplicar recurso.

- **b0/u/b0/d/b0/c → Lm/n, sección 319, original REA workflow #440:** b0/u.D crea Lm/n con (-100,-100), dart25; al terminar reproduce overlays NR_effect 80/81 mediante Lm/o, no un callback de estado; b0/u.F usa E/F como deltas HP/KI y Z/x.g como NR_dart index. Helpers b0/d.F y b0/c.F recorren arrays de entidades + long HP deltas y crean Lm/n dart24 con KI=0. Confirma Z/x.g como índice NR_dart y enlaza NRmap→Z/x→scene objects→projectile→HP/KI.

- **Lm/o overlays, sección 320, original REA workflow #440:** m/o.d/f crea instancia anclada a entidad/objeto con wrapper b0/l.y1[id−1], repeatCount en short m; b() avanza frames Z/e y repite hasta m=0; a() dibuja Z/e.c con offsets a/b. Los IDs 80/81 reproducen wrappers NR_effect y se disparan al finalizar Lm/n con o=-100.


- **Runtime effect scheduler, section 321, original APK REA workflow #440:** abstract `m/d` owns six vectors a–f and abstract update/draw methods. Concrete registrations: `m/g`→a; `m/b`, `m/n`, `m/o`→b. World update `b0/l.g()` drains c as deferred removals from b, then updates b,d,e,f,a. World renderer `b0/l.d()` draws f,b (skipping m/b), conditional e, then d; UI renderer `b0/y.T()` draws a. `b0/l.A0()` clears a,b,d,e,f but not c in its explicit clear list. Other secondary loops exist in `b0/B`, `h0/d`, and `g0/e`. Bucket purposes c–f and their possible indirect producers remain bounded unknowns; do not model local frame/update loops as server packets.


- **m/g timed UI sprite sequence, section 322, original APK REA #440:** `m/g.c(effectId,x,y)` resolves `b0/l.y1[effectId−1]`, stores fixed coordinates, repeats twice, and registers in bucket `m/d.a`. Each update advances one frame; after two complete wrapper passes it removes itself. Renderer draws current `Z/e.c` sprite at x/y plus offsets a/b, with a client draw-budget gate `b0/l.R2 < 8`. Local UI timer `b0/y.p1()` spawns wrapper indexes 132 and 114 on its 20-tick cadence at `(x1,y1)` and `(x1,y1+20)`; no packet is sent by this local animation path. Exact visual meaning of those wrapper IDs remains unresolved.


- **Outer -59 (0xC5), sections 323/327, original APK REA #440:** inbound: signed byte mode + int32 entityId + second int32 consumed/discarded + UTF text; only existing entities and modes 3/4 create a Z/H modal. Callback 0x7d0 sends outbound -59 `[1,3,entityId]`; callback 0x7d5 sends `[1,4,entityId]`; 0x7d9 dismisses locally with no packet. Outbound schema is two bytes + int32, distinct from inbound; meaning of action bytes 3/4 and ignored inbound int32 remain unknown.


- **Outer +38 (0x26), section 324, original APK REA #440:** signed short definitionKey + UTF text decoded via b0/C.c. Scans H1 comparing Z/z.k5.a; matching entity is passed to m/b.f. If none matches, constructs a temporary Z/z from local E2 configuration, optionally reads one short into C0, and passes it to m/b.f. This is a local text-presentation route, not an entity spawn or global chat.
- **Outer -60 (0xC4), section 325, original APK REA #440:** int32 actorId; local-vs-remote actor changes parsing. Remote path resolves entity, applies a Z/M animation from unsigned-byte u1 index, then reads signed-byte targetCount + int32 target IDs and stores resolved targets. Local path consumes two signed bytes + int32 target selector instead. Both then read signed-byte updateMode; if 1, read impactMode byte + targetId int32 and optionally int64 value + two booleans. impactMode 0 calls entity.z(value,0,true,false), which applies an HP delta. Preserve branch-dependent layout and early returns; several modes remain unknown.


- **Outbound outer +21 (0x15), section 326, original APK REA #440:** `a0/b.i0(value)` writes exactly one signed byte. Three observed call paths: outer -60 target-resolution sends -1 once under c3/a3/b3 guards; `b0/y.o1()` sends UI selection index x0 when D==5; `Z/c.d()` sends a callback byte when map-state J.s!=0. A separate D==7 UI branch sends outer -91, not +21. Shared wire shape is confirmed; meanings of the byte values and server responses remain unknown.


- **Outer -59 callback round-trip, section 327, original APK REA #440:** callback 0x7d0 sends outer -59 payload `[byte 1, byte 3, int32 entityId]`; callback 0x7d5 sends `[byte 1, byte 4, int32 entityId]`; callback 0x7d9 clears the modal locally without a packet. Inbound -59 remains `mode byte + entityId int32 + consumed int32 + UTF text`; outbound -59 is a different schema. Directional asymmetry is confirmed; business meanings of action bytes 3/4 remain unknown.


- **m/b multiline presentation, section 328, original APK REA #440:** `m/b.d` wraps text to a screen-dependent width and registers an instance in manager bucket b. `m/b.f` splits newline-delimited text, stores page state, and adds a `Z/c` button callback 0x1f40. That callback explicitly advances to the next line/page; 0x1f40 is not a timeout. Completion clears popup references and may display deferred text. Callback 0x3e9 closes/clears the popup; 0x3e8 is a separate external URL/activity action. The server supplies text/association, not one packet per page.


- **Outer -124 (0x84), section 329:** two signed control bytes `mode,block`. Block 0 applies entity relation/visual state: optional int32 cleanup ID when mode=1, then unsigned event byte + int32 entity ID; event 0x20 links two entities and draws a relation line, 0x21/0x27/0x28/0x29 toggle distinct timed effects, 0x07 toggles local `O3` which gates an entity action method. Block 1 applies event byte + signed object slot; 0x20 links an existing scene object to an entity, while 0x28/0x29 toggle object flags. The mode=1 and reset branches are distinct; do not merge `q0()` and `r0()`.
- **Outer -125 (0x83), section 330:** inbound server form: UTF title + signed-byte count + repeated [UTF field caption, signed-byte input state]. Wire input states 0/1/2 map to internal widget states 1/0/2; internal state 2 masks entered characters. On valid submission, outbound same outer ID contains [signed-byte count, repeated UTF user-entered values]. Directional payloads are asymmetric; exact form purpose unknown.
- **Outer -126 (0x82), section 331:** signed-byte mode. Mode 1 consumes an additional byte and two UTF strings; first UTF is parsed character-by-character as decimal short codes into parallel animated progress arrays, second UTF is retained for completion display. Mode 0 reads one UTF and wraps/draws it as a text block. Exact business meaning of progress codes remains unknown.
- **Outer -123 (0x85), section 332:** int32 entity ID + signed byte, when entity exists; byte updates field `P3`, initialized to 100 and used by entity rendering as a percentage-like meter fill. Not the HP/KI packet family.
- **Outer -122 (0x86), section 333:** signed-short definition key matched against existing `Z/z` instances in `b0/l.H1`; signed-byte count + signed-short sprite sequence; then signed byte sequence index + int32 formatted value. Updates the existing instance's sprite animation and nearby numeric text; not a spawn packet.
- **Outer -119 (0x89), section 334:** one int32 stored in local entity field `l`; a `b0/y` screen renders it as `Top N`. Exact ranking statistic unknown.
- **Outer -117 (0x8B), section 335:** one signed byte resets map-screen animation counter `R0` and updates `P0`; value 100 enables `Q0`, value 101 enables static `Z/z.t5`. In map state 120, `P0/100` drives a progress-like bar and `Q0` a timed effect sequence.
- **Outer -116 (0x8C), section 336:** one signed byte sets global `b0/l.b3 = (value == 1)`, consumed by multiple world/UI option and update branches; semantic label unresolved.
- **Outer -115 (0x8D), section 337:** UTF label + three signed shorts; updates local HUD fields `H1/I1/J1/K1`. Renderer shows `H1:I1/J1` with ratio-based bar fill, and `K1` decrements every second. Local-player HUD widget, not a remote entity label.


- **Outer +125 (0x7D), section 338:** inbound signed byte actionCode + int32 entityId resolves local/remote entity and calls `b0/e.z0`. Codes 4/5 cause local-only outbound +125 containing just the byte and enqueue effect 0x22; code 6 enqueues effect 0x26. All codes set `I3`, reset `J3`; code 1 disables recurring effect 0x72 while other values allow it. Inbound and outbound schemas differ.
- **Outer +124 (0x7C), section 339:** signed short definition key + UTF text; matches an existing `Z/z` in `b0/l.H1`, appends text to that entity's `Z/j` bubble manager, and world renderer anchors bubble at entity coordinates. No new entity is created.
- **Outer +123 (0x7B), section 340:** int32 entity ID + two signed shorts target X/Y + signed byte mode. Resolves an entity, schedules transition effect 110 if mode=0 else 173, and queues one-tick relocation via `D0`; next update assigns absolute p/q, resets movement state, applies local-player D1/E1/N1/M3 changes only for mode 1, draws effect 173 or 60, and checks destination tile bit 2 to set w=1/4.
- **Outer +122 (0x7A), section 341:** one signed short; begins a one-second-tick countdown in `h0/d.K`. At zero the login screen's `h0/d.j()` checks saved account/password preferences: with usable saved credentials it calls the existing outer -29 login serializer; otherwise it enters the local field/focus path. Not a token/session payload.
- **Outer +121 (0x79), section 342:** two modified UTF strings are read and discarded by this case; no state mutation or visible UI call is made in the inspected handler.
- **Outer +102 (0x66), section 343:** signed subtype multiplexes existing `b0/u` scene controllers in `b0/l.G1`: 0/1/2 and 6 update/reset `b0/c`; 3/5 update and 4 reset `b0/a`; 7 sets a short-valued `b0/a` state. Subtypes 10–23 enter `M/a.M`, require a `b0/x` boss object at a signed-byte G1 index, then support position/phase commands. 11–20 store arrays of entity IDs + int64 values; table-driven boss phase execution later calls `entity.z(value,0,false,false)` for targets (subtracting HP) and enqueues effect overlays. Subtype 10 supplies target coordinates, 21 sets target coordinates/state, 23 resets mode; 22 has no dedicated branch.
- **Outer +101 (0x65), section 344:** signed subtype targets first `b0/d` scene controller in G1. Modes 0/1/2 read entity ID + int64 arrays and set controller state; mode 4 also applies each value as an entity HP delta through `z(value,0,false,false)`; mode 2 loads local `effectdata/100` and reads two shorts; mode7 enables a flag, mode8 sets two position fields, mode9 enters controller state4 with two shorts. Exact localized scene-object meaning unknown.
- **Outer +100 (0x64), section 345:** signed byte selector (0=`local.v0[]`, 1=`local.t0[]`) + signed byte slot + signed short definition key. Except key -1 (no update), mutates an existing `Z/l` slot: resolve `Z/q`, read int32 `g`, consume two UTFs, then optionally parse count-prefixed `Z/o[]` parts. Array categories remain unnamed; this is not proven inventory/equipment.


- **Outer +113 (0x71), section 346:** reads six fields (two signed bytes followed by four signed shorts) and constructs a standalone Lm/e effect, registering it in Lm/c. Each field is passed through to the constructor in order. Primitive read failures are caught separately, so a partial/defaulted effect may still be constructed. No actor ID is present.
- **Outer +114 (0x72), section 347:** MainActivity.b reads modified UTF product ID, consumes two signed bytes, then calls InapV3.consumePurchase(productId). This is a local billing-consumption callback, not evidence of the server validation/receipt flow.
- **Outer +93 (0x5D), section 348:** one modified UTF string -> b0/C.c decoding -> append to b0/l.d4 scrolling world/system-text queue. Leading ! is stripped and toggles b0/l.D0. Render path scrolls and removes queue entries. Distinct from +124 actor bubble and +38 paginated dialogue.
- **Outer +48 (0x30), section 349:** one signed byte is assigned to in-memory selected-server index b0/E.B through b0/E.k(value,false), then the client resets screen state, closes the g0/b connection wrapper, refreshes UI, and sets b0/E.y. It does not carry host/port or persist svselect in this call.
- **Outer +31 (0x1F), section 350:** int32 entity ID + signed-byte operation. Operation 1 reads signed-short marker key + signed-byte descriptor state; if positive, signed-byte array count + signed-byte elements + two signed shorts, then replaces entity.k with b0/z. The actor update/render paths animate and draw the definition-backed marker. Other operation values clear the descriptor after a short effect; no further tail is read.
- **Outer +52 (0x34), section 351:** signed-byte mode. Mode1: int32 actorId, set resolved entity M2=true and read two coordinate shorts; M2 gates normal update/render. Mode0: int32 actorId, clear M2. Mode2: int32 actorId + int32 targetId, cast actor to b0/s and call k1 (effect 0x69 plus target reference). Mode3: signed byte updates global b0/l.f4. Payload depends on mode.
- **Outer +51 (0x33), section 352:** special b0/s actor ID + signed-byte phase + target X/Y shorts + signed-byte count + repeated [int32 targetEntityId, int64 value]. Resolves ordered target/value arrays and passes them to l1. Actor's phase/animation path moves toward targets and applies each long to the target entity's HP/resource via z(value,0,...). Do not merge with +102 controller schema.
- **Outer -105 (0x97), section 353:** inbound signed short + signed byte initializes b0/K ship-themed full-screen controller (two local ship/submarine image assets, moving point fields, local animation timer). At its local animation threshold it sends an empty outbound -105 once. Inbound and outbound forms differ; precise game/minigame rules unknown.
- **Outer -106 (0x96), section 354:** two signed shorts [icon/timer key, duration seconds]. Existing Z/s in b0/e.L4 is reset, otherwise new timer is added. Each entry updates per second, rolls seconds into minutes, draws a keyed icon and remaining time, and can remove itself at expiry. Timer key semantics unknown; separate from b0/l.p3 labelled timer collection.


- **Outer -61 (0xC3), section 355:** int32 entity ID; the tail is conditional. For an existing remote entity, reads int32 and assigns entity class/type field Y, setting w3 when the value is -2. For the local ID, only if its La/a reference Z exists, reads int32 into La/a.a. Missing entity/null local record exits without reading the tail. Not a fixed 8-byte record.
- **Outer -41 (0xD7), section 356:** signed-byte count + that many modified UTF strings replaces local V0 labels. Client matches XP field m against local threshold array P1 to compute tier G and progress Q; display formats V0[G] + two-decimal percentage-like suffix. This packet supplies labels only, not XP or thresholds.
- **Outer +39 (0x27), section 357:** handler only accesses b0/l.J singleton and calls Object.getClass twice; no payload read or client state/UI/network side effect identified. Bounded no-op, not proven heartbeat.
- **Outer +57 (0x39), section 358:** one UTF label creates one Z/c action menu entry with callback 0x15af1. One-item menu sets local index to 0. Callback creates m/b.d(empty,1,localEntity.H0), then sends outbound outer +22 (0x16) with three signed bytes: local entity definition key, current menu index, literal 0. Outbound is not +57.
- **Outer +58 (0x3A), section 359:** int32 primary entity ID + target X/Y signed shorts + optional int32 secondary entity ID. Primary entity receives staged N0=[0,X,Y]; the update loop increments to 10, schedules effect 60 at start and completion, and then sets p/q. Optional second entity, if resolvable, gets immediate p/q write. Distinct from outer +123 relocation/mode packet.

- **Outer +62 (0x3E), section 360:** int32 remote entity ID; if resolved, writes local player ID into remote P0, clears local H0/E0/J0, stores the remote entity in local I0, sets d5, and appends a localized notice to E2. Missing entity means no mutation.
- **Outer +63 (0x3F), section 360:** one int32 assigned to local P0; clears H0/E0/J0, resolves through D into local I0 (including null), and sets d5. No remote mirror update or notice.
- **Outer +64 (0x40), section 360:** int32 entity ID; resolved remote entity P0 is set to sentinel -9999 under a local try/catch.
- **Outer +65 (0x41), section 361:** signed byte key + UTF label + signed short duration; manages separate timer vector b0/l.p3. Recognized keys update or remove; unrecognized keys create new Z/s. Duration -1 sets latched flag, key 14 has special progress-bar rendering. Distinct from -106/b0/e.L4.
- **Outer +66 (0x42), section 362:** UTF name + signed-byte type + length-prefixed binary byte array; decodes to Android Bitmap and registers named entry in Lm/l Hashtable. Decode failure still tries to register null bitmap. Runtime cache path, no immediate disk persistence proven; not audio.
- **Outer +81..+88 (0x51..0x58), section 363:** indexed b0/u scene-object updates: +81/+85 resolve index and discard boolean; +82 sets x; +83 int32 entityID + object index links entity.F0 to object via b0/u.h; +84 entity ID + two coordinate shorts runs b0/e.Y (state reset/effect109); +86 sets y and when false effect77; +87 sets z; +88 reads UTF+short, constructs callback 0x15af2 then throws into catch before displaying menu.
- **Outer -22 (0xEA), section 364:** empty packet resets local selection/context refs E0/H0/I0/J0, clears K0, sets O0=-9999, flips b5/a5, calls b0/l.B0, clears current LZ/c reference and trims m/e.z if oversized. Local reset, not socket close.
- **Outer -21 (0xEB), section 365:** signed short marker key, removes first matching Z/m from b0/l.E1.
- **Outer -20 (0xEC), section 365:** signed short marker key + UTF + signed short base value; retargets matching Z/m to local p/q-10 and sets animation mode2. Definition types 5/10/34 consume an extra short and add to local h0/i0/j0 respectively; empty text creates numeric popup, nonempty text routes to E2. Extra short is conditional.
- **Outer -19 (0xED), section 365:** signed short marker key + int32 target entity ID; marker follows resolved entity p/q-10 with interpolated movement; entity itself is not moved.
- **Outer -18 (0xEE), section 366:** signed-byte local t0 slot + three signed shorts (marker/value key, target X, target Y); resolves local Z/l definition, constructs Z/m using local player and target coords, appends E1, then clears source slot. Looks like slot-to-world transfer; exact mechanic not assigned.
- **Outer -26 (0xE6), section 367:** one UTF string sent to Lf0/a.A plus application/login UI resets and possible server-screen rebuild; distinct from in-world E2 notice.
- **Outer -25 (0xE7), section 367:** one UTF string appended to b0/l.E2 notice queue.
- **Outer +40 (0x28), section 368:** structured Z/T panel: short id, signed-byte current index, two decoded UTF headings, signed-byte row count, repeated [decoded UTF primary, byte param, short param, decoded UTF secondary], then guarded short + N shorts. Renderer consumes headings/rows/selection arrays; M0 processes current row follow-up.
- **Outer +41 (0x29), section 368:** empty; sets f0/a.N=100, increments Z/T.a, resets Z/T.h, calls Z/z.k1 and b0/e.M0. Advances current panel step.

- **Outer -22 (0xEA), section 364:** empty payload; enables b5/a5, clears local E0/H0/I0/J0 and K0, sets O0=-9999, resets scene interaction via b0/l.B0, clears current LZ/c and trims oversized effect collection. Not a logout/socket-close packet.
- **Outer -21 (0xEB), section 365:** signed-short key removes matching Z/m marker from b0/l.E1.
- **Outer -20 (0xEC), section 365:** signed-short Z/m key + UTF text + signed-short value; positions marker at local player p/q-10 and enters interpolation mode2. Depending on local Z/q.b definition type 5/10/34, an additional signed short is read and added to local h0/i0/j0. Empty text shows numeric delta; nonempty text routes to E2. Extra short conditional.
- **Outer -19 (0xED), section 365:** signed-short marker key + int32 entity ID; retargets existing Z/m coordinates to resolved entity p/q-10 and updates interpolation/direction. Does not move entity.
- **Outer -18 (0xEE), section 366:** signed-byte t0 slot + three signed shorts; resolves local slot's Z/q definition, creates Z/m from key/definition/local coords/target coords, inserts into E1, clears original t0 slot. Semantic action remains unlabelled (slot-to-world marker transfer).
- **Outer -26 (0xE6), section 367:** UTF server application/login text, routes Lf0/a.A, resets local login/UI flags and may rebuild server-selection screen.
- **Outer -25 (0xE7), section 367:** one UTF appended to in-world notice queue E2.
- **Outer +40 (0x28), section 368:** structured Z/T panel, prefix [signed short id, signed byte index, two decoded UTF headings, signed-byte count], each row [decoded UTF, signed byte, signed short, decoded UTF], followed by guarded signed short + N signed shorts. Replaces q0; renderer shows headings/rows and current selection; M0 processes current row text/action.
- **Outer +41 (0x29), section 368:** empty payload; increments Z/T.a, clears Z/T.h, marks local transition, calls Z/z.k1 and b0/e.M0 to process next row.
- **Outer +95 (0x5F), section 369:** one signed int32 delta adds to local long h0 and refreshes formatted string a, then presents signed change popup. Positive values with local marker key 0x124B also enqueue effect 55. Specific resource identity of h0 unknown.
- **Outer +96 (0x60), section 369:** signed byte + two signed shorts + two UTF strings + two signed bytes; creates Z/U and appends to T0. Z/U only retains first signed-byte key; rest consumed but not stored.
- **Outer +97 (0x61), section 369:** signed-byte key searches T0; only if matching Z/U exists does it read one signed short, then discards it. No removal/update; tail conditional on key match.


- **Outer -76 (0xB4), section 370, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound mode0 replaces `b0/e.s0` with N `Z/a` records: UTF title, UTF description, signed short reward amount, booleans d/e. Renderer strings explicitly identify the screen as quests ("You don't have quest", "Complete, reward", "Receive"/Vietnamese "Nhận"). d=false ordinary quest; d=true/e=false completed with claim action; d=true/e=true reward received. Inbound mode1 reads unsigned-byte index and sets e=true. Outbound -76 sends exactly one signed byte selected zero-based index via `La0/b.E(I)`; caller is `b0/y.o1()` in UI state D=9 and only when d=true/e=false, confirming reward claim. `U0()` sets D=9 and uses 24px rows. No outbound mode0 list-fetch request was found; trigger for initial list delivery/refresh remains unknown.


- **Outer -28/subcommand 6 and NRmap, section 371, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** parser `a0/a.b` reads signed-byte version, signed-short UTF string table `b0/J.B`, signed-byte `Z/z.s5` definition count with `Z/A` records (UTF, three shorts, nested signed-byte-counted UTF matrix), then signed-short `b0/u.r0` count with `Z/x` records [byte c, UTF e, int64 d, byte a, byte b, byte g]. The outer handler parses, rewinds, persists raw payload as `NRmap` and version as `NRmapVersion`. Map HUD `b0/y.i0` displays localized “Quest place:” plus `b0/J.B[b0/l.R1[Z/T.a]]`; `R1` is populated by outer +40 panel rows and `Z/T.a` is current progression stage. This proves the chain +40 → Z/T stage → R1 index → NRmap place string → map HUD. It is a display label, not a coordinate/path. Z/A and Z/x semantic fields remain under investigation.


- **NRmap actor catalogs and outer +11 mob-resource exchange, section 372, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** `Z/A` is the quest-giver actor-definition catalog: `Z/z.k5` references it, `Z/A.b` supplies the NPC name in “Find [name] at [place] to receive quest,” and `c/d/e` select local appearance parts. Separate `Z/x` records are indexed by `b0/u.C`; `b0/u.n()` loads `/Mob/{C}/data` and `img.png` into `m/f`, requesting via outer +11/[signed short C] when local assets are absent. Inbound +11 is [signed short index, signed byte mode, int32-length-prefixed byte array]; mode 0 calls `m/f.b`, nonzero calls `m/f.e`. It refreshes dimensions of all matching active scene actors, active entities, and local-player attachment. `M/a.O` uses one `read(byte[])`, not `readFully`. The mob decoder's full nested schema and Z/x field semantics remain open.


- **Mob resource decoder, section 373, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** `m/f` is structured image/animation data, not a bitmap-only blob. Both parsers read `Lm/k` descriptors and nested `LH/b` groups; the first group computes `m/f.h/i` bounds later copied to live `b0/u.t/u`. Mode0 `m/f.b` reads signed-byte descriptor count, each [signed byte a, four unsigned bytes b-e], signed-short group count, each group with signed-byte entry count and [short,short,byte] tuples, then signed-short d-array count and values. Generic `f>=201` branch builds a 16-slot matrix; mob path has no observed write to f during fresh init, so use remains open. Nonzero mode `m/f.e` uses unsigned bytes for b/c when mode1, signed shorts otherwise; d/e unsigned bytes; it ends with plain short array. Both parsers catch errors locally and may leave partial state. Full semantic labels for descriptor arrays remain unknown.


- **Outer -122 quest-giver actor state, section 374, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** gameplay dispatcher `M/a.V` reads [signed-short Z/A definition ID, signed-byte count, count signed shorts, signed-byte selected sequence index, signed-int32 numeric value]. It finds first `Z/z` in H1 whose `k5.a` matches, stores sequence IDs in `o5`, then `m1` stores selected index `m5`, timestamp `q5`, and numeric `p5`. Renderer selects `o5[m5]` from `h0/h.c` sprite definitions and draws formatted `p5` text. Definition 0x33 decrements p5 once per second to zero; other definitions' numeric semantics remain unknown. This updates existing quest-giver visuals/state, not spawn/position.

- **Quest-giver/map-actor lifecycle, section 375, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** map parser `a0/a.g(Y/a)` creates either `Z/z` or, for discriminator 4, specialized subclass `Z/u`; both enter shared `b0/l.H1`. The subtype-4 path stores the instance as `b0/l.w`, creates a `Z/G` dialog/controller object and sends helper call `La0/b.X((byte)2)` (wire schema/meaning unresolved). World tick `b0/l.g()` calls actor `O0()`; scene draw `b0/l.d()` calls `c0()` and `l1()`. `Z/z.k1()` resets transient interaction references across H1; `A0()` clears the registry. Base interaction presentation is gated by global/actor eligibility, state !=15, and definition presence; definition 3 additionally requires the actor to be the local player's current H0 target. Keep H1 distinct from D1/G1/background instances. Exact subtype-4 role and outbound action path remain unresolved.

- **Outer -34 (0xDE), section 376, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound signed-byte modes 0/1/2 control specialized `Z/u` actor `b0/l.w`. Mode0 reads [short v5, UTF z5 (decoded), short, short, byte, short w5, short y5, UTF discarded, int32 G5, byte count + paired signed-byte arrays B5/C5, boolean A5], then sets timestamp H5 and E5. Mode1 reads UTF strings to exhaustion, wraps each as `Z/c` callback `0xD8E48`, and passes them to `b0/t.c`. Mode2 reads [short x5,int32 G5], refreshes H5 and sets E5/F5. Outbound outer -34 via `a0/b.X(byte)` is exactly one byte: subtype-4 creation sends mode2, `Z/u.e` callback sends mode1, and `Z/u.O0` sends mode2 after its timed state reaches 20 update ticks. Inbound and outbound schemas differ. Renderer consumes v5, z5, w5/y5, B5/C5 and flags, but field semantics and server-side actions remain unknown.

- **Outer -34/mode 1 list selection and outer +22 action, section 377, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound -34/mode1 reads all remaining UTF strings, wraps each as `Z/c` callback `0xD8E48`, then calls `b0/t.c`. The list controller resets selection state and displays labels; if there is exactly one label equal to localized `Z/Y.u2`, it auto-invokes that callback instead of showing the ordinary list. Callback `0xD8E48` sends outbound outer +22 with exactly three signed bytes `[4, selectedIndex, 0]` via `La0/b.Y(III)`. The displayed string is not echoed. Server meaning of +22/mode4 and localized sentinel label remain unknown.


- **Outer +33 and shared outer +22 action family, sections 378–378, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** outer +33 reads modified UTF strings to end-of-stream, then requires current local actor H0. It combines server-supplied menu entries (callback `0x15AF6`) with rows from local `H0.k5.f` / `Z/A.f` (callback `0x15AF4`). Selecting a local row may open a child list (callback `0x15AF5`). These callbacks use outer +22 / `Y(III)`: server list `[4,index,0]`; local row `[actorDefinitionId,parentRow,0]`; child row `[actorDefinitionId,parentRow,childIndex]`. Combined with sections 358 and 377, five callback call sites are now identified for the same three-signed-byte outer +22 envelope. The first field can be fixed action value 4 or an actor-definition key; don't assign a single business meaning to the opcode. No dedicated +22 receive branch was found in the inspected a0/a and M/a dispatch tables.


- **Outer +27 labelled action menu, section 379, same APK SHA-256:** inbound payload is [modified UTF consumed/not retained, signed-byte N, N × (modified UTF label, signed-short actionCode)]. The client creates Z/c items with callback 0x15AF3 and passes them to b0/t.e. Selecting a row sends outer +27 again with exactly one signed short: the callback's actionCode, not the row index or label. This is distinct from +22's three signed-byte envelope. The leading UTF's purpose and action-code meanings remain unknown.


- **Outbound outer +33 request and inbound menu response, section 380, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** `La0/b.c0(int)` sends outer +33 with exactly one signed short. Recovered callers: `b0/y.C()` sends fixed key 0x36 (54) when local menu index x0==1 (in both M1 branches); `b0/l.x(boolean)` sends the current local actor's `Z/A.a` definition key after local interaction/progression gates (including checks around definition keys 3 and 4). The helper closes popup state and calls connection `i()` before sending. This pairs with section 378's inbound +33 menu parser and subsequent +22 choices. Exact server meanings of request key 0x36 and actor definition keys remain unknown.


- **Outer -32 background-image exchange, section 381, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** closed request/response pair. Outbound `La0/b.F(short)` sends [-32, signed-short resourceId], choosing connection `g0/b.u` only when connected and not flagged `f`, otherwise `g0/b.t`. Inbound -32 returns [signed-short resourceId, signed-int32 byteLength, raw bytes], performs one unchecked `read(byte[],0,length)`, decodes and caches under `h0/a.m[decimalId]`. Successful decode can persist `{mode}bgItem{ID}2.5.0` and populate active background blend caches `{ID}blend{type}`, using local `x{mode}blend{ID}layer{type}` assets or deriving from the base image; types 2 and 4 are skipped. Decode failure stores a placeholder and skips persistence/blend propagation. This is distinct from outer +66's UTF-name `Lm/l` cache.


- **Outer -32 cache miss and duplicate suppression, section 382, same APK SHA-256:** `b0/D.k(byte[])` checks the shared base cache `h0/a.m[decimalResourceId]`, tries `/mapBackGround/{ID}.png` (or the mode-specific local byte asset), and only when unavailable inserts a one-pixel placeholder and sends `La0/b.F(ID)`. The -32 response from section 381 overwrites the same key and can fill blend caches. This cache-key placeholder suppresses repeated requests for the same ID in this path; no separate global pending-request table was found. Other callers in `b0/j.l` and `a0/a.g` use the same one-short helper and h0/a resource ID.


- **Outer +29 request trigger and D=3 Notification table, sections 270/383, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** outbound `La0/b.d0()` sends outer +29 with no payload. It is called by `b0/y.C()` when selected menu index is 4 if M1=false or 5 if M1=true, unless `b0/e.w==14` (then localized message `Z/Y.n4` is shown); callback ID 0x186A5 uses the same guard and sender. Inbound +29 replaces the row arrays and switches UI to D=3. `b0/y.T()` renders D=3 through `w0()` under title “Notification”; selecting a row can conditionally send outer +21 with one signed-byte index (section 270.6). No explicit request ID, ACK, or server-side effect is proven.


- **Outer +11 mob-resource request suppression and LRU, section 384, same APK SHA-256:** `b0/u.n()` only loads/requests when `Z/x.f` is null; it creates `m/f` before local lookup and sends +11/[signed-short C] only when `/Mob/{C}` is absent. It tracks IDs in `b0/u.s0`; before appending, if size >15 it clears the oldest `Z/x.f` and removes that entry, so steady-state capacity is 16. Inbound +11 dereferences `Z/x.f` without recreating it, so a response after eviction may fail through the enclosing exception path; this is a static edge-case risk, not a demonstrated live failure.


- **Outer -107 receive-side correction and mode-2 profile state, section 385, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** although `M/a.V` has no -107 branch (section 32), the main dispatcher `a0/a.n` maps -107 to `:sswitch_f`. Outbound `b0/y.C()` sends empty -107 when `M1=true` and selected index x0==3. Inbound first signed byte: 0 sets M1=false, 1 sets M1=true, 2 parses a broad local-player state snapshot: e2, a counted `Z/l` array with definition refs/parts, five int64 fields, two UTFs, two more int64s, byte o, two shorts, byte E, int64 P, counted `Z/K` skill array with -1+UTF special entries, then byte D and short F. It refreshes the relevant `b0/y` UI controller. Same opcode is confirmed; exact request/response correlation and field semantics remain unknown.


- **Outer -108 student-command menu and -107 status echo, section 386, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** outer -108 sends one signed byte. `b0/y.j1()` builds student commands in order: 0 Follow, 1 Protect, 2 Attack, 3 Return, 4 Fusion dance, and (only when `b0/e.z==1`) 5 permanent fusion. `b0/y.o1()` sends the selected index; index 5 first opens a warning confirmation, and Yes callback 0xD8E1F sends byte 5. The mode-2 outer -107 snapshot (section 385) reads server state byte `b0/e.o`, which the UI uses as an index into the same labels under heading Status. This is a strong command/state relationship but not a proven per-request transaction.


- **Outer -107 mode-2 UI identity, section 387, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** `b0/y.j1()` sets screen state D=21 and installs tabs Disciple, Status, Inventory (narrow layout) or Disciple, Status (wide/secondary-controller layout). E=0 uses `v0 + w0` arrays with 30px rows; E=1 uses the student action array `a1` with 24px rows; E=2 uses `v0 + t0` with 24px rows. The -107 mode-2 handler refreshes these controllers after replacing v0/w0 and state fields.


- **Outer -59 entity action/confirmation exchange, section 388, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** outbound `g0(BBI)` writes [signed byte family, signed byte subtype, int32 entityId]. Callback patterns include [0,3,id], [0,4,id], [1,3,id], [1,4,id], and [2,4,id]; [2,4,currentSecondaryEntityId] is selected from the student D=21 `Tinggalkan` (“Leave”) menu. Inbound -59 reads [signed byte mode, int32 entityId, int32 consumed/ignored, UTF message] and calls `b0/l.u0`. If entity exists, mode 3/4 displays message with OK and Tutup; OK sends [1,3,id] or [1,4,id] respectively, Tutup closes without sending. This closes the client-side confirmation round-trip; server semantics beyond the localized Leave option remain open.


- **Outer -59 semantic labels, section 389, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** `b0/l.t0()` builds a context menu for the secondary entity and, under its state/progression gates, adds `Tantangan` (Challenge, callback 0x7D3) and `Praktek` (Practice, callback 0x7D4). These send [-59,0,3,targetId] and [-59,0,4,targetId]. The mode-3/4 response prompt's OK sends [-59,1,3/4,targetId]. Do not assign subtype 4 a single meaning: the student `Tinggalkan` action also uses [2,4,studentId].


- **Outer -57 Invite-clan confirmation flow, section 390, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** `b0/l.t0()` adds `Undang clan` (Invite clan), callback 0x1AF37, which sends outer -57/[signed byte 4]. Inbound -57 reads [UTF message, int32 A, int32 B] and opens a Yes/No dialog. Yes callback 0x2EE2 sends [-57,1,-1,A,B]; No callback 0x2EE3 sends [-57,2,-1,A,B]. For first-byte 1/2 the sender serializes the two int32 values; the -1 second argument is not written. Server semantics of A/B and post-confirmation push remain unknown.


- **Outer +114 Google Play purchase relay, section 391, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** `La0/b.x0(String,String,String)` sends outer +114 with exactly three modified-UTF strings. Both `InapV3.notifyPurchase` (only when result code == -1) and `InapV3.onProductPurchased` resolve the current product's purchase record and send [productId, purchaseToken, emptyString]. The observed calls do not send the wrapper's separate purchase-data/signature field. This proves a client-side receipt-token relay, not server-side verification or reward granting. No +114 receive branch was found in inspected `a0/a.n` or `M/a.V` dispatchers.


- **Outer +20/subtype 2 scene-effect lifecycle, section 392, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** after reading one status byte (1→internal mode1, 2→mode2, other→mode0), the parser clears the current `LZ/k` context and calls `b0/l.l` to create a `Z/h` object. The factory initializes sprite/animation state and registers it into one of four `Z/f` world-scene vectors based on `Z/h.r`. `b0/l` updates and draws those vectors in the scene loop; entries are removed/marked complete by `Z/f.e/f`. Therefore +20/subtype2 creates a timed scene-effect object, not a generic UI dialog. Subtypes 0/1/4/5 continue to mutate the separate `LZ/k` context. No outbound +20 constructor was found in the recovered `a0/b` sender set; classify as inbound push until contrary evidence.


- **Outer +20 map-bound HUD state, section 393, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** mode 0/subtype 0 creates singleton `b0/l.i4` (`Z/k`) from short, two UTFs, int32, short, byte. Its short `l` is matched to current map ID `b0/J.q` before rendering. Subtype 1 updates two int32 values c/d; subtype 4 updates bytes h/i; subtype 5 updates short m and local timestamp n. The renderer consumes c/d as positive-gated bar/progress values, e/f as text-resource selectors, j/k as visible strings, g/h/i as visual parameters, and m/n as a time-relative value. These are confirmed visible HUD updates, but their domain names/units remain unknown. Subtype 2 clears this record and creates the separate `Z/h` scene effect (section 392).


- **Clan roster and member-role family, section 394, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound -50 replaces `b0/y.Y` from signed-byte count × `La/e` records [int32 ID, four signed shorts, UTF, signed byte role/state, UTF, three int32 values, final int32 formatted as string]. Inbound -52 has signed-byte mode: 0 append one full record to `b0/y.Z`; 1 remove by signed-byte index; 2 replace existing record by ID and update local player's role byte when IDs match. Outbound -56 writes [int32 memberId, signed byte action]. UI callbacks map action 0 to `Memerintah pemimpin`, action 1 to `Memerintah wakil pemimpin`, action 2 to `Bubarkan`; action 3 exists via callback 0x138C but its label was not recovered. No dedicated -56 receive branch or request/response correlation is proven. Separate -54/[int32] callback remains open.


- **Outer -51 clan communication modes, section 395, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** outbound `m(mode,intArg,textArg)` writes [signed byte mode], then mode0 adds modified UTF text, mode1 adds nothing, mode2 adds int32. Clan chat input is explicitly localized `Chat clan` and sends -51/[0, UTF message]. Selecting a clan from the -47 search results (section 397) opens `Apakah kamu ingin bergabung dengan clan?` (“Do you want to join the clan?”); Yes callback 0xFA0 sends -51/[2, int32 selectedClanId], while No callback 0xFA5 has no -51 send. This is a join-clan request, not invitation acceptance. Inbound -51 parses a notification record common prefix [mode, int32 ID, int32 related ID, UTF text/title, signed byte, int32 time-offset] and mode-specific tails: mode0 adds UTF content + signed byte; mode1 adds three bytes and updates a local progress/status path; mode2 prepares local action labels under a role gate. The inbound record is not a byte-for-byte echo of the outbound chat request.

- **Outer -54 notification-record action, section 396, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** `La0/b.k(int)` sends exactly one int32. Recovered callers pass `La/c.a`, the record ID assigned by inbound -51's notification parser; one path is callback 0x0FA6, another is selection in `b0/y.v()` gated by related ID `La/c.c` and local UI state. This proves an inbound -51 record → local notification object → outbound -54/[recordId] dependency, but not whether the server interprets it as read/acknowledge/claim or what response follows. Distinct from -51 clan chat and -56 member-role commands.


- **Outer -47 clan-name search exchange, section 397, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** when the text-entry context is `Masukkan nama clan` (“Enter clan name”), `q0(String)` sends outer -47 with one modified UTF clan name. Inbound -47 reads signed-byte count; zero displays `Tidak bisa menemukan clan` (“Cannot find clan”) and clears results; otherwise it replaces `b0/y.X` with `La/a` records [int32 clan ID, UTF clan name, UTF slogan, short icon/profile ID, UTF Power, UTF leader name, unsigned byte member count, unsigned byte capacity, int32 date/birthday], then refreshes the result UI. Field labels are cross-checked against the full clan profile mapping in §403; Level and Clan's Capsule are not present in this search-result schema. See §244.3 for renderer and callback linkage.


- **Outer -51 inbound mode-1 status line, section 398, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** after the common notification prefix, mode1 reads three signed bytes j,k,flag. When related ID differs from local player and j<k, it attaches a localized label; if `m/b` status UI exists, `b0/y.u1(j,k)` writes `Diterima j/k` (“Accepted j/k”) into its final text row. The third byte is treated as true only when exactly 1. This confirms a visible accepted/progress counter but not its domain.


- **Outer -46 clan icon/profile family, section 399, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** `G(mode,short,text)` writes one signed byte; modes 2/4 additionally write [signed short, modified UTF]. Modes 1/3 request the icon catalogue; inbound -46 modes 1/3 replace `La/b.f` from signed-short count × [signed-short iconId, UTF name/resource, int32, int32], used by UI `Pilih icon clan`. Mode2 creates a clan with [iconId, UTF clanName] after `Masukkan nama clan yang ingin kamu buat` and icon selection; no dedicated mode2 response is identified. Mode4 updates clan profile fields: icon selection sends [iconId, emptyUTF], slogan entry `Masukkan slogan clan` sends [current profile short, UTF slogan]; inbound mode4 writes short to `La/a.b` and UTF to `La/a.d`. Server-side empty-string semantics and mode1-vs3 distinction remain open.


- **Outer -50 correction and closed clan join-request fetch, section 400, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** menu option `Permintaan bergabung ke clan` (“Requests to join the clan”), callback 0x0FA1, sends outer -50/[int32 currentClanId]. Inbound -50 replaces `b0/y.Y` with `La/e` records; therefore Y is the clan join-request list, correcting the earlier generic “full roster” label. Outer -52 mutates separate vector Z; its exact UI lifecycle remains open. Outer -56 actions take a selected `La/e` ID, but the code does not yet prove whether each action targets Y or Z.


- **Outer -53 clan profile/member snapshot, section 401, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448` (opcode correction):** inbound -53 (`:pswitch_1b`, packed-switch base -0x35) begins int32 profileId; -1 clears current clan profile, notification queue, Y and Z. Otherwise it reads the full `La/a` profile [int32 clanId, UTF name, UTF slogan/description, signed-short profile/icon field, UTF, UTF, unsigned byte memberCount, unsigned byte capacity, signed-byte local role, int32, signed byte], then replaces `b0/y.Z` with memberCount `La/e` member records and consumes a following unsigned-byte count of `La/c` notifications. Thus Z is the current clan-member roster. Section 400 establishes Y separately as pending join requests fetched by -50/[int32 clanId]; -52 incrementally mutates Z; -53 replaces the profile/roster snapshot. The prior attribution to outer -43 was incorrect: -43 (`:pswitch_13`) reads three signed bytes + UTF and calls `b0/y.S(...)` (see §§248/441).


- **Outer -56 action labels completed, section 402, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** action byte 3 is callback 0x138C, localized `Keluarkan anggota` (“Remove member”). Full menu map: 0 `Memerintah pemimpin`, 1 `Memerintah wakil pemimpin`, 2 `Bubarkan`, 3 `Keluarkan anggota`; every packet is [-56, int32 memberId, signed byte action]. Menu rows are gated by local role `b0/e.a0` and selected member role `La/e.g`; these are client-side visibility checks, not authorization guarantees.


- **Clan profile/member-role semantics, section 403, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** profile renderer maps `La/a`: a clan ID, b icon/profile short ID, c name, d slogan, e birthday/date, f Power points, g current member count, h capacity, i leader display name, j Level, k Clan's Capsule. The full singleton profile is parsed by outer -53 (`:pswitch_1b`), while outer -47 search results carry the subset a/b/c/d/e/f/g/h/i. Member role byte `La/e.g`: 0 Clan leader, 1 Deputy clan leader, 2 Member. The outer -53 member-count byte controls the roster record count and is also displayed as g/h.


- **Outer -49 notification choice, section 404, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** `T(action,notificationId)` sends [-49, int32 notificationId, signed byte action]. It is triggered for an inbound -51 mode-2 `La/c` notification with a non-null two-entry action array, and sends byte 1 for local y0==0 or byte 0 for y0==1. Both Indonesian action labels resolve to `Terima` (“Accept”), so their server meanings remain opaque. Distinct from -54/[int32 notificationId] and -51 mode2/[int32 clanId].


- **Outer -96 ranking feed and -118 selection, section 405, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound -96 reads [signed byte ignored by m1, UTF heading, signed-byte count, N × (int32 h, int32 g/playerId, four signed shorts a–d, UTF e/name, UTF f, UTF i)] and opens screen D=15. Renderer labels h as `Peringkat` (“Ranking”) and compares g with local player ID. Selecting callback 0x270F sends outer -118/[int32 selectedPlayerId]; exiting D=15 sends -118/[int32 -1]. No -118 receive branch or exact server action is identified.


- **Outer -97 Active point update, section 406, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound -97 reads exactly one signed int32, widens to long `b0/e.S`; UI renders it under localized label `Active point` via `LM/a.r(long)`. It sits beside outer -96 ranking-list handling in the same dispatcher, but no strict co-delivery/correlation is proven. Preserve int32 wire width.


- **Outer -98 server prompt, section 407, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound mode byte; if 0, reads [UTF title/message, UTF Yes-callback data] and shows Yes/No dialog. Callback IDs 0xD8E4D (Yes) and 0xD8E4C (No) both map to `throw null` in `f0/a.e`; neither sends a packet. Nonzero mode has no additional fields in this branch. Treat as a server prompt with a client callback failure, not a completed response exchange.


- **Outer -95 combat/effect lifecycle, section 408, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound mode set 0,1,2,3,5,6,7. Mode0 [int32 entityId, signed short effectId, int64 time] creates/attaches `b0/u`; mode1 [int32 entityId, signed byte selector] merges an existing effect; mode2 [int32 entityA, int32 entityB, int64 time, int64 result] updates pair effect and shows “Meleset” for result 0 or numeric text; mode3 [int32 entityId, int32 selector, int64 time, int64 result] does same for one entity; mode4 has no parser branch; mode5 [int32 entityId, signed byte selector, int32 effectId, int64 A, int64 B] applies a typed animation/effect transition and floating text; mode6 [int32 entityId] calls effect.C(); mode7 [int32 entityId] clears F0 and removes matching G1 effects. Numeric popup meaning (damage/heal/etc.) and time units remain unknown; no outbound -95 constructor found.


- **Outer -94 skill timer sync, section 409, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound payload is repeated [signed-short skillId, signed-int32 timerValue] records until stream availability is exhausted; no count/mode prefix. Match `b0/e.m0` `Z/K.b`; when value < configured duration `Z/K.e` (ms), set `Z/K.f = now - (e - value)`. UI uses elapsed `now-f` vs `e` to render skill timer/cooldown overlay. Unknown IDs ignored. Exact server naming of timerValue remains unknown.


- **Outer -93 background-cache fingerprint table, section 410, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound payload [signed short N, N signed bytes] replaces `h0/a.r`. Background loader compares cached raw bytes `length % 127` with `h0/a.r[resourceId]`; mismatch invalidates that cached path and can trigger outer -32 background-image retrieval. This is a modulo-127 length fingerprint, not a cryptographic checksum. -93 metadata and -32 image-byte transfer are separate channels.


- **Outer -92 client-type configuration push, section 411, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound payload is one signed byte stored as `LM/a.m`; persists one-byte `clienttype` and current `lastZoomlevel` values. If a local file exists via `LM/a.E`, runs `LM/a.e()`; otherwise displays `Harap ulangi game` (“Please restart the game”) with callback 0x22B5. This is resource/client configuration state, not a gameplay action.


- **Outer -91 two-column text list, section 412, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound signed-byte count N × [modified UTF first, modified UTF second], replaces `b0/y.K/L`, then calls `g1()` to set screen D=14 with 24px rows and count K.length. Renderer draws K[i] and L[i] as two lines. No title, IDs, or dedicated outbound selection path identified; semantic domain remains unknown.


- **Outer -90 entity state/appearance toggle, section 413, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound [-90, signed byte mode, int32 entityId]; unless mode == -1, append three signed shorts and signed byte state flag. Resolves local/remote entity; non--1 sets `d=true`, `v3=flag`, updates e2/g2/f2 when each short != -1; mode -1 clears d and v3. Calls `Lm/e.a(entity)`. v3 feeds downstream skill/action/animation branches; exact gameplay label remains unknown.


- **Outer -88 server return-to-selection push, section 414, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound -88 has no payload; calls `f0/a.j()` and `b0/E.f()`. The latter clears all four timed scene-effect collections, resets world counters, rebuilds server/account UI, clears active overlay, checks `ResVersion`, and returns to server selection. No reason code or acknowledgement is present; server-side cause remains unknown.


- **Outer -87 NR resource bundle and +13 acknowledgement, section 415, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`:** inbound -87 payload [signed byte version, then six × (int32 length + bytes)] stores `NR_dart`, `NR_arrow`, `NR_effect`, `NR_image`, `NR_part`, `NR_skill`; deletes `NRdata`; stores version as `NRdataVersion`. Helper `LM/a.P` uses one unchecked `read(byte[])`, not a read-exactly loop. After reset/consumption, `b0/l.y0()` compares four version-byte pairs; only if all match does it reload `w0/x0/v0/z0` and send empty outer +13. This is a resource-table transfer plus conditional client acknowledgement.


- **Outer -79 profile flow cross-check (section 417):** REA #37 and #38 decoded copies of `a0/a.smali`, `a0/b.smali`, `b0/y.smali`, and `b0/e.smali` are byte-identical. Both preserve the one-int32 outbound request, inbound int32 + int64 + modified-UTF response (when a profile target exists), and D=13 profile screen setup. This is a class-level cross-check only, not whole-APK equivalence; the response int32 and the int64's unit remain unresolved.


- **Outer -79 profile renderer refinement (section 418):** the D=13 screen displays the secondary line only when `m > 0`. It chooses server UTF `W0` when `f0=false`, or local `H()` formatting (`V0[G] + "+" + Q/100 + "." + Q%100 + "%"`) when `f0=true`. The Power line from `m` is separate. Exact subtitle semantics and Power units remain unresolved; REA #37/#38 relevant Smali files are byte-identical.


- **Profile flag refinement (section 419):** the only writes to entity flag `f0` found in REA #38 set it true for singleton `Y4` via `b0/e.a0()` (the locally controlled player) and false for singleton `Z4` via `b0/e.b0()`. This explains why the profile renderer uses local `H()` formatting for the local-player singleton and server `W0` text for the other path. No gameplay label for either subtitle is inferred.


- **Google Play in-app purchases (section 420, REA #37/#38):** `MainActivity` initializes `InapV3`; the five SKU IDs are `nr_nap_25`, `nr_nap_150`, `nr_nap_350`, `nr_nap_800`, `nr_nap_2500` (duplicated in two arrays). Successful purchase sends outer `0x72` with three modified-UTF strings: SKU, purchase token, empty string. Startup `handleAllPurchases` and a separate inbound callback consume cached purchases through Google Play Billing v3. Server receipt validation, rewards per SKU, and the inbound callback's outer ID remain unknown. Key billing Smali classes are byte-identical between REA #37/#38.


- **In-game Collection Book and gem top-up labels (section 421, REA #37/#38):** `Z/Y.h` is localized as “Collection book” (English), “Sổ sưu tầm” (Vietnamese), and “Buku koleksi” (Indonesian); `b0/y.P0()` inserts it into a rendered option-label array. `Z/Y.j` is “Buy more gems” / “Nạp Ngọc” / “Beli lebih gems” and is drawn in UI states 14 and 26. This proves the UI labels exist, not the collection data source, click handlers, or direct linkage to Google Play SKUs. Relevant Smali is identical across REA #37/#38.


- **Collection Book protocol and record model (section 422, REA #37/#38):** selecting menu index 0 opens b0/A; when its static list is empty, the client sends outer 0x7F with body subcommand byte 0. Inbound outer 0x7F routes to M/a.S: subcommand 0 parses a signed-short count of b0/r records with two shorts, four bytes, optional b0/e stats, two UTF strings, two bytes, and nested Z/o records; subcommands 1 and 2 update record byte fields k and j by short record ID. b0/A.j installs the list and opens the collection screen. Exact semantic labels for record fields remain unresolved.

- **Gem top-up UI/billing bridge (section 423, REA #37/#38):** “Buy more gems” is drawn in b0/y UI states 14 and 26. InapV3.Purchase(String) exists, but no invocation of it was found anywhere in the decoded REA #38 Smali tree; therefore a direct link from this UI label to the SKU catalogue/Google Play purchase flow is not established. Do not claim the label launches a purchase without tracing its touch handler.


- **Collection Book packet subcommands (section 424, REA #37/#38):** outer 0x7F subcommand 3 updates b0/r fields b and c for a short record ID in lists c0/d0; subcommand 4 reads an entity ID and short, resolves a b0/e player object, then writes d4 and h4. The semantic labels and why subcommand 4 shares this packet family remain unresolved.


- **Billing recovery and acknowledgement routing (section 425, REA #37/#38):** inbound outer 0x72 dispatches to MainActivity.b, which reads a UTF SKU, consumes two following bytes without storing them, then calls InapV3.consumePurchase(SKU). Inbound outer -30 (wire byte 0xE2) dispatches through a0/a.k; after player/session fields are parsed it calls MainActivity.a -> InapV3.handleAllPurchases(), which iterates the two SKU arrays and attempts to consume cached purchases. Meaning of the two acknowledgement bytes and server-side receipt/reward behavior remain unknown.


- **Collection Book row request (section 426, REA #37/#38):** the only second call site of La0/b.d is b0/A.l(1), which sends outer 0x7F subcommand 1 plus the selected b0/r record ID as a signed short. The inbound subcommand-1 parser reads that ID plus one byte and updates the record's k field. The operation's semantics remain unknown. Full-tree call-site search found only outbound subcommands 0 and 1; subcommands 2–4 are currently observed only as inbound update handlers.

- **Collection Book nested entries and catalogue (section 427, REA #37/#38):** nested entries parse as signed-short type/index plus signed-int amount, with -1 meaning null; types 22/23 normalize to catalogue indices 6/7 and multiply amount by 1000. Z/o resolves a Z/p entry from b0/l.k; Z/p.b is the display name and Z/p.c an unsigned-byte metadata value. NRitem0 loads the Z/p name catalogue and index overrides. Collection rows group entries by a byte and render localized group labels, Lv. for nonzero groups, and state markers derived from parent j/k and nested group values. Exact semantics remain unresolved.

- **Correction (section 428):** exact reference search shows “Buy more gems” (Z/Y.j) is drawn only in UI state 26. UI state 14 draws Z/Y.o5, a different label. No UI-to-Billing purchase invocation has been found.
- **Renderer precision (section 429):** values 26 and 14 are option-row branch values in b0/y.T(La0/b;), not screen-state values. Option row 26 draws “Buy more gems”; row 14 draws Z/Y.o5. The value-26 touch mapping remains untraced.

- **Outer -32 background-image request/response, section 430 (REA #37/#38):** outbound body is one signed short resource ID, sent preferentially over secondary `g0/b.u` only when connected and not flagged, otherwise primary `g0/b.t`. Inbound body is [signed short ID, int32 byte count, bytes]; handler makes one unchecked `read(byte[],0,count)`, decodes/caches by decimal ID, and for clientType >1 persists raw bytes as `{clientType}bgItem{ID}2.5.0`. It then resolves matching `b0/J.A` background instances and generates missing blend layers. This is separate from NR resource-table and normal resource-file updates. Six relevant Smali files are byte-identical across REA #37/#38; no server-side behavior is inferred.


- **Separate skill catalogues (section 431, REA #37/#38):** outer -28/subcommand 7 delivers `NRskill` (no underscore), parsed by `a0/a.c` into category/group `LG/y`, metadata `Z/N`, nested skill records `Z/K`, and lookup `Z/O.a`. Separately, outer -87's six-array bundle includes `NR_skill` (underscore), parsed by `b0/l.z0` into animation definitions `Z/M` with two `Z/L[]` sequences. Do not merge these filenames or schemas. Eight involved Smali classes are byte-identical across REA #37/#38.


- **Outer -45 entity skill-animation event family (section 432, REA #37/#38):** inbound common prefix [signed byte mode, int32 entityId, signed short animation/state index]. Mode 0 applies indexed `NR_skill` animation definition via `b0/e.G0` to remote entity and consumes two additional counted side lists; mode 6 installs the indexed definition via `v0`; modes 1/3 toggle entity animation flag, 4/7 update duration/timestamps, 5 stops the action, 20 parses extra entity state fields, and 21 parses structured `Z/F` records. Outbound `a0/b.C0(byte)` uses the same outer -45 but sends only one signed byte; do not assume it acknowledges the inbound shape. Nine relevant Smali files are byte-identical across REA #37/#38, both for original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`. Actual user skill-use request and damage/result authority remain unresolved.


- **UI action-menu callback dispatcher (section 433, REA #37/#38):** `Z/c` is a reusable menu callback object with local callback ID `e`, label, optional payload and optional listener. Listener-backed actions call `Z/i.e(id,payload)`; otherwise a built-in packed/sparse switch dispatches local callback IDs (not protocol IDs). Built-in branches bridge to outer `-57`, `-46`, `-86`, `-80`, and `-103` serializers, plus empty `-16`/`-15` messages. Payload shapes were recorded from the serializer bodies. `Z/c`, `a0/b`, `b0/y`, and `b0/e` are byte-identical across REA #37/#38 for original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`. Callback semantics and actual skill-use/damage-result path remain open.


- **Outer -95/-94 combat-adjacent state families (section 434, REA #37/#38):** outer -95 (0xA1) has a signed-byte mode 0–7 controlling a `b0/u` effect/object lifecycle: create/attach, link, cross-entity update, indexed animation/effect update, stop, and remove. Modes 0/1/2/3/4–7 have distinct field widths and payload orders; values remain semantically unnamed where units are unknown. Outer -94 (0xA2) reads optional [signed short skill ID, int32 timer value], matches local `Z/K` skill records, and updates their timing baseline. These are separate from `NR_skill` definitions and outer -45 animation events. Six key Smali files are byte-identical between REA #37/#38 for original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`; server-side semantics and damage authority remain unproven.


- **Central outbound serializer inventory (section 435, REA #37/#38):** inventoried all 52 `LY/a` constructors found in `a0/b.smali`, including signed outer IDs, wire hex values, method signatures and ordered primitive writes. Important caveats: outer -30 has two different serializers; several bodies are conditional; empty-body packets exist; array serializers loop; and other classes construct packets directly. `a0/b.smali` is byte-identical across REA #37/#38 (SHA-256 `10e58bb269a7464dcbe18c8e111091a98fde87cab9b1f6ebf1558d164c9d16e4`). This is a client-construction index, not a semantic/server implementation map.


- **Local-player movement synchronization (section 436, REA #37/#38):** `a0/b.i()` sends outer -7 (0xF9): signed byte map-cell-derived flag, signed short X, and signed short Y only if Y changed since last submitted position. Sending is gated by coordinate changes and several local state flags; D1/E1 are updated before send, so they are not server acknowledgements. Inbound outer -3 (section 35) separately broadcasts int32 entity ID + signed-short X/Y. Four key Smali files are byte-identical across REA #37/#38. Exact meaning of the first byte and server-side validation remain unknown.


- **Server-directed local movement (section 437, REA #37/#38):** inbound outer -17 (0xEF) reads a signed byte, target X/Y shorts, then optionally a guarded int64 timing/progression value; calls `J0`, which stores target `u/v` and enters state `w=5`. Per-frame `O0/Q0` eases X toward target by one quarter of remaining delta per tick; Y follows a first-seven-tick offset sequence then eases similarly; near target it snaps to exact coordinates and local entity can emit outer -7. Together with inbound outer -3, this distinguishes server target movement (-17), local position submission (-7), and entity movement broadcast (-3). Byte/time-field semantics and server-side validation remain unknown.


- **Skill animation controller and outer -45 control bytes (section 438, REA #37/#38):** `b0/e.G0(Z/M,int)` performs local eligibility checks, skill/effect-state updates and animation-variant selection. For selected local skill type bytes it emits outer -45 with one signed byte (types 10/11→4, 6→0, 8→0 or 3, 13→6, 14→8, 15→1, 12→5, 19→2). Serializer `a0/b.C0(byte)` carries no skill ID, target ID or damage. This is not yet the actual skill-use request; outbound skill selection/target payload and authoritative combat results remain unresolved. The relevant Smali files are byte-identical across REA #37/#38.


- **Android touch capture and gesture state (section 439, REA #37 decoded Smali):** `g0/e.onTouchEvent` normalizes coordinates by `La0/b.h`; single-pointer down/move/up update shared `f0/a` flags and coordinate fields, move classification uses a 10-logical-unit threshold, and a four-entry move-sample ring is maintained. Multi-pointer events take a separate branch, reset gesture state, store the primary point and return false; the inspected method does not compute pinch distance. `f0/a.y/E` implements a two-slot, five-update transient coordinate marker with fixed integer offsets. This is separate from local movement state, outbound -7, inbound -17, and entity broadcast -3. Touch-to-target production, joystick mapping and input-file cross-check against REA #38 remain open.


- **REA #38 cross-check addendum for section 439:** `g0/e.smali`, `f0/a.smali`, `b0/l.smali`, `b0/e.smali`, `h0/k.smali`, `Z/J.smali`, and `b0/y.smali` were recovered from REA #38 and are byte-identical to REA #37. This confirms agreement of the inspected client source across both artifacts; it does not establish live gesture behavior or server semantics.


- **World-scene input dispatcher (section 440, REA #37/#38):** `b0/l.Q0()` consumes normalized `f0/a` touch state, applies inclusive rectangle hit tests via `f0/a.p/o`, handles layout-dependent world controls and a drag-vector controller `b0/l.S2`, and changes local UI/entity state. Selected branches emit outer -43/0xD5 via `K0(byte,byte,byte,short)`; a separate path emits outer -85/0xAB with one UTF-16 code unit via `writeChar`, not the full local string. These packet meanings and visible control labels remain unknown. Seven relevant Smali files are byte-identical between REA #37/#38; no live/server behavior is inferred.


- **Outer -43 yes/no prompt (section 441, REA #37/#38):** inbound -43 payload is [signed byte mode, signed byte argB, signed byte argA, modified UTF prompt]. The client opens a modal with localized Indonesian labels “Ya” and “Tidak”. “Ya” sends another -43 with [mode 3 if inbound mode=0 else 1, argB, argA, signed short -1]; “Tidak” only closes the dialog in the inspected callback. Inbound and outbound schemas differ. This is separate from outer -98's other prompt path. Six relevant Smali files are byte-identical across REA #37/#38; server-side trigger and approved operation remain unknown.


- **Outer -85 image-backed character-entry flow (section 442, REA #37/#38):** inbound subcommand 0 reads an unsigned-short image byte length, one image byte buffer, decodes it into `b0/l.j3`, reads modified UTF `l0`, allocates per-character state `q0`, and initializes related UI state. Subcommands 1/2 toggle separate `Z/w` flags and a callback reference. The world renderer displays the image, associated string and per-character slots. The outbound outer -85 path writes one UTF-16 code unit from `l0`, not the whole string. This is strongly supported as an image-backed character-entry/verification interaction, but calling it a CAPTCHA or assigning server semantics remains unproven. Seven relevant Smali files are byte-identical across REA #37/#38.


- **TCP framing and transport key exchange (section 443, REA #37/#38):** two `g0/b` channels (primary and secondary); socket keepalive; empty outbound -27 trigger; inbound -27 carries a signed-byte key length, key bytes cumulatively XOR-decoded, modified UTF secondary host and int32 port. Keyed mode uses separate cyclic XOR indices for inbound/outbound. Normal frames are [ID byte, unsigned-short length, body]; eight inbound IDs use a three-byte 24-bit length with XOR-decoded bytes shifted by +128. Outbound writer uses two-byte length, FIFO queue, synchronized writes and flush. Writer waits for keyed mode; reader, writer and 20-second watchdog are separate threads. Seven key Smali files are byte-identical across REA #37/#38. This is client transport behavior only, not a server-side protocol implementation.


- **Inbound dispatch coverage index (section 444, REA #37/#38):** `a0/a.n` recognizes 113 distinct outer IDs across packed, sparse and direct branches; `M/a.V` recognizes 39. Grouped ranges and direct IDs are recorded in the detailed report. This is a coverage checklist only: branch presence does not mean payload semantics are fully known. `a0/a.smali` and `M/a.smali` are byte-identical across REA #37/#38.


- **Outer -98 prompt callback defect (section 445, REA #37/#38):** inbound mode 0 reads prompt UTF plus a second UTF payload, then opens “Ya”/“Tidak” callbacks. Both callback IDs (`0xd8e4d`, `0xd8e4c`) explicitly throw a null reference in `f0/a.e` and emit no response packet. This is distinct from outer -43's functioning “Yes” response. Feature intent and whether a higher UI layer catches the exception remain unverified. Four relevant files are byte-identical across REA #37/#38.


- **Transport edge cases (section 446, REA #37/#38):** inbound parser can return zero-padded truncated payloads after EOF, can spin on repeated zero-byte reads, allocates declared 16-bit/24-bit lengths without a separate cap, and does not validate signed -27 key lengths (must be 1..127 for the XOR code to work). Outbound writer always emits a 16-bit length but still sends the full payload, so bodies >65535 can desynchronize framing. Receive byte counters overcount across partial reads. Safer server-side validation is recommended while preserving the valid wire format. `G/i.smali` and `g0/b.smali` match byte-for-byte across REA #37/#38.


- **Remote asset request/response pairs (section 447, REA #37/#38):** outer -32 requests a background image by signed short ID, preferring the ready secondary connection; its inbound response carries [short ID, int32 byte length, image bytes] and caches the decoded image in `h0/a.m` (with a fallback placeholder on decode failure). Outer -66 requests an animation definition by signed short ID; its response carries [short ID, length-prefixed definition block, signed-byte mode, length-prefixed image block], updates a pending `m/f` definition and caches its image. The nested block reader performs one read, returns null for lengths <=1, and lacks bounds/full-read validation. Eight relevant Smali files are byte-identical across REA #37/#38.


- **Server data bundle and skill refresh (section 448, REA #37/#38):** outer -87 pushes version byte plus six int32-length-prefixed arrays: `NR_dart`, `NR_arrow`, `NR_effect`, `NR_image`, `NR_part`, `NR_skill` (underscore). The client persists them and stores `NRdataVersion`; `b0/l.y0` conditionally reloads local data and emits an outbound outer -28/subcommand 13 message whose response is not yet paired. Separately, outer -28/subcommand 7 delivers `NRskill` (no underscore), parsed by `a0/a.c` and versioned as `NRskillVersion`. This is distinct from outer -28/subcommand 15 map-grid setup. Eight files match byte-for-byte across REA #37/#38.


- **Local skill-use eligibility and timed controller (section 449, REA #37/#38):** `b0/e.G0` applies local eligibility gates (entity status, map/controller state, target availability, cooldown and energy/consumption state) before applying skill animation/action state. The singleton `b0/i` also invokes catalogue index 13 through a timer window generated by `b0/C.j(2000,3000)`. Packet layouts and outer -45 byte meanings remain documented in sections 431, 432 and 438; the exact outbound skill-use request and server combat rules remain open. Nine relevant files match byte-for-byte across REA #37/#38.


- **Outer -99 player-revenge list (section 450, REA #37/#38; end-to-end UI/actions: [Section 22](section-22-outer-minus99-revenge-list-state16.md)):** inbound mode 0 replaces `b0/y.g0` with counted `b0/p` wrappers around player records (`b0/e`: ID, five appearance shorts, name; wrapper: UTF display text + boolean), then enters D=16. The renderer shows the player name and supplied display text, styles rows from the boolean, and the selected-row detail labels that boolean Online/Offline and prefixes the display text with Power. The local menu offers Revenge and Clear; callbacks send outer -99 subcommands 1 or 2 plus the selected entity int32 ID. No client-side acceptance/removal response is established. This is separate from the outer -103 definition-backed list. Seven relevant files match byte-for-byte across REA #37/#38.


- **UI state initializer index (section 451, REA #37/#38):** `b0/y.D` has 21 literal initializer values. Identified: state 1 outer -44 category/item list; state 2 outer -35 Peti/Inventaris chest/inventory; state 4 local Peta/world-map viewer with quest/search marker; state 8 outer 0x5C recent private-message inbox (Pesan); state 11 outer -80 friends list (Teman); state 13 outer -86 trade interface; state 14 outer -91 two-column server-text selector (category unknown); state 16 outer -99 enemy/revenge list (Musuh); state 18 outer -103 definition-backed/flag-change list. States 7 and 17 are auxiliary controllers for narrow outer -44 layouts; state 0 is reset/default. Remaining literal states are still open. `b0/y.smali` matches byte-for-byte across REA #37/#38.


- **Outer -35 chest/inventory screen (section 452, REA #37/#38):** inbound mode 0 replaces `b0/e.u0` with counted `Z/l` item records (definition short, int32 value, two consumed UTF strings, nested `Z/o` parts); mode 1 opens UI state 2 via `b0/y.W0()` and stores a boolean; mode 2 updates one slot's int32 quantity/value and clears it when zero. Indonesian locale confirms a “Peti” (Chest) tab, confirming the Peti (Chest) and Inventaris (Inventory) tabs. Six relevant files match byte-for-byte; exact quantity unit and tab-specific actions remain open.


- **Outer -44 category/item screen (section 453, REA #37/#38):** inbound mode + unsigned-byte category count; each category has a server UTF label and counted `Z/l` items. Item fields vary by mode (0,2,3,4,6,8), followed by nested `Z/o` parts and flags. The client enters UI state 1; narrow layouts can also create a secondary state-7 or state-17 controller. The feature may be a shop/service/quest list, but no fixed label is proven. Six relevant files match byte-for-byte across REA #37/#38.


- **Outer -86 trade flow (section 454, REA #37/#38):** subcommand 0 prompts “[player] wants to trade with you, accept?”; Yes sends outer -86/1 plus entity int32, No closes locally. Inbound -86/1 opens state 13 and requests details via outer -79 + entity ID. State 13 has Inventory, Give and Receive tabs; wide screens use a secondary panel for Receive. Subcommands 2/6 update item-transfer lists and subcommand 7 closes/completes the local UI transition. Eight relevant files match byte-for-byte; server-side validation/finalization and the -79 response remain open.


- **Outer -91 state-14 two-column selector (section 455, REA #37/#38):** inbound signed-byte count followed by two modified UTF strings per row; client stores parallel `K[]`/`L[]`, enters state 14, and renders a two-column list. A guarded D=14 selection path sends outer -91 back with only the selected zero-based row index byte. “Teman”, “Musuh” and “Tidak ada teman” belong to states 11/16, not state 14; its business category and initial list-fetch request remain unknown. Three files match byte-for-byte across REA #37/#38.


- **Outer -76 numbered server-fed list (section 456, REA #37/#38):** mode 0 replaces a signed-byte-counted `Z/a[]` list; each record contains ordinal-prefixed UTF title, UTF detail, signed short, and two booleans, then opens UI state 9. A row action is gated by the first boolean true and second false; outbound outer -76 contains only the selected zero-based index byte. Inbound mode 1 sets the second boolean for an unsigned-byte index. Exact feature label/purpose remains unresolved. `a0/a`, `a0/b`, `b0/y`, and `Z/a` are byte-identical between REA #37/#38.


- **Outer -80 friends list (section 457, REA #37/#38):** mode 0 replaces a counted `Vector<b0/p>` with entity ID, five appearance shorts, name UTF, online boolean and Power UTF; enters state 11. The renderer uses `c0`, empty label “Tidak ada teman”, and the “Teman” tab. Mode 3 updates Online/Offline; mode 2 removes a friend. D=10 callback “Berteman” sends outer -80/1 + peer ID; D11 callbacks send -80/2 to clear, -72 + peer ID/UTF to chat, and outer 0x12 + peer ID for a third action whose server semantics remain unknown. This is separate from the -91 state-14 two-column text list.


- **D=8 “Pesan” recent private-message inbox (section 458, REA #37/#38):** inbound outer 0x5C with sender name + message + peer ID/appearance fields feeds the global `a0:Vector<b0/p>` via `b0/q.F2` and `Z/j.a(type=3)`; the inbox retains at most 20 recent rows. D8 renders sender and message preview, empty label “Tidak ada pesan”; row zero toggles `viewchat`; selected rows offer Chat (outer -72: peer ID + modified UTF) and Berteman (outer -80/1). A separate inbound outer 0x2C carries peer ID + UTF and appends to that entity's own `Z/j` history, not the global inbox. No inbound -72 acknowledgment was identified.


- **D=4 “Peta” world-map viewer (section 459, REA #37/#38):** main-menu `P[4]` label “Peta” enters D=4 through `f1()`; it loads local `/img/map{b0/J.w}.png` (map0/1/2) and renders the player's map representation plus per-map coordinate tables `I2/J2/K2`. The tutorial string directs the player to a blinking map point for a search/quest. D4 open/render/close emits no packet; underlying map/location updates remain outside this UI path.


- **Outer -44 mode 2 / state 17 secondary panel (section 453.7, REA #37/#38):** narrow-layout branch creates `f0/a.d0` and calls `d1()` → D=17, `n0=2`. Renderer `p0()` pages through `b0/e.x0` `Z/l` records. An eligible row can offer “Belajar dengan [value] potential”; callback 0x0BBC sends outer +6, byte 3, short item-definition ID. The category and server-side effect remain unverified.


### 460. Combat damage and HP resolution — shared sink, server-fed deltas, and delayed actor impact

**Evidence:** [`research/evidence/section-25/damage-and-hp-resolution-smali.md`](evidence/section-25/damage-and-hp-resolution-smali.md). Original APK SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

- `b0/e.z(JJZZ)` is the shared player HP/resource application sink: subtracts the first long from `L`, the second from `K`, clamps at zero, and applies hit/miss presentation. It does not calculate the damage formula.
- Player damage arrives through multiple parser paths: outer -10 derives an HP delta from a received new-HP value and updates `K`; outer -11 carries two deltas; outer -60 has an optional player-damage suffix; outer -95 mode 2 routes damage through a `b0/u` attack actor. The actor's `Y` boolean selects immediate versus deferred handling: if false, the amount is stored and the target is bound for later `D()/F()` state/frame processing. `Y` is not established as an impact-frame flag.
- Mob HP is updated from received new-HP fields in outer -95 modes 3 and 5; the parser writes `b0/u.h`, calls `b0/u.E()` to refresh the HP bar, and displays the supplied damage/miss value.
- The outer +54/-60 target-list path and the D2/L0/M0 effect lifecycle are distinct from the HP mutation itself. `b0/u.B()` is a mob hit-reaction state, not an HP decrement.
- Multi-target actor classes `b0/a`, `b0/c`, `b0/d`, `b0/x`, and `b0/s` store server-fed target/damage arrays and call the same `z(...)` sink at animation-specific frames. The relevant producers include `M/a.V`, `M/a.M`, and the shared `a0/a.h` parser helper.
- This closes the client-side trace of the shared `b0/e.z` sink and the principal player/mob HP update paths left open in §07C. Server-side acceptance rules, causal pairing between target-list and damage events, complete special-actor submodes, and live runtime verification remain open.


### 461. Combat projectile/effect update and render chain

**Evidence:** [`research/evidence/section-26/projectile-and-effect-render-smali.md`](evidence/section-26/projectile-and-effect-render-smali.md).

- `m/n.c(IIJJLb0/e;I)` constructs a projectile from a start position, two stored long values, an owner/player entity, and a descriptor index from `b0/l.w1`; it inserts the object into `m/d.b`.
- `m/n.b()` advances the projectile and, at its impact condition, calls `owner.z(firstAmount, secondAmount, true, false)` unless the stored sentinel values suppress damage. The damage is delayed until impact, not calculated by the projectile class.
- `m/n.a(La0/b;)` draws the projectile from its `Z/d` descriptor.
- `m/o.c/d/f/g` create timed/attached sprite effects using `b0/l.y1`; `m/o.b()` updates their frame/lifetime and `m/o.a(La0/b;)` draws them. IDs 0x46, 0x66, and 0xA7 are descriptor/effect indices, not packet opcodes or damage amounts.
- `b0/l.g()` advances the shared `m/d` effect vectors; `b0/l.d(La0/b;)` draws them. This closes the runtime update/render chain for the projectile/effect portion of the §07C follow-up.
- Descriptor loading and asset contents remain outside this block; no code/build/runtime changes were made.


### 462. Mixed mob/player target event: outer -4; outer -112 is separate

**Evidence:** [`research/evidence/section-27/mixed-target-outer-minus4.md`](evidence/section-27/mixed-target-outer-minus4.md).

- The inbound outer -4 branch resolves an acting player, selects a `b0/l.u1` animation descriptor, reads a mob-index array into `L0`, then up to ten player IDs into `M0`; it sets the first targets as `E0/I0`. It carries no damage amount and does not write HP.
- Remote `b0/e.u0()` consumes both arrays into `D2`; `X0()` advances the records and triggers target effects/reactions.
- The local `u0()` builder adds either `I0` to the player vector or `E0` to the mob vector, not both in the observed straight-line path. Its outer -4/+0x43 sender branch requires both vectors; no other outer -4 sender was found. A reachable client-originated -4 request is therefore not demonstrated.
- Outer -112 is a separate handler: mode 0 calls `b0/u.j()`, mode 1 calls `b0/u.A(short)`, and other mode values set `h0/c.c`. It does not populate `L0/M0`.
- Server-side meaning and causal pairing remain unproven; no runtime or server source was used.


### 463. Special multi-target actor modes and delayed player damage

**Evidence:** [`research/evidence/section-28/special-multitarget-actor-modes.md`](evidence/section-28/special-multitarget-actor-modes.md).

- Outer 0x66 dispatches array-bearing modes to `b0/c` (modes 0/1/2) or `b0/a` (modes 3/10); mode 6 and mode 4 are reset/transition paths.
- Outer 0x65 dispatches array-bearing modes 0/1/2/5 to `b0/d`; other modes update position/state. Its mode-4 branch passes null arrays to a setter that immediately dereferences them; the enclosing parser catches the exception, so a successful mode-4 damage/reset effect is not demonstrated.
- The parser resolves player IDs and pairs each with a received long amount. The actor controllers store the arrays and apply them later through `b0/e.z(amount, 0, false, false)` at animation-state gates.
- `M/a.V` delegates outer 0x0A–0x1D to `M/a.M`; the matching `b0/x.I` path stores target/amount arrays and `b0/x.F` applies them at a frame-table match.
- Outer 0x33 in `M/a.V` reads actor ID, mode, coordinates, and repeated playerId/long-amount pairs, then calls `b0/s.l1`; `b0/s.O0` later applies the stored amounts. The upstream opcode is therefore mapped; mode semantics remain open.
- These are server-fed per-player amounts; no shared client-side damage formula is observed. Remaining non-array transitions and semantic mode names remain open.


### 464. Non-array actor transitions and effectdata/100 runtime consumer

**Evidence:** [`research/evidence/section-29/special-actor-transitions-effectdata100.md`](evidence/section-29/special-actor-transitions-effectdata100.md).

- Outer 0x66 mode 6 resets `b0/c`; mode 4 resets `b0/a`; mode 10 additionally passes a short to `b0/a.I(S)`, setting `v0` and `n=5`.
- Outer 0x65 mode 3 updates position and calls `b0/d.K()` (`n=4`, `E0=true)); mode 6 calls `b0/d.I()`; mode 8 updates position and `n=2`; mode 9 clears position fields.
- `b0/d.I()` creates `m/f`, loads effectdata/100 data and image, and sets actor dimensions/state. `b0/d.v()` draws it through `m/f.a(...)`; the stored damage arrays are still applied separately by `b0/d.F()`.
- Outer 0x65 mode 4 passes null arrays to `b0/d.J(...,4)`; that setter dereferences the null array in its mode-4 branch. `M/a.V` catches the exception, so a successful mode-4 damage operation is not demonstrated.
- `b0/l.g()` catches exceptions in its protected actor-update segment and prints the stack trace; this is a static containment observation, not a runtime crash claim.


### 465. Startup, selected server, secondary channel and token login

**Evidence:** [`research/startup-server-login-flow.md`](startup-server-login-flow.md).

- `b0/G` loads cached `NRlink3` or parses the built-in server list, restores `svselect`, and commits the selected host/port/config through `b0/E.i()` into `H/g.b/c`; the selected endpoint replaces the default fallback values.
- Primary `g0/b.t` connects asynchronously. Its key-negotiation response supplies a second UTF host and int port; `G/i.a()` uses those values to connect `g0/b.u`. Both channel objects share the `a0/a.d()` parser singleton. The secondary service's semantic purpose remains unknown.
- Both channels send client-info outer `-29`/subcommand `2`; inbound outer `-29`/subcommand `2` instead carries a UTF server-list string and trailing byte. Direction and payload shape must distinguish them.
- Manual login is outer `-29`/subcommand `1` with UTF username and password, optionally followed by the server-specific `userAo{index}` token and UTF `"a"`.
- With no saved account/token, the client requests a token using outer `-101` (UTF empty string + byte 1). The server's outer `-101` UTF token response is stored as `userAo{index}` and triggers outer `-29`/subcommand `0` (UTF token, UTF empty, UTF `"2.5.0"`, byte 1). A saved token can enter this second stage directly.
- Outer `-28`/subcommand `4` performs the first broad post-login cache/world bootstrap. It reads four version-like bytes into `b0/l.d2/e2/f2/g2`, consumes a fifth byte, loads `NRmap`, `NRskill` and `NRitem0/1/100/101` cache families, then reads a byte count and that many longs into `b0/l.P1`. A separate character-list/create/select exchange has not yet been identified.
- This trace is static; it does not prove server-side acceptance or the exact runtime ordering of asynchronous channel setup and UI transitions.


### 466. First world/map snapshot after login bootstrap

**Evidence:** [`research/startup-server-login-flow.md`](startup-server-login-flow.md), section 6.

- Outer `-28` subcommand `10` clears the prior map tile arrays, reads width/height bytes, then `width*height` unsigned tile bytes into `b0/J.g`, allocates `b0/J.h`, calls `a0/a.g(packet)` and reads a trailing byte into `b0/J.o`.
- `a0/a.g` reads local-player position fields, a count of `Z/X` map records and a count of `b0/u` world-entity records. It creates `b0/d` for records with `C==0x46`; the effectdata selector is the actor's `b0/u.G` (second int constructor argument), not the entity-loop index (first int argument).
- The end of `a0/a.g` updates `b0/J.u` and map state, calls `f0/a.g()`/ `f0/a.j()`, sets `b0/E.y`, and returns to the outer handler.
- This is the first concrete server-fed map/scene snapshot found. It may also serve map transitions; whether it is always the first packet after login and whether a separate character-selection flow exists remain open.


### 467. Server-triggered credential reauthentication

**Evidence:** [`research/startup-server-login-flow.md`](startup-server-login-flow.md), section 4.4.

- Incoming outer `-102` is handled by `LM/a.V`; it reads one byte. Value 0 returns without a request; value 1 clears the local token-login flag and reads saved `acc`/`pass`.
- For value 1, the client sends outer `-29`/subcommand `0`: UTF account, UTF password, UTF `"2.5.0"`, byte 0.
- Therefore `-29/0` is a shared request subcommand with at least two payload modes: token + empty string + version + byte 1; or account + password + version + byte 0. The reason the server asks for reauthentication is not inferable from client code alone.


### 468. Character-creation branch after login

**Evidence:** [`research/startup-server-login-flow.md`](startup-server-login-flow.md), section 4.5.

- Inbound outer type `2` in `a0/a.n` resets relevant world flags, calls `f0/a.j()`, sets `b0/j.o=true` and activates `b0/j`, whose localized UI strings identify it as character creation.
- Create event `0x1f40` validates a nonempty character name of 5–15 characters inclusive and sends outer `-28`, subcommand `2`, UTF name, byte selection row `q`, byte mapped code `t[q][r]`.
- Static mapping matrix: `[[64,30,31],[9,29,32],[6,27,28]]`. The client maintains row/column indices 0–2; the exact user-facing meaning of each option remains unconfirmed.
- Inbound outer type `1` reads a boolean: false reads UTF text and displays it; true clears `userAo{serverIndex}` and restores the login form. Do not label boolean true as a successful login without further evidence.
- Existing-character selection remains unresolved; outer `-28`/subcommand `10` is the first concrete map/world snapshot identified.


### 469. Account profile form and generic server-driven list/input prompt

**Evidence:** [`research/ui-screen-and-account-flows.md`](ui-screen-and-account-flows.md).

- Incoming outer `0x2a` plus one mode byte opens `b0/B`; submit event `0x7d8` sends outer `0x2a` with nine UTF strings: contact field, full-name-labeled field, birth day, four empty placeholders, birth year, birth month. The active UI draws five retained fields; four extra constructor-created input objects are not stored/drawn/submitted.
- The profile validator has a code-observed label mismatch: it applies `Z/Y.r5` email/phone validation to field `h` (labelled full name), while field `l` (labelled phone) is only checked nonempty. Do not silently swap the fields.
- Incoming outer `-125` (`0x83`) opens generic `b0/g`: UTF title, byte count, then repeated UTF label + byte state. It may show a list or a single text prompt depending on `LM/a.m` and count. Client reply is outer `-125`, byte count, repeated UTF selected/entered values.
- This generic prompt is a candidate existing-character selector only when the server supplies a matching title/options; the APK does not hard-code that meaning.


### 470. Server-fed UI panel state: marker overlay and ship panel

**Evidence:** [`research/ui-screen-and-account-flows.md`](ui-screen-and-account-flows.md), sections 5.3–5.4.

- Incoming outer `-127` (`0x81`) is handled by `M/a.U`. Submode 0 reads byte count, that many shorts, then byte + int + short and calls `b0/i.i(shorts, byte, int, short)`. Submode 1 reads byte count and that many shorts, sets `b0/i.i=3`, and stores the array in `b0/i.H`. The class draws `b0/b` marker records associated with `b0/e` entities and animates through `b0/h`; exact user-facing purpose remains open.
- Incoming outer `-105` (`0x97`) updates `b0/K`: sets `o=0`, reads a short into `p`, stores currentTimeMillis in `q`, reads a byte into `h`, then calls `b0/K.f()`. The class loads ship/submarine graphics; the exact meaning of `p/h` remains unknown.


### 471. Guild-name lookup and roster response from world HUD

**Evidence:** [`research/ui-screen-and-account-flows.md`](ui-screen-and-account-flows.md), section 5.7.

- The world HUD/menu controller `b0/y` uses localized `Z/Y.j3` ("Guild name") as a lookup prompt. A nonempty input calls `a0/b.q0(name)`.
- `a0/b.q0(String)` sends outer type `-47` (`0xD1`) with one UTF guild-name string.
- Inbound outer `-47` reads a byte count. Count 0 sets the guild UI message to `Z/Y.y3` ("Cannot find clan") and clears the roster. Nonzero count reads repeated `La/a` records: int, UTF, UTF, short, UTF, UTF, unsigned byte, unsigned byte, int. It then updates guild state flags and calls `b0/y.Q()`.
- This is a guild lookup/roster response, not proof of guild creation. It is separate from character creation (`-28/2`) and the generic list prompt (`-125`).


### 472. Radar refresh, snapshot and delta updates

**Evidence:** [`research/ui-screen-and-account-flows.md`](ui-screen-and-account-flows.md), section 5.1.

- `b0/y.E()` opens radar `b0/A`; when its local nearby list is empty it first sends outer `0x7f`, byte `0` (via `a0/b.d(0,-1)`).
- Incoming outer `0x7f` is handled by `M/a.S`; first byte is submode. Mode 0 reads a short count and radar records: two shorts, four bytes, a conditional actor/coordinate block, two UTF strings, three bytes, then a count of `Z/o` subrecords (each parsed by `a0/a.u` plus one byte). It constructs `b0/r` entries and associated `b0/e`/`b0/u` data, then calls `b0/A.j(list,activeCount)` and `b0/A.f()`. The activeCount argument is incremented for each record whose j byte is greater than zero.
- Mode 1: short record ID + byte updates `b0/r.k`; mode 2: short record ID + byte updates `b0/r.j` and active count; mode 3: short record ID + two bytes updates `b0/r.b/c`; mode 4: int entity ID + short + byte updates `b0/e.d4/h4` for the matching entity.
- The raw field meanings remain partially opaque; do not infer names/semantics from the radar UI alone.


### 473. Dynamic map image/tile retrieval

**Evidence:** [`research/ui-screen-and-account-flows.md`](ui-screen-and-account-flows.md), section 5.2.

- When `b0/D` is the active screen, `h0/h` requests an image index through `a0/b.j0(index)`: outer type `-67` (`0xBD`) + int index.
- Inbound outer `-67` is dispatched by `a0/a`: int index, then `M/a.O(packet)` reads int byte length and allocates/reads that many bytes with one `DataInputStream.read(byte[])` call. The bytes are decoded to `Ld0/a` and stored in `h0/h.c[index].a` (`Z/P` image entry).
- `M/a.O` returns null for lengths <=1 and ignores the actual read count; this is the observed parser contract, not a recommendation to reproduce the bug.
- The direct UI/menu action that activates `b0/D` is still not located.


### 474. Main outbound packet helper inventory

**Evidence:** [`research/outbound-packet-helper-index.md`](outbound-packet-helper-index.md).

- `a0/b.smali` contains 61 methods that construct a `Y/a` packet and queue it through `g0/b.j`; the decoded tree has 272 callsites to those helpers.
- Factory `a0/b.Z(sub)` creates outer `-29` and writes the subcommand; `a0/b.a0(sub)` creates outer `-28` and writes the subcommand.
- The index lists outer packet bytes, primitive body-write order and representative callers. It is structural only; field meanings, conditional/loop bodies, binary tails and direct senders outside `a0/b` remain to be mapped.


### 475. Direct packet constructors outside a0/b

**Evidence:** [`research/direct-outbound-senders.md`](direct-outbound-senders.md).

- A tree-wide scan found 25 methods outside `a0/b` that directly construct `Y/a` and queue through `g0/b.j`.
- They include world HUD/menu actions in `b0/y`, character creation `b0/j`, profile form `b0/B`, ship panel `b0/K`, world manager `b0/l`, shared UI `Z/c`, resource loader `m/l`, app lifecycle `f0/a`/ `a0/a`, and combat/actor senders in `b0/e`.
- The inventory gives source ranges, outer byte and primitive write order. It is not a full semantic schema; combat rows remain assigned to IA_Buenita.


### 476. Named-image request by name (outer 0x42)

**Evidence:** [`research/resource-resolution-and-private-cache.md`](resource-resolution-and-private-cache.md), section 7.6.

- `m/l.b(name, dictionary)` checks an in-memory `h0/f` dictionary and the private-file key `ImgByName_Erree{name}2.5.0`; if the image is missing it decrements a per-entry counter and sends outer `0x42` with one UTF name when the counter reaches zero, then resets it to 200.
- The inbound outer `0x42` branch in `a0/a.n` does not read an image payload. No matching writer for `h0/e.a` or the exact named-image file key has been found.
- The generic outer `-74` resource writer prefixes `x{h}` to the final path segment, which does not directly match the named-image key. Treat the response/cache route as unresolved; do not assume outer `-74` is the response.


### 477. Z/F skill-effect descriptors and named-image resolution

**Evidence:** [`research/evidence/section-39/zf-skill-image-resolution.md`](evidence/section-39/zf-skill-image-resolution.md).

- Outer -45/mode21 passes `Z/F` descriptor records to `b0/e.i()` and `b0/l.l()`; the Z/F records are effect/placement/frame metadata, not direct NR_* table keys. No Smali writer to `Z/F.p/q` was found.
- `Z/h.c()` selects frame arrays from its `f/g/e` fields and builds named-image keys `Skills_{group}_{effect}_{frameId}`. It calls `M/a.q()`, which reaches `m/l.b()`.
- `m/l.b()` checks the in-memory cache, then private file key `{screenId}ImgByName_Erree{key}2.5.0`; on miss it sends outer 0x42 with UTF key.
- The inbound outer 0x42 packed-switch entry `:pswitch_38` in `a0/a.n()` calls `a0/a.t()`: UTF key, byte frame count, int-length byte payload, bitmap decode, then `m/l.a()` in-memory cache insertion. This is the named-image response; the response handler does not call `M/a.Y()` or persist the bytes.
- If the named-image lookup returns null, `Z/h.c()` falls back to `Lg0/a(fallbackId)` → `M/a.z()` → `h0/c.d()` → packaged AssetManager path `/x{screenId}/e/e_{fallbackId}.png`.
- This path is a generic `Skills_` named-image cache plus packaged-asset fallback, not a direct `NR_skill`, `NR_effect`, or `NR_part` table lookup. The independent writer (if any) for the private `ImgByName_ErreeSkills_...` file remains open.


### 478. Outer -10/-11 player damage through the actor vector

**Evidence:** [`research/evidence/section-40/outer-minus10-minus11-actor-player-damage.md`](evidence/section-40/outer-minus10-minus11-actor-player-damage.md).

- Outer -10 reads an unsigned-byte index into `b0/l.G1`, a player entity ID, a received new-HP long, and a new-resource long. It computes `player.L - receivedHP` into `actor.E`, writes the received resource value directly to `player.K`, then uses `actor.Y` as the immediate/deferred gate. Immediate call: `player.z(delta,0,false,true)`; deferred path: `actor.z(player)`.
- Outer -11 reads an unsigned-byte actor-vector index and two longs, clears the local player's `W` and static `b5`, then either calls `localPlayer.z(firstLong,secondLong,false,true)` when `actor.Y` is true or stores both values in `actor.E/F` and binds the local player through `actor.z(localPlayer)`.
- The vector index is not the actor ID: `G1.elementAt(index)` selects the actor. The separate `b0/l.I(actorId)` helper searches by the actor's `w` ID.
- `b0/u.z(player)` binds the player target, sets `D=player`, clears `m0`, sets `Y=true` and `n=3`. The actor update then consumes stored E/F at its own state/frame gates. `Y` is only proven as the immediate/deferred gate; it is not safely named an impact-frame flag.
- Outer -10 derives an HP delta from a received new-HP value; outer -11 carries two deltas. Neither branch computes the server's damage formula.
