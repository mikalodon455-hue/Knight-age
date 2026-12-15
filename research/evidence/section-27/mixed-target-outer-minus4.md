# Section 27 — Mixed mob/player target event: outer -4; outer -112 is separate

## Scope and correction

This note resolves a dispatch ambiguity found while following the combat target arrays. The combined mob/player target-list handler is **outer -4**, not outer -112. Outer -112 is a separate small actor/control handler.

Original Chú Bé Rồng APK SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

## 1. Outer -4 inbound handler

Source: `a0/a.smali:19295–19300` dispatches opcode -4 to `:cond_16f`; handler body `38227–38546`.

Payload consumed by the client:

1. `int32 actorPlayerId`: resolve the acting player through `b0/l.D(id)`; if unresolved, close the message and return.
2. The actor's map tile is checked for bit `0x02`.
3. `uint8 animationIndex`: indexes `b0/l.u1` (`Z/M` descriptors); the actor receives `G0(descriptor, 0)` when the tile bit is set, otherwise `G0(descriptor, 1)`.
4. `int8 mobCount`, followed by `mobCount` byte indexes into `b0/l.G1`. The resolved mobs are stored in actor `L0`; the first mob becomes `E0`, and the first target can set the actor's facing field.
5. The parser then attempts up to ten `int32 playerIds`. The successfully resolved prefix is stored in `M0`; if any player is present, the first becomes `I0` and `E0` is cleared.

The event therefore gives one actor both a mob-target array (`L0`) and a player-target array (`M0`), along with an animation descriptor. It contains no damage amount and this branch does not call `b0/e.z` or write HP.

## 2. How the mixed arrays are consumed

Source: `b0/e.u0()`, `b0/e.smali:44888–45089`; `b0/e.X0()`, `21588–22028`.

For a non-local/remote actor, `u0()` consumes both `L0` and `M0` and creates `D2` (`Z/g`) records for both target classes. Each record holds the actor's effect descriptor plus either a mob or player reference. `X0()` later advances those records, triggers the mob hit-reaction path (`b0/u.B()`) where applicable, and creates target-position effects.

This is the mixed-target visual/impact path. It is distinct from HP mutation: outer -4 itself contains target references, not damage values. HP updates still arrive through the separate paths mapped in §460.

## 3. Why the local -4 / +0x43 sender branch is suspect

Source: `b0/e.u0()`, `44018–44885`.

The local builder creates two temporary vectors:

- If `I0` is non-null, it adds the player to the player vector.
- Otherwise, if `E0` is non-null, it adds the mob to the mob vector.

Those branches are mutually exclusive in the observed straight-line construction. The later send logic constructs outer -4 or +0x43 only when **both** vectors have positive size. Therefore those two send branches appear unreachable from this builder absent concurrent mutation or an unobserved state change. The reachable one-vector sends are outer +54 for mob targets and outer -60 for player targets.

A full original-SMALI search found the only outer -4 packet constructor in `b0/e.u0()`; no second client sender was found. The inbound -4 handler is real, but a matching reachable client-originated -4 request is not demonstrated. It is consistent with a server-pushed mixed-target event, but that direction/meaning is not asserted as a server fact.

The +0x43 constructor is in the same both-vectors branch. No corresponding +0x43 inbound handler was identified in the main `a0/a.n` dispatcher or the delegated `M/a.V` paths inspected here.

## 4. Outer -112 is not the target-list event

Source: `a0/a.smali:36854–36941`, sparse-switch entry `:sswitch_10` for outer -112.

This handler reads a mode byte:

- Mode 0: reads a byte actor index, resolves a `b0/u` actor through `b0/l.H(B)`, and calls `j()`.
- Mode 1: reads a byte actor index and a short, resolves the actor, and calls `A(short)`.
- Other mode: reads a byte and writes its boolean value to `h0/c.c`.

This branch does not populate `L0/M0`, does not start `G0`, and does not call `z`. It is a separate actor/global-control message, not the combined target-list packet.

## 5. Established versus unresolved

Established:
- Outer -4 is the inbound combined mob/player target-list event.
- The actor receives a `G0` animation descriptor and stores the two target arrays in `L0/M0`.
- Remote `u0()` consumes both arrays into `D2`; `X0()` processes the resulting target effects.
- Outer -112 is a separate mode-0/mode-1/boolean handler.
- The local -4/+0x43 send branch in `u0()` is guarded by two vectors that the method constructs mutually exclusively; no other -4 sender was found.

Unresolved:
- Server-side meaning and origin of the inbound outer -4 event.
- Whether the two-vector outbound branch was intended for an older/alternate caller or is dead code.
- Whether +0x43 has a parser outside the dispatch paths inspected.
- Exact relation between the mixed-target event and the separate HP-result messages; the client source alone cannot prove causal pairing.

No APK, Smali, workflow, or runtime changes were made.
