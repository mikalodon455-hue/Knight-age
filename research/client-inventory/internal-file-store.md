# Original client internal file store and cache cleanup

## Scope and evidence

This note covers the original Chú Bé Rồng Online 2.5.0 Smali file-store helper `LM/a` and first-party callers. It describes app-private file I/O, not Android SharedPreferences and not the Google DataTransport SQLite database.

## 1. Generic storage helper

### File naming and location

- `LM/a.C(key)` calls `MainActivity.openFileInput(key + "2.5.0")`, reads the entire file into a byte array and returns null on any exception.
- `LM/a.Y(key, bytes)` calls `MainActivity.openFileOutput(key + "2.5.0", 0)`, writes the byte array and closes the stream. Mode `0` is `MODE_PRIVATE`.
- `LM/a.D(key)` reads through `C(key)` and returns the first byte, or `-1` when the file is absent/unreadable.
- `LM/a.E(key)` reads through `C(key)` and decodes the bytes as a UTF-8 string.
- `LM/a.Z(value, key)` converts the integer to one byte and writes it through `Y(key, bytes)`.
- `LM/a.a0(key, value)` converts the string to UTF-8 and writes it through `Y(key, bytes)`.

Thus a logical key such as `acc` maps to the internal file `acc2.5.0`; `isPlaySound` maps to `isPlaySound2.5.0`. These files live under the app's internal files directory, not external/shared storage.

The helper writes raw bytes/UTF-8. In the login save path `h0/d.k()`, both the account and password strings are first converted to lowercase and trimmed, then written with `LM/a.a0()`; the helper itself applies no encryption. The remember checkbox is stored as byte 1 when enabled and byte 2 when disabled; when disabled, the account and password files are overwritten with empty strings. No app-layer encryption or Android Keystore use was found in this path. This is a static code observation; device-level file encryption is outside this inspection.

## 2. Identified logical keys

The following literal keys were found at first-party callsites of `LM/a.C/D/E/Y/Z/a0`. This is a confirmed subset, not a guarantee that every dynamic key has been enumerated.

### Login and server selection

| Logical key | Stored type / use |
|---|---|
| `acc` | UTF-8 account/username string. |
| `pass` | UTF-8 password string. |
| `check` | One-byte remember/checkbox state. |
| `svselect` | One-byte selected-server index/state. |
| `passAo` | UTF-8 string key read by the login callback; value is discarded at the observed callsite, and no writer was found in the full Smali search, so its purpose is unresolved. |
| `userAo{serverIndex}` | Dynamic UTF-8 key storing a server-specific username/account label; the numeric suffix is the selected server index. |
| `NRlink3` | Byte-array server-link/config data. |
| `NRlink_extra` | Additional byte-array server-link/config data. |

The login UI `h0/d` reads/writes `acc`, `pass` and `check`; `b0/y` contains a logout/clear branch that blanks `acc` and `pass`. `b0/E` reads/writes `svselect` and stores `NRlink3` / `NRlink_extra`.

### Local options and display state

| Logical key | Stored type / use |
|---|---|
| `isPlaySound` | One-byte sound-enabled flag. |
| `lowGraphic` | One-byte low-graphics flag. |
| `serverchat` | One-byte server-chat option. |
| `analog` | One-byte control/analog option. |
| `isPaintAura`, `isPaintAura2` | One-byte aura/effect display flags. |
| `viewchat` | One-byte chat-view option. |
| `clienttype` | One-byte client-type state. |
| `lastZoomlevel` | One-byte zoom-level state. |
| `levelScreenKN` | One-byte screen/level option. |
| `fake`, `aa` | `b0/e.M0()` writes the value `aa` under key `fake` when a short state field exceeds 10. `MainActivity.onCreate()` reads `fake` for one client-type branch; exact semantics unresolved. |

### Resource and downloaded-data caches

| Logical key | Observed writer / interpretation |
|---|---|
| `NR_dart` | `a0/a` writes byte-array data from a network input stream. |
| `NR_arrow` | `a0/a` writes byte-array data from a network input stream. |
| `NR_effect` | `a0/a` writes byte-array data from a network input stream. |
| `NR_image` | `a0/a` writes byte-array data from a network input stream. |
| `NR_part` | `a0/a` writes byte-array data from a network input stream. |
| `NR_skill` | `a0/a` writes byte-array data from a network input stream. |
| `NRskill` | Separate byte-array cache key written/read in `a0/a`; keep distinct from `NR_skill`. |
| `ResVersion` | UTF-8 resource-version string read by `b0/E` and parsed as an integer. |
| `NRitem0`, `NRitem1`, `NRitem100`, `NRitem101` | Item/resource cache byte arrays written by `a0/a`. |
| `NRitemVersion` | Item cache version marker. |
| `NRskillVersion` | Skill cache version marker. |
| `NRmapVersion` | Map cache version marker. |
| `NRdataVersion` | General resource-data version marker. |
| `bgItem`, `Small` | Additional resource/data byte arrays. |
| `area_select` | Byte-array state written by `b0/F`; exact semantics unresolved. |
| `ImageSource` | Byte-array state written by `b0/o`; exact semantics unresolved. |

