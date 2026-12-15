# Section 25 — Combat damage and HP resolution

## Scope and evidence boundary

This is a static trace of the original Chú Bé Rồng client, not a patch or optimization.

- Source artifact: `input/game-original.apk`
- SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`
- Decompiled source: `decoded-original/smali/` (580 Smali files)
- No modified Smali, APK, workflow, or runtime test was performed.
- Related existing studies: `section-07a-player-update-b0-e-O0.md`, `section-07b-mob-update-b0-u-D.md`, `section-07c-mob-subclass-updates.md`, `section-07j-target-action-controller-b0-l-x.md`, `section-07k-world-update-b0-l-g.md`, and baseline §§212, 250, 304, 305, 432, 438, 449.

The purpose here is to close the missing client-side link between target/action events and actual HP/resource mutation. Packet names below are numeric opcodes/submodes; no server-side semantics are assumed beyond the fields consumed by the client.

## 1. Common player damage sink: `b0/e.z(JJZZ)V`

Source: `b0/e.smali:46177–46530`.

The method receives two `long` values and two booleans:

- First long: subtracted from `b0/e.L`.
- Second long: subtracted from `b0/e.K`.
- Both counters are clamped at zero after subtraction.
- The booleans are stored in the entity's `V` and `U` flags and influence the follow-up presentation/state path; their domain names are not established here.
- Positive first-long values trigger the hit-state/effect path; zero-or-negative values can display the localized miss text under the method's guards.
- The method also updates the local damage presentation and state flags; it does not calculate an attack formula or resolve a target.

In the skill path, `K` is the resource counter checked against skill costs. In the hit path, `L` is the player HP counter. Treat `z` as the shared **application sink**, not as the damage calculator.

## 2. Player hit by a mob/attack actor

### Outer -10 and -11

Source: `a0/a.smali`, packed-switch branches `:pswitch_58` and `:pswitch_59` (outer -10 and -11; around lines 39940–40210).

- **Outer -10:** reads an attack-actor index into the world actor vector, a player entity ID, a long representing the new player HP, and a long representing the new resource value. The parser derives the HP delta as current `L - receivedHP`, stores that delta on the attack actor's `E` field, and writes the received resource value into the player's `K`.
- If the actor's `Y` gate is true, the parser calls `player.z(delta, 0, false, true)` immediately. Otherwise it calls `actor.z(player)`, which binds the target and lets the actor's update/state path apply the stored amount later. `Y` is not established as an impact-frame flag.
- **Outer -11:** reads an attack-actor index and two long deltas. If the actor's `Y` gate is true, it calls `player.z(hpDelta, resourceDelta, false, true)`; otherwise it stores the values in the actor's `E/F` fields and binds the player target for deferred application. `Y` is an immediate/deferred gate, not a proven impact-frame label.

This is not a local damage formula: the -10 branch derives a delta from a received new-HP value, while the -11 branch consumes received deltas.

### Outer -95, mode 2

Source: `a0/a.smali:29594–30724`, `:pswitch_2b`, mode 2.

The packet identifies an actor player and a target player, then supplies two long fields. The client resolves the actor's current `F0` attack object. If that object has `Y=true`, the target player receives `z(firstLong, 0, false, true)`; otherwise the first long is stored on the attack object and `actorObject.z(targetPlayer)` binds the target for deferred state/frame processing. The second long is consumed but unused in this branch. `Y` is not a proven impact-frame label. The second long is consumed by this branch but is not used in the observed damage application.

### Actor timing

Source: `b0/u.smali:1606–4594`, `4717–5413`, and `9204–9355`.

- `b0/u.z(player)` binds the player as target, sets the actor's target flag, and enters its attack state.
- The generic actor update methods `D()` / `F()` consume stored `E/F` values at their own state/frame gates and call the player's `z(...)` sink. The `Y` boolean is used by parser branches to choose immediate versus deferred handling; it should not be renamed as the impact frame itself.
- The actor's `E/F` long fields are written by inbound parser paths; the original Smali search found no separate local damage-formula writer for those fields.

Thus packet arrival and HP mutation need not occur in the same frame: the client can defer the received amount until the actor animation reaches its impact state.

## 3. Player-versus-player damage in outer -60

Source: `a0/a.smali:32993–33490`, `:pswitch_45` (outer -60).

The branch first resolves an acting player, reads an animation index, then reads a signed target count and player IDs. It stores the resolved target array in `M0`, clears the mob target field, and sets `I0` to the first player target. The actor animation is started through `G0`.

After that target-list portion, the parser may read an optional suffix:

`byte 1, byte submode, int targetPlayerId, long amount, byte flagW, byte flagV`.

For submode 0, the resolved player receives `z(amount, 0, false, flagV)`. Other submodes update the entity's `T/W/V/U` state without entering that same `z` call.

Important distinction: outer -60 is also emitted client-to-server by `b0/e.u0()` as a target-list message. The outbound and inbound schemas are not identical; the inbound parser adds actor identity, animation, a count, and the optional damage suffix.

## 4. Player-to-mob HP updates in outer -95

Source: `a0/a.smali:29594–30724`, `:pswitch_2b`.

Two inbound modes directly update a mob's current HP field:

- **Mode 3:** reads actor ID, mob ID, new mob HP, and damage amount. The actor is linked to the mob target; the parser writes the new HP to `b0/u.h`, calls `b0/u.E()` to refresh the HP-bar percentage/state, and displays the damage amount or miss result.
- **Mode 5:** reads actor ID, animation index, mob ID, damage amount, and new mob HP. It starts the actor animation with `G0`, links the mob target, writes the new HP to `b0/u.h`, calls `E()`, and displays the damage/miss result.

For these paths the client receives the new mob HP and the damage display value. `b0/u.E()` recalculates the mob's displayed HP state; it is not the damage formula.

Mode 2 of the same outer -95 family is the player-target damage path described above. Modes 0/1 and 6/7 manage the associated attack-object lifecycle (creation/linking/clearing); they should not be confused with the HP write itself.

## 5. Target-list and impact-effect lifecycle

Existing source: `b0/e.u0()` at `b0/e.smali:44018–45089`; `X0()` at `21588–22028`; action callers include `e1()`, `Z/E.a()`, and `Z/b.a()`.

- For a local player, `u0()` builds a target vector from the current mob target (`E0`) or player target (`I0`).
- The mob-target path emits outer +54 with target identifiers (byte form, or a -1 sentinel followed by an int for the alternate ID form).
- The player-target path emits outer -60 with int player IDs followed by the local facing byte.
- The method sets its one-shot send latch after the attempt; the observed code does not retry the same send on its caught exception path.
- The local method then creates `D2` records for visual/impact processing. On a remote actor, `u0()` instead consumes the server-populated `L0/M0` target arrays and creates the same kind of records.
- `X0()` advances those records, calls `b0/u.B()` for mob hit reaction, and creates target-position effects. `b0/u.B()` sets the mob's hit-reaction state (including `n=7`, `v=4` under its guards); it does **not** subtract mob HP.

Inbound target-list variants:
- **Outer +54:** resolves the acting player, reads an animation index, starts `G0`, then reads up to ten mob indexes and stores them in `L0`/the current mob-target state. This branch does not itself write mob HP.
- **Outer -60:** resolves the acting player, starts `G0`, reads the player-target array into `M0`, and may then process the separate damage suffix in §3.

These layouts show a client target-list/impact lifecycle, but without server source they do not prove that a particular outbound list is the direct cause of a particular inbound event.

## 6. Special multi-target actor families

The shared player-damage sink `b0/e.z` is also consumed by several animation/actor subclasses. Their target and damage arrays are supplied by parser/helper paths, then applied at animation-specific frames:

- `b0/a.F()` consumes `E0/F0` target/damage arrays; `J(targets, amounts, mode)` stores them. The parser path is the outer 0x66 branch in `M/a.V` (mode 3 or 10); mode 10 is followed by a short passed to `I(S)`.
- `b0/c.F()` consumes its target/damage arrays through `I(...)`; the relevant producer is the outer 0x65 branch in `M/a.V`.
- `b0/d.F()` consumes arrays stored by `J(...)`; its update path applies damage at its specific animation states (including states 13/18). The outer 0x65 parser selects the mode and provides the target/damage records.
- `b0/x.F()` consumes `C0/D0` target/damage arrays set by `I(...)`; the shared `M/a.M` parser handles the relevant 0x0B–0x1D message range and calls this setter for the matching actor path.
- `b0/s.O0()` consumes the arrays stored by `l1(mode, x, y, targets, amounts)`; the producer is the shared `a0/a.h(DataInputStream, boolean)` parser helper. That helper has multiple callers, so this note does not assign a single outer opcode to every `b0/s` payload.

These subclasses apply received long amounts to resolved player entities via `z(...)` when their animation/state gates are met. The client code does not expose a common formula that derives those amounts from attack stats.

Other direct consumers include the `Z/E` and `m/n` effect/projectile paths, which pass already-populated damage/flag fields into `z`. They are consumers of the shared sink, not evidence of an independent server damage formula.

## 7. What is established, and what remains open

Established from the original client:

1. `b0/e.z` is the common player HP/resource application method.
2. Player damage can arrive as a delta, as a new-HP value converted to a delta, or as a per-target long array.
3. Mob HP is updated directly from the new-HP field in outer -95 modes 3 and 5.
4. Mob/actor hit reaction (`b0/u.B`) is distinct from HP mutation.
5. Several actor classes defer applying received damage until a specific animation frame/state.
6. Outer +54/-60 target lists and outer -95 / -10 / -11 / -60 damage updates are separate client message paths; their causal relationship is plausible but cannot be proven from client-only source.

Still open:

- The server-side meaning/acceptance rules for each outer opcode and submode.
- Whether a given target-list emission is paired with one specific damage event or with a separate server simulation step.
- The semantic labels and any untraced variants of the 0x65/0x66 families. Their array-bearing modes are mapped in §463; principal non-array transitions and effectdata/100 runtime use are mapped in §464. The mixed target-list event is outer -4; §462 confirms outer -112 is a separate actor/global-control handler.
- The remaining `b0/s` mode semantics; its observed target/amount producer is now mapped to outer 0x33 in §463.
- The remaining effect/render chain through `Lm/n.c` and effect resources.
- Runtime verification on a live server/device. No such test is claimed here.

No code or build changes were made as part of this study.
