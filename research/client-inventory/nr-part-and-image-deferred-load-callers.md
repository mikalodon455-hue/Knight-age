# NR_part / NR_image deferred-load callsites

## Scope and cross-references

This is a caller/timing addendum, not a second binary-format description. The formats and table consumers are already documented in:
- `research/resource-resolution-and-private-cache.md` — private keys, versioning and consumer table.
- `research/protocol-baseline.md` — NR_part and NR_image record layouts.
- `research/section-05-create-character-response-and-world-entry.md` and `research/section-06-world-entry-parser-a0-a-g.md` — character-creation and first world-snapshot boundaries.

Source APK: Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`. Static Smali only.

## 1. Loader being called

The shared loader is `b0/l.R()`. It reads the app-private version-suffixed files `NR_part` and `NR_image` through `M/a.C(String)`, then stores their decoded tables in:
- `b0/l.x1`: array of part-group wrappers (`a0/b` objects whose payload is `Z/D[]`);
- `h0/h.a`: fixed five-column image table.

The record schemas are intentionally not repeated here; use the resource documents above.

## 2. Exhaustive direct callers found

A tree-wide exact-reference scan found three direct callsites:

| Caller | Guard / context | Observable surrounding work |
|---|---|---|
| `a0/a.n(LY/a;)` | Inbound outer opcode `2`; calls `b0/l.R()` only when `b0/l.V0 == false). | After the optional load, clears the current modal, sets `b0/j.o=true`, and activates the lowercase `b0/j` screen. The existing Section 05 identifies this as the character-creation screen. Do not label opcode 2 as the completed world-entry packet. |
| `a0/a.f(byte)` | Called from the map/world parser; calls `R()` only when both `b0/l.V0 == false` and `b0/j.o == false). | Resets world/UI state, clears the lowercase character-creation singleton, then applies map/player state through `b0/J.i()` and other map helpers. The uppercase `b0/J` is distinct from the lowercase character-creation screen `b0/j`. |
| `b0/D.i(b0/e)` | Direct call in the panel activation path. | Copies selected entity metadata, clears the related panel state, then calls `R()` before delegating to the superclass activation and applying map-grid state. The architecture/UI documents identify `b0/D` as the world-map panel. |

No other direct `invoke-static {}, Lb0/l;->R()V` callsites were found in the decoded Smali tree.

## 3. The V0 gate lifecycle

The global `b0/l.V0` flag is not just a local “already parsed” boolean. Its direct writers show it participates in the broader resource/world transition:

- Initial field value is false.
- In the inbound outer `-28` / subcommand `4` version comparison, each mismatch between one of the four server version bytes and its local counterpart sets `V0=true` and sends the corresponding resource request. If all four match, the parser can continue through the cached-resource path and invoke `b0/l.y0()`.
- Inbound outer `-112` (`0x90`) has a branch that sets `V0=false` before sending its follow-up control message.
- `b0/l.f()`, the world-manager activation method, sets `V0=true` as part of its final state transition.
- The two guarded callers (`a0/a.n` opcode 2 and `a0/a.f(byte)`) call `R()` only while `V0=false`. The map-panel caller `b0/D.i` calls it unconditionally.

This proves that V0 is shared with the resource-version/bootstrap state machine and the world-manager activation state; it should not be renamed simply to “NR_part loaded” without a wider state analysis.

The other guard in `a0/a.f(byte)`, `b0/j.o`, is the one-shot character-creation transition marker described in Section 05. It suppresses this particular reload while the character-creation-to-world handoff is pending. The opcode-2 path itself opens the lowercase `b0/j` character-creation screen; it is not the first playable-world snapshot. The first concrete map/world snapshot is outer `-28` / subcommand `10`, as documented in Section 06.

These are call-order observations, not proof of when the server originally delivered or updated the files. The files are persisted by the resource-bundle path and parsed later by these consumers.

## 4. Boundaries / unresolved

- Exact writer/clear sites and full lifecycle of `b0/l.V0`.
- Whether every session reaches all three callsites or only a subset.
- Whether the panel caller is reached before or after a first world snapshot in every route.
- The semantic labels of `NR_part` and `NR_image` fields remain those recorded in the resource inventory; this addendum does not rename them.
- No live packet order or runtime load timing was tested.

No APK, Smali or workflow code was modified.
