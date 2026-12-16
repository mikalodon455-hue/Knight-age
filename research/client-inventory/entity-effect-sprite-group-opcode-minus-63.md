# Entity effect sprite-group lookup: h2, outer -63 and render consumer

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali.

## Prior-document reconciliation

This is an original-APK deep-dive supplement to `protocol-baseline.md` sections 183–185. Those sections already identify the dual use of entity field `h2`, the outer `-63` sprite-list lookup, the separate `m/e` / effectdata path, and the outer `-64` setter. This report adds the exact lazy-request/cache/render-consumer path, the response field table, the `b0/e.d0()` frame selection and the failure/retry behavior.

Related existing reports:
- `entity-model-and-spawn-packet.md` — `a0/a.p` reads `h2) in the shared entity record.
- `dynamic-image-and-effect-resource-protocol.md` — the separate outer `-66` effectdata transfer.
- `map-tile-and-effect-asset-formats.md` — packaged effect data and sprite/frame definitions.
- `bitmap-font-and-image-decoder.md` — `h0/h` image lookup/draw behavior.
- `entity-lifecycle-movement-and-action-updates.md` — entity update and cleanup context.

## 1. The source field and the two independent visual routes

The shared `b0/e` entity record contains signed-short field `h2`. The common spawn parser `a0/a.p(entity,packet)` reads it as the twelfth field in the record. The primary explicit runtime setter is inbound outer `-64` (`0xc0`): it reads entity ID + signed short, writes `h2`, then calls `m/e.a(entity)`.

The same `h2` value feeds two separate client visual paths:

| Path | Trigger / consumer | Payload and cache |
|---|---|---|
| Sprite-group lookup | `b0/e.e0()` during entity rendering | outer `-63`; a short sprite-ID array cached in `La/b.g` |
| Entity-bound effectdata | `m/e.a(entity)` for `201 <= h2 < 2000` | outer `-66` if local effectdata is absent; effect definition/image cache in `m/e` |

These paths share the source ID, not their payload, parser or cache. For IDs in the 201–1999 range, both transfers may be independently relevant. Do not describe outer `-63` as the effectdata protocol; that is outer `-66`.

The other `h2` writes found in the original Smali include feed/server-selection placeholder entities and entity-copy paths. They are not equivalent to the active world-entity setter. The main live-entity sources are the spawn record and outer `-64`.

## 2. Lazy lookup from the entity renderer

The render chain is:

`b0/l.d(La0/b;)` → entity draw pass → `b0/e.c0(La0/b;)` → `b0/e.e0(...)` → `b0/e.d0(...)` → `h0/h.b(...)`.

The `e0()` method checks the entity's `h2`:
- if `h2 < 0`, it skips this group lookup;
- if the entity's `w == 14`, it also skips the lookup;
- otherwise it converts `h2` to a decimal string key and checks static `La/b.g` (a Hashtable).

On a cache miss, the renderer:
1. creates a new `La/b` placeholder with no sprite array;
2. inserts it into `La/b.g` under the decimal `h2` key;
3. constructs outer opcode `-63` (`0xc1`) with one signed short: `h2`;
4. queues the packet through the normal `a0/b` / `g0/b` transport.

The placeholder is inserted before the request is sent. Repeated render calls therefore see the key and do not enqueue another request while the placeholder remains in the cache.

On a cache hit, `e0()` reads the cached `La/b.c` short array. If the array is non-null and the render-pass boolean `p6` is true, it calls `d0(canvas, spriteIds, x, y, ...)`. The lookup/request can therefore happen on a render call even when the current pass does not draw the returned group.

## 3. Outer -63 response schema

The primary inbound dispatcher `a0/a.n(LY/a;)` maps outer `-63` to `pswitch_48`. The response parser consumes:

| Order | Wire type | Use |
|---:|---|---|
| 1 | signed short | group key / `h2` ID |
| 2 | signed byte | number of sprite IDs |
| 3 | repeated signed short | sprite IDs, count times |

Only a positive count enters the array-building branch. The handler creates a `La/b` record, fills its `c:[S` array with the received short IDs, converts the short ID to the same decimal string key and stores the record in `La/b.g`.

This response is a list of sprite IDs, not raw image bytes. Each ID is consumed later by the image/sprite renderer.

## 4. Frame selection and sprite draw

`b0/e.d0(La0/b;[S;IIIZ)` chooses which entry in the returned short array to draw. It branches on the entity animation/state field `w`, with additional checks on `t`, `g0`, facing `F2`, the render-pass flag and the current frame counter `Y2`.

The observed state branches select different frame indices (including fixed indices such as 7, 8, 10, 16, 17, 18, 20, 22 and 23, depending on state). The counter `Y2` is bounded at 10,000 and reset when it exceeds that bound. If the entity has an active `B2:Z/M` descriptor and `H0()` returns a `Z/L[]` attachment sequence, the renderer uses the descriptor/sequence state to adjust the selected frame/offset.

The selected short sprite ID is passed to `h0/h.b(...,La0/b)`. That method draws through the existing small-image/atlas cache. It can resolve local `SmallImage/Small{id}.png` content or use the existing atlas/fallback path; this is downstream image rendering, not another `-63` packet.

The `NR_skill` `Z/M` / `Z/L` descriptor sequence is a separate animation/offset input. Its parser and activation path are already documented in the versioned-resource report and protocol-baseline sections 190–195. It does not replace the `La/b.g` short sprite-group array.

## 5. Cache and failure behavior

The two `La/b` static stores must be kept separate:

- `La/b.g`: Hashtable used by the `h2` / outer-`-63` path. Its keys are decimal strings; its values hold the returned `short[] c`.
- `La/b.f`: Vector of pending one-byte part requests used by the distinct outer-`-62` path and the `b0/I` loading/progress UI.

Outer `-62` is not the `h2` sprite-group request. `La/b.a(record)` sends `-62` with a byte ID and appends the record to `La/b.f`; its response matches a pending record and fills its array. That flow is used by other UI/resource callers. It shares the `La/b` class, but not the `La/b.g` hashtable or the `-63` wire schema.

Observed `-63` edge cases:
- `h2 < 0` and `w == 14` suppress the lookup.
- `h2 == 0` is not excluded: the guard is negative-only.
- a response count of zero or less does not create a populated cache entry;
- because the placeholder was already inserted and the renderer only requests on a missing key, a zero-count response can leave a null-array cache entry that suppresses another request for that key;
- no removal/clear of `La/b.g` was found in the searched original Smali callsites. The cache therefore appears process-lifetime unless another unobserved/reflection path mutates it.

These are static control-flow observations. They do not prove that the server sends zero-count responses or that the placeholder causes a user-visible defect.

## 6. Relationship to the parallel m/e effectdata instance

When `m/e.a(entity)` is called and `201 <= h2 < 2000`, it clears/rebuilds the entity-bound `m/e` instance path using effectdata definitions. That path uses `effectdata/{id}/data` and its image atlas, with outer `-66` as the missing-resource fallback. It is not the same as the `h0/h` sprite group returned by outer `-63`.

Consequently, a single server h2 update can result in:
1. a render-triggered `-63` request for the entity's sprite-ID sequence; and
2. an entity-bound `m/e` instance that may independently need `-66` effectdata.

The existing protocol-baseline section 183 already identifies this dual path. This report supplies the original renderer/cache evidence for the `-63` side.

## 7. Subclass and reachability limits

The base `b0/e.c0()` path invokes `e0()`; `b0/s.c0()` delegates through the base renderer. `Z/z.c0()` has specialized rendering branches, and `Z/u.c0()` is a custom event renderer. Do not assume every subclass reaches the same `e0()` call on every frame.

The request is lazy: an entity record containing `h2` does not itself send `-63`. The relevant entity must reach the base `e0()` renderer, pass its guards and encounter a missing cache key.

## 8. Confirmed vs unresolved

**Confirmed in the original APK**
- Spawn parsing stores `h2`; outer `-64` can replace it and refresh the entity-bound `m/e) effect.
- `b0/e.e0()` lazily requests outer `-63` with a short ID and caches the result in `La/b.g`.
- The response is short ID + signed-byte count + that many signed shorts.
- `b0/e.d0()` selects a frame/sprite ID from the returned array and draws it through `h0/h.b()`.
- The `-63` sprite group and `-66` effectdata are independent protocols/caches.
- The `-62` pending-vector flow is separate from the `h2) hashtable flow.

**Unresolved**
- Official server-side name and meaning of each `h2` value.
- Whether zero-count `-63` responses are valid “no sprite” results or errors.
- Runtime retry/cache behavior after a server response with no sprite IDs.
- Exact user-visible identity of each selected frame index and how the server chooses the array order.
- Runtime proof that each subclass reaches this base renderer in ordinary play.

No APK, Smali or workflow code was changed. All conclusions are static client-side findings from the original APK.
