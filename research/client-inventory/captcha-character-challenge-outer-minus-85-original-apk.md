# Character CAPTCHA challenge: outer -85, image/text state and tap-to-submit

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali.

## Prior-document reconciliation

`protocol-baseline.md` section 209 already identifies outer -85 (0xAB) as a character CAPTCHA: mode 0 transfers image bytes and UTF text, the client responds with a UTF-16 character, and modes 1/2 change local state. This report is an original-APK deep-dive supplement. It adds the exact UI state fields, local background asset, input hit-testing, answer-slot rotation, animation/completion path and separation from the other branches handled by `b0/l.Q0()`.

Related reports:
- `data-driven-effect-instance-lifecycle-and-world-render.md` — the separate `m/e/m/c` engine used for the completion feedback effect.
- `bitmap-font-and-image-decoder.md` — `d0/a` image object and bitmap/font rendering.
- `main-activity-lifecycle-and-input-bridge.md` — Android input dispatch into the game surface.
- `protocol-baseline.md` section 212 — the other `b0/l.Q0()` branch that selects a `Z/K` action/skill and emits outer -45; it is not the CAPTCHA packet.

## 1. Inbound outer -85 modes

The primary inbound dispatcher maps outer `-85` (`0xAB`) to `pswitch_22`. Its first payload byte selects one of three modes.

### Mode 0 — create a challenge

The exact read order is:

| Order | Wire type | Destination / effect |
|---:|---|---|
| 1 | unsigned byte | mode = 0 |
| 2 | unsigned short | image byte length |
| 3 | byte array | image bytes decoded by `d0/a.a(byte[])`, stored as `b0/l.j3` |
| 4 | modified UTF | character string stored as `b0/l.l0` |
| 5 | local initialization | `b0/l.r0 = "-----"`; allocate `q0:int[]` with length `l0.length()`; create a non-null `b0/u` sentinel in `b0/l.v`; clear active screen callback `h0/k.c` |

The parser uses a single `DataInputStream.read(byte[],0,length)` call and does not check the returned byte count. In the normal packet-backed stream this is expected to read the available payload, but a short-read path is not separately handled.

### Mode 1 — transition flag

Sets `Z/w.m = true`. It reads no additional payload.

### Mode 2 — completion flag and button

Sets `Z/w.h = true`, then installs `b0/l.j` into the active screen callback field `h0/k.c`. It reads no additional payload.

The exact server-side meanings of modes 1 and 2 are not named by the client. Their local rendering/cleanup effects are traced below.

## 2. Local background and challenge image

The CAPTCHA screen has two image sources:

- Static local background: `Z/w.a` is initialized from `/mainImage/myTexture2dmobCapcha.png` through `M/a.z()`. The filename is the direct basis for identifying this UI as CAPTCHA-related.
- Dynamic challenge image: the mode-0 byte blob is decoded into a `d0/a` image object and stored in `b0/l.j3`.

The text state is separate from the image:
- `l0`: server-provided UTF string containing the selectable characters;
- `q0[]`: one integer selection/highlight slot per character in `l0`;
- `r0`: locally accumulated answer display, initialized to five dash characters `"-----"`;
- `v`: non-null sentinel used by the world controller to select the CAPTCHA input/render branch.

The client does not derive `l0` from the image or OCR the image; both arrive as separate server payload fields.

## 3. Tap selection and outbound character packet

`b0/l.h()` dispatches into `b0/l.Q0()`, which handles CAPTCHA input when `v != null` and the controller's `U()` gate permits input.

For each character index in `l0`:
1. Reset `q0[index]=0`.
2. Calculate the horizontal hit region from the display width, `l0.length()` and the configured character-cell width `k3`.
3. Use the current pointer/touch coordinates from `f0/a` to determine which character cell is under the pointer.
4. Set `q0[index]=1` for the currently selected cell.
5. When the touch/release flags `f0/a.B` and `f0/a.C` are both active for that cell, read `l0.charAt(index)` and construct an outbound outer `-85` packet.

