# Dynamic image and effect resource delivery protocol

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 APK, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

Relevant code:
- `m/l.smali` — named-image cache and request path.
- `a0/b.smali` — outbound image/effect request builders.
- `a0/a.smali` — inbound image/effect response handlers.
- `M/a.smali` — length-prefixed byte-array reader.
- `m/e.smali` / `m/f.smali` — effect object and data/image parser.

## 1. Named-image request path

`m/l.b(String name, h0/f cache)` looks up an image record by name. When absent, it creates a cache record and attempts a local app-private file lookup using the key pattern:
`{scale}ImgByName_Erree{name}`
through `LM/a.C(String)`.

If the local file is absent or invalid:
- the image record remains without a bitmap;
- a retry counter is decremented;
- when the counter reaches its request threshold, the client creates outbound outer opcode `0x42`;
- payload: one modified-UTF string containing the image name;
- the request is queued through the normal TCP writer.

The new record is assigned a retry counter of 200 after the request is queued. The cache stores the server-provided image bitmap and a one-byte metadata/type value when a response arrives.

## 2. Named-image response: outer opcode 0x42

Inbound outer opcode `0x42` is dispatched to `a0/a.t(LY/a;)`.

The handler reads:
1. image name as modified UTF;
2. one byte of image metadata/type;
3. a length-prefixed byte array using `LM/a.O(LY/a)`;
4. decodes the byte array into a bitmap through `Ld0/a.a(byte[])`;
5. stores the bitmap and metadata in the named-image cache through `m/l.a(name, bitmap, type)`.

The helper `LM/a.O` reads a signed 32-bit byte count, allocates that many bytes and reads from the packet stream. Thus the response body contains an explicit 32-bit image length, separate from the outer TCP frame length.

The inbound frame reader treats opcode `0x42` as one of the special long-payload opcodes and uses its three-byte transformed length header. This is consistent with the possibility of large image responses; it does not mean every image response must exceed 65,535 bytes.

## 3. Effect request path

The effect constructor `m/e.<init>(...)` tries to open:
- `/x{scale}/effectdata/{effectId}/data`;
- `/x{scale}/effectdata/{effectId}/img.png`.

If the data file is unavailable, it invokes `La0/b.H(shortEffectId)`. The outbound builder `H(short)` creates outer opcode `-66` (`0xBE`) and writes the effect ID as one short.

## 4. Effect response: outer opcode -66 (0xBE)

The inbound switch in `a0/a.n(LY/a;)` maps opcode `-66` to a dedicated branch.

That branch reads:
1. effect ID as signed short;
2. effect-definition byte array via `LM/a.O` (32-bit length followed by bytes);
3. one signed byte mode/variant flag;
4. effect image byte array via a second `LM/a.O` call.

It resolves the effect object through `m/e.b(effectId)`. If the mode byte is zero, it wraps the first byte array in a `DataInputStream` and parses it with `m/f.b(DataInputStream)`. If nonzero, it calls the alternate parser `m/f.e(mode, dataBytes)`. The second byte array is decoded as a bitmap and stored in `m/f.a`.

This completes the client-side missing-effect request/response path:
`m/e` cache miss → outbound `0xBE + short effectId` → inbound `0xBE` with ID, definition bytes, mode byte and image bytes → parse effect frames and attach bitmap.

## 5. Protocol framing interaction

Both response handlers run inside the normal TCP frame parser:
- outer frame: opcode + transport-level length + payload;
- inner resource payload: named UTF or effect ID, then explicit 32-bit blob lengths.

For opcode `0x42`, the outer reader uses the special 24-bit transport length form. For opcode `-66`, it also uses the special 24-bit form. The inner 32-bit resource blob lengths are still separately consumed by `LM/a.O`.

This distinction is important for server compatibility: the transport frame size and the resource blob size are two different length fields.

## 6. Confirmed vs unresolved

**Confirmed statically**
- named-image request opcode `0x42`, UTF name payload;
- named-image response reads UTF name, byte metadata and a 32-bit-length image blob;
- effect request opcode `0xBE`, short effect ID;
- effect response reads ID, 32-bit-length definition blob, one mode byte and a second 32-bit-length image blob;
- response handlers update the client's image/effect caches.

**Unresolved**
- full semantics of the image metadata/type byte;
- exact server-side authorization and cache lifetime rules;
- whether the local image cache file is written by another path and its complete on-disk format;
- the semantic meaning of the alternate effect parser mode values;
- exact resource request retry schedule in normal gameplay;
- all other dynamic resource opcodes and their schemas.

No server behavior is inferred beyond the client's observed request/response expectations. No APK or code was modified.
