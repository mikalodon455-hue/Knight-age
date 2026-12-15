# Section 26 — Combat projectile and effect update/render chain

## Scope

This continues §460 and closes the runtime-side client path left open in §07C for `m/n.c(...)` and the effect IDs 0x46, 0x66, and 0xA7. It traces object creation, update, impact, and draw calls. It does not inspect or modify the asset loader; descriptor arrays are treated as inputs, avoiding overlap with the separate resource-resolution study.

Source remains the original Chú Bé Rồng APK (SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`).

## 1. Projectile object `m/n`

### Creation

Source: `m/n.smali:275–492`, static `c(IIJJLb0/e;I)V`.

The factory receives:

- start position `x/y`;
- two long payload values, stored on the projectile as its two damage/resource amounts;
- the owning/affected player entity (`b0/e`);
- a projectile descriptor index into `b0/l.w1`.

It resolves the descriptor, computes direction/speed from the start position toward the owner entity, constructs an `m/n` instance, and inserts it into the shared effect/projectile vector `m/d.b`.

The same factory has both damage-bearing and visual-only callers:
- `b0/u.D/F()` and `b0/c.F()` / `b0/d.F()` pass actor/target data and stored damage amounts.
- `a0/a.k(LY/a;)` passes sentinel amounts `-1/-1` with descriptor index 29; that call is a visual-only use, not proof of damage.

### Update and impact

Source: `m/n.smali:1002–1817`, `b()`.

The update method advances the projectile toward the owner and checks the owner/impact state. At impact:

- if the owner is still a valid player and the second stored amount is neither `-1` nor `-100`, it calls `owner.z(firstAmount, secondAmount, true, false)`;
- the sentinel paths suppress that damage application;
- it removes the projectile from the shared vector and can create attached follow-up effects 80/81 through `m/o`.

This is a delayed application path: the damage values are stored at creation, then applied when the projectile update reaches its impact condition. It is not a formula computed by `m/n`.

### Draw

Source: `m/n.smali:569–1000`, `a(La0/b;)`.

The draw method uses the previously selected `Z/d` descriptor and its frame data to render the moving projectile through the common sprite renderer. It does not mutate HP.

## 2. Shared update/draw manager

The projectile and effect objects share the `m/d` vectors.

- World update: `b0/l.g()`, `b0/l.smali:28718–32852`, iterates the effect vectors and calls each object's update method `b()`.
- World draw: `b0/l.d(La0/b;)`, `b0/l.smali:24726–28417`, iterates the draw vector and calls `a(La0/b;)` on its objects.
- `m/n` and `m/o` are both stored in the shared vector `m/d.b`; the world loop, not the network parser, advances and renders them.

## 3. Timed sprite effects `m/o`

Sources: `m/o.smali:44–150` (factories), `270–470` (draw), `472–607` (update).

- `m/o.c(index, x, y, duration)` creates a positioned effect.
- `m/o.d(index, player, duration)` attaches an effect to a player.
- Other factory overloads attach to a mob or use a direct position.
- The factory converts the supplied effect index from 1-based to 0-based and reads the descriptor from `b0/l.y1`.
- `a(La0/b;)` draws its descriptor frames; `b()` advances the frame/timer and removes the effect when complete or when its attached entity is no longer valid.

The IDs 0x46, 0x66, and 0xA7 found in the actor subclasses are arguments to these effect factories. They are descriptor/effect indices into `b0/l.y1`, **not outer network opcodes** and not damage amounts.

## 4. Producers in combat actor classes

The observed callsites separate projectile damage from positioned sprite effects:

- `b0/u.D/F()`: creates `m/n` projectiles using the actor's stored `E/F` amounts and a player target. It also creates periodic positioned effects through `m/o.c`.
- `b0/c.F()` and `b0/d.F()`: create `m/n` projectiles for player targets using their stored per-target long amounts; they also create positioned `m/o` effects during the animation.
- `b0/a.D/F()`, `b0/c.D/F()`, and `b0/d.D/F()`: create the 0xA7 / 0x46 / 0x66 positioned effects through `m/o.c` at actor/target coordinates.
- `b0/x.F()` also emits positioned effects for its target array and animation state.
- `a0/a.k(LY/a;)` creates an `m/n` object with sentinel damage values and descriptor 29, demonstrating that projectile rendering can be used without HP mutation.

The actor classes therefore coordinate three distinct things: animation state, optional projectile-based damage, and timed sprite effects. A sprite effect's existence alone is not evidence that HP changed.

## 5. Damage versus presentation boundary

Combined with §460:

1. Network parsers or actor controllers provide/store damage amounts.
2. `m/n` can defer those amounts until projectile impact and then call `b0/e.z`.
3. `m/o` creates and renders timed sprites but does not call `z`.
4. The generic `b0/l` world loop advances and draws both classes.
5. The IDs 0x46/0x66/0xA7 select visual descriptors; they do not encode damage.

This separates the HP path from the effect/render path and prevents treating every effect ID as a hit event.

## 6. Remaining limits

- Descriptor contents and resource-loading origins in `b0/l.w1` / `b0/l.y1` are outside this block and remain with the resource-resolution study.
- The full semantics of each actor animation mode and every `m/n` caller are not renamed beyond their observed code behavior.
- No server-side source or live runtime capture is available to prove which projectile/effect is emitted for each server event.
- No runtime/device test is claimed.
- No code, APK, or workflow changes were made.
