# Original client audio subsystem

## Evidence source
## Scope and cross-document boundary

PR #2 section 16 documents the user-facing local-settings sound toggle. This report follows the underlying audio engine, asset slots, persistence key, music-player reachability and all direct SoundPool callers. Calls originating inside combat/effect systems (including Z/h, m/n and m/e) are recorded here only as sound ID/volume edges; their state machines remain in their assigned reports and reservations. The current callsite table is therefore an audio cross-cut, not a second analysis of those callers.


Original Chú Bé Rồng Online 2.5.0 APK, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`. Asset files were inspected directly; durations/codecs were read with ffprobe. Runtime playback has not been tested.

## Audio asset inventory

### Music

| Asset | Codec / format | Sample rate | Channels | Duration |
|---|---|---:|---:|---:|
| `music/0.mp3` | MP3 | 22,050 Hz | 2 | 3.822 s |
| `music/1.wav` | PCM unsigned 8-bit WAV | 44,100 Hz | 1 | 2.806 s |
| `music/2.mp3` | MP3 | 22,050 Hz | 2 | 1.690 s |

### Sound effects

The `sound/` directory contains 30 numbered files, IDs 0–30 except ID 5. WAV and MP3 are mixed; durations range from about 0.186 s to 2.412 s.

| ID | Asset | Codec | Sample rate | Channels | Duration |
|---:|---|---|---:|---:|---:|
| 0 | `0.wav` | PCM s16le | 48,000 | 1 | 0.229 s |
| 1 | `1.wav` | PCM s16le | 48,000 | 1 | 0.336 s |
| 2 | `2.wav` | PCM s16le | 44,100 | 1 | 0.186 s |
| 3 | `3.wav` | PCM s16le | 44,100 | 1 | 0.202 s |
| 4 | `4.wav` | PCM s16le | 44,100 | 1 | 0.769 s |
| 5 | missing | — | — | — | — |
| 6 | `6.wav` | PCM s16le | 44,100 | 1 | 0.418 s |
| 7 | `7.wav` | PCM s16le | 44,100 | 1 | 0.249 s |
| 8 | `8.wav` | PCM s16le | 48,000 | 1 | 0.288 s |
| 9 | `9.wav` | PCM s16le | 44,100 | 1 | 0.197 s |
| 10 | `10.wav` | PCM s16le | 44,100 | 1 | 0.287 s |
| 11 | `11.wav` | PCM s16le | 44,100 | 1 | 0.209 s |
| 12 | `12.wav` | PCM s16le | 48,000 | 1 | 1.848 s |
| 13 | `13.wav` | PCM s16le | 44,100 | 1 | 0.209 s |
| 14 | `14.wav` | PCM s16le | 48,000 | 1 | 0.360 s |
| 15 | `15.wav` | PCM s16le | 22,050 | 1 | 0.549 s |
| 16 | `16.wav` | PCM s16le | 48,000 | 1 | 0.768 s |
| 17 | `17.wav` | PCM s16le | 22,050 | 1 | 0.679 s |
| 18 | `18.wav` | PCM s16le | 22,050 | 1 | 0.496 s |
| 19 | `19.wav` | PCM s16le | 22,050 | 1 | 0.836 s |
| 20 | `20.wav` | PCM s16le | 48,000 | 1 | 0.648 s |
| 21 | `21.wav` | PCM s16le | 22,050 | 1 | 1.057 s |
| 22 | `22.wav` | PCM s16le | 22,050 | 1 | 1.061 s |
| 23 | `23.mp3` | MP3 | 44,100 | 2 | 1.750 s |
| 24 | `24.wav` | PCM s16le | 44,100 | 2 | 0.390 s |
| 25 | `25.mp3` | MP3 | 16,000 | 1 | 2.412 s |
| 26 | `26.wav` | PCM s16le | 16,000 | 1 | 0.684 s |
| 27 | `27.mp3` | MP3 | 44,100 | 2 | 2.247 s |
| 28 | `28.mp3` | MP3 | 48,000 | 2 | 0.288 s |
| 29 | `29.mp3` | MP3 | 48,000 | 2 | 0.288 s |
| 30 | `30.wav` | PCM s16le | 22,050 | 2 | 0.534 s |

No byte-identical duplicate sound files were found in this directory.

## Loader and runtime structures

### Initialization: `h0/c.i()`

- Allocates a three-element `MediaPlayer[]` in `LM/a.g`.
- For music indices 0, 1 and 2, attempts `AssetManager.openFd("music/" + index + ".mp3")`; if that fails, tries the same path with `.wav`.
- Uses the `AssetFileDescriptor` file descriptor, start offset and length with `MediaPlayer.setDataSource(fd, offset, length)`, then calls `prepare()`.
- Allocates 39 `SoundPool` instances using constructor arguments `(1, 3, 0)` (one max stream per pool, stream type 3, quality 0) and a 39-element sample-ID array in `LM/a.h` and `LM/a.i`.
- For sound indices 0 through 38, tries `sound/{index}.wav`, then `sound/{index}.mp3`. If both paths fail with an I/O error, stores sample ID `-1` for that index.
- Registers `g0/c` as `OnLoadCompleteListener`; its callback is currently empty.

### Playback helpers

- `LM/a.K(trackIndex, loop)`: pauses any currently playing music players, sets the selected track volume to 0.3 on both channels, sets looping, seeks to position 0 and starts it. An `IllegalStateException` is caught and printed.
- `LM/a.L(soundIndex, volume)`: if the SoundPool array exists and the temporary effect-suppression flag `LM/a.k` is false, plays the sample ID stored at that index with the requested left/right volume. It catches `IllegalStateException`.
- `h0/c.k()`: pauses music player index 2 if it is playing.
- `h0/c.b()`, `h0/c.f()`, `h0/c.h()` and `h0/c.c(boolean)`: convenience wrappers that play fixed SoundPool IDs at specified volumes or select between IDs according to the boolean/settings path.

### Initialization and settings callsites

- `b0/G.g()` calls `h0/c.i()` when the game sound-enabled flag `Lf0/a.j1` is true, then updates the associated audio/menu state.
- `b0/y.o1()` contains the user-facing sound toggle path. Turning sound on calls `h0/c.i()` and persists the `isPlaySound` setting through `LM/a.Z(...)` → `LM/a.Y(...)`, which writes a one-byte file named `isPlaySound2.5.0` in the app's internal files directory. Turning it off pauses/releases MediaPlayers, clears the SoundPool/MediaPlayer arrays and writes the disabled value through the same file path.
- `Z/V` reads/writes the shared `LM/a.g` MediaPlayer array and invokes `LM/a.K()` to switch tracks during scene/music-state transitions. Its update method directly pauses/starts player index 0 under its state conditions.
- The two direct `LM/a.K()` callsites (`Z/V.<init>` and `b0/l.f`) pass track index 0 and loop flag false.
- `h0/c.k()` pauses music player index 2; several game-state methods in `b0/e` call it during specific transitions.

## Confirmed mismatch between loader capacity and packaged files

The loader allocates 39 sound slots and tries IDs 0–38, but the packaged `assets/sound/` directory contains only 30 files: IDs 0–4 and 6–30. Therefore IDs 5 and 31–38 have no matching file in this APK and their load attempts fall through to sample ID `-1` (assuming the observed `openFd` exceptions are the normal missing-file path). This is a static path/count mismatch, not a runtime crash claim.

## Remaining work

- Trace every `LM/a.L(index, volume)` callsite to build the full gameplay sound-ID map (UI, combat, movement, environment).
- Trace all `LM/a.K(trackIndex, loop)` callers and determine which scenes select tracks 0/1/2.
- Verify whether the missing IDs are intentionally reserved, legacy holes or assets expected from an external update.
- Runtime-test playback, load failures, mute behavior and lifecycle cleanup only with the original client in a controlled environment.


### Additional loader observations

- The three music slots are separate `MediaPlayer` objects. `LM/a.K()` pauses all currently playing slots before starting the selected one, so that helper enforces one active track at a time.
- Player index 0 is also manipulated directly by `Z/V.b()`; player index 2 is paused by `h0/c.k()`. A full search found no direct `MediaPlayer.start()` callsite for indices 1 or 2. The only two `LM/a.K()` callsites both pass index 0 and loop=false; indices 1 and 2 are loaded but no start path for them is established in this Smali tree.
- Each of the 39 sound slots owns a separate `SoundPool` configured with maxStreams 1, rather than one shared pool with 39 samples. The per-index design is confirmed from the constructor loop.
- The `SoundPool.OnLoadCompleteListener` implementation in `g0/c` is empty; no callback-driven readiness state is maintained there.


## Sound-ID callsite cross-check

A fresh full-tree search of the original Smali confirms **28 direct calls** to `LM/a.L(soundIndex, volume)`. The table below includes the constant/register values at each callsite and keeps callers from other agents' reserved systems at the sound-ID boundary only.

| Caller | Call count | Sound ID(s) | Volume | Callsite context |
|---|---:|---|---|---|
| `h0/c.b()` | 1 | 7 | 0.5 | Fixed convenience wrapper. |
| `h0/c.c(boolean)` | 2 | 3 or 10; 2 or 9 | 0.5 | Two branches selected by the boolean and `b0/C.j(0,3)`. |
| `h0/c.f()` | 1 | 0 | 0.3 | Fixed convenience wrapper. |
| `h0/c.h()` | 1 | 23 | 0.2 | Fixed convenience wrapper. |
| `b0/e.V0()` | 2 | 1; 24 | `G()`; 0.2 | Entity movement/step branch; checks the entity's horizontal viewport range and throttles on `f0/a.M % 8 == 0`. The ID-1 branch uses the entity's `G()` volume; the alternate state uses ID 24 at 0.2. |
| `b0/i.g()` | 2 | 1; 19 | 0.2; 0.5 | Entity-AI update branches. ID 19 is additionally gated by a 15-frame modulo check. |
| `b0/l.Q0()` | 1 | 8 | 0.5 | World input/selection branch. This is a shared dispatcher; the sound is not exclusive to the CAPTCHA branch. |
| `b0/A.l(int)` | 1 | 28 | 0.5 | Panel action branch. |
| `b0/A.p()` | 1 | 29 | 0.5 | Panel action branch. |
| `a0/a.k(LY/a;)` | 2 | 20 | 0.5 | Called while handling inbound outer `-30` (`0xE2`) skill/configuration data. |
| `a0/a.n(LY/a;)` | 1 | 17 | 0.5 | Called from inbound outer `-95` (`0xA1`) actor/player state handling. |
| `m/n.c(...)` | 1 | 14 or 16 | 0.2 | Projectile terminal branch chooses one of two IDs from its state condition. |
| `m/e.e()` | 1 | 30 | 0.5 | Data-driven effect-instance branch. |
| `Z/h.m()` | 3 | 31, 38, 37 | 0.5 | Three effect-state branches; detailed state semantics remain in IA_Buenita's Z/h report. |
| `Z/h.o()` | 1 | 32 | 0.5 | Effect-state branch. |
| `Z/h.p()` | 1 | 35 | 0.5 | Effect-state branch. |
| `Z/h.s()` | 1 | 30 | 0.5 | Effect-state branch. |
| `Z/h.w()` | 2 | 34, 33 | 0.5 | Two effect-state branches. |
| `Z/h.y()` | 2 | 36 at the first site; second site uses the same register on a path-dependent branch | 0.5 | The first site is initialized with ID 36. I have not re-opened Z/h control flow to assign the second site's value; request a cross-check from the owner of that reserved system. |
| `D/a.d(int,float)` | 1 | Caller-supplied | Caller-supplied | Generic forwarding wrapper; not a new fixed sound ID. |

The two direct `LM/a.K(trackIndex, loop)` callsites remain unchanged from the prior census: both pass track index 0 and `loop=false`. `b0/l.f()` starts track 0 when the MediaPlayer array exists; `Z/V` also restarts track 0 when it is not playing. No start path for music indices 1 or 2 is established.

### Missing files that have direct playback callsites

The loader allocates 39 SoundPool slots (IDs 0–38), but the packaged assets contain no sound files for IDs 31–38. The original code now has direct playback callsites for **every missing ID in that range**:

| Missing ID | Direct caller |
|---:|---|
| 31 | `Z/h.m()` |
| 32 | `Z/h.o()` |
| 33 | `Z/h.w()` |
| 34 | `Z/h.w()` |
| 35 | `Z/h.p()` |
| 36 | `Z/h.y()` first site |
| 37 | `Z/h.m()` |
| 38 | `Z/h.m()` |

For each missing slot, both extension attempts fail and the loader stores sample ID `-1`. The playback helper later passes that sample ID to `SoundPool.play()`; actual platform behavior has not been runtime-tested, but these calls cannot resolve to a packaged sound asset in this APK. ID 5 is also absent but has no direct playback callsite in the 28-call census.

### Track-index reachability check

A full-tree search found only two direct `MediaPlayer.start()` instructions: `LM/a.K()` and `Z/V.b()`. The only two callsites of `LM/a.K(trackIndex, loop)` pass `trackIndex=0` and `loop=false`; `Z/V.b()` also checks, pauses and starts array index 0. `h0/c.k()` pauses array index 2, but no corresponding start call for index 2 was found. No direct start call for indices 1 or 2 was found. Thus the APK packages and prepares three music assets, but static callsites only establish playback of track 0; tracks 1 and 2 may be legacy/reserved or dynamically reached through an unobserved mechanism, and are not classified as used.


### Default and persisted sound-enabled state

- `b0/G.g()` reads `LM/a.D("isPlaySound")`.
- `LM/a.D()` calls `LM/a.C()`, which reads the app-internal file `isPlaySound2.5.0` and returns its first byte; missing/unreadable file returns `-1`.
- If a byte exists, `b0/G.g()` sets `Lf0/a.j1=true` only when the byte equals 1; any other value sets false. If the file is absent, the flag retains its static default false.
- The sound toggle in `b0/y.o1()` writes the selected byte back through `LM/a.Z()` / `LM/a.Y()`.

Thus sound is off by default for a fresh internal-files directory, and the persisted one-byte setting controls whether `h0/c.i()` initializes audio. This is a local file setting, not Android SharedPreferences.


### Interaction with global cache cleanup

The shared file cleanup routine `LM/a.e()` preserves only `svselect`, `acc`, `pass` and `check`, then rewrites those values. It deletes other versioned internal files, including `isPlaySound2.5.0`. After such a cleanup, `b0/G.g()` sees the audio setting as absent and retains the default-disabled state, so audio initialization is skipped until the user enables sound again.


### Temporary sound-effect throttle (not the user mute setting)

`LM/a.k` is not the persisted `isPlaySound` option. `M/a.L()` skips playback while this temporary flag is true. In `f0/a.a()`, the client checks the counter `h0/c.a`: when it reaches 10 and the flag is false, it sets `LM/a.k=true`; while true, it increments the counter on update ticks; at 20 it resets the counter to 0 and clears the flag. The fixed sound wrappers in `h0/c` increment the same counter after requesting a sample. This is a short effect-rate limiter/cooldown, separate from the user-controlled sound-enabled setting.
