# Item/appearance catalogue and pending sprite-group loader: outer -47, -46 and -62

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali.

## Prior-document reconciliation

This report extends `protocol-baseline.md` sections 251–255. Those sections already identify:
- outer `-47` (`0xd1`) populating `b0/y.X` with `La/a` records;
- outer `-46` (`0xd2`) mode 1/3 supplying `La/b` metadata and requesting outer `-62`;
- outer `-46` mode 4 updating the local entity's selected `La/a`;
- outer `-62` response as the remaining gap.

The original-APK investigation closes that response gap and traces the pending list into the `b0/y` catalogue view and its `b0/I` loading/preview overlay. This is not a claim that the earlier protocol summaries were absent.

Related reports:
- `entity-effect-sprite-group-opcode-minus-63.md` — the separate `h2` / `-63` sprite-group cache; do not confuse it with this `-62) pending-vector path.
- `bitmap-font-and-image-decoder.md` — `h0/h` sprite/image loading.
- `entity-model-and-spawn-packet.md` — shared entity fields and local-player record.
- `protocol-baseline.md` sections 251–255 — item/catalogue messages and adjacent actions `-50/-51/-52/-53`.

## 1. Outer -47: catalogue records

The inbound dispatcher `a0/a.n(LY/a;)` maps outer `-47` (`0xd1`) to `pswitch_17`. It reads a signed byte count:

- If count is zero, it sets the empty-state string `b0/y.W0 = Z/Y.y3` and clears `b0/y.X`.
- Otherwise it allocates `b0/y.X:La/a[]` and reads one `La/a` record per entry.

Each record is read in this exact order:

| Order | Wire type | Destination |
|---:|---|---|
| 1 | int32 | `La/a.a` |
| 2 | UTF | `La/a.c` |
| 3 | UTF | `La/a.d` |
| 4 | signed short | `La/a.b` |
| 5 | UTF | `La/a.f` |
| 6 | UTF | `La/a.i` |
| 7 | unsigned byte | `La/a.g` |
| 8 | unsigned byte | `La/a.h` |
| 9 | int32 | `La/a.e` |

The handler then sets `b0/y.B0 = true`, clears `D0/C0), and calls `b0/y.Q()` to recompute the panel's count/layout/text state. The code does not provide authoritative business names for every `La/a` field, so the table preserves field names instead of guessing their meaning.

## 2. Outer -46: resource metadata and selection state

The inbound dispatcher maps outer `-46` (`0xd2`) to `pswitch_16`. Its first payload byte is a mode.

### Mode 1 or 3 — sprite-group metadata

The handler:
1. Clears the pending `La/b.f` vector.
2. Reads a signed short record count.
3. For each record, reads `short resourceId`, `UTF name`, `int32 b`, `int32 e`.
4. Checks `La/b.c(resourceId)`, which searches only the pending vector.
5. If not pending, creates a `La/b` record and calls `La/b.a(record)`; this sends outer `-62` with the record ID as one byte and appends the record to `La/b.f`.
6. If already pending, finds the existing record with `La/b.b(resourceId)` and updates its name/`b`/`e` metadata rather than issuing another request.

If the local entity's `Z:La/a` field is non-null, the handler calls `b0/y.q()` to create/show the loading/preview overlay.

### Mode 4 — selected item state

The handler reads a signed short and a UTF string into the local entity's `Z:La/a` record:
- `Z.b` receives the short;
- `Z.d` receives the UTF text.

Other modes do not enter these two branches in the inspected handler.

### Outbound -46 selection callback

`a0/b.G(byte,int,String)` constructs outer `-46` with:
1. mode byte;
2. signed short item/resource ID;
3. UTF string.

The `b0/I.e(1,Object)` callback sends:
- mode 2 with the current `b0/I.l` string when the local entity's `Z) field is null;
- mode 4 with an empty string when `Z) is non-null.

The server-side meaning of mode 2 is not resolved by the inbound handler. Mode 4 is consistent with the inbound mode-4 selected-item update, but runtime/server confirmation is unavailable.

## 3. Outer -62 request and response

### Request

`La/b.a(record)`:
- constructs outer opcode `-62` (`0xc2`);
- writes the record's ID as one byte;
- sends the packet;
- appends the `La/b` record to static pending vector `La/b.f`.

The source ID was read as a signed short from outer -46, but the request writes only its low byte. The response reads it back as an unsigned byte. This indicates the wire key is one byte even though the catalogue metadata field is a short; do not assume IDs above 255 are supported without server evidence.

### Response

The primary inbound dispatcher `a0/a.n` maps outer `-62` to `pswitch_47`. It reads:

| Order | Wire type | Use |
|---:|---|---|
| 1 | unsigned byte | pending group ID |
| 2 | signed byte | number of sprite IDs |
| 3 | repeated signed short | sprite IDs, count times |

If count is positive, the handler finds the pending `La/b` using `La/b.b(id)`. If found, it allocates/fills `La/b.c:[S`. For each positive short ID, it also appends its decimal string to `h0/h.d`.

If count is non-positive, no array is filled. If there is no matching pending record, the handler returns without populating a record. The payload belongs to its own `LY/a` packet object; this early return does not imply that the next network frame is consumed as part of this one.

The response contains a list of short sprite IDs, not raw image bytes.

## 4. Pending list, duplicate handling and cache boundaries

`La/b` is reused by two different resource paths, but its static stores are not interchangeable:

- `La/b.f`: pending vector for the one-byte outer `-62` requests. `La/b.c(id)` and `La/b.b(id)` search this vector only.
- `La/b.g`: Hashtable used by the distinct `h2) / outer `-63` sprite-group path documented in `entity-effect-sprite-group-opcode-minus-63.md`.

