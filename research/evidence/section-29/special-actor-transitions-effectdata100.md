# Section 29 — Non-array actor transitions and effectdata/100 runtime path

## Scope

This continues the 0x65/0x66 actor-mode trace from §28. It maps the non-array control transitions and follows the effectdata/100 object only through its actor consumer and draw method. It does not audit the asset loader or infer semantic names for the mode bytes.

Original Chú Bé Rồng APK SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

## 1. Outer 0x66 transitions: `b0/c` and `b0/a`

Parser: `M/a.V()`, branch `:pswitch_5`, `M/a.smali:4807–5076`.

- Modes 0/1/2: resolve the `b0/c` controller, read the player-target/long-amount array, and call `b0/c.I(..., mode)`.
- Mode 6: reset the `b0/c` controller's movement/position fields (`s/r/w0/v0/k/j)) and return without reading a target array.
- Modes 3/10: resolve the `b0/a` controller, read the player-target/long-amount array, and call `b0/a.J(..., mode)`.
- Mode 10 additionally reads a short and calls `b0/a.I(short)`, which stores the short in `v0` and sets the actor's `n` state to 5.
- Mode 4: reset the `b0/a` controller's movement/position fields (`s/r/w0/v0/k/j)); this branch does not call `J(null, null, 4)` and does not enter the null-array issue described for outer 0x65.

The array-bearing modes are covered in §28. The non-array modes above are control/reset transitions; their domain labels are not known.

## 2. Outer 0x65 transitions: `b0/d`

Parser: `M/a.V()`, branch `:pswitch_6`, `M/a.smali:5091–5329`.

- Modes 0/1/2/5: read player-target/long-amount arrays and call `b0/d.J(..., mode)`. Mode 5 additionally sets `w0=true` and `n=2`.
- Mode 3: reads two shorts into the actor's position fields and calls `b0/d.K()`; `K()` sets `n=4` and `E0=true`.
- Mode 6: calls `b0/d.I()`, then reads two shorts into `j/k`.
- Mode 8: reads two shorts into the position fields and sets `n=2`.
- Mode 9: clears the actor's position fields (`r/s/v0/j/k`).
- Mode 4: calls `b0/d.J(null, null, 4)`. As established in §28, `J()` stores those null arrays and its mode-4 path immediately evaluates `array-length` on the target array. The resulting exception is caught by `M/a.V`'s outer `Exception` handler. A successful mode-4 immediate-damage operation is not demonstrated.

## 3. Effectdata/100 runtime consumer

Source: `b0/d.I()`, `b0/d.smali:2477–2605`; draw method `b0/d.v(La0/b;)`, `3297–4038`; helper `m/f.smali`.

Mode 6 calls `b0/d.I()`, which:

- constructs an `m/f` object and stores it in static `b0/d.W0`;
- asks `m/f` to parse `/effectdata/100/data`;
- loads `/effectdata/100/img.png` into `m/f.a`;
- sets actor `n=2` and copies the loaded object's `h/i` dimensions to actor `t/u`.

The actor draw method `b0/d.v(La0/b;)` checks `W0` and calls `m/f.a(..., La0/b)` to draw the effect frames at the actor's current coordinates. The `m/f.a` routine selects frame entries from its parsed data and draws the corresponding image regions. This establishes the runtime consumer and draw path for effectdata/100 without reopening the loader's broader resource-resolution logic.

The damage arrays remain separate: `b0/d.F()` applies stored per-player amounts through `b0/e.z` at its own animation-state gates. The effectdata/100 draw object does not itself mutate HP.

## 4. Exception containment

- `M/a.V()` has an outer `Exception` catch around its dispatch; the outer 0x65 mode-4 null-array exception is absorbed by that handler.
- `b0/l.g()` wraps its actor update segment in an `Exception` catch and prints the stack trace. A failure inside a subclass update can therefore interrupt that update segment for the current tick without escaping the world-update method.
- No live reproduction was performed; this is a static control-flow finding, not a runtime crash claim.

## 5. Remaining limits

- Numeric mode bytes are mapped to their concrete field/state effects, but their intended server/domain names remain unknown.
- The complete mode transition table for all actor classes is not claimed; this note covers the 0x65/0x66 controllers.
- Effectdata/100 asset contents and loader provenance remain outside scope.
- No server source, packet capture, APK modification, or device test was used.
