# Game-surface frame tick: f0/a.a()

## Scope and cross-references

This document fills the method-level gap left in `research/whole-apk-architecture-map.md`: the per-frame orchestration method on the concrete game surface. It does not re-document:
- Android Activity lifecycle and the SurfaceHolder/thread setup;
- the full `g0/e.onDraw()` renderer;
- individual `h0/k` screens, HUD panels or callback IDs;
- the internal world update/draw methods `b0/l.g()` and `b0/l.d()`;
- the packet formats already indexed in the TCP/outbound helper reports.

Source APK: Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`. Static Smali only.

Primary methods:
- `g0/d.run()`: frame thread.
- `f0/a.a()`: concrete per-frame tick override.
- `g0/e.onDraw(Canvas)`: separate draw phase, covered by the architecture/render reports.

## 1. Call chain and cadence

`g0/d` is a Thread with:
- `a`: the SurfaceView receiving the Canvas;
- `b`: its SurfaceHolder;
- `c`: loop flag;
- `d`: the view object whose update method is invoked.

In `run()`, the thread:
1. prepares a Looper;
2. measures elapsed time from the previous loop;
3. sleeps for the remaining part of a 30 ms target interval, or 1 ms when the interval has already elapsed;
4. locks the SurfaceHolder Canvas;
5. if a Canvas is available, calls `g0/e.a()` on `d` (virtual dispatch reaches `f0/a.a()` on the game view);
6. calls `g0/e.onDraw(Canvas)` on the SurfaceView object;
7. posts/unlocks the Canvas;
8. stores the elapsed frame time and repeats while `c` is true.

The tick and draw phases are therefore sequential on this frame thread when a Canvas is successfully locked. If `lockCanvas()` returns null, neither the tick nor the draw call occurs in that iteration.

## 2. f0/a.a() — confirmed per-frame orchestration

The method is a 743-line Smali body. Its work is guarded by shared screen state, frame counters and timestamps. It is not the world simulation itself: it coordinates several existing managers and calls the active screen's update hooks.

### Phase A — deferred map-image requests

- When the active screen is the singleton `b0/D`, every second tick (`M % 2 == 0)) the method checks `h0/h.g`. If nonempty, it removes the first `Z/P` entry and calls `a0/b.j0(index)`.
- A separate delayed branch checks `f0/a.w0 == 2`, the deadline `x0`, an even frame counter and a non-null active screen. If the deadline has passed, it clears certain world transition flags when the active screen is `b0/l`, then also removes and sends one queued image index.
- This is a one-entry-per-eligible-tick drain, not a bulk request loop.

`a0/b.j0(int)` sends outer opcode `-67` (`0xBD`) with one int index. The UI/resource report already documents the response path and the `b0/D` panel; this file records only the scheduler caller.

### Phase B — wall-clock counters and queued text

- The instance timestamps `l` and `m` are advanced by 1000 ms when the current wall clock has passed them; they are advanced by one second per qualifying tick rather than assigned directly to the current time.
- Every fifth frame, the method snapshots the current time into static `s`.
- A string queue `r0` is drained one item at a time only while `c1` is null. The first string becomes `c1`; `d1` is initialized from screen-width state `T - 60`; `y0` is set to `-1`; then the queue head is removed.
- `b1` increments each frame. At a one-second boundary, it is compared with `0x22` to adjust the instance counter `j`, then reset. The code does not establish a user-facing name for these counters.

### Phase C — timed network messages and rate flags

When `b0/l.c4` is true, the method compares the two static timestamps `a0/b.c` and `a0/b.d` with the current time. If the respective threshold branch passes, it calls:
- `a0/b.s0()`: queues empty outer opcode `-120` (`0x88`) and updates `a0/b.c`;
- `a0/b.t0()`: queues empty outer opcode `-121` (`0x87`) and updates `a0/b.d`.

The method also maintains two time-window flags:
- `P`: set when at least `0x30C` ms have elapsed since `R`, unless already set; otherwise cleared;
- `Q`: set when at least `0x1E78` ms have elapsed since `S`, unless already set; otherwise cleared.

These flags are exposed to other engine methods. The exact server meaning of the empty -120/-121 messages and the semantic purpose of P/Q are not inferred here.

### Phase D — frame counter and local transient queue

- Positive `N` is decremented once per tick.
- `M` is incremented once per tick and is used by multiple modulo gates in this method.
- The transient vector `s0` is cleared each tick.
- If the delayed screen-state gate is active, the method checks the size of `m/e.C` but does not mutate that vector in the observed statement.

