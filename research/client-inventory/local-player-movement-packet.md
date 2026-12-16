# Local-player movement input and outbound packet -7

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 APK, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

Primary code:
- `a0/b.i()` — local-player movement packet builder.
- `Z/X.e(ILjava/lang/Object;)` — input/event listener that calls the builder.
- `b0/e.a0()` — local player/entity singleton.
- `b0/e.Z(int,int,int)` — local position/interpolation update.
- `b0/J.o(int,int)` — map/tile condition check used to set a movement flag.
- `g0/b.j(packet)` — queues the packet to the socket writer.

## 1. Packet identity and wire shape

`a0/b.i()` constructs outer opcode `-7` (`0xF9`). It is a client-to-server local-player movement update.

Payload:
1. one byte flag;
2. x coordinate as signed short;
3. optional y coordinate as signed short.

The flag is selected by `b0/J.o(playerX / 24, playerY / 24)`:
- result 0 → write flag 1;
- nonzero → write flag 0.

The y short is written only when the method's local y-change condition is true. Therefore the exact payload is either 3 bytes (flag + x) or 5 bytes (flag + x + y), excluding the outer transport frame header. The two byte writes visible in Smali are mutually exclusive branches, not two sequential payload bytes.

## 2. Movement gating and deduplication

Before building the packet, the method computes:
- `player.p - player.D1`;
- `player.q - player.E1`.

`D1/E1` are the last-reported position values. The method suppresses sending when the player is already in a movement/transition state or when the coordinate deltas do not require a report. It also checks:
- global movement/action flag `b0/e.a5`;
- UI/game mode flag `a0/a.d`;
- player flag `e`;
- whether `q > 0`;
- player flag `M3`.

When it sends, it updates `D1` and `E1` from the current `p/q` before queueing, then increments `b0/l.M1`. This is a local deduplication/counter path: repeated calls do not necessarily emit repeated movement packets.

## 3. Input callsites

`Z/X.e(...)` is an event callback that invokes `a0/b.i()` after local-player input/state changes. It also sends other control packets depending on the selected interaction:
- `a0/b.M()`: empty outer opcode `-33`;
- `a0/b.h0()`: empty outer opcode `-23`;
- `a0/b.i()`: movement outer opcode `-7`.

The same movement builder is called from several world/controller methods in `b0/l`, so movement reporting is not limited to one UI event.

## 4. Server-to-client movement is separate

Inbound outer opcode `-7` is a different directional use of the same signed opcode: it reads entity ID + x short + y short and updates a remote entity through `b0/e.Z(x,y,0)`.

Do not conflate:
- client → server `-7`: local player movement flag + x + optional y;
- server → client `-7`: remote entity ID + x + y.

The packet number is reused in both directions with different payload schemas. A server implementation must dispatch on direction and connection state, not just opcode.

## 5. Confirmed vs unresolved

**Confirmed statically**
- client movement builder uses outer opcode -7;
- payload includes a one-byte map/tile-derived flag and short coordinates;
- y is conditionally included;
- last-reported coordinates are cached to suppress redundant reports;
- inbound -7 has a separate remote-entity coordinate schema.

**Unresolved**
- precise meaning of the map/tile flag (walkable, transition or another local classification);
- exact set of game states that suppress movement sends;
- the full movement input state machine and timing/rate behavior;
- whether the server echoes, corrects or independently simulates each movement update.

No APK or game code was modified.
