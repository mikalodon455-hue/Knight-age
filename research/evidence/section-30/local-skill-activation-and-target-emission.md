# Section 30 — Local skill activation, outer -45 control byte, and target emission

## Scope

This traces the local combat action from a UI event through the selected skill descriptor, the outbound control packet, the animation frame gate, and the later target-list packet. It distinguishes this from server-driven remote actor animation and from the separate auto-control path.

Original Chú Bé Rồng APK SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

## 1. UI entry into the combat action

Source: `Z/c.smali:1190–3403`, event dispatch method `d()`.

- The sparse-switch entry for event ID `0x1F42` is `:sswitch_8`.
- That branch calls `b0/l.x(true)`, then refreshes the UI through `Lf0/a.c()` and `Lf0/a.d()`.
- This is the observed UI-to-combat-action entry. The event is identified by its dispatch ID and downstream behavior; no user-facing label is inferred from the numeric ID alone.

Other internal callers also invoke `b0/l.x(boolean)`; the method is not exclusive to this one UI event.

## 2. Local eligibility and selected skill

Source: `b0/l.x(Z)`, `b0/l.smali:47939–53249`.

The method performs target/action checks before starting the skill:

- It checks the current player target `I0` and/or mob target `E0`, distance, and map/path conditions.
- It checks the current player/skill state and returns or calls `b0/e.L0()` when the action cannot proceed.
- It uses the current skill descriptor `b0/e.p0` (`Z/K`) and selects the corresponding animation descriptor from `b0/l.u1`.
- At the final action branch it calls `b0/e.G0(selectedDescriptor, mode)`; the mode is derived from the local target/path branch.

This is the client-side selection point. The skill descriptor remains a local object; it is not serialized as a full descriptor in the outbound packet below.

## 3. `b0/e.G0`: local gates, cost, and action-state packet

Source: `b0/e.smali:8282–9595`.

The method first clears the one-shot target-send latch `L2`, then applies local guards: actor status, skill type, target availability, map/controller state, and cooldown/eligibility checks. In the local-player path it updates the current resource counter `K` from the selected skill's `Z/K` and `Z/N` data:

- cost mode `Z/N.d == 1`: subtracts the configured `Z/K.i` amount;
- cost mode `Z/N.d == 2`: writes the specific resource value shown in the method;
- other cost modes: subtract `Z/K.i * player.N / 100`;
- negative `K` is clamped back to zero.

The method then emits one or more outer -45 control bytes through `a0/b.C0(byte)`.

### Outer -45 wire shape

Source: `a0/b.smali:1041–1110`.

`C0(byte)` constructs `LY/a(-0x2d)` (outer -45), writes exactly one byte to the packet body, and sends it through `g0/b.j(packet)`. There is no skill ID, target ID, or full descriptor in this message.

Observed mapping from the selected descriptor's `Z/N.a` category to the one-byte value:

| `Z/N.a` category | Outer -45 body byte | Additional observed action |
|---:|---:|---|
| 10 or 11 | 4 | control-byte send |
| 6 | 0 | sets `b0/l.S=true` |
| 8 | 1 or 3 | toggles `Y0` and timestamps the toggle |
| 13 | 6 | only after the method's local guards; also resets `K2` and sets `x3` |
| 14 | 11 | calls `h1(true)` |
| 3 | 6 | control-byte send |
| 12 | 4 | control-byte send |
| 19 | 9 | control-byte send |

Category 7 has a local effect path in this method but no corresponding outer -45 send in the observed branch. The table records the byte branches found in this method; it does not assign server-side meanings to the categories.

At the end, `G0` calls `v0(descriptor, mode)`.

## 4. Animation descriptor setup

Source: `b0/e.v0(LZ/M;I)`, `b0/e.smali:45091–45577`.

`v0()` stores the requested descriptor, maps its numeric descriptor ID through ranges in `b0/l.u1` to the actual local animation descriptor `C2`, stores the mode in `E2`, and resets the animation-frame counters and temporary animation references. This is why the -45 packet's one-byte category is not the same thing as the local animation descriptor ID.

## 5. Animation completion emits the target list

Source: `b0/e.e1()`, `b0/e.smali:29261–30688`; target sender `b0/e.u0()`, `44018–45089`.

When the local animation reaches its final-frame gate, `e1()` checks the current target/effect state and calls `u0()`. `u0()` uses the one-shot latch reset by `G0` and emits the target-list message:

- mob target: outer +54, with the mob target identifiers;
- player target: outer -60, with player IDs and facing information;
- no eligible target: no target-list send.

This is a separate message from outer -45. The observed local path therefore emits an action-state byte first, then a target-list message at the animation gate. It does not send one combined packet containing skill ID plus target IDs.

The inbound outer -4 mixed mob/player list (§462) is a different server-to-client actor event; the local -4/+0x43 sender branch in `u0()` remains guarded by mutually exclusive target vectors and is not shown as a reachable normal request.

## 6. Separate auto-control path

Source: `b0/i.o(I)`, `b0/i.smali:5328–5601`, plus `b0/h`.

- Argument 2 toggles the `X` auto-control flag and starts/stops a `b0/h` thread.
- Argument 0 can start the descriptor at `b0/l.u1[13]` through `b0/e.G0(..., 0)` and sets a randomized 2–3 second timer.
- This is distinct from the direct UI event `0x1F42 → b0/l.x(true)`; it should not be collapsed into the normal skill button path.

The inbound `a0/a.n` calls to `b0/e.G0` are also distinct: those replay server-supplied actor animations for local/remote entities, rather than originating the local user's action.

## 7. Relationship to the result packets

After target emission, the client consumes separate result messages documented in §§460–463:

- outer -95 modes 3/5 update mob HP;
- outer -60 may carry a player-damage suffix;
- outer -10/-11 and outer -95 mode 2 route player damage through the shared `b0/e.z` sink, sometimes deferred to an actor/projectile impact frame.

The client-side sequence is now mapped from UI event to action byte to target list to result consumers. The server's acceptance rules and the exact server-side association between the -45 byte and the later target list remain unproven.

## 8. Limits

- Numeric category values are mapped to concrete client branches, not named with server semantics.
- The method has other internal callers and automatic sequences; this note identifies the direct UI entry and the principal local path.
- No live packet capture, server source, modified APK, or device test was used.
- No code, APK, or workflow changes were made.
