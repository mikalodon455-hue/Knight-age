# Map, tile-table and effect asset formats

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 decoded APK, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

This report records static loaders and a direct inspection of the packaged binary files. It does not claim that every map or effect is packaged locally; the client has network-backed resource request paths.

## 1. Packaged map assets

The original APK contains six files under `assets/mymap/`:

| File | Size | Observed structure |
|---|---:|---|
| `39` | 706 B | 2-byte dimensions + 704 cell bytes |
| `40` | 706 B | 2-byte dimensions + 704 cell bytes |
| `41` | 706 B | 2-byte dimensions + 704 cell bytes |
| `mapTable39` | 62 B | 2-byte record count + 10 records × 6 bytes |
| `mapTable40` | 80 B | 2-byte record count + 13 records × 6 bytes |
| `mapTable41` | 50 B | 2-byte record count + 8 records × 6 bytes |

All three map-grid files begin with bytes `32, 22`, which the loader treats as unsigned one-byte width and height. Therefore each has a 32 × 22 = 704-byte cell grid after the two-byte header. The grid bytes are direct cell values; zero is the most common value (451 cells in maps 39 and 40, 463 in map 41).

### Grid loader: `b0/D.j(byte[] mapIds)`

For each map ID in the supplied byte array, the loader opens `/mymap/{id}`, reads:
1. one byte into `Z/v.a[mapIndex]` (width);
2. one byte into `Z/v.b[mapIndex]` (height);
3. exactly width × height bytes into `Z/v.e[mapIndex]`;
4. allocates a same-length companion array `Z/v.f[mapIndex]`.

The same family also has a current-map loader in `b0/J.j()`, which reads `/mymap/{currentMapId}` into `b0/J.a`, `b0/J.b` and `b0/J.g`. Both code paths establish the same two-byte dimension header followed by one byte per cell. Their separate consumers/roles still need to be reconciled.

## 2. Map decoration / tile table format

`b0/D.k(byte[] mapIds)` opens `/mymap/mapTable{mapId}` for each supplied map ID.

The parser reads:
1. a signed big-endian short record count;
2. for each record, three signed big-endian shorts:
   - tile/sprite definition ID;
   - horizontal grid coordinate;
   - vertical grid coordinate.

It resolves the first short through `b0/J.a(id)`, which searches the static tile-definition collection `b0/J.z`. When a definition exists, it copies the definition's sprite/source metadata, multiplies the two coordinates by 24 pixels, and appends a placed map object to `Z/v.g[mapIndex]`. A per-sprite cache in `h0/a.m` is also checked/populated while parsing.

Direct asset inspection confirms the file sizes and record counts:
- map 39: count 10, exactly 10 records;
- map 40: count 13, exactly 13 records;
- map 41: count 8, exactly 8 records.

No trailing bytes remain after those records in the three packaged table files.

The renderer in `b0/D.d(La0/b)` draws placed map objects from `Z/v.g` and uses `h0/a.d(La0/b)` for eligible entries. The map-table records therefore describe additional placed objects/decoration, not the 32×22 base cell grid itself.

## 3. Tile-definition image and atlas loading

`b0/J.j()` reads the current map's `/mymap/{id}` grid header and cell data. Tile-definition objects are looked up by ID in `b0/J.z`; `b0/J.a(int)` performs a linear search and returns null when no matching definition exists.

The map decoration parser copies fields from the tile definition and uses its source rectangle metadata when drawing. The precise full tile-definition bootstrap path and the meaning of every `h0/a` field remain open; the present evidence does not justify naming every field as a texture coordinate, collision property or layer flag.

The client also contains a path for map background PNGs under `/mapBackGround/{...}.png` in `b0/D.k()`. The complete set of map-background asset files and all dynamic download callsites have not yet been enumerated.

## 4. Effect asset directory inventory

Packaged effect metadata is distributed across four asset roots:

