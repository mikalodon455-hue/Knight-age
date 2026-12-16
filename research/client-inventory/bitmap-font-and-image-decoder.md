# Bitmap font, glyph atlas and image decoding subsystem

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 APK, package `com.bluedragonss.boysss`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

Primary code:
- `h0/j.smali` — font-style definitions, glyph metadata parsing and text rendering.
- `h0/c.smali` — scale-aware image loading, bitmap decryption and fallback.
- `M/a.smali` — wrapper `M/a.z(path)` into `h0/c.d(path)`.

## 1. Font style registry

`h0/j` is a static registry of many predefined font/color styles. Each instance stores:
- the glyph character repertoire string;
- a bitmap atlas (`Ld0/a`);
- a font-metadata path;
- a parsed array of four integers per glyph;
- a height/size value;
- a TTF Paint path for higher display scales.

The character repertoire embedded in the static initializer includes digits, punctuation, Latin letters and extensive Vietnamese accented lowercase/uppercase characters. This is a key compatibility requirement for text rendering and localization: the custom bitmap fonts are not ASCII-only.

The style registry references atlas variants such as:
- `tahoma_7`, `tahoma_7b`, `tahoma_8b`;
- `number`;
- colored and state variants including grey, white, yellow, red, green, blue, brown, purple, focus and unfocus.

The constructor has two rendering modes:
- If `La0/b.h > 1`, it creates an Android `Paint`, loads the requested TTF with `Typeface.createFromAsset`, scales text size by the device scale, applies the requested color and enables antialiasing.
- Otherwise, it loads the bitmap atlas via `M/a.z(imagePath)`, opens the custom metadata file with `M/a.Q(metadataPath)`, and parses glyph rectangles.

## 2. Glyph metadata binary format

For bitmap-font mode, the metadata parser in `h0/j.<init>()` reads:
1. a signed big-endian short glyph count;
2. for each glyph, four signed big-endian shorts, stored as a four-integer record.

The packaged metadata files validate this format exactly:

| File | Size | Count | Bytes explained |
|---|---:|---:|---:|
| `myfont/tahoma_7` | 1,794 | 224 | 2 + 224 × 8 |
| `myfont/tahoma_7b` | 1,794 | 224 | 2 + 224 × 8 |
| `myfont/tahoma_8b` | 1,794 | 224 | 2 + 224 × 8 |
| `myfont/number` | 106 | 13 | 2 + 13 × 8 |

Thus each glyph record is exactly 8 bytes. The four short fields are used by the renderer as source/dimension/advance metadata; the exact individual x/y/width/height/advance mapping should be confirmed by tracing the draw methods `h0/j.a()`, `b()` and `c()` before assigning names to every slot.

The 224-entry metadata tables correspond to the extended Vietnamese-capable glyph repertoire, while the 13-entry `number` table is a compact numeric atlas.

## 3. Scale-specific bitmap assets

The bitmap atlases are not stored at the root `assets/myfont/`; they live under scale roots `assets/x1/myfont/` through `assets/x4/myfont/`.

Direct inventory:
- x1: 26 font atlas PNG files;
- x2: 27;
- x3: 27;
- x4: 27;
- total: 107 scale-specific font atlas files.

The atlas variants repeat across scale roots. The x1 set lacks `tahoma_8b_white.png`, which is present in x2, x3 and x4. The other roots have the same 27-name set in the current inventory.

The three TTF files in root `assets/myfont/` are:
- `chelthm.ttf` (38,788 bytes);
- `barmeneb.ttf` (94,710 bytes);
- `staccato.ttf` (99,552 bytes).

These are selected by font style in the high-scale Paint path; they are not the bitmap glyph metadata.

## 4. Encrypted image asset loader

`M/a.z(String)` delegates to `h0/c.d(String)`.

The image loader constructs the path `/x{scale}{requestedPath}`, where scale is `La0/b.h`. It:
1. opens the selected asset through Android's `AssetManager`;
2. reads the full file bytes;
3. XOR-decodes each byte using a seven-byte static key and a rolling cursor;
4. decodes the transformed bytes into a bitmap through `Ld0/a.a(byte[])`.

The seven-byte key, as stored in `h0/c.<clinit>()`, is:
`[-22, 2, 12, 4, 5, 2, -10]`.

The cursor advances for every byte and wraps modulo 7. If the custom decode path fails or yields no bitmap, the loader falls back to opening the same asset path and calling Android `BitmapFactory.decodeStream()` directly. This is a fallback path, not proof that every image is encrypted.

This is a distinct asset transform from the network packet rolling XOR cipher in `g0/b`; the key, state and implementation are separate.

## 5. Text rendering implications

The bitmap-font style object uses the stored character repertoire to find a glyph index, then draws from the loaded atlas using the metadata rectangle and spacing information. Multiple style instances reuse the same underlying bitmap/metadata paths with different color variants and/or font weights.

The game therefore has a custom text renderer with:
- Vietnamese-aware character mapping;
- bitmap atlases for lower scale factors;
- Android TTF rendering for higher scale factors;
- separate number atlases;
- multiple color/state-specific font skins.

A compatible server should send text content and localization values as protocol data; the client is responsible for rendering them through this custom font subsystem. Do not treat the atlas/metadata as server-owned state.

## 6. Open questions

- Exact semantics of all four glyph-record shorts and the per-character width/advance calculation.
- Complete list and callsite map of the 30+ style instances and their UI usage.
- Why x1 lacks `tahoma_8b_white.png` while the other scale roots include it.
- Whether every atlas uses the seven-byte XOR transform or only selected assets.
- Runtime verification of the high-scale TTF branch versus bitmap mode.

All findings are static. No APK, Smali or runtime behavior was changed.