### Phase E — input/control and active-screen hooks

The method updates the two shared `b0/y` controller instances `c0` and `d0`:
- invokes `o1()` on the secondary controller when its active flag is true;
- uses the controller's stored rectangle and `f0/a.o(IIII)` hit-test helper to set `v0`;
- invokes `q1()` on the selected controller based on the hit-test and overlay conditions;
- invokes `r()` when its `h0/b` child has its active flag set;
- can invoke `M()` on the primary controller when a secondary rectangle condition and shared flags pass.

These are calls into the UI controller already covered by the separate screen inventory. This report does not rename their panels or re-document their callback behavior.

Then:
- if global flag `t` is false, calls `g()` on the current `h0/k` screen;
- if the primary `b0/y` overlay is inactive and `m/b.I` is null, calls `h()` on the current screen;
- invokes `Z/v.h()` every tick.

Thus `h0/k.g()` and `h0/k.h()` are the active-screen update/input hooks called by the engine; they are not the drawing phase. The draw phase is `g0/e.onDraw(Canvas)`.

### Phase F — auxiliary timed state and world HUD

- `h0/c.e()` is called and its counter `a` is conditionally advanced; global `M/a.k` gates a 20-step cycle that resets the counter and flag.
- If `b0/H.b` is true, `b0/H.e` is decremented and `b0/H.a()` is called when it reaches zero.
- When the active screen is the world manager `b0/l`, the method updates the text/scroll counters `d1`, `y0`, `k` and `c1` using the font/resource helper `b0/y.k2`.
- In the same world-manager condition, it invokes `d()` on `b0/l.E2` and `b0/l.F2` if those helpers are non-null. Their own behavior is outside this engine-tick report.

### Phase G — exception handling and completion flag

A broad `Exception` handler catches failures from the main tick body and sleeps for 1 ms. The method then clears static `f0/a.D` and returns. The code does not rethrow the caught exception from this method.

This is a static observation of exception containment; it does not prove that every error is harmless or that later frame work will remain valid.

## 3. Direct call surface of the tick

The principal direct calls made by `f0/a.a()` are:

| Target | Role established here |
|---|---|
| `a0/b.j0(int)` | Dequeue and send one map image request. |
| `a0/b.s0()`, `a0/b.t0()` | Send empty outer -120 / -121 messages and update send timestamps. |
| `b0/y.o1()`, `q1()`, `r()`, `M()` | Advance/toggle the shared UI controller(s); detailed UI behavior is reserved/documented separately. |
| `h0/k.g()`, `h0/k.h()` | Current screen update/input hooks under global guards. |
| `Z/v.h()` | Shared per-frame helper update; exact domain semantics remain in its own class analysis. |
| `h0/c.e()` | Timed auxiliary counter/state. |
| `b0/H.a()` | Expiry callback when its countdown reaches zero. |
| `b0/q.d()` | Advance the two world-manager helper instances E2/F2. |

No direct call to `b0/l.g()` appears in this method body. The world update path is reached through the active screen's virtual `g()` hook; the architecture map and Section 07 describe the implementation side.

## 4. Confirmed vs unresolved

**Confirmed statically**
- The frame thread calls the game view's `a()` tick before drawing when Canvas locking succeeds.
- The frame loop targets approximately 30 ms per iteration, with a 1 ms fallback sleep when over budget.
- The tick increments `M`, uses modulo gates, advances one-second counters and drains certain queues one item per eligible tick.
- The `b0/D` map-image request queue is serviced from the tick, using outer -67 requests.
- Empty outer -120 and -121 messages are sent from the `c4`-guarded timed branch.
- The active screen receives virtual `g()` and conditionally `h()` calls; these are distinct from Canvas drawing.
- Exceptions in the tick body are caught and followed by a short sleep; the completion flag `D` is cleared.

**Unresolved**
- Semantic names for most static timing flags/counters (`P/Q/N/M/b1/j/k)).
- Server-side meanings of outer -120 and -121.
- Whether the two timestamp comparisons are keepalive, watchdog, or another protocol mechanism; this document does not infer a label.
- Full meaning of `Z/v.h()`, `h0/c.e()` and `b0/H.a()` beyond their call timing.
- Exact lifecycle ownership for the frame thread stop flag `g0/d.c`; the architecture report already flags this as open.

No APK, Smali or workflow code was modified.
