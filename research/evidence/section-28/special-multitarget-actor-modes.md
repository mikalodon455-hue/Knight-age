# Section 28 — Special multi-target actor modes and delayed player damage

## Scope

This continues the client-side HP path from §§460–462. It maps the array-bearing modes of the special actor controllers and their connection to the common `b0/e.z` sink. These are client parser and animation paths; no server-side mode names are inferred.

Original Chú Bé Rồng APK SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

## 1. Outer 0x66 — `b0/c` and `b0/a`

Parser: `M/a.V(LY/a;)`, `M/a.smali:4435–9134`, packed-switch branch `:pswitch_5` (outer 0x66), especially `4807–5076`.

The parser reads an inner mode byte:

- Modes 0, 1, and 2 resolve the `b0/c` controller. They read a signed byte count, then repeated `int32 playerId + int64 amount` records. Each ID resolves to the local player when it matches the local ID, otherwise through `b0/l.D(id)`. The arrays are passed to `b0/c.I(targets, amounts, mode)`.
- Mode 6 resets the `b0/c` controller state and returns without reading a target array.
- Modes 3 and 10 resolve the `b0/a` controller and read the same count-plus-(player ID, long amount) array. The arrays are passed to `b0/a.J(targets, amounts, mode)`.
- Mode 10 additionally reads a short and passes it to `b0/a.I(short)`.
- Mode 4 clears the `b0/a` controller state; it does not carry a target/damage array.

Consumers:
- `b0/c.I()` stores `H0/I0` target/amount arrays and the mode. `b0/c.F()` iterates those arrays and calls `target.z(amount, 0, false, false)` at its state gates (observed branches include controller states 3 and 12; `b0/c.smali:1317–1901`).
- `b0/a.J()` stores `E0/F0` target/amount arrays and the mode. `b0/a.F()` applies those values through the same `z` sink at its animation/state gates (`b0/a.smali:1144–1524`).

The parser supplies per-player long amounts; these methods do not derive them from attack stats.

## 2. Outer 0x65 — `b0/d`

Parser: `M/a.V()`, branch `:pswitch_6`, `M/a.smali:5091–5329`.

The parser resolves the `b0/d` controller and reads an inner mode byte:

- Modes 0, 1, 2, and 5 read a signed byte count followed by repeated `int32 playerId + int64 amount` records, resolve each player, and call `b0/d.J(targets, amounts, mode)`.
- Mode 5 additionally changes controller flags/state after the array is stored.
- Mode 3 reads two shorts and updates the controller's position/state.
- Mode 6 calls the controller's reset/update method and reads two shorts.
- Mode 4 calls `J(null, null, 4)`. This is not a safe reset path: `b0/d.J()` stores the null arrays and then immediately evaluates `array-length` on the target array in its mode-4 branch. The resulting exception is caught by the outer `M/a.V` handler. No successful immediate-damage application is demonstrated for this parser mode.
- Mode 8 reads two shorts and changes the controller's position/state.
- Mode 9 clears controller coordinates/state.

Consumer: `b0/d.J()` stores the target and amount arrays. `b0/d.F()` applies them through `z(amount, 0, false, false)` at its animation states (observed damage loops at controller states 18 and 13; `b0/d.smali:1778–2461`). The state machine, not the parser, decides the impact frame.

## 3. Other special actor producers

### `b0/x` through `M/a.M`

- `M/a.V()` delegates the outer opcode range 0x0A–0x1D to `M/a.M(packet, opcode)` (`M/a.smali:2253–2682`).
- The matching entity path resolves player IDs and long amounts, then calls `b0/x.I(targets, amounts, modeA, modeB)` (`b0/x.smali:1925–2014`).
- `b0/x.F()` applies each stored amount through `z` when its animation-frame table `I0[15]` matches the current frame (`b0/x.smali:1562–1745`).

### `b0/s` through outer 0x33

- `M/a.V(LY/a;)` handles outer opcode 0x33 in its direct dispatch branch (`M/a.smali:4508–4510`, payload handler `8160–8284`).
- It reads an actor ID and resolves/casts the actor to `b0/s`, then reads a mode byte, two coordinate shorts, a target-count byte, and repeated `int32 playerId + int64 amount` records. Player IDs resolve to the local player or through `b0/l.D(id)`.
- The arrays and mode/coordinates are passed to `b0/s.l1(mode, x, y, targets, amounts)`.
- `b0/s.l1()` stores the mode, coordinates, target array, and amount array (`b0/s.smali:1501–1557`).
- `b0/s.O0()` applies the stored amounts through `z(amount, 0, false, false)` at its own update/timing gates (`b0/s.smali:475–1166`).

## 4. Mode-4 anomaly in the outer 0x65 path

The only observed `b0/d.J(...)` callsites are in `M/a.V`: array-bearing modes pass resolved arrays, but the mode-4 branch passes null for both arrays. The setter's mode-4 implementation then dereferences the stored target array with `array-length`. The enclosing `M/a.V` method has an `Exception` catch that absorbs the failure. Static evidence therefore points to an exception/no-op path for this mode, not a successful immediate damage event. Runtime behavior was not tested.

## 5. Common behavior and boundaries

Across `b0/a`, `b0/c`, `b0/d`, `b0/x`, and `b0/s`:

- Target arrays contain resolved player-entity references, paired with long amounts.
- The controllers store those values and later call `b0/e.z(amount, 0, false, false)`; these paths apply HP-like damage but pass zero for the second resource amount.
- The application is tied to actor animation/update states, so parser receipt and HP mutation can be separated in time.
- The amounts arrive as packet/helper data. The observed methods do not implement a common local damage formula.
- Their positioned effects (including IDs 0x46/0x66/0xA7) are separate `m/o` sprite effects, documented in §461.

## 6. Remaining gaps

- This maps the array-bearing modes, not every transition/reset mode in the 0x65/0x66 controllers.
- The exact semantic names for each inner mode are not established.
- Other `b0/s` mode transitions and the exact semantics of its mode byte remain open; the observed target/amount producer is outer 0x33.
- No server source or runtime capture is available to establish how the supplied amounts were calculated.
- No code, APK, workflow, or runtime changes were made.