Outer -46 modes 1/3 clear `La/b.f` before rebuilding the pending list. The outer -62 response fills `La/b.c` but does not remove the record from `La/b.f`; the pending vector is also the source for the loading/preview UI.

Repeated outer -46 records for an ID already in `La/b.f` update the existing record's metadata and avoid a duplicate -62 request. This is pending-request de-duplication, not a completed-response cache lookup.

The response parser adds positive sprite IDs to `h0/h.d`. A full search of the original Smali found writes and reset sites for this vector but no clear reader/consumer outside those sites; its exact purpose remains unresolved. Do not claim that it drives the image loader without further evidence.

## 5. Catalogue rendering in b0/y

`b0/y.T(La0/b;)` is the larger UI draw routine. When the catalogue view is active, it calls `b0/y.X(La0/b;)`; when the loading/preview overlay is active, it calls `b0/I.a(La0/b;)`.

`b0/y.X()` iterates the `La/a[] X` records from outer -47 and joins each entry to the corresponding `La/b` pending record by resource ID. When the `La/b.c` short array is available, the UI draws its sprite preview using `b0/e.d0()` and `h0/h.b()`. When the group is not ready, the catalogue uses its placeholder/text path instead of pretending that the icon is loaded.

The same `b0/e.d0()` sprite-sequence renderer is used by the entity `h2/-63` effect path, but the source array differs:
- item/catalogue preview: `La/b.f` → `La/b.c` populated by outer -62;
- entity effect sprite group: `La/b.g` → `La/b.c` populated by outer -63.

This shared renderer does not make the two caches or wire messages the same protocol.

## 6. b0/I loading and preview overlay

`b0/y.q()` creates `b0/I` if needed, sets its display string `l` from the current user name, and calls `b0/I.b()` to initialize the overlay. It is called by the outer -46 metadata handler when a local `Z) record exists.

The overlay's lifecycle is integrated into the main `b0/y` UI controller:
- `b0/y.T()` draws `b0/I.a()` when `b0/I.k) is true;
- `b0/y.o1()` updates its scroll position and selected row using `Z/J`;
- `b0/y.q1()` handles its buttons and scroll controls while the overlay is active;
- `b0/I.a()` draws the pending `La/b.f` rows and uses the selected `La/b.c` short array to render a sprite preview through `b0/e.d0()).

The `b0/I` constructor creates two `Z/c` callbacks:
- callback ID 1 selects/confirms the current row;
- callback ID 2 moves the scroll selection.

On callback ID 1, `b0/I.e()` clears the image-ID vector/cache state used by this UI, then sends outer -46 mode 2 or 4 as described above. On callback ID 2 it updates the selected/scroll row and clears the same image-ID/cache state before redrawing. The exact user-facing label of these two buttons is not established by their obfuscated callback IDs alone.

## 7. Image renderer boundary

The `La/b.c` short array contains sprite identifiers. The preview code passes them to `b0/e.d0()), which selects an animation/frame index and ultimately calls `h0/h.b()`. `h0/h` resolves a sprite ID against the existing local small-image/atlas cache and fallback path.

This report does not re-document the `h0/h` decoder or the bitmap/image cache. See `bitmap-font-and-image-decoder.md` for the renderer's local image loading behavior.

## 8. Confirmed vs unresolved

**Confirmed in the original APK**
- Outer -47 populates the catalogue `La/a[]` array with the nine fields and refreshes the UI.
- Outer -46 modes 1/3 rebuild pending `La/b` metadata and issue one-byte outer -62 requests for IDs not already pending.
- Outer -46 mode 4 updates the local entity's selected `La/a` short/string fields.
- Outer -62 response is unsigned-byte ID + signed-byte count + repeated signed shorts; it fills a matching pending `La/b.c` array.
- The pending vector feeds both the catalogue preview and the `b0/I` loading/preview overlay.
- The `-62` and `-63` paths use different static stores despite sharing `La/b` and `b0/e.d0()`.

**Unresolved**
- Official user-facing name and business meaning of the catalogue and its fields.
- Server meaning of outbound outer -46 mode 2 and mode 4.
- Whether zero/negative -62 counts are a valid empty result or an error.
- The consumer, if any, of the `h0/h.d` vector after response IDs are appended.
- Whether resource IDs above 255 can be represented despite the short metadata field and byte request.
- Runtime behavior when responses arrive out of order or a pending record has been cleared/replaced.

No APK, Smali or workflow code was changed. All conclusions are static client-side findings from the original APK.