The exact binary schemas for these cache files are separate from their key names and remain to be mapped. For `NRlink3`, the server-list serializer is partially understood: it writes a header byte, server count, then UTF name, UTF host, short port and three byte fields per entry. `NRlink_extra` stores additional per-server metadata: a count byte, one flag byte per server, and (for entries with a nonnegative flag and an associated record) four shorts plus one UTF string. See [embedded server endpoints](server-endpoint-inventory.md) for the parser and default endpoints. Do not infer the meaning of other file contents solely from their logical key.

## 3. Cache cleanup / preservation routine: `LM/a.e()`

The routine:
1. Gets `MainActivity.getFilesDir()` and lists files.
2. Reads the current values for `svselect`, `acc`, `pass` and `check` through the version-suffixed helper.
3. Iterates the files in the internal files directory.
4. Deletes files whose names are not exactly one of `2.5.0`, `svselect`, `acc`, `pass`, `check`.
5. Rewrites the saved `svselect`, `acc`, `pass` and `check` values through `LM/a.Z/a0`.

Because normal helper-created files use the suffix `2.5.0`, the cleanup loop can delete the suffixed copies; the routine then re-writes the four selected values under their current suffixed names. The net observed behavior is a broad internal-file/cache cleanup that preserves the global server selection and global account/password/remember state, while other settings, per-server `userAo{index}` usernames and cached resource files are discarded. In particular, known versioned keys such as `isPlaySound2.5.0`, `lowGraphic2.5.0`, `serverchat2.5.0`, `analog2.5.0`, `isPaintAura22.5.0`, `isPaintAura2.5.0`, `viewchat2.5.0` and all `userAo{index}2.5.0` files are not on the preservation list and are not rewritten by this routine; their defaults/empty values will be used after cleanup unless another path recreates them.

### Callsites

- `b0/E.e(ILjava/lang/Object;)`: invoked in server-selection / connection-transition handling after the socket wrapper is closed and connection flags are reset.
- `b0/E.e(ILjava/lang/Object;)`: a second callback branch invokes cleanup before updating server-selection state.
- `b0/y.e(ILjava/lang/Object;)`: invokes cleanup in a UI/game callback branch associated with the `levelScreenKN` state.
- `a0/a.n(LY/a;)`: inbound outer opcode `-0x5c` (decimal -92) reads a client-type byte, invokes cleanup when `NRdataVersion` exists, then writes `clienttype` and `lastZoomlevel`.

These callsites show that cleanup is not only an app-install event; it can occur during server selection and in response to a server-driven client state transition. The exact user-visible meaning of every trigger remains to be mapped.

## 4. Network-provided resource cache writes

`a0/a` contains multiple methods that read byte arrays from `DataInputStream` and write them through `LM/a.Y`. Confirmed logical names include `NR_dart`, `NR_arrow`, `NR_effect`, `NR_image`, `NR_part`, `NR_skill`, `NRitem0`, `NRitem1`, `NRitem100`, `NRitem101` and their version markers.

In one resource-update method, the client writes `NR_part` and `NR_skill`, then attempts to delete a relative-path file named `NRdata` with `new File("NRdata").delete()`. This deletion is not routed through `MainActivity.getFilesDir()`; its effective filesystem location and success are not established by static code.

## 5. Storage boundaries

- No first-party SQLite schema/helper was found; the only `SQLiteOpenHelper` subclass is the Google DataTransport event store documented in [embedded Android integrations](embedded-android-integrations.md).
- A full `SharedPreferences` reference scan found only `o/a`, `o/b`, `o/d` and `com/android/vending/billing/InapV3`, all in the Play Billing integration. No game-specific settings/login `SharedPreferences` store was found; first-party settings use the `LM/a` file helper.
- Login credentials and options use app-private version-suffixed files through `LM/a`, not Android SharedPreferences.
- Downloaded game resource blobs are stored through the same file helper, but are logically separate from the credentials/settings keys.
- The cleanup routine can remove resource caches and most other versioned files while retaining the four selected server/login values.
- The password is written as raw UTF-8 by the helper. No app-layer encryption is visible in this path; this note does not claim anything about Android's device-level encryption.

