# Section 40 — Outer -10/-11 player damage through b0/u actor vector

## Scope

This traces the two inbound player-damage opcodes that address active `b0/u` actors by vector index. It complements Section 25's shared `b0/e.z` sink and Section 38's outer -95 actor lifecycle.

Original Chú Bé Rồng 2.5.0 APK SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

## 1. Outer -10 (`:pswitch_58`)

Source: `a0/a.smali:39956–40085`.

Payload and processing order:

1. `unsigned byte actorVectorIndex`: indexes `b0/l.G1` with `Vector.elementAt(index)`; the selected object is a `b0/u`.
2. `int playerId`: resolve target player with `b0/l.D(playerId)`. If no player is found, the packet is closed and the branch returns.
3. `long receivedNewHP`: compute `player.L - receivedNewHP` and store the resulting delta in `actor.E`.
4. `long receivedResource`: write directly to `player.K`. The parser catches a read exception around this field.
5. Inspect `actor.Y`:
   - If true, immediately call `player.z(actor.E, 0, false, true)`.
   - If false, call `actor.z(player)`; this binds the player target so the actor's update path can consume the stored `E` later.

The received HP is an absolute new value from which the client derives a delta. The resource field is assigned directly to K; it is not passed as the second argument to z in this branch.

## 2. Outer -11 (`:pswitch_59`)

Source: `a0/a.smali:40088–40203`.

Payload and processing order:

1. `unsigned byte actorVectorIndex`: indexes `b0/l.G1` to resolve the `b0/u`.
2. Clear the local player's `W` flag and static `b0/e.b5`.
3. Read `long firstDelta`.
4. Read `long secondDelta`; if this read throws, the initialized fallback value remains in use.
5. Inspect `actor.Y`:
   - If true, immediately call `localPlayer.z(firstDelta, secondDelta, false, true)`.
   - If false, store `firstDelta` in `actor.E` and `secondDelta` in `actor.F`, then call `actor.z(localPlayer)` to bind the target for deferred application.

Unlike outer -10, this branch targets the local player and carries two values that are both passed to z or stored in E/F.

## 3. Meaning boundary for the Y gate

Do not call `Y` an impact-frame flag:

- The base `b0/u` constructor initializes it true.
- `b0/u.h(otherActor)` and `b0/u.z(player)` also set it true while linking a target.
- The outer -10/-11 and outer -95/mode2 parser branches use it as an immediate-versus-deferred decision.
- When the deferred path is selected, `b0/u.z(player)` sets `D=player`, clears `m0`, sets `Y=true` and `n=3`; the actor's `D()/F()` updates later consume stored E/F at their own state/frame gates.

The exact semantic name of Y is not established. Its observed parser contract is the immediate/deferred gate.

## 4. Actor identity and manager distinction

- `G1.elementAt(unsignedByte)` is a vector-index lookup.
- `b0/l.I(actorId)` is a different helper that searches the same vector by each actor's `w` ID.
- Outer -95 mode0 creates/attaches actors to this vector; mode1 links actors; mode6 marks an actor for retirement; mode7 clears the owner's F0 pointer and removes matching actor IDs.
- `b0/l.g()` advances actors and `b0/l.d(renderer)` draws them.

## 5. Established versus unresolved

Established:
- Outer -10 converts received new HP to a delta and directly writes the new resource value to K.
- Outer -11 carries two deltas and clears W/b5 before processing.
- Both use an unsigned-byte index into G1 and the actor's Y gate to choose immediate versus deferred application.
- Deferred values are stored on the actor and consumed by its update/state path.

Unresolved:
- Server-side semantics and the exact reason a message arrives through -10 versus -11.
- The semantic name of Y and exact pairing of a given actor animation with a particular damage packet.
- No server source or runtime capture was used.

No APK, Smali, workflow, or runtime changes were made.
