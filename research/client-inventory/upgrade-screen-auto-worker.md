# Multi-slot upgrade-style screen and auto-run worker

## Evidence source

Original Chú Bé Rồng Online 2.5.0 Smali tree. Main classes: `b0/i` (screen/state object) and `b0/h` (Runnable worker). The exact localized feature name is not established, so this report calls it an **upgrade-style multi-slot screen** based on the visible text/resource and currency checks.

## Screen identity and data model

- `b0/i` extends `h0/k` and implements the shared UI callback interface `Z/i`.
- Singleton instance is held in static `b0/i.Q`, created by `b0/i.p()`.
- It holds an array `h:[Lb0/b;` of slot/item objects; the auto-run worker iterates indices 0 through 6 (seven slots).
- It loads assets `/e/e_0.png`, `/e/e_1.png`, `/e/e_2.png`, `/e/nut2.png` and `/e/nut3.png`.
- The global localized string table includes `Upgrade`, `Sedang mengupgrade` and `Kamu baru saja mengupgrade`; this screen uses the localized insufficient-currency phrase `Z/Y.i` ("Uang tidak") and appends `Z/Y.u1` ("gold") or `Z/Y.v1` ("gem").

The strings and currency checks strongly indicate an upgrade-related feature, but the exact item category and server-side transaction are not identified here.

## Slot action: `b0/i.n(int slot)`

1. Looks up `h[slot]`; returns immediately if that slot's `b0/b.k` flag is true.
2. Requests sound sample ID 0 through `h0/c.f()`.
3. Chooses a currency balance:
   - if `b0/i.j == 0`, reads `b0/e.h0` (long-valued balance);
   - otherwise sums `b0/e.i0 + b0/e.j0`.
4. Computes the required threshold from `b0/i.m()`, `b0/i.k()`, `b0/i.s`, `b0/i.x` and `b0/i.y`.
5. If balance is insufficient, builds `"Uang tidak " + ("gold" or "gem")` and displays it through `b0/l.E2.a(0, message)`.
6. If balance is sufficient, it updates the selected `b0/b.d` value using `b0/i.q + random(-3..2)`; `b0/C.j(min,max)` uses `Random.nextInt(max-min)+min`, so the upper bound is exclusive.

This method is a local slot animation/state update and insufficient-currency UI path. It does not itself call an outbound packet builder in the inspected method.

## Auto-run worker: `b0/h.run()`

The worker is constructed with the singleton `b0/i` and launched by `b0/i.o(2)`.

- Static `b0/i.X` is the run flag; `b0/i.Y` is a stop-request flag.
- When `o(2)` is called while X is false, it sets X true, creates `Thread(new b0/h(this))` and starts it.
- Calling `o(2)` while X is already true sets Y true to request a graceful stop.
- While X is true and the current screen `Lf0/a.a0` is the singleton Q, the worker sets screen state `r=2`.
- It iterates up to seven slots, calling `n(slot)` and sleeping 300 ms between slot actions. It stops that pass early if screen state byte `i` reaches 5.
- When all seven slots are processed, it waits 800 ms, calls static `b0/i.j(Q)`, then waits 4 seconds.
- If Y is set, it clears X/Y, sets screen state `r=-1` and exits.
- Otherwise it can call `j(Q)` again after the state reaches 5, then waits 1 second before continuing the loop.
- Exceptions are caught and cause the worker to exit.

## Important boundaries

- The seven-slot action loop is client-side UI automation/state progression. It does not prove that the server accepted or completed an upgrade.
- Currency balance fields are read locally; this method does not show how those balances are authoritatively updated.
- The exact network opcode that enters or updates this screen is not identified in this note.
- The feature's exact name and item semantics remain unresolved; the text evidence supports "upgrade" but should not be over-interpreted.

## Remaining work

- Trace the constructors/callers that open `b0/i` and identify the user-visible menu entry.
- Trace the server message handlers that populate `b0/i.h`, `i`, `j`, `q`, `s`, `x` and `y`.
- Trace how `b0/b.d` is rendered and whether it is only an animation or a server-confirmed result.
- Determine whether the seven-slot auto-run action sends any requests indirectly through later state transitions.