## Remaining work

- Trace every dynamic key passed to `LM/a.C/D/E/Y/Z/a0` and complete the key inventory.
- Identify all callers/triggers of `LM/a.e()` and determine the exact state transition associated with each.
- Map each `NR_*` / `NRitem*` cache key to its server opcode, version marker, binary format and runtime consumer.
- Verify which files are recreated after cleanup and whether any cached files are downloaded again automatically.


### Additional key semantics from callsite inspection

- `b0/E` reads `ResVersion` as a UTF-8 string and parses it as an integer before selecting resource/update behavior.
- `h0/d.e(...)` reads `passAo`, but the returned string is not used in the observed block. It may be legacy or used only for a side effect; its role remains unknown.
- `a0/a.j(LY/a;)` handles a separate `NRskill` key in addition to `NR_skill`; do not merge these names. One stores a versioned resource blob, the other is a separate resource record path.
- `b0/e.M0()` stores `fake=aa` when `Lb0/e.q0.c > 10`; `MainActivity.onCreate()` checks the `fake` value when client type is 7. This suggests a client-mode/display flag, but its exact semantics are not yet established.


### Credential entry/read flow

- `h0/d.<init>()` reads `acc`, `pass` and `check` and populates the login form fields/checkbox state.
- `h0/d.k()` writes the selected checkbox state, lowercases and trims both entered strings, and saves them under `acc2.5.0` and `pass2.5.0` when remember is enabled. When remember is disabled it writes empty strings to both keys.
- `b0/E` and `M/a.V(LY/a;)` read the stored account/password for login/server actions.
- `b0/y.e(...)` event `0x2723` closes the connection and writes empty strings to both `acc` and `pass`, then clears the login password field.
- `a0/a.j(LY/a;)` can also clear `acc` and `pass` when `h0/d.y` is true after a server response; otherwise it clears a server-specific `acc{serverId}` key.
- `M/a.e()` reads the saved values before its cleanup pass and rewrites them afterward, so that routine deliberately retains the saved login state.

The stored password is therefore not byte-for-byte identical to the user's input if the input contained uppercase characters or surrounding whitespace; the code normalizes it to lowercase/trimmed form before saving. The file helper then writes those normalized bytes as UTF-8 without an app-layer encryption step.


### Stored credentials to login-packet handoff

The login path in `M/a.V(LY/a;)` reads the stored `acc` and `pass` strings and calls `La0/b.V(acc, pass, 0)`. That method creates a `LY/a` message with outer opcode `-0x1d` (decimal -29), writes subcommand byte `0`, then serializes:
1. UTF account string;
2. UTF password string;
3. UTF client version string `2.5.0`;
4. one trailing byte (the supplied value, 0 in this callsite).

The message is queued through `g0/b.j()`. This confirms that the saved, lowercased/trimmed credentials feed the login packet. This file-store note does not determine whether the subsequent TCP frame layer encrypts or otherwise transforms the packet on the wire; that must be established from the transport/framing code.


### Per-server username key

- `M/a.V(LY/a;)` handles inbound outer opcode `-0x80` (decimal -128): it reads a UTF string, writes it under `userAo{b0/E.B}`, then calls `La0/b.V(username, "", 1)` to build a follow-up login message with that username, an empty password and trailing mode byte 1.
- `b0/E.n()`, `b0/E.j()` and `h0/d.j()` read the current server's `userAo{index}` value when deciding which account/login state to display or use.
- `a0/a` has a response/clear path that writes an empty string to the current `userAo{index}` key.

This is separate from the global `acc` and `pass` keys. The dynamic suffix is the selected server index, so the client maintains a per-server username alongside the global remembered credentials.


### `fake` marker behavior

`b0/e.M0()` writes the literal string `aa` under key `fake` when `Lb0/e.q0.c > 10`. In `MainActivity.onCreate()`, when `clienttype == 7`, the app reads `fake`; if the file is absent/unreadable it loads `/mainImage/wait.png`. If a value is returned, the code compares the returned String object to the literal empty string using reference equality (`if-ne`), not `String.equals()`. Since `LM/a.E()` constructs a new UTF-8 String from file bytes, that comparison is normally true even if the contents are empty. This makes the branch behave primarily like a presence check rather than a reliable content comparison. The exact product meaning of this marker remains unknown.


The `userAo` follow-up login path, triggered by inbound opcode `-0x80`, is distinct from the normal global `acc`/`pass` path: it uses the per-server username and an empty password. The login packet builder still uses outer opcode `-0x1d`, subcommand byte 0 and client version `2.5.0`; only the credential values and trailing mode byte differ.