The outbound payload is exactly one Java `DataOutputStream.writeChar(char)` call. This writes the selected UTF-16 code unit as two big-endian bytes; there is no count, string terminator or other field in the inspected sender.

After enqueuing the character, the client updates `r0` locally:
- convert the current `r0` to a character array/vector;
- remove the first character;
- append the selected `l0` character at the end;
- rebuild `r0` using uppercase characters.

Starting from `"-----"`, this shifts the remaining dash placeholders left and accumulates the chosen characters at the right. The local display therefore reflects the selection sequence while the server receives each character separately. The client does not locally validate whether the selected character is correct.

## 4. Render and mode transitions

`b0/l.d(canvas)` reaches `b0/l.m0(canvas)`, the world-screen draw path for this overlay. When `v) is non-null it:
- positions the challenge image relative to the local player's world `p/q` coordinates and the current map offsets `h1/i1`;
- draws the dynamic image `j3` and the local background `Z/w.a`;
- draws the current `r0` answer string and the selectable `l0` characters using the bitmap-font helper `h0/j`;
- uses `q0[]` to highlight the currently selected character cell.

### Mode 1 local animation

When `Z/w.m` is true, the render path increments `Z/w.i` and updates the challenge position/offset state. At the observed threshold of five render passes it clears `m) and resets `i). This is a local visual transition; no additional packet is sent by this branch.

### Mode 2 local completion

When `Z/w.h` is true, the render path:
1. clears `h`;
2. constructs `m/e(18, x, y, 2, 10, -1)` at the challenge position;
3. submits that instance to `m/c.a()` for the existing data-driven effect layer;
4. clears the `b0/l.v` sentinel;
5. resets the challenge position offsets `Z/w.e/b`.

This is the observed local completion/close path. The effect group 18 is a visual feedback instance; the server's meaning of mode 2 remains unknown.

The active screen callback is set to the existing `b0/l.j` `Z/c` object on mode 2. Its constructor uses callback ID `0x2af9` and the localized button label/image; the final click semantics of that object are not established by this report.

## 5. Q0 is a shared input dispatcher, not a CAPTCHA-only method

The same `b0/l.Q0()` method contains a separate world action/skill-bar branch. When the CAPTCHA sentinel `v) is null and `b0/l.N1` is active, it hit-tests the `W2/V2:Z/K[]` action slots, updates the selected index and calls `b0/l.y(Z/K)` on release. That sender emits the separate outer -45 skill/action message documented in protocol-baseline section 212.

The method also uses a shared `f0/b` gesture-state holder for the drag/radial input path. Those action-bar/drag branches are not part of the outer -85 CAPTCHA exchange and should not be mistaken for additional CAPTCHA payload fields.

## 6. Confirmed vs unresolved

**Confirmed in the original APK**
- Outer -85 mode 0 reads unsigned-short image length, image bytes and modified UTF character string, then initializes `j3/l0/r0/q0/v`.
- The local background image is `/mainImage/myTexture2dmobCapcha.png`; the challenge bitmap is supplied separately by the server.
- `Q0()` hit-tests the character cells, marks `q0[]), sends one selected UTF-16 code unit in each outbound -85 packet and rotates the local five-dash answer display.
- Mode 1 drives a five-render-pass local animation flag.
- Mode 2 triggers `m/e` group 18, clears the CAPTCHA sentinel and installs the existing `b0/l.j` screen callback.
- The skill/action-bar and radial-drag branches share `Q0()` but are separate from the CAPTCHA protocol.

**Unresolved**
- Server validation rules and whether the UTF string is a sequence of available characters, answer positions or another selection encoding.
- Whether the answer always has exactly five characters; the client initializes `r0` to five dashes regardless of `l0.length()`.
- Server meanings of modes 1 and 2.
- Final click semantics of callback ID `0x2af9`.
- Runtime behavior for malformed image lengths, empty strings, repeated taps and out-of-order mode responses.

No APK, Smali or workflow code was changed. This closes the original-APK outer -85 CAPTCHA input/render/completion path statically and keeps it distinct from the skill/action bar branch sharing `Q0()`.