| Root | Effect-data subdirectories |
|---|---:|
| `assets/x1/effectdata` | 21 |
| `assets/x2/effectdata` | 21 |
| `assets/x3/effectdata` | 22 |
| `assets/x4/effectdata` | 21 |
| **Total** | **85** |

Most roots contain the same numeric directory IDs (17–23, 34, 38, and 100–109), plus `blue` and `violet`; `x3` additionally contains ID 206. The exact significance of x1–x4 is not established by this pass and should not be inferred solely from directory names.

Numeric effect directories are loaded as paired files:
- `/x{scale}/effectdata/{effectId}/data`
- `/x{scale}/effectdata/{effectId}/img.png`

## 5. Effect data parser: `m/f.b(DataInputStream)`

The effect definition object `m/f` parses the `data` stream in these stages:

### A. Sprite/source-rectangle table

- One signed byte gives the number of sprite records.
- Each record creates an `m/k` and reads five values:
  1. signed byte ID;
  2. unsigned byte x;
  3. unsigned byte y;
  4. unsigned byte width;
  5. unsigned byte height.

These are retained in `m/f.b[]`; the fields are later used with the loaded effect bitmap `m/f.a` to draw source rectangles.

### B. Animation/frame sequences

- One signed short gives the number of sequences.
- Each sequence begins with a signed byte frame count.
- Every frame record reads:
  - signed short x offset;
  - signed short y offset;
  - signed byte sprite-record index.

The parser stores those three parallel arrays in an `LH/b` object per sequence. The drawing method `m/f.a(...)` iterates the chosen sequence, resolves the sprite index against the `m/k[]` table, adds the per-frame offsets to the draw position, and draws the corresponding rectangle from the effect bitmap. This establishes that the effect data contains frame-to-sprite references and positional offsets.

### C. Timing / variant table

- One signed short gives the number of trailing short values.
- The parser allocates `m/f.d[]` and reads that many signed shorts for older effect IDs.
- For effect IDs at or above 201, it additionally groups those short values into up to 16 variant arrays in `m/f.e[][]`, using a 500-based transformation and fallback copying for missing variants.

The exact semantic labels for this trailing table (timing, animation variants, or effect-state selection) are not assigned here without further callsite tracing. The raw read structure is confirmed.

## 6. Effect lookup, cache and network fallback

The main effect object `m/e`:
- resolves an effect ID against a shared cache;
- selects a path rooted at `/x{scale}/effectdata/{id}/data`;
- loads the corresponding `img.png` through the image loader;
- invokes `m/f.c(path)` for ordinary IDs and `m/f.d(path)` for IDs in the 101–199 range (these are two related parser variants);
- stores the parsed effect object in a shared collection.

If the data stream is absent, the constructor calls `La0/b.H(shortEffectId)`. In `a0/b`, that builder creates outer opcode `-66` (`0xBE`) and writes one short. This is direct evidence of a server request for a missing effect definition. It does not by itself establish the server response payload; that must be traced in the inbound dispatcher and the resource delivery handler.

The effect renderer uses the sprite rectangle table and sequence data to draw frames. A callsite-level map of effect IDs, frame durations, scale selection and gameplay semantics remains future work.

## 7. Confidence and remaining work

**Confirmed from static code and packaged files**
- map grid dimensions are stored as two one-byte values;
- the grid contains width × height one-byte cell values;
- map tables are a short count followed by three-short records;
- map table placement coordinates are multiplied by 24;
- effect data contains sprite rectangles, sequences of offset/index triples and a trailing short table;
- missing effect data triggers outbound opcode `0xBE` with the effect ID as a short.

**Still unknown**
- semantic meaning of each map-grid cell byte and the companion `Z/v.f` values;
- complete tile-definition bootstrap and all `h0/a` field semantics;
- full background-image inventory and download contract;
- exact x1–x4 scale/variant selection rules;
- exact meaning of the effect trailing short table and every effect action/loop rule;
- inbound response opcode and payload schema for missing effect resources;
- runtime confirmation of resource cache hit/miss behavior.

All findings are static; no game code or APK was changed.
