# Server-selection control plane — REA/Smali deep dive

Date: 2026-12-09  
Client: Chú Bé Rồng 2.5.0, package `com.bluedragonss.boysss`, versionCode 292  
Evidence: decoded Smali from optimized APK artifacts in REA runs #37 and #38. The two APK hashes differ; the relevant paths were cross-checked, but keep the two artifacts distinct.

## 1. Scope and confidence

This note documents only client-side behavior around server-list bootstrap, extended server metadata, server-selection UI, and associated appearance/resource identifiers. It does not claim to reconstruct the remote server implementation.

Confidence labels:
- **Confirmed:** direct read/write, branch, or call sequence visible in Smali.
- **Strongly supported:** multiple independent call sites agree on the same role.
- **Unknown:** field is transported/stored/used, but its business meaning is not proven.

## 2. Outer message dispatch

The central incoming dispatcher is `a0/a.n(Y/a)`.

| Outer message ID | Handler | Confirmed role |
|---|---|---|
| `-29` / `0xe3` | `a0/a.i(Y/a)` | startup/control bootstrap; inner subcommand 2 returns server-list text |
| `0x18` / decimal 24 | `a0/a.y(Y/a)` | extended control update; reads an inner subcommand |
| `-27` | `G.i.a(Y/a)` special-cased in receive loop | key negotiation; not dispatched through the ordinary handler |

Important: values **2** and **127** are inner subcommands, not top-level TCP packet IDs.

## 3. Bootstrap request/response: outer -29, inner 2

### 3.1 Client request

`a0/b.y0()` constructs outer message `-29` with inner subcommand byte `2`. The setup path `a0/a.l(true)` calls `y0()`, then `a0/b.e()`.

The payload fields written by `y0()`, in order, are:
1. Inner subcommand byte: 2.
2. Client-type/config preference sourced from `LM/a.m`.
3. Additional client configuration integer/field sourced from `a0/b.h`.
4. Boolean false.
5. Screen width (32-bit integer).
6. Screen height (32-bit integer).
7. Boolean false.
8. Boolean sourced from `f0/a.u`.
9. UTF platform/version string assembled as `getPlatformName() + "|2.5.0"`.
10. The code also references bundled `res/info` in this setup path; exact wire placement/serialization of this resource remains unresolved and should not be guessed.

The following `a0/b.e()` is a distinct outer message `0x7e` with one UTF string from `LM/a.l`. Its semantics are unknown and its value must not be logged or treated as a credential without proof.

### 3.2 Matching response

Outer `-29` dispatches to `a0/a.i()`. Inner subcommand 2:
1. Reads a UTF string.
2. Stores it in static `b0/E.v`.
3. Calls `LM/a.b()`.
4. Passes the string to `b0/E.m(String)`.
5. Attempts to read one additional byte; meaning unknown.

`b0/E.m` parses the comma-separated server-list string and serializes the parsed configuration to local cache `NRlink3` + version `2.5.0`.

This establishes a server-list bootstrap response path. It does not establish the precise server-side trigger or prove the response always arrives on every startup.

## 4. Extended update: outer 0x18, inner 0x7f

Central dispatcher `a0/a.n` routes outer message `0x18` to `a0/a.y(Y/a)`. That method reads the first payload byte and passes it to `a0/a.r(byte, Y/a)`.

When the inner byte equals `0x7f`, the handler performs the following sequence.

### 4.1 Server-list replacement

1. Calls `f0/a.j()`.
2. Reads a UTF string.
3. Stores it in `b0/E.v`.
4. Calls `LM/a.b()`.
5. Calls `b0/E.m(E.v)`, replacing the server arrays and writing the main `NRlink3` cache.

The UTF list is parsed into entries containing display name, host, port and three per-server configuration bytes, followed by trailing configuration byte(s). Their full semantics are documented in the protocol baseline; do not infer meanings from the names.

### 4.2 Per-server extension block

After the UTF list, the handler reads:
- One signed byte (N), the number of extension records.
- For each index (i) from 0 to (N-1), one signed byte (q[i]).
- If (q[i] > -1), it then reads, in this exact order:
  1. signed 16-bit value -> `r[i].e2`
  2. signed 16-bit value -> `r[i].g2`
  3. signed 16-bit value -> `r[i].f2`
  4. signed 16-bit value -> `r[i].h2`
  5. UTF string -> `r[i].X`

If (q[i] <= -1), those five following values are not consumed for that record. This conditional structure is protocol-critical. A parser that always consumes the four shorts and UTF string will desynchronize on a negative marker.

The handler creates `q` and `r` arrays of length (N) only when (N>0). It sets `r[i].z = q[i]` for records with nonnegative q values and creates a `b0/e` metadata object only for those records.

### 4.3 Post-parse state transition

After parsing, the handler:
1. Calls `b0/E.p()` to serialize the extension block to local cache `NRlink_extra`.
2. Resets UI/selection flags `b0/e.c5`, `h0/d.C`, and `b0/E.y`.
3. Reads saved account key `acc` and saved per-server key `userAo<serverIndex>` (values are not exposed here).
4. Uses saved selection state and the `b0/E.s` flag to choose between:
   - the default server-selection screen,
   - a fallback server screen, or
   - the detail/confirmation screen for the saved selected server if the corresponding metadata object exists.

Do not collect, print, or store the account values. This note records only the existence and control-flow use of the keys.

## 5. What q[i] actually does

The use sites in `b0/F.i(byte, byte)` and the server-list construction path provide a concrete interpretation:

- `b0/F` creates three image resources named `/iconHead_0.png`, `/iconHead_1.png`, and `/iconHead_2.png`.
- For a server row, it reads `b0/E.q[i]`. If the value is greater than -1, it uses that value as an index into the three-element `iconHead` resource array and attaches that image to the row UI item.
- The value -1 is used as a sentinel for no per-server icon metadata.
- Thus `q[i]` is **confirmed to act as a per-server icon selector** in the client UI. It is not safe to call it an online/offline status code. The semantic labels of icon 0, 1, and 2 are not established.

The row builder also uses the existing per-server arrays `E.p`, `E.t`, `E.u` to decide which rows appear in different list/filter modes. Those are distinct from the q icon selector.

## 6. Four shorts and UTF extension: proven uses, not guessed labels

The four shorts are copied by `b0/D.i(b0/e)` into a selected-server metadata object. They are also consumed by the generic character-part/rendering path in `b0/e.e0(...)`:

- `e2` indexes `b0/l.x1`.
- `f2` indexes `b0/l.x1`.
- `g2` indexes `b0/l.x1`.
- `h2`, when nonnegative and when the character-part condition allows it, is used as a key in a cache and triggers a request on the current client connection if not already cached. That request is outer packet type `-63` / `0xc1` with a 16-bit short payload containing `h2`.
- The `b0/l.x1` table is loaded from the local `NR_part` data file. It is an indexed part/appearance resource table, not a server host/port table.
- `X` is copied into the selected metadata object and rendered as text in the UI/preview path. Its exact meaning (character name, label, status text, or other caption) is not yet proven.

Therefore the extension block is not merely four arbitrary server statistics. At least three shorts are appearance-part indices; the fourth is a dynamic part/resource key under the conditions above. Keep the wire names neutral until the full server-screen flow is understood.

## 7. Persistence formats

### 7.1 Main list cache: `NRlink3` + `2.5.0`

- Stores the config byte, server count, each server's UTF name/host, short port, three config bytes, and trailing config byte.
- Loaded via `LM/a.C("NRlink3")`.
- If missing, built-in server list is parsed and written as fallback.
- A server-supplied list from the `-29/2` or `0x18/0x7f` handlers can replace it.

### 7.2 Extension cache: `NRlink_extra`

`b0/E.p()` writes:
1. one byte count = `q.length`;
2. for each row, one signed byte q;
3. only when q > -1 and a matching `r[i]` exists: four signed shorts `e2, g2, f2, h2`, then one UTF string `X`.

This cache exactly mirrors the conditional record layout from the extended update handler. It is a separate file from the main server-list cache.

### 7.3 Appearance parts: `NR_part`

`b0/l.R()` reads a short count, then parses a variable-length indexed appearance-part table into `b0/l.x1`. The table entries are used as part definitions by the generic character renderer. This is a separate resource dataset from `NRlink_extra`.

## 8. Outstanding questions and next REA targets

1. **Trigger for outer 0x18:** no outbound client request for this push has yet been proven. Continue tracing server-selection screen entry, periodic refreshes, and any request/response correlation. Until then, classify it as an inbound server/control update with unknown trigger.
2. **q icon mapping:** inspect the actual `iconHead_0..2.png` assets and any localization strings; do not assign meanings such as online, busy, recommended without evidence.
3. **X string semantics:** trace every UI rendering/copy use of `b0/e.X` in the server-selection/preview path.
4. **h2 request/response:** identify the inbound handler for outer `-63` and the data structure it fills in the custom part cache. This is likely important for appearance loading but must be verified.
5. **e2/f2/g2 part definitions:** map the indices to `NR_part` records and determine which visual components they select.
6. **Connection/channel:** establish whether these messages are always received on `g0/b.t` or may also use `g0/b.u`. Do not assume the same channel without call-site proof.
7. **Malformed packet behavior:** test parsing logic offline with synthetic buffers, especially q<0 branches and truncated UTF/short fields. Do not send malformed packets to live services.

## 9. Safe implementation guidance

For a compatible private test server, preserve the observed wire contract:
- Keep outer packet IDs distinct from inner subcommands.
- Preserve signed-byte interpretation for q and conditional extension records.
- Preserve big-endian signed 16-bit reads/writes as Java `readShort/writeShort`.
- Preserve Java modified UTF framing for `readUTF/writeUTF`, not plain UTF-8 with a 32-bit length.
- Keep `NRlink3`, `NRlink_extra`, and `NR_part` conceptually separate.
- Treat q as icon index only; leave labels unknown.
- Treat the four shorts and X as metadata/appearance fields until the remaining call sites are mapped.
- Never log account values, credentials, or opaque strings from local account storage.

## 10. Source files inspected

- `smali/a0/a.smali`: central dispatcher, outer -29 and 0x18 handlers, inner 0x7f parser.
- `smali/a0/b.smali`: outbound bootstrap message constructors.
- `smali/b0/E.smali`: server-list parser, main cache writer, extension cache writer.
- `smali/b0/F.smali`: server list row construction and iconHead resource selection.
- `smali/b0/D.smali`: selected server metadata copy and transition.
- `smali/b0/e.smali`: appearance-part renderer and dynamic part request path.
- `smali/b0/l.smali`: `NR_part` indexed appearance-part table.
- `smali/Z/j.smali`: UI rendering of the metadata object's `X` string and use of `e2`.


## 11. Wire-layout reference for implementers

The outer frame layer is documented in `protocol-baseline.md`: message type is decoded before payload dispatch, and ordinary messages use the ordinary frame header. The layouts below describe only the **payload** after the outer message ID.

### 11.1 Outer -29 payload, request subcommand 2

| Order | Type | Meaning / source |
|---:|---|---|
| 1 | signed byte | inner subcommand = 2 |
| 2 | byte | client type from `LM/a.m` |
| 3 | byte | client-side config from `a0/b.h` |
| 4 | boolean | false |
| 5 | int32 | screen width |
| 6 | int32 | screen height |
| 7 | boolean | false |
| 8 | boolean | `f0/a.u` |
| 9 | modified UTF | platform name + `|2.5.0` |
| 10 | unresolved | code path references bundled `res/info`; exact serialized bytes not established |

The immediately following outer `0x7e` is a separate message and is not part of this table.

### 11.2 Outer -29 response, subcommand 2

| Order | Type | Meaning |
|---:|---|---|
| 1 | modified UTF | comma-separated server-list configuration |
| 2 | signed byte | consumed by client; semantic meaning unknown |

### 11.3 Outer 0x18 response, subcommand 0x7f

| Order | Type | Meaning |
|---:|---|---|
| 1 | signed byte | inner subcommand = 127 |
| 2 | modified UTF | replacement server-list configuration |
| 3 | signed byte | extension record count (N) |
| repeated (N) times | signed byte | per-server icon selector (q[i]) |
| conditional when (q[i] > -1) | signed short | `e2` part-table index |
| conditional when (q[i] > -1) | signed short | `g2` part-table index |
| conditional when (q[i] > -1) | signed short | `f2` part-table index |
| conditional when (q[i] > -1) | signed short | `h2` dynamic part/resource key |
| conditional when (q[i] > -1) | modified UTF | `X`, displayed as text in a UI/preview path; business meaning unknown |

All primitive multi-byte values are Java `DataInputStream`/`DataOutputStream` encodings (big-endian). Strings are Java modified UTF, not a generic UTF-8 string prefixed with a 32-bit byte count. The signedness of q matters: values 0..2 are valid indexes into the three-element icon array; -1 is the no-icon sentinel. Values outside 0..2 but still nonnegative would index outside the array and are not shown to be handled safely.

### 11.4 Parser pseudocode

```text
read inner_subcommand
if inner_subcommand != 0x7f:
    follow its separate branch
    return

server_list_text = readModifiedUTF()
replaceAndPersistNRlink3(server_list_text)

N = readSignedByte()
if N > 0:
    q = byte[N]
    r = metadata[N]
    for i in 0 .. N-1:
        q[i] = readSignedByte()
        if q[i] > -1:
            r[i].e2 = readSignedShort()
            r[i].g2 = readSignedShort()
            r[i].f2 = readSignedShort()
            r[i].h2 = readSignedShort()
            r[i].X  = readModifiedUTF()

persistNRlinkExtra(q, r)  // same conditional layout
resetServerSelectionFlags()
reconcileSavedSelectionWithoutLoggingAccountValues()
```

This is a compatibility description of the observed client parser, not a recommendation to copy its weak input validation. A private implementation should additionally validate N, icon indexes, part-table indexes, UTF lengths, and remaining payload bytes before allocation or indexing.

## 12. Extended-update trigger investigation

- The examined outbound constructors in `a0/b.smali` include the startup `-29/2` request and the separate `0x7e` message. No matching outbound constructor for outer `0x18` was found in the packet-builder call sites inspected for this pass.
- The `0x18/0x7f` path is therefore currently classified as an **inbound push/update** from the server/control service, rather than a proven direct response to a client request.
- This is not proof that no request exists elsewhere: the client may use a generic helper, a different channel, or a request sent before the inspected setup path. The trigger remains unresolved.
- The dynamic `h2` resource request is separately confirmed as outer `-63` with a signed short ID. Its matching inbound response schema has not yet been isolated. Do not conflate this resource request with the server-list update.


## 13. Follow-up trace — selecting a server and preparing the account screen

### 13.1 Selected-server transition (`b0/E.q()`)

The selection transition is now mapped more precisely:

1. Closes the current primary connection via `g0/b.t.c()`.
2. Copies the selected row's host from `E.l[B]` into `H.g.b`.
3. Copies its port from `E.n[B]` into `H.g.c`.
4. Persists the selected index under local key `svselect`.
5. Reads the selected row's configuration byte `E.p[B]`; if it differs from global `Y.r5`, applies it via `Y.a(byte)`.
6. Copies the selected display name from `E.k[B]` into `h0/d.I`.
7. Calls `E.n()` to rebuild the account/login UI state.
8. Sets the selection/login transition flags `E.J=true`, `E.I=-1`, `E.K=true`.

This is a client-side selection transition. It sets the destination host and port; it does not, by itself, prove that the TCP socket is already connected.

### 13.2 Account form construction (`b0/E.n()`)

The login form is constructed from local preferences and the selected server index:

- Reads local preference `acc`.
- Looks for a saved per-server account entry named `userAo<selectedIndex>`.
- Uses these values only to decide which fields/controls are built and which default text is prefilled. The values themselves are sensitive and are not reproduced here.
- Builds a variable number of UI controls, including server/account-related fields and action buttons. The exact visual labels are language/config dependent and should be mapped from string resources rather than inferred from obfuscated callback numbers.
- The method resets its local account-form state before creating controls; it is not itself a network packet sender.

### 13.3 UI callback lifecycle

The server-selection screen implements `LZ/i` callback `b0/E.e(int,Object)`. Callback ID `1000` invokes the general game UI refresh path `f0/a.f()`. Callback IDs 1 and 4 close the primary connection, reset server-selection flags/counters, clear transient UI state, and rebuild the screen. Callback ID 2 rebuilds a text/input UI control. The rest of the callback switch is still being mapped; do not treat callback IDs as protocol message IDs.

### 13.4 Important separation

The client has three distinct state transitions which must not be collapsed in a server emulator:
- **Server row selection:** chooses host, port, language/config byte, and display name.
- **Account form preparation:** reads local account preferences and builds UI controls.
- **Network connection/login:** is a separate path and must be traced from the actual submit callback and socket lifecycle.

No claim is made here that reading `acc` or `userAo<index>` authenticates the user. These are local preferences; the exact outbound login payload remains to be mapped.

## 14. Dynamic appearance resource request — outer -63

The renderer method `b0/e.e0(La0/b;IIIIZ)` confirms the dynamic appearance-resource fetch:

1. It first resolves three local part definitions from `b0/l.x1` using indices `e2`, `f2`, and `g2`, assigning them to the selected character-part slots.
2. It considers `h2` only when `h2 >= 0` and the entity's `w` state is not 14.
3. It uses a global cache `La/b.g` keyed by the decimal string form of `h2`.
4. On a cache miss, it inserts a pending `La/b` cache object and sends an outbound message of type **-63** (`0xc1`) containing exactly one signed 16-bit short: `h2`.
5. The message is sent through `La0/b.D()`'s selected `g0/b` connection.
6. Repeated renders with the same `h2` do not issue duplicate requests while the cache key exists.

The client-side purpose is therefore confirmed: request/cache a dynamic appearance-part asset by numeric ID. The exact server response packet and byte payload have **not** yet been identified. Do not invent a response opcode or assume the response is raw PNG bytes.

### 14.1 Response search status

The central inbound dispatcher `a0/a.n(Y/a)` has been examined, including its sparse and packed switch tables. The direct outbound request type -63 is not currently matched to an obvious same-ID response handler in the inspected dispatch table. This could mean the response uses a different message ID, is routed through a separate resource channel, or is handled by a generic asset/resource path. All remain hypotheses until the cache object's write/fill methods and all assignments to `La/b.c` are traced.

## 15. Icon and label asset availability

- The server-list UI constructs icon resource names `/iconHead_0.png`, `/iconHead_1.png`, and `/iconHead_2.png` and chooses among them using q[i].
- Those three named assets were not found as ordinary decoded files in the extracted APK's visible assets/res tree. This is consistent with them being supplied through a resource-loading mechanism, but does not prove that they are downloaded dynamically; alternate packed-resource lookup remains possible.
- `X` is copied into the selected metadata object and rendered as text in the server-selection/preview UI path. Its role as a display string is confirmed; its semantic label is not.
- No safe mapping of icon 0/1/2 to online, busy, recommended, or other status labels is available yet.

## 16. Current unresolved work

1. Trace the pending `La/b` cache object's fields and all writes to its `c:[S` data field; identify the inbound message that completes a -63 request.
2. Trace the account-form submit callback and the first outbound login packet, preserving exact field order/types but redacting local account values.
3. Trace the connection startup after server selection and distinguish primary gameplay connection from resource connection.
4. Find how `iconHead_*.png` paths are resolved (local packed archive, resource version package, or remote resource path).
5. Map all uses of `X` and determine whether it is a server description, character display name, or another UI caption.
6. Continue searching for the trigger/request path for outer `0x18`; no matching outbound constructor has been proven.


## 17. Confirmed response for dynamic appearance request -63

The response is now identified in the central incoming dispatcher `a0/a.n(Y/a)`.

### 17.1 Matching inbound handler

The dispatcher sparse/packed-switch mapping resolves outer message ID **-63** to handler label `:pswitch_48` (packed-switch range beginning at `-0x46`). That handler reads:

1. signed 16-bit resource ID;
2. signed byte element count (count);
3. if count > 0, exactly count signed 16-bit values.

It creates a `La/b` object, stores the resource ID in `a`, fills `c:[S` with the short values, then inserts the completed object into `La/b.g` keyed by the decimal resource ID string.

### 17.2 Request/response contract

The outbound request from `b0/e.e0(...)` is outer **-63**, payload = one signed short `h2`.

The inbound response is outer **-63**, payload = signed short `resourceId`, signed byte `count`, then `count` signed shorts.

The client uses the same ID as the cache key. The server response is not a PNG or arbitrary byte blob: the observed payload is an indexed list of 16-bit sprite identifiers.

### 17.3 How the returned short list is used

In `b0/I` rendering code, the client retrieves `La/b.c` and passes individual entries to `h0/h.b(...)`, the sprite drawing path. This confirms that the returned short values are sprite/image indices used to draw the appearance component. The number of entries controls the number of indexed sprites available to that renderer path.

The exact visual semantic of each sprite index depends on the local sprite/resource tables and is not inferred here. The server is supplying a compact mapping/list of sprite IDs, while actual sprite pixel data is resolved through the client's image/resource system.

### 17.4 Cache lifecycle

- `La/b.g`: completed resources keyed by resource ID string.
- `La/b.f`: pending/requested resource objects.
- `La/b.a(La/b)`: sends a separate outer **-62** message containing the resource ID narrowed to a byte, then appends the object to the pending list. This is a distinct request path; do not merge it with the outer -63 request.
- `La/b.b(short)`: searches pending objects by ID.
- The -63 response handler fills a pending object in one branch when found; another branch constructs a completed cache object and inserts it directly into `La/b.g`.

### 17.5 Parser requirements and limits

A compatible parser must preserve signed Java byte/short reads. If count <= 0, the handler does not allocate/fill a sprite list in the observed branch. For count > 0, consume exactly count big-endian signed shorts. Validate count and payload length before allocation in a private implementation; the original client path should not be treated as robust against malformed data.

## 18. Updated status

The dynamic appearance resource exchange is now **confirmed end-to-end at the client protocol level**:
- server metadata supplies `h2`;
- renderer requests `h2` with outer -63;
- server returns resource ID + count + short sprite IDs under outer -63;
- client caches the ID-to-sprite-list mapping;
- renderer consumes the returned sprite IDs.

Still unknown: how the server decides which IDs to return, whether the same response is shared across client versions, and the pixel-data transport/cache path for the sprite IDs themselves.


## 19. Clarification of metadata string X

Additional UI call sites in `Z/j` and `b0/D` show that `b0/e.X` is drawn as a text label in the selected character/server preview area, adjacent to the rendered character preview. This strengthens the conclusion that X is presentation text, not a binary resource key or network address. The actual content category (e.g. player label, server description, character title) remains unknown because the client simply displays the supplied string without assigning a semantic type.

## 20. -63 response consumption by renderer

The returned `La/b.c` short array is not merely cached: `b0/I` iterates through the array and passes each short to `h0/h.b(...)` for drawing. The renderer also passes the full array to `b0/e.d0(...)`, which is the common character-part draw path. Thus each returned short is a sprite identifier consumed by the existing local sprite renderer. The response is a compact sprite-ID sequence; it does not carry pixel bytes.

## 21. Verification note

The response mapping was derived from the actual packed-switch table at the end of `a0/a.smali`: outer ID -63 maps to `:pswitch_48`. That handler reads `readShort()`, `readByte()`, then conditionally `readShort()` repeated count times, and inserts the object into the completed cache. This is a direct opcode-to-handler mapping, not an inference from the request constructor alone.


## 22. Login submission — outbound credential payload now confirmed

The account-submit path is now partially resolved at the byte-layout level. This section documents only client serialization and call sites; it does not imply anything about password hashing, server-side authentication rules, or account validity.

### 22.1 Outer packet and payload layout

`a0/b.V(String, String, byte)` constructs an outer message with ID **-29** (`0xe3`). It writes these payload fields in exact order:

| Order | Type | Meaning |
|---:|---|---|
| 1 | signed byte | login subcommand supplied by caller |
| 2 | modified UTF | account/user string |
| 3 | modified UTF | password string |
| 4 | modified UTF | fixed client version string `2.5.0` |
| 5 | signed byte | caller-supplied mode/flag; semantic meaning not yet established |

The outer ID is created by `a0/b.Z(byte)`, which sets frame message type -29 and writes the supplied byte as the first payload byte. The message is submitted through the current `g0/b` connection.

**Important:** outer -29 is overloaded. The server-list bootstrap uses inner subcommand 2 with a structured device/config payload; login uses the same outer ID with a different inner subcommand and two UTF strings. A parser must branch on the inner byte before interpreting the remaining payload.

### 22.2 Confirmed call sites

- `h0/d` form submission reads the account and password input values and calls the serializer with those strings and a mode byte. This is the interactive login path.
- `b0/E.e(int,Object)` has a saved-account branch that loads `userAo<selectedIndex>` and calls the serializer with an empty password and a nonzero mode byte. This is a separate automatic/saved-account path, not a normal manual password submission.
- `M/a` contains response-driven retry paths. One branch reads a UTF string from an incoming message, stores it under the selected server's `userAo<index>` preference, and resubmits using an empty password and a mode byte. Another branch loads local `acc` and `pass` preferences and submits them with mode 0 after reading a one-byte server response flag. These paths show that the client can retry or resume authentication based on server responses, but the precise meaning of the response flag and subcommands still needs mapping.

Account and password values are deliberately not reproduced or logged.

### 22.3 What is and is not established

Confirmed:
- Login serializer uses outer -29.
- First payload byte is a caller-provided subcommand.
- Two modified-UTF strings follow (account, then password).
- Fixed version string `2.5.0` follows.
- A final signed byte follows.
- Interactive and saved-account flows use the same serializer.

Not established:
- Whether the password is transmitted as entered, transformed elsewhere before the call, or protected by a transport/security layer.
- Semantic names/meaning of each login subcommand and final mode byte.
- Complete inbound authentication response table.
- Whether successful login immediately enters character selection or passes through another state.
- Any server-side password verification or account-storage behavior.

### 22.4 Next trace targets

1. Map every caller's subcommand byte and final mode byte without exposing values from user preferences.
2. Resolve incoming outer -29 dispatch branches corresponding to login results, including the response branch that reads a UTF account string and the branch that reads a one-byte result.
3. Trace the success branch into character selection and world entry.
4. Trace subsequent character-list/character-create/select messages and their response handlers.
5. Verify the same behavior against both REA APK artifacts (#37 and #38) before treating it as version-stable.


## 23. Authentication response branches — two additional opcodes mapped

The response dispatcher `M/a.V(LY/a)` has a packed-switch table beginning at outer message ID `-0x67` (-103). This maps the following response IDs directly:

| Outer ID | Handler | Observed client behavior |
|---:|---|---|
| -103 | `:pswitch_b` | Reads a signed byte; full branch behavior still under analysis. |
| -102 | `:pswitch_a` | Reads one signed byte. Value 0 exits this branch without retry. Value 1 clears the login-progress flag, loads local `acc` and `pass`, then calls the shared outer -29 login serializer with mode byte 0. Other values follow a separate branch not yet fully characterized. |
| -101 | `:pswitch_9` | Clears the login-progress flag, reads one modified-UTF string, stores it under `userAo<selectedServerIndex>`, then resubmits login using that string, an empty password, and a mode byte. |
| -100 | `:pswitch_8` | Branch exists in the same response table; behavior not yet fully traced. |

These are confirmed **outer message IDs** from the packed-switch mapping, not login subcommand values. The client behavior supports the limited interpretation that -102 can trigger a credential retry and -101 can deliver a per-server saved account/session-like string used for a follow-up login. The string's semantic type is **unknown**; do not label it a token, session key, or password substitute without further evidence. Its value is sensitive and is not included in logs or documentation.

This mapping also establishes that the login exchange is multi-step: the first outbound request is not necessarily the final authentication state. The meaning of the final byte in the outbound request and the complete success/failure/character-selection transition remain open.


## 24. Outer -103 — list/selection response family and request builder

The general gameplay/control dispatcher `M/a.V(Y/a)` maps outer ID **-103** (`0x99`) to `:pswitch_b`. This is a separate dispatcher from the startup `a0/a` dispatcher; opcode numbers must always be interpreted in the correct connection/message handler.

### 24.1 Outbound request format

`a0/b.I(byte, byte)` constructs outer **-103**. Its payload is:

1. one signed byte `subcommand`;
2. if and only if `subcommand != 0`, one additional signed byte argument.

The method sends through the connection held by this `a0/b` wrapper. This establishes a compact request family with a one-byte subcommand and an optional one-byte parameter. The precise semantic names of nonzero subcommands and the meaning of the second byte remain unresolved. Several UI/input call sites invoke this builder; their state-dependent arguments still need to be mapped before assigning labels.

### 24.2 Inbound subcommand 0 — list of preview/selection records

The `-103` handler first reads a signed byte subcommand. When it is zero, it:

1. Clears the current `b0/y.h0` vector.
2. Reads a signed byte record count.
3. For each record, creates a `Z/l` object and reads a signed short resource/appearance key.
4. If that short is not `-1`, resolves it through `Z/r.a(short)` into a local `Z/q` definition, then reads a signed byte part count.
5. If the part count is not `-1`, allocates an array of `Z/o` and parses each entry through `a0/a.u(Y/a)`.
6. Adds the record object to the vector.
7. Calls `b0/y.Z0()` and `b0/y.n1()` to rebuild the corresponding UI state.

`Z0()` sets the UI screen/state field `D` to 18, sets its record count from the vector size, and calculates the visible list/grid layout. `n1()` resets/configures the screen's drawing/input state. The evidence therefore confirms that this response populates a dedicated selectable/preview list UI. Its association with character selection is strongly suggested by the character-part/appearance records, but the exact screen title and all record semantics still need to be tied to UI labels and selection callbacks before calling every record a playable character.

Wire-layout caveats:
- The record count and per-record part count are read as signed bytes.
- A record whose first short is `-1` skips the following part-count/part-array fields.
- A part count of `-1` skips the part array.
- `a0/a.u` is a structured parser, not a raw fixed-size sprite ID read; its full nested schema remains to be documented.

### 24.3 Inbound subcommand 1 — per-entity byte update

When the subcommand is 1, the handler reads an int32 entity/object ID followed by a signed byte value. If the ID matches the current `b0/e` object, it updates that object's `y1` byte; otherwise it looks up the object through `b0/l.D(id)` and updates it if present. It then calls `b0/l.K(value, id)`.

The update is confirmed; the semantic label of `y1`/the byte value is not established.

### 24.4 Inbound subcommand 2 — category/value update

When the subcommand is 2, the handler reads a signed byte category and a signed short value. It appends a `Z/B` pair containing those two values to `b0/l.I1`, then updates `z1` on matching objects in `b0/l.D1` whose `y1` equals the received category. It also updates the current object when its `y1` matches.

This confirms a second state-update path keyed by a byte category. The meaning of the category and short value remains unknown; do not label it as a level, currency, health, or status without further call-site evidence.

### 24.5 Current interpretation and next steps

- Outer -103 is a request/response family, not inherently an authentication-success opcode.
- Subcommand 0 is a server-supplied list of appearance-bearing selectable/preview records and transitions the client into UI state 18.
- Subcommands 1 and 2 update per-object state keyed by ID/category.
- Next, trace the state-18 selection callback to identify the exact outbound action when a record is chosen, and trace the server response that transitions from this list into the actual world. Also decode `a0/a.u` and map `Z/l`/`Z/o` fields to rendered labels and character-part slots.


## 25. Refinement — -103/0 request trigger and nested record component format

### 25.1 UI trigger for the list request

The `b0/y.C()` input/action handler contains a branch for selected UI index `x0 == 3` (the first packed-switch table maps index 3 to `:pswitch_6`). That branch calls `a0/b.I(0, -1)` and then `b0/H.c()`.

Because `a0/b.I` writes only the first byte when its subcommand is zero, this call emits outer **-103** with payload consisting of the single byte `0`. The second argument is not serialized for subcommand 0. This directly links a UI action to the `-103/0` list request and the previously documented inbound `-103/0` list response. The user-facing label of UI index 3 is still unresolved; do not call it “select character” or “enter world” until its localized string and surrounding screen context are matched.

### 25.2 Nested `Z/o` component parser (`a0/a.u`)

Each part-array element in a `-103/0` list record is parsed by `a0/a.u(Y/a)`. The method reads:

1. signed 16-bit type/index value `t`;
2. signed 32-bit integer value `v`.

If `t == -1`, it returns null after consuming both fields. Otherwise it creates a `Z/o` object:
- Normally, stores `v` in `Z/o.a` and resolves `Z/o.c` as `b0/l.k[t]`.
- If `t == 22`, multiplies `v` by 1000 and remaps `t` to 6 before indexing `b0/l.k`.
- If `t == 23`, multiplies `v` by 1000 and remaps `t` to 7 before indexing `b0/l.k`.

Thus the nested wire element is a short-plus-int pair resolved against a local typed table, with two special type remappings and scaling rules. The semantic label of each `b0/l.k` entry and the meaning/unit of `v` depend on the local table and rendering/selection call sites; those are not guessed here. A compatible parser must preserve the read order, signedness, sentinel behavior, and special cases exactly.

### 25.3 Remaining unknowns

- Exact localized label and purpose of UI index 3.
- Full meaning of `Z/l.b`, `Z/l.a[]`, and the other fields of each list record.
- Whether every list record is a player character or whether the list can contain other selectable preview entities.
- Which action on a populated state-18 record selects it and what packet begins world entry.


## 26. Refinement — UI-mode-dependent trigger for the -103/0 list request

A closer read of the complete `b0/y.C()` method shows that the same request is exposed through two different UI index mappings, depending on `b0/e.M1`.

### 26.1 Normal UI branch (`M1 == false`)

The first packed switch maps selected index `x0 == 3` to `:pswitch_6`. That branch calls:

1. `La0/b.D()` to obtain the active connection wrapper.
2. `I((byte)0, (byte)-1)` to construct outer message `-103` with subcommand zero.
3. `b0/H.c()` to update the associated UI/loading state.

The serializer only writes the second byte when the subcommand is nonzero. Therefore the actual payload is exactly one byte: `00`. The argument `-1` is not serialized.

### 26.2 Alternate UI branch (`M1 == true`)

The method uses a second packed switch with a different index-to-handler mapping. In this branch, selected index `x0 == 4` maps to `:pswitch_10`, which performs the same `I((byte)0, (byte)-1)` call followed by `b0/H.c()`.

Selected index `x0 == 3` maps instead to `:pswitch_11`, which sends a separate outer message `-107` with an empty payload and sets `v0 = 20`. It must not be conflated with the `-103/0` list request.

### 26.3 State 18 initialization

The response-side `b0/y.Z0()` setup confirms these UI details:

- Sets screen/state field `D = 18`.
- Resets the selection/scroll index through `S0(0)`.
- Sets row/cell spacing field `e = 24`.
- Initializes `x0` to `-1` when `f0/a.u` is true, otherwise to `0`.
- Sets `R` to the number of records in vector `h0`.
- Computes content extent from `24 * recordCount - r0`, clamping the resulting content value to zero if negative.

This confirms the state-18 list layout and the two UI-mode-specific request entry points. It does **not** identify the action that chooses an individual record or the packet that enters the world.

### 26.4 Correction to section 25 wording

Section 25's statement that index 3 triggers `-103/0` is correct only for the `M1 == false` branch. In the alternate branch, index 4 triggers `-103/0`, while index 3 sends `-107`. Any protocol/UI reconstruction must preserve this mode-dependent mapping.

### 26.5 Next trace target

Continue from the state-18 input/render methods, especially hit-testing and record activation paths that access `b0/y.h0`. The next proof required is a specific selected-record callback and its outbound packet, followed by the inbound transition into world state. Do not infer this from the list request itself.


## 27. State-18 record activation — selection request identified

The state-18 record activation path is now mapped from the UI callback into the outbound serializer. This finding comes from direct Smali inspection of the REA #37 decoded APK; it has not yet been independently source-cross-checked against a decoded REA #38 tree.

### 27.1 Record preview and action menu

The state-18 input/tick path reads the selected record from `b0/y.h0` and stores it in `b0/y.T`. The selected object is a `Z/l` record. The client then builds a contextual action menu using localized strings `LZ/Y.P3` and `LZ/Y.t1`, with callback IDs `0x272e` and `0x272f`. The preview builder `b0/y.m(Z/l)` consumes the selected record's `Z/q` definition and its `Z/o[]` components to build the detail/preview text and presentation. This is direct evidence that the list records are selectable appearance-bearing entities; the exact localized labels should still be resolved from the active language resources.

### 27.2 Confirm/select callback `0x272e`

In `b0/y.e(int,Object)`, callback `0x272e`:

1. Obtains the active connection wrapper through `La0/b.D()`.
2. Reads the currently selected list index from `b0/y.x0` and narrows it to a byte.
3. Calls `La0/b.I((byte)1, (byte)x0)`.
4. Calls `b0/y.N()` to close/reset the transient menu/UI state.

`La0/b.I(byte,byte)` constructs outer message **-103** (`0x99`). It writes the first signed byte subcommand and, because the subcommand is nonzero, writes the second signed byte argument. Therefore the confirmed outbound selection payload is exactly:

| Order | Type | Value |
|---:|---|---|
| 1 | signed byte | subcommand = 1 |
| 2 | signed byte | selected record index (`x0`, narrowed to byte) |

This is the actual record-selection request, distinct from the `-103/0` list-fetch request. The client does not directly set its world/gameplay state in this callback; it sends the selection request and resets the UI overlay. The server response and world-entry transition remain to be traced.

### 27.3 Cancel/close callback `0x272f`

The second menu callback `0x272f` calls `g0/b.t.c()` on the primary connection singleton. It does not send the `-103/1` selection request. This is the close/leave path, not another selection mode. The precise user-facing label remains subject to localization-string resolution.

### 27.4 Inbound outer -103, subcommand 1 — do not assume it is the selection ACK

The existing inbound handler in `M/a.V(Y/a)` for outer **-103**, subcommand **1**, reads an int32 object/entity ID and one signed byte. It updates `b0/e.y1` on the current object if IDs match, otherwise looks up the object by ID and updates it; it then calls `b0/l.K(value,id)`.

Although the outer ID and inner subcommand match the outbound selection request, the inbound payload schema is not a simple echo of the selected list index. The handler's observed behavior is an object-state update. Until the surrounding server flow proves correlation, do **not** call this the selection acknowledgement or successful world-entry response.

### 27.5 Next trace targets

1. Trace what connection state and receive dispatcher are active immediately after `-103/1` is sent.
2. Identify any response that changes the active player/entity, switches the screen into world state, or initializes the map/zone.
3. Map `LZ/Y.P3` and `LZ/Y.t1` to their localized labels.
4. Determine whether the selected index is stable across list refreshes and whether the server returns a player/entity ID separately.
5. Cross-check these paths against a decoded REA #38 Smali artifact if that artifact can be recovered; do not imply this specific new trace has already been cross-checked.


## 28. Corrected localization mapping — distinguish “Change flag” from “Leave”

A second pass over the menu construction sites found that the earlier section 28 conflated two distinct actions in the same UI method. Correct mapping:

- The menu entry constructed with label Z/Y.I1 is **“Ganti bendera”** (“Change flag”) in the Indonesian localization. It is wired to callback 0x272e.
- The second entry is Z/Y.t1, **“Kembali”** (“Back”), wired to callback 0x272f.
- The separate Z/Y.P3 label is **“Tinggalkan”** (“Leave”), but it is wired to callback 0x7d6, not 0x272e. It must not be used to describe outer -103 subcommand 1.

When callback 0x272e runs, the client sends outer -103 with subcommand 1 and the selected row index. The exact action is therefore a **change-flag request**, not a generic confirmation and not the “Leave” action. The list's overall game purpose remains unresolved; do not infer it from this action label alone.


## 29. State-18 records resolve through the local `NRitem0` definition table

The `Z/l` records returned by outer `-103/0` are not free-form character objects. Their leading signed short is passed to `Z/r.a(short)`, which resolves the value through `Z/r.a`, a local `Hashtable` keyed by `Short` and populated with `Z/q` definitions.

The definition table is loaded by `a0/a.h(DataInputStream, boolean)`. In its item-definition branch, the loader clears `Z/r.a`, reads a signed-short definition count, creates one `Z/q` per indexed definition, reads its fields, and inserts each definition into the table. The same loader has a persistence path named `NRitem0`. The `Z/q` fields populated by this parser include:

- `a`: definition index/ID (the parser assigns the loop index);
- `b` and `c`: signed-byte category/type fields;
- `d` and `e`: modified-UTF strings, passed through the client's string decoder;
- `i`: signed 32-bit value;
- `f` and `g`: signed 16-bit values;
- `h`: boolean.

The selected-record detail builder `b0/y.m(Z/l)` reads `Z/q.c`, `Z/q.d`, and the `Z/o[]` component list to compose localized preview/detail text. The row renderer reads `Z/q.d` as the visible title and uses other definition/component fields for its visual/stat display.

### 29.1 What this changes — and what it does not

- **Confirmed:** the list records reference a local definition catalogue populated/persisted through the `NRitem0` path. Their contents are definition-backed records with typed attributes, not merely a list of player names.
- **Strongly suggested:** this is an item/object catalogue or item-like entity list, given the resource/cache name `NRitem0` and the way the detail builder renders definition strings and typed attributes.
- **Not proven:** whether state 18 is inventory, a shop, a drop/leave screen, a group/instance roster, or another UI using item/object definitions. The localized action “Tinggalkan” (“Leave”) is a further reason not to assume this is character selection.

Keep the protocol model neutral: `-103/0` returns a list of `Z/l` records referencing `Z/q` definitions; `-103/1` carries the selected list index when the first action is invoked. The exact gameplay operation is still unknown.


## 30. REA #37 — stronger classification of the state-18 record details

A deeper trace of the detail builder b0/y.m(Z/l) reveals additional semantics for the records returned by outer -103, subcommand 0.

### 30.1 Race restriction encoded in the referenced definition

- The builder reads Z/l.b -> Z/q.c (signed byte).
- When that value differs from the player's current race/state field b0/e.z, it emits a restriction line using:
  - value 0: localized string Z/Y.h2, Indonesian literal **"Hanya untuk Bumi"** (Earth only);
  - value 1: Z/Y.i2, **"Hanya untuk Namekian"**;
  - value 2: Z/Y.j2, **"Hanya untuk Xaiyan"** (Saiyan; spelling as shipped).
- This proves that the definition's c byte participates in a race restriction display. It does not by itself prove the record is a skill; it establishes a race-gated catalogue entry.

### 30.2 Required power versus the player's power

- Z/q.i is displayed after localized label Z/Y.k2, whose shipped Indonesian text is **"Power dibutuhkan"** ("Power required").
- The same value is compared against b0/e.m (a long field on the player/game state object).
- If the required value exceeds b0/e.m, the detail text adds Z/Y.l2 (**"Power kamu"**, "Your power") and prints the current b0/e.m value.
- Therefore Z/q.i is confirmed as a required-power threshold used by this UI, and b0/e.m is the current-power value used for the comparison. Do not relabel either as money/currency.

### 30.3 Additional detail fields and attributes

- Z/q.e is appended to the detail text as a separate description section.
- Z/q.f is copied into b0/y.t0 when the detail builder finishes; its exact meaning remains unresolved.
- The builder walks the record's Z/o[] attributes and interprets selected type IDs specially:
  - type 0x48 can add a visible [+N] suffix;
  - type 0x29 contributes formatted definition text for attribute values 1–4;
  - types 0x66 and 0x6b populate two byte fields in the detail model;
  - other attributes can be formatted from their Z/p metadata.
- These are UI interpretations only. The full b0/l.k attribute/type table still needs decoding before assigning semantic names to every attribute.

### 30.4 Updated interpretation

The -103/0 records are not arbitrary player profiles. They are definition-backed entries whose details can include a race restriction, a required-power threshold, the player's current power, a description, and typed attributes. This makes a **skill/ability-like catalogue** a plausible interpretation, especially given the app's separate localized "Skill" UI label, but the exact state-18 screen purpose and the operation behind -103/1 are **not yet proven**. Keep the protocol implementation neutral until the caller/navigation path identifies the screen unambiguously.

Evidence scope: REA run #37 decoded Smali only. No claim is made that this particular field interpretation has been independently cross-checked against REA #38 source-level Smali.


## 31. REA #37 — identify the -103/1 action as a change-flag request

The menu construction and response handler together narrow the semantics of outer -103, subcommand 1:

- In b0/y.o1(), the menu entry wired to callback 0x272e uses Z/Y.I1. The Indonesian localization assigns I1 the literal **“Ganti bendera”** (“Change flag”). The adjacent callback 0x272f is labeled **“Kembali”** (“Back”).
- A separate entry using Z/Y.P3 (**“Tinggalkan”**, “Leave”) is wired to callback 0x7d6. That is a different action and must not be conflated with -103/1.
- Callback 0x272e sends outer -103 with subcommand byte 1 and the selected row index as its second byte.
- The inbound -103/subcommand-1 handler reads an int32 entity/object ID followed by a signed byte. It updates the matching object's b0/e.z1 field (or finds the object by ID), then calls b0/l.K(value,id).
- b0/e.z1 is used by the renderer as the first argument to h0/h.b(IIIIILa0/b;), which resolves/draws a sprite resource. Thus the response's signed byte is used to update a rendered sprite/flag-like marker on the entity.

**Conclusion:** -103/1 is a client request to change the selected record's flag/marker; the server's subcommand-1 response supplies an entity ID and a new signed-byte sprite/marker value. This does not yet identify what the records represent or whether the flag is a country flag, team marker, status icon, or another visual flag. Preserve the byte as an opaque flag/sprite selector in a private-server implementation until the resource mapping is decoded.

Evidence scope: REA #37 decoded Smali only.


## 32. REA #37 — alternate state-18 branch emits an empty outer -107 message

The alternate UI branch already identified in section 26 has been traced down to the actual packet constructor:

- In `b0/y.C()`, the alternate-mode branch for the relevant UI index enters `:pswitch_11`.
- It obtains the active `La0/b` connection wrapper and constructs `LY/a` with outer message ID **-107** (`0x95`).
- It writes no payload fields before passing the message to `Lg0/b.j(LY/a)`. The outbound message is therefore outer `-107` with an empty body.
- The branch also calls `b0/H.c()` to update the UI/loading state.

### 32.1 Receive-side check

The central gameplay/control receive dispatcher `M/a.V(Y/a)` was checked against its packed-switch ranges and explicit comparisons. Its listed negative-ID ranges include `-128..-119`, `-117..-115`, and `-103..-100`, among other handlers; **-107 is not mapped to a case in this dispatcher**.

This is a bounded negative finding: it establishes that `M/a.V()` has no dedicated receive branch for outer `-107`. It does **not** prove that the remote server ignores the message, that no other client dispatcher can receive a related response, or what server-side operation the message requests.

### 32.2 Protocol handling rule

Record this as a separate outbound message family:

| Direction | Outer ID | Payload | Trigger |
|---|---:|---|---|
| Client → server | -107 (`0x95`) | empty | alternate UI branch in `b0/y.C()` |

Do not merge it with `-103/0` (list request) or `-103/1` (change-flag request). Its gameplay meaning and any server response remain unknown. Evidence scope: REA #37 decoded Smali only.


## 33. REA #37 — gameplay receive families -128 and -127 decoded

The main gameplay/control dispatcher M/a.V(Y/a) maps outer message IDs -128 (0x80) and -127 (0x81) to dedicated handlers M/a.R(Y/a) and M/a.U(Y/a), respectively. These are receive-side handlers; no corresponding outbound request has been established here.

### 33.1 Outer -128 — entity-scoped event/effect records

The handler reads a signed-byte subtype followed by a signed 32-bit entity ID. It resolves that ID to the local player object when it matches the current player's ID, otherwise through b0/l.D(id).

- Subtype 0: reads a signed short, signed byte, signed byte, signed short, and signed byte. If the entity exists, it constructs an m/e record using those values and the entity reference, calls b0/e.p0(0, record.a), then appends the record to the entity's V3 vector.
- Subtype 1: reads one signed short and calls b0/e.p0(0, short) on the resolved entity.
- Subtype 2: calls b0/e.p0(-1, 0) on the resolved entity; no further fields are read.
- Other subtype values have no decoded branch in this method.

The data shape and storage prove this is an entity-scoped event/effect record family. The exact meanings of the five subtype-0 fields and the visual/gameplay meaning of the event are not yet established; preserve them as opaque typed fields.

### 33.2 Outer -127 — short-array data routed to b0/i

The handler begins with a signed-byte subtype:

- Subtype 0: reads a signed-byte count, that many signed shorts, then a signed byte, signed int32, and signed short. It calls b0/i.i(shortArray, byte, int32, short).
- Subtype 1: reads a signed-byte count and that many signed shorts, then stores the array in b0/i.H and sets b0/i.i = 3.
- Other subtype values have no decoded branch in this method.

The target b0/i.i(...) initializes internal arrays and screen-relative geometry before processing the supplied short array. This confirms a separate client subsystem/data stream, but its exact user-facing purpose and the semantic meaning of each array value remain unresolved. Do not label it as map/zone bootstrap without tracing its lifecycle and renderer.

### 33.3 Relevance to world entry

These packets demonstrate that the gameplay dispatcher already handles entity-scoped state and a separate short-array subsystem. They are useful candidates for later world-state reconstruction, but neither handler alone proves the login-to-world transition or initial map/player spawn. Evidence scope: REA #37 decoded Smali only.


### 34. Entity effect lifecycle and the -127 subsystem — deeper trace (REA #37)

#### 34.1 Outer -128 records are animated effect instances

The earlier subtype-0 parser creates an `m/e` instance and appends it to the target entity's `b0/e.V3` vector. The follow-up trace confirms this is an entity-owned visual-effect lifecycle, not merely an opaque event log:

- `m/e` keeps an effect/type ID in field `a`, animation/frame counters and position-related values, plus a reference to the owning `b0/e` entity.
- Its resource lookup `m/e.b(id)` searches the shared effect-definition collection `m/e.z`.
- When a definition is not already loaded, the constructor builds a resource path under `/x{clientType}/effectdata/{effectId}/data` and prepares the corresponding `m/f` definition. This is the client-side resource/animation definition path; it does not reveal the server's authoring rules.
- `m/e.e()` advances/updates the effect instance. Entity method `b0/e.N0()` iterates `V3` and calls it.
- The entity/world render path iterates `V3` and calls `m/e.d(canvas)`, which delegates drawing to the resolved `m/f` definition when its drawable resource is present.
- `b0/e.p0(-1, ...)` clears the entity's entire `V3` collection. For a nonnegative first argument, the method searches by effect ID (field `m/e.a`) and removes the matching instance.

This confirms outer -128 subtype 0 creates an entity-scoped animated effect; subtype 1 and subtype 2 operate on that same effect collection (update/remove by effect ID and clear-all respectively, as previously traced). The five payload fields read by subtype 0 still cannot be assigned reliable semantic names beyond their constructor destinations; do not infer damage, duration, or effect category from their primitive types alone.

#### 34.2 Outer -127 and b0/i: dedicated visual/UI subsystem, purpose unresolved

The -127 receiver is not a generic world-map parser. The deeper trace confirms:

- `b0/i.p()` lazily creates a singleton and initializes fixed UI/resource state, including `/e/e_1.png`, `/e/e_0.png`, and an optional `/e/e_2.png` resource; it also initializes screen-relative coordinate constants and internal byte/array state.
- Subtype 0 calls `b0/i.i(shortArray, byte, int32, short)`. That method returns immediately for an empty short array; otherwise it derives geometry from current screen dimensions and the current `b0/e` scene dimensions, sets internal layout/scroll parameters, and allocates four integer work arrays of length 175 before processing the supplied short values.
- Subtype 1 stores its short array in `b0/i.H` and sets the singleton state byte `b0/i.i` to 3.
- The singleton has substantial drawing, update, and input/state methods, but the inspected packet handler and resource names do not establish its exact screen or gameplay purpose. Treat it as a dedicated client visual/UI subsystem fed by -127, not as confirmed map tiles, zone data, inventory, or spawn data.

#### 34.3 Implications for world-entry reconstruction

We now have a concrete distinction: -128 carries per-entity animated-effect lifecycle operations, while -127 feeds a separate singleton visual/UI subsystem. Neither packet is sufficient evidence of the first world-entry message. The next trace should follow the actual scene/entity construction and the call that changes the active screen from the login/selection flow into the in-world renderer. Evidence scope: REA #37 decoded Smali only; no REA #38 source-level cross-check is claimed.


### 35. Active world-entity lifecycle: add, remove, and coordinate update (REA #37)

The central inbound parser `a0/a.n(Y/a)` has a packed-switch range beginning at outer ID `-13`. The branch at `-5` (0xfb) is a concrete entity-registration path; adjacent branches `-6` and `-7` implement removal and position update against the same registry.

#### 35.1 Outer -5 — parse and register an entity

Wire order observed:

1. signed int32 entity ID, stored in `b0/e.y`.
2. signed int32 entity class/type, stored in `b0/e.Y`. If it equals `-100`, instantiate subclass `b0/s`; otherwise instantiate `b0/e`. If it equals `-2`, set the special `w3` flag.
3. Parse the shared entity body with `La0/a.p(entity, message)`.
4. If that parser succeeds, read the remaining entity metadata and register the object in `b0/l.D1` unless an entity with the same ID is already present.

The shared body parser consumes, in order: signed byte `G`; boolean `R0`; signed byte `B0`; signed byte index into `b0/l.J1` assigned to `k0`; signed byte `z`; signed short `e2`; modified UTF `X`; int64 `L` (also copied to `Q3`); int64 `M`; signed shorts `g2`, `f2`, `h2`; one signed byte; signed shorts `p`, `q` (also copied to `W2`, `X2`); signed shorts `I`, `J`; then a signed-byte optional-tail marker. When the marker is positive, the method consumes a further byte, two int32 values and a short, then reaches an exception path and returns failure; this unusual branch is not to be silently normalized in a compatible parser.

After a successful body parse, the outer -5 handler also reads a signed byte into `v3`, a signed short used to set several entity flags/metadata (including special cases 0x15a–0x15f, 0x18c and 0x214), then a signed byte `y1`, a boolean `j`, and a trailing short/byte/short triple into `d4`, `h4`, `p4` (the triple is guarded by a local exception handler). It calls `b0/l.K(y1, entityId)` and `m/e.a(entity)` afterward.

The entity registry is explicitly `b0/l.D1`: `b0/l.D(id)` linearly searches this vector by `b0/e.y`, and the world renderer iterates this same vector to update/draw entities. Thus -5 is confirmed as an active-world-entity create/register packet, not just a menu preview record. The body fields `p/q` are the entity's coordinates: the adjacent movement handler updates those same fields through `b0/e.Z(x,y,0)`, and rendering uses them as entity position inputs. Avoid assigning semantic names to the remaining obfuscated fields without further call-site evidence.

#### 35.2 Outer -6 — remove an entity by ID

The -6 branch reads one int32 entity ID and searches `b0/l.D1`. For the matching entity it may first enqueue a removal/transition effect using its current `p/q` coordinates, depending on entity flags; if the entity is not marked for retention, it removes that object from the registry. This is a world-entity removal path.

#### 35.3 Outer -7 — update an entity's coordinates

The -7 branch reads an int32 entity ID, finds it in `b0/l.D1`, then reads two signed shorts and calls `entity.Z(x,y,0)`. The `Z` method compares the incoming coordinates with current `p/q`, computes movement deltas, and updates the entity's movement/position state. This confirms that `p/q` are positional coordinates and that -7 is an entity movement/update message.

#### 35.4 What this establishes — and what remains open

We now have a concrete active-world object lifecycle: `-5` create/register, `-7` move/update coordinates, and `-6` remove. This is the first strong world-scene entity pipeline found in the inspected code. It still does not, by itself, identify the initial map/zone bootstrap, the exact message that changes the active screen, or which entity ID represents the local player. The branches were cross-checked against the identical decoded projects #37 and #38 (see section 101).


### 36. How the active entity registry participates in the world frame (REA #37)

The follow-up into the scene loop confirms that `b0/l.D1` is not a passive lookup table:

- In the main scene update loop (`b0/l.g()`), the client iterates every object in `D1` and calls `b0/e.O0()` on each. This is the per-frame entity update path.
- In the scene drawing path (`b0/l.d(La0/b)`), the client iterates `D1` and conditionally draws each entity through `b0/e.j0(canvas, entity.p, entity.q, 0)` when the entity's render flag `M2` and the relevant scene/camera mode are active.
- The same drawing path separately obtains `b0/e.a0()` (static singleton `b0/e.Y4`) and, under the same render-mode condition, calls its `j0` method using its own `p/q` coordinates. The singleton is initialized with `f0=true` and `e0=true` by `a0()`, and is maintained separately from the `D1` vector.
- `b0/l.A0()` clears `D1` together with several related transient entity/effect collections. This is a scene-state reset operation, not a network message.

This confirms the client has two distinct scene representations: a vector of network-registered entities and a separately held singleton entity object. It is consistent with the singleton representing the locally controlled player, but the inspected code here does not establish how its network ID is assigned or synchronized; keep that identity link open. Also, the -5 packet's entity registration and the local singleton must not be conflated.

#### 36.1 World-entry implications

The active-world scene loop is now established: entities registered through -5 are updated and rendered from `D1`, while the singleton `Y4` is handled separately. The next missing link is the packet or transition routine that populates/initializes `Y4` and loads the scene's map/terrain data. Evidence scope: REA #37 decoded Smali only.


### 37. Outer -30 (0xe2), subcommand 0 — local-player/session-state initialization (REA #37)

A stronger world-entry lead was found by tracing the separate dispatcher `a0/a.n(Y/a)`. Its packed-switch table maps outer message ID `-30` (`0xe2`) to `a0/a.k(Y/a)`. That handler begins by reading a signed-byte subcommand. Subcommand 0 is a substantial initialization branch, distinct from the -5 remote-entity registration packet.

#### 37.1 Reset and local-player object binding

Subcommand 0 performs these operations before parsing the local state:

- replaces `b0/A.c0` with a new vector;
- clears `Z/V.u`, `b0/l.D1`, `b0/l.E1`, and `b0/e.L4`;
- calls `b0/l.Y()`, which lazily loads the three water-related resources `/tWater/wtf.png`, `/tWater/twtf.png`, and `/tWater/wts.png`;
- obtains `b0/e.a0()` (the `Y4` singleton) and stores that exact object reference in `b0/l.O1`.

It then reads an int32 and assigns it to `Y4.y`. This is the first direct network assignment of an entity/player ID to the singleton previously seen rendered separately from `D1`. The singleton is therefore not merely an unassigned local visual placeholder: this packet binds a server-supplied ID to it. The code's separate storage in `O1` and the later use of `O1` as a reference to the same object further support its role as the local controlled entity. This is now strong evidence of local-player identity, although the exact user-facing label is not present in the obfuscated field names.

#### 37.2 Confirmed payload prefix for subcommand 0

After the int32 ID, the handler reads and stores the following sequence on `Y4`:

1. signed byte -> `A` (int field)
2. signed byte -> `z` (int field)
3. signed short -> `e2` (int field)
4. modified UTF -> `X`
5. signed byte -> `A0`
6. signed byte -> `B0`
7. signed int64 -> `m`, then calls `Y4.n()`
8. signed short -> `I`
9. signed short -> `J`
10. signed byte index into `b0/l.J1` -> `k0`
11. signed-byte count followed by that many signed shorts; each short is resolved through `Z/O.a(short)` and passed to `La0/a.B(...)`.

The handler then copies two scene timing/clock values from `Y4.L` and `Y4.K` into `b0/l.w0` and `b0/l.t0`, and continues with more player state:

12. signed int64 -> `h0`
13. signed int32 -> `j0`
14. signed int32 -> `i0`

It derives display strings from `h0`, `i0`, and `j0`, and reads a signed-byte count to allocate `Y4.v0` (an array of `Z/l` records). Each non-sentinel entry resolves a `Z/q` definition, reads an int32 and two modified UTF strings, then a part count and associated `Z/o` data. This array is distinct from the `D1` world-entity registry; do not assume these records are remote entities.

The parser continues beyond the inspected prefix, so this is not yet a complete packet schema. The signedness, modified-UTF encoding, count widths, sentinel handling, and order above must be preserved exactly.

#### 37.3 Significance and limits

Outer -30/subcommand 0 is now a confirmed local-player/session-state initialization message: it clears the prior scene registries, binds the server-supplied ID to the separate `Y4` object, and fills its state and associated record arrays. It is a much stronger world-entry candidate than -127/-128 or the remote entity -5/-3/-4 family.

It still does not prove that this is the only scene-entry packet or contain the complete map/terrain data. The water resource loads are only three water textures; do not mistake them for the map loader. Continue tracing the rest of the subcommand-0 payload, the transition to the active scene renderer, and the separate map/zone data handlers. Evidence scope: REA #37 decoded Smali only; no REA #38 source-level cross-check is claimed.


### 38. Outer -30/subcommand 0 — continuation, collection blocks, and end-of-handler (REA #37)

The full remainder of the subcommand-0 branch was traced. This extends the previously documented prefix; it is not a second packet or a separate message.

#### 38.1 Three item/record arrays after the player fields

After the initial player fields and the first `v0` array described in section 37, the handler reads two further byte-counted arrays: `t0` and `u0`. Each array entry begins with a signed short definition ID. A value of -1 is a null/empty slot and skips the remaining fields for that entry. Otherwise the parser:

1. Resolves the short through `Z/r.a(short)` into a local `Z/q` definition.
2. Reads an int32 into `Z/l.g`.
3. Consumes two modified UTF strings (the inspected parser does not retain either string in the `Z/l` object at this point).
4. Reads a signed byte part count and, when nonzero, parses that many `Z/o` entries using `a0/a.u(Y/a)`.

For entries in `t0`, the parser also records their array index in `Z/l.f`, computes a derived value via `b0/y.F(Z/l)` into `Z/l.r`, and updates aggregate flags/counters based on the definition category byte `Z/q.b` (including category values 6 and 1). The `u0` entries similarly get their derived `r` value and contribute to `b0/y.Q` when a slot is empty.

A separate method `b0/e.p()` later processes `u0`: it selects entries whose definition flag `Z/q.h` is true, merges entries with equal definitions by adding their `g` quantities, removes merged slots, and compacts remaining entries toward the front. This is strong evidence that `u0` is a quantity-bearing collection with stack/merge semantics, but its exact UI label or game category is not established by this method alone. Do not label `v0`, `t0`, or `u0` as a specific inventory/equipment/storage category without tracing all consumers.

#### 38.2 Additional trailing state after the arrays

After the three arrays, the handler:

- sets `Y4.w = 1`;
- reads a signed short count and allocates two static short arrays `b0/e.H4` and `b0/e.I4` of that length, then reads two signed shorts per index;
- reads three signed shorts into the current player's per-mode row in `b0/q.a` (indexed by `Y4.z`);
- reads a signed byte and sets `Y4.j` true only when its value is exactly 1;
- reads an int32 time offset in seconds, multiplies it by 1000 and subtracts it from the local clock, storing the result in `b0/l.Y2`;
- reads one signed byte into `b0/l.g4`;
- calls `La0/b.D().F0((byte)Y4.z)` and then `La0/b.D().e()`;
- attempts to read a trailing short, byte, short into `Y4.d4`, `Y4.h4`, and `Y4.p4` inside a local exception guard.

Finally it calls `com.blue.dragonball.MainActivity.a()`. Inspection of that method shows it only calls the billing helper `InapV3.handleAllPurchases()` inside a try/catch. It is not the scene transition or world-render activation routine. This distinction matters: the -30/0 handler initializes substantial local-player state, but this final call does not prove that the screen has switched to the world.

#### 38.3 Updated interpretation and remaining gaps

The complete -30/0 handler is a broad local-player/session initialization payload with multiple definition-backed arrays, counters, per-mode values, and timing state. One of its collections has explicit merge/compaction behavior, consistent with quantity-bearing records. Exact labels for the three arrays remain open. The branch does not parse a clear tile grid/map dimensions/terrain payload in the inspected code, and its final helper is billing-related, not scene transition. The map/zone loader and the precise screen-state switch remain separate targets. Evidence scope: REA #37 decoded Smali only.


### 39. World map bootstrap, tile grid, scene objects, spawn coordinates, and screen switch (REA #37)

The requested five areas can now be tied to two distinct inbound messages and the scene lifecycle. This is a confirmed client-side sequence, not a claim about the server's internal implementation.

#### 39.1 Map identity and local base-map file — outer -24 (0xe8)

The central `a0/a.n(Y/a)` dispatcher maps outer ID -24 (`0xe8`) to the map-setup branch. Its payload prefix is:

1. unsigned byte -> `b0/J.q` (map identifier)
2. signed byte -> `b0/J.w`
3. signed byte -> `b0/J.e` (tile/resource-set selector used by `b0/J.i()`)
4. signed byte -> `b0/J.t`
5. one additional signed byte consumed without a retained field in this branch
6. modified UTF -> `b0/J.p` (map-associated string)
7. signed byte -> `b0/J.s`

The handler clears several prior scene/map collections and resets transient scene state before loading the local base map through `b0/J.j()`. That method opens `/mymap/{mapId}`, reads the first two bytes as grid width `b0/J.a` and height `b0/J.b`, allocates `g` with capacity based on the grid, and reads width × height cell bytes into it. It then allocates the same-sized auxiliary array `h`. The file is a local base-map resource selected by the server-provided map ID; do not assume the file alone is the complete live map.

#### 39.2 Dynamic terrain/tile grid — outer -28 (0xe4), subcommand 10

The dispatcher maps outer -28 to `a0/a.j(Y/a)`. That handler reads a signed-byte subcommand; subcommand 10 (0x0a) is the map-grid branch:

- reads signed-byte width into `b0/J.a`;
- reads signed-byte height into `b0/J.b`;
- allocates `b0/J.g` of width × height;
- reads one byte per cell, normalizing negative signed-byte values by adding 256 (so stored cell values are unsigned 0–255);
- allocates `b0/J.h` with the same length;
- delegates the remaining map-scene data to `a0/a.g(Y/a)`;
- reads one further signed byte and stores `b0/J.o = (value != 0)`.

The map renderer indexes cells row-major as `x + y * width`. Tile coordinates are scaled in 24-pixel units (the accessors divide pixel coordinates by 24 and the renderers multiply cell coordinates by 24). `b0/J.g` is the primary per-cell tile/value grid. `b0/J.h` is a distinct per-cell integer flag grid queried by collision/render helpers; its individual bit meanings are not all established. Render code explicitly tests masks including 0x20, 0x40, 0x80, and 0x100, so preserve it as a bitfield rather than flattening it into a boolean.

#### 39.3 Tile graphics, background layers, and scene objects

The tile renderer uses the grid arrays plus image resources. `b0/J.i()` resolves the selected tile set from `b0/J.e` and loads a tile image through the client resource loader (paths include `/t/{tileSetId}$1.png` and the client-type-specific tile-set path). Drawing helpers render 24×24 map cells and apply the separate `h` bitfield to select overlay/animated tile treatments.

The delegated `a0/a.g()` parser begins by reading two signed shorts and assigning them to the local player singleton `b0/e.Y4.p` and `Y4.q`; the same values are copied to the entity's map/session coordinate mirrors `D1/E1` and `W2/X2`. It then parses counted scene-associated records, including records constructed as `Z/X` (four shorts, two booleans, and modified UTF) and a counted `b0/u` family with multiple flags, short/int/long fields and subtype-specific objects. These are stored/processed through scene collections including `b0/l.G1` and `b0/u.t0`. Their exact gameplay labels are not established solely by this parser, so describe them as scene-object/metadata records rather than assuming every one is a door, NPC, decoration, or collision object.

A separate background-definition path constructs image paths under `/mapBackGround/{backgroundId}.png` for map-background entries. The map scene therefore has at least three distinguishable visual/data components: (a) the per-cell tile grid and tile atlas, (b) per-cell flags/overlay treatments, and (c) background/scene-object records. Do not treat them as one flat tile array.

#### 39.4 Initial local-player coordinates

The first two signed shorts in `a0/a.g()` are assigned directly to the local singleton's `p/q` position fields and mirrored into `D1/E1` and `W2/X2`. This parser is called immediately after the dynamic map grid is read in outer -28/subcommand 10. Combined with the earlier outer -30/0 assignment of the server entity ID to `Y4.y`, this establishes the local-player identity and initial position as separate pieces of the initialization sequence:

- outer -30/0: assigns the server-provided entity ID to local singleton `Y4.y` and initializes player/session state;
- outer -24: selects map ID and loads local base-map metadata/grid;
- outer -28/15: supplies the live grid, then supplies the local singleton's initial `p/q` coordinates and scene-object records.

Coordinates are signed shorts in the wire format. Their unit is consistent with the entity coordinate fields used by movement packet -3; the renderer and map grid use 24-pixel cells. Do not assume the spawn coordinates are tile indices: they are assigned directly to the entity's position fields.

#### 39.5 Exact screen-state switch to the world scene

After `a0/a.g()` returns and the trailing map flag is read, the outer -28/subcommand-15 handler closes/releases the message streams and calls `b0/l.J().f()`. `b0/l.f()` performs scene-entry setup and invokes its superclass `h0/k.f()`. That superclass method explicitly executes `sput-object p0, Lf0/a;->a0:Lh0/k;` and enables full-screen mode. This is the concrete active-screen assignment: the current screen reference becomes the `b0/l` world-scene instance.

Therefore, the strongest supported transition point in the inspected client is not the earlier -30/0 player-state packet and not the outer -24 map-ID packet. It is the completion path of outer -28/subcommand 10, after the live grid and associated scene data are parsed, when `b0/l.f()` calls the superclass screen setter.

#### 39.6 Five-point status

1. **Map dimensions:** confirmed as signed-byte width/height in the live grid packet; the local `/mymap/{id}` file also begins with width/height bytes.
2. **Terrain/tiles:** confirmed as width × height row-major byte values in `b0/J.g`, normalized to unsigned 0–255; tile cell size is 24 px.
3. **Layers/static elements:** confirmed separate tile atlas, per-cell flag bitfield, map-background image definitions, and counted scene-object/metadata collections. Exact semantic labels for every object subtype remain open.
4. **Initial coordinates:** confirmed as the first two signed shorts parsed by `a0/a.g()`, assigned to local singleton `Y4.p/q`.
5. **Screen transition:** confirmed when outer -28/subcommand 10 completes and calls `b0/l.f()`; superclass `h0/k.f()` sets `Lf0/a.a0` to the world-scene instance.

Evidence scope: REA #37 decoded Smali only. REA #38 has not been source-level cross-checked for these findings. A compatible server/parser must preserve the separate packet boundaries, signedness, counts, byte normalization, 24-pixel tile geometry, and the ordering above.


## 40. Map auxiliary flags: confirmed bit tests, renderer effects, and local mutation

**Evidence scope:** REA #37 decoded Smali only, principally `b0/J.smali` and movement/position code in `b0/e.smali`. This section records client-side use; it does not assign undocumented game meanings to individual bits.

### 40.1 The auxiliary array is a bitfield

- `b0/J.h` is an `int[]` with the same number of entries as the map grid. Its index is row-major: `tileX + tileY * mapWidth`.
- `b0/J.o(tileX,tileY)` returns the raw integer at that cell. On an out-of-range/error path it returns sentinel `1000`; that fallback is not a valid flag combination.
- `b0/J.p(pixelX,pixelY,mask)` converts pixel coordinates to tile coordinates by integer division by 24, then tests `(flags & mask) == mask`. This is direct evidence that the array is a combinable bitfield.
- `b0/J.q(pixelX,pixelY)` returns the raw flags at the corresponding tile. It also returns 1000 on its caught error path.
- `b0/J.h(pixelX,pixelY)` clears bit `0x200` at that tile using `flags & ~0x200`; it leaves all other bits unchanged.

### 40.2 Bit tests with visible renderer consequences

The map drawing code in `b0/J` performs these confirmed tests:

| Mask | Observed client behavior | What is not established |
|---:|---|---|
| `0x10` | Calls the special tile-overlay helper `b0/J.m(...)` with a horizontally adjusted screen position. | The semantic object represented by the flag. |
| `0x20` | Draws a 24×24 overlay from image resource `b0/J.j`; source-frame selection depends on the animation/frame counter. | Whether this is water, foliage, a hazard, or another tile effect. |
| `0x40` | Gates entry into a conditional map-rendering branch. | A gameplay label such as passable, blocked, or animated. |
| `0x80` | Draws a 24×24 overlay from image resource `b0/J.k`, also with frame selection. | The exact visual/environmental meaning. |
| `0x100` | Causes the relevant tile-rendering branch to skip that cell. | Whether this means hidden, empty, occluded, or a special rendering layer. |
| `0x200` | In map mode value 2, invokes `b0/J.m(...)` for a non-default tile value; another branch also uses this mask to select that overlay helper. | The world object or gameplay state represented. |

These are rendering consequences, not decoded semantic names. A private implementation should preserve the bit tests and their independent combination rather than replace them with a guessed enum.

### 40.3 Movement code modifies the bitfield locally

A movement/position routine in `b0/e.smali` checks mask `0x400` through `b0/J.p(...,0x400)`. When that test succeeds, it ORs `0x200` into two cells in `b0/J.h` near the entity's position. Other branches test mask `0x200` at adjacent coordinates and call `b0/J.h(...)` to clear that bit.

This proves that at least some flag values are mutable client-side runtime state, not just immutable bytes copied from the initial map packet. The code ties the `0x200` marker to movement/nearby-cell handling, but does not establish its exact gameplay meaning. Do not model `h` as a read-only server snapshot.

### 40.4 Protocol implications and open questions

1. Preserve the initial `h` array independently from tile values `g`.
2. Preserve 24-pixel coordinate-to-cell conversion and row-major indexing.
3. Preserve bitwise OR/AND behavior, including the selective clear of `0x200`.
4. Do not infer collision semantics from the presence of the `0x400` test alone; trace the caller and all movement branches before naming it.
5. The inspected writes are local array mutations. No separate inbound packet that incrementally patches `h` has yet been confirmed.
6. Exact meanings of masks `0x2`, `0x10`, `0x20`, `0x40`, `0x80`, `0x100`, `0x200`, and `0x400` remain partly or wholly unknown. The observed effects above are the current evidence-backed labels.

### 40.5 Source files inspected

- `smali/b0/J.smali`: raw flag accessors, mask tests, map tile rendering and overlay helpers.
- `smali/b0/e.smali`: movement/position logic that tests `0x400`, sets `0x200` in nearby cells, and clears `0x200`.


## 41. Scene metadata records following the local-player coordinates

**Evidence scope:** REA #37, `a0/a.g(Y/a)`, `Z/X.smali`, and `b0/u.smali`. This section documents wire structure and constructor dispatch. It does not assign semantic names such as NPC, door, portal, decoration, or monster to the records.

### 41.1 Position prefix and first counted family: `Z/X`

Immediately after the two signed-short coordinates assigned to the local singleton `Y4.p/q`, `a0/a.g()` reads a signed-byte count and iterates that many records. Each record constructs `Z/X` from the following fields, in order:

| Order | Wire type | Destination |
|---:|---|---|
| 1 | signed short | `Z/X.a` |
| 2 | signed short | `Z/X.b` |
| 3 | signed short | `Z/X.c` |
| 4 | signed short | `Z/X.d` |
| 5 | boolean | `Z/X.e` |
| 6 | boolean | `Z/X.f` |
| 7 | modified UTF | decoded through `b0/C.c`, then used to construct the associated `Z/G` value |

The constructor also consults current map/mode state (`b0/J.q`) and local-player state before following its internal registration/rendering branches. Therefore these are not merely opaque strings in a passive list: the client constructs a typed scene-side object for each record. The exact visual/gameplay label of the record remains unknown.

### 41.2 Second counted family: `b0/u`

After the `Z/X` records, `a0/a.g()` reads another signed-byte count and clears `b0/u.t0` before parsing that many `b0/u` records. The observed wire fields for each record are:

| Order | Wire type | Handling |
|---:|---|---|
| 1 | boolean | consumed, not retained in the constructor call |
| 2 | boolean | constructor boolean argument |
| 3 | boolean | consumed, not retained in the constructor call |
| 4 | boolean | constructor boolean argument |
| 5 | boolean | constructor boolean argument |
| 6 | signed short | constructor integer argument |
| 7 | signed byte | constructor integer argument |
| 8 | signed int64 | constructor long argument |
| 9 | signed byte | consumed, not retained in the constructor call |
| 10 | signed int64 | constructor long argument |
| 11 | signed short | constructor short argument |
| 12 | signed short | constructor short argument |
| 13 | signed byte | constructor byte argument |
| 14 | signed byte | constructor byte argument |
| 15 | boolean | stored after construction in `b0/u.I` |

The constructor also receives the zero-based record index. Its signature is `b0/u.<init>(IZZZIIJJSSBB)`. The client then consults the subtype table `b0/u.r0` using the record's `C` value and may derive additional positioning/state fields.

### 41.3 Subtype-specific helper construction

The parser contains explicit subtype branches:
- `C == 0x46`: creates a `b0/d` helper using the record index, subtype-related integer, two position-like integers, and the two long values.
- `C == 0x47`: creates a `b0/a` helper from the record index, two position-like integers, and the two long values.
- `C == 0x48`: creates a `b0/c` helper with a similar argument set.
- If the post-construction boolean `I` is true, it also constructs a `b0/x` helper using the record index, subtype, position-like values and long values.

The client uses a local subtype definition array `b0/u.r0`; its `Z/x.c` byte participates in a positioning/layout adjustment. These explicit subtype branches prove that the family is heterogeneous. They do not prove the user-facing identity of any subtype.

### 41.4 Parser requirements and unresolved semantics

- Preserve both signed-byte record counts and the exact per-record field order.
- Preserve the booleans and bytes that are consumed but not retained; they still occupy wire positions.
- Preserve the record index passed to the constructor; it affects derived state and subtype helper construction.
- Preserve subtype dispatch for `0x46`, `0x47`, and `0x48`, plus the conditional `b0/x` helper.
- Do not collapse the `Z/X` and `b0/u` families into one generic object format.
- The record names are client class names only. Their exact game-world roles and the meanings of the numeric fields remain open.

### 41.5 Source files inspected

- `smali/a0/a.smali`: scene metadata parser `g(Y/a)`.
- `smali/Z/X.smali`: four-short/two-boolean/UTF record constructor and map/mode-dependent behavior.
- `smali/b0/u.smali`: heterogeneous scene record fields and subtype helper dispatch.


## 42. Background instances, asset lookup, and independent scene-object lifecycle

**Evidence scope:** REA #37 decoded Smali: `a0/a.g(Y/a)`, `h0/a.smali`, `a0/b.F(short)`, `b0/l` scene loops, and `b0/u`. This section distinguishes background instances from the heterogeneous `b0/u` scene records.

### 42.1 Background-instance wire record

The scene parser reads a signed-byte count for background instances. For each instance it reads three signed shorts:

1. Definition/index key.
2. Horizontal tile coordinate.
3. Vertical tile coordinate.

It resolves the first short through `b0/J.a(short)`. If a matching local definition exists, it creates a fresh `h0/a` instance and copies definition properties including its resource ID (`c`), dimensions/other integer metadata (`f/g`), and type byte (`h`). The two position shorts are multiplied by 24 and stored as pixel coordinates `d/e`.

Therefore these records are placed instances referencing local definitions; they are not raw image bytes or arbitrary world coordinates. Preserve signed shorts and the ×24 conversion.

### 42.2 Background image/resource resolution

The `h0/a` renderer uses the definition's resource ID as the key for a shared image cache.

- In texture mode 1, it looks up the image path `/mapBackGround/{resourceId}.png`.
- In the alternate resource mode, it looks for a local byte asset named `{mode}bgItem{resourceId}`, then decodes/caches the image.
- Cache keys include the resource ID and, for blend variants, a blend suffix/type.
- The renderer has special handling for type values 2 and 4 and may skip the ordinary blend/image path for those types. Their semantic names remain unknown.

If a required local background image is unavailable in the applicable path, the client can construct an outbound outer message **-32** (`0xe0`) with one signed short containing the resource ID through `La0/b.F(short)`. That helper chooses a connection wrapper based on the resource-channel state and sends the message. The matching resource response/data path has not yet been positively paired to this request; do not infer its response opcode or payload.

### 42.3 Separate update and draw passes for `b0/u`

The world scene manager owns `b0/l.G1`, a vector of `b0/u`-family objects.

- The scene update loop iterates G1 and invokes `b0/u.D()` on every entry.
- The scene draw loop iterates G1 and invokes `b0/u.v(La0/b)` on every entry.
- `b0/u.v` has visibility/state gates before dispatching to subtype-specific draw logic. The subtype table `b0/u.r0` supplies rendering/layout configuration, and the helper classes created for subtypes 0x46/0x47/0x48 are part of the rendering path.
- Separate loops update/draw other collections, including active entities and background instances. Thus the scene manager does not treat all world elements as one homogeneous list.

This establishes that `b0/u` records have a per-frame update pass and a distinct rendering pass. It does not by itself identify their real-world game labels.

### 42.4 Implementation requirements and open points

- Keep background definitions separate from placed background instances.
- Keep resource ID separate from tile coordinates; convert only the two coordinates by 24.
- Keep the `h0/a` cache and blend/type cache keys distinct from the `b0/u` object registry.
- Preserve outer -32 request as a one-short request only. Its response channel/schema is unresolved.
- Do not label `h0/a` records as parallax layers or `b0/u` records as NPCs/doors without more evidence.
- Continue tracing the -32 resource path and the subtype helper classes before implementing dynamic background/object behavior.

### 42.5 Source files inspected

- `smali/a0/a.smali`: scene background-instance parser and image resolution.
- `smali/h0/a.smali`: background instance state, image cache, and draw path.
- `smali/a0/b.smali`: outer -32 resource-ID request constructor.
- `smali/b0/l.smali`: independent scene update/draw loops.
- `smali/b0/u.smali`: per-frame update and subtype draw dispatch.


## 43. Scene-object subtype families 0x46, 0x47 and 0x48

**Evidence scope:** REA #37 decoded Smali only. Main parser: `a0/a.g(Y/a)`; base class: `b0/u`; subtype helpers: `b0/d`, `b0/a`, `b0/c`.

The three subtype bytes are not merely labels. After parsing the shared `b0/u` record, the client creates a distinct helper object for the matching subtype:

| Wire subtype | Helper object | Helper constructor receives | Resource family observed |
|---|---|---|---|
| `0x46` | `b0/d` | record index, one integer/config value, two int64 values, two signed-short positions | `/effectdata/101/data`, `/effectdata/101/img.png`; class also contains a second path pair for effect 100 |
| `0x47` | `b0/a` | record index, two signed-short positions, two int64 values | `/effectdata/108/data`, `/effectdata/108/img.png` |
| `0x48` | `b0/c` | record index, two signed-short positions, two int64 values | `/effectdata/109/data`, `/effectdata/109/img.png` |

The parent `b0/u` stores the wire subtype in field `C`, its common position in `j/k`, and the two 64-bit values in `h/i`. For 0x46 the parser additionally passes the common integer field `G` into `b0/d`. Each subtype helper has its own arrays, update/draw overrides and effect-data/image loading paths. This establishes three different effect/scene-object implementations, not three proven gameplay labels.

The parser can also construct a `b0/x` helper when the record's conditional boolean is true. That helper is separate from the 0x46/47/48 subtype helpers; do not conflate it with one of those three.

**What remains unknown:** what each effect-data family depicts, whether any subtype corresponds to a named gameplay entity, and the semantic units/meaning of the int64 values. The client source shows resource IDs and rendering machinery, not server-side definitions. No NPC/door/portal/monster label is assigned.

## 44. Position/state updates for active scene objects

**Evidence scope:** REA #37 decoded Smali only. Relevant code: `M/a.V(Y/a)`, helper `M/a.M(Y/a,int)`, and `b0/u`/subclass methods.

The main gameplay dispatcher contains a path that calls `M/a.M` with a selector value. That helper begins by reading a signed byte and using it as an index into `b0/l.G1`, then casts the selected entry to `b0/u`. Therefore these updates address scene-object instances by their position in the active G1 vector, not by the world-entity int32 ID used by the -5/-4/-3 entity family.

Confirmed helper behavior by selector:

- Selector 10 reads two signed shorts. For a `b0/x` instance it compares the new point with the helper's current `j/k` and `v0/w0` positions; depending on distance and sentinel `-1`, it updates the main position or the alternate target position and sets movement/state field `n` (values 2 or 5).
- Selectors 11 through 20 read a signed-byte count, then repeated int32 entity IDs and int64 values. IDs are resolved to the local player or another registered entity; the parser then reads one trailing signed byte and calls `b0/x.I(entityArray,longArray,selector-10,trailingByte)`. This is a relationship/participant-style update for the 0x-boss/helper subclass, but the exact meaning of the longs and trailing byte is not proven.
- Selector 21 reads two signed shorts into `b0/x.v0/w0` and sets parent state `n=4`.
- Selector 23 clears parent state `n=0`.

The broader dispatcher also updates per-object flags and calls `b0/u.x()`, `w()`, or `y()` on indexed G1 objects for specific subtypes. These methods are state transitions/cleanup hooks; their semantic names are unavailable.

**Implementation consequence:** preserve signed-byte vector index, signed-byte count, int32 entity IDs, int64 values, and the selector-specific conditional payload exactly. Do not replace the G1 index with an entity ID. Bounds and exception handling matter because the original helper indexes the vector directly inside a guarded parser.

## 45. Missing scene/background resources and download path

**Evidence scope:** REA #37 decoded Smali only.

The background-instance renderer `h0/a` first tries local image/resource resolution. The paths already confirmed in section 42 are:
- texture mode: `/mapBackGround/{resourceId}.png`
- alternate mode: local byte asset `{mode}bgItem{resourceId}`

When the required background image is absent, the caller can invoke `La0/b.F(short)`. That method constructs an outbound message with outer ID **-32** (`0xe0`) and writes exactly one signed short: the resource ID. It then selects a connection wrapper according to the resource-channel state and sends the message.

A separate inbound data-loading path in the client reads length-prefixed byte arrays and persists named resource blobs such as `NR_dart`, `NR_arrow`, `NR_effect`, `NR_image`, `NR_part`, and `NR_skill`. Those stores establish that the client can receive and persist resource bundles, but the inspected code has not yet positively paired a particular inbound opcode/record with the one-short outer -32 request. In particular, do not claim that the named `NR_*` bundle is the direct response to -32.

**Current conclusion:** request format is known (outer -32 + signed short resource ID); response packet, chunking/length framing for this specific request, cache filename mapping, and retry/error behavior remain unresolved. Keep request and bulk-resource ingestion as separate protocol families until a call/dispatcher pair proves their relationship.

## 46. Lifecycle and registry behavior of G1 scene objects

**Evidence scope:** REA #37 decoded Smali only.

The `b0/l.G1` vector is a dedicated active registry for `b0/u` instances. The map-scene parser constructs the subtype object and adds the most specific helper to G1 (the subtype helper replaces the generic base instance when present). A conditional `b0/x` instance may also be added by a separate path.

The scene manager runs two independent passes:
1. update: iterate G1 and call virtual `b0/u.D()`; subclass overrides provide subtype-specific behavior;
2. render: iterate G1 and call virtual `b0/u.v(La0/b)`; the base method checks visibility/state and then dispatches to subtype-specific draw logic.

The base object also exposes explicit state/mutation methods (`A(short)`, `x()`, `w()`, `y()`, `z(entity)`) and query predicates. The dispatcher calls some of these methods in response to indexed update records. The registry is separate from:
- `b0/l.D1`: active `b0/e` world entities;
- background-instance objects `h0/a`;
- `b0/l.E1` and other independent scene collections.

This distinction is important for a server emulator: a background placement, a regular world entity, and a `b0/u` scene-effect/helper record are not interchangeable records. The client keeps separate collections and update/render paths.

**Open:** exact insertion/removal opcodes for every subtype, whether the registry index is stable across all server updates, and exact subtype-specific visual semantics. No assumption of permanence or stable index across a scene reset should be made.

## 43–46 source files inspected

- `smali/a0/a.smali`: scene-record construction and subtype dispatch.
- `smali/b0/u.smali`: common scene-object state, update and render dispatch.
- `smali/b0/d.smali`, `smali/b0/a.smali`, `smali/b0/c.smali`: subtype-specific resource families and rendering.
- `smali/b0/x.smali`: specialized helper movement/participant updates.
- `smali/M/a.smali`: gameplay packet dispatch and indexed scene-object update parser.
- `smali/a0/b.smali`: outbound outer -32 resource request.
- `smali/b0/l.smali`: G1 registry update/render loops.
- `smali/h0/a.smali`: background resource lookup and draw path.


## 47. Generic resource-file transfer: inbound outer -74 (0xB6), subtype 2

**Evidence scope:** REA #37 decoded Smali only. Main receive dispatcher: `a0/a.n(LY/a)`, sparse-switch entry `-0x4a -> :sswitch_e`.

A separate inbound resource-transfer path is now identified. Outer message **-74** (`0xB6`) reaches `:sswitch_e`. Its payload begins with a signed-byte subtype.

For subtype **2**, the client reads:
1. modified UTF resource path/name;
2. signed int32 byte length;
3. exactly that many bytes via `readFully`.

It splits the supplied path on `/`, takes the final path component, and constructs the local private filename as `x{clientType}{basename}` (the prefix is literal `x` followed by `La0/b.h`, the current client-type value). It compares the complete incoming byte array against the existing private file; if identical, it skips rewriting. If missing/different, it writes the full byte array through `LM/a.Y(name,bytes)`.

After processing, it increments `b0/E.F` and computes percentage `b0/E.D = F*100/E`. The branch also applies a pacing delay for selected transfer modes; identical cached resources bypass that delay. Thus this is a file-oriented transfer with explicit path, length and raw content, not a short-ID-only payload.

**Relationship to outer -32 request:** the previously identified outbound `La0/b.F(short)` sends outer -32 (`0xE0`) with one signed short resource ID. The generic inbound -74/subtype-2 transfer is a plausible resource-delivery mechanism, but static client code alone does not prove that every -32 request is answered by -74/subtype-2, nor that the resource path basename is derived directly from that short. Keep the two message definitions separate until call-flow or authorized traffic confirms pairing.

**Important opcode collision/context:** outer IDs are interpreted by the receiving connection's dispatcher and context. The main gameplay handler also has its own -32-related branch that reads a signed long for player/session state. Do not treat that gameplay payload as the response schema for the background request. The client maintains multiple `g0/b` connection instances and resource-channel state; the same numeric opcode in distinct logical paths must not be conflated.

## 48. G1 registry reset boundary

**Evidence scope:** REA #37 decoded Smali only. Method: `b0/l.A0()`.

The scene/world reset method `b0/l.A0()` explicitly calls `removeAllElements()` on `b0/l.G1`. It also clears several separate scene collections, including `D1`, `E1`, `F1`, `H1`, and transient collections under `m/d` and `Z/V`.

This confirms that G1 indices are **scene-lifetime indices**, not durable object IDs. After a reset, the vector is emptied and subsequently repopulated by scene parsing/creation. Any update that carries a G1 index is meaningful only against the current scene's insertion order/state. A server emulator must not persist G1 indices across map/world resets or assume that a previous index continues to identify the same object.

The reset method clears G1 as a whole; this is stronger evidence than merely observing that update handlers index the vector. It does not establish a universal individual-removal opcode for each subtype.

## 47–48 source files inspected

- `smali/a0/a.smali`: outer -74 resource transfer branch and filename construction.
- `smali/b0/l.smali`: `A0()` scene reset and collection clearing.
- `smali/a0/b.smali`: outbound outer -32 one-short resource request.
- `smali/g0/b.smali`, `smali/G/i.smali`, `smali/G/m.smali`: connection framing, encrypted/encoded channel mode, inbound queue/dispatch.


## 49. NR_effect binary definition table and consumers

**Evidence scope:** REA #37 decoded Smali only. Parser: `b0/l.x0()`; record model: `Z/e`; consumers include `m/g`, `m/o`, `Z/z`.

The resource blob `NR_effect` is parsed as a structured table, not a flat image or opaque byte array.

Wire schema:
1. signed short effect-group count.
2. For each group:
   - one signed short consumed but not retained by this parser;
   - signed byte element count;
   - for each element: signed short stored as `Z/e.c`, signed byte stored as `Z/e.a`, signed byte stored as `Z/e.b`.

The parser stores the groups in `b0/l.y1` as `La0/b` wrappers, each holding an array of `Z/e` entries. The discarded short is still part of the wire format and must be consumed.

Consumer evidence: `m/g.c` and `m/o` factory methods select a group from `y1` using the supplied effect index minus one, then create transient effect/animation instances in separate collections owned by `m/d`. The runtime effect instances use the selected group's `Z/e` entries during update/draw. Other call sites in `Z/z` and entity rendering also consult `y1`. This ties the table to client-side effect/animation composition, rather than only to the 0x46/47/48 scene subtype resources.

Field semantics of each short/byte are not fully named by the source. Treat them as effect-part/resource reference and two per-entry parameters only as structural placeholders, not as confirmed semantic labels.

## 50. NR_dart projectile-definition table

**Evidence scope:** REA #37 decoded Smali only. Parser: `b0/l.w0()`; record model: `Z/d`; runtime consumer includes `m/n`.

The `NR_dart` blob is parsed as a count-prefixed array of projectile/dart definitions:
1. signed short definition count.
2. For each definition:
   - signed short consumed but not retained;
   - signed short -> `Z/d.h`;
   - signed short -> `Z/d.i`, multiplied by 256 before storage;
   - signed short -> `Z/d.g`;
   - five count-prefixed short collections, stored respectively in `Z/d.c`, `d`, `e`, `f`, and two nested short arrays `a` and `b`.

For the two nested arrays, each outer entry begins with a signed-short inner length followed by that many signed shorts. All counts and entries are read as signed shorts. No string or raw image bytes are embedded in this table.

The parser stores the definitions in `b0/l.w1`. A runtime consumer in `m/n` indexes this table when processing projectile/dart visual data. The class name and dedicated table support describing these as dart/projectile definitions; exact units and meanings of each short array remain unresolved. Preserve the ×256 scaling on field `i` and all six array sections exactly.

## 49–50 source files inspected

- `smali/b0/l.smali`: `x0()` parses NR_effect; `w0()` parses NR_dart.
- `smali/Z/e.smali`: three-field effect entry.
- `smali/Z/d.smali`: dart definition fields and arrays.
- `smali/m/g.smali`, `smali/m/o.smali`, `smali/m/n.smali`: runtime consumers of effect/dart definitions.
- `smali/Z/z.smali`, `smali/b0/e.smali`: additional effect-table consumers.


## 51. NR_skill: skill-definition table and nested action records

**Evidence scope:** REA #37 decoded Smali only. Parser: `b0/l.z0()`; model classes: `Z/M` and `Z/L`; consumers include the central inbound parser `a0/a` and entity/action code in `b0/e`.

The private resource blob `NR_skill` is parsed as a count-prefixed definition table:

1. signed short definition count.
2. Allocate `b0/l.u1` with length equal to the current `Z/O.a` dictionary size (not necessarily equal to the wire count).
3. For each wire definition:
   - signed short definition/index key;
   - special key `0x0457` is remapped to `wireCount - 1`;
   - signed short stored in `Z/M.b`; if the value is <=0, client substitutes 80;
   - one signed byte is consumed and discarded by this parser;
   - signed-byte count for the first `Z/L[]` collection, stored in `Z/M.c`;
   - each first-collection entry reads one signed byte into `Z/L.a`, followed by 12 signed shorts into `Z/L.b` through `Z/L.m`;
   - signed-byte count for a second `Z/L[]` collection, stored in `Z/M.d`;
   - each second-collection entry has the same structure: one signed byte plus 12 signed shorts.

The parser indexes `u1` by the remapped definition key and also stores that key in `Z/M.a`. Counts are signed bytes and all numeric entry fields are read with `readShort()` (signed 16-bit). The parser does not read strings or inline image bytes in this table.

**Consumer evidence:** the array is not dead data. The gameplay receive parser reads indexes and resolves them through `b0/l.u1`; entity/action code passes selected `Z/M` definitions into entity methods such as `G0` and `v0`. The client also has special handling for definitions in ID ranges 0x80–0x86 and 0x6B–0x71 in one action/effect path. This supports identifying the table as skill/action definitions, but does not yet name every field or prove the game meaning of each ID range.

**Implementation consequence:** preserve the dictionary-sized allocation, special 0x0457 remap, default value 80, discarded byte, two independent nested arrays, and the exact per-entry byte + 12-short layout. Do not flatten the two arrays or replace signed counts/values with unsigned parsing.

## 52. NR_part: indexed character-part definition groups

**Evidence scope:** REA #37 decoded Smali only. Parser: `b0/l.R()`; model: `Z/D`; consumers include `b0/e`, `b0/y`, `b0/j`, `Z/z`, `Z/j`, and `Z/V`.

The `NR_part` resource begins with a signed-short group count. For each group:

1. Read a signed byte element count.
2. Construct a wrapper `La0/b` whose payload is an array of exactly that many `Z/D` records.
3. Each `Z/D` record contains:
   - signed short `Z/D.a`;
   - signed byte `Z/D.b`;
   - signed byte `Z/D.c`.

The group array is stored in `b0/l.x1`. The parser consumes no per-record strings or variable-length subarrays. The signed-byte group length controls allocation directly.

Multiple rendering and entity/UI call sites index `x1` and consume the wrapped `Z/D` records. This is consistent with the previously documented use of `x1` as a local appearance-part lookup table (including the `e2/f2/g2` appearance selectors and the server-list preview path). The source establishes the lookup structure and its consumers, but the semantic names/units of the three record fields remain unresolved.

**Implementation consequence:** retain the two-level indexing (group -> part record), signed group and entry fields, and wrapper semantics. A parser must not assume that the first short is a global resource ID or that the two bytes are booleans without tracing each consumer.

## 53. NR_image: image metadata table and rendering consumers

**Evidence scope:** REA #37 decoded Smali only. Parser is the second half of `b0/l.R()`; destination table is `h0/h.a`; consumers include `h0/h`, `Z/u`, `b0/e`, and `MainActivity`.

The `NR_image` blob begins with a signed short record count. The parser allocates `h0/h.a` as a two-dimensional integer array with shape `[recordCount][5]`. Each record reads exactly five fields:

1. unsigned byte -> column 0;
2. signed short -> column 1;
3. signed short -> column 2;
4. signed short -> column 3;
5. signed short -> column 4.

This table is consumed by image-loading/drawing code in `h0/h` and by callers including `Z/u`. The rendering path checks the first four numeric values against a 0x100 threshold in one branch and uses the fifth value to select a further image/resource slot; the full meaning of the columns is not yet resolved. Do not label the columns as width/height/offset/frame without further proof.

**Implementation consequence:** column 0 is explicitly unsigned (0–255), while the remaining four columns are signed shorts. Preserve the fixed five-column layout and record order. This metadata table is separate from the raw file-transfer path in outer -74/subtype 2: it describes image records, while -74/subtype 2 stores complete named resource files.

## 51–53 source files inspected

- `smali/b0/l.smali`: `z0()` parses NR_skill; `R()` parses NR_part and NR_image; `v0()` parses NR_arrow; `y0()` gates resource-table reload.
- `smali/Z/M.smali`, `smali/Z/L.smali`: skill definition and nested entry models.
- `smali/Z/D.smali`: appearance-part record model.
- `smali/h0/h.smali`, `smali/Z/u.smali`: NR_image metadata consumers.
- `smali/b0/e.smali`, `smali/a0/a.smali`: skill/part consumers and action paths.



## 54. Outer -74 (0xB6): resource-transfer control subtypes 0, 1, 2 and 3

**Evidence scope:** REA #37 decoded Smali only. Main handler: `a0/a.n(Y/a)`, sparse-switch entry `-0x4a -> :sswitch_e`. The branch is skipped entirely when the global resource-transfer guard `b0/E.w` is true.

The subtype byte controls four distinct operations. They must not be collapsed into one generic file-transfer record.

### Subtype 0 — compare a remote resource/version value with local saved state

- Reads one signed int32.
- Reads a locally saved string/value using the handler's resource key, parses it as an integer when present, and compares it with the received int32.
- If the local value equals the received value, the client clears the cached image/resource object `b0/G.k`, marks resource/UI state flags, and refreshes the applicable resource/loading screen. Depending on the active screen, it calls either `b0/E.f()` or `h0/d.j()`.
- If no local value exists or the values differ, it invokes `b0/E.r()` instead.
- No explicit file bytes are carried by subtype 0.

The client code establishes a version/value comparison and divergent refresh path. The exact server-side meaning of the int32 and the resource key's domain are not named by this branch alone.

### Subtype 1 — short-valued resource-channel update

- Reads one signed short into `b0/E.E`.
- Calls `La0/b.D().O((byte)2)`.

This is a distinct short payload followed by a resource-channel mode/update call. The semantic name of the short is not established; do not call it a port, version, or resource count without more evidence.

### Subtype 2 — named file transfer

This is the file-oriented transfer described in section 47:
- modified UTF path;
- signed int32 byte length;
- exactly that many bytes via `readFully`;
- local destination `x{clientType}{basename}`;
- compare existing file bytes and skip rewriting if identical;
- increment transfer progress counters.

The subtype-2 path also enables the resource-transfer flag and calls the resource/loading preparation routine before reading the file.

### Subtype 3 — persist a resource-related value and reset/reload client state

- Clears the resource-transfer flag.
- Reads one signed int32.
- Converts it to a decimal string and persists it under the same resource key used by this handler.
- Calls `La0/b.D().O((byte)3)` and the resource/loading preparation routine.
- Clears the cached image/resource object `b0/G.k`, calls `h0/h.c()`, requests garbage collection, sets resource/UI state flags, invokes `b0/l.X()`, resets `b0/l.V0`, and calls `La0/b.D().G0()`.
- If the active screen is not the special `h0/d` screen, it refreshes `b0/E.f()`.

This is a control/reset path, not a byte-array file payload. The exact interpretation of the saved int32 remains unknown.

### Protocol boundary and implementation notes

- The subtype byte is signed in the Java reader; compare its exact values 0–3.
- Payload schemas differ: subtype 0 = int32; subtype 1 = int16; subtype 2 = UTF + int32 + raw bytes; subtype 3 = int32.
- The parser's state changes include global UI/resource flags and connection-wrapper mode changes. Preserve ordering, not just field values.
- The same numeric outer message ID can be routed by different connection contexts elsewhere in the client. This section describes the `a0/a` resource dispatcher only; do not merge it with gameplay dispatcher branches that reuse an opcode number.

## 54 source files inspected

- `smali/a0/a.smali`: complete `:sswitch_e` branch for outer -74 and its four subtype paths.
- `smali/b0/E.smali`: resource transfer counters, flags and loading-state routines.
- `smali/b0/l.smali`: resource-table reload path `X()` and resource parsing methods.
- `smali/La0/b.smali`: resource-channel mode calls `O()` and `G0()`.



## 55. Outer -28 (0xE4), subcommand 4: resource-version negotiation and cache reload gates

**Evidence scope:** REA #37 decoded Smali only. Handler: `a0/a.j(Y/a)`, branch selected when the first signed byte equals `4`; reload gate: `b0/l.y0()`.

This packet branch reads four consecutive signed bytes into the current remote-version fields:

1. byte -> `b0/l.d2`
2. byte -> `b0/l.e2`
3. byte -> `b0/l.f2`
4. byte -> `b0/l.g2)

A further signed byte is consumed immediately afterward but is not assigned to one of these four fields in the inspected code. Do not silently drop it from the packet schema.

The four remote values are compared independently against four local expected/version fields:
- `d2` against `Z1`
- `e2` against `a2`
- `f2` against `b2`
- `g2` against `c2`

For each mismatch, the handler sets the global resource-reload flag `b0/l.V0` and calls a distinct resource-channel operation on `La0/b.D()`:
- first mismatch -> `G0()`
- second mismatch -> `I0()`
- third mismatch -> `J0()`
- fourth mismatch -> `H0()`

If the corresponding versions match, the handler attempts to load the relevant local resource data instead of requesting a refresh. The inspected branch explicitly loads and parses local `NRmap`, `NRskill`, and the `NRitem0`, `NRitem1`, `NRitem100`, and `NRitem101` files along its cache-valid paths. Failures invalidate the corresponding local expected/version byte (set to -1) and invoke the relevant resource-channel operation again.

After the per-family checks, `b0/l.y0()` provides a second gate: it compares all four current remote bytes with the local expected bytes, and only if all four match does it parse the cached tables in order:
1. `NR_dart` -> `w0()`
2. `NR_effect` -> `x0()`
3. `NR_arrow` -> `v0()`
4. `NR_skill` -> `z0()`
5. then calls `La0/b.D().o()`.

**Important distinction:** the four version bytes are not the resource blobs themselves. They control whether local files are considered current and whether the client should invoke resource-channel operations. The later table parsers consume the cached blobs. The exact mapping of each version byte to every individual `NR_*` file is not fully proven by this branch, so do not invent a one-to-one mapping for all six resource bundles.

**Implementation consequence:** preserve subcommand 4, the four-byte order, the extra consumed byte, independent mismatch handling, local-cache fallback, invalidation-on-parse-failure behavior, and the final all-four-equal reload gate. This is a staged resource synchronization process, not a single “download all resources” boolean.

## 56. NR_arrow: compact arrow/projectile visual-definition table

**Evidence scope:** REA #37 decoded Smali only. Parser: `b0/l.v0()`; runtime consumer: `b0/e.e1()`; helper: `Z/b`.

The `NR_arrow` blob is a count-prefixed table:
1. signed short record count;
2. for each record:
   - one signed short consumed but not retained;
   - three signed shorts stored in an integer array of length 3.

Each record is wrapped in `La0/b` and stored in `b0/l.v1`. The three retained values are read as signed shorts and assigned to array indexes 0, 1 and 2. There are no strings or nested arrays in this table.

The runtime path in `b0/e.e1()` indexes `v1` using a one-based value adjusted by subtracting one, then creates a `Z/b` helper associated with the entity and selected arrow-definition wrapper. The helper is initialized with entity position plus offsets from the selected skill/action entry (`Z/L.l` and `Z/L.m`). This confirms that the arrow table participates in an entity-associated projectile/arrow visual path; it is not merely an unused catalogue.

The meanings/units of the three retained shorts remain unresolved. Do not label them as image ID, speed, damage, or frame count without tracing the helper's complete draw/update implementation and the matching resource assets.

**Implementation consequence:** preserve the discarded short, three retained signed shorts, wrapper array, and one-based-to-zero-based index adjustment at the consumer.

## 55–56 source files inspected

- `smali/a0/a.smali`: outer -28/subcommand 4 version-byte handler and local cache gates.
- `smali/b0/l.smali`: `y0()` all-four-version reload gate; `v0()` NR_arrow parser; `w0()`, `x0()`, `z0()` adjacent table parsers.
- `smali/b0/e.smali`: `e1()` arrow/projectile visual-helper construction.
- `smali/Z/b.smali`: entity-associated arrow helper state and animation data.



## 57. Outer -28 (0xE4), subcommands 6 and 7: NRmap and NRskill resource payloads

**Evidence scope:** REA #37 decoded Smali only. Dispatcher: `a0/a.j(Y/a)`; parsers: `a0/a.b(DataInputStream)` and `a0/a.c(DataInputStream)`.

The -28 handler reads a signed-byte subcommand. Its packed-switch mapping confirms:
- subcommand **6** invokes `a0/a.b()`, validates/parses an `NRmap` payload, rewinds the stream, saves the complete payload bytes as `NRmap`, stores the leading version byte as `NRmapVersion`, marks the map-resource load flag, and calls `b0/l.y0()`;
- subcommand **7** invokes `a0/a.c()`, validates/parses an `NRskill` payload, rewinds the stream, saves the complete payload bytes as `NRskill`, stores the leading version byte as `NRskillVersion`, marks the skill-resource load flag, and calls `b0/l.y0()`.

Thus these are not generic gameplay updates. They are resource-table delivery branches inside the -28 dispatcher. Each parser is first run against the stream, then the stream is reset and the complete subcommand payload is persisted for later cache reload.

### Subcommand 6 / NRmap parser structure

The parser `a0/a.b()` reads:
1. signed byte version -> `b0/l.a2`;
2. signed short count, then that many modified UTF strings -> `b0/J.B`;
3. signed byte count of `Z/A` records -> `Z/z.s5`. Each record stores its ordinal index, a modified UTF string, three signed shorts, then a signed-byte count of nested string arrays; each nested array has a signed-byte count and that many modified UTF strings;
4. signed short count of `Z/x` records -> `b0/u.r0`. Each record reads a signed byte, modified UTF string, signed int64, and three signed bytes.

The first structure is a string table; the second is a set of named/parameterized records with nested string lists; the third is a separate long-valued record table. The code does not establish user-facing labels for all these structures, so retain the model names and field order rather than inventing semantic names.

### Subcommand 7 / NRskill parser structure (confirmed prefix and nested records)

The parser `a0/a.c()` reads:
1. signed byte version -> `b0/l.b2`;
2. signed-byte count of `LE/h` placeholders; each placeholder consumes one modified UTF string, but the inspected parser does not retain that string in the object;
3. signed-byte count of `LG/y` groups -> `b0/l.J1`. Each group stores its ordinal index, consumes one group UTF string, then reads a signed-byte count of nested `Z/N` records;
4. each `Z/N` record reads: signed byte `a`, modified UTF `b`, signed bytes `c,d,e`, signed short `f`, modified UTF `i`; then a modified UTF string is expanded by `h0/j.f(mode,string)` into `g:[String]` (mode is selected as 0x64 or 0x82 from client display configuration); finally a signed-byte count allocates nested `Z/K[]`;
5. each `Z/K` entry contains a signed short, signed byte, signed int64, signed short, signed int32, two signed shorts, one consumed signed byte, two further signed shorts, and a final modified UTF string. The parser links each `Z/K` back to its parent `Z/N`.

This is a nested structured catalogue with localization/text expansion and subordinate action records, not just the compact `Z/M/Z/L` table parsed by `b0/l.z0()`. Both layers are retained in the client and serve different call paths. The complete semantic interpretation of each field and the relationship between the compact and extended skill structures remain open.

**Implementation consequence:** distinguish the wire resource payload from the parsed runtime tables. Preserve the signed-byte counts, modified UTF fields (including consumed-but-not-retained strings), signed numeric widths, nested arrays, parent links, and display-mode-dependent string expansion. Do not equate the two separate skill-related resources: `NRskill` (no underscore), handled by `a0/a.c()`, and `NR_skill` (with underscore), parsed by `b0/l.z0()`, are distinct local resource keys with different binary layouts. Verify their exact call ordering and cache use before implementing any combined model.

## 57 source files inspected

- `smali/a0/a.smali`: -28 subcommand 6/7 dispatch, validation, stream rewind, full-payload persistence, and `a0/a.b()` / `a0/a.c()` parsers.
- `smali/b0/l.smali`: version gate and later runtime table reload.
- `smali/Z/A.smali`, `smali/Z/x.smali`, `smali/Z/N.smali`, `smali/Z/K.smali`, `smali/LE/h.smali`, `smali/LG/y.smali`: nested model structures.



## 58. Outer -28 (0xE4), subcommand 8: item/resource-definition modes

**Evidence scope:** REA #37 decoded Smali only. Dispatcher: `a0/a.j(Y/a)`; shared parser: `a0/a.h(DataInputStream, boolean)`. The dispatcher invokes this parser with the persistence flag set to true.

The parser begins with:
1. signed byte -> current item/resource version `b0/l.c2`;
2. signed byte -> mode selector.

The mode selects a distinct data layout and local cache key:

### Mode 0 — first item/metadata collection

- signed short count -> allocate `b0/l.k` as `Z/p[]`;
- each entry reads modified UTF name, then one signed byte consumed without storing it;
- after that collection, reads another signed short count and then one unsigned byte per entry into each `Z/p.c`;
- with persistence enabled, rewinds the stream and stores the complete payload as `NRitem0`.

### Mode 1 — indexed item/object definition dictionary

- clears `Z/r.a`;
- reads signed short definition count;
- for each definition, assigns its index as a signed short and reads two signed bytes, two modified UTF strings, one discarded signed byte, one signed int32, two signed shorts, and one boolean;
- strings are passed through `b0/C.c` before being stored in `Z/q.d` and `Z/q.e`;
- definitions are inserted into `Z/r.a` keyed by their short index;
- with persistence enabled, stores the complete payload as `NRitem1` and stores the current version byte separately as `NRitemVersion`.

This is the same `Z/q` dictionary previously traced as the definition table referenced by `Z/l` records in the state-18 selectable list. That cross-reference is direct client-side evidence that the mode-1 dictionary is used to resolve those records.

### Mode 2 — no additional parser body in this method

The mode-2 branch jumps to the common exit without reading another structure in this parser. Do not infer that the server sends an empty packet overall; the branch has already consumed the version and mode bytes.

### Mode 100 — integer-array metadata

- reads signed short row count;
- for each row, reads signed-byte element count followed by that many signed shorts;
- stores the resulting `int[][]` in `b0/e.f5`;
- with persistence enabled, saves the complete payload as `NRitem100`.

### Mode 101 — short lookup table

- reads signed short count;
- reads that many signed shorts into `b0/e.j5`;
- with persistence enabled, saves the complete payload as `NRitem101`.

The parser has guarded exception handling and resets the stream before persisting each full payload. The current version byte is retained in `b0/l.c2`; the mode-1 path also persists it as `NRitemVersion`.

**Implementation consequence:** preserve the version+mode prefix, mode-specific payload schemas, string decoding for mode 1, the discarded byte in modes 0/1, the unsigned-byte read in mode 0's second collection, and the complete original bytes when caching. These are multiple item/resource tables, not one uniform record array.

## 58 source files inspected

- `smali/a0/a.smali`: outer -28 subcommand 8 dispatch and all mode branches in `h(DataInputStream,boolean)`.
- `smali/Z/q.smali`, `smali/Z/r.smali`, `smali/Z/p.smali`: definition and metadata model classes.
- `smali/b0/l.smali`, `smali/b0/e.smali`: version fields, `NRitem*` consumers and storage.



## 59. Outer -45 (0xD3): entity skill/action-state update family

**Evidence scope:** REA #37 decoded Smali only. Main receive parser: `a0/a.n(Y/a)`, packed-switch table `-0x2f..-0x29`; the entry at offset 2 maps to outer ID -45 and handler `:pswitch_15`. Entity-side methods: `b0/e.G0(LZ/M;I)`, `b0/e.v0(LZ/M;I)`, `b0/e.h(...)`, `b0/e.i(...)`, and `b0/e.L0()`.

### Common prefix

Every handled branch begins by reading:
1. signed byte subtype `s`;
2. signed int32 entity ID `entityId`;
3. signed short `value` (used as a skill-definition index or state/animation value depending on subtype).

The handler resolves the target as the local singleton when `entityId == b0/e.a0().y`; otherwise it looks it up in the active world-entity registry using `b0/l.D(entityId)`. Some subtype branches update only the local entity, while others also update remote entities.

### Subtype 20 — extended entity action/animation parameters

After the common prefix, reads:
- signed byte;
- signed byte;
- signed short;
- signed byte converted to boolean (zero=false, nonzero=true);
- signed byte;
- one additional signed byte inside a guarded read (the read is attempted but its value is not passed to the target method).

It then calls the target entity's `h(short, boolean, byte, byte, byte, short)` method with the common short and the decoded fields. This is an entity-level action/state update. The method name and argument types alone do not prove a named combat action or damage event.

### Subtype 21 — structured action/effect descriptor

After the common prefix:
1. creates a `Z/F` record;
2. reads two signed shorts into `Z/F.b` and `Z/F.c`;
3. reads two more signed shorts as additional parameters;
4. attempts to read one signed byte under a guarded read;
5. reads signed-byte entry count;
6. for each entry, reads a signed-byte type into `Z/F.a`; if type is zero, reads a signed byte into `Z/F.l`, otherwise reads a signed int32 into `Z/F.l`;
7. attempts to read one trailing signed byte (fallback -1 on failure).

Calls entity method `i(1, commonShort, firstZ/F, extraShort1, extraShort2, guardedByte, Z/F[], trailingByte)`. The entry array is optional when count is not positive or parsing fails. This is a structured entity action/effect descriptor; the meaning of the individual numeric fields remains unresolved.

### Subtype 0 — skill-definition activation plus scene-object/entity side updates

The common short indexes `b0/l.u1` (the `NR_skill` runtime table). For a non-local entity, the handler checks map-cell flag mask `0x02` at that entity's position:
- if the mask is present, calls `G0(skillDefinition, 0)`;
- otherwise calls `G0(skillDefinition, 1)` and sets entity field `O1=20`.

For the local entity, the code does not invoke that same remote-entity branch at this point.

It then reads a signed-byte count of pairs. Each pair is:
- signed byte index into `b0/l.G1`;
- signed byte value.

For skill indices in the inclusive range 0x2A–0x30, each selected G1 object is marked active, its state/value field is updated, and its timestamp is refreshed.

Next it reads another signed-byte count of pairs:
- signed int32 entity ID;
- signed byte value.

For skill indices 0x2A–0x30, the local or resolved remote entity may have action flags/timestamps updated, subject to existing state guards (`H2` and `I2`). The local path also updates world-scene/player flags and state fields. Do not assign a semantic name such as “boss link”, “party member”, or “damage target” to these records; they are entity references and state bytes in this handler.

### Subtypes 1–8 — additional state transitions

The common short is used differently by each subtype:

- **1:** for a non-local target, sets entity boolean `Y0=true`.
- **2:** clears `Y0`; for the local target it also invokes a UI/effect refresh path.
- **3:** for the local target, reads a signed short, subtracts 1000, stores the result in `Z0`, and refreshes the timestamp. This is a transformed state value; do not call it health, mana, or cooldown without corroboration.
- **4:** for the local target, applies the state/visibility rules based on entity type, map mode and the common short, then stores that short in `D0`; reads another signed short into `Z0` and refreshes the timestamp. The branch also sets `G2` for common-short values in the inclusive range 0x46–0x4C.
- **5:** calls `L0()` on the local or resolved remote entity.
- **6:** resolves the common short through `b0/l.u1` and calls `v0(skillDefinition,0)` on the target entity. For a remote target, it also refreshes a related UI/effect helper.
- **7:** for the local target, reads a signed short into `Z0` and refreshes the timestamp. For a remote target, enables a state flag, reads a short into `Z0`, refreshes timestamp and invokes the related UI/effect helper.
- **8:** for a remote target, enables a state flag and reads a signed short into `Z0`; the local-target branch returns without that remote update.

These subtype descriptions are limited to the exact client field mutations and calls. Their user-facing labels and server-side meanings remain open.

### Relationship to NR_skill and combat research

This packet provides direct evidence that the compact `NR_skill` table parsed by `b0/l.z0()` is used during live entity updates: subtype 0 and subtype 6 index `b0/l.u1` and pass the selected `Z/M` definition into entity methods. This strengthens the table's classification as skill/action definitions.

It does **not** yet establish:
- a complete client-originated attack request schema;
- damage formula or authoritative damage result;
- health/stat field mapping;
- a boss-specific protocol;
- whether every subtype represents a combat event rather than a broader entity action/state change.

**Implementation consequence:** dispatch on the signed subtype after reading the common entity ID and signed short. Preserve the target-entity resolution, the conditional subtype payloads, signed counts, G1 vector indexes, entity IDs, the 0x2A–0x30 range checks, and state guards. Do not parse the packet as one fixed record.

## 59 source files inspected

- `smali/a0/a.smali`: outer -45 dispatch mapping and full `:pswitch_15` parser.
- `smali/b0/e.smali`: target methods `G0()`, `v0()`, `h()`, `i()`, `L0()` and entity state fields.
- `smali/b0/l.smali`: `u1` skill table and `G1` scene-object registry.
- `smali/b0/J.smali`: map-cell flag lookup used by subtype 0.
- `smali/Z/F.smali`: structured action/effect entry model.



## 60. Outbound outer -45: client sends a one-byte action selector

**Evidence scope:** REA #37 decoded Smali only. Serializer: `a0/b.C0(byte)`; call sites include `b0/e.G0(LZ/M;I)` and other entity-state methods.

The outbound constructor for outer **-45 (0xD3)** is unusually small and differs from the inbound parser schema documented in section 59:

1. constructs `LY/a` with outer ID -45;
2. writes exactly one signed byte supplied by the caller;
3. sends it through the active `g0/b` connection;
4. closes the message wrapper.

This serializer does **not** write an entity ID, skill index, coordinates, or any other payload field. Do not reuse the inbound server-to-client schema as the client-to-server schema.

### Confirmed caller context

The entity method `b0/e.G0(skillDefinition, mode)` examines the selected skill/action definition's `Z/K -> Z/N.a` type byte and emits one-byte selectors in several branches. Confirmed examples include:
- definition type 10 or 11 -> selector 4;
- type 6 -> selector 0;
- type 8 -> selector 0 or 3 depending on the entity's current `Y0` state;
- type 13 -> selector 6;
- type 14 -> selector 8;
- type 15 -> selector 1;
- type 12 -> selector 5;
- type 19 -> selector 9.

The same method also changes local entity/UI/effect state around these sends. Therefore the one-byte outbound message is part of an entity skill/action interaction flow, but the client code does not establish that the selector alone identifies the skill or target. That context may be implicit in current server/client state or in other messages; do not invent missing fields.

### Directionality and server-emulator consequence

- Client -> server outer -45: one signed byte only (`a0/b.C0`).
- Server -> client outer -45: common signed subtype + int32 entity ID + signed short, followed by subtype-specific data (`a0/a.n`, section 59).

The same outer ID is therefore directionally asymmetric. An emulator must maintain separate serializers/parsers for the two directions and must not require the client to send the three-field inbound prefix. The exact server interpretation of each outbound selector and its correlation with a later inbound subtype remain open pending further call-flow or authorized traffic evidence.

## 60 source files inspected

- `smali/a0/b.smali`: outbound outer -45 serializer `C0(byte)`.
- `smali/b0/e.smali`: skill/action caller `G0(LZ/M;I)` and its type-dependent selector sends.
- `smali/Z/K.smali`, `smali/Z/N.smali`: skill/action definition structure and type byte.



## 61. Consumers of outer -45 subtypes 20 and 21: timed action state and effect dispatch

**Evidence scope:** REA #37 decoded Smali only. Consumer methods: `b0/e.h(S,Z,B,B,B,S)` and `b0/e.i(I,S,Z/F,S,S,B,Z/F[],B)`; downstream effect routines in `b0/l.m(...)` and `b0/l.l(...)`.

### Subtype 20 consumer: persistent timed entity-action state

The method `b0/e.h(...)` does more than store the inbound fields:

- sets an active-action boolean `q4`;
- sets an expiry timestamp `s4` to the global game-time value plus 10,000 ms;
- stores the inbound signed short in `u4`;
- stores the inbound boolean in `r4`;
- stores one inbound byte in `t4`;
- stores the inbound signed short parameter in integer field `x`;
- resets two action counters `y4` and `z4` to zero;
- refreshes local action timestamps/state.

When the entity is in the applicable player-controlled/action mode (`f0`), the method also updates an internal long-valued resource/cost counter `K` based on the selected `Z/K -> Z/N.d` mode and `Z/K.i`. It decrements the local player's `U0` counter, sets scene-level flag `b0/l.v0`, resets `b0/l.u0`, and clamps `K` to zero if it would become negative. The code proves these are resource/action counters, but does not expose a safe semantic label such as mana, stamina, or health.

This supports classifying subtype 20 as a timed entity action/skill state with a resource-accounting side effect, not as a raw damage record.

### Subtype 21 consumer: short-code-specific effect composition

The method `b0/e.i(...)` stores the subtype-21 descriptor and schedules its expiry using the supplied signed-short time parameter. It only enters the effect-composition branch when its first argument equals 1.

For the common short values:
- 0x18 (24): invokes `b0/l.m()` twice using the two parsed effect records/parameters;
- 0x19 (25): invokes a separate pair of `b0/l.m()` calls with a different mode;
- 0x1A (26): invokes `b0/l.m()` and then `b0/l.l()`, passing the parsed `Z/F` record's two short fields, the trailing byte, timing/parameter values, and optional `Z/F[]` array.

The downstream routines construct/update transient scene/effect objects. This ties the 24–26 values to client-side effect composition, but does not identify a named skill, spell, hit, or damage category.

**Boundary:** neither consumer parses or calculates an authoritative damage number. The fields that could represent damage, cost, duration, or visual parameters remain unnamed until their producers and all consumers are traced.

## 61 source files inspected

- `smali/b0/e.smali`: subtype-20 consumer `h()` and subtype-21 consumer `i()`.
- `smali/b0/l.smali`: downstream transient effect composition methods `m()` and `l()`.
- `smali/Z/F.smali`: descriptor record consumed by the subtype-21 path.



## 62. Outer -45 subtype 20: timed-action update loop, frame selection, and termination

**Evidence scope:** REA #37 decoded Smali only. Main methods: `b0/e.h(S,Z,B,B,B,S)` (inbound subtype-20 consumer), `b0/e.O0()` (entity update), and `b0/e.j()` (timed-action frame/update routine).

### State initialization

The subtype-20 consumer initializes an entity-local timed-action state:
- `q4=true` marks the timed action active;
- `s4` is set to the current game-time clock plus 10,000 ms;
- the common signed short is stored in `u4`;
- the inbound boolean is stored in `r4`;
- the inbound byte is stored in `t4`;
- the final signed short is copied into integer field `x`;
- action counters `y4` and `z4` are reset to zero.

The consumer also prepares byte arrays `v4`, `w4`, and `x4` from its branch-specific state/definition data. They are later used as animation-frame sequences. Their individual byte values are not given semantic names here; the client uses them as values assigned to entity field `g0`.

### Per-entity update and expiry

The entity update method `O0()` checks `q4`. While active, it compares global game time `Lf0/a.s` with `s4`. When the deadline is exceeded, or when the entity is in either of two guarded states (numeric `w` values 40 or 13), it resets `s4` to -1 and clears `q4`. It then invokes `j()` and, when the separate `S0` flag is set, invokes `d1()`; this branch returns from the normal entity-update path for that tick.

This confirms the 10-second value is a client-side action-state deadline, not proof of a server-enforced duration. The two `w` exceptions are numeric state guards only; their labels remain unknown.

### Frame/update modes in `j()`

The signed/int mode field `z4` selects three distinct update paths:

- **Mode 0:** reads the current element of `v4` into `g0`; if the frame counter `y4` has passed the array end, it clamps to the last element. When `r4` is true and `y4 < 20`, it also applies a -3 vertical-position step to `q` and stores -3 in `s`.
- **Mode 1:** reads `w4[y4 % length]` into `g0`, so this sequence loops. When the current time passes `B4`, it invokes the subtype-21 consumer `i(...)` with common short value 2 and zeroed remaining arguments. Every fifth frame it sets scene-level `b0/l.m3=5`. If `t4==1` and `y4 < 10`, it checks a map-cell flag at a position derived from entity `p/x/q`; on a failed check it adjusts `p` by `-x`.
- **Mode 2:** reads from `x4`, clamping to its final element after the sequence ends. If `r4` is true, it resets movement deltas `s` and `r`, sets entity state `w=4`, then clears `q4`.

Each invocation increments `y4`. The update logic therefore advances a local frame/state machine and can also alter entity position/state; it is not merely a passive visual descriptor.

### What this does and does not establish

- Subtype 20 feeds a timed, entity-local action animation/update state with three frame-sequence modes.
- The 10-second deadline is checked by the client update loop; it is not evidence that the server uses the same timeout.
- Mode 1 can dispatch a separate subtype-21 effect composition call after the `B4` time threshold.
- The code does not identify a named skill, attack, damage amount, health change, or authoritative combat formula.

**Implementation consequence:** retain subtype-20 state per entity; preserve the signed field types, the three separate frame arrays, mode-specific indexing/clamping, game-clock deadline, frame counter, conditional map-flag check, and state reset behavior. Do not collapse this into one generic animation record.

## 62 source files inspected

- `smali/b0/e.smali`: subtype-20 consumer `h()`, entity update loop `O0()`, and frame/update routine `j()`.


## 63. Outer -45 subtype 21: timed phase transition and relationship to subtype 20

**Evidence scope:** REA #37 decoded Smali only. Main methods: `b0/e.i(ISLZ/F;SSB[LZ/F;B)` (subtype-21 consumer) and `b0/e.j()` (shared action-frame update).

### Subtype-21 timer setup

The subtype-21 consumer always:
1. stores its first integer argument in `z4` (the action-frame mode);
2. stores its common signed short in `u4`;
3. resets frame counter `y4=0`;
4. stores its `Z/F` descriptor in `A4`;
5. sets deadline `B4 = System.currentTimeMillis() + p4`, where `p4` is the fourth method argument (a signed short promoted to long).

Only when the mode argument equals 1 does it continue into the effect-composition switch. For common short values 0x18, 0x19 and 0x1A it calls the previously documented `b0/l.m()` / `b0/l.l()` effect constructors with the descriptor, timing and other supplied parameters. Other common-short values do not enter those three specific branches.

### Mode-1 to mode-2 transition

While `z4==1`, `j()` loops through `w4` using `y4 % w4.length`. Once current time exceeds `B4`, it calls the same consumer with mode 2 and zero-valued remaining arguments. The consumer stores `z4=2`, resets `y4=0`, sets `A4` to null, calculates a new `B4` deadline, and returns before the mode-1 effect-composition branches.

The next `j()` updates therefore use the separate `x4` sequence. That mode clamps to its final frame; if `r4` is true it also resets movement deltas and sets entity state `w=4`. It then clears the active-action flag `q4`. This connects the mode-1 looping phase to a finite mode-2 exit phase.

### Combined subtype-20/subtype-21 lifecycle

The code supports the following client-side sequence when both descriptors have been received:

1. Subtype 20 establishes the timed-action state, flags, and three frame arrays (`v4/w4/x4`).
2. Subtype 21 with mode 1 starts the `w4` looping phase, stores the effect descriptor and sets the phase deadline.
3. On deadline, the update loop switches to mode 2.
4. Mode 2 plays/clamps `x4` and clears `q4` when its exit conditions run.

This is a lifecycle relationship inferred from shared fields and direct calls between the consumers/update method. It does not prove that every subtype-20 event is always followed by subtype 21, nor that the server uses the same timing. The method parameter `p4` is a client deadline offset; its user-facing unit/meaning is not independently named beyond the millisecond addition.

**Implementation consequence:** parse subtype 20 and subtype 21 as separate inbound records but let their state transitions update the same entity-local action machine. Preserve `z4` mode, `u4`, `A4`, `B4`, `y4`, and the separate `w4/x4` arrays. Do not treat subtype 21 as a standalone damage packet.

## 63 source files inspected

- `smali/b0/e.smali`: subtype-21 consumer `i()` and shared action-frame update `j()`.
- `smali/b0/l.smali`: downstream effect-composition methods `m()` and `l()`.


## 64. Outer -45 subtype 20: exact frame-sequence tables selected by byte t4

**Evidence scope:** REA #37 decoded Smali only. Consumer: `b0/e.h(S,Z,B,B,B,S)`; update/draw consumers: `b0/e.j()` and `b0/e.e0(...)`.

The subtype-20 consumer does not receive the three frame arrays as raw network arrays. It constructs them locally from the inbound byte `t4` and boolean `r4`. The resulting arrays feed the update routine, which copies their current byte into `g0`; the entity render path passes `g0` into `e0(...)` as the current appearance/frame selector.

| t4 | r4 | v4 (initial sequence) | w4 (loop sequence) | x4 (exit sequence) |
|---:|:---:|---|---|---|
| 1 | false | [20,20,20,20,20,20,19] | [20] | [0] |
| 1 | true | [31,31,31,31,31,31,30] | [31] | [12] |
| 2 | false | [20] | [13,13,13,14,14,14] | [0] |
| 2 | true | [31] | [26,26,26,27,27,27] | [12] |
| 4 | false | [17,17,17,18,18,18] | [18] | [0] |
| 4 | true | [7,7,7,12,12,12,12] | [12] | [12] |
| 3 | false | [24,24,24,17,17,17,18,18,18] | [20] | [0] |
| 3 | true | [23,23,23,7,7,7,12,12,12,12] | [31] | [12] |

Only `t4` values 1, 2, 4 and 3 have explicit array-construction branches in this method. No default array-construction branch appears for other values; do not silently map unknown bytes to one of these four cases.

### Common-short side-effect mapping in the same consumer

The common signed short `u4` also selects two immediate effect-construction calls:
- `0x18` (24) -> effect helper IDs 18 and 21;
- `0x19` (25) -> helper IDs 19 and 22;
- `0x1A` (26) -> helper IDs 20 and 23.

These IDs are the first numeric argument passed to `b0/l.m()`; they are client effect-helper selectors, not proven skill IDs or damage types. The boolean `r4` selects between the paired frame sequences shown above and also influences movement/exit behavior described in section 62.

**Implementation consequence:** subtype 20's payload is a compact selector set, not a transmitted animation array. Recreate the local lookup exactly for the four supported `t4` values and both `r4` branches, keep the common-short effect mapping separate, and preserve unknown values rather than guessing.

## 64 source files inspected

- `smali/b0/e.smali`: subtype-20 consumer `h()`, frame updater `j()`, and render method `e0()`.
- `smali/b0/l.smali`: effect helper method `m()`.


## 65. Outer -86 (0xAA): player trade request and acceptance flow

**Evidence scope:** REA #37 decoded Smali only. Outbound serializer: `a0/b.R(BIBI)`; menu callbacks: `Z/c.d()`; menu builders: `b0/l.O(I)` and `b0/l.O0()`; inbound dispatcher: `a0/a.n(LY/a;)`, handler for outer -86.

### Outbound wire schema

The client serializer constructs outer **-86 (0xAA)** and writes a signed subcommand byte. Conditional payload:
- subcommand **0** or **1**: one int32 entity/player ID;
- subcommand **2**: one signed byte followed by one int32;
- subcommand **4**: one signed byte;
- other subcommands: only the subcommand byte is written by this serializer.

Do not infer that every subcommand has a meaningful server-side operation just because the generic serializer permits it.

### Subcommand 0 — initiate a trade request

The nearby-player context menu builder `b0/l.O0()` creates an option with localization field `Z/Y.B3`, whose Indonesian string is **“Bertukar”** (trade). Its callback ID is `0x2B69`.

In `Z/c.d()`, callback `0x2B69` calls `a0/b.R(0, targetEntityId, 0, 0)`. Therefore the client sends outer -86 with payload:

1. signed byte subcommand 0;
2. int32 target entity ID.

The same context menu separately exposes `Z/Y.F2` (“Berteman”, be friends) with callback `0x2B68`; that callback follows a different outer-packet path and is not part of this trade request.

### Inbound subcommand 0 — show an incoming trade prompt

The inbound outer -86 handler reads subcommand 0, then an int32 player/entity ID, and calls `b0/l.O(id)`.

That method resolves the entity and constructs a confirmation dialog using the entity's displayed name plus localization string `Z/Y.s4`. In the Indonesian string table, `s4` is **“ingin bertukar dengan kamu, terima?”** (“wants to trade with you, accept?”). The dialog buttons are `Z/Y.g1` (“Ya”, yes) and `Z/Y.h1` (“Tidak”, no), with callbacks `0x2B6A` and `0x7D9` respectively.

This confirms the server-to-client subcommand-0 use is an incoming trade request notification, not an inventory record.

### Outbound subcommand 1 — accept the incoming trade prompt

Callback `0x2B6A` resolves the target entity and calls `a0/b.R(1, targetEntityId, 0, 0)`. The wire payload is therefore signed byte 1 followed by the target int32 entity ID.

The “Tidak” callback `0x7D9` only clears the active menu/dialog reference in `b0/l.C0`; it does not call the outer -86 serializer in this callback. Thus this inspected decline path sends no explicit outer -86 rejection packet.

### Inbound subcommand 1 — server-side follow-up state update

The inbound handler reads an int32 entity ID. If the following signed byte is not -1, it additionally reads three signed shorts and one signed byte. It resolves the entity (including the local singleton), then updates entity state including:
- boolean `d=true`;
- byte `v3` from the final byte;
- clears `x3` and `G1` when that byte is nonzero on the local-entity branch;
- applies the three optional shorts to `e2`, `g2`, and `f2` when each short is not -1.

It then calls `m/e.a(entity)` to refresh/process the entity. For the local entity, it also resets trade-related scene flags and scans the local `t0` item records for definition IDs 15 and 193, setting separate booleans according to whether their quantities are positive. The precise semantics of those two item definitions and all trade-stage transitions remain unresolved.

### Directionality summary and limits

| Direction | Subcommand | Confirmed client-side role |
|---|---:|---|
| Client -> server | 0 + int32 player ID | Request trade with that player |
| Server -> client | 0 + int32 player ID | Display incoming trade confirmation |
| Client -> server | 1 + int32 player ID | Accept incoming trade prompt |
| Server -> client | 1 + int32 ID + optional 3 shorts + byte | Update entity/trade-related state |

The same subcommand number is directionally asymmetric. The server response to a decline is not observed in this client callback, and the complete item-offer/lock/confirm transaction sequence is not yet reconstructed. Do not equate this initial acceptance with a completed trade.

**Implementation consequence:** keep separate inbound/outbound outer -86 parsers. For subcommands 0 and 1, preserve the int32 entity ID and the inbound subcommand-1 optional-tail condition exactly. Model the dialog callbacks separately; the decline callback shown here is local-only.

## 65 source files inspected

- `smali/a0/b.smali`: outbound outer -86 serializer `R()`.
- `smali/a0/a.smali`: inbound outer -86 handler.
- `smali/Z/c.smali`: menu callback routing.
- `smali/b0/l.smali`: incoming trade prompt and nearby-player trade option construction.
- `smali/Z/Y.smali`: Indonesian localization strings used by these prompts/options.


## 66. Outer -86 trade panel: item offers, removal, cancel, and final action

**Evidence scope:** REA #37 decoded Smali only. Main methods: `b0/y.c1(Lb0/e;)` (trade-panel setup), `b0/y.e(ILjava/lang/Object;)` (panel callbacks), `b0/y.M()` (panel close), and the outer -86 handler in `a0/a.n()`.

### Trade-panel entry and two-pane state

After inbound outer -86 subcommand 1 resolves the peer and processes its optional appearance/state tail, it calls `b0/y.c1(peer)`, rebuilds the UI, and sends outer -79 with the peer's int32 entity ID via `a0/b.N(id)`.

`b0/y.c1()` explicitly sets screen state `D=13`, clears the local trade-list vectors `d0/e0`, resets trade flags `z/x/y`, and initializes the trade screen's layout/string tables. When the display-size condition is met, it also creates a second `b0/y` instance in `Lf0/a.d0`, sets that instance to state 13, and associates the peer entity with its `l0` field. The UI can therefore maintain two related trade panes; keep the two screen instances and their item vectors distinct.

### Client-to-server offer operations

The trade-panel callback method exposes these packet paths:

- **Callback 0x1B58 — add/select an item offer:** marks the source record as selected, creates a copy carrying its definition and slot index, and appends it to the local offer vector. If the stack quantity is greater than one, the client first asks for a quantity and validates it against the available quantity. It then sends outer -86 subcommand **2**, followed by a signed byte slot index and an int32 quantity.
- **Callback 0x1B59 — remove an offered item:** clears the record's selected flag, removes it from the offer vector, updates the list layout, and sends outer -86 subcommand **4** followed by the signed byte slot index.
- **Callback 0x1B5A — final/ready action:** sets local flag `z=true`, sends outer -86 subcommand **7** with no extra payload, then invokes the panel close path. The exact server-side meaning (ready, lock, or final confirmation) is not established by this client alone.

### Cancel/close behavior

`b0/y.M()` checks whether the current screen state is 13. If so, and local flag `z` is false, it sends outer -86 subcommand **3** with no extra payload. When callback 0x1B5A has already set `z=true`, this close path does not send subcommand 3. This establishes subcommand 3 as the client's explicit unconfirmed trade-panel exit/cancel path.

### Inbound item-list updates and close signal

The inbound outer -86 handler has these additional branches:

- **Subcommand 2:** reads one signed byte and removes the matching `Z/l` record from the current pane's `d0` vector by its `f` slot/index field.
- **Subcommand 6:** marks the trade UI active, clears the relevant `e0` vectors, reads an int32 panel/status value and a signed-byte record count. Each record contains a signed-short definition key resolved through `Z/r.a`, an int32 quantity, and an unsigned-byte part count followed by that many `Z/o` records when nonzero. The records are inserted into the current or secondary pane, and the int32 is stored in the pane's `w` field. The UI then recalculates its list layout.
- **Subcommand 7:** invokes `b0/H.a()`; if the main trade pane's active flag is set, it calls `b0/y.M()` to close it. The exact server-side reason for this close signal is not named.

The inbound parser does not expose a subcommand-3 or subcommand-4 branch in this inspected handler. Do not invent server acknowledgements for those outbound operations.

### Trade-flow packet matrix (current evidence)

| Direction | Subcommand | Payload | Client-observed role |
|---|---:|---|---|
| Client -> server | 0 | int32 peer ID | Initiate trade request (section 65) |
| Client -> server | 1 | int32 peer ID | Accept incoming request (section 65) |
| Client -> server | 2 | byte slot + int32 quantity | Add/select item and quantity |
| Client -> server | 3 | none | Exit/cancel trade panel before final/ready action |
| Client -> server | 4 | byte slot | Remove offered item |
| Client -> server | 7 | none | Final/ready UI action; server meaning open |
| Server -> client | 0 | int32 peer ID | Incoming trade prompt (section 65) |
| Server -> client | 1 | int32 ID + optional 3 shorts + byte | Enter/update trade peer state (section 65) |
| Server -> client | 2 | byte slot | Remove matching local offer-list record |
| Server -> client | 6 | int32 + count + item records | Rebuild/update trade item pane(s) |
| Server -> client | 7 | no additional fields read | Trigger trade UI close/refresh path |

**Implementation consequence:** maintain the trade panel as a separate state machine layered on top of outer -86. Preserve the direction-specific schemas, pane identity, slot indexes, quantities, optional item-part records, and the distinction between subcommand 3 cancel and subcommand 7 final/ready action. A completed exchange, currency transfer, server validation, and exact lock/confirmation semantics are still not proven.

## 66 source files inspected

- `smali/a0/a.smali`: inbound outer -86 subcommands 0, 1, 2, 6 and 7.
- `smali/a0/b.smali`: outer -86 serializer `R()`.
- `smali/b0/y.smali`: trade-panel setup `c1()`, callback `e()`, layout `G0()`, and close `M()`.


## 67. Outer -79: peer metadata request used when entering the trade panel

**Evidence scope:** REA #37 decoded Smali only. Outbound serializer: `a0/b.N(I)`; inbound handler: `a0/a.n()` case for outer -79; call site: outer -86/subcommand-1 handling; UI consumer: `b0/y.W(La0/b;Lb0/e;)`.

### Outbound request

After inbound outer -86 subcommand 1 resolves the peer, calls `b0/y.c1(peer)` to enter trade screen state 13, and rebuilds the UI, the client sends outer **-79 (0xB1)** with one int32: the peer entity ID.

### Inbound response

The outer -79 handler:
1. calls the client loading/progress helper `b0/H.a()`;
2. reads one int32 and consumes it without storing or comparing it in this branch;
3. resolves the peer from the trade UI's `b0/y.l0` field;
4. if that peer exists, reads an int64 into entity field `m` and a modified UTF string into entity field `W0`.

If the peer reference is absent, the handler returns after the first int32; it does not read the long/string tail in that branch.

### UI meaning established by the consumer

The trade-panel renderer `b0/y.W(La0/b;Lb0/e;)` checks whether the peer's `m` value is positive. When it is, it displays the peer name (local entity name via `H()`, otherwise `W0`) and formats `m` beside localization string `Z/Y.Q2`. The Indonesian string table assigns `Q2` the literal **“Power”**.

Therefore this message supplies a peer display-name field and a numeric value presented by the client as **Power**. The formula/source of that Power value is not established here. Do not relabel it as currency, level, HP, or damage.

### Relationship and boundaries

- The request is issued as part of the trade-panel entry path after the trade request has been accepted/processed.
- The first int32 in the response is consumed but not used to resolve the peer in this handler; the peer association comes from the already-populated `l0` UI field.
- The int64 and UTF tail are conditional on that peer reference being non-null.
- The code shows the UI meaning of the numeric value, but not how the server calculates it or whether it is authoritative.

**Implementation consequence:** model outer -79 separately from outer -86. Preserve the request's int32 peer ID and the inbound conditional layout (discarded int32, then int64 + modified UTF only when the trade peer reference exists). Store the long/string on the peer entity and keep the displayed label “Power” without inventing a formula.

## 67 source files inspected

- `smali/a0/b.smali`: outbound outer -79 serializer `N(I)`.
- `smali/a0/a.smali`: inbound outer -79 handler.
- `smali/b0/y.smali`: trade entry and peer metadata renderer.
- `smali/Z/Y.smali`: localization string `Q2` (“Power”).


## 68. Outer -45 (0xD3): one-byte action-control commands from the entity action controller

**Evidence scope:** REA #37 decoded Smali only. Serializer `a0/b.C0(B)`; action selection/controller `b0/e.G0(Z/M,int)`; related action-state routine `b0/e.h1(boolean)`.

### Exact outbound format

`a0/b.C0(B)` constructs outer message **-45 (0xD3)** and writes exactly one signed byte: the caller's argument. No entity ID, skill ID, coordinates, target ID, or extra field is written by this serializer. It then sends the message through the `a0/b` connection wrapper's active `g0/b` transport.

### Action-controller call sites

`b0/e.G0()` reads the selected action descriptor from `p0:LZ/K`, then `a:LZ/N`, and branches on `Z/N.a` (a signed byte). In the inspected branches, it sends these one-byte command values:

| Selected descriptor byte `Z/N.a` | Outbound outer -45 byte | Confirmed local behavior around the send |
|---:|---:|---|
| 6 | 0 | Clears/updates local action-controller state and associated UI/effect state |
| 8 | 1 or 3 | Toggle: first path sets `Y0=true` and records current time; second sends 3 and resets `Y0=false` |
| 10 or 11 | 4 | Sends command 4 from the selected-action branch |
| 12 | 4 | Sends command 4 from the selected-action branch |
| 13 | 6 | Closes/updates a local action-related UI path and resets local flags |
| 14 | 7 | Closes the local action UI path, sends 7, and calls `h1(false)` |
| 19 | 9 | Sends command 9 and returns from this action branch |
| 21 | 10 | Sends command 10 and returns from this action branch |

These are call-site correlations, not decoded server meanings. The selected descriptor byte and transmitted command byte are different fields and must not be conflated. Other branches in `G0()` also alter local state, animations, cooldown/timing counters, or UI without necessarily sending `C0()`.

### Related local action-state routine

`b0/e.h1(boolean)` also sends outer -45 byte **4** in specific branches while starting or stopping a local action-state sequence. It resets/updates local counters and flags such as `K2`, `J2`, `Z0`, `G1`, `I2`, and `H2`, and consults map state in one path. This confirms command 4 is reused in more than one local action context; its exact server-side semantics cannot be named from the client alone.

### Receive-side boundary

The inspected primary inbound dispatchers `M/a.V(Y/a)` and `a0/a.n(Y/a)` do not expose a dedicated outer -45 response handler in their relevant packet switch tables. This is bounded negative evidence only: it does not prove that the server sends no related state update through another outer message or another dispatch path.

### Protocol implications

- Treat outer -45 as a compact action-control message with one signed-byte payload.
- Keep the selected descriptor byte (`Z/N.a`) separate from the outbound command byte.
- Do not infer damage, target selection, skill identity, cooldown duration, or server acceptance from these commands.
- To decode the meanings, correlate these command sends with other inbound state changes and the action descriptor/localization tables; do not assign names based only on the local UI branches.

## 68 source files inspected

- `smali/a0/b.smali`: outbound serializer `C0(B)`.
- `smali/b0/e.smali`: action controller `G0()` and state routine `h1()`.
- `smali/M/a.smali` and `smali/a0/a.smali`: inspected inbound dispatcher switch tables for bounded receive-side check.


## 69. Outer -28 (0xE4), subcommand 7: server-supplied skill/action catalogue and local cache

**Evidence scope:** REA #37 decoded Smali only. Outer -28 handler: `a0/a.j(Y/a)`; subcommand-7 parser: `a0/a.c(DataInputStream)`; UI rebuild: `b0/l.y0()`; cache key/value: `NRskill` and `NRskillVersion`.

### Dispatch and persistence sequence

The main inbound handler for outer **-28 (0xE4)** reads a signed-byte subcommand. Subcommand **7** executes this sequence:
1. marks the stream and invokes `a0/a.c()` to parse the skill/action catalogue;
2. resets the stream to the marked position;
3. reads the remaining payload bytes in full;
4. stores those raw bytes in app-private cache `NRskill`;
5. stores the current one-byte catalogue version (`b0/l.b2`) in `NRskillVersion`;
6. clears the loading flag and invokes `b0/l.y0()` to rebuild dependent UI/state.

This proves the action catalogue is delivered by the server and cached locally. It is not simply a fixed table hardcoded in the APK. The parser runs before the raw payload is persisted; the cache stores the full payload, not a reserialized object graph.

### Catalogue wire structure parsed by `a0/a.c()`

All counts below are signed bytes as read by `DataInputStream.readByte()`; do not silently reinterpret them as unsigned without matching the client's handling.

1. **Catalogue version:** one signed byte, stored as `b0/l.b2`.
2. **Preceding string block:** one signed-byte count, followed by that many modified UTF strings. The parser consumes these strings but does not assign them to retained fields in this method; their role remains unknown.
3. **Category/group block:** one signed-byte category count, used to allocate `b0/l.J1`.
4. For each category, the parser consumes one modified UTF string (not retained by this parser), then reads a signed-byte descriptor count and allocates an array of `Z/N` records.
5. For each `Z/N` descriptor, fields are read in this exact order:
   - `a`: signed byte;
   - `b`: modified UTF string;
   - `c`: signed byte;
   - `d`: signed byte;
   - `e`: signed byte;
   - `f`: signed short;
   - `i`: modified UTF string;
   - one further modified UTF string, passed through the locale string resolver `h0/j.f(languageCode, text)` and stored as `g:[String]`;
   - signed-byte count of nested `Z/K` entries, stored as `h:[Z/K]`.
6. For each nested `Z/K` entry, fields are read in this order:
   - `b`: signed short;
   - `c`: signed byte;
   - `d`: signed int64;
   - `i`: signed short;
   - `e`: signed int32;
   - `g`: signed short;
   - `h`: signed short;
   - one signed byte consumed but not retained by this parser;
   - `k`: signed short;
   - one signed short consumed but not retained;
   - `l`: modified UTF string.

Each nested `Z/K` is also inserted into `Z/O.a`, a lookup table keyed by its signed-short `b` value. This gives the action-selection code a direct descriptor lookup by short ID.

### Locale handling and device-dependent string selection

The parser selects the language-code argument for `h0/j.f()` using the app's display/device configuration fields: one branch uses code 100 when `Lf0/a.T == 0x80` or `Lf0/a.U <= 0xD0`; otherwise it uses code 130. The returned string array is stored in `Z/N.g`. Do not replace this with a fixed locale rule without tracing the resolver and configuration source.

### Relationship to the one-byte action-control packet

The parsed `Z/N.a` descriptor byte is exactly the field later inspected by `b0/e.G0()` when selecting action behavior (section 68). That method may send a different one-byte command in outer -45. The catalogue also contains nested `Z/K` records, which are the objects stored in the descriptor's `h` array and used by the action controller. This links the server-supplied catalogue to the local action UI and the outer -45 command path.

The nested fields' gameplay semantics (damage, cooldown, resource cost, target mode, animation ID, etc.) are not established solely by their types or names. In particular, the presence of int64/int32/short values does not prove which is damage or cooldown. Preserve all fields and consumed-but-not-retained values exactly until each consumer is traced.

**Implementation consequence:** implement outer -28/subcommand-7 as a versioned, count-prefixed server catalogue. Preserve signed count reads, nested record ordering, locale-dependent string resolution, raw-payload caching, and the short-key lookup table. Keep catalogue descriptor IDs separate from outer -45 command bytes.

## 69 source files inspected

- `smali/a0/a.smali`: outer -28/subcommand-7 dispatch and parser `c(DataInputStream)`.
- `smali/Z/N.smali`: descriptor record fields.
- `smali/Z/K.smali`: nested action/option record fields.
- `smali/Z/O.smali`: short-key lookup table.
- `smali/b0/e.smali`: action-controller consumer `G0()`.
- `smali/b0/l.smali`: catalogue-dependent UI rebuild `y0()`.


## 70. Client-side HP/KI accounting: action cooldown, cost modes, passive regeneration, and percentage recovery

**Evidence scope:** REA #37 decoded Smali only. Main consumers: `b0/e.G0()` (selected action use), `b0/e.O0()` (entity/action update), `b0/e.Y()` (resource reset); data fields from the `Z/N` and `Z/K` catalogue records parsed in section 69. Localization labels: `Z/Y.N4="HP"`, `Z/Y.O4="KI"`.

### Resource identity

The player/entity fields are two current/max pairs:
- `L` / `M`: current HP and maximum HP. The recovery path displays the amount next to the localized label **HP**.
- `K` / `N`: current KI and maximum KI. The recovery path displays the amount next to **KI**.

The reset routine `Y()` assigns `L=M` and `K=N`, then resets the entity's state fields. Other update paths cap `L` at `M` and `K` at `N` after regeneration.

### Action cooldown

When `G0()` processes a selected `Z/K` option, it compares current milliseconds against the option's `f` timestamp:

`now - Z/K.f < Z/K.e`

If true, it sets `Z/K.j=false` and returns without proceeding through the normal action-use path. Otherwise it updates `Z/K.f=now`. Thus:
- `Z/K.e` is used as a client-side elapsed-time gate (milliseconds, because it is compared against `System.currentTimeMillis()` delta);
- `Z/K.f` is the last-use timestamp;
- `Z/K.j` is a local availability/selection flag cleared when the gate blocks.

This confirms a client-side cooldown/delay check. It does not prove that the server accepts the client's cooldown or that the server uses the same value.

### KI cost calculation and mode selector

After the cooldown check, the client reads `Z/N.d` from the parent descriptor and `Z/K.i` from the selected nested option:

| Parent `Z/N.d` | Client-side KI update |
|---:|---|
| 2 | Sets current KI `K=1` (special branch; do not reinterpret as a normal subtraction) |
| Nonzero other than 2 | `K = K - Z/K.i` |
| 0 | `K = K - (Z/K.i × N / 100)` |

After the calculation, if `K<0`, the client clamps it to zero. Therefore `Z/K.i` acts as either a fixed KI amount or a percentage factor depending on `Z/N.d`. The special mode-2 assignment to 1 is preserved literally; its gameplay meaning is still unknown.

### Passive HP/KI regeneration

In the entity update routine, when the relevant transient vector is empty and the global regeneration gate `Lf0/a.Q` is true:
- positive `I` is added to current HP `L`;
- positive `J` is added to current KI `K`;
- `L` is capped at maximum HP `M`;
- `K` is capped at maximum KI `N`.

This is a local periodic/update-path increment. The precise interval and source of `I/J` are not identified by this branch alone, so do not assume a per-second rate.

### Percentage recovery attached to an action option

A separate timed update path reads `Z/K.k` as a percentage and applies:

- HP increment: `M × Z/K.k / 100` added to `L`;
- KI increment: `N × Z/K.k / 100` added to `K`.

The client then constructs floating text showing the calculated amount with the explicit labels **HP** and **KI**. This confirms `Z/K.k` is used as a percentage recovery parameter in this path. The exact action/effect trigger and whether the server independently validates these values remain unresolved. The inspected arithmetic does not itself establish a post-recovery clamp in this specific branch.

### What is not yet a damage formula

These findings reconstruct client-side resource spending and recovery, not attack damage. None of the traced calculations here derives target HP loss from attack, defense, level, critical chance, or buffs. The nested catalogue's other fields (`Z/K.c/d/e/g/h/l`, etc.) remain candidates for further tracing, not yet assigned meanings.

**Implementation consequence:** model HP and KI as separate current/max values; preserve the cooldown timestamp and delay; preserve all three parent cost modes exactly; clamp the cost result at zero; implement passive increments with their observed max clamps; and keep percentage recovery separate from passive regeneration. Do not make the client the authority for combat outcomes in a server implementation.

## 70 source files inspected

- `smali/b0/e.smali`: action cooldown/cost path `G0()`, update/recovery paths `O0()`, reset `Y()`.
- `smali/a0/a.smali`: catalogue field population for `Z/N` and `Z/K`.
- `smali/Z/Y.smali`: HP and KI display labels.


## 71. Skill-option field consumers, combat-stat snapshot, and damage-pipeline boundaries

**Evidence scope:** REA #37 decoded Smali only. Main sources: `Z/K.smali`, `Z/N.smali`, `a0/a.smali`, `b0/e.smali`, `b0/y.smali`, `Z/S.smali`, `Z/Q.smali`, and `Z/Y.smali`. This section follows the four open investigations from section 70; it does not claim server-side formula recovery.

### 71.1. What the nested skill-option fields actually feed

The parser in `a0/a.c()` (section 69) populates the fields in `Z/K`. Cross-referencing their consumers establishes the following:

| Field | Wire type | Confirmed client consumer | Safe interpretation |
|---|---|---|---|
| `a` | parent `Z/N` ref | descriptor/category logic | Parent action descriptor; not an option value |
| `b` | signed short | `Z/O.a` short-key lookup and option selection paths | Stable short lookup key/option identifier; gameplay meaning unknown |
| `c` | signed byte stored as int | indexed access into parent `Z/N.h[]`; option UI and selection comparisons | Option's index/selector within the parent group; not demonstrated to be damage |
| `d` | signed int64 | displayed in action/skill detail text with localized “Next level required” / “Require” and “potential” strings | Requirement/progression value, not demonstrated damage |
| `e` | signed int32 | compared against elapsed milliseconds using `f` | Client cooldown/delay duration in milliseconds (section 70) |
| `f` | signed int64 | last-use timestamp written by action controller | Client timestamp, not a server timer |
| `g,h` | signed shorts | consumed by `b0/e.t0()` while computing action-button/selection layout offsets | UI/layout geometry inputs in this consumer; no damage semantics established |
| `i` | signed int32 | subtracts fixed or percentage KI amount | KI cost parameter (section 70) |
| `j` | boolean | action availability/selection state | Local UI/controller flag |
| `k` | signed short | rendered in option/detail UI and used by the percentage-recovery path | Recovery percentage in the traced recovery path (section 70); other uses remain contextual |
| `l` | modified UTF | rendered as option text/description | Display text; not a numeric combat parameter |
| `m` | signed short | written by a separate local selection routine; read by option/detail display code | Additional option state/selector; exact semantics unresolved |

The parent `Z/N` fields are also more clearly bounded:
- `a` is the descriptor byte inspected by `b0/e.G0()` to choose a local action branch and the one-byte outbound outer -45 command. It is not the same value as the command byte sent to the server.
- `b` is rendered as the descriptor's display/name string.
- `c` participates in comparing/selecting nested options.
- `d` selects the KI-cost mode already documented in section 70.
- `e` is tested by `Z/N.a()`; that method returns true only when `e == 4`, which selects a special local UI branch.
- `f` is passed to the skill/action UI renderer as a resource/icon selector in the inspected paths.
- `g` contains locale-resolved display strings; `h` contains nested `Z/K` options; `i` is another display string.

**Result:** the nested record is a mixed UI/progression/action configuration object. Its fields do not form a self-evident damage tuple. In particular, `d` is a progression requirement, `e/f` are cooldown state, `g/h` are used in layout, and `i/k` are cost/recovery inputs. The remaining fields must not be relabelled as attack power without another consumer proving it.

### 71.2. Combat attributes explicitly named by the client

The player-stat screen uses these localization labels and entity fields:

| UI label | Entity field | Evidence |
|---|---|---|
| Attack | `b0/e.O:J` | Stat panel reads O beside label `Z/Y.P4` (“Attack”) |
| Armor | `b0/e.P:J` | Stat panel reads P beside `Z/Y.Q4` (“Armor”) |
| Crit | `b0/e.E:I` | Stat panel reads E beside `Z/Y.S4` (“Crit”) |
| Crit Dame (critical damage) | `b0/e.F:I` | Stat panel reads F beside `Z/Y.L4` |
| Re.Dame (damage reduction) | `b0/e.D:I` | Stat panel reads D beside `Z/Y.M4` |
| Vitality | `b0/e.t3:S` | Vitality label `Z/Y.R4` is shown conditionally when t3 is positive; exact calculation/units unknown |

The English and Indonesian localization tables independently expose the same labels (Attack, Armor, Vitality, Crit, Crit Dame, Re.Dame). The stat panel proves these are named character attributes in the client. It does **not** prove whether Crit is a percentage, probability basis, or rating; nor whether Crit Dame/Re.Dame are percentages or scalar values. Do not assign units or formulas yet.

### 71.3. Where the combat attributes come from

The central inbound parser `a0/a.n()` contains snapshot/update branches that read these values from the network and store them on the local entity:
- A player-stat block reads long values into `O` and `P`, and integer values into `D`, `E`, and `F`; the same stat fields are populated in a second entity/player update path.
- The parser separately reads `t3` as a signed short in entity update paths.
- These are inbound assignments, not client-side derivations. The inspected client code displays the values but does not calculate Attack, Armor, Crit, Crit Dame, or Re.Dame from base stats in these paths.

The parser also has separate HP/KI synchronization paths. In the entity-specific update branch, it resolves the int32 entity ID to the local player or an entity in the active registry, then assigns current HP from max HP and current KI from max KI and calls the entity reset routine. Other inbound branches read current HP directly and compare it with the previous value to render a signed HP-change popup. This is a client presentation of a server-supplied HP delta, not the damage formula that produced it.

### 71.4. Correlation between skill use, action/effect packets, and HP changes

The client exposes three distinct layers:

1. **Action catalogue and local selection:** outer -28/subcommand 7 populates `Z/N` and `Z/K`; `b0/e.G0()` evaluates the selected descriptor/option, cooldown and KI cost, then emits one-byte outer -45 commands in selected branches.
2. **Inbound action/effect state:** the inbound outer -45 family (sections 59–64) carries subtype/entity/action/animation data and drives timed action states, frame sequences and effect composition. Those handlers establish action/effect presentation and entity state, but the inspected fields do not expose a numeric damage amount.
3. **HP synchronization/presentation:** separate inbound entity/player update paths assign HP or set HP to its maximum; one path compares old and new HP and displays the difference with an HP label. This proves the client receives HP state changes independently of the locally reconstructed action animation state.

No direct client-side join was found that maps a specific `Z/K.b` option ID or outer -45 one-byte command to a particular HP delta. The outbound outer -45 serializer still writes exactly one signed byte; it does not carry the nested option's short ID, a target ID, or a damage value. This means the server must have contextual state or another message path to associate an action with its result, but the exact server mechanism cannot be established from the client alone.

### 71.5. Damage, defense, and critical formula status

**Not recovered from the inspected client.** No arithmetic path was found that computes target HP loss from `Attack (O)`, `Armor (P)`, `Crit (E)`, `Crit Dame (F)`, or `Re.Dame (D)`. The client receives these stats and HP values, displays them, and runs local action/cost/animation logic. It does not expose a verified formula such as attack-minus-defense, a critical multiplier, damage randomization, level scaling, or buff stacking in the traced paths.

The stat names are now confirmed, so they are useful inputs for a later protocol/data-model reconstruction. Their units, server-side formula, rounding order, random range, critical roll, defense mitigation, and buff/debuff ordering remain unknown. We must not invent a formula or treat the client UI values as proof of server calculations.

### 71.6. Next evidence needed

To continue without guessing:
- map the exact outer packet IDs and complete schemas for each HP/stat update branch in `a0/a.n()`;
- finish tracing all readers/writers of `D/E/F/O/P/t3` and any buff/equipment modifiers applied to them;
- correlate authorized, sanitized client/server traces of a skill activation with the subsequent action-state and HP-update messages;
- inspect the server implementation or authoritative test fixtures, if legitimately available, for damage/defense/critical calculations.

**Implementation consequence:** preserve the server-supplied stat fields and HP updates as authoritative inputs. Keep catalogue option IDs, action command bytes, effect animation state, and HP deltas as separate protocol concepts until a real trace or server source connects them. Do not implement speculative combat formulas.

## 71 source files inspected

- `smali/Z/K.smali`: nested option record and formatter.
- `smali/Z/N.smali`: parent descriptor and special UI predicate.
- `smali/a0/a.smali`: catalogue parser and inbound player/entity update handlers.
- `smali/b0/e.smali`: action controller, KI accounting and layout consumer.
- `smali/b0/y.smali`: skill/option detail and player-stat rendering.
- `smali/Z/S.smali`, `smali/Z/Q.smali`, `smali/Z/Y.smali`: localized stat labels.


## 72. Exact HP/KI synchronization messages and player-stat snapshot

**Evidence scope:** REA #37 decoded Smali only. Main sources: `a0/a.n()` (outer-message dispatcher), `a0/a.k()` (outer -30 subcommand parser), and the `b0/e` entity fields. This section documents client receive schemas and presentation behavior; it does not recover the server's damage calculation.

### 72.1. Outer -30 (0xE2), subcommand 5: local-player current HP update

The central dispatcher routes outer **-30** to `a0/a.k()`. That handler begins by reading one signed-byte subcommand. Subcommand **5** has this exact payload:

1. signed int64: new current HP value.

There is no entity ID in this branch; it updates the local-player singleton `b0/e.a0()`, field `L` (current HP). Before assignment, the handler saves the previous `L`. After assignment:
- if the new value is greater, it builds a positive floating text amount `newHP - oldHP` with the localized **HP** label;
- if the new value is lower, it builds a negative floating text amount `oldHP - newHP` with the localized **HP** label;
- if unchanged, neither delta branch is taken.
- the current value is copied to `b0/l.w0` after processing.

The positive-change path has a local-entity/equipment conditional involving item definition key 0x138B and calls an additional effect helper; the meaning of that special item/effect remains unknown. The display suppression condition checks local entity byte `B0` against 1 for the positive-change popup; it does not change the fact that the packet carries an absolute current-HP value.

**Important distinction:** this is not a packet carrying “damage = N”. It carries the new absolute HP, and the client derives the signed difference by comparing it with the previously stored value. A negative delta can reflect damage or another HP decrease; a positive delta can reflect healing or another increase.

### 72.2. Outer -30 (0xE2), subcommand 6: local-player current KI update

Subcommand **6** has the exact payload:

1. signed int64: new current KI value.

It updates the local-player singleton field `K` (current KI). As with HP, it compares the new absolute value with the old value and displays a signed difference beside the localized **KI** label:
- increase: `newKI - oldKI` with a plus sign;
- decrease: `oldKI - newKI` with a minus sign.
It then copies the current KI value into `b0/l.t0`.

The increase path contains a separate conditional for local item definition key 0x1389 and invokes an additional helper. The meaning of that item-specific behavior is not established.

### 72.3. Outer -30 subcommands 9–15: entity HP/max-HP and related state updates

These branches are entity-addressed. They begin with a signed int32 entity ID, resolved through the active entity registry `b0/l.D(id)`; a missing entity causes the handler to close/return rather than apply the rest of that record.

| Subcommand | Payload after entity ID | Confirmed assignments / behavior |
|---:|---|---|
| 9 | int64, int64 | `L` current HP, then `M` maximum HP |
| 10 | int64, int64, short, short, short | `L`, `M`, `I`, `J`, `i2`; if `i2 == -1` and entity state `z == 0`, local `i2` is reset to 0 |
| 11 | int64, int64, short, short, short | `L`, `M`, `I`, `J`, `g2`; if `g2 == -1`, invokes `x0()` |
| 12 | int64, int64, short, short, short | `L`, `M`, `I`, `J`, `f2`; if `f2 == -1`, invokes `y0()` |
| 13 | int32, int64, int64, short, short | The ID is resolved to the local singleton when it matches the local ID, otherwise through the registry; assigns `L`, `M`, `I`, `J` |
| 14 | int32, int64, byte, int64 (last int64 is read in a guarded tail) | Resolves entity; assigns `L`; byte value 1 invokes two local effect/status helpers, value 2 calls entity reset `y()`; then attempts to assign `M` |
| 15 | int32, int64, int64, short, short | Resolves entity; assigns `L`, `M`, `p`, `q`; sets `w=1`, `v=3`, and invokes effect helper 0x6D |

For subcommands 10–13, the short fields `I/J` are the same entity fields used by the passive HP/KI regeneration path (section 70). Their values are therefore relevant to later regeneration behavior, but the packet itself does not specify a time interval or rate. The trailing `i2/g2/f2) shorts are separate entity state/appearance selectors; do not treat them as health values.

The subcommand-14 tail is wrapped in a local exception guard: the parser attempts the final int64 assignment to `M`, but malformed/truncated data can leave it unapplied after `L` has already been updated. A compatible parser should preserve the observed guarded-tail behavior rather than assume the pair is always atomic.

### 72.4. Outer -42 (0xD6): broad local-player stat/resource snapshot

The main dispatcher maps outer **-42** to a branch that reads a fixed sequence into the local-player singleton `b0/e.a0()`, then calls `b0/H.a()` to refresh/update the UI.

The confirmed field order and wire widths are:

| Order | Wire type | Destination |
|---:|---|---|
| 1–3 | int32 × 3 | `k3`, `l3`, `j3` |
| 4–7 | int64 × 4 | `M` max HP, `N` max KI, `L` current HP, `K` current KI |
| 8 | signed byte | `C` |
| 9–11 | signed byte × 3 | `o3`, `p3`, `q3` |
| 12–13 | int64 × 2 | `O` Attack, `P` Armor |
| 14 | signed byte | `E` Crit |
| 15 | int64 | `R` |
| 16 | signed short | `u3` |
| 17 | int32 | `m3` |
| 18 | signed byte | `n3` |
| 19 | signed byte | `D` Re.Dame |
| 20 | signed short | `F` Crit Dame |

The snapshot does not contain an entity ID in this branch; all values are written directly to the local-player singleton. The first three integers and fields `C/o3/p3/q3/R/u3/m3/n3` have not yet been assigned reliable UI/gameplay meanings. Preserve them in the wire model without inventing labels.

The field widths differ from some other entity-update branches: here Attack and Armor are int64, Crit and Re.Dame are signed bytes, and Crit Dame is a signed short. Do not normalize these to one integer width in a protocol implementation.

### 72.5. What this establishes—and what it still does not

Confirmed:
- The server can update the local player's current HP and current KI independently with absolute int64 values.
- The client computes and displays the signed delta locally; the packet does not contain a damage/healing amount.
- Entity-addressed subcommands can update current/max HP and regeneration-related fields.
- Outer -42 provides a broad local-player snapshot containing current/max HP/KI and the named combat attributes Attack, Armor, Crit, Re.Dame, and Crit Dame.
- The client UI refresh helper is called after the -42 snapshot.

Not established:
- Whether every HP decrease is caused by an attack; the client delta display alone cannot distinguish damage from scripted drains or other effects.
- Whether the server sends subcommand 5/6 for every change or batches some changes into other snapshots.
- The authoritative damage, armor mitigation, critical chance, critical multiplier, rounding, randomization, or buff/debuff formula.
- The meanings of the remaining snapshot fields and the item-specific effect branches.

**Implementation consequence:** implement separate parsers for outer -30 subcommands 5 and 6 (absolute local HP/KI), entity-addressed subcommands 9–15, and outer -42 (fixed local-player snapshot). Never interpret the HP popup difference as the wire damage amount. Keep server-provided current/max values authoritative and preserve signedness and widths exactly.

## 72 source files inspected

- `smali/a0/a.smali`: dispatcher `n()`, outer -30 handler `k()`, outer -42 stat snapshot branch.
- `smali/b0/e.smali`: local/entity HP/KI fields and update consumers.
- `smali/b0/l.smali`: cached local HP/KI values and active entity lookup.
- `smali/Z/Y.smali`: localized HP/KI display labels.


## 73. Combat action request, server action synchronization, visual effects, and resource boundaries (REA #37)

### 73.1. Client-to-server action command: outer -45 (0xD3)

a0/b.C0(byte) constructs outer message ID -45 (0xD3) and writes exactly one signed byte: the command value. No entity ID, selected Z/K option key, catalogue index, target ID, or timestamp is serialized by this method. It sends through the selected g0/b transport wrapper.

The principal action path b0/e.G0(Z/M,int) applies local gates before sending:
- rejects while the entity's O3 state is true;
- may reject descriptor category 9 when current HP is at or below 10% of max HP;
- applies cooldown from the selected nested Z/K record;
- applies local KI-cost mode and clamps KI at zero;
- for particular parent descriptor categories it sends a one-byte outer -45 command, and then configures local action-selection state through v0(Z/M,int).

Confirmed command-to-parent-descriptor call-site mapping (descriptor Z/N.a -> transmitted byte):
- 6 -> 0
- 8 -> 1 or 3, depending on local toggle state
- 10 or 11 -> 4
- 12 -> 4
- 13 -> 6
- 14 -> 7
- 19 -> 9
- 21 -> 10

This is a client-side call-site mapping only. The descriptor byte is not the transmitted command byte, and the server meaning of each command is not established. The v0 method is local UI/action-state setup and does not itself send a packet. Some other G0 branches do not send outer -45 at all.

### 73.2. Server-to-client outer -45 is a larger action-state family

The inbound dispatcher a0/a.n(Y/a) maps outer -45 to its pswitch_15 handler. The first payload byte is a subcommand; this is not the same wire schema as the outbound one-byte command serializer.

For the inbound branch:
- Common prefix for subcommands 0–8: signed byte subcommand, signed int32 entity ID, signed short action/catalogue index.
- Entity resolution compares the ID with the local singleton's ID, otherwise looks up the active entity registry b0/l.D(id).
- Subcommand 0 performs action synchronization. For a non-local entity it can look up b0/l.u1[index] (a Z/M action descriptor) and call G0 with local mode 0 or 1 depending on map-cell flags and entity state. It then reads two byte-counted auxiliary collections: one contains pairs of signed bytes used to update selected b0/u scene-object flags/timestamps for index range 42–48; the other contains int32 entity IDs plus signed-byte state values and updates action-state flags/timestamps on matching entities.
- Subcommand 1 toggles an entity action-state boolean (Y0).
- Subcommand 2 calls L0(), clearing transient action flags/state.
- Subcommand 3 invokes v0 on the selected Z/M entry for the addressed entity.
- Subcommand 4 updates an entity timer/state field from a signed short and records current time.
- Subcommand 5 invokes L0().
- Subcommand 6 invokes v0 for the selected descriptor.
- Subcommand 7 updates a signed-short timer/state value and timestamp.
- Subcommand 8 invokes v0 for a selected descriptor on a non-local entity.
- Subcommand 20 has an extended action payload and calls b0/e.h(...) on the addressed entity. That method sets timed action/animation fields and, when its local action-state gate is active, applies the selected option's KI-cost mode locally. This is an action-state path, not an HP-damage formula.
- Subcommand 21 has an extended payload containing a Z/F effect descriptor, signed-short timing/parameter values, an optional counted array of Z/F entries (each starts with a signed byte and then either a byte or int32 value depending on that byte), and a trailing optional byte. It calls b0/e.i(...), which stores timed effect state and dispatches visual helpers for effect keys 0x18, 0x19, and 0x1A.

The parser contains further guarded/conditional reads in the extended branches. The above is the confirmed structural distinction; a server implementation must preserve the branch conditions and read widths rather than flattening every subcommand into one record.

### 73.3. What actually links an action to an entity or skill

There is a useful server-to-client linkage, but not a complete request/response correlation:
- Inbound outer -45 subcommands 0–8 carry an int32 entity ID and signed-short index into the already loaded b0/l.u1 action descriptor array.
- Subcommand 0 can resolve that index to a Z/M descriptor and execute the corresponding local action path on the addressed entity.
- Inbound subcommand 20/21 also address the entity by int32 ID and include an action index plus additional action/effect parameters.
- The outbound a0/b.C0(byte) request, however, carries only one byte. It does not echo the entity ID or Z/K.b option key. Thus the client code does not establish a one-to-one correlation ID between a specific outbound skill tap and a specific inbound action event.
- The shared index is a catalogue-array index (u1[index]), not proven to be a globally stable skill ID. It depends on the catalogue loaded by outer -28/subcommand 7.

### 73.4. Separate action/effect messages from HP/KI synchronization

The inspected paths divide into distinct responsibilities:

| Message/path | Client-side responsibility | What it does not prove |
|---|---|---|
| Outbound outer -45, one byte | Requests/commands an action category | No target, skill-option key, or damage amount in this payload |
| Inbound outer -45, subcommands 0–8 | Synchronizes entity action selection/state, flags and timers | Not a direct HP delta |
| Inbound outer -45, subcommand 20 | Timed action/animation state; may apply local KI cost | Not an HP damage formula |
| Inbound outer -45, subcommand 21 | Timed visual/effect descriptor state | Not proof of HP loss |
| Inbound outer -128, subtype 0/1/2 | Entity-scoped effect-record create/update/clear path | Effect fields' exact gameplay meaning remains unknown |
| Inbound outer -30, subcommand 5/6 | Absolute local current HP/KI updates | Not an attack/damage amount |
| Inbound outer -30, subcommands 9–15 | Entity-addressed HP/max-HP and related state updates | Extra short/byte fields are not all damage values |
| Inbound outer -42 | Local-player snapshot including HP/KI and named stats | No client-side damage formula is supplied |

Subcommand 20's local KI accounting is an additional client-side observation: the handler reaches b0/e.h(...), which uses the active nested Z/K option's cost mode and cost field when the addressed entity is in the relevant action state. This does not make the server's cost-validation policy known, and it does not establish how much HP an attack removes.

### 73.5. Four-point investigation result

1. **Outbound requests around an action:** confirmed outer -45 with one signed-byte command; local gates and descriptor-to-command mapping documented above. No target/skill-option ID in that serializer.
2. **Responses modifying entity state:** confirmed inbound outer -45 action-state family, plus existing outer -128 entity effect family and outer -30/-42 resource/stat synchronization. Entity ID and catalogue index are present in inbound outer -45.
3. **Effects versus resources:** action/effect messages update animation, timers, effect descriptors and entity flags; HP/KI changes arrive through distinct absolute-value update/snapshot paths. Client popups are differences calculated from those absolute values.
4. **Shared identifiers:** entity ID plus catalogue-array index link inbound action events to an entity and local action descriptor. No proven request nonce or direct outbound-to-inbound skill-option correlation exists.

### 73.6. Open questions

- Exact server semantics of the one-byte outbound command values 0, 1, 3, 4, 6, 7, 9 and 10.
- Whether the server validates target, cooldown, KI cost and action eligibility independently of client gates.
- Exact meanings of the fields in inbound subcommands 20 and 21 and all conditional tails.
- Whether the catalogue index remains stable across catalogue versions or server sessions.
- Which inbound HP update follows a given action event, and whether it represents damage, healing, scripted drain, or another cause.
- Server-side damage, armor mitigation, critical chance/multiplier, buffs/debuffs, rounding and randomization remain unknown.

**Implementation consequence:** parse outbound outer -45 as a one-byte command; parse inbound outer -45 as a separate subcommand family with entity ID/index and conditional payloads. Keep action-state/effect processing independent from HP/KI synchronization. Do not invent a damage formula or treat the local catalogue index as a permanent skill ID. Evidence REA #37 only.

## 73 source files inspected

- smali/a0/b.smali: outbound C0(byte) serializer.
- smali/a0/a.smali: inbound outer -45 dispatch and subcommands 0–8, 20 and 21.
- smali/b0/e.smali: G0, v0, h, i, and L0 action/effect consumers.
- smali/b0/l.smali: action descriptor array u1 and active entity lookup.
- smali/Z/N.smali, smali/Z/K.smali, smali/Z/M.smali: parent descriptors, nested options and action descriptors.


## 74. Combat impact delivery and deferred HP/KI application (REA #37)

### 74.1. A distinct impact packet family: outer -95 (0xA1)

The central inbound dispatcher a0/a.n(Y/a) maps outer -95 (0xA1) to pswitch_2b. This family has a signed-byte subcommand and manages per-entity action/effect objects in b0/e.F0 and b0/l.G1.

Confirmed subcommand 0:
- reads int32 entity ID, signed short field, and int64 value;
- creates a b0/u action/effect object;
- attaches it to the local entity's F0 field or to the matching remote entity;
- inserts the object into the global G1 collection.
The signed short and int64 constructor inputs are retained as object data; their exact semantic labels remain unknown.

Confirmed subcommand 1:
- reads int32 entity ID and signed byte index;
- resolves an existing b0/u object and links it to the addressed entity's F0 object using b0/u.h(b0/u).

Confirmed subcommand 2 — direct HP-impact path:
1. reads int32 source entity ID;
2. reads int32 target entity ID;
3. reads int64 amount A;
4. reads a second int64 value B (consumed in this branch but not used by the inspected calculation).
5. resolves source and target entities and uses the source entity's current F0 action/effect object.
6. If the F0 object is already in its active/ready state (Y=true), calls target b0/e.z(A, 0, false, true).
7. Otherwise stores A in the F0 object's E field and binds the target through b0/u.z(target), deferring the resource application until the effect object's animation/update reaches its completion path.

The target method b0/e.z(JJZZ) performs L = L - firstLong and K = K - secondLong, clamps negative values to zero, and updates local status/effect flags. Therefore, for this subcommand's ready path, the first int64 is demonstrably an HP decrement delivered by the server to the client. The second int64 is not used in this subcommand-2 calculation and must remain semantically unknown.

This is the strongest client-side evidence so far of an attack-impact result message. It carries both source and target entity IDs, and uses the source entity's attached F0 effect object, giving a per-entity temporal link between an action/effect and its impact. It does not carry a dedicated unique attack nonce or the nested skill-option key.

### 74.2. Deferred impact is synchronized with effect animation

b0/u.z(entity) marks the effect object active, binds the target entity, and sets its animation state. In b0/u.F(), when the animation reaches its terminal frame/state, the client calls target.z(E,F,false,true) using the stored E/F values. Thus some impact/resource changes are deliberately delayed until the corresponding client effect animation completes.

This is important for server emulation: the server message can arrive before the visual sequence ends. The client may stage the value and apply the resource change later; this is client presentation timing, not evidence that the server waits to calculate damage.

### 74.3. Additional effect-indexed resource messages: outer -10 and -11

The dispatcher maps:
- outer -10 (0xF6) to pswitch_58;
- outer -11 (0xF5) to pswitch_59.

Outer -10:
- reads an unsigned-byte index into b0/l.G1 (an active b0/u effect object);
- reads an int32 entity ID and resolves the target entity;
- reads an int64 value, computes target.L minus that value, and stores the result in the effect object's E field;
- attempts to read another int64 and, when successful, assigns it directly to target.K;
- if the effect is already active, applies the first value through target.z(value,0,false,true); otherwise binds the target to the effect object for deferred processing.
The delayed E-field path and immediate path do not use the first value identically; preserve the observed operations and do not assign a definitive field meaning to this packet until its state/timing behavior is fully reconciled.

Outer -11:
- reads an unsigned-byte index into b0/l.G1;
- clears local transient flags;
- reads an int64 first value and attempts a second int64 (the second read is optional under a guarded exception path);
- if the effect object is already active, applies both values to the local entity through z(first,second,false,true);
- otherwise stores both values in the effect object's E/F fields and later applies them at animation completion.
Because z subtracts both arguments from L and K, these values are HP/KI decrements in the immediate path. Their broader event semantics remain unknown.

### 74.4. What this adds to the five investigation questions

1. **Outbound command values:** still client-side command categories. The client serializer sends one byte only; static code cannot reveal authoritative server interpretation or server validation rules.
2. **Inbound state changes:** outer -45 remains action/animation-state synchronization. Outer -95 subcommand 2 is now confirmed as a source/target-linked impact path; outer -10/-11 are additional effect-indexed resource paths.
3. **Effects versus resource changes:** b0/u effect objects can stage resource values and apply them after animation completion. This is separate from outer -30 absolute HP/KI updates and outer -42 full stat snapshot.
4. **Shared identifiers:** outer -95 subcommand 2 links source ID + target ID to the source entity's active F0 object. Outer -10/-11 use an index into active G1 effect objects. These provide entity/effect association, but no unique skill ID or request nonce.
5. **Damage/defense/critical formula:** the client receives an impact value and subtracts it from HP/KI. The inspected b0/e.z method does not read Attack O, Armor P, Crit E, Crit Dame F, or Re.Dame D to calculate that value. Those attributes are received/displayed elsewhere; the damage formula remains outside the confirmed client calculation path.

### 74.5. Limits and implementation notes

- The outer -95 subcommand-2 first int64 is used as an HP decrement on the ready path. Do not infer the meaning of the second int64 merely because it is present.
- Deferred effect processing may change when the client applies the decrement; model it as staged client presentation state if reproducing exact timing.
- Outer -10 has a discrepancy between its immediate and deferred branches (raw first value versus a derived E value). Keep both branches as observed until a runtime trace or a broader caller analysis resolves the intended semantics.
- Do not infer the server's damage formula, armor mitigation, critical roll, or anti-cheat checks from client code.
- Evidence is REA #37 only; REA #38 has not been source-level cross-checked for these findings.

## 74 source files inspected

- smali/a0/a.smali: central inbound dispatcher, outer -95 subcommand family, outer -10 and -11 handlers.
- smali/b0/e.smali: z(JJZZ) resource decrement and effect-state consumers.
- smali/b0/u.smali: h, z, and F methods; effect linking, target binding, and deferred application.
- smali/b0/l.smali: active entity lookup and G1 effect-object collection.


## 75. Outer -9 effect-progress/state update and feedback branches (REA #37)

### 75.1. Dispatcher identity and wire layout

The central inbound dispatcher `a0/a.n(Y/a)` maps outer ID **-9 (0xF7)** to `:pswitch_57` in the packed-switch range beginning at -13. This is adjacent to the already documented outer -10 and -11 handlers, but it is a separate packet with its own layout.

The handler reads, in order:

1. unsigned byte: index into `b0/l.G1`, resolved as a `b0/u` effect/action object;
2. signed int64: assigned to that object's `h` field;
3. immediately calls `b0/u.E()` to recompute its progress/display state;
4. signed int64: a second control/value field;
5. boolean;
6. signed byte, unless the second int64 equals 1, in which case the handler closes/releases the message and returns before reading the boolean and byte.

The object lookup is guarded: an invalid index or lookup exception yields a null object, and the remaining branch is skipped. Preserve the unsigned index, both 64-bit widths, the early-return condition, and the conditional tail.

### 75.2. First int64 drives a normalized progress value

`b0/u.E()` computes:

`f0 = (h * 100) / i`

using integer long arithmetic, stores the result in `f0`, and resets `i0` to zero. If the computed percentage is at least 100, it copies the value to `g0`. It selects one of three cached UI resources based on the percentage:

- below 30: `b0/l.N2`;
- 30 through 59: `b0/l.O2`;
- 60 or above: `b0/l.Q2`.

This confirms that the first int64 feeds a percentage/progress display relative to the object's existing `i` value. The exact real-world quantity represented by `h/i` (cast duration, charge, cooldown, transfer, or another progress metric) is not established by this consumer alone. Do not rename it as a particular gameplay timer without more evidence.

### 75.3. Second int64 and conditional feedback

After updating the progress fields, the handler compares the second int64 with 1:

- exactly 1: returns immediately; no boolean or trailing signed byte is read;
- greater than 1: invokes `b0/u.B()` before reading the remaining fields;
- otherwise: continues without that call.

Then it reads a boolean and a signed byte. If the boolean is true, the client builds a string from a fixed prefix plus the second int64 and calls `b0/l.J0(...)`, using the object's `j` position and values derived from `g()-f()`; the signed byte is supplied as a display/style argument to a new `m/e` record when it is not -1. If the boolean is false:

- when the second int64 equals the handler's zero sentinel, the object restores `j/k` from its saved `r/s` coordinates and emits localized text `Z/Y.v2` through `J0`;
- when the second int64 is greater than 1, it builds the prefixed numeric string and emits another `J0` notification using a different style argument;
- other values do not enter those notification branches.

The signed byte value -1 suppresses creation of the additional `m/e` record. Its positive values are passed through to that record; their exact labels/semantics are not inferred.

### 75.4. What `b0/u.B()` changes

`B()` checks whether the object's `h` field is positive and its `n` state is neither 3 nor 7. If so, it changes `v` to 4 and `n` to 7, then consults the active `Z/x` descriptor. Under an additional descriptor-byte and proximity check, it can adjust the object's `j` coordinate by `l * 10`. This is a state/position transition on the effect/action object; it is not an HP/KI calculation.

### 75.5. Relationship to outer -95, -10 and -11

The four nearby handlers operate on the same `b0/l.G1` collection but perform different jobs:

- **-9 (0xF7):** updates an effect object's progress value and associated state/feedback.
- **-10 (0xF6):** addresses an effect object plus an entity ID and resource values; has the immediate/deferred discrepancy documented in section 74.
- **-11 (0xF5):** addresses an effect object and applies/stages two int64 resource decrements.
- **-95 (0xA1):** creates/links per-entity effect objects and, in subcommand 2, delivers the source/target-linked impact.

Shared use of the effect registry does not make these packets interchangeable. Keep separate parsers and preserve each handler's exact order and conditions.

### 75.6. Limits and implementation notes

- The first int64 is confirmed to feed a percentage calculation `h*100/i`; the semantic unit and denominator source remain unknown.
- The second int64 is a branch selector/value used for early return, state transition and feedback text; do not call it a damage amount.
- The trailing boolean and signed byte are conditional on the second int64 not being 1.
- The packet does not read Attack, Armor, Crit, Crit Dame or Re.Dame and does not calculate damage.
- Evidence is REA #37 decoded Smali only. REA #38 has not been source-level cross-checked for this handler.

## 75 source files inspected

- `smali/a0/a.smali`: central dispatcher and `:pswitch_57` outer -9 handler.
- `smali/b0/u.smali`: fields `h/i/f0/g0/i0/n/v/j/k/r/s`, methods `E()` and `B()`.
- `smali/b0/l.smali`: `G1` effect registry and `J0(...)` feedback helper.
- `smali/m/e.smali`: auxiliary feedback record created from the trailing signed byte.


## 76. Adjacent effect-registry updates: outer -13 initialization and outer -8 entity fields (REA #37)

### 76.1. Outer -13 (0xF3): indexed effect-object reset/progress initialization

The dispatcher maps outer ID **-13 (0xF3)** to `:pswitch_5b`. This branch addresses the active `b0/l.G1` collection and first reads an unsigned-byte index. It validates the index against the vector's current size before accessing the object; invalid indices close/release the message and return.

For a valid `b0/u` object, the handler reads and applies:

1. signed byte -> `G` (stored as an int field);
2. signed byte -> `H`;
3. if `H != 0`, obtains a random value through `b0/C.j(0,3)` and stores it in `X`;
4. restores `j) and `k) from saved `r) and `s) coordinates;
5. sets `n = 5`;
6. clears `l0`;
7. reads one signed int64 and assigns the same value to both `h) and `i);
8. calls `E()` to recompute the progress percentage and associated display resource;
9. calls `m/o.c(...)` with the object's current `j/k) coordinates and mode argument 1 to enqueue a separate `m/o` visual/UI record. The first selector argument is passed from the handler's local state and is not assigned a semantic name here.

Because `h) and `i) are set equal before `E()`, a nonzero value produces a 100-percent ratio in that immediate calculation. The exact gameplay meaning of `G), `H), `X), and the reset state `n=5) is not established. This branch is best described as an indexed effect-object reset/reinitialization with a progress/UI refresh, not as a damage or heal packet.

### 76.2. Outer -8 (0xF8): entity-addressed byte and two-short update

The dispatcher maps outer ID **-8 (0xF8)** to `:pswitch_56`. Its payload is:

1. signed int32 entity ID;
2. signed byte, stored directly in entity field `A0`;
3. signed short;
4. signed short.

The handler resolves the entity through `b0/l.D(id)`. If no entity exists, it closes/releases the message and returns without reading the remaining fields. If the entity exists, it stores the byte and passes the two shorts to `b0/e.j1(short,short)`, which only assigns them to fields `h3` and `i3`.

The inspected `j1` method performs no arithmetic, validation, or resource change. Other consumers read `h3/i3` in entity code, but their complete presentation/gameplay meaning has not yet been established. Likewise, `A0` is confirmed as a server-updated byte field, not yet safely named as a direction, status, or action code.

### 76.3. Relationship to the -9/-10/-11/-95 family

These findings extend the effect/entity synchronization picture without collapsing distinct responsibilities:

- outer -13 resets selected fields and progress state on an indexed `b0/u` object;
- outer -9 updates its progress value and conditional feedback branches (section 75);
- outer -10/-11 deliver effect-indexed resource changes (section 74);
- outer -95 links effect objects to entities and carries the source/target impact path (section 74);
- outer -8 updates a byte and two short fields on an entity selected by int32 ID.

The common use of `b0/u` or entity objects does not establish that these packets belong to one indivisible transaction. Keep them as independent inbound message types.

### 76.4. Limits and implementation notes

- Preserve outer -13's unsigned vector index, signed-byte fields, conditional randomization, coordinate restore, state assignments, int64 duplication into `h/i`, and the subsequent progress/UI call.
- Preserve outer -8's entity lookup before reading the remaining fields; if the ID is unknown, the client returns early.
- Do not infer the meanings of `A0), `G), `H), `X), `h3), or `i3` from their field names.
- Neither branch reads Attack, Armor, Crit, Crit Dame, Re.Dame, HP or KI, nor calculates damage.
- Evidence is REA #37 decoded Smali only; REA #38 has not been source-level cross-checked for these branches.

## 76 source files inspected

- `smali/a0/a.smali`: dispatcher mappings and `:pswitch_5b` / `:pswitch_56`.
- `smali/b0/u.smali`: effect-object fields and progress method `E()`.
- `smali/b0/e.smali`: `j1(short,short)` and entity fields `A0/h3/i3`.
- `smali/m/o.smali`: visual/UI record factory `c(IIII)`.


## 77. Outer -12: effect termination, numeric feedback, and transient Z/m scene records (REA #37)

### 77.1. Packet identity and initial guard

The central dispatcher maps outer ID **-12 (0xF4)** to `:pswitch_5a`. The handler:

1. reads an unsigned byte and uses it as an index into `b0/l.G1`;
2. catches lookup/index exceptions and treats the result as null;
3. proceeds only if an object was found and its `n` field is nonzero;
4. calls `b0/u.C()` before parsing the remaining payload.

`C()` changes the selected effect object as follows: sets `l0=true`, clears `h) to zero, sets `n=1`, sets `o=-3`, sets `p=-l`, and sets `q=0`. It does not modify HP or KI.

### 77.2. Numeric feedback and counted visual records

After the effect-object state change, the handler reads:

- one signed int64 value;
- one boolean;
- one signed byte count N;
- for each loop iteration while index < N:
  - four signed shorts;
  - one signed int32.

For the int64 value, the client constructs a prefixed numeric string and calls `b0/l.J0(...)` at coordinates derived from the selected effect object's `j/k/u) fields. The boolean selects one of two display-style arguments. This is presentation feedback; the int64 is not passed to the HP/KI decrement method.

For each counted record, it creates a `Z/m` object using the four shorts together with the selected effect object's current coordinates, then assigns the trailing int32 to `Z/m.g`. Each object is appended to the separate global `b0/l.E1` collection.

The count is read with `readByte()`, so it is signed. A negative count results in zero loop iterations in the inspected Java-style comparison. Preserve that signedness rather than silently treating it as unsigned.

### 77.3. Z/m is a separate transient world-object type

The `Z/m` class is not the same registry as the `b0/u` effect/action objects in `G1`:

- new `Z/m` records are stored in `b0/l.E1`;
- the world update loop iterates E1 and calls `Z/m.i()`;
- the world draw loop iterates E1 and calls `Z/m.h(renderer)`;
- the renderer uses the `Z/q` definition resolved by the constructor and draws at the object's current `a/b) coordinates;
- one constructor initializes a 120-step angular/sample structure when the relevant rendering mode is enabled, using sine/cosine-derived arrays around a stored center. This confirms animated geometric rendering behavior, but not a specific gameplay label such as projectile, hitbox, explosion, or area-of-effect.

The packet therefore creates transient rendered world records associated with the selected effect object, but the exact game meaning of each record remains unknown.

### 77.4. Local proximity side effect

For each newly created `Z/m`, the handler compares two of its stored coordinate fields against the local player's current `p/q) coordinates using absolute-difference checks. When both checks pass the inspected threshold, it clears the local player's `I0` entity reference.

This is a client-side proximity-triggered state change associated with the new `Z/m` record. The exact threshold constant and semantic role of `I0` are not yet established; do not describe it as a confirmed collision, hit, stun, or damage event.

### 77.5. Relationship to the effect-object family

The nearby effect handlers now have distinct observed roles:

| Outer ID | Confirmed client-side role |
|---|---|
| -13 (0xF3) | Reinitialize selected `b0/u` fields and progress state |
| -12 (0xF4) | Change selected `b0/u` state, show numeric feedback, create counted `Z/m` world records |
| -11 (0xF5) | Apply or stage two int64 resource decrements through an indexed effect object |
| -10 (0xF6) | Apply/stage entity-addressed resource values through an indexed effect object |
| -9 (0xF7) | Update progress percentage and conditional state/feedback |
| -8 (0xF8) | Update an entity byte and two short fields |
| -95 (0xA1) | Create/link effect objects and deliver source/target-linked impact |

The table is a client-side classification, not a claim that the server treats these as one transaction or that every visual record corresponds to damage.

### 77.6. Limits and implementation notes

- Preserve the initial unsigned effect index and the `n != 0` guard before consuming the rest of the payload.
- Preserve the signed-byte record count and the exact per-record sequence of four signed shorts followed by int32.
- Keep `G1` and `E1` as separate registries with separate update/draw lifecycles.
- The proximity side effect clears `I0`; its gameplay meaning remains unknown.
- The int64 used for feedback is not shown to be a damage amount.
- Evidence is REA #37 decoded Smali only; REA #38 has not been source-level cross-checked for this branch.

## 77 source files inspected

- `smali/a0/a.smali`: dispatcher and `:pswitch_5a` outer -12 handler.
- `smali/b0/u.smali`: `C()` state reset and effect object fields.
- `smali/Z/m.smali`: constructors, animated geometry, renderer `h()`, and update `i()`.
- `smali/b0/l.smali`: separate `G1` and `E1` registries and world update/draw loops.
- `smali/b0/e.smali`: local-player `I0` reference and entity coordinates.


## 78. Outer -7: entity movement waypoint queue and snap threshold (REA #37)

### 78.1. Packet layout and entity lookup

The dispatcher maps outer ID **-7 (0xF9)** to `:pswitch_55`. The handler first reads a signed int32 entity ID, then scans the active entity registry `b0/l.D1` for a matching `b0/e.y`. Only after a matching entity is found does it read two signed shorts and call:

`entity.Z(x, y, 0)`

If the entity is not found, the loop finishes without reading those two shorts. This conditional consumption is part of the observed handler and must not be silently rewritten as an unconditional fixed-size parser without accounting for message framing.

### 78.2. Z(x,y,0) is not a simple coordinate assignment

The shared `b0/e.Z(int,int,int)` method uses its third argument to select behavior. With the packet's value 0, it compares the requested position with the entity's current `p/q`:

- if absolute horizontal difference is at most 100 and absolute vertical difference is at most 300, it creates a `Z/y` waypoint containing the target x/y and a movement-direction/state code, appends it to the entity's `F1` waypoint queue, preserves the previous movement state in `d3` when needed, sets `w=6`, and resets `v=0`;
- if either difference exceeds its threshold, it snaps the entity to the new position: saves old `p/q` into `g/h`, sets `i=10`, assigns new `p/q`, clears the `F1` queue and `N1` waypoint reference, sets `w=6`, resets `v=0`, and sets `g0=25`.

For the queued path, the direction/state code is selected from the sign/zero status of the vertical delta and whether both deltas are zero. The exact animation meaning of each numeric code is not assigned here.

### 78.3. Relation to outer -3 movement

Section 35 already identified outer -3 as an entity-ID + two-short movement message that also calls `Z(x,y,0)`. Outer -7 reaches the same movement method through a scan of `D1`, while the earlier outer -3 path uses the entity lookup helper. Both therefore feed the same client-side waypoint-or-snap logic, but their wire IDs and lookup paths remain distinct.

This establishes that ordinary movement updates are not necessarily immediate coordinate overwrites: within the thresholds, the client queues a waypoint and lets the entity movement/update loop interpolate toward it. Large displacements take the snap/reset branch.

### 78.4. Implementation notes and limits

- Preserve outer -7's signed int32 ID and signed-short coordinate fields.
- Preserve the lookup-before-coordinate-read behavior observed in this handler.
- Reuse the same movement semantics as `Z(x,y,0)` when emulating the client-facing state update, but keep outer -7 and outer -3 as distinct packet IDs.
- The thresholds 100 and 300 are client movement-path thresholds, not proven server anti-cheat limits or world bounds.
- Evidence is REA #37 decoded Smali only; REA #38 has not been source-level cross-checked for this branch.

## 78 source files inspected

- `smali/a0/a.smali`: dispatcher and `:pswitch_55` outer -7 handler.
- `smali/b0/e.smali`: `Z(int,int,int)` waypoint/snap logic and entity movement fields.
- `smali/b0/l.smali`: active entity registry `D1`.
- `smali/Z/y.smali`: waypoint record structure.


## 79. Outer -6: entity removal with conditional visual effect and retention flag (REA #37)

### 79.1. Packet layout and lookup

The inbound dispatcher a0/a.n(Y/a) maps outer ID **-6 (0xFA)** to :pswitch_54. The branch reads exactly one signed int32: the entity ID. It then scans the active entity registry b0/l.D1 for an entry whose b0/e.y matches that ID.

No additional payload fields are read in this branch. If the ID is not found, the scan completes and the handler exits without changing the registry.

### 79.2. Conditional visual/removal behavior

For the matching entity, the handler evaluates two independent boolean fields:

- If R0 == false and f == false, it creates an m/o visual record at the entity's current p/q coordinates using m/o.c(7, p, q, 1).
- Independently, if f == false, it removes the entity from D1.
- If f == true, the entity is retained in D1; no removal occurs in this branch.
- If R0 == true while f == false, the entity is removed but the visual record is not created.

Thus R0 gates the visual effect, while f gates registry removal/retention. The code does not establish the semantic names of either flag.

### 79.3. What the visual record contains

m/o.c(7,p,q,1) creates an m/o object, resolves its visual resource from b0/l.y1[7-1], stores the supplied coordinates in its position fields, stores the final argument as a short mode value, and appends the object to m/d.b.

This is a different collection from both active entities D1 and the transient Z/m scene records in E1. The visual record is queued independently; do not model it as an entity or as the Z/m packet family.

### 79.4. Relation to other entity lifecycle messages

The inspected client now has at least two inbound entity-removal-shaped messages in different dispatcher paths:

- outer -6 (0xFA) in a0/a.n: reads entity ID, conditionally creates an m/o visual record, then removes from D1 unless f is true;
- outer -4 (0xFC) in the previously documented entity lifecycle path: performs its own ID lookup/removal and may apply a transition/removal effect under different flag conditions.

These are distinct packet IDs and handler implementations. Their coexistence must be preserved in a compatible parser; do not collapse them into one removal schema without tracing the caller/connection context and all flag states.

Outer -5 (0xFB) remains the entity-registration handler documented earlier, and outer -7 (0xF9) is the movement waypoint/snap handler in section 78.

### 79.5. Limits and implementation notes

- Preserve the one-int32 payload and the lookup by entity ID in D1.
- Preserve the order and independence of the R0 visual gate and f removal/retention gate.
- Do not infer that R0 means invisible, dead, local, or protected; do not infer that f means persistent or summoned from this branch alone.
- The visual selector 7 is an index into b0/l.y1, not a network sprite ID.
- Evidence is REA #37 decoded Smali only; REA #38 has not been source-level cross-checked for this branch.

## 79 source files inspected

- smali/a0/a.smali: dispatcher and :pswitch_54 outer -6 handler.
- smali/m/o.smali: c(IIII) visual-record factory and m/d.b insertion.
- smali/b0/e.smali: entity fields y/p/q/R0/f.
- smali/b0/l.smali: active entity registry D1 and visual resource table y1.


### 80. Entidad: procedencia de R0/f, evento outer -65 y ciclo de vida de m/o (REA #37)

#### 80.1. Procedencia y mutabilidad de los dos booleanos

- En el parser compartido `a0/a.p(Lb0/e;LY/a;)Z`, usado por el registro de entidad outer -5, `R0` se lee directamente del flujo con `DataInputStream.readBoolean()` y se asigna a `b0/e.R0`. En el conjunto Smali REA #37 examinado, esa es la única escritura localizada de `R0`; los demás usos encontrados son lecturas.
- `f` no forma parte del cuerpo común de registro. La única escritura localizada de `b0/e.f` es una asignación a `true` dentro del handler outer -65 (0xBF), después de buscar una entidad por ID en `b0/l.D1`.
- En outer -65, el cliente lee un int32 de ID y un byte de subtipo. Si el ID corresponde a la entidad singleton local, sigue una rama de estado/transición propia. Si corresponde a otra entidad de D1, solo los subtipos 0, 1 y 3 entran en la rama que marca `f=true` y crea un objeto `Z/V` con datos de esa entidad. La rama de subtipo 1 toma además un valor de `entity.z`; para los demás usa el subtipo recibido como parámetro.
- No se encontró una escritura que vuelva a poner `f=false` en la clase/árbol Smali analizado. Por tanto, en esta implementación es un indicador activado en esa ruta y aparentemente persistente durante la vida del objeto; la eliminación/recreación de la entidad puede reinicializarlo al construir un objeto nuevo. No asignar nombres semánticos como «protegido», «invocado» o «permanente» sin evidencia adicional.

#### 80.2. Efecto observable de R0 y f en la eliminación outer -6

- El handler outer -6 (0xFA) ya documentado consulta ambos campos de manera independiente: crea el efecto selector 7 solo si `R0=false && f=false`; elimina el elemento de D1 solo si `f=false`.
- Consecuencia demostrable: `R0` suprime la creación del efecto de desaparición, pero no impide por sí solo la eliminación; `f` suprime la eliminación y, por la misma condición compuesta, también evita el efecto selector 7.
- La ruta outer -65 puede, por tanto, cambiar el resultado de una futura eliminación outer -6 al activar `f`. Esto establece una relación funcional entre ambos mensajes, pero no demuestra por qué el servidor activa esa condición ni cuál es el significado de juego de la entidad retenida.
- `R0` se inicializa desde el registro outer -5; `f` se activa en la ruta outer -65. No son dos nombres para la misma propiedad ni proceden del mismo campo del paquete.

#### 80.3. Relación entre outer -5, -7, -6 y -4

- Outer -5 (0xFB) crea/registra la entidad y parsea su cuerpo compartido, incluido `R0`.
- Outer -7 (0xF9) busca una entidad por ID y actualiza su movimiento mediante `Z(x,y,0)`; la misma rutina decide entre waypoint interpolado y actualización/salto de coordenadas según los umbrales ya documentados.
- Outer -6 (0xFA) aplica las condiciones de efecto y eliminación/retención descritas arriba.
- Outer -4 (0xFC) sigue siendo un handler separado, con su propia búsqueda y reglas de retirada/transición ya documentadas. La evidencia examinada todavía no establece una secuencia obligatoria entre -4 y -6, ni que uno sea sustituto del otro. El parser compatible debe conservar ambos IDs y sus formatos/efectos separados.
- Secuencia de estado posible, no garantizada: alta por -5 → movimiento por -7 → marca de retención por -65 → intento de retirada por -6. Es un encadenamiento que el cliente permite, no una secuencia de servidor observada en tráfico.

#### 80.4. Ciclo de vida visual de m/o

- `m/o` es una implementación concreta de registro visual que entra en la colección global `Lm/d;.b`. Su factory `c(int selector,int x,int y,int repeat)` resuelve `selector-1` en `b0/l.y1`, guarda coordenadas y convierte `repeat` a short. En la eliminación outer -6 se llama con selector 7, coordenadas actuales de la entidad y repeat 1.
- El objeto conserva un índice de frame `h`, un contador short `m` y la referencia a la secuencia de sprites `g.a` (array de `Z/e`). En cada avance `b()` incrementa el frame. Al llegar al final de la secuencia decrementa `m`: si queda en cero o menos se elimina de `m/d.b`; si quedan repeticiones, reinicia el índice a cero.
- El método de dibujo `a(renderer)` selecciona el frame actual, usa offsets y dimensiones del descriptor `Z/e`, comprueba si la posición está dentro del área visible y llama al helper de dibujo `h0/h.b(...)`. No es un sprite fijo: es una secuencia animada con contador de repeticiones.
- Los registros m/o pueden estar anclados a distintas fuentes: la factory `c` guarda una posición fija; `d(int,entity,int)` guarda una referencia a entidad y actualiza x/y desde `entity.p/q` durante el render; `f(int,b0/u)` hace lo mismo desde las coordenadas del objeto de escena; `g(int,x,y,n)` crea otra variante posicional con parámetro adicional. No mezclar estos constructores ni atribuir a todos la semántica del efecto selector 7.
- El ciclo de escena de `b0/l` recorre `m/d.b` y llama a `a(renderer)` para dibujar sus miembros; el ciclo de actualización recorre las colecciones de efectos y llama a `b()`. Hay varias colecciones hermanas (`a` a `f`), así que `m/d.b` es solo una de ellas.
- Los nombres y significado visual de los recursos `b0/l.y1[selector-1]` siguen sin estar identificados. El selector 7 es un índice de tabla local, no un ID de sprite transmitido por la red.

#### 80.5. Límites y pendientes

- No se ha demostrado el significado de R0 ni de f en términos de gameplay; solo su procedencia y efectos en el cliente.
- No se ha establecido la relación temporal/causal entre outer -4 y outer -6 más allá de que son handlers distintos.
- No se ha identificado visualmente el recurso selector 7 ni el momento exacto en que el servidor envía outer -65 en una sesión real.
- Evidencia: Smali decodificado REA #37. REA #38 no se ha contrastado a nivel de código fuente para estos hallazgos.

## 80 source files inspected

- smali/a0/a.smali: parser compartido `p(Lb0/e;LY/a;)`, handler outer -65 y handler outer -6.
- smali/m/o.smali: factories `c/d/f/g`, avance de frame y dibujo de m/o.
- smali/b0/l.smali: ciclos de actualización/render y colecciones de efectos.
- smali/b0/e.smali: usos de `R0` y `f` en el ciclo de entidad.


### 81. Outer -65: subtipos, bandera R0 en colisiones/render y formato local NR_effect (REA #37)

#### 81.1. Estructura exacta de outer -65 (0xBF)

- Handler `:pswitch_4a` lee un int32 de ID de entidad y un signed byte de subtipo. Si el subtipo es 0, termina sin ejecutar la rama de estado descrita abajo.
- Para la entidad singleton local (ID igual a `b0/e.a0().y`): establece `a0/a.d=true`, `b0/l.z1=500`, limpia `b0/l.J().b` y procesa los subtipos 0, 1, 2 y 3 mediante ramas diferenciadas.
- En la rama local, subtipos 0, 1 y 3 crean un registro `Z/V` con posición actual de la entidad y datos de apariencia/estado. Subtipo 1 toma `entity.z` como parámetro específico; los otros usan el subtipo recibido. Subtipo 2 llama a `entity.I()`.
- Para entidades no locales, busca por ID en `b0/l.D(id)`. Subtipos 0, 1 y 3 activan `entity.f=true` y crean un `Z/V` ligado al ID; subtipo 1 sustituye el parámetro por `entity.z`. Subtipo 2 llama a `entity.I()`. Otros subtipos no ejecutan esas acciones.
- `entity.I()` establece `U1=true` y crea un `m/e` visual en la posición de la entidad (x=p, y=q+25), con parámetros constantes 0x6b, 3, 15 y 1. No modifica `f` ni `R0`.
- Por tanto, -65 no es simplemente un «paquete de retención»: es un evento de entidad con ramas según ID local/remoto y subtipo. La activación de `f` es solo una de sus consecuencias en subtipos concretos para entidades no locales.

#### 81.2. Usos adicionales confirmados de R0

- La rutina estática `b0/e.K(entity)` excluye del test rectangular de proximidad a entidades cuyo estado `w != 15` y `R0=true`. Para `R0=false`, la entidad puede satisfacer la prueba de límites X/Y y devolver true.
- `b0/e.A()` realiza una búsqueda de entidades en D1 y también excluye registros con `w==15` o `R0=true` antes de comprobar solapamiento de rectángulos. Es evidencia adicional de que R0 modifica la elegibilidad en pruebas de interacción/colisión por proximidad.
- En `b0/e.c0(renderer)`, R0 selecciona una rama especial de presentación: si además `f0=false`, se usa un ángulo fijo de 360° en el cálculo de orientación; otras condiciones usan la orientación normal o una ruta distinta. No equivale a «no dibujar».
- En `b0/e.g0(renderer)`, R0 también selecciona una ruta de renderizado separada, con lógica adicional dependiente de `f0` y del contador global de frames. Esto confirma tratamiento visual especial, pero no identifica por sí solo si la entidad es invisible, fantasma, efecto, jugador u otra clase.
- Otros métodos de `t0()` usan R0 como condición al elegir objetivos/acciones de entidad; en las ramas observadas se excluyen entidades R0 salvo estado w=15. Mantener el significado como «flag de tratamiento especial» hasta encontrar el origen funcional/documentación de la propiedad.
- Conclusión prudente: R0 influye en elegibilidad de proximidad/interacción, orientación y ruta de dibujo, además de su papel en -6. No asignar una semántica de juego concreta todavía.

#### 81.3. Tabla local NR_effect y composición de frames

- La tabla `b0/l.y1` se carga desde el recurso local persistido `NR_effect` mediante `DataInputStream`. El loader lee un signed short de cantidad de entradas y crea un array de `La0/b` de esa longitud.
- Por cada entrada: consume un signed short (no se guarda en el objeto en este loader), lee un signed byte de cantidad de frames y crea un array `Z/e[]`.
- Por cada frame lee: signed short `Z/e.c`, signed byte `Z/e.a`, signed byte `Z/e.b`. El short se usa como recurso/frame key en el renderizador; los bytes se suman a las coordenadas base como offsets X/Y. El nombre semántico exacto del short y offsets no está definido por el código.
- Las factories de `m/o` reciben un selector basado en uno (restan 1 y acceden a `b0/l.y1[selector-1]`). Así, el selector 7 de outer -6 apunta a la séptima entrada de la tabla local, no al séptimo frame ni a un ID de red.
- El primer short de cada entrada se consume pero no se conserva en `La0/b` en este loader; no utilizarlo como identificador de entrada sin evidencia adicional.
- El objeto `m/o` avanza por `Z/e[]`; cada frame suma sus offsets a la posición base, comprueba visibilidad en pantalla y llama al helper de dibujo con la clave de recurso y los parámetros de render. El contador `m` controla repeticiones; al agotarse la secuencia se decrementa y el objeto se elimina de `m/d.b` al llegar a cero, o reinicia el índice de frame si quedan repeticiones.
- El paquete de recursos se carga desde el flujo de recursos del cliente y se guarda como `NR_effect`; no se ha recuperado una tabla decodificada completa con valores reales para etiquetar visualmente las entradas. El análisis de estructura es estático y no presupone nombres de efectos.

#### 81.4. Límites

- No se ha identificado el significado de juego de cada subtipo -65 ni el motivo servidor de activar cada rama.
- R0 tiene efectos verificables en colisión/proximidad y render, pero no se conoce su etiqueta funcional.
- La tabla NR_effect se ha descrito por estructura; los recursos reales y el aspecto de la entrada 7 siguen pendientes.
- Evidencia REA #37 Smali. No hay cross-check de código fuente REA #38 para estos detalles.

## 81 source files inspected

- smali/a0/a.smali: handler `:pswitch_4a` outer -65 y carga/guardado del recurso NR_effect.
- smali/b0/e.smali: métodos `K`, `A`, `c0`, `g0`, `I` y usos de R0/U1.
- smali/b0/l.smali: loader NR_effect y tabla `y1`.
- smali/m/o.smali: factories, avance y dibujo de animaciones.
- smali/Z/e.smali: estructura de descriptor de frame.
- smali/Z/V.smali: ciclo de vida de registros asociados al evento -65.


### 82. Corrección: outer -4 es una actualización de entidad, no una retirada (REA #37)

#### 82.1. Corrección explícita de la clasificación anterior

- La clasificación previa de outer -4 como una ruta de retirada/eliminación de entidad fue incorrecta. Al seguir el dispatch real de `a0/a.n(Y/a)`, el ID `-4` (0xFC) entra en `:cond_16f` y no elimina elementos de `b0/l.D1`.
- La ruta de retirada real documentada aquí es outer -6 (0xFA); outer -4 debe mantenerse como actualización/estado de entidad independiente. No inferir que -4 y -6 son dos variantes de despawn.

#### 82.2. Formato y parser de outer -4

1. Lee signed int32 entity ID y resuelve con `b0/l.D(id)`. Si no existe, cierra el mensaje y retorna sin consumir el resto.
2. Lee la posición actual de la entidad `p/q`, consulta `b0/J.q(p,q)` y comprueba el bit `0x02` del valor de celda.
3. Lee unsigned byte como índice en `b0/l.u1:[Z/M]`; llama `entity.G0(definition,0)` si el bit 0x02 está presente, o `entity.G0(definition,1)` si no está. Es una selección de definición/variante dependiente del flag de celda; el significado de gameplay de `Z/M` y de los modos 0/1 no está demostrado.
4. Lee signed byte N, crea `entity.L0:[b0/u]` de tamaño N y, por cada elemento, lee signed byte index en `b0/l.G1` y guarda la referencia al objeto `b0/u` correspondiente.
5. Para el primer objeto L0[0], compara la coordenada horizontal de la entidad `p` con `b0/u.j`: asigna `entity.x=1` si p<=j; en caso contrario asigna -1. Si no hay elementos, este cálculo no se ejecuta.
6. Limpia `entity.I0`, asigna `entity.E0=L0[0]` (el código presupone/consume el primer elemento en esta rama) y comienza a leer hasta diez int32 adicionales como IDs de otras entidades.
7. Cada ID adicional se resuelve como singleton local si coincide con `b0/e.a0().y`, o mediante `b0/l.D(id)` para el resto. Se guardan temporalmente en un array de diez referencias. La lectura está protegida por catch: si termina antes por excepción, conserva el número de elementos leídos.
8. Si se leyó al menos una referencia, crea `entity.M0` con el tamaño real leído, copia esas referencias y asigna la primera a `entity.I0`; en ese caso limpia `entity.E0`. Esto establece una selección alternativa entre referencia principal a un objeto de escena (`E0`) y una lista de entidades relacionadas (`M0/I0`).

#### 82.3. Qué puede afirmarse sobre su función

- Outer -4 actualiza en una entidad existente una definición/variante `Z/M`, una lista de referencias a objetos `b0/u` y opcionalmente una lista de referencias a otras entidades.
- La comparación de coordenadas determina una dirección/signo `x=1/-1` con respecto al primer objeto de escena; no es una operación de movimiento ni una eliminación.
- `G0(Z/M,mode)` es una rutina de aplicación/actualización de estado de la entidad. Su lógica interna es compleja y depende de otros estados y referencias (E0, I0, M0, p0, f0); no etiquetar todavía como montar/desmontar, equipo, mascota, transformación o formación sin terminar el análisis de sus efectos.
- El hecho de que use `b0/u` y referencias a otras entidades sugiere un estado relacional/adjunto, pero esa etiqueta es descriptiva y provisional, no un significado confirmado.
- Esta corrección sustituye la interpretación anterior de outer -4 en las secciones de ciclo de vida: conservar -4 como paquete de actualización relacional/visual de entidad; conservar -6 como retirada condicional.

#### 82.4. Evidencia y límites

- Smali: `a0/a.n(LY/a;)V`, rama `:cond_16f`; `b0/e.G0(LZ/M;I)V`; campos `L0/E0/I0/M0/x`; tablas `b0/l.u1` y `b0/l.G1`.
- La rama se identifica por el byte exterior `LY/a.a == -4`; sus lecturas son condicionales a que el ID exista en D1.
- Evidencia REA #37; no contrastada a nivel de código con REA #38.

## 82 source files inspected

- smali/a0/a.smali: dispatch de outer -4 y parser `:cond_16f`.
- smali/b0/e.smali: `G0(LZ/M;I)` y campos de relaciones/estado.
- smali/b0/l.smali: resolución D(id), tabla `u1` y registro `G1`.
- smali/b0/J.smali: consulta de flags de celda.
- smali/b0/u.smali: coordenada `j` de objeto de escena.


### 83. Efectos secundarios de f fuera del handler de retirada (REA #37)

#### 83.1. Comprobación Q() de zona/área

- `b0/e.Q()` devuelve booleano y primero evalúa una condición espacial del mapa; luego recorre `b0/J.y` (registros `Z/X`, límites rectangulares) para comprobar si la entidad cae dentro de una de esas regiones.
- Si `e=true` o `f=true`, la rutina salta la búsqueda de regiones y devuelve false. Por tanto, f excluye a la entidad de esta prueba de pertenencia/activación de región.
- Cuando f=false, el resultado depende de las coordenadas p/q, de los límites rectangulares de cada Z/X y de algunas condiciones del modo de mapa. No es un test de colisión física genérico; se trata de una consulta de región/área usada por lógica de juego.

#### 83.2. Acciones automáticas del jugador local

- `Z/v.f(renderer)` es una rutina estática llamada desde `g0/e`. Al principio comprueba el estado de la entidad local: si el singleton tiene `f=true` o `e=true`, retorna antes de ejecutar el resto de la lógica.
- Esto confirma que f también puede bloquear esta rutina de acción/selección automática del jugador local, además de excluir entidades marcadas de la consulta Q(). El propósito exacto de la rutina y la razón funcional del bloqueo siguen pendientes de mapear en sus callers.

#### 83.3. Lectura consolidada de f

- Escritura encontrada: outer -65, para entidad no local y subtipos 0, 1 o 3, establece f=true.
- Efectos observados: outer -6 conserva esa entidad; `b0/e.Q()` devuelve false sin evaluar regiones; la rutina `Z/v.f` se detiene si la entidad local tiene f=true.
- No se encontró escritura de vuelta a false en el código Smali completo recuperado. El objeto nuevo creado por outer -5 comienza con el valor por defecto de booleano false, salvo que otro constructor/estado externo lo modifique (no localizado).
- Estas consecuencias hacen que f sea un flag de exclusión/estado especial de entidad en varias rutas, pero todavía no revelan el nombre semántico correcto. No llamarlo «inmortal», «invulnerable» o «montura».

#### 83.4. Evidencia y límites

- Evidencia REA #37: Smali completo recuperado del artefacto `decoded-project-optimized.zip` (580 archivos), incluyendo `g0/e.smali` que no estaba en la extracción selectiva anterior.
- La asociación de `Z/v.f` con acción automática es descriptiva por el nombre del método/call site; el objetivo de juego exacto necesita seguirse desde `g0/e` y la lógica que habilita `Z/v.t/q`.

## 83 source files inspected

- smali/b0/e.smali: `Q()` y control de flujo por `e/f`.
- smali/Z/v.smali: `f(La0/b)` y guardas iniciales.
- smali/g0/e.smali: caller de `Z/v.f`.
- smali/b0/J.smali: colección de regiones `y` consultada por Q().


### 84. Profundización de outer -65, consulta Q() y corrección de caller Z/v.f (REA #37)

#### 84.1. Outer -65: ramas local y remota verificadas en Smali

- El parser lee ID int32 y subtipo signed byte. Para ID igual al singleton local, la ruta establece estado global `a0/a.d=true`, asigna `b0/l.z1=500` y limpia `b0/l.J().b` antes de procesar la rama de subtipo.
- Para la entidad local, subtipos 0, 1 y 3 crean `Z/V` con coordenadas p/q, e2 y x del singleton. Para subtipo 1, el último valor procede de `entity.z`; para los demás, del subtipo. Subtipo 2 llama a `entity.I()` y fija `b0/l.z1=50` antes de llamar a I según la rama observada.
- Para ID remoto, busca en D1. Subtipos 0, 1 y 3, si la entidad existe, fijan `f=true` y crean Z/V; subtipo 1 usa entity.z como parámetro final. Subtipo 2 llama a `entity.I()`. Los subtipos no incluidos no ejecutan esas acciones.
- Z/V se agrega a `Z/V.u`; para la rama remota, el parser también escribe el ID en `Z/V.g`. Por ello Z/V es un registro de evento/efecto asociado a una entidad, pero su etiqueta visible y propósito todavía no se conocen.
- `entity.I()` establece `U1=true` y agrega un `m/e` en la posición (p, q+25) con parámetros fijos (0x6b, 3, 15, 1). No escribe f ni R0.

#### 84.2. Consulta de región Q() y significado operacional de f

- `b0/e.Q()` primero consulta `b0/J.c()`. Si esa condición es verdadera y q está por debajo de `b0/J.d - 0x30`, retorna true inmediatamente.
- Si no toma esa salida temprana, Q() retorna false inmediatamente cuando `e=true` o `f=true`; si ambos son false, recorre la colección `b0/J.y` de `Z/X` y compara la posición de la entidad con los límites de cada región, con una rama especial según el modo/ID de mapa.
- Así, f no es una propiedad universal de «no interactuable»: bloquea esta consulta de pertenencia a región en la ruta normal, pero existe una salida temprana basada en el estado del mapa antes de evaluar e/f. Preservar el orden del parser/condiciones en cualquier implementación.

#### 84.3. Corrección sobre Z/v.f

- La inspección global de referencias en los 580 Smali recuperados no encontró ningún invoke a `LZ/v;->f(La0/b;)V`; el único resultado textual es su propia definición. Por tanto, la afirmación previa de que `g0/e` llama a esta rutina no está sustentada y se retira.
- La rutina Z/v.f sí contiene una guarda que consulta f/e del singleton local y varias condiciones de pantalla/temporización/estado, pero sin un caller confirmado no debe describirse como una acción automática activa del juego. Se mantiene como método definido cuyo punto de entrada no está localizado.
- El resultado verificable de f queda limitado a: escritura true en outer -65 para ciertas entidades remotas; retención en outer -6; exclusión de la ruta normal de Q(). No atribuir otras consecuencias hasta localizar un caller real.

#### 84.4. G0(Z/M,mode): alcance confirmado y límites

- `b0/e.G0(Z/M,mode)` inicia limpiando `L2`; retorna si `O3=true`. Para ciertas condiciones de estado local `f0` y tipo de definición `Z/N.a==9`, compara los contadores temporales L/M y puede retornar antes de alterar relaciones.
- Después evalúa relaciones existentes `E0` (objeto b0/u) e `I0` (otra entidad), invocando `L0()` para reajustarlas cuando faltan o cuando los estados de los objetos/entidades relacionados entran en valores concretos. Hay rutas de salida adicionales según tipo `Z/N.a`, estados de entidad y parámetros.
- Esto confirma que G0 es una rutina de aplicación/actualización de definición que depende de estado y relaciones existentes; no es una operación simple de asignación de sprite. No se asigna todavía semántica de montura, transformación, compañero o equipo.
- El mapeo completo de sus ramas y escrituras de E0/I0/M0/L0 queda como subinvestigación pendiente; esta sección registra solo lo que se puede afirmar sin interpretar los códigos numéricos.

#### 84.5. Evidencia y límites

- Evidencia REA #37: Smali decodificado completo bajo `/mnt/data/rea37/full/decoded/smali`.
- Se contrastaron el parser de outer -65, los métodos Q()/G0()/I() de b0/e, Z/v.f y las referencias estáticas al descriptor Z/v.f.
- No se ha contrastado esta rama a nivel de código con REA #38 ni con tráfico real.

## 84 source files inspected

- smali/a0/a.smali: parser outer -65 y asignación única localizada de f.
- smali/b0/e.smali: Q(), G0(), I() y campos relacionales.
- smali/Z/v.smali: cuerpo de f(La0/b) y búsqueda de callers.
- smali/b0/J.smali: regiones Z/X y condición de mapa.
- smali/Z/V.smali: registros creados por outer -65.


### 85. G0(Z/M,mode): temporizadores, ramas de habilidad/estado y efectos asociados (REA #37)

#### 85.1. Guardas y temporizador de estado

- `G0(definition,mode)` limpia primero `L2`; retorna si `O3=true`. No es una asignación directa de definición: aplica múltiples guardas antes y después de procesar el estado.
- Si `f0=true` y la definición actual `p0.a.a` tiene tipo `Z/N.a==9`, compara los contadores largos L y M/10; si L<=M/10 retorna sin continuar.
- Cuando `f0=true`, consulta relaciones E0/I0 y puede llamar a `L0()` para limpiar/reinicializar estados cuando faltan relaciones o los estados de E0/I0 entran en determinados valores. Para el tipo `Z/N.a==23`, hay guardas adicionales basadas en z3 y los estados de E0/I0.
- El método utiliza `System.currentTimeMillis()` y el timestamp `Z/K.f` para controlar intervalos según `Z/K.e`. Al cumplirse el intervalo actualiza `K` y decrementa `U0`; según `Z/N.d`, el decremento es 1, el valor `Z/K.i`, o `Z/K.i * N / 100`. El valor se limita a cero.
- Durante ese ciclo activa `b0/l.v0` y reinicia `b0/l.u0`. La función exacta de estos acumuladores globales no se ha identificado.

#### 85.2. Acciones diferenciadas por tipo Z/N.a

Cuando `f0=true`, G0 también toma ramas específicas por el tipo byte de la definición actual. Los efectos confirmados son:

| Z/N.a | Acción local observada |
|---:|---|
| 10, 11 | Llama al helper de conexión `C0(4)`. |
| 7 | Incrementa el contador de recurso/estado `LD/a.d(22,0.5)`. |
| 6 | Llama `C0(0)`, activa `b0/l.S` e incrementa `LD/a.d(21,0.5)`. |
| 8 | Alterna `Y0`; primera fase inicializa `h0/c` y llama `C0(1)`, fase siguiente llama `C0(3)` y limpia Y0. |
| 13 | Si v3!=0 limpia `b0/l.P` y retorna; si A2=true retorna; de lo contrario cierra `h0/c`, llama `C0(6)`, pone K2=0 y x3=true. |
| 4 | Cierra `h0/c`, llama `C0(7)` y ejecuta `h1(true)`. |
| 9 | Llama `C0(10)` y retorna. |
| 12 | Llama `C0(4)`. |
| 19 | Llama `C0(2)` y retorna. |

- Estos valores son tipos internos `Z/N.a`, no IDs de paquetes de red. `C0(byte)` es una llamada a un helper de conexión/acción, pero el formato de mensaje que emite cada valor aún no está reconstruido en esta extracción.

#### 85.3. Reasignación de definiciones y efectos especiales

- Después de las ramas anteriores, si el ID de la definición recibida está entre 0x80 y 0x86, G0 la sustituye por `b0/l.u1[id-0x41]`. Si existe I0, copia sus coordenadas p/q; si existe E0, copia sus coordenadas j/k; en ambos casos limpia N1. Después crea un efecto `m/o` selector 60 en la posición resultante y marca M3=true.
- Si el ID está entre 0x6B y 0x71, la definición se sustituye por `b0/l.u1[id-0x2C]` y se crea un `m/e` con tipo 23, posición derivada de p/q y b0/2, y parámetros constantes 3,2,1.
- Finalmente, llama a `v0(definition,mode)`, que guarda la definición en B2 y prepara C2/otros campos de estado a partir de sus parámetros. Este es el punto final de aplicación de la definición después de los remapeos y efectos.
- El método no demuestra por sí solo el significado visual/de juego de cada tipo Z/N ni de los IDs de definición; conservarlos como códigos opacos hasta encontrar las tablas y el render asociado.

#### 85.4. Límites

- Los argumentos de `C0(byte)` se registran como llamadas de acción, no como packet IDs: falta localizar la implementación exacta del helper y emparejar cada llamada con el serializador real.
- Los tipos 4,6,7,8,9,10,11,12,13,19 y 23 de Z/N son códigos internos; no se renombran como montura, transformación, habilidad, teleport, etc.
- Evidencia REA #37 Smali; no contrastada a nivel de código con REA #38.

## 85 source files inspected

- smali/b0/e.smali: `G0(LZ/M;I)`, `L0()` y `v0(LZ/M;I)`.
- smali/Z/K.smali y smali/Z/N.smali: campos de temporización y definición usados por G0.
- smali/b0/l.smali: tabla `u1` y acumuladores globales.
- smali/LD/a.smali: contadores locales consultados por ramas de tipos 6/7.


### 86. Ciclo de vida de b0/u: actualización, dibujo, progreso y vínculo con entidad (REA #37)

#### 86.1. Actualización periódica D() y progreso E()

- `b0/u.D()` retorna inmediatamente si `K=true`; de lo contrario llama primero a `e()` y luego evalúa flags de estado y el frame global `f0/a.M` para programar efectos auxiliares.
- Si `o0=true`, cada quinto frame global crea `m/o` selector 0x71 en las coordenadas j/k del objeto, con repetición 1.
- Si `p0=true`, cada décimo frame global crea un `m/e` en la posición del objeto. La rama construye un efecto con parámetros y coordenadas del objeto; su significado visual exacto no se etiqueta.
- La rutina de progreso `E()` calcula `f0 = (h*100)/i` con aritmética long entera, conserva `g0` al alcanzar 100 o más, reinicia `i0` y elige recurso de UI `h0` por umbral: N2 para menos de 30, O2 para 30–59 y Q2 para 60 o más.
- Es un porcentaje de progreso del objeto b0/u. No es HP ni energía: no se ha encontrado conexión de E() con atributos de combate.

#### 86.2. Dibujo v(renderer)

- `b0/u.v(renderer)` retorna si `j0=true`. Para objetos con `K=true`, dibuja una variante estática mediante descriptor `Z/x` + `m/f` o mediante `h0/h.b`, según flag `a`.
- En las demás ramas, el método evalúa flags R, n, coordenadas N/O y estado del mapa `b0/J`; selecciona diferentes rutas de dibujo, recortes y overlays usando las primitivas de `La0/b`.
- El objeto puede dibujarse usando su posición de escena j/k o coordenadas alternativas de render L/M, según estado. Esto confirma que b0/u es un objeto visual/escena con actualización y render propios; no demuestra que todos sean NPC, puertas o elementos interactivos.

#### 86.3. Vinculación explícita con una entidad: z(entity)

- `b0/u.z(entity)` establece `Y=true`, limpia `m0`, guarda la referencia de entidad en `D`, reinicia o/p/S, asigna `n=3` y calcula dirección `l=+1` si la coordenada p de la entidad es mayor que j del objeto; en caso contrario l=-1.
- El método continúa calculando desplazamiento relativo y estados de aproximación usando la diferencia horizontal entre entidad.p y objeto.j y la tabla local `b0/C.a`. La rutina no registra una nueva entidad en D1 ni envía por sí sola un paquete de red; configura el vínculo del objeto con una entidad existente.
- Esto proporciona una relación concreta entre la familia de objetos b0/u y las entidades b0/e: un objeto puede guardar una entidad asociada y derivar orientación/estado desde su posición. No basta para asignar el nombre «montura» o «compañero».

#### 86.4. Relación con los mensajes ya documentados

- Outer -4 carga referencias a objetos b0/u en `entity.L0`, puede seleccionar el primer objeto como `entity.E0` y también puede cargar referencias a entidades en `entity.M0/I0`.
- G0(Z/M,mode) consulta E0/I0 para validar o reajustar relaciones y puede invocar L0().
- La colección `b0/l.G1` se actualiza mediante `b0/u.D()` y dibuja mediante `b0/u.v(renderer)`; por tanto, los objetos referenciados por -4 participan en un ciclo activo de escena, no son solo metadatos de UI.
- La evidencia establece referencias y ciclo de vida, pero no la semántica de cada subtipo C=0x46/0x47/0x48 ni los campos de los objetos.

#### 86.5. Límites

- No se ha identificado el significado de K, R, n ni de los flags o0/p0/j0 en lenguaje de juego.
- El cálculo de progreso depende de h/i y de recursos visuales; no identificarlo como construcción, captura, carga o vida sin evidencia adicional.
- Evidencia REA #37 Smali; no contrastada a nivel de código con REA #38.

## 86 source files inspected

- smali/b0/u.smali: `D()`, `E()`, `v(La0/b;)`, `z(Lb0/e;)` y `C()`.
- smali/b0/e.smali: campos E0/I0/L0/M0 y G0().
- smali/b0/l.smali: ciclo de actualización/dibujo de `G1`.
- smali/b0/J.smali: estado y flags de mapa usados por el render.
- smali/m/o.smali y smali/m/e.smali: efectos auxiliares generados por b0/u.


### 87. Progreso b0/u: origen de h/i, actualizaciones de red y límites matemáticos (REA #37)

#### 87.1. Fórmula exacta y comportamiento aritmético

La rutina `b0/u.E()` calcula:

`f0 = (int) ((h * 100L) / i)`

- `h` e `i` son campos `long` con signo; la multiplicación por 100 y la división se ejecutan como `long`, y el resultado se convierte a `int`. Es división entera: se descarta la parte fraccionaria, no se redondea.
- No aparece una limitación explícita de `f0` al intervalo 0–100. Valores negativos o superiores a 100 pueden sobrevivir en `f0`; si `f0 >= 100`, también se copia a `g0`.
- No hay guarda contra `i == 0` dentro de E(): la división produciría `ArithmeticException`. Por tanto, el emisor/creador debe garantizar un denominador distinto de cero o alguna ruta externa debe evitar invocar E() con ese valor. Esto es un riesgo estático identificado, no una caída observada en ejecución.
- La rutina pone `i0=0` dos veces en el flujo normal (redundante), y conserva `g0` cuando el porcentaje es >=100.
- Ejemplo: h=299, i=1000 produce f0=29; h=300 produce 30; h=599 produce 59; h=600 produce 60. El umbral es exacto y truncado.

#### 87.2. Recursos gráficos reales

La inicialización de `b0/l` asigna:
- `N2` → `/mainImage/tm-do.png`
- `O2` → `/mainImage/tm-vang.png`
- `P2` → `/mainImage/tm-xam.png`
- `Q2` → `/mainImage/tm-xanh.png`

E() selecciona N2 para f0<30, O2 para 30<=f0<60 y Q2 para f0>=60. P2 existe como recurso, pero E() no lo selecciona en la rutina inspeccionada. Los nombres de archivo se conservan literalmente; no asignar significado de gameplay por traducción del nombre.

#### 87.3. Datos de entrada en la creación del objeto

El constructor principal `b0/u.<init>(IZZZIIJJSSBB)` recibe dos longs consecutivos en p7 y p9:
- p7 se guarda en `h`.
- p9 se guarda en `i`.
Después llama inmediatamente a E(). En el parser `a0/a.g(LY/a;)`, los valores llegan de dos llamadas `DataInputStream.readLong()`, separados por un `readByte()` que se consume pero no se conserva en los argumentos del constructor. Por tanto, el par inicial h/i forma parte de los datos recibidos para cada registro de b0/u; el byte intermedio es otro campo del protocolo aún sin semántica confirmada.

#### 87.4. Actualizaciones posteriores: mensajes outer -84 y -85

- **Outer -84 (0xAC):** lee un índice unsigned-byte en la colección `b0/l.G1`; si el objeto existe, lee un long y lo asigna directamente a `b0/u.i`. En esa rama no se observa una llamada inmediata a E(). Esto permite cambiar el denominador/objetivo del porcentaje independientemente de h, aunque el refresco visual puede depender de otra actualización posterior.
- **Outer -85 (0xAB):** se enruta a un handler con subcomandos internos. Entre sus ramas, se asignan longs a `h` y luego se llama a E(); otras ramas asignan el mismo long tanto a h como a i y llaman a E(), dejando el cálculo en 100% si el valor no es cero. El handler también contiene cambios de posición, asociación entre objetos y entidades, y efectos; no debe reducirse a un único mensaje de progreso.
- En una rama de -85 se lee un long adicional después de actualizar h; si vale 1, el handler termina anticipadamente; si es mayor que 1, llama a B() antes de continuar. El significado de ese long auxiliar sigue sin nombre.
- Otros caminos locales pueden modificar h: C() lo reinicia a 0 y cambia n/o/p/q; una ruta de reinicialización toma h desde `Z/x.d`. Estos caminos no demuestran que el cliente sea autoridad del progreso: los mensajes entrantes siguen siendo la evidencia principal de sincronización.
- Se localizó además una actualización de `i` por outer -84. El valor exacto de cada subcomando de -85 y la correspondencia de todos los longs con eventos de juego quedan pendientes de mapear exhaustivamente.

#### 87.5. C0(byte) ya resuelto a nivel de serialización

La implementación `a0/b.C0(byte)`, llamada por G0() en la sección 85, construye un mensaje outer -45 (0xD3), escribe un único byte (el argumento) y entrega el mensaje a `g0/b.j(LY/a;)`. Por tanto:
- Los valores 0,1,2,3,4,6,7,10 vistos en G0() son subcódigos/códigos de acción del mensaje -45, no IDs de paquete independientes.
- La serialización local confirmada es exactamente: outer opcode -45 seguido de un byte.
- El significado de cada valor y el comportamiento del receptor del servidor no se deducen del cliente; permanecen opacos.

#### 87.6. Consecuencias para una futura implementación compatible

Para reproducir el comportamiento observado, un servidor compatible debe preservar como mínimo:
1. Los dos longs h/i al crear cada objeto b0/u.
2. La actualización de i por -84 con índice de objeto y long.
3. Las ramas de -85 que actualizan h y disparan E(), distinguiendo los subcomandos y sus campos.
4. La aritmética entera truncada, los umbrales 30/60/100, el estado persistente g0 y la posibilidad de valores fuera de 0–100.
5. La separación entre el estado numérico h/i, la selección visual N2/O2/Q2 y las acciones outer -45 invocadas por G0().

No implementar aún nombres como «construcción», «captura», «carga» o «fabricación»: la estructura prueba progreso cuantificado y recursos visuales asociados, pero no identifica el sistema de juego concreto.

#### 87.7. Límites y archivos inspeccionados

- REA #37 Smali; no hay contraste a nivel de código con REA #38.
- `smali/b0/u.smali`: constructor, B(), C(), D(), E().
- `smali/a0/a.smali`: parser de registros b0/u y dispatcher de mensajes -84/-85.
- `smali/b0/l.smali`: rutas de recursos N2/O2/P2/Q2.
- `smali/a0/b.smali`: serializador C0(byte).
- `smali/b0/e.smali`: llamadas G0() que generan las acciones -45.


### 88. Corrección y mapa preciso de mensajes que alteran el progreso (REA #37)

Esta sección corrige una atribución de la sección 87: **outer -85 (0xAB) no es el handler donde se encontraron las escrituras h descritas allí**. El bloque -85 procesa otros datos/ramas; las escrituras de progreso localizadas pertenecen a los handlers siguientes. La fórmula y los campos h/i de la sección 87 permanecen válidos.

#### 88.1. Mensajes confirmados

| Outer opcode | Subcomando/campos leídos | Efecto confirmado sobre b0/u |
|---|---|---|
| -84 (0xAC) | índice unsigned-byte + long | Asigna el long a `i` del objeto en `b0/l.G1[index]`; no llama E() en esa rama. |
| -95 (0xA1), subcmd 0 | byte subcmd=0; lee int, short y long; resuelve entidad local/remota y objeto asociado | En las ramas de asociación encontradas asigna un long a `h` y llama E(); también modifica relaciones/posiciones y puede generar texto/efectos locales. |
| -95 (0xA1), subcmd 5 | byte subcmd=5; lee int, byte, int, long, long | Resuelve entidad, aplica definición Z/M y asociación E0; asigna el segundo long leído a `h` del objeto y llama E(). El primer long se usa en condiciones/estado adicional; no etiquetarlo como progreso. |
| -9 (0xF7) | índice unsigned-byte + long + otro long + boolean + byte, con ramas posteriores | Asigna el primer long a `h` y llama E(); el segundo long y los campos siguientes gobiernan efectos/estados auxiliares. |
| -13 (0xF3) | índice unsigned-byte + byte + long | Actualiza G/H y posición/estado del objeto, asigna el mismo long a `h` y `i`, llama E() y crea un efecto m/o. |

#### 88.2. Interpretación técnica conservadora

- El valor h no procede de un único mensaje. Al menos -95, -9 y -13 lo actualizan en caminos diferentes; -84 actualiza i de forma independiente.
- El subcomando 5 de -95 fija h e i al mismo long. Si ese valor es distinto de cero, E() calcula 100%; es una ruta de sincronización/terminación o reinicio a valor completo, pero el nombre funcional sigue sin probarse.
- -9 modifica h y luego procesa otro long que puede provocar B() si es mayor que 1, además de crear efectos y actualizar posición/estado. No interpretar ese segundo long como el denominador i: el código no lo asigna a i en esta rama.
- -13 fija h=i al mismo valor y dispara un efecto. Es distinto de la actualización normal de h por -95/-9.
- El mensaje -85 (0xAB) queda fuera del mapa confirmado de progreso. No usarlo para implementar h/i sin nueva evidencia.

#### 88.3. Requisitos de compatibilidad y pendientes

Un servidor compatible debe distinguir los cuatro caminos de escritura, no sustituirlos por un único «setProgress» genérico:
1. -84 cambia i por índice.
2. -95 subcmd 0/5 cambia h dentro de operaciones de asociación/estado.
3. -9 cambia h junto con un long auxiliar y ramas de efecto/posición.
4. -13 sincroniza h e i al mismo valor y crea un efecto.

Pendiente: enumerar todos los subcomandos de -95 y -9, identificar las entidades/objetos afectados por cada rama y correlacionar el significado de los longs con eventos observables. Evidencia estática REA #37; no se ha observado tráfico real ni comportamiento de servidor.


### 89. Subclases de escena 0x46/0x47/0x48 y su vínculo real con la ecuación h/i (REA #37)

**Objetivo:** precisar qué tipos concretos de objetos de escena reciben los dos longs del progreso y comprobar si la fórmula `(h*100)/i` es exclusiva de una clase o compartida por varias.

#### 89.1. Correspondencia de subtipos del parser

El parser de escena `a0/a.g(Y/a)` crea las siguientes subclases de `b0/u` según el byte de subtipo:

| Subtipo | Clase concreta | Constructor | Campo C |
|---|---|---|---|
| `0x46` | `b0/d` | `(IIJJSS)` | fija `C=0x46` |
| `0x47` | `b0/a` | `(ISSJJ)` | fija `C=0x47` |
| `0x48` | `b0/c` | `(ISSJJ)` | fija `C=0x48` |

La condición booleana adicional del parser también puede crear un objeto `b0/x`, otra subclase de `b0/u`; su constructor recibe `(IIJJSS)` y conserva el segundo entero como `C`. No se debe confundir este objeto adicional con el subtipo principal del registro.

#### 89.2. Origen y asignación de los longs

- En `b0/d`, el primer long del constructor se asigna a `b0/u.h` y el segundo a `b0/u.i`.
- En `b0/a` y `b0/c`, se realiza la misma asignación: primer long → `h`; segundo long → `i`.
- En `b0/x`, también se asigna primer long → `h` y segundo long → `i`.
- Las cuatro rutas llaman a `b0/u.E()` después de inicializar ambos valores. Por tanto, el cálculo de progreso heredado se ejecuta al construir cualquiera de estas subclases.
- Los constructores de `b0/a`, `b0/c` y `b0/d` fijan su propio byte de subtipo; `b0/x` recibe ese código como argumento. No se debe inferir el significado funcional del código a partir del nombre de clase.

#### 89.3. Recursos visuales y límite de interpretación

- `b0/a`, `b0/c` y `b0/x` cargan `/mainImage/shadowBig.png` y `/mainImage/myTexture2dmobHP.png`.
- `b0/d` carga `/mainImage/shadowBig.png`; en su inicializador estático inspeccionado no aparece la carga de `myTexture2dmobHP.png`.
- El hecho de que tres clases carguen un recurso cuyo nombre contiene `mobHP` es una pista de presentación, no demuestra que `h/i` sea HP. El cálculo heredado también se usa en `b0/d`, y aún no se ha demostrado una relación entre estos longs y los campos HP/KI de `b0/e`.
- Los métodos `C()` de estas subclases reinician `h=0` y modifican el estado/movimiento del objeto. En el cuerpo de esos métodos no aparece una llamada inmediata a `E()`; no asumir que el porcentaje se recalcula en el mismo instante del reset.

#### 89.4. Consecuencia para el protocolo y el modelo de datos

La ecuación `f0=(int)((h*100L)/i)` no pertenece solo a un objeto genérico: también inicializa objetos tipados 0x46, 0x47, 0x48 y el objeto adicional `b0/x`. Un parser/servidor compatible debe conservar ambos longs como campos independientes por instancia y mantener el subtipo/clase asociado. No reemplazar esos valores por HP, KI ni por un porcentaje ya calculado.

La división sigue siendo entera truncada en 64 bits, sin clamp explícito y sin guarda interna para `i==0`. No se ha observado una ejecución con denominador cero; la posibilidad de excepción es una propiedad estática del código.

#### 89.5. Archivos y alcance de evidencia

- `smali/a0/a.smali`: parser de registros de escena y selección de subclases.
- `smali/b0/u.smali`: campos comunes `h/i` y rutina `E()`.
- `smali/b0/a.smali`, `b0/c.smali`, `b0/d.smali`, `b0/x.smali`: constructores, asignación de longs, reinicio `C()` y recursos estáticos.
- Evidencia REA #37, Smali recuperado y reexaminado; no contrastada a nivel de código con REA #38. No se ha observado tráfico real ni comportamiento del servidor.

#### 89.6. Siguiente investigación

1. Seguir las llamadas de actualización que cambian `h`/ `i` en cada subtipo concreto y distinguir las rutas de red de los resets locales.
2. Determinar qué dibuja cada `v(renderer)` sobrescrito y cómo usa `f0/g0`, los recursos `mobHP` y los arreglos de frames.
3. Completar la tabla de subcomandos de outer -95 y outer -9 sin asignar nombres de gameplay no demostrados.


### 90. La ecuación h/i controla una barra gráfica real y no solo un contador (REA #37)

**Hallazgo principal:** la rutina heredada `b0/u.E()` calcula `f0=(int)((h*100L)/i)`, y las rutinas de dibujo de `b0/a`, `b0/c`, `b0/d` y `b0/x` usan `f0` para determinar el ancho visible de una barra.

#### 90.1. Geometría de la barra

- Las cuatro implementaciones de `v(La0/b)` obtienen el ancho de la textura de relleno `h0` mediante `La0/b.K(h0)`.
- Calculan el ancho objetivo como `(anchoTextura * f0) / 100`, con división entera.
- Dibujan el fondo/segmentos con el recurso compartido `b0/l.P2` y el relleno con `b0/u.h0`, usando la primitiva de recorte/dibujo `La0/b.u(...)`.
- La barra se posiciona respecto a `j` y `k-u`; el borde vertical usado por estas rutas está desplazado cinco píxeles respecto a esa coordenada vertical.
- El dibujo de la barra está condicionado por `h>0`; un objeto con h no positivo puede omitir esa parte aunque el campo `f0` exista.

#### 90.2. Diferencia de animación en b0/x

- `b0/x.v(renderer)` usa también `g0` como ancho/valor visual rezagado cuando `g0>=f0`.
- En esa rama reduce progresivamente `g0` mediante el contador local `F0`, con avance condicionado por el frame global; después lo limita para que no quede por debajo de `f0`.
- Por tanto, en `b0/x` puede existir una cola visual de transición al disminuir el porcentaje. No se debe confundir `g0` con el valor de red `h` o `i`.
- Las implementaciones de `b0/a`, `b0/c` y `b0/d` inspeccionadas dibujan el ancho a partir de `f0` sin esa misma rama de cola `g0` en sus fragmentos equivalentes.

#### 90.3. Valores fuera del rango 0–100

- `E()` no limita explícitamente `f0` a 0–100.
- El renderer convierte ese valor en geometría mediante `ancho*f0/100`; cuando el ancho calculado supera la anchura de la textura, las rutinas separan el dibujo en segmentos en vez de imponer un clamp universal a 100.
- Esto confirma que no se debe normalizar ni limitar `h/i` en una futura implementación compatible sin evidencia adicional del servidor.
- No se ha probado visualmente el comportamiento con valores negativos, denominador cero o porcentajes extremos; esas son consecuencias estáticas de las operaciones encontradas, no resultados de una prueba en dispositivo.

#### 90.4. Recursos y precaución semántica

- El relleno toma el recurso `h0` seleccionado por `E()`: `N2` para f0<30, `O2` para 30–59 y `Q2` para f0>=60. Los archivos confirmados son `tm-do.png`, `tm-vang.png` y `tm-xanh.png`.
- `P2` es el recurso común del marco/fondo de barra. El recurso `myTexture2dmobHP.png` que aparece en inicializadores de algunas subclases no es el relleno usado por estas llamadas concretas a `La0/b.u`; no usar solo su nombre para etiquetar h/i como HP.
- La evidencia permite llamar a h/i «progreso cuantificado que controla una barra», pero no identifica el sistema de juego que representa.

#### 90.5. Archivos y alcance

- `smali/b0/u.smali`: cálculo E() y selección de textura.
- `smali/b0/a.smali`, `b0/c.smali`, `b0/d.smali`, `b0/x.smali`: geometría y render de barra en `v(La0/b)`.
- Evidencia REA #37 Smali; sin contraste de código con REA #38 ni validación visual en dispositivo.


### 91. Inventario exhaustivo de escrituras de h/i y resets locales (REA #37)

Se recorrieron las escrituras Smali de los campos `b0/u.h` y `b0/u.i` en los 580 archivos recuperados. La ecuación no depende exclusivamente de actualizaciones de red: hay inicialización por constructor, actualizaciones de protocolo y resets/reinicializaciones locales.

#### 91.1. Matriz de procedencia

| Ruta | Campo afectado | Valor/origen | Recalcula E() en la misma ruta |
|---|---|---|---|
| Constructor base `b0/u.<init>(...JJ...)` | h e i | Dos longs recibidos como argumentos del constructor | Sí, después de asignar ambos |
| Constructores `b0/a`, `b0/c`, `b0/d`, `b0/x` | h e i | Dos longs del constructor específico | Sí |
| Outer -84 (0xAC) | i | long recibido, objeto seleccionado por índice unsigned-byte en G1 | No en esa rama |
| Outer -95 (0xA1), subcmd 0 | h e i al crear objeto | Un long del paquete se pasa como ambos valores al constructor del nuevo objeto | Sí, dentro del constructor |
| Outer -95 (0xA1), subcmd 5 | h | Primer long de los dos longs leídos por esa rama | Sí |
| Outer -9 (0xF7) | h | Primer long de la rama; luego se procesa un segundo long auxiliar | Sí |
| Outer -13 (0xF3) | h e i | Un long recibido se copia a ambos campos | Sí |
| Método local `C()` de b0/u y subclases | h | Cero | No se ve llamada inmediata a E() en el cuerpo de C() |
| Ruta de reinicialización dentro de `b0/u.D()` | h | `Z/x.d` de la definición resuelta por `o()` | No se ve llamada inmediata a E() después de esa asignación |

#### 91.2. Implicaciones importantes

- `h` es el valor actual que alimenta el numerador; puede cambiar por mensajes -95/-9/-13, por reset local a cero o por reinicialización desde una definición `Z/x.d`.
- `i` es el denominador/objetivo independiente; se inicializa por constructor, puede cambiar por -84 y se iguala a h en -13 o en la creación de objetos de la rama -95/0.
- Las rutas que escriben h sin invocar E() inmediatamente pueden dejar temporalmente `f0` con el resultado anterior hasta otra actualización/recalculo. No asumir que cada escritura produce un refresco inmediato.
- El segundo long de outer -9 no aparece asignado a i en la rama inspeccionada; su papel sigue siendo auxiliar/estado y se debe conservar por separado.
- La búsqueda global de escrituras no encontró otras asignaciones directas a `b0/u.h` o `b0/u.i` fuera de los archivos/rutas listados en este inventario dentro de los 580 Smali recuperados. Esto es evidencia estática limitada al artefacto #37.

#### 91.3. Riesgos de compatibilidad

- No fusionar «actualizar progreso» con una única operación genérica: cada ruta tiene distinto orden de lectura, objeto objetivo y comportamiento de refresco.
- No recalcular automáticamente E() después de toda escritura si se pretende reproducir el orden exacto del cliente; algunas rutas no lo hacen de inmediato.
- No asumir que i permanece constante durante la vida del objeto: outer -84 puede cambiarlo de forma independiente.
- `i==0` sigue sin guarda dentro de E(); no se ha probado si el servidor evita enviar cero en todos los caminos.

#### 91.4. Archivos y alcance

- Escrituras localizadas en `smali/b0/u.smali`, `b0/a.smali`, `b0/c.smali`, `b0/d.smali`, `b0/x.smali` y `a0/a.smali`.
- Búsqueda sobre 580 Smali del artefacto REA #37. No contrastada a nivel de código con REA #38 ni con tráfico real.


### 92. Semántica numérica exacta de h/i y matriz corregida de los paquetes que los modifican (REA #37)

**Prioridad alta:** esta sección refina el modelo de progreso de las secciones 88–91 después de reexaminar directamente el parser `a0/a.n(Y/a)`, el constructor base `b0/u.<init>` y `b0/u.E()`. La matriz anterior era incompleta: outer -95 tiene más de una rama que escribe `h`, y otras subramas de ese paquete modifican asociación/estado sin tocar `h/i`.

#### 92.1. Definición exacta del cálculo

En `b0/u.E()`:

1. Lee `h:J` (int64 con signo).
2. Multiplica por el literal 100 mediante `mul-long`.
3. Divide el resultado por `i:J` mediante `div-long/2addr`.
4. Convierte el resultado con `long-to-int` y lo guarda en `f0:I`.

Equivalente a:

\[
 f0 = (int32)\left(\frac{(int64)(h\times100)}{i}\right)
\]

No hay división de punto flotante ni redondeo al entero más cercano. Dalvik define `div-long` como división con signo truncada hacia cero y lanza `ArithmeticException` si el divisor es cero. `mul-long` opera en aritmética de complemento a dos de 64 bits; `long-to-int` trunca a 32 bits. El método contiene una primera multiplicación/división cuyo resultado no se usa y repite el cálculo para producir `f0`; no cambia el valor final en condiciones normales.

#### 92.2. Efectos secundarios exactos de E()

- Si `f0 >= 100`, copia `f0` a `g0`. Si `f0 < 100`, esta rutina no reinicia explícitamente `g0`; por ello puede conservar un valor anterior.
- Reinicia `i0=0`.
- Selecciona la textura de relleno `h0` según `f0`: `N2` para valores menores que 30, `O2` para 30–59 y `Q2` para 60 o más.
- La barra de los renderers derivados usa `f0` para calcular el ancho `texturaWidth*f0/100`. En `b0/x`, `g0` interviene además en la animación de cola cuando el valor visual anterior supera al actual.
- No existe clamp general de `f0` a 0–100 dentro de E(). El límite 100 solo participa en la actualización condicional de `g0`.

#### 92.3. Constructor: qué significa recibir dos longs

El constructor base `b0/u.<init>(IZZZIIJJSSBB)` asigna el primer long de la pareja a `h`, el segundo a `i` y llama a `E()`. Por tanto, son dos magnitudes independientes en el modelo de objeto; el cliente no las deriva de HP/KI ni de otros atributos.

En outer -95, subcomando 0, el cliente crea un nuevo `b0/u` y pasa el mismo long recibido a ambas posiciones del constructor. En esa rama inicial el resultado es 100 (si el long no es cero y la aritmética no desborda), pero eso no autoriza a interpretar el valor como una barra llena de vida: es una inicialización de instancia con `h=i`.

#### 92.4. Matriz corregida de mensajes de escritura

| Outer | Subcomando/selector | Lectura relevante | Efecto confirmado sobre h/i |
|---|---|---|---|
| `-84 (0xAC)` | selector unsigned-byte de `G1` | índice + long | Asigna el long a `i`; no llama a `E()` en esa rama. |
| `-95 (0xA1)` | 0 | byte subcmd, int32 entity ID, int16, long | Crea/adjunta una instancia `b0/u`; el long se pasa a ambos campos `h` e `i` del constructor. |
| `-95 (0xA1)` | 1 | int32 entity ID + byte índice | Vincula/relaciona objetos mediante `b0/u.h(b0/u)`; no escribe h/i directamente. |
| `-95 (0xA1)` | 2 | dos int32 + dos int64 | Opera sobre asociación/estado de `b0/u` y campo `E`; no escribe h/i en el fragmento inspeccionado. |
| `-95 (0xA1)` | 3 | dos int32 + dos int64 | Resuelve entidad y objeto; asigna el primer long a `h`, llama `E()`; el segundo long condiciona tratamiento posterior de posición/texto. |
| `-95 (0xA1)` | 4 | — | No hay rama explícita para el valor 4 en este bloque del parser. |
| `-95 (0xA1)` | 5 | int32, byte, int32, dos int64 | Resuelve entidad y objeto asociado; asigna el segundo long a `h`, llama `E()`; el primer long se usa en lógica posterior de posición/visualización. |
| `-9 (0xF7)` | — | índice unsigned-byte en `G1`, long, long, boolean, byte y campos condicionales | Asigna el primer long a `h` y llama `E()`. El segundo long gobierna ramas posteriores de efecto/posición/texto; no se asigna a `i` en esta ruta. |
| `-13 (0xF3)` | — | índice unsigned-byte en `G1`, dos bytes, long | Actualiza campos `G/H`, reinicia parte del estado y asigna el mismo long a `h` e `i`; llama `E()`. |

**Nota de precisión:** la tabla describe el bloque de parser y las ramas realmente inspeccionadas; no asigna nombres de gameplay a los longs auxiliares ni a las asociaciones. Los bytes/índices y el orden de lectura son parte del contrato de compatibilidad.

#### 92.5. Interpretación correcta para reconstruir el servidor

- `h` es el numerador actual del cociente visual; `i` es el denominador/objetivo usado por el cliente. Esta es una descripción matemática y de flujo de datos, no una etiqueta de dominio.
- No asumir que `i` es constante: outer -84 puede cambiarlo de forma independiente.
- No asumir que todo cambio de `h` recalcula la barra: outer -84 no llama E(); resets locales tampoco siempre lo hacen inmediatamente.
- No sustituir el par `(h,i)` por un porcentaje transmitido: el cliente recibe/almacena longs y calcula localmente.
- Para un servidor compatible, conservar valores signed int64, orden de paquetes, selector unsigned-byte, ramas condicionales y momento exacto del recálculo.
- Cero en `i` provoca excepción en E(); no se ha observado tráfico real para establecer si el servidor garantiza evitarlo.

#### 92.6. Corrección explícita de las secciones anteriores

La sección 91 resumía outer -95 de forma demasiado estrecha al mencionar únicamente las ramas 0 y 5. La matriz correcta incluye también la rama 3 como escritura de `h`, la rama 2 como operación sobre `E`/asociación sin escritura directa de `h/i`, y la rama 1 como vínculo entre objetos. La sección 88 ya advertía que no debía atribuirse el long auxiliar de -9 a `i`; se confirma esa precaución. Esta sección 92 prevalece sobre cualquier resumen anterior que contradiga la tabla 92.4.

#### 92.7. Alcance y fuentes

- `smali/b0/u.smali`: constructor base y `E()`.
- `smali/a0/a.smali`: dispatcher/parser `n(LY/a;)`, ramas outer -84, -95, -9 y -13.
- Evidencia REA #37, Smali recuperado y reexaminado. No hay contraste a nivel de código con REA #38 ni captura de tráfico real.


### 93. h se presenta como tiempo en milisegundos y pertenece a un objeto nombrado (REA #37)

**Hallazgo de alta relevancia para interpretar la ecuación:** además de alimentar la barra `f0=(h*100)/i`, el campo `b0/u.h` se formatea y se muestra directamente en una interfaz junto al nombre de la definición `Z/x.e`.

#### 93.1. Ruta de presentación visible

- En `b0/l.j0(La0/b)`, la interfaz obtiene el objeto activo `b0/e.E0`.
- Obtiene su definición mediante `b0/u.o()`, que indexa `b0/u.r0` con el tipo `C`.
- Dibuja el texto `Z/x.e` (nombre/etiqueta de la definición) en la interfaz.
- Para la presentación asociada, lee `b0/u.h` y llama a `LM/a.r(long)`; el texto resultante se dibuja en una segunda posición.
- Esta ruta confirma que h no es un porcentaje ya calculado: se muestra como magnitud independiente, mientras que f0 se utiliza por separado para el ancho de la barra.

#### 93.2. Unidad/representación del valor h

La función `LM/a.r(long)` divide el valor por 1000, obtiene el residuo módulo 1000 y construye una cadena con parte entera y fracción de tres dígitos cuando corresponde (por ejemplo, un valor de 1234 se representa como `1.234`). Por tanto, la interfaz interpreta h en una escala compatible con milisegundos y lo presenta como segundos.milisegundos.

Esto es evidencia fuerte de que h representa una cantidad temporal en milisegundos o una magnitud expresada en esa escala. No demuestra por sí solo si se trata de tiempo restante, tiempo transcurrido, duración base o temporizador de otra mecánica.

#### 93.3. Relación con la definición Z/x

- El cargador de definiciones crea `b0/u.r0` como un arreglo de `Z/x`.
- Por cada definición lee, en orden: byte `c`, UTF `e`, long `d`, byte `a`, byte `b`, byte `g`.
- `b0/u.o()` recupera la definición correspondiente al campo `C` del objeto.
- En la ruta de reinicialización de `b0/u.D()`, el cliente asigna `Z/x.d` a `b0/u.h`. No llama a `E()` inmediatamente después de esa asignación en el fragmento inspeccionado.
- Por tanto, la definición local aporta un valor temporal inicial/base para h; el servidor puede después actualizar h mediante los mensajes identificados en la sección 92.

#### 93.4. Ciclo de vida y control de estado

- `b0/u.B()` comprueba si h es positivo y si el estado n no es 3 ni 7; en ese caso cambia el estado a 7 y v a 4, y puede ajustar la posición j según la configuración de `Z/x.c`.
- `b0/u.C()` marca `l0=true`, pone h en cero y reinicia varios campos de estado/movimiento. No llama a `E()` en el cuerpo inspeccionado.
- `b0/u.D()` forma parte del ciclo de actualización de los objetos de `b0/l.G1`; bajo una rama de reinicialización asigna h desde `Z/x.d` y actualiza estados.
- El render/UI de `b0/l.j0` presenta el nombre de la definición y h formateado. El campo h también controla si ciertas ramas de interfaz consideran activo el objeto (por ejemplo, comparaciones h>0).
- En el barrido de las 580 clases Smali no aparece una resta local directa sobre `b0/u.h` que funcione como cuenta atrás por frame. Las escrituras identificadas son constructor, paquetes de red y reinicializaciones locales. Esto favorece la hipótesis de que el valor se actualiza mediante eventos/paquetes y se presenta al cliente, pero no prueba que el servidor sea la única fuente en todos los estados.

#### 93.5. Qué podemos afirmar y qué sigue abierto

**Confirmado:** h se presenta como tiempo con resolución de milisegundos; el mismo objeto tiene una barra basada en h/i; una definición local Z/x aporta un valor inicial d; el objeto participa en un ciclo de estados y en una interfaz con nombre y valor temporal.

**Todavía no confirmado:** significado de dominio del objeto; si h es tiempo restante o transcurrido; si i es duración total, referencia, límite u otro denominador; qué evento inicia/detiene el temporizador; y si el servidor envía actualizaciones periódicas o solo cambios discretos.

No etiquetar esta mecánica como construcción, fabricación, cooldown, energía o HP sin seguir los callbacks y textos asociados.

#### 93.6. Fuentes Smali y alcance

- `smali/b0/l.smali`: `j0(La0/b)` presenta nombre y h; `g()` actualiza/gestiona la colección `G1`.
- `smali/M/a.smali`: `r(long)` formatea la magnitud temporal.
- `smali/a0/a.smali`: cargador de `Z/x` y parser de paquetes que actualizan h/i.
- `smali/b0/u.smali`: `o()`, `B()`, `C()`, `D()`, `E()`.
- Evidencia REA #37, 580 Smali recuperados. No contrastada a nivel de código con REA #38 ni con tráfico real.


### 94. Procedencia de Z/x: la definición del objeto temporizado pertenece al catálogo NRmap, no al catálogo NRskill (REA #37)

**Corrección importante de clasificación:** se siguió el origen de `b0/u.r0` y se confirmó que sus definiciones `Z/x` se parsean desde la rama de datos `NRmap`, no desde `NRskill`.

#### 94.1. Rama de recepción y almacenamiento

- `a0/a.j(Y/a)` lee un byte de subcomando del mensaje exterior -28.
- El subcomando 6 cae en `:pswitch_6`.
- Esa rama marca el stream y llama a `a0/a.b(DataInputStream)` para parsear el catálogo que incluye `b0/u.r0:[Z/x]`.
- Después reinicia el stream, lee el payload completo y lo persiste bajo la clave local `NRmap`.
- Persiste también el byte de versión `b0/l.a2` bajo `NRmapVersion` y llama a `b0/l.y0()` para actualizar el estado de recursos/UI.

#### 94.2. Diferencia frente a NRskill

- El subcomando 7 utiliza `a0/a.c(DataInputStream)`, que construye un arreglo de `LE/h` en `b0/l.l` y persiste el payload bajo `NRskill`, junto con `NRskillVersion`.
- Por tanto, el parser `a0/a.c` / catálogo `NRskill` es una ruta distinta de `a0/a.b` / catálogo `NRmap` que define `Z/x`.
- No atribuir el objeto `b0/u` ni la barra h/i al catálogo NRskill basándose únicamente en el nombre del archivo vecino.

#### 94.3. Consecuencia para el hallazgo temporal

- `b0/u` mantiene un índice `C` que selecciona una definición `Z/x` de `b0/u.r0`.
- La definición aporta nombre `e` y long `d`; `b0/l.j0` muestra el nombre y el valor h formateado como tiempo.
- El ciclo de mundo actualiza los objetos de `b0/l.G1` llamando a `b0/u.D()`; el reinicio local puede restaurar h desde `Z/x.d`.
- Esto vincula el progreso/tiempo con instancias de objetos asociadas al catálogo de mapa (`NRmap`). Es una pista sólida de una mecánica temporizada de objetos/escena del mundo, pero todavía no demuestra si la acción es construcción, fabricación, cosecha, reparación, cooldown u otra.

#### 94.4. Evidencia y límites

- `smali/a0/a.smali`: `j(LY/a;)`, ramas subcmd 6/7 y parsers `b(DataInputStream)` / `c(DataInputStream)`.
- `smali/b0/u.smali`: arreglo estático `r0`, resolución `o()`, campos h/i y ciclo de vida.
- `smali/b0/l.smali`: colección `G1`, actualización y presentación del objeto activo.
- Evidencia REA #37. No contrastada a nivel de código con REA #38 ni con tráfico real.


### 95. Cierre del ciclo de vida: outer -95/6 reinicia h, -95/7 retira la instancia y -9 puede activar transición de estado (REA #37)

Esta sección completa las ramas altas de outer -95 que no estaban detalladas en la matriz 92.4 y conecta el segundo long de outer -9 con una transición local concreta.

#### 95.1. Outer -95 (0xA1), subcomando 6: reset del objeto

- Lee un int32 de ID de entidad.
- Si coincide con la entidad local, obtiene `b0/e.F0` y llama a `b0/u.C()`.
- Si corresponde a otra entidad, resuelve mediante `b0/l.D(id)` y llama a `F0.C()` si existe.
- `b0/u.C()` establece `l0=true`, asigna `h=0`, pone `n=1`, `o=-3`, asigna `p=-l` y `q=0`.
- No asigna `i` ni llama a `E()` directamente. Por tanto, el porcentaje `f0` puede conservar temporalmente el último valor calculado, aunque h ya sea cero.
- Descripción segura: reset/terminación del estado del objeto. La semántica de gameplay del evento sigue abierta.

#### 95.2. Outer -95 (0xA1), subcomando 7: retirada de la instancia

- Lee un int32 de ID de entidad.
- Para la entidad local, limpia `b0/e.F0` y recorre `b0/l.G1`, eliminando las instancias cuyo campo `w` coincide con ese ID.
- Para una entidad remota, resuelve `b0/l.D(id)`, elimina de `G1` las instancias con ese mismo `w` y limpia su `F0` si la entidad existe.
- Esta rama retira la instancia/relación del registro activo; no es una actualización numérica de h/i.

#### 95.3. Outer -9 (0xF7): el segundo long puede disparar B()

Después de seleccionar la instancia por índice unsigned-byte de `G1`, el parser:

1. Lee un long y lo asigna a `h`.
2. Llama a `E()` para recalcular `f0`.
3. Lee un segundo long auxiliar.
4. Si el segundo long es exactamente 1, cierra la rama inmediatamente.
5. Si es mayor que 1, llama a `b0/u.B()`.
6. Después lee un boolean y un byte; el byte, si no es -1, crea un efecto `m/e` en la posición del objeto. El boolean controla una rama posterior de texto/posición.

La llamada a `B()` no es una operación abstracta: comprueba que h>0 y que el estado n no sea 3 ni 7; si se cumplen las condiciones, cambia `v=4` y `n=7`, y puede ajustar la posición j según el byte `Z/x.c` de la definición cuando el objeto está cerca de su posición de referencia. El segundo long de -9, por tanto, puede activar una transición de estado/movimiento además de acompañar el cambio de h; no es el denominador i.

#### 95.4. Ciclo de vida parcial ya reconstruido

| Evento | Efecto observable en el cliente |
|---|---|
| Creación -95/0 | Instancia nueva con h=i=long recibido |
| Actualización -95/3 o -95/5 | Actualiza h y recalcula f0 |
| Actualización -9 | Actualiza h y recalcula f0; segundo long puede activar B() |
| Ajuste -84 | Actualiza i sin recalcular f0 en esa rama |
| Sincronización -13 | Asigna h=i y recalcula f0 |
| Reset -95/6 | C() pone h=0 y reinicia estado, sin E() inmediato |
| Retirada -95/7 | Elimina instancia de G1 y limpia referencia F0 |
| Reinicialización local D() | Puede restaurar h desde Z/x.d, sin E() inmediato en esa asignación |

Esta secuencia es un modelo de ciclo de vida del cliente, no una afirmación sobre la semántica del servidor. Para una réplica compatible, respetar el orden de cada acción y no convertirlas en un único mensaje genérico de progreso.

#### 95.5. Alcance

- `smali/a0/a.smali`: outer -95 subcmd 6/7 y outer -9.
- `smali/b0/u.smali`: métodos `B()` y `C()`.
- `smali/b0/l.smali`: registro activo `G1`.
- Evidencia REA #37, 580 Smali. Sin tráfico real ni contraste de código REA #38.

### 96. Selección contextual de entidades y objetos temporizados dentro de la escena (REA #37)

**Objetivo:** seguir el uso de los objetos b0/u de G1 más allá de su ciclo temporal de las secciones 93–95. Esta sección documenta cómo el cliente arma el conjunto de candidatos seleccionables y qué filtros aplica. No asigna nombres de gameplay a los objetos.

#### 96.1. Rectángulo de candidatos

- b0/e.A() vacía primero la colección temporal K0.
- Calcula un rectángulo de consulta en coordenadas de mundo a partir de b0/l.h1, b0/l.i1, f0/a.T y b0/l.Y0, agregando un margen de 10 unidades a los bordes.
- Recorre distintos registros de escena y agrega los candidatos que caen dentro de ese rectángulo.
- La selección conserva el índice del candidato previamente seleccionado cuando todavía aparece en la lista; si no, usa el primer candidato.
- Al final llama a b0/e.B(Object) para asignar el objeto seleccionado o limpia las referencias de selección si no encontró candidatos.

#### 96.2. Registros que participan en la búsqueda

En la ruta general de b0/e.A() se examinan por separado:

1. b0/l.D1, entidades b0/e: exige w != 15, R0 == false, coordenadas p/q dentro del rectángulo y y != -0x72. Para el mapa cuyo identificador es 0x81 existe además un filtro ligado a la coordenada vertical del jugador local: si q_local <= 0x108, esa entidad no se añade.
2. b0/l.E1, registros Z/m: usa a/b como coordenadas y aplica el mismo rectángulo.
3. b0/l.G1, objetos b0/u: excluye estados n == 0 y n == 1, y exige j/k dentro del rectángulo.
4. b0/l.H1, registros Z/z: exige w != 15 y coordenadas p/q dentro del rectángulo.

Las colecciones se recorren de forma independiente; no deben fusionarse como si fueran un único tipo de entidad o un único formato de paquete.

#### 96.3. Ruta especial para el jugador local

- Si el jugador local tiene f0 == true y J() devuelve true, A() entra en una ruta especial que examina G1 y consulta b0/l.T(b0/u) para cada objeto.
- En esa rama no ejecuta la búsqueda general de E1 y H1; el resultado se limita a la lista de objetos G1 que superan el filtro.
- Si no encuentra objetos seleccionables, limpia la referencia E0, restablece la selección visual y limpia referencias auxiliares.
- Esto demuestra que los objetos temporizados de G1 participan en una ruta de selección contextual del cliente, pero no demuestra todavía qué acción de juego se ejecuta al seleccionarlos.

#### 96.4. Filtro de elegibilidad b0/l.T(b0/u)

El filtro aplica, en este orden, condiciones observables:

1. Un objeto nulo se rechaza.
2. Si el estado B0 del jugador local es 5, el objeto se acepta inmediatamente.
3. Si J() del jugador local es true, se rechaza el objeto cuando su bandera b0/u.J es false.
4. Si el jugador local ya tiene ese mismo objeto en b0/e.F0, se rechaza para evitar seleccionarlo otra vez.
5. Se busca la entidad propietaria usando b0/u.w como ID mediante b0/l.D(id).
6. Si no se encuentra propietario, el objeto se acepta.
7. Si el propietario tiene B0 == 5, se acepta.
8. En los demás casos se evalúa b0/e.S(propietario); el resultado de ese método determina la aceptación final.

No se asigna significado textual a B0 == 5, J, F0 ni S() sin seguir sus escritores y consumidores adicionales.

#### 96.5. Efecto de la selección local

- Si b0/e.B(Object) recibe un b0/u, guarda la referencia en b0/e.E0, llama a b0/e.x() y limpia referencias de selección de entidad/menú (I0 y J0).
- Si recibe un Z/z, limpia el objeto E0, restablece el estado de selección y almacena el registro en H0; también actualiza referencias auxiliares.
- La selección de un objeto b0/u es, por tanto, un estado local de interfaz/escena. En los métodos examinados (A() y T()) no se construye directamente ningún paquete de red.

#### 96.6. Qué aporta al análisis del progreso h/i

- La colección G1 no es solamente una lista de objetos que el ciclo de mundo actualiza y dibuja: también es consultada por el mecanismo de selección.
- El campo w enlaza cada b0/u con un ID de entidad propietario; ese enlace se usa para comprobar elegibilidad.
- Esto proporciona un nuevo camino de análisis: seguir qué hace la interfaz después de que E0 recibe el objeto seleccionado, y localizar los callbacks que puedan emitir solicitudes de interacción o cambios de estado.
- No se puede concluir todavía que seleccionar el objeto inicie, recoja, acelere o cancele el proceso temporizado.

#### 96.7. Fuentes Smali y alcance

- smali/b0/e.smali: A() (construcción de candidatos), B(Object) (asignación de selección).
- smali/b0/l.smali: T(b0/u) (filtro de elegibilidad).
- Evidencia REA #37, árbol Smali decodificado de 580 archivos. Sin contraste de código con REA #38 ni tráfico real.

### 97. La selección de un objeto G1 puede alimentar el destino de movimiento y el paquete outer -7 (REA #37)

Esta sección enlaza el objeto seleccionado E0 con el movimiento local. No identifica una acción de interacción sobre el objeto ni atribuye semántica de gameplay al paquete más allá de lo que demuestra el serializador.

#### 97.1. El objeto seleccionado modifica el destino local

- En el ciclo de actualización de escena b0/l.g(), el cliente consulta b0/e.E0.
- Si E0 existe y no se cumple la condición de bloqueo por J, examina h del objeto y su estado n. Si h > 0 y n no es 14 ni 0, mantiene la selección; en caso contrario puede limpiar E0.
- En la rama que busca automáticamente un objeto candidato, examina G1 y requiere n distinto de 0 y 14, h > 0 y J == false.
- Cuando encuentra uno, copia las coordenadas j/k del objeto a las coordenadas objetivo p/q del jugador local, guarda E0 y llama a La0/b.i().
- Por tanto, las coordenadas del objeto pueden convertirse en destino de movimiento; no es una prueba de que el cliente esté solicitando completar, recoger o acelerar el proceso temporizado.

#### 97.2. Serializador de movimiento outer -7 (0xF9)

- La0/b.i() construye un mensaje outer -7.
- Solo entra en la ruta de envío si la posición p/q difiere de la última posición transmitida D1/E1, no está activa la bandera global a5, la bandera La0/a.d es false, el estado local e es false y q > 0; además evita enviar mientras M3 sea true.
- Antes de serializar, copia p/q a D1/E1.
- El payload confirmado es incremental: escribe primero un byte que vale 1 si b0/J.o(tileX,tileY) devuelve 0 para la celda del destino (tileX=p/24, tileY=q/24), y 0 en caso contrario; después escribe p como signed short; escribe q como signed short solamente si q difiere de E1 anterior.
- La comparación de q se realiza contra el valor E1 anterior antes de que el nuevo q se guarde; conservar este orden al implementar.
- El paquete se envía por la conexión g0/b asociada al wrapper La0/b.

#### 97.3. Relación y límites

- La ruta de selección automática de b0/l.g() puede invocar directamente La0/b.i() después de asignar p/q desde j/k del objeto seleccionado.
- La ruta de movimiento también puede ejecutarse por otras causas; outer -7 no debe clasificarse exclusivamente como interacción con objetos G1.
- No se ha identificado aquí un paquete que transporte el ID de la instancia G1, su índice, h/i o una orden explícita de iniciar/recoger/cancelar.
- La conclusión segura es: selección/candidato de objeto -> destino local p/q -> posible envío incremental de movimiento outer -7. La acción específica sobre el objeto sigue abierta.

#### 97.4. Fuentes Smali y alcance

- smali/b0/l.smali: g(), rama que consulta E0/G1 y puede asignar p/q desde b0/u.j/k.
- smali/a0/b.smali: i(), serializador outer -7 y condiciones de envío.
- Evidencia REA #37, 580 Smali recuperados. No contrastada a nivel de código con REA #38 ni con tráfico real.


### 98. Transiciones locales adicionales del ciclo b0/u: B(), finalización de animación y reinicio autónomo (REA #37)

**Objetivo:** completar la lectura de los métodos de ciclo de vida de `b0/u` después de la sección 97. Se distingue qué transiciones nacen de paquetes y cuáles ocurren localmente durante los ticks de escena. No se asignan nombres de gameplay a los estados numéricos.

#### 98.1. B() tiene más de un disparador

El método `b0/u.B()` aplica estas guardas y mutaciones:

1. Exige `h > 0`.
2. Rechaza los estados `n == 3` y `n == 7`.
3. Si pasa las guardas, asigna `v = 4` y `n = 7`.
4. Consulta la definición `Z/x` del objeto. Si `Z/x.c != 0` y la distancia absoluta entre `j` y `r` es menor que 30, desplaza `j) restándole `10*l`.

La sección 95 ya había documentado una llamada desde el parser de outer -9 cuando el segundo long supera 1. El barrido de llamadas directas del árbol Smali #37 revela otros disparadores:

- `b0/u.D()`: cuando `Y == true), `n != 3) y no hay propietario `D), llama a `B()` sobre el objeto enlazado `m0), si existe.
- `b0/u.F()`: al terminar una secuencia de frames/animación, si no hay propietario `D), llama a `B()` sobre `m0).
- `b0/e.X0()`: durante el recorrido de entradas `D2), llama a `B()` para una instancia `b0/u` cuyo registro `Z/g.e` es false.

Por tanto, **B() no es exclusivo de outer -9**. Puede formar parte de transiciones locales de animación/relación entre objetos. No debe implementarse como efecto directo único de un paquete.

#### 98.2. Enlaces de objeto y propietario

Los métodos `b0/u.h(b0/u)` y `b0/u.z(b0/e)` realizan inicializaciones paralelas:

- `h(child)`: asigna `m0 = child`, pone `Y = true`, limpia `D`, reinicia `o/p/S) y establece `n = 3`.
- `z(owner)`: asigna `D = owner`, limpia `m0`, pone `Y = true`, reinicia `o/p/S) y establece `n = 3`; además toma coordenadas del propietario para inicializar el seguimiento.

En el árbol Smali #37 no aparecen invocaciones directas de `h(b0/u)` ni `z(b0/e)`; sí aparecen sus definiciones y efectos. Se conservan como rutas implementadas en el cliente, pero no se afirma que se activen en el flujo normal observado.

#### 98.3. Finalización local y reinicio desde la definición

En `b0/u.D()` hay una secuencia local distinta del reset de red `C()`:

1. El método actualiza el estado de movimiento/animación y un contador `q`.
2. Cuando `q > 0`, lo decrementa en un tick.
3. Cuando el decremento alcanza cero, activa `A = true`.
4. En una actualización posterior, la rama `A) limpia la bandera. Si `J == true`, elimina de `b0/l.G1` las instancias cuyo `w) coincide con el ID de esta instancia.
5. Reinicia `o = 0), `p = 0), `k = 0), `j = 0).
6. Recupera `Z/x.d` y lo asigna a `h`.
7. Pone `n = 0) y `v = 0), y termina el tick.

La asignación local `h = Z/x.d` **no llama a E() en esa misma rama**. En consecuencia, el valor de `f0` y la textura/estado visual derivados pueden permanecer con el cálculo previo hasta que otra ruta ejecute `E()`.

Esto debe distinguirse de `b0/u.C()`, que es el reset invocado por outer -95/6: activa `l0`, asigna `h = 0), `n = 1), `o = -3), `p = -l) y `q = 0). Son dos resets diferentes, con orígenes y valores distintos.

#### 98.4. Métodos auxiliares con efecto limitado

- `A(short)` solo activa `a = true) y guarda el short en `b); no se encontró llamada directa en el árbol Smali recuperado.
- `w()` limpia `o0).
- `x()` pone `g = 0) si era distinto de cero.
- `y()` limpia `p0).
- Ninguno de estos métodos, en su cuerpo inspeccionado, serializa un paquete.

#### 98.5. Consecuencias para la réplica

- No equiparar `B()` con un evento remoto único.
- Mantener separado el reset de red `C()` del reinicio autónomo de `D()`.
- Preservar el orden: el contador llega a cero, marca `A), y el reinicio completo sucede en un tick posterior.
- Preservar que la restauración de `h) desde `Z/x.d` no recalcula inmediatamente `f0).
- No eliminar objetos de `G1` salvo bajo la guarda `J == true) de esa rama concreta.
- No traducir `n/v/o/p/q) a nombres funcionales hasta completar el mapa de escritores, lectores y renderizadores.

#### 98.6. Fuentes y alcance

- `smali/b0/u.smali`: `B()`, `C()`, `D()`, `F()`, `A(short)`, `h(b0/u)`, `z(b0/e)`, `w()`, `x()`, `y()`.
- `smali/b0/e.smali`: `X0()`.
- Barrido de invocaciones directas en los 580 archivos Smali recuperados de REA #37.
- Sin contraste de código fuente con REA #38 ni tráfico real. La ausencia de una invocación directa no excluye reflexión, callbacks indirectos o rutas no presentes en el artefacto.


### 99. Serialización de selección contextual desde E0/I0: outer 0x36 y outer -60 (REA #37)

**Objetivo:** seguir los consumidores de la selección local `E0` y distinguir los paquetes de selección contextual del paquete de movimiento outer -7. Se documenta el formato observado, no se asigna un nombre funcional a la acción.

#### 99.1. Cadena de ejecución

- `b0/e.e1()` procesa el contexto de selección asociado a `B2/C2), el índice `l2` y las definiciones de opciones `Z/L`.
- Cuando la selección alcanza la última entrada de la secuencia `H0()`, `e1()` llama a `b0/e.u0()`.
- `u0()` toma el contexto `Z/M) desde `C2` o desde `z2.l), y prepara el arreglo `D2:[Z/g]` que enlaza cada referencia con el canal de conexión correspondiente.
- En la rama `f0 == true), construye dos vectores temporales: uno para el objeto seleccionado `E0` y otro para la entidad seleccionada `I0`. La construcción es excluyente: si `I0` existe agrega esa entidad; en caso contrario agrega `E0` si existe. No agrega ambos desde esta rama.
- Si `f0 == false), reconstruye `D2` a partir de `L0) o `M0) y limpia el arreglo fuente; esa rama no envía los paquetes descritos a continuación.

#### 99.2. Solo objeto E0: outer 0x36

Cuando el vector de objetos tiene entradas y el vector de entidades está vacío, crea outer **0x36** y serializa cada objeto:

- Si `b0/u.J == false`, escribe `w` como signed byte.
- Si `b0/u.J == true`, escribe primero signed byte `-1` y luego `w` como int32.

No se escribe un contador inicial en esta rama. El método recorre las entradas presentes en el vector. El payload no incluye `h), `i), el porcentaje `f0) del objeto ni sus coordenadas `j/k).

#### 99.3. Solo entidad I0: outer -60 (0xC4)

Cuando el vector de objetos está vacío y el vector de entidades tiene entradas, crea outer **-60** y escribe, por cada entidad, su ID `b0/e.y` como int32.

Tampoco se escribe un contador inicial en esta rama. El payload es una secuencia de IDs de entidad.

#### 99.4. Rama combinada y alcance real

El método contiene una rama combinada para vectores de objetos y entidades simultáneamente no vacíos. Esa rama seleccionaría outer -4 o outer 0x43 según el modo, escribiría el conteo de objetos, sus IDs `w), después los IDs int32 de entidades y un byte final `x` del jugador local. Sin embargo, la construcción previa de los vectores en este mismo método es excluyente (`I0` tiene prioridad; `E0` solo se agrega en el `else`), por lo que no se ha demostrado que esa rama combinada sea alcanzable por el flujo normal de esta invocación. Se conserva como rama codificada, no como paquete de uso confirmado.

#### 99.5. Guardas y distinciones

- La rama de envío requiere `f0 == true), contexto `Z/M) válido y `L2 == false). Tras el intento, el método activa `L2); el envío está protegido por un bloque de excepción.
- Outer -60 y outer 0x36 son distintos de outer -7 (movimiento incremental).
- El cliente también recibe outer -4 como eliminación de entidad en otra dirección del protocolo. El uso outbound de outer -4 que aparece en la rama combinada debe mantenerse separado por dirección y contexto; no se debe fusionar con el parser inbound de eliminación.
- No se ha identificado todavía el significado del comando en el servidor ni la respuesta asociada. No llamarlo «recoger», «interactuar», «seleccionar habilidad» o «atacar» sin otra prueba.

#### 99.6. Fuentes y alcance

- `smali/b0/e.smali`: `e1()` y `u0()`.
- REA #37, árbol de 580 archivos Smali.
- Evidencia estática del cliente solamente; sin tráfico real y sin contraste de código con REA #38.


### 100. Índice de serializers outbound centralizados en a0/b (REA #37)

**Propósito:** inventariar los métodos de `a0/b.smali` que construyen o devuelven mensajes `LY/a`. Es un índice de navegación para el análisis posterior, no reemplaza la lectura de cada rama ni afirma que todos los paquetes salgan por esta clase. Los tipos de escritura listados son las operaciones `DataOutputStream` encontradas en el cuerpo; algunos métodos tienen ramas condicionales, bucles o escrituras de bytes crudos.

| Método | Outer | Escrituras detectadas en orden de código |
|---|---:|---|
| `Z(byte)` | -29 (0xE3) | byte |
| `a0(byte)` | -28 (0xE4) | byte |
| `B()` | -38 (0xDA) | sin payload |
| `C(byte,int)` | -80 (0xB0) | byte, int32 |
| `C0(byte)` | -45 (0xD3) | byte |
| `E(int)` | -76 (0xB4) | byte |
| `E0(int,int)` | -30 (0xE2) | byte, byte, short |
| `F(short)` | -32 (0xE0) | short |
| `F0(byte)` | -41 (0xD7) | byte |
| `G(byte,int,String)` | -46 (0xD2) | byte, short, modified UTF |
| `G0()` | -87 (0xA9) | sin payload |
| `H(short)` | -66 (0xBE) | short |
| `I(byte,byte)` | -103 (0x99) | byte, byte |
| `K0(byte,byte,byte,short)` | -43 (0xD5) | byte, byte, byte, short |
| `L(byte,byte)` | -40 (0xD8) | byte, byte |
| `M()` | -33 (0xDF) | sin payload |
| `N(int)` | -79 (0xB1) | int32 |
| `O(byte)` | -74 (0xB6) | byte |
| `R(byte,int,byte,int)` | -86 (0xAA) | byte, int32, byte, int32; existe rama adicional de byte |
| `S(Vector)` | -111 (0x91) | short y modified UTF dentro de bucle |
| `T(byte,int)` | -49 (0xCF) | int32, byte |
| `U(byte,int,byte,int,int)` | -100 (0x9C) | byte, short, byte, int32, int32; ramas adicionales short/byte/int32 |
| `W()` | -101 (0x9B) | modified UTF, byte |
| `X(byte)` | -34 (0xDE) | byte |
| `Y(int,int,int)` | 22 (0x16) | byte, byte, byte |
| `b0(int)` | -30 (0xE2) | byte, int32 |
| `c(byte,byte)` | -127 (0x81) | byte, byte |
| `c0(int)` | 33 (0x21) | short |
| `d(int,int)` | 127 (0x7F) | byte, short |
| `d0()` | 29 (0x1D) | sin payload |
| `e()` | 126 (0x7E) | modified UTF |
| `e0(byte)` | -108 (0x94) | byte |
| `f0(int)` | -20 (0xEC) | short |
| `g(byte,int)` | 6 (0x06) | byte, short |
| `g0(byte,byte,int)` | -59 (0xC5) | byte, byte, int32 |
| `h(byte[])` | -113 (0x8F) | byte y escritura de bytes crudos |
| `h0()` | -23 (0xE9) | sin payload |
| `i()` | -7 (0xF9) | byte, byte, short, short |
| `i0(int)` | 21 (0x15) | byte |
| `j(int,String)` | -72 (0xB8) | int32, modified UTF |
| `j0(int)` | -67 (0xBD) | int32 |
| `k(int)` | -54 (0xCA) | int32 |
| `l(byte,int,int,int)` | -57 (0xC7) | byte, int32, int32, int32 |
| `l0(int)` | 11 (0x0B) | short |
| `m(int,int,String)` | -51 (0xCD) | byte, modified UTF, int32 |
| `n(byte,int)` | -56 (0xC8) | int32, byte |
| `o0(byte,byte,short)` | 7 (0x07) | byte, byte, short |
| `q0(String)` | -47 (0xD1) | modified UTF |
| `r0(int)` | 34 (0x22) | short |
| `s0()` | -120 (0x88) | sin payload |
| `t0()` | -121 (0x87) | sin payload |
| `u0(array)` | -125 (0x83) | byte y modified UTF dentro de bucle |
| `v0(int,byte[])` | -110 (0x92) | byte, int32, short y bytes crudos |
| `w(byte,int)` | -99 (0x9D) | byte, int32 |
| `w0(int)` | -118 (0x8A) | int32 |
| `x0(String,String,String)` | 114 (0x72) | tres modified UTF |

#### 100.1. Notas de lectura

- Los valores negativos corresponden al byte firmado que aparece en Smali; se conserva también el hexadecimal del byte de red.
- `E0(int,int)` y `b0(int)` comparten outer -30 pero no tienen el mismo payload. No unificar ambas formas.
- `Z(byte)` y `a0(byte)` son fábricas de `LY/a`; su inclusión aquí identifica el byte de outer que reciben, no una operación de envío por sí sola.
- La tabla no resuelve semántica de servidor. Los nombres de métodos están ofuscados y no se usan como etiquetas de gameplay.
- La presencia de un método serializer no demuestra que se ejecute en el flujo de juego habitual. Para cada uno todavía hay que localizar los callsites, las guardas y la respuesta inbound.
- Algunos mensajes se construyen fuera de `a0/b` (por ejemplo en `b0/e`, `b0/l`, `b0/y` y los dispatchers), por lo que este inventario no es un catálogo global cerrado.

#### 100.2. Fuentes y alcance

- `smali/a0/b.smali`, barrido de todos los cuerpos de método que instancian o fabrican `LY/a`.
- REA #37, 580 archivos Smali.
- La secuencia de escrituras es un índice estático: no sustituye la documentación de ramas condicionales ni de bytes añadidos por helpers.


#### 100.3. Ampliación: métodos que usan las fábricas Z()/a0() en vez de new-instance

Una segunda pasada encontró siete métodos emisores adicionales que no aparecían en el barrido limitado a `new-instance LY/a`. Obtienen el paquete mediante `a0/b.Z(byte)` o `a0/b.a0(byte)` y después llaman a `Lg0/b.j(LY/a)`. Esta ampliación corrige el alcance del índice 100: la tabla principal era un inventario de constructores directos, no el inventario completo de emisores de `a0/b`.

| Método | Outer | Payload confirmado |
|---|---:|---|
| `H0()` | 8 (0x08) | vacío |
| `I0()` | 6 (0x06) | vacío |
| `J0()` | 7 (0x07) | vacío |
| `V(String,String,byte)` | 0 (0x00) | tres modified UTF (cuenta, clave, versión fija `2.5.0`) y un byte de modo |
| `k0(int)` | 10 (0x0A) | un byte |
| `o()` | 13 (0x0D) | vacío |
| `y0()` | 2 (0x02) | byte clienttype, byte de configuración, boolean false, int32 ancho, int32 alto, boolean false, boolean de `f0/a.u), modified UTF `platformName + "|2.5.0"` |

Los métodos `Z(byte)` y `a0(byte)` son fábricas de paquetes: escriben el byte recibido como primer byte interno del mensaje que crean. Por sí mismas no llaman al canal de envío. `V()` y `y0()` son dos usos distintos de la fábrica `Z()`: el primero construye la forma de autenticación/subcomando 0 y el segundo la forma de inicialización de lista de servidores/subcomando 2. No deben confundirse aunque compartan outer 0xE3.

#### 100.4. Recuento y límites corregidos

- 51 métodos aparecían en el primer barrido por construcción directa; dos de ellos son fábricas (`Z` y `a0`), no emisores finales.
- Se añadieron siete emisores que usan las fábricas: 56 métodos emisores identificados en `a0/b` en esta pasada.
- Este recuento no incluye mensajes construidos en otras clases ni garantiza que cada método sea alcanzable en la sesión normal.
- Algunos métodos públicos no muestran callsites directos en los 580 archivos recuperados. No se etiquetan como «muertos»: pueden pertenecer a rutas externas, callbacks indirectos o código heredado.


### 101. Equivalencia íntegra de los proyectos decodificados REA #37 y #38

**Hallazgo de verificación cruzada:** se recuperó ahora el artefacto completo `decoded-project-optimized.zip` de REA #38, que antes no estaba disponible en el entorno local. Se extrajeron ambos proyectos y se compararon archivo por archivo.

#### 101.1. Resultado exacto

| Comprobación | REA #37 | REA #38 | Resultado |
|---|---:|---:|---|
| Archivos Smali | 580 | 580 | todos idénticos |
| Archivos totales bajo `decoded/` | 3814 | 3814 | todos idénticos |
| Rutas presentes solo en #37 | 0 | — | ninguna |
| Rutas presentes solo en #38 | — | 0 | ninguna |
| Archivos con contenido/hash diferente | 0 | 0 | ninguno |
| `AndroidManifest.xml` SHA-256 | `6d5e29bbef457dd335c6183cec6349f4a77623acef3dc4af798fc90ba6c27642` | mismo | idéntico |

Se compararon rutas, tamaños y SHA-256 de los 3814 archivos extraídos. No se encontró una sola diferencia en código Smali, manifiesto, recursos, assets u otros archivos decodificados.

#### 101.2. Los APK originales sí tienen hashes distintos

Los SHA-256 del APK analizado por cada ejecución siguen siendo diferentes:

- REA #37: `ba8e035a9b95c9efd66c39f0f8f491ed124eb6a0b4eadc4b53587d2071a7206d`.
- REA #38: `02945b5e8041903f56e960bdc73ccc2a374d91780dedb4f726d0725cae4db71d`.

Los ZIP de los proyectos decodificados también tienen SHA-256 distintos porque el contenedor ZIP puede diferir en orden, compresión o metadatos; eso no contradice que los 3814 archivos internos extraídos sean idénticos.

#### 101.3. Consecuencia para la investigación

- Las conclusiones basadas en Smali, manifiesto, recursos y assets del proyecto decodificado #37 quedan ahora **contrastadas también contra #38**.
- Esto elimina la incertidumbre anterior de que #38 solo tuviera su informe REA sin fuente decodificada disponible.
- No demuestra que los APK binarios sean idénticos: sus hashes son distintos y no se ha aislado todavía qué diferencia de empaquetado/firma/ZIP explica esa variación.
- Tampoco demuestra nada sobre la implementación del servidor remoto.
- En adelante, para hallazgos del cliente basados en los 3814 archivos decodificados, el alcance correcto es REA #37 + #38, salvo que una sección indique una limitación distinta.

#### 101.4. Reproducibilidad local

- #37: `/mnt/data/rea37/project/decoded/`.
- #38: `/mnt/data/rea38/project/decoded/`.
- Smali #37: `/mnt/data/rea37/full/decoded/smali/`.
- Smali #38: `/mnt/data/rea38/full/decoded/smali/`.
- Artefacto #38 recuperado en esta sesión: `/mnt/data/rea-run-38.zip`.

La comparación fue realizada sobre archivos extraídos, no solo sobre tamaños o listas de nombres.


### 102. Índice global de constructores de mensajes fuera de a0/b (REA #37/#38)

**Objetivo:** ampliar el índice 100 al resto del proyecto decodificado. Se buscaron instancias de `LY/a` y llamadas al canal `Lg0/b.j(LY/a)` en los 580 archivos Smali. La tabla identifica constructores/emisores encontrados fuera de `a0/b`; las secuencias de escritura son un resumen de operaciones observadas en cada método, no una especificación completa de las ramas.

| Clase / método | Outer observado | Escrituras detectadas |
|---|---:|---|
| `Z/c.d()` | -16 (0xF0), -15 (0xF1), -30 (0xE2), 32 (0x20) | byte, int32, short, short, byte; cuatro ramas distintas |
| `Z/u.O0()` | -34 (0xDE) | byte |
| `a/b.a(...)` | -62 (0xC2) | byte |
| `b0/B.e(callback)` | 42 (0x2A) | nueve modified UTF en secuencia |
| `b0/K.g()` | -105 (0x97) | sin escritura explícita en el método |
| `b0/j.e(callback)` | -28 (0xE4) | byte, modified UTF, byte, byte |
| `b0/l.Q0()` | -85 (0xAB) | sin escritura explícita |
| `b0/l.b(String,String)` | 44 (0x2C) | modified UTF |
| `b0/l.f()` | -39 (0xD9) | sin escritura explícita |
| `b0/l.g()` | -114 (0x8E), -78 (0xB2) | int32 en cada rama |
| `b0/l.y(Z/K)` | -45 (0xD3) | byte, byte, short, short, byte, short, short |
| `b0/e.e0(...)` | -63 (0xC1) | short |
| `b0/e.u0()` | -4 (0xFC), 67 (0x43), 54 (0x36), -60 (0xC4) | ramas de byte/int32; detallado en sección 99 |
| `b0/e.z0(byte)` | 125 (0x7D) | byte |
| `b0/y.B()` | 112 (0x70) | byte |
| `b0/y.C()` | 69 (0x45), -107 (0x95) | sin escritura explícita |
| `b0/y.b(String,String)` | -104 (0x98), -71 (0xB9) | int32, modified UTF |
| `b0/y.e(callback)` | 18 (0x12), -50 (0xCE) | dos int32 |
| `b0/y.o1()` | -91 (0xA5), -96 (0xA0) | byte, modified UTF, byte |
| `b0/y.v()` | -55 (0xC9) | sin escritura explícita |
| `b0/y.w()` | -81 (0xAF) | tres bytes |
| `a0/a.l(boolean)` | 126 (0x7E) | byte, byte, boolean, int32, int32, boolean, boolean, dos modified UTF |
| `f0/a.e(callback)` | 27 (0x1B), 13 (0x0D), 50 (0x32), 37 (0x25), rama dinámica, 77 (0x4D), 76 (0x4C), 53 (0x35) | int32, short, byte, int32, modified UTF, int32, int32, modified UTF |
| `m/l.b(String,...)` | 66 (0x42) | modified UTF |

#### 102.1. Interpretación y límites

- Los valores de outer son los bytes usados al construir cada `LY/a`; se muestran en decimal firmado y hexadecimal.
- Algunos métodos construyen varios outer IDs mediante ramas internas; no son necesariamente una única forma de payload.
- Los métodos sin escrituras explícitas pueden enviar un paquete vacío, delegar la escritura a un helper o utilizar un flujo ya preparado. No se debe concluir que su payload sea vacío sin seguir el método completo.
- En `b0/y`, `f0/a`, `Z/c) y `b0/l), las ramas de callback pueden compartir método contenedor; cada outer debe rastrearse con su condición y argumento concreto.
- Los paquetes de este índice no deben etiquetarse por nombre de clase ni por nombre de método. Sus significados siguen dependiendo de callsites, parser inbound, actualizaciones de estado y texto de interfaz.
- Se excluyeron constructores de `LY/a` que solo devuelven un objeto sin enviarlo, y coincidencias de bibliotecas que no llaman al canal de juego.

#### 102.2. Evidencia y alcance

- Barrido de los 580 archivos Smali del proyecto decodificado.
- El proyecto #37 y #38 es idéntico archivo por archivo (sección 101), por lo que este inventario aplica a ambas decodificaciones.
- La tabla es un índice global inicial; aún falta convertir cada fila en una especificación completa de payload y correlacionarla con sus respuestas inbound.


### 103. Esquema completo de Z/x: parámetros de movimiento, etiqueta, valor inicial y recursos Mob (REA #37/#38)

**Objetivo:** seguir todos los campos de la definición `Z/x` que alimenta las instancias `b0/u`. El parser y los consumidores permiten clasificar varios usos técnicos, aunque no autorizan nombres de gameplay para cada byte.

#### 103.1. Registro NRmap y orden exacto

El parser `a0/a.b(DataInputStream)` llena `b0/u.r0:[Z/x]`. Por cada definición, el orden leído es:

1. signed byte `c`.
2. modified UTF `e`.
3. signed int64 `d`.
4. signed byte `a`.
5. signed byte `b`.
6. signed byte `g`.

El campo `f:Lm/f` no llega en ese registro: se inicializa de forma diferida al necesitar los recursos de la definición.

#### 103.2. Usos confirmados de los campos

| Campo | Tipo | Uso observado en el cliente |
|---|---|---|
| `a` | signed byte | Se usa como tolerancia/radio alrededor de la coordenada de referencia `r) en varias ramas de movimiento de `b0/u.D/F/G`. Las comparaciones usan `r ± a`; también participa en decisiones de dirección/retorno. No es el ID de la definición. |
| `b` | signed byte | Parámetro numérico en las fórmulas de desplazamiento/animación de `b0/u.G) y `b0/x.G); en ciertas ramas se combina con el ID `w) módulo 2 o con el contador global de frames. |
| `c` | signed byte | Selector de ramas de comportamiento en `b0/u.B/D/F/G). Valores específicos cambian las reglas de movimiento/estado; por ejemplo, `B()` solo aplica el ajuste de posición cuando `c != 0). No se le asigna etiqueta funcional sin tabla completa de estados. |
| `d` | signed int64 | Valor que `b0/u.D()` restaura en `h) durante el reinicio autónomo. Es la fuente local de reinicialización del valor que alimenta la ecuación h/i. |
| `e` | modified UTF | Texto visible asociado a la definición. El renderer de `b0/l.j0()` lo presenta junto al valor temporal formateado de `h). |
| `f` | `Lm/f` | Caché/objeto de recursos cargados para la definición: archivo `data` y textura `img.png) de la familia Mob. |
| `g` | signed byte | Parámetro adicional leído del registro y consumido por ramas de `b0/u.F()` que gobiernan movimiento/animación. Su semántica nominal exacta sigue abierta. |

#### 103.3. Carga diferida de recursos y petición outbound

`b0/u.n()` resuelve la definición por el índice `C) de la instancia:

- Construye la ruta raíz `/Mob/{C}`.
- Si existe el recurso raíz, carga `/Mob/{C}/data` en `Z/x.f) mediante `Lm/f.c(path)`.
- Resuelve `/Mob/{C}/img.png` y lo guarda en `Z/x.f.a`.
- Si no existe el recurso raíz local, llama a `La0/b.l0(C)`: outer **11 (0x0B)** con un signed short que contiene el índice de definición.
- Mantiene una lista de índices ya cargados en `b0/u.s0`. Cuando la lista supera 15 entradas, invalida el objeto `f) del índice más antiguo y lo elimina de la lista; luego añade el índice actual.

Este camino es una petición de recurso Mob por índice de definición. No es el outer -32 de imágenes de fondo ni el sistema genérico outer -74. El código inspeccionado identifica la petición y la caché local, pero no se ha emparejado todavía la respuesta inbound específica de outer 11.

#### 103.4. Relación con la ecuación de progreso

- `d) alimenta `h) cuando `D()) reinicia localmente una instancia.
- `e) es el texto que acompaña visualmente al tiempo `h).
- `h/i) sigue calculándose por `E()) como porcentaje entero; la definición `Z/x) aporta el valor de reinicio y metadatos de movimiento/visualización, no cambia la aritmética.
- Los bytes `a/b/c/g) afectan comportamiento y movimiento, no el cálculo directo h/i según los consumidores localizados.
- No se ha demostrado que `d) sea siempre la duración total ni que `h) represente tiempo restante en todos los subtipos; el renderer confirma formato temporal y barra, pero no la etiqueta funcional del proceso.

#### 103.5. Fuentes y alcance

- `smali/a0/a.smali`: parser `b(DataInputStream)` de definiciones NRmap.
- `smali/Z/x.smali`: esquema de campos.
- `smali/b0/u.smali`: `n()`, `B()`, `D()`, `F()`, `G()`.
- `smali/b0/x.smali`: consumidor adicional de `b) y `f).
- `smali/b0/l.smali`: presentación del texto `e).
- Proyecto decodificado #37 y #38, idénticos en los 3814 archivos.


### 104. Respuesta inbound outer 11: cierre de la petición de recursos Mob Z/x (REA #37/#38)

**Hallazgo:** el parser central `a0/a.n(LY/a)` contiene una rama directa para outer **11 (0x0B)**. Esta rama coincide con la petición `La0/b.l0(C)` de la sección 103 y permite emparejar solicitud y respuesta en el cliente.

#### 104.1. Payload inbound y orden exacto

La rama consume:

1. signed short `id`: índice de definición `Z/x).
2. signed byte `mode`.
3. Bloque de datos Mob:
   - si `mode != 0), lee un bloque de bytes con `M/a.O(LY/a)` y llama a `Lm/f.e(mode, bytes)`;
   - si `mode == 0), llama a `Lm/f.b(DataInputStream)` sobre el stream del mensaje.
4. Bloque de imagen mediante `M/a.O(LY/a)`: lee un int32 de longitud; si longitud > 1, reserva ese número de bytes y llama a `DataInputStream.read(byte[])`; si no, devuelve null. Si hay bytes, los decodifica con `Ld0/a.a(bytes)` y los asigna a `Z/x.f.a`.
5. signed byte `frameMode`, guardado en `Lm/f.g`.
6. Si `frameMode == 1) o `frameMode == 2), llama a `a0/a.s(message,id)`:
   - signed-byte cantidad de grupos;
   - por grupo, signed-byte cantidad de valores;
   - por valor, un signed byte;
   - almacena el arreglo `int[][]` en `La0/a.f` usando `String.valueOf(id)` como clave.

El modo de bloque `mode == 1) dentro de `Lm/f.e` hace que cada registro `Lm/k` lea además un unsigned byte para su campo `b`; otros valores no ejecutan esa lectura adicional en esa posición. No colapsar las dos rutas de parseo en un único formato sin conservar esta condición.

#### 104.2. Propagación a instancias activas

Después de cargar los recursos, el handler recorre:

- `b0/l.G1`: para cada `b0/u) con `C == id), copia `Lm/f.h` a `t) y `Lm/f.i` a `u`.
- `b0/l.D1`: si una entidad tiene `F0) y ese objeto tiene `C == id), actualiza sus dimensiones `t/u) del mismo modo.
- El `F0) del jugador local: si su `C == id), actualiza también `t/u).

Por tanto, el recurso recibido no solo llena la caché global de definición: actualiza parámetros de tamaño de instancias ya activas que referencian ese índice.

#### 104.3. Contrato request/response ahora confirmado

| Dirección | Outer | Payload |
|---|---:|---|
| Cliente → servidor | 11 (0x0B) | signed short `C` de la definición Mob |
| Servidor → cliente | 11 (0x0B) | signed short ID, byte mode, datos Mob (ruta condicional), imagen length-prefixed, byte frameMode y, opcionalmente, tabla de grupos/bytes |

El mismo outer ID se usa en ambas direcciones con formas de payload distintas. La petición no contiene imagen ni datos de definición; el servidor entrega ambos en la respuesta.

#### 104.4. Límites

- El cliente demuestra el formato esperado y cómo consume los recursos; no demuestra cómo el servidor genera/almacena los datos.
- La lectura de imagen usa un único `read(byte[])` después del length, no un bucle explícito de lectura completa. Al implementar un parser compatible, separar la fidelidad del formato wire del comportamiento accidental de lectura parcial del cliente.
- No se asignan significados funcionales a `mode), `frameMode) ni a los campos internos `Lm/k) más allá de los efectos concretos descritos.

#### 104.5. Fuentes y alcance

- `smali/a0/a.smali`: handler outer 11 y `s(LY/a,int)`.
- `smali/M/a.smali`: `O(LY/a)`, bloque de bytes length-prefixed.
- `smali/m/f.smali`: `b(DataInputStream)` y `e(byte,byte[])`.
- `smali/b0/u.smali`: solicitud lazy `n()`.
- `smali/a0/b.smali`: serializer `l0(int)`.
- Proyecto decodificado #37/#38, idéntico archivo por archivo.


### 105. Respuesta inbound outer -32: cierre de la descarga de imágenes mapBackGround (REA #37/#38)

**Hallazgo:** el parser central `a0/a.n(LY/a)` asigna outer **-32 (0xE0)** a `:pswitch_c`. Esta rama empareja con la solicitud ya documentada en sección 42 y separa este recurso del sistema Mob outer 11.

#### 105.1. Payload inbound

Orden exacto de lectura:

1. signed short `resourceId`.
2. int32 `length`.
3. `length` bytes de imagen, leídos en una única llamada `DataInputStream.read(bytes,0,length)`.
4. Decodifica los bytes con `Ld0/a.a(bytes)`.

La imagen decodificada se almacena en la caché estática `h0/a.m`, con clave decimal `resourceId`.

Si la lectura/decodificación falla, la rama guarda una imagen placeholder de error en esa misma caché. El código continúa con el flujo de handler y no trata el fallo como si el recurso válido hubiera sido recibido.

#### 105.2. Persistencia y notificación a consumidores

Cuando la imagen se obtiene correctamente:

- Si `La0/b.h > 1), persiste los bytes bajo el nombre `{La0/b.h}bgItem{resourceId}` mediante `LM/a.Y(name,bytes)`.
- Llama a `LM/a.d(resourceId,image)`, que registra/distribuye el recurso en el sistema local.
- El renderer `h0/a` usa esa caché y el nombre de asset para las instancias de fondo de la sección 42.

#### 105.3. Contrato request/response

| Dirección | Outer | Payload |
|---|---:|---|
| Cliente → servidor | -32 (0xE0) | signed short resourceId |
| Servidor → cliente | -32 (0xE0) | signed short resourceId, int32 length, bytes de imagen |

El mismo outer ID se usa en ambas direcciones con payload distinto. Esta pareja queda confirmada en el cliente.

#### 105.4. Distinción respecto a otros recursos

- Outer -32 entrega una imagen de fondo por ID.
- Outer 11 entrega definición Mob, imagen Mob y opcionalmente tablas de frames.
- Outer -74 gestiona el sistema genérico de transferencias/recursos ya descrito en secciones 47 y 54.
- No fusionar estos tres canales en una única respuesta genérica de archivo.

#### 105.5. Límites y fuente

El cliente demuestra el formato que solicita y el que espera recibir, pero no demuestra la implementación de almacenamiento del servidor. La lectura de imagen usa un único `read(byte[],0,length)`, sin bucle explícito para completar lecturas parciales.

Fuente: `smali/a0/a.smali` (`:pswitch_c` dentro de `n(LY/a)`), `smali/a0/b.smali` (`F(short)`), `smali/h0/a.smali` (caché/render). Proyecto #37/#38 idéntico.


### 106. Formato binario interno de los recursos Mob: Lm/f, Lm/k y grupos de frames (REA #37/#38)

**Objetivo:** documentar cómo se interpreta el bloque de datos que llega en outer 11, sin confundir los campos homónimos de `Lm/f` con los longs `b0/u.h/i` de progreso.

#### 106.1. Tabla de recortes/sprites: Lm/k

El primer campo del bloque es un signed byte `N`, seguido de N registros `Lm/k`. Cada registro contiene:

| Campo | Lectura en modo normal | Lectura cuando outer 11 `mode == 1` |
|---|---|---|
| `a` | signed byte | signed byte |
| `b` | unsigned byte convertido a short | unsigned byte convertido a short |
| `c` | unsigned byte convertido a short | unsigned byte convertido a short |
| `d` | unsigned byte convertido a short | unsigned byte convertido a short |
| `e` | unsigned byte convertido a short | unsigned byte convertido a short |

Corrección importante: la ruta alternativa `Lm/f.e(mode,bytes)` lee `b/c` como unsigned bytes solo cuando `mode == 1); para otros valores los lee como signed shorts. `d/e` siguen siendo unsigned bytes en ambos casos. La ruta `Lm/f.b(DataInputStream)` lee siempre la forma compacta de bytes.

#### 106.2. Grupos de frames: LH/b

Después de los registros `Lm/k`, el parser lee un signed short `G` que determina la cantidad de grupos `LH/b`. Para cada grupo:

1. signed byte `F`: cantidad de frames.
2. Reserva tres arreglos de longitud F:
   - `short[] x` (guardado en `LH/b.c`);
   - `short[] y` (guardado en `LH/b.b`);
   - `byte[] spriteIndex` (guardado en `LH/b.d`).
3. Por cada frame lee, en orden, signed short x, signed short y y signed byte spriteIndex.

El `spriteIndex` se usa para consultar el arreglo `Lm/k`. En el primer grupo, el parser calcula los límites geométricos de los frames usando x/y y los tamaños `d/e` del recorte referenciado. Los resultados se guardan en `Lm/f.h) y `Lm/f.i).

**Importante:** `Lm/f.h/i` son dimensiones derivadas del recurso Mob. No son los longs `b0/u.h/i` usados en la ecuación de progreso.

#### 106.3. Tabla final de índices de animación

Tras los grupos, el parser lee un signed short `A` y reserva `short[A]` en `Lm/f.d`.

- Para el formato Mob normal, `Lm/f.f` queda en su valor inicial 0; se leen A signed shorts directamente en `d`.
- En la ruta general compartida, si `Lm/f.f >= 0xC9` (201), el parser construye además 16 grupos `e[][]` a partir de esos shorts, con agrupación especial alrededor del umbral 500. Esa rama existe en el parser común de efectos, pero no se activa con el `Lm/f` nuevo creado por `b0/u.n()` para un recurso Mob normal, donde `f) no se asigna.
- El parser atrapa excepciones y retorna; por ello una implementación compatible debe validar longitudes y no asumir que una tabla truncada quedó completa.

#### 106.4. Conexión con el tamaño de las instancias b0/u

Al recibir outer 11, el handler copia `Lm/f.h/i` a `b0/u.t/u` para cada instancia que usa el mismo índice `C). Esas dimensiones luego sirven al renderer/layout de la instancia. El progreso `h/i) de `b0/u` es un par de longs distinto, guardado en otros campos y procesado por `E()`.

#### 106.5. Fuentes y alcance

- `smali/m/f.smali`: `b(DataInputStream)`, `e(byte,byte[])`.
- `smali/m/k.smali`: cinco campos enteros del recorte.
- `smali/a0/a.smali`: outer 11 y copia de dimensiones.
- Proyecto decodificado #37/#38 idéntico.


### 107. Manifiesto Android y arranque real de MainActivity (REA #37/#38)

**Objetivo:** documentar el contenedor Android que ejecuta el cliente, separado del protocolo de juego.

#### 107.1. Identidad y componentes declarados

- Package: `com.bluedragonss.boysss`.
- Manifest compileSdk/platformBuildVersion: 36; `installLocation="preferExternal"`.
- Actividad launcher: `com.blue.dragonball.MainActivity`, exportada y declarada `screenOrientation="sensorLandscape"`.
- Actividades auxiliares no exportadas: `ProxyBillingActivity`, `ProxyBillingActivityV2`, `GoogleApiActivity`.
- Servicios/receptor no exportados de Google DataTransport: `TransportBackendDiscovery`, `JobInfoSchedulerService`, `AlarmManagerSchedulerBroadcastReceiver`.
- Billing Client declarado como versión 7.0.0.
- `allowBackup=true).

Permisos declarados: INTERNET, DISABLE_KEYGUARD, READ_PHONE_STATE, ACCESS_NETWORK_STATE, BILLING y permiso propio de dynamic receiver con protección signature. No aparecen permisos de ubicación ni almacenamiento general en este manifiesto.

#### 107.2. Inicio de la actividad y renderizado

`MainActivity.onCreate()` realiza, en orden general:

1. Llama a `Activity.onCreate()` dos veces en el Smali recuperado.
2. Solicita ventana sin título y activa la bandera de pantalla completa.
3. En Android 11/API 30 o superior aplica flags de UI inmersiva mediante `setSystemUiVisibility(0x1706)`.
4. Guarda el `AssetManager` y la instancia estática de actividad.
5. Crea la vista principal `f0/a`, que hereda de `SurfaceView`, prepara su `SurfaceHolder`, y registra un `SurfaceHolder.Callback`.
6. Captura ancho y alto del display y calcula el factor global de recursos `La0/b.h` según umbrales de resolución.
7. Construye un `RelativeLayout` raíz, agrega la SurfaceView y un `ScrollView` con otro `RelativeLayout` para overlays/UI, y establece el contenedor como content view.
8. Inicializa objetos globales de escena/UI, incluido el gestor `b0/G`.

La orientación declarada es sensorLandscape, no una orientación fija absoluta: permite que Android seleccione una orientación landscape según el sensor, respetando la restricción horizontal.

#### 107.3. Hilos auxiliares y eventos de entrada

- `MainActivity.c(int,Lg0/g)` crea un hilo `p/a` con modo 0 y lo inicia.
- `p/a.run()` prepara un Looper y envía un mensaje vacío 0 al Handler `p/b). La otra rama hace lo mismo con el modo 1.
- `dispatchTouchEvent()` enruta ciertos eventos de overlays y puede iniciar el mismo hilo en modo 1, además de enviar el estado al gestor correspondiente.
- `MainActivity.run()` está vacío; no es el bucle principal de juego.
- El SurfaceView y su callback son la ruta de renderizado; no confundir el Handler de UI con el loop de escena `f0/a`.

#### 107.4. Billing separado del protocolo de juego

- `MainActivity.a()` llama a `InapV3.handleAllPurchases()`.
- `MainActivity.b(LY/a)` lee un modified UTF y dos bytes de un mensaje, y llama a `InapV3.consumePurchase(UTF)`.
- `onDestroy()` vacía la colección de overlays, termina el proceso con `killProcess(myPid())`, llama al cierre de Activity y cancela el componente Billing.

Esto confirma integración de compras in-app, pero no convierte esos mensajes de billing en paquetes de autenticación del servidor de juego.

#### 107.5. Alcance y fuente

- `AndroidManifest.xml`.
- `smali/com/blue/dragonball/MainActivity.smali`.
- `smali/p/a.smali`, `smali/p/b.smali`.
- Proyecto decodificado #37/#38 idéntico. La sección describe el cliente Android, no el protocolo remoto.


### 108. Cierre del bloque res/info en el bootstrap de servidores (REA #37/#38)

La pasada completa de `a0/b.y0()` permite resolver la duda de la sección 11 sobre el posible aporte de `res/info`.

#### 108.1. Orden y rama real

Después de escribir el payload de dispositivo/configuración de outer -29, subcomando 2, el método hace:

1. Busca un recurso de classpath con `La0/b.class.getResourceAsStream("res\\info")`.
2. Si el stream es null, envía inmediatamente el paquete que ya está construido y lo libera.
3. Si el stream no es null, ejecuta `InputStream.read([B)` con el registro puesto a null y luego ejecuta `throw null`. No hay una escritura de bytes de `res/info` al `DataOutputStream` en esa rama.

#### 108.2. Verificación del recurso en el proyecto decodificado

Se buscó el recurso en todo el proyecto #37 y #38 (3814 archivos por proyecto). No existe una entrada `res/info` ni un recurso de classpath con ese nombre. Sí existe `assets/info.txt`, pero el código no referencia ese nombre ni lo abre desde assets.

Por lo tanto, para los proyectos decodificados analizados, la rama aplicable es la de stream null: el cliente envía outer -29/subcomando 2 con los campos ya enumerados en sección 11 y **no añade bytes de res/info**.

#### 108.3. Corrección del alcance

La mención anterior a `res/info` debe entenderse como una comprobación de recurso que no aporta datos al paquete en esta versión. No convertir `assets/info.txt` en parte del protocolo ni añadirlo al request.

Fuente: `smali/a0/b.smali`, método `y0()`; inventario completo de rutas en los proyectos decodificados #37/#38.


### 109. Inventario ampliado de outer 0x18 y límite del disparador 0x7F (REA #37/#38)

**Objetivo:** revisar la familia outer 0x18 más allá del subcomando 0x7F, y comprobar si el cliente construye una petición que explique el envío de la extensión de servidores.

#### 109.1. Enrutamiento

El dispatcher principal `a0/a.n(LY/a)` enruta outer **0x18** a `a0/a.y(LY/a)`. El handler lee primero un signed byte de subcomando. El subcomando **0x7F** delega a `a0/a.r(byte,message)`, que parsea y persiste la lista dinámica/extensión ya documentada en las secciones 12–13.

#### 109.2. Otros subcomandos observados en el mismo handler

| Subcomando | Lectura | Efecto cliente confirmado |
|---:|---|---|
| 0 | signed short | Asigna el valor a `b0/e.p4` del jugador local y llama a `h0/c.g()`. |
| 2 | int32, signed byte, signed short | Construye el texto `short + "," + byte`; carga/consulta el recurso `banner_{short}` y guarda el texto asociado al int32 en `f0/a.q0`. |
| 3 | signed short | Llama a `h0/h.a(short)` y guarda el valor en `m/a.O`. |
| 4 | modified UTF | Agrega el string a `f0/a.r0`. |
| 5 | signed byte submodo | Procesa uno de tres submodos detallados debajo. |
| 1 y otros | — | No se encontró una rama específica en este handler. |

Subcomando 5:

- Submodo 0: consume un modified UTF; luego lee un signed byte y lo asigna a `b0/l.p4` y `q4`; calcula `s4 = byte * 2` y pone `t4 = false`.
- Submodo 1: lee int32 segundos y signed byte `u4`; calcula `r4 = currentTimeMillis + segundos * 1000` y pone `t4 = true`.
- Submodo 2: lee dos signed bytes (`q4`, `p4`), un signed-byte count y, por registro, signed byte + modified UTF + signed short + int32. Construye strings compuestos y los agrega a `b0/l.v4`.

Los nombres semánticos de estos estados y colecciones siguen sin confirmarse; se documentan sus efectos y formatos, no una etiqueta de evento.

#### 109.3. Búsqueda de solicitud outbound para 0x7F

Se recorrieron los 580 archivos Smali y los constructores outbound de `LY/a`:

- No se encontró una petición del cliente cuyo outer sea 0x18 y cuyo primer byte interno sea 0x7F.
- El único constructor outbound outer 0x18 localizado está dentro del propio handler `a0/a.y`, en una rama interna que escribe dos bytes. Esa rama no escribe 0x7F y su condición/semántica no queda suficientemente establecida para etiquetarla como la solicitud de la lista.
- Por tanto, el parser 0x18/0x7F sigue siendo un **push/update inbound sin trigger outbound identificado** en el código estático recuperado.

Esto no prueba que el servidor lo envíe al azar ni identifica el evento remoto que lo dispara. Puede formar parte de un flujo de login, reconexión, temporizador o actualización de servidor; el cliente decodificado no permite elegir entre esas hipótesis sin tráfico autorizado o más evidencia de lifecycle.

#### 109.4. Conclusión

La familia outer 0x18 es multipropósito: el mismo outer transporta subcomandos de estado local, metadatos/recursos de interfaz y la actualización 0x7F de servidores. No tratar todo outer 0x18 como «lista de servidores». El subcomando 0x7F continúa sin petición correspondiente identificada.

#### 109.5. Fuentes y alcance

- `smali/a0/a.smali`: dispatcher, `y(LY/a)` y `r(byte,LY/a)`.
- Barrido outbound global de los 580 archivos Smali.
- Proyecto decodificado #37/#38 idéntico.


### 110. Respuesta principal de login: outer 1 (0x01) y resultado de autenticación (REA #37/#38)

**Hallazgo importante:** el dispatcher principal `a0/a.n(LY/a)` tiene una rama directa para outer **1 (0x01)**. Esta es la respuesta de login que faltaba identificar en las secciones de autenticación anteriores.

#### 110.1. Formato inbound

El payload empieza con un boolean:

- **boolean false:** lee un modified UTF y llama a `f0/a.A(String)`, que presenta ese string como mensaje de error mediante el gestor `b0/w` y la definición de texto localizada correspondiente.
- **boolean true:** entra en la rama de login aceptado:
  1. pone `h0/d.y = false` (desactiva el estado de progreso/espera del formulario);
  2. guarda cadena vacía en la preferencia `userAo{serverIndex}`;
  3. llama a `f0/a.j()`, que limpia el overlay/transitorio y llama a `b0/H.a()`;
  4. llama a `h0/d.j()`, que recalcula el estado de los campos/formulario usando las preferencias locales `acc`, `pass` y `userAo{serverIndex}`.

No se leen otros campos del payload en esta rama.

#### 110.2. Relación con los otros mensajes de autenticación

Mantener separados estos mensajes:

| Outer | Dirección | Función confirmada |
|---:|---|---|
| -29 (0xE3), subcmd 0 | cliente → servidor | Envío de usuario, contraseña, versión y byte de modo mediante `a0/b.V()`. |
| 1 (0x01) | servidor → cliente | Resultado principal: boolean éxito; si falla, UTF de error. |
| -102 (0x9A) | servidor → cliente | Byte de control; valor 1 reintenta con las preferencias locales `acc/pass`, valor 0 termina esa rama sin reintento. |
| -101 (0x9B) | servidor → cliente | Lee UTF, la guarda en `userAo{serverIndex}`, prepara la ruta de formulario/lista y vuelve a enviar `V(UTF,"",mode)`. |
| -100 (0x9C) | servidor → cliente | Actualiza listas `x0[][]) asociadas a entidades y refresca `b0/y`; no se etiqueta como resultado de login. |
| -103 (0x99) | bidireccional | Subcomandos de lista/acción documentados en secciones 24–31; no es el boolean de login. |

#### 110.3. Qué no demuestra outer 1

La rama de éxito no parsea aquí outer -30/0, el mapa -24, el grid -28 ni un ID de jugador. Por ello:

- Outer 1 confirma aceptación del login en la lógica del cliente.
- No es por sí solo el paquete de inicialización de jugador ni el de entrada al mundo.
- La transición de escena real sigue dependiendo de los mensajes posteriores de sesión/jugador/mapa ya documentados en las secciones 37–39.
- No se infiere que el servidor vacíe `userAo` por razones de seguridad; solo se registra que el cliente escribe una cadena vacía en esa preferencia.

#### 110.4. Fuente y alcance

- `smali/a0/a.smali`: comparación directa outer 1 y rama `:cond_17d/:cond_17e` de `n(LY/a)`.
- `smali/f0/a.smali`: `A(String)` y `j()`.
- `smali/h0/d.smali`: `j()` y flag `y`.
- `smali/M/a.smali`: respuestas auxiliares -101/-102.
- Proyecto decodificado #37/#38 idéntico.


### 111. Inventario de assets empaquetados y familias de recursos visuales (REA #37/#38)

**Objetivo:** registrar el inventario físico de recursos del proyecto decodificado y relacionarlo con los loaders ya identificados. No se asignan significados de gameplay a archivos solo por su nombre.

#### 111.1. Conteo global

| Área | Archivos |
|---|---:|
| `assets/` | 2842 |
| `res/` | 218 |
| `unknown/` | 43 |
| Total en esas tres áreas | 3103 |

Dentro de `assets/`:

- 2718 PNG.
- 26 WAV.
- 7 MP3.
- 3 TTF.
- 87 archivos sin extensión.
- 1 `info.txt` de 130 bytes.

El `info.txt` empaquetado es un archivo RAR v4 (no texto plano). No se encontró una referencia literal a `info.txt` en el Smali recuperado; no debe confundirse con el classpath `res\\info` de la sección 108.

#### 111.2. Directorios principales de assets

| Directorio | Archivos | Subfamilias visibles |
|---|---:|---|
| `x1/` | 407 | SmallImage, bg, e, effectdata, img, mainImage, myfont, radar, t |
| `x2/` | 313 | SmallImage, bg, e, effectdata, mainImage, myfont, radar, t |
| `x3/` | 1467 | SmallImage, bg, e, effectdata, img, mainImage, mapBackGround, myfont, pc, radar, t, tWater |
| `x4/` | 608 | SmallImage, bg, e, effectdata, img, mainImage, mapBackGround, myfont, pc, radar, t, tWater |
| `music/` | 3 | música empaquetada |
| `myfont/` | 7 | fuentes |
| `mymap/` | 6 | mapas base y tablas |
| `sound/` | 30 | efectos de sonido |

#### 111.3. Conteos por subfamilia x1–x4

| Familia | x1 | x2 | x3 | x4 |
|---|---:|---:|---:|---:|
| SmallImage | 2 | 2 | 2 | 3 |
| bg | 93 | 4 | 28 | 29 |
| e | 45 | 46 | 46 | 45 |
| effectdata | 52 | 52 | 53 | 52 |
| img | 8 | — | 9 | 9 |
| mainImage | 138 | 139 | 145 | 142 |
| mapBackGround | — | — | 265 | 265 |
| myfont | 26 | 27 | 27 | 27 |
| pc | — | — | 2 | 2 |
| radar | 24 | 24 | 24 | 24 |
| t | 17 | 17 | 856 | — |
| tWater | — | — | 8 | 8 |

Estos conteos describen rutas y archivos presentes, no la selección activa en una sesión. Los loaders ya inspeccionados usan el índice de cliente para rutas `/x{clientType}/...`; no asumir que todas las carpetas se cargan simultáneamente.

#### 111.4. Mapas base empaquetados

`assets/mymap/` contiene:

| Archivo | Tamaño |
|---|---:|
| `39` | 706 bytes |
| `40` | 706 bytes |
| `41` | 706 bytes |
| `mapTable39` | 62 bytes |
| `mapTable40` | 80 bytes |
| `mapTable41` | 50 bytes |

Los tres archivos numéricos corresponden al loader local `/mymap/{mapId}` documentado en sección 39; las tablas mapTable son recursos separados y todavía requieren un parser/consumidor completo antes de asignarles semántica.

#### 111.5. Relación con los loaders

- `effectdata/{id}`: utilizado por `m/e` para recursos de efectos, con rutas bajo `/x{clientType}/effectdata/{id}/data`.
- `mapBackGround/{id}.png`: utilizado por `h0/a` y la respuesta outer -32.
- `t/{tileSetId}...`: utilizado por el renderer de tiles `b0/J`.
- `tWater`: cargado por la inicialización de mapa `b0/l.Y()`.
- `mymap/{id}`: base local del grid, separada del grid vivo recibido por outer -28/15.
- `SmallImage`, `mainImage`, `radar`, `pc`, `img`, `bg`, `e`: familias presentes; sus consumidores se deben rastrear por ruta antes de darles nombres funcionales más específicos.

#### 111.6. Fuente y alcance

- Inventario físico del árbol `decoded/assets` y `decoded/res`.
- Proyecto decodificado #37/#38, idéntico archivo por archivo.
- Los nombres de carpetas no sustituyen el análisis de loaders ni demuestran qué recursos se solicitan en una sesión concreta.


### 112. Parser exacto de mapTable39/40/41 y colocación estática de fondos (REA #37/#38)

**Corrección/ampliación de sección 111:** los archivos `mapTable39`, `mapTable40` y `mapTable41` ya tienen parser y consumidores identificados.

#### 112.1. Formato binario

Ambos consumidores `b0/D.k(byte[])` y `b0/j.l(byte[])` recorren una lista de IDs de mapa y abren `/mymap/mapTable{mapId}`.

Cada archivo contiene:

1. signed short `count`.
2. `count` registros de tres signed shorts, en orden:
   - `backgroundResourceId`;
   - `tileX`;
   - `tileY`.

No hay cabecera adicional en los archivos presentes. Cada registro ocupa 6 bytes; el archivo total mide `2 + 6*count`.

#### 112.2. Registros decodificados del APK

| Tabla | Count | Registros (resourceId, tileX, tileY) |
|---|---:|---|
| mapTable39 | 10 | (0,2,11), (0,16,11), (2,9,13), (2,11,12), (3,14,14), (4,8,14), (4,15,14), (4,11,14), (1,16,17), (1,10,16) |
| mapTable40 | 13 | (41,3,13), (41,16,14), (42,7,13), (31,14,16), (31,11,10), (32,15,19), (32,12,13), (32,12,16), (32,12,19), (26,7,9), (27,8,10), (27,8,12), (27,7,15) |
| mapTable41 | 8 | (74,9,13), (74,11,14), (74,19,13), (74,3,14), (75,7,14), (75,15,14), (73,13,13), (73,1,13) |

Los tamaños confirman la estructura:
- mapTable39: 62 bytes = 2 + 6×10.
- mapTable40: 80 bytes = 2 + 6×13.
- mapTable41: 50 bytes = 2 + 6×8.

#### 112.3. Resolución y transformación de cada registro

Para cada registro, el loader:

1. Resuelve `backgroundResourceId` mediante `b0/J.a(short)` a una definición `h0/a`.
2. Si la definición existe, crea una nueva instancia `h0/a` y copia sus campos de recurso/metadata (`a/c/f/g/h)).
3. Convierte coordenadas de tile a píxeles: `pixelX = tileX * 24`, `pixelY = tileY * 24`, almacenadas en `d/e`.
4. Agrega la instancia a `Z/v.g[mapIndex]`.
5. Consulta la caché `h0/a.m` por resource ID. Si falta, intenta abrir `/mapBackGround/{resourceId}.png`; si no existe, registra placeholder y llama a `La0/b.F(short)`, outer -32 + ID.

Así, mapTable es una tabla local de colocación de fondos/recursos, no el grid de terreno principal `b0/J.g` ni el array de flags `b0/J.h`.

#### 112.4. Dos rutas de carga y contexto

- `b0/D.k(byte[])` se llama desde `MainActivity.onCreate()` con la lista fija [39,40,41], después de la inicialización de `b0/D`.
- `b0/j.l(byte[])` también carga las tablas y crea listas `Z/v.g`; forma parte de la inicialización singleton `b0/j.j()`.
- `b0/j.k(byte[])` es una rutina separada que carga `/mymap/{id}` y llena los arreglos locales de mapa `Z/v.a/b/e`. No es el parser de mapTable.
- En la instancia de APK analizada, las tablas 39–41 son recursos estáticos empaquetados y se cargan localmente; no requieren una respuesta de red para decodificar sus triples.

#### 112.5. Fuentes y alcance

- `smali/b0/D.smali`: `k([B)`.
- `smali/b0/j.smali`: `j()`, `k([B)`, `l([B)`.
- `smali/b0/J.smali`: definición `a(short)`.
- Datos crudos de `assets/mymap/mapTable39`, `mapTable40`, `mapTable41`.
- Proyecto decodificado #37/#38 idéntico.


### 113. Decodificación de los tres mapas base locales 39–41 (REA #37/#38)

**Ampliación de secciones 39 y 112:** los tres archivos numéricos de `assets/mymap/` se verificaron byte por byte con los loaders `b0/J.j()` y `b0/j.k(byte[])`.

#### 113.1. Formato y dimensiones

Cada archivo tiene 706 bytes:

1. byte 0: ancho = 32.
2. byte 1: alto = 22.
3. 704 bytes restantes: una celda por posición, en orden lineal row-major.

Se cumple `32 * 22 = 704` y `706 = 2 + 704`. Los loaders leen las dos dimensiones iniciales y consumen el resto como grid.

#### 113.2. Distribución de valores

| Archivo | Dimensiones | Celdas | Valor 0 | Valores distintos |
|---|---:|---:|---:|---:|
| 39 | 32×22 | 704 | 451 | 19 |
| 40 | 32×22 | 704 | 451 | 18 |
| 41 | 32×22 | 704 | 463 | 25 |

Los valores de celda son bytes sin signo en el loader `b0/j.k()`; los IDs no nulos son índices de tile/recurso para los consumidores locales. El valor 0 ocupa la mayoría de celdas, pero no se asigna un significado visual universal a cero sin verificar el renderer y el atlas de cada clientType.

Valores distintos observados:
- Mapa 39: 0, 2, 3, 4, 5, 6, 7, 8, 12, 13, 21, 22, 25, 26, 27, 35, 36, 37, 39.
- Mapa 40: 0, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 25, 26, 27, 38.
- Mapa 41: 0–11, 13–17, 19–26 (con huecos 12 y 18).

#### 113.3. Relación con mapTable

Los archivos 39/40/41 son grids base locales; los archivos mapTable39/40/41 son tablas separadas con colocaciones de fondos por `resourceId,tileX,tileY` (sección 112). No fusionar los 704 bytes de terreno con los triples de fondo.

#### 113.4. Alcance

- Datos crudos: `assets/mymap/39`, `40`, `41`.
- Loaders: `b0/J.j()` y `b0/j.k(byte[])`.
- Proyecto decodificado #37/#38 idéntico.
- El inventario confirma la estructura de los mapas base empaquetados; no demuestra que esos mapas sean los grids vivos de una partida, que siguen llegando por outer -28/subcomando 15.


### 114. Escala de assets mapBackGround entre x3 y x4 (REA #37/#38)

Se compararon los 265 PNG con el mismo nombre en `assets/x3/mapBackGround/` y `assets/x4/mapBackGround/`.

- Ambas carpetas contienen exactamente 265 nombres correspondientes.
- En los 258 pares sin redondeo, ancho y alto de x4 son exactamente 4/3 de x3.
- Los 7 pares restantes difieren solo por redondeo entero de las dimensiones; mantienen la misma proporción aproximada 4/3.
- Ejemplos: un recurso de 36×18 en x3 corresponde a 48×24 en x4; 48×39 corresponde a 64×52.

Esto confirma que x3 y x4 son variantes de resolución de la misma familia de fondos, no dos catálogos de contenido completamente diferentes. El cliente selecciona la familia `x{clientType}` a través del factor de recursos global; no escalar manualmente una imagen x3 si ya existe su variante x4.

El mismo principio debe comprobarse por separado para `mainImage`, `bg`, `img`, `t` y `effectdata`; no se extrapola automáticamente la relación exacta 4/3 a esas otras familias.

Fuente: dimensiones PNG calculadas para los 265 pares de `mapBackGround` en los proyectos decodificados #37/#38.


### 115. Semántica aritmética exacta de la ecuación h/i y vectores de prueba (REA #37/#38)

**Esta sección fija el contrato numérico para una futura réplica.** La fórmula no debe convertirse a float ni a porcentaje limitado.

#### 115.1. Instrucciones reales de Dalvik

En `b0/u.E()`:

1. Lee `h` como signed long.
2. Multiplica `h * 100` mediante `mul-long` (aritmética de 64 bits con overflow de dos complementos).
3. Divide mediante `div-long` usando `i) como signed long. La división entera trunca hacia cero.
4. El primer cociente se guarda en un registro temporal y no se utiliza.
5. Repite `h * 100 / i`, convierte el resultado con `long-to-int` y guarda el signed int en `f0`.

La ecuación efectiva es:

[
f0 = operatorname{int32}left(operatorname{trunc}_0left(
rac{operatorname{wrap64}(h 	imes 100)}{i}
ight)ight)
]

No hay conversión a float/double, redondeo al entero más cercano ni clamp a 0–100.

#### 115.2. Efectos derivados

- Si `f0 >= 100), copia `f0` a `g0`; si es menor, no limpia ni reinicia `g0`. El valor anterior puede persistir.
- Pone `i0 = 0` dos veces (asignación redundante).
- Selecciona `h0` según `f0`:
  - `f0 < 30`: `b0/l.N2`;
  - `30 <= f0 < 60`: `b0/l.O2`;
  - `f0 >= 60`: `b0/l.Q2`.
- Valores negativos entran en la primera rama. Valores mayores que 100 permanecen mayores que 100 y entran en la tercera.
- No existe guardia de `i == 0` dentro de `E()`: `div-long` lanza `ArithmeticException`. La excepción puede ser capturada por el caller, pero la función no produce un porcentaje alternativo.

#### 115.3. Vectores de prueba

| h | i | f0 esperado | Observación |
|---:|---:|---:|---|
| 0 | 100 | 0 | inicio |
| 29 | 100 | 29 | rama N2 |
| 30 | 100 | 30 | frontera N2/O2 |
| 59 | 100 | 59 | rama O2 |
| 60 | 100 | 60 | frontera O2/Q2 |
| 100 | 100 | 100 | actualiza g0 |
| 125 | 100 | 125 | no limita a 100 |
| -1 | 100 | -1 | negativo preservado |
| 1 | 3 | 33 | división truncada |
| 2 | 3 | 66 | división truncada |
| 1 | 0 | excepción | división por cero |
| Long.MAX_VALUE | 1 | -100 | overflow de h×100 antes de dividir |
| Long.MAX_VALUE | 100 | -1 | overflow de h×100 |
| Long.MIN_VALUE | 100 | 0 | producto wrap64 a cero |

#### 115.4. Requisitos de compatibilidad

- Implementar multiplicación signed 64-bit con wrap, no aritmética arbitraria de Python/BigInt sin máscara.
- Dividir signed truncando hacia cero, no floor division.
- Convertir a signed int32 al final, preservando los 32 bits inferiores.
- No limitar a [0,100].
- No reiniciar `g0` cuando `f0 < 100`.
- Mantener la selección de textura por umbrales exactos 30 y 60.
- Mantener el comportamiento de error cuando `i == 0`, o documentar explícitamente cualquier decisión de robustez que se aparte del cliente.

Fuente: `smali/b0/u.smali`, método `E()`; validación numérica independiente con emulación de overflow/división Java. Proyecto #37/#38 idéntico.


### 116. Cuándo se recalcula realmente f0: caché visual y actualizaciones parciales de h/i (REA #37/#38)

**Hallazgo:** `b0/u.E()` no se ejecuta en cada tick de escena. `f0` y la textura `h0` son resultados almacenados y se actualizan solo cuando una ruta llama explícitamente a `E()`.

#### 116.1. Call sites exhaustivos de E()

El barrido de los 580 archivos Smali encuentra llamadas a `b0/u.E()` en:

- Constructor base `b0/u.<init>`.
- Constructores de subclases `b0/a`, `b0/c`, `b0/d`, `b0/x`.
- Cinco puntos del parser central `a0/a.n(LY/a)`, asociados a ramas que asignan un nuevo `h) y luego recalculan `f0).

No hay llamada a `E()` dentro del método de tick `b0/u.D()`.

#### 116.2. Escrituras que no recalculan

Hay rutas que mutan `h) o `i) sin llamar a `E()` en esa misma rama:

- Una rama de `a0/a.n()` obtiene un índice unsigned byte en `b0/l.G1`, resuelve la instancia y lee un signed long que asigna a `i`; sale de la rama sin recalcular `f0`.
- `b0/u.C()` asigna `h = 0), `n = 1), `o = -3), `p = -l), `q = 0) y activa `l0), pero no llama a `E()`.
- El reset autónomo de `b0/u.D()` restaura `h = Z/x.d), `n = 0) y `v = 0), pero tampoco llama a `E()`.

En cambio, las ramas de `a0/a.n()` que escriben `h) en los otros puntos identificados llaman a `E()` inmediatamente después.

#### 116.3. Consecuencia observable

- `f0) no es una propiedad derivada recalculada continuamente; es una caché que puede quedar temporalmente desfasada respecto de los longs actuales `h/i`.
- Si solo cambia `i), la barra/textura no cambia hasta que otra ruta llame a `E()`.
- Después de `C()` o del reset autónomo de `D()`, la barra puede conservar el valor/texture anterior aunque `h) ya haya cambiado.
- Una réplica que recalcula `f0` cada frame será matemáticamente coherente, pero no reproducirá exactamente el timing visual del cliente.

#### 116.4. Recomendación de implementación compatible

Mantener dos capas:
1. Estado bruto autoritativo: longs `h/i) y demás campos.
2. Estado visual derivado/cacheado: `f0/g0/i0/h0), recalculado solo en los mismos eventos que invocan `E()`.

No actualizar la capa visual por cada tick salvo que se busque deliberadamente un comportamiento diferente del original.

#### 116.5. Fuentes y alcance

- Barrido de callsites `Lb0/u;->E()V` y escritores `Lb0/u;->h:J`, `i:J`.
- `smali/b0/u.smali`, `b0/a.smali`, `b0/c.smali`, `b0/d.smali`, `b0/x.smali`, `a0/a.smali`.
- Proyecto decodificado #37/#38 idéntico.


### 117. Outer -84 (0xAC): actualización aislada del denominador i de una instancia G1 (REA #37/#38)

Se identificó la rama `:pswitch_21` del parser `a0/a.n(LY/a)` en el packed-switch cuyo rango comienza en -0x58. Su posición corresponde a outer **-84 (0xAC)**.

Payload y efecto:

1. unsigned byte `index`.
2. Busca `b0/l.G1[index]` y lo trata como `b0/u`.
3. Si la instancia existe, lee un signed long y lo asigna directamente a `b0/u.i`.
4. Sale de la rama; no llama a `b0/u.E()` y no modifica `h).

Esto confirma que outer -84 actualiza el denominador de la ecuación h/i de una instancia por índice de vector. Debido al comportamiento de caché de sección 116, el valor visual `f0) no se recalcula en esa misma rama y puede quedar temporalmente basado en el `i` anterior.

No se asigna al long el nombre «duración total» sin una definición adicional; solo está confirmado que ocupa el campo `i) utilizado como divisor por `E()`.

Fuente: `smali/a0/a.smali`, `:pswitch_21` y `:pswitch_data_6`; proyecto #37/#38 idéntico.


### 118. Matriz de paquetes que mutan el progreso h/i y los estados de b0/u (REA #37/#38)

Esta matriz reúne los caminos de red ya identificados que afectan el par h/i, sus cachés visuales y los resets. Separa los paquetes que recalculan `f0) de los que dejan la caché visual intacta.

| Outer / subcomando | Payload relevante | Mutación | ¿Llama E()? |
|---|---|---|---|
| -84 (0xAC) | unsigned byte índice G1 + signed long | asigna el long a `i) | No |
| -95 (0xA1), subcmd 0 | int32 ID, short, long | crea nueva instancia; constructor recibe ese long como `h) e `i) | Sí, constructor |
| -95, subcmd 4 | int32 owner ID, int32 índice de objeto, long `h), long secundario | enlaza objeto y owner; asigna `h); secundario controla texto/retorno de posición | Sí |
| -95, subcmd 5 | int32 owner ID, byte selector, int32 índice de objeto, long `h), long secundario | fija `E0) del owner; asigna `h); secundario controla texto/retorno de posición | Sí |
| -95, subcmd 6 | int32 entity ID | llama `C()` al `F0) del entity | No |
| -9 (0xF7) | unsigned byte índice G1, long `h), long secundario, boolean, byte | asigna `h); luego evalúa el long secundario y puede llamar `B()` | Sí, después de h |
| -13 (0xF3) | unsigned byte índice G1, byte G, byte H, long | fija G/H, j/k, n=5, l0=false; asigna el mismo long a `h) e `i) | Sí |
| -12 (0xF4) | unsigned byte índice G1, long, boolean | si `n != 0), llama `C()`; puede mostrar texto `-long` | No |

#### 118.1. Detalles de outer -9

Después de asignar `h) y llamar `E()`, el handler lee un segundo signed long:

- Si vale exactamente 1, cierra el mensaje y retorna antes de leer el boolean y el byte finales.
- Si es mayor que 1, llama a `B()`.
- Si es menor que 1, no llama a `B()` y continúa.
- Luego lee boolean y signed byte para la rama posterior de efecto/estado.

El segundo long no se asigna a `i) en esta ruta.

#### 118.2. Detalles de outer -12

El handler resuelve una instancia G1 por índice. Solo si existe y `n != 0` llama a `C()`. Luego lee un long y un boolean; si el boolean es true, crea un texto flotante con el prefijo literal "-" y el long. `C()` deja `h=0) pero no llama a `E()`, así que el valor visual anterior puede permanecer.

#### 118.3. Detalles de outer -13

La rama `:pswitch_5b` (packed-switch base -0x0D) lee:

1. unsigned byte índice en G1;
2. signed byte → `G`;
3. signed byte → `H`;
4. si H no es cero, asigna `X = b0/C.j(0,3)`;
5. copia `r/s) a `j/k);
6. asigna `n=5), `l0=false);
7. lee un signed long y lo copia tanto a `h) como a `i);
8. llama a `E()`;
9. llama a `m/o.c(j,k,1)`.

Como h e i reciben el mismo long, la fórmula normalmente produce 100 si el producto no desborda y el divisor no es cero. El código conserva igualmente la aritmética exacta de sección 115.

#### 118.4. Implicaciones

- Outer -84 es una actualización parcial del denominador; no actualiza inmediatamente la barra.
- Outer -95/4, -95/5 y -9 actualizan h y recalculan.
- Outer -13 actualiza ambos longs al mismo valor y recalcula.
- Outer -95/6 y -12 reinician mediante C() sin recalcular.
- No convertir todos los mensajes de progreso en una única función genérica: sus payloads y efectos colaterales difieren.
- Mantener la relación owner/child y el índice de G1: varios mensajes operan por índice, no por ID de definición.

#### 118.5. Fuentes y alcance

- `smali/a0/a.smali`: `:pswitch_2b` (outer -95), `:pswitch_21` (outer -84), `:pswitch_57` (outer -9), `:pswitch_5a` (outer -12), `:pswitch_5b` (outer -13), tablas packed-switch.
- `smali/b0/u.smali`: `C()`, `B()`, `E()`.
- Proyecto decodificado #37/#38 idéntico.


### 119. Renderizado real de la barra de progreso: selección E0, ancho y animación g0/i0 (REA #37/#38)

**Objetivo:** seguir `f0) hasta el renderer y separar el porcentaje calculado de la animación visual.

#### 119.1. Condiciones de visibilidad

El método `b0/u.v(La0/b)` dibuja la barra solo cuando:

1. Esta instancia es exactamente la seleccionada `b0/e.a0().E0`.
2. `n != 1).
3. `h > 0).
4. `h0) no es null.

Por tanto, el progreso no se dibuja permanentemente sobre todas las instancias de `b0/l.G1`; la barra pertenece al objeto actualmente seleccionado en `E0).

#### 119.2. Conversión de porcentaje a píxeles

- Obtiene el ancho del bitmap de `h0).
- Lo divide por el factor global de recursos `La0/b.h` para obtener ancho lógico `W).
- Calcula el ancho de relleno base como `W * f0 / 100`, con multiplicación y división enteras de 32 bits.
- Dibuja la base con `b0/l.P2`, la zona de relleno y el sprite `h0` en la posición del objeto `j/k), ajustada por `u).

No limita el resultado de `f0) a 0–100 antes de convertirlo a píxeles. La geometría final del helper puede recortar visualmente el resultado, pero el valor fuente sigue fuera de rango si la ecuación lo produjo así.

#### 119.3. Animación de reducción g0/i0

Si `g0 < f0), el renderer usa directamente el ancho derivado de `f0).

Si `g0 >= f0`, entra en la animación de reducción:

1. Consulta `f0/a.M % 6`.
2. Si el resto es mayor que 2, incrementa `i0`; si no, conserva `i0).
3. Resta `i0) a `g0) y calcula el ancho temporal con `W * g0 / 100).
4. Si `g0 <= 0), lo pone en 0.
5. Si `g0 < f0), lo vuelve a elevar a `f0).
6. Limita `i0) a un máximo de 2.

Así, `g0/i0) son estado de animación visual, no el denominador ni un segundo porcentaje de servidor. La animación lleva un valor anterior `g0) hacia el valor actual `f0) cuando `g0) es mayor; el porcentaje autoritativo/cacheado sigue siendo `f0).

#### 119.4. Relación con E() y la ecuación

- `E()` calcula `f0) y selecciona la textura `h0) por umbrales 30/60.
- `v()` consume `f0), `g0), `i0), `h0) para dibujar.
- `D()` no recalcula `f0) cada tick, pero `v()` sí puede animar `g0/i0) cada frame mientras la barra esté visible.
- Esto explica por qué el estado visual puede cambiar frame a frame sin que la ecuación h/i se vuelva a ejecutar.

#### 119.5. Formato temporal separado

El HUD `b0/l.j0()` también puede presentar `Z/x.e) y formatear `b0/u.h) mediante `M/a.r(long)`. Esa ruta es una representación textual temporal separada de la barra porcentual; no sustituye a `f0).

#### 119.6. Fuentes y alcance

- `smali/b0/u.smali`: `v(La0/b)`, `E()`.
- `smali/b0/l.smali`: `j0(La0/b)`, textura `P2), label `Z/x.e).
- `smali/M/a.smali`: `r(long)`.
- Proyecto decodificado #37/#38 idéntico.


### 120. Formateador M/a.r(long): milisegundos, relleno y comportamiento límite (REA #37/#38)

**Corrección de precisión de sección 119:** el helper usado para representar `b0/u.h` y otros longs es `M/a.r(long)`. Su algoritmo no es un formateador convencional de reloj y debe conservarse literalmente si se replica.

#### 120.1. Algoritmo

1. Calcula `iterations = trunc0(value / 1000) + 1`.
2. Inicializa string acumulado vacío y contador 0.
3. Mientras contador < iterations:
   - si el valor actual es >=1000, calcula `remainder = value % 1000` y antepone un fragmento decimal:
     - remainder 0 → `.000`;
     - 1–9 → `.00{remainder}`;
     - 10–99 → `.0{remainder}`;
     - 100–999 → `.{remainder}`;
   - si el valor actual es <1000, antepone su representación decimal sin padding;
   - divide el valor actual por 1000 usando división entera signed y aumenta el contador.
4. Devuelve el acumulado.

La cantidad de iteraciones se calcula una sola vez a partir del valor original, no se recalcula después de cada división.

#### 120.2. Vectores observados

| Entrada | Salida |
|---:|---|
| 0 | `0` |
| 999 | `999` |
| 1000 | `1.000` |
| 1500 | `1.500` |
| 2000 | `02.000` |
| 3000 | `003.000` |
| 5000 | `00005.000` |
| 12345 | `0000000000012.345` |
| 60000 | `0000000000000000000000000000000000000000000000000000000000060.000` |

Los ceros a la izquierda crecen con el número de miles. No normalizar el resultado a `12.345` ni sustituirlo por `MM:SS` si se busca fidelidad byte/visual.

#### 120.3. Usos

Se localizaron callsites en `b0/l.j0()` para `b0/u.h) y en múltiples rutas UI de `b0/y` para longs de entidades/temporizadores. El helper no participa en el cálculo `f0 = h*100/i`; es una ruta de texto independiente.

#### 120.4. Alcance

Fuente: `smali/M/a.smali`, `r(long)`; callsites en `b0/l.smali` y `b0/y.smali`. Vectores calculados siguiendo el orden exacto de instrucciones. Proyecto #37/#38 idéntico.


### 121. Identificación del estado 18: lista de cambio de bandera (Ganti bendera) (REA #37/#38)

**Corrección importante de las secciones 24–31:** el estado `b0/y.D == 18` sí tiene un título localizado identificable. En el renderer `b0/y`, la rama del estado 18 dibuja `Z/Y.I1`, cuyo texto indonesio en esta build es **"Ganti bendera"** (Cambiar bandera).

#### 121.1. Qué pantalla representa

- Outer -103/subcmd 0 llena la colección `b0/y.h0` con registros `Z/l`.
- El renderer del estado 18 muestra esa lista y dibuja el título `Ganti bendera`.
- Cada `Z/l` referencia una definición `Z/q` mediante `Z/r.a`; los campos de texto/detalle de la definición se usan en las filas.
- Por tanto, la lista no debe describirse como selección de personajes ni como inventario general: es la lista de opciones del flujo de cambio de bandera.

#### 121.2. Acción seleccionada y respuesta

- El menú de la fila seleccionada usa el callback `0x272e), cuyo texto también es `Ganti bendera`.
- Ese callback envía outer -103/subcmd 1 con el índice seleccionado.
- La respuesta inbound de -103/subcmd 1 contiene int32 entity ID y signed byte.
- El cliente actualiza `b0/e.y1` para el jugador local o la entidad encontrada por ID y llama a `b0/l.K(value,id)`.

Esto confirma que el subcomando 1 es la acción de cambio de bandera y que el byte de respuesta es el valor aplicado a la entidad. No se ha reconstruido todavía la tabla semántica de valores posibles de ese byte ni el significado de cada definición `Z/q).

#### 121.3. Opciones separadas

Los textos `Tinggalkan` (Abandonar) y `Kembali` (Volver) aparecen en otros menús/callbacks y no son el título del estado 18. No mezclarlos con la selección de bandera.

#### 121.4. Fuentes y alcance

- `smali/b0/y.smali`: renderer del estado 18, callback 0x272e y manejo de `Z/l`.
- `smali/Z/Y.smali`: localización `I1 = "Ganti bendera"`.
- `smali/M/a.smali`: respuesta outer -103/subcmd 1.
- Proyecto decodificado #37/#38 idéntico.


### 122. Campos de Z/q consumidos por la lista de banderas y renderer de filas (REA #37/#38)

**Objetivo:** precisar qué campos de las definiciones `Z/q` usa el estado 18 identificado en sección 121.

#### 122.1. Esquema de definición

El loader `a0/a.h(DataInputStream,boolean)` crea definiciones `Z/q` con:

- `a:S`: ID/índice de definición.
- `b:B`, `c:B`: bytes de categoría/condición.
- `d:String`, `e:String`: dos textos modified UTF decodificados.
- `f:S`, `g:S`: dos shorts de recurso/parámetro.
- `h:boolean`: flag booleano de definición.
- `i:int`: parámetro entero.

Las definiciones se almacenan en `Z/r.a` por clave Short y son referenciadas por `Z/l.b`.

#### 122.2. Campos usados en el estado 18

- `q.d`: se concatena y se dibuja como nombre/título de la opción.
- `q.f`: se pasa a `h0/h.b(...)` como ID de sprite para dibujar el icono de la fila.
- `q.e`: se incorpora a cadenas de detalle/descripcion en el panel asociado.
- `q.a`: se usa en comparaciones de identidad/duplicados y en lógica de selección de registros.
- `q.b` y `q.c`: intervienen en ramas de categoría/compatibilidad y en la preparación del detalle de la opción.
- `q.i`: participa en la construcción de cadenas/datos adicionales de la ficha.
- `q.g) y `q.h) están presentes en la definición y tienen consumidores en otros subsistemas; no se les asigna significado exclusivo de bandera.

#### 122.3. Relación con el protocolo

Outer -103/subcmd 0 no envía las definiciones completas `Z/q` en cada respuesta: cada `Z/l` contiene una clave short que se resuelve contra el catálogo local `Z/r.a`, más los `Z/o` asociados. Por tanto, para reconstruir el selector de banderas hay que disponer tanto del catálogo NRitem0 como de la respuesta dinámica que enumera qué registros se muestran.

El callback -103/1 envía el índice de fila, no el ID `q.a` ni el sprite `q.f`. La respuesta del servidor devuelve el valor de bandera aplicado a una entidad (sección 121). No sustituir el índice wire por el ID de definición sin demostrar una conversión intermedia.

#### 122.4. Límites

El catálogo `Z/q` se reutiliza en más pantallas; los campos no son exclusivos de banderas. El análisis identifica los usos en el renderer del estado 18 y no afirma que `q.c) sea el valor de bandera que se envía en el paquete.

Fuentes: `smali/Z/q.smali`, `smali/Z/r.smali`, `smali/b0/y.smali`, `smali/a0/a.smali`. Proyecto decodificado #37/#38 idéntico.


### 123. Outer -103/subcmd 2: petición y respuesta lazy del sprite asociado a una bandera (REA #37/#38)

**Hallazgo:** el subcomando 2 completa la representación visual del byte de bandera que llega por -103/1.

#### 123.1. Tabla local de mapeos

`b0/l.I1` contiene objetos `Z/B` con dos campos:

- `Z/B.a`: signed byte de bandera (`flagValue`).
- `Z/B.b`: int con el índice de sprite asociado (`spriteIndex`).

`b0/e.M(byte)` recorre esa tabla y devuelve true si existe un `Z/B.a) igual al byte recibido.

#### 123.2. Petición outbound

Cuando `b0/l.K(flagValue,entityId)` necesita aplicar el icono:

- Si la tabla está vacía, envía outer -103/subcmd 2 con el signed byte `flagValue`.
- Si la tabla ya tiene entradas, resuelve el jugador local o la entidad por ID. Si `b0/e.M(flagValue)` devuelve false, vuelve a enviar outer -103/subcmd 2 + `flagValue`.
- Si el valor ya existe, busca el `Z/B` coincidente y asigna `Z/B.b` a `b0/e.z1` de la entidad.

#### 123.3. Respuesta inbound

En `M/a.V(LY/a)`, outer -103/subcmd 2 lee:

1. signed byte `flagValue`.
2. signed short `spriteIndex`.

Crea `Z/B` con esos dos valores y lo agrega a `b0/l.I1`. Después recorre `b0/l.D1`: para cada entidad cuyo `y1 == flagValue`, asigna `z1 = spriteIndex`. Finalmente actualiza también `z1` del jugador local si su `y1) coincide.

No hay contador inicial ni ID de entidad en este payload de respuesta: es una entrada de tabla por mensaje.

#### 123.4. Contrato request/response

| Dirección | Outer | Payload |
|---|---:|---|
| Cliente → servidor | -103 (0x99), subcmd 2 | signed byte flagValue |
| Servidor → cliente | -103 (0x99), subcmd 2 | signed byte flagValue, signed short spriteIndex |

#### 123.5. Consecuencia

- El byte de -103/1 es el valor de bandera aplicado a la entidad.
- El short de -103/2 no es el valor de bandera: es el índice de sprite que el cliente usa para dibujarla.
- La tabla se carga bajo demanda; el cliente puede recibir primero el flagValue y pedir después su spriteIndex.
- No confundir este subcomando 2 con -103/0 (lista de opciones) ni -103/1 (cambio de bandera).

Fuentes: `smali/b0/l.smali` (`K(BI)`), `smali/b0/e.smali` (`M(B)`), `smali/M/a.smali` (outer -103/subcmd 2), `smali/Z/B.smali`. Proyecto #37/#38 idéntico.


### 124. Identificación del subsistema outer -127: panel de tiradas/recompensas con gold/gem (REA #37/#38)

**Corrección de la sección 33:** el flujo `b0/i` no es un mapa ni un bootstrap de zona. Su renderer, lógica de saldo, slots y respuestas lo identifican como un panel de tiradas/recompensas con coste en monedas del juego.

#### 124.1. Evidencia visual y de saldo

- `b0/i.p()` inicializa el singleton del panel y carga `/e/e_0.png`, `/e/e_1.png`, `/e/e_2.png`, `/e/nut2.png` y `/e/nut3.png`.
- El renderer dibuja slots/elementos `b0/b), sprites y los iconos de moneda.
- Si no alcanza el saldo, `b0/i.n(index)` muestra el texto localizado `Uang tidak` seguido de `gold` o `gem`.
- `j == 0` consulta el saldo `b0/e.h0` (gold); `j != 0` consulta `b0/e.i0 + b0/e.j0` (gem).
- `b0/i.i(short[],byte,int,short)` guarda:
  - `short[]`: IDs de objetos/prizes que se muestran en los slots;
  - byte → `j`: modo de moneda;
  - int32 → `x`: coste base;
  - short → `N`: ID del item/ticket requerido para habilitar tiradas.
- `b0/i.l()` busca `N) en el inventario `b0/e.t0[]` y toma su cantidad `Z/l.g) como límite `s).

#### 124.2. Conteo y coste

- `b0/i.m()` cuenta slots `b0/b.k == true` y limita el resultado a `s).
- `b0/i.k()` devuelve el exceso de slots seleccionados por encima de ese límite, con mínimo cero.
- `b0/i.g()` calcula `y = x * k()`, actualiza la lista/cantidades y, al vencer el timer `J) si `M == false), envía outer -127 con dos bytes: `[k(), m()+k()]`; luego marca `M = true`.
- `b0/i.n(index)` no envía inmediatamente: valida que el slot no esté ya activo, comprueba el límite y el saldo contra `x+y), y mueve el slot para iniciar su animación.
- El botón de autoacción `o(2)` alterna una bandera global y crea `b0/h`; ese hilo llama a `n(i)` para siete índices con pausas de 300 ms, y después llama a `b0/i.j()`.

#### 124.3. Payloads inbound de outer -127

**Submodo 0: configuración del panel**

1. signed byte count.
2. count signed shorts → IDs de items/prizes.
3. signed byte → modo de moneda `j`.
4. int32 → coste base `x`.
5. signed short → item/ticket ID `N).

Llama a `b0/i.i(short[],byte,int,short)`, crea un `b0/b) por ID, prepara la geometría/animación del panel, consulta el inventario del ticket y entra al estado de pantalla correspondiente.

**Submodo 1: resultados**

1. signed byte count.
2. count signed shorts → IDs de items/resultados.

Guarda el arreglo en `b0/i.H` y pone `b0/i.i = 3). El renderer dibuja esos IDs como los resultados/objetos obtenidos y los asigna a slots seleccionados que aún no tienen resultado.

#### 124.4. Payloads outbound de outer -127

El método usa `La0/b.c(byte,byte)` (outer -127) en más de una ruta:

- `g()`: `[k(), m()+k()]` al completar el timer de selección.
- `j(b0/i)`: `[j,0]` cuando la selección y el estado cumplen sus guardas.
- `o(index)`: `[j,3]` en la rama de acción del botón correspondiente.

No unificar esos pares como un solo significado. El primer byte de `g()` es el exceso de selección `k()`; en las otras rutas es el modo `j` de moneda. El protocolo reutiliza la misma forma de dos bytes para acciones distintas.

#### 124.5. Interpretación y límites

- Confirmado: panel de selección/compra de tiradas con gold/gem, límite por cantidad de un item/ticket, animación de slots, opción automática de siete intentos y lista de resultados.
- No confirmado: nombre comercial exacto del evento, probabilidades, algoritmo de sorteo ni cómo el servidor descuenta monedas/tickets.
- La lista de resultados inbound no demuestra que el cliente calcule premios; el cliente solo los representa y los asigna a slots.
- Este flujo es distinto de outer -127 como subsystema de datos visuales genéricos: sus submodos están ligados al panel `b0/i`.

#### 124.6. Fuentes y alcance

- `smali/b0/i.smali`: singleton `p()`, renderer `d()`, setup `i()`, input `h()`, `n()`, `o()`, `g()`, `j()`, `m()`, `k()`, `l()`.
- `smali/b0/h.smali`: hilo de autoacción.
- `smali/M/a.smali`: parser inbound outer -127.
- `smali/a0/b.smali`: serializer outer -127.
- `smali/Z/Y.smali`: textos `gold`, `gem`, `Uang tidak`.
- Proyecto decodificado #37/#38 idéntico.


### 125. Inventario completo del dispatcher M/a.V: 40 outer IDs (REA #37/#38)

**Objetivo:** establecer una cobertura verificable del dispatcher gameplay/session `M/a.V(LY/a)`. No confundirlo con el dispatcher general de recursos/escena `a0/a.n(LY/a)`.

#### 125.1. Ramas directas por comparación

| Outer decimal firmado | Hex | Destino de control |
|---:|---:|---|
| -113 | 0x8F | `:cond_82` |
| -89 | 0xA7 | `:cond_80` |
| 31 | 0x1F | `:cond_76` |
| 42 | 0x2A | `:cond_74` |
| 48 | 0x30 | `:cond_73` |
| 93 | 0x5D | `:cond_72` |
| 127 | 0x7F | `:cond_71` |
| -111 | 0x91 | `:cond_6f` |
| -110 | 0x92 | `:cond_6c` |
| -106 | 0x96 | `:cond_6a` |
| -105 | 0x97 | `:cond_69` |
| 51 | 0x33 | `:cond_66` |
| 52 | 0x34 | `:cond_60` |
| 113 | 0x71 | `:cond_5f` |
| 114 | 0x72 | `:cond_5e` |

#### 125.2. Packed-switch ranges

| Outer range | Hex range | Labels en orden |
|---|---|---|
| -128 a -119 | 0x80–0x89 | `:pswitch_18` … `:pswitch_f` |
| -117 a -115 | 0x8B–0x8D | `:pswitch_e`, `:pswitch_d`, `:pswitch_c` |
| -103 a -100 | 0x99–0x9C | `:pswitch_b`, `:pswitch_a`, `:pswitch_9`, `:pswitch_8` |
| 100 a 102 | 0x64–0x66 | `:pswitch_7`, `:pswitch_6`, `:pswitch_5` |
| 121 a 125 | 0x79–0x7D | `:pswitch_4`, `:pswitch_3`, `:pswitch_2`, `:pswitch_1`, `:pswitch_0` |

Total: **40 outer IDs** tienen una ruta de despacho en este método (15 comparaciones directas + 25 valores en cinco packed-switch).

#### 125.3. Cobertura funcional ya documentada

- -128 (0x80): efectos asociados a entidades; secciones 33–34.
- -127 (0x81): panel de tiradas/recompensas; sección 124.
- -103 (0x99): lista/cambio de bandera/mapeo de sprite; secciones 24–31 y 121–123.
- -102/-101: rutas auxiliares de autenticación/reintento; secciones 23 y 110.
- -100 (0x9C): actualización de listas `x0[][]) por entidad; sección 23, significado UI pendiente.
- Otros outer IDs de la tabla tienen rutas concretas en el dispatcher, pero su significado debe enlazarse a la sección correspondiente o investigarse antes de darles nombre.

#### 125.4. Requisitos de cobertura

- No interpretar la ausencia de un outer ID en `M/a.V` como ausencia global del protocolo: otros IDs se manejan en `a0/a.n` y otros dispatchers.
- Mantener la signedness del byte de outer al mapear decimal ↔ hexadecimal.
- Cada rama debe documentarse con payload exacto, estado mutado, callsites outbound y cualquier respuesta relacionada.
- El inventario se calculó directamente desde las comparaciones y las cinco tablas packed-switch del Smali.

Fuente: `smali/M/a.smali`, `V(LY/a)` y `:pswitch_data_0..4`. Proyecto decodificado #37/#38 idéntico.


### 126. Inventario completo del dispatcher principal a0/a.n: 109 outer IDs (REA #37/#38)

**Objetivo:** construir el mapa de cobertura del parser inbound general de escena, recursos, sesión y mundo. Este dispatcher es distinto de `M/a.V` (sección 125).

#### 126.1. Ramas directas por comparación

| Outer decimal firmado | Hex | Etiqueta de control |
|---:|---:|---|
| 0 | 0x00 | `:cond_1c2` |
| 1 | 0x01 | `:cond_17d` |
| 2 | 0x02 | `:cond_17b` |
| -4 | 0xFC | `:cond_16f` |
| 6 | 0x06 | `:cond_16e` |
| 7 | 0x07 | `:cond_135` |
| -77 | 0xB3 | `:cond_16d` |
| -76 | 0xB4 | `:cond_169` |
| 11 | 0x0B | `:cond_161` |
| 12 | 0x0C | `:cond_160` |
| 32 | 0x20 | `:cond_15b` |
| 33 | 0x21 | `:cond_158` |
| 46 | 0x2E | `:cond_157` |
| 47 | 0x2F | `:cond_156` |
| 68 | 0x44 | `:cond_152` |
| 69 | 0x45 | `:cond_150` |
| 112 | 0x70 | sparse-switch `:sswitch_0` |

#### 126.2. Packed-switch ranges

| Outer range | Hex range | Cantidad de IDs |
|---|---|---:|
| -70 a -59 | 0xBA–0xC5 | 12 |
| 38 a 41 | 0x26–0x29 | 4 |
| 56 a 58 | 0x38–0x3A | 3 |
| 62 a 66 | 0x3E–0x42 | 5 |
| 81 a 88 | 0x51–0x58 | 8 |
| -99 a -90 | 0x9D–0xA6 | 10 |
| -88 a -79 | 0xA8–0xB1 | 10 |
| -53 a -50 | 0xCB–0xCE | 4 |
| -47 a -41 | 0xD1–0xD7 | 7 |
| -37 a -34 | 0xDB–0xDE | 4 |
| -32 a -28 | 0xE0–0xE4 | 5 |
| -26 a -24 | 0xE6–0xE8 | 3 |
| -22 a -18 | 0xEA–0xEE | 5 |
| -13 a -5 | 0xF3–0xFB | 9 |
| 95 a 97 | 0x5F–0x61 | 3 |

Total: **109 outer IDs** (16 comparaciones directas + 1 sparse-switch + 92 valores en 15 packed-switch).

#### 126.3. Ramas importantes ya correlacionadas

- Outer 0x01: resultado de login, sección 110.
- Outer 0x0B: respuesta de recursos Mob, sección 104.
- Outer 0x18: familia de estado/servidores, sección 109.
- Outer -32 (0xE0): imagen de fondo, sección 105.
- Outer -63 (0xC1): respuesta de apariencia dinámica, secciones 17–18.
- Outer -84 (0xAC): update de `b0/u.i), sección 117.
- Outer -95 (0xA1): lifecycle de objetos/progreso, secciones 87–95 y 118.
- Outer -30 (0xE2): inicialización de jugador/sesión, secciones 37–38.
- Outer -28 (0xE4): mapa/grid/entrada a escena, secciones 39–42.
- Outer -24 (0xE8): identidad/base map, sección 39.
- Outer -5/-4/-3: ciclo de entidades, sección 35.

#### 126.4. Requisitos de cobertura

- Un outer presente en este dispatcher no implica que también aparezca en `M/a.V`; cada dispatcher tiene su propio dominio.
- Los mismos IDs pueden tener diferentes payloads según dirección o subcomando.
- Para un parser compatible, conservar el byte firmado, el orden de las ramas y la separación entre outer y subcomandos internos.
- Esta tabla es un índice de cobertura; las etiquetas `:cond`, `:pswitch` y `:sswitch` son destinos de código, no semántica del juego.

Fuente: `smali/a0/a.smali`, método `n(LY/a)`, comparaciones directas, sparse-switch y packed-switch `:pswitch_data_0..e`. Proyecto decodificado #37/#38 idéntico.


### 127. Familia de ranking: outer -99, -97 y -96 (REA #37/#38)

La inspección de los renderers `b0/y.u0()` y `b0/y.v0()`, junto con las cadenas localizadas, permite identificar este conjunto como pantallas de ranking/listado de jugadores.

#### 127.1. Outer -99 (0x9D): lista de jugadores/entidades

Payload:

1. signed byte `mode`; solo la rama `mode == 0` procesa el listado.
2. unsigned byte `count`.
3. Por registro:
   - int32 entity ID → `b0/e.y`;
   - cinco signed shorts → `e2,d2,g2,f2,h2`;
   - modified UTF → `b0/e.X`;
   - modified UTF → nombre del wrapper `b0/p`;
   - boolean → `b0/p.e`.

Crea una entidad `b0/e` y un wrapper `b0/p`, agrega el wrapper a `b0/y.g0`, luego llama `b0/y.Y0()` (establece `D=16`) y `n1()`.

El renderer `b0/y.v0()` presenta `Z/Y.D1`, cuyo texto es **"Active point"**, junto al valor `b0/e.S` de cada entidad. Esto enlaza la lista con el ranking de puntos activos.

#### 127.2. Outer -97 (0x9F): valor Active point

Payload: un int32.

El cliente lo convierte a long y lo asigna a `b0/e.S` del jugador local. El renderer del ranking formatea ese valor con `M/a.r(long)` y lo muestra junto al texto "Active point".

#### 127.3. Outer -96 (0xA0): registros de clasificación

Payload:

1. signed byte `mode`.
2. modified UTF → título `b0/y.A`.
3. signed byte `count`.
4. Por registro:
   - int32 → `Z/W.h`;
   - int32 → `Z/W.g`;
   - cuatro signed shorts → `Z/W.a,b,c,d`;
   - tres modified UTF → `Z/W.e,f,i`.

Agrega cada `Z/W` a `b0/y.f0`, llama `b0/y.m1(mode)` (establece `D=15`) y `n1()`. El renderer `b0/y.u0()` dibuja el título localizado `Z/Y.C1 = "Peringkat"` (Ranking) junto al valor `Z/W.h`.

#### 127.4. Conclusión

- Outer -99 alimenta la lista de jugadores/entidades y sus datos visuales.
- Outer -97 actualiza el Active point del jugador local.
- Outer -96 alimenta registros de clasificación/rango y un título dinámico.
- Son pantallas de ranking relacionadas, pero usan dos colecciones distintas (`g0` de wrappers de jugador y `f0` de `Z/W`).
- No inferir el algoritmo de puntuación ni cómo el servidor ordena los registros; el cliente solo representa los valores recibidos.

Fuentes: `smali/a0/a.smali` (`:pswitch_2c`, `:pswitch_2d`, `:pswitch_2f`), `smali/b0/y.smali` (`Y0()`, `m1()`, `u0()`, `v0()`), `smali/Z/W.smali`, `smali/b0/p.smali`, `smali/Z/Y.smali`. Proyecto #37/#38 idéntico.

### 128. Outer -94 (0xA2): sincronización de temporizadores de estados/efectos Z/K (REA #37/#38)

El handler `:pswitch_2a`:

1. Comprueba que queden bytes disponibles.
2. Lee signed short `statusId`.
3. Lee int32 `elapsed`.
4. Recorre `b0/e.m0` (colección de `Z/K`).
5. Para cada `Z/K` cuyo `b == statusId`, si `elapsed < e` (duración configurada), asigna:
   [
   f = currentTimeMillis - (e - elapsed)
   ]

En `Z/K`, `e` es la duración configurada y `f` la marca temporal de inicio/referencia usada por el renderer. `b0/l` y `b0/e` dibujan/actualizan los iconos y su temporización; el campo `j` controla una animación visual.

Se clasifica como sincronización de tiempo transcurrido de un estado/efecto identificado por ID, no como una actualización de progreso `b0/u.h/i`.

Payload: signed short statusId + int32 elapsed. Fuente: `a0/a.smali`, `Z/K.smali`, `b0/e.smali`, `b0/l.smali`. Proyecto #37/#38 idéntico.

### 129. Outer -93 (0xA3): tabla de validación de caché para bgItem (REA #37/#38)

El handler `:pswitch_29` lee:

1. signed short `count`;
2. `count` signed bytes;
3. guarda el arreglo en `h0/a.r:[B`.

El loader de fondos usa `h0/a.r[resourceId]` para validar los bytes locales `bgItem{resourceId}`: compara `localBytes.length % 0x7F` con el byte de la tabla. El valor se usa como control de versión/integridad de la caché; si no coincide, el loader evita aceptar el recurso local como válido y sigue la ruta de recuperación del asset.

No es el payload de imagen de outer -32: -93 entrega una tabla compacta de bytes de validación; -32 entrega la imagen concreta.

Fuente: `a0/a.smali` (`:pswitch_29` y loader bgItem), `h0/a.smali`. Proyecto #37/#38 idéntico.

### 130. Outer -92 (0xA4): configuración de clientType y persistencia de zoom/resolución (REA #37/#38)

El handler `:pswitch_28`:

1. Lee un signed byte.
2. Lo asigna a `La0/b.h`, el selector global de familia de recursos.
3. Persiste el valor bajo la preferencia `lastZoomlevel`.
4. Comprueba la preferencia `ResVersion`; si no está inicializada, abre el flujo de aviso/actualización localizado del cliente.

Este mensaje puede cambiar qué familia `x{clientType}` se usa para tiles, fondos, efectos y otros assets. No es un paquete de dimensiones de pantalla ni un cambio de orientación.

Fuente: `a0/a.smali` (`:pswitch_28`), `a0/b.smali` y `LM/a.smali`. Proyecto #37/#38 idéntico.

### 131. Outer -98 (0x9E): diálogo de confirmación enviado por servidor (REA #37/#38)

El handler `:pswitch_2e`:

1. Lee un signed byte `mode`.
2. Pone `b0/t.a = false`.
3. Si `mode == 0`, lee dos modified UTF:
   - primer string: mensaje mostrado al usuario;
   - segundo string: argumento asociado al callback afirmativo.
4. Crea dos acciones localizadas `Ya` (Sí) y `Tidak` (No), con callbacks `0xD8E4D` y `0xD8E4C`, y presenta el diálogo mediante `f0/a.D(...)`.

Si mode no es cero, no procesa strings en esta rama. El significado de la confirmación depende del texto y del callback enviados; no se asigna un nombre fijo a esta familia.

Fuente: `a0/a.smali` (`:pswitch_2e`), `Z/Y.smali` (`g1/h1)), `f0/a.smali`. Proyecto #37/#38 idéntico.


### 132. Outer -45 (0xD3): sincronización de habilidades y eventos asociados a entidad (REA #37/#38)

**Alcance:** se correlacionaron el handler inbound de `a0/a.n`, el catálogo local `NR_skill`, el método de entidad `b0/e.G0(Z/M,int)` y el serializador outbound `a0/b.C0(byte)`. Los proyectos decodificados #37 y #38 son idénticos según la comparación integral de la sección 101.

#### 132.1. Relación con el catálogo de habilidades

- `b0/l.u1:[Z/M]` se construye desde el archivo local `NR_skill` en `b0/l.z0()`; cada entrada es una definición `Z/M` indexada por su ID.
- El handler inbound outer **-45 (0xD3)** utiliza ese arreglo para resolver el índice recibido y, en el subtipo 0, invoca `b0/e.G0(definición, modo)` sobre la entidad correspondiente.
- Por esa referencia directa a `NR_skill`, esta familia se clasifica como sincronización/eventos de habilidades. No se asignan nombres de habilidades ni efectos de gameplay a IDs individuales sin decodificar además sus definiciones y consumidores.

#### 132.2. Payload inbound: cabecera común y subtipos

El dispatcher `a0/a.n(LY/a)` enruta -45 a `:pswitch_15`. El prefijo común es:

1. signed byte `subtype`;
2. signed int32 `entityId`;
3. signed short `skillIndex`/clave.

Ramas observadas:

- **Subtype 0:** si la entidad destino no es la local, resuelve `b0/l.D(entityId)`, obtiene `b0/l.u1[skillIndex]` y llama a `G0(definition, mode)`. El modo depende del bit `0x02` de la celda del mapa bajo la entidad: modo 0 si está presente, modo 1 si no; en esta segunda rama asigna además `O1=20`. Después consume dos bloques contados:
  - primer bloque: signed-byte count y pares de signed bytes. Para índices de habilidad 42–48, el primer byte selecciona una instancia de `b0/l.G1`; la marca `d=true`, asigna el segundo byte a `e` y registra `f=System.currentTimeMillis()`;
  - segundo bloque: signed-byte count y pares int32 entity ID + signed byte. Para índices 42–48 hay efectos adicionales condicionados a que el ID sea el del jugador local y a flags locales; no se generaliza su significado.
  - La rama local no ejecuta la llamada remota a `G0` en el mismo punto del parser.
- **Subtype 20:** después de la cabecera lee signed byte, signed byte, signed short, un signed byte convertido a boolean, otro signed byte y un último byte de lectura tolerante a error. Resuelve la entidad por ID (singleton local o registro remoto) y llama a `b0/e.h(short, boolean, byte, byte, byte, short)`.
- **Subtype 21:** crea un registro `Z/F`, lee dos signed shorts en él y dos signed shorts adicionales; resuelve la entidad. Luego intenta leer un byte, un signed-byte count y una lista de `Z/F`: cada elemento tiene signed-byte tipo y un valor que es signed byte si tipo==0, o int32 en caso contrario. Lee un byte final (si falla esa lectura, usa -1) y llama a `b0/e.i(...)` con el registro principal, la lista y esos parámetros.
- Otros valores de subtype no tienen una rama de procesamiento identificada en este bloque.

#### 132.3. Payload outbound y relación con G0

- `a0/b.C0(byte)` construye outer **-45 (0xD3)** y escribe exactamente un signed byte antes de enviarlo por el canal de juego.
- En `b0/e.G0`, que procesa definiciones de `Z/K`/`Z/N` asociadas al estado de habilidad, se observaron llamadas a `C0` con los valores 0, 1, 3, 4, 6, 8, 9 y 10 bajo condiciones distintas:
  - tipos 10 y 11 → byte 4;
  - tipo 6 → byte 0 y activa `b0/l.S`;
  - tipo 8 → alterna entre byte 1 (inicio) y byte 3 (cierre/reset), usando `Y0` y una marca temporal local;
  - tipo 13 → byte 6 en la rama habilitada;
  - tipo 14 → byte 8 y después `h1(false)`;
  - tipo 21 → byte 10;
  - tipo 12 → byte 4;
  - tipo 19 → byte 9.
- Esta tabla refleja los call sites verificados dentro de `G0`, no todos los posibles emisores de `C0` en el proyecto. No se demuestra que cada byte sea un ACK del subtipo inbound homónimo ni se conoce todavía el significado funcional de cada código.

#### 132.4. Límites y consecuencias para una réplica

- Mantener separados el subtipo inbound (byte + entityId + skillIndex + payload variable) y el formato outbound (un único byte). Aunque comparten outer ID, sus formatos y direcciones son distintos.
- Conservar los tres subtipos 0/20/21, la resolución local/remota de entidades, la selección de modo por bit de mapa, los bloques contados y la lectura opcional/tolerante a error.
- Quedan pendientes: esquema completo de `Z/M` y `Z/N`, nombres/efectos de cada habilidad, interpretación de los bytes outbound y el vínculo exacto entre cada solicitud y su respuesta.

Fuentes: `smali/a0/a.smali` (`n(LY/a)`, `:pswitch_15`); `smali/a0/b.smali` (`C0(B)`); `smali/b0/e.smali` (`G0(LZ/M;I)`, `h(...)`, `i(...)`); `smali/b0/l.smali` (`z0()`, carga de `NR_skill`). Evidencia #37/#38.


### 133. Esquema binario del catálogo NR_skill y registros Z/M–Z/L (REA #38; código idéntico a #37)

**Objetivo:** documentar la estructura local que el handler outer -45 utiliza para resolver `skillIndex`. Esta sección describe el parser de `b0/l.z0()`; los nombres semánticos de cada parámetro aún no están demostrados.

#### 133.1. Contenedor e indexación superior

- El loader abre los bytes de `NR_skill` mediante `LM/a.C("NR_skill")`.
- Lee un signed short `entryCount`.
- Dimensiona `b0/l.u1:[Z/M]` con `Z/O.a.size()` (tamaño del diccionario local), no directamente con `entryCount`.
- Por cada registro lee un signed short `id`. Si `id == 0x0457`, lo sustituye por `entryCount - 1`.
- Crea `Z/M` en `u1[id]`, asigna `Z/M.a=id` y lee un signed short `Z/M.b`. Si ese valor es <=0, lo reemplaza por 80.
- Después consume un signed byte adicional cuyo valor no se conserva en el objeto.

#### 133.2. Dos listas de parámetros Z/L

Cada registro contiene dos arrays separados, almacenados en `Z/M.c` y `Z/M.d`:

1. signed byte `countC`; crea `countC` elementos `Z/L` en `c`;
2. por cada elemento: un signed byte para `Z/L.a`, seguido de doce signed shorts para `Z/L.b` hasta `Z/L.m`;
3. signed byte `countD`; crea `countD` elementos `Z/L` en `d`;
4. cada elemento de `d` usa exactamente el mismo formato: signed byte `a` + doce signed shorts `b..m`.

No hay strings ni int32 en estos registros según este parser. Los 13 campos de `Z/L` se almacenan en campos int del objeto, pero sus anchos wire son byte para `a` y short para `b..m`.

#### 133.3. Consumidores y límites semánticos

- Outer -45/subtype 0 indexa `b0/l.u1[skillIndex]` y pasa la definición `Z/M` a `b0/e.G0`.
- `G0` y otros métodos de `b0/e` consumen los arrays `Z/L` para ramas de estado, efectos y lógica asociada a la habilidad.
- `Z/M.a` funciona como clave/índice de definición; `Z/M.b` es un parámetro numérico con fallback 80. No se asigna todavía significado como cooldown, daño, nivel o coste.
- Tampoco se asignan significados individuales a `Z/L.a..m`; para ello hay que completar la matriz de lecturas por método y correlacionarla con la lógica visual/temporal.

#### 133.4. Reglas para replicación

- Respetar signed short para el total e IDs, signed byte para ambos contadores y para `Z/L.a`, y signed short para cada uno de los doce campos restantes.
- Aplicar el remapeo especial de ID `0x0457` antes de indexar.
- Aplicar el fallback `b=80` cuando el valor leído sea <=0.
- Mantener `c` y `d` como arrays distintos y conservar el orden exacto; no aplanarlos ni fusionarlos.
- No añadir el byte consumido entre `b` y `countC` al modelo de datos: el parser lo descarta.

Fuente: `smali/b0/l.smali` (`z0()`), `smali/Z/L.smali`, `smali/Z/M.smali`, `smali/b0/e.smali` (`G0` y consumidores de Z/L). El artefacto #38 fue inspeccionado directamente; la sección 101 registra identidad archivo por archivo entre los proyectos decodificados #37 y #38.


### 134. Consumidores reales de NR_skill: pasos de animación, capas de sprites y efectos de desplazamiento (REA #38; código idéntico a #37)

**Alcance:** se siguieron los 13 campos de `Z/L` desde el parser de `NR_skill` hasta `b0/e.e1()`, `f0(La0/b)`, `g0(La0/b)` y los helpers `Z/b` y `Z/E`. Esto reduce la ambigüedad de la sección 133: los registros `Z/L` no son una lista plana de estadísticas de combate; describen pasos de una secuencia de presentación/acción asociada a una definición `Z/M`.

#### 134.1. Campos con consumidor directo demostrado

| Campo Z/L | Uso observado | Grado |
|---|---|---|
| `a` | Se copia a `b0/e.g0` y se usa como ID de sprite en el renderer `e0(...)`/camino `g0()`. | Confirmado |
| `b`, `e`, `h` | Si no son cero, se convierten en índices `valor-1` de `b0/l.y1`; activan tres handles independientes de secuencia/animación (`v2,w2,x2`). | Confirmado |
| `c,d` | Se copian a los offsets X/Y de la primera capa (`p2,s2`). | Confirmado |
| `f,g` | Se copian a los offsets X/Y de la segunda capa (`q2,t2`). | Confirmado |
| `i,j` | Se copian a los offsets X/Y de la tercera capa (`r2,u2`). | Confirmado |
| `k` | Selecciona un helper adicional: valores 1–99 consultan `b0/l.v1[k-1]`; valores >=100 consultan `b0/l.w1[k-100]`. Cero omite esta rama. | Confirmado |
| `l,m` | Offset X/Y aplicado al helper adicional respecto a la posición de la entidad. | Confirmado |

Los valores b/e/h/k son referencias a tablas locales, no IDs de paquete por sí mismos. No se asignan todavía nombres de habilidades ni efectos a cada índice.

#### 134.2. Renderizado por capas

- `b0/e.f0(La0/b)` obtiene el registro `Z/L` de la etapa actual `l2`.
- Copia `Z/L.a` a `g0` y llama a `g0(La0/b)`, que finalmente usa ese valor en la ruta de sprite `e0(...)`.
- Después puede dibujar hasta tres secuencias de sprites distintas, obtenidas de los handles `v2,w2,x2`. Cada frame de esas secuencias es un `Z/e`; su ID de sprite y sus offsets propios se pasan al helper de dibujo `h0/h.b(...)`.
- La primera, segunda y tercera capa usan los pares de offsets `c/d`, `f/g` e `i/j`, respectivamente. En la rama de dirección opuesta, el renderer invierte el signo X; los offsets Y se mantienen.
- Cada handle mantiene su propio índice de frame (`m2,n2,o2`) y se libera cuando alcanza el final de su array.
- Al final del paso, `l2` aumenta en uno. `e1()` es el avance de etapa y gestiona las condiciones de terminación/reset.

#### 134.3. Helper k=1..99: objeto de efecto asociado a entidad

Cuando `k` está entre 1 y 99, `e1()` obtiene `b0/l.v1[k-1]` y crea `Z/b`, guardándolo en `b0/e.y2`. El helper conserva la entidad propietaria y la referencia de recurso, inicializa su modo y parte de la posición con `p + l` y `q + m`.

- `Z/b.b()` actualiza el helper usando la entidad asociada `E0` o `I0`; si no queda entidad de referencia, ejecuta limpieza.
- `Z/b.a()` lo desconecta de `b0/e.y2`, limpia sus contadores/estado y pide actualizar el estado de la entidad.
- Se clasifica como helper/efecto de escena ligado a la secuencia de acción. El nombre funcional concreto (golpe, aura, impacto, etc.) depende de la definición local y no se generaliza.

#### 134.4. Helper k>=100: movimiento dirigido y cierre

Cuando `k >= 100`, `e1()` indexa `b0/l.w1[k-100]`, crea `Z/E` y lo guarda en `b0/e.z2`. La instancia conserva la entidad propietaria, una definición `Z/d`, la definición `Z/M`, y coordenadas iniciales/objetivo.

- `Z/E.b()` actualiza el ángulo hacia la entidad de referencia, compara la diferencia angular para elegir el sentido de giro, incrementa gradualmente la magnitud de velocidad hasta un límite y usa las tablas trigonométricas `b0/C.d()` y `b0/C.m()` para avanzar X/Y con precisión fija (escala 1024).
- El destino se recalcula a partir de la posición de la entidad `E0` o `I0`; si la distancia restante en ambos ejes es inferior a 20 unidades, finaliza.
- Durante la actualización puede generar instancias `m/p` en la posición del helper, de acuerdo con la secuencia de la definición `Z/d`.
- `Z/E.a()` limpia `z2`, los flags asociados y las definiciones activas; si procede, ejecuta el cierre de estado/acción de la entidad.
- Por el seguimiento de posición, ajuste angular y velocidad, esta ruta es un **efecto móvil dirigido hacia una entidad**, compatible con un proyectil/ataque dirigido. La clasificación visual exacta depende de `Z/d`; no se afirma que todas las habilidades con k>=100 sean proyectiles dañinos.

#### 134.5. Progresión y terminación de la secuencia

- `e1()` no avanza si la entidad está en estados `w==14` o `w==5`.
- Puede reiniciar/limpiar la secuencia si el helper asociado termina, si se agotan los registros o si se invalida la referencia a la entidad objetivo.
- En la limpieza se vacían `B2/C2`, `v2/w2/x2`, los índices de frame y los helpers `y2/z2`; puede restaurar el estado `w` según el bit `0x02` de la celda de mapa.
- Esto demuestra que `NR_skill` participa en una máquina de secuencia visual y de movimiento local, pero no demuestra por sí solo el cálculo de daño ni la aceptación de la habilidad por el servidor.

#### 134.6. Límites

- El valor `Z/L.a` se confirma como ID de sprite del renderer, no como daño o código de habilidad.
- `b/e/h` son referencias a secuencias locales; la semántica individual de cada frame sigue dependiendo de los recursos `y1`.
- `k` separa dos familias de helpers locales (tabla `v1` frente a `w1`), pero el significado visual de cada definición aún requiere rastrear sus datos.
- La física/animación de `Z/E` es cliente-side; no prueba que el servidor simule trayectoria ni que el efecto cause daño.
- La estructura wire completa sigue siendo la de la sección 133: byte `a` + doce shorts `b..m`, en dos listas separadas por cada `Z/M`.

Fuentes: `smali/b0/e.smali` (`H0()`, `e1()`, `f0()`, `g0()`, `G0()`); `smali/b0/l.smali` (`z0()`, tablas `y1/v1/w1`); `smali/Z/b.smali`; `smali/Z/E.smali`; `smali/Z/d.smali`; `smali/Z/e.smali`; `smali/h0/h.smali`. Evidencia #38; el código decodificado es idéntico al #37 según sección 101.


### 135. Auditoría exhaustiva de emisores outbound de outer -45 y corrección de códigos de habilidad (REA #38/#37)

**Motivo:** la sección 132 describía los códigos emitidos dentro de `G0`, pero la inspección de todos los call sites de `La0/b.C0(B)` reveló emisores adicionales y una asignación incorrecta de dos códigos. Esta sección prevalece sobre la tabla resumida de la sección 132.

#### 135.1. Formato de transporte y cobertura de emisores

- `La0/b.C0(byte)` serializa outer **-45 (0xD3)** y un único signed byte. No añade entity ID, skill ID ni campos adicionales en este método.
- En `b0/e.smali` se encontraron **19 invocaciones** de `C0(B)`, repartidas entre siete métodos: `G0` (10), `O0` (2), `P0` (1), `Q0` (1), `U0` (1), `V0` (1) y `h1` (3). La auditoría cubre todos los call sites de esta clase; no afirma que no existan otros emisores en otras clases.
- Los códigos distintos observados son **0, 1, 2, 3, 4, 6, 7, 8, 9 y 10**.

#### 135.2. Códigos emitidos desde G0 según Z/N.a

| Valor de `Z/N.a` | Código outbound | Acción local asociada |
|---:|---:|---|
| 6 | 0 | Cambia flags locales y activa la rama de efecto correspondiente. |
| 8 | 1 o 3 | Alterna el estado `Y0`: inicio (1) con marca temporal y cierre/reset (3). |
| 10 | 4 | Envío asociado al tipo 10. |
| 11 | 4 | Envío asociado al tipo 11. |
| 13 | 6 | Envío asociado al tipo 13. |
| 14 | 7 | Envío asociado al tipo 14; después llama a `h1(true)`. |
| 12 | 8 | Envío asociado al tipo 12. |
| 19 | 9 | Rama que envía y termina el procesamiento de `G0`. |
| 21 | 10 | Rama que envía y termina el procesamiento de `G0`. |

Los códigos son valores de control cliente-servidor observados; no se les asignan nombres como “usar”, “cancelar”, “impacto” o “cooldown” sin correlacionar el handler remoto.

#### 135.3. Emisores fuera de G0

- **`O0()`:**
  - envía byte **4** cuando el estado `p0.b` del jugador local está entre 0x4D y 0x53, inclusive;
  - envía byte **2** en la rama donde el valor local `K` es menor que `N`, después de preparar/renderizar el texto asociado a esos valores.
  - No se demuestra qué estado del servidor representan K/N ni qué respuesta sigue a esos códigos.
- **`P0()`, `Q0()`, `U0()` y `V0()`:** cada uno puede enviar byte **3** cuando `Y0` está activo; limpian ese flag y ejecutan el cierre/limpieza visual local de la secuencia. En `V0`, el envío está condicionado además por el rango de posición y la rama de temporización local.
- **`h1(true)`:** puede enviar byte **4** en las ramas donde la entidad es local y `z==1`, o cuando el modo del mapa coincide con 0xAA y `z!=1`. La función inicia/reinicia contadores y marcas temporales locales. `h1(false)` no emite el byte 4 en la rama inspeccionada.
- La repetición de byte 3 en varios métodos indica una operación de cierre/fin de estado compartida a nivel cliente; el significado protocolario remoto sigue pendiente.

#### 135.4. Corrección explícita de la tabla anterior

La tabla resumida de la sección 132 tenía dos errores de asignación:

- `Z/N.a == 14` envía **7**, no 8, y llama a `h1(true)`.
- `Z/N.a == 12` envía **8**, no 4.
- El conjunto observado incluye el código **7**, que faltaba en la lista anterior.
- El código **10** corresponde al tipo 21; el código 9 corresponde al tipo 19.

Esta corrección se apoya en el valor real de cada registro `const` y en el registro pasado al call site, no en la numeración de etiquetas del Smali.

#### 135.5. Pendiente para cerrar esta familia

1. Emparejar cada código outbound con su handler inbound, si existe, y registrar si la respuesta llega por outer -45 u otro ID.
2. Distinguir comandos que el servidor espera del cliente de señales de sincronización/terminación.
3. Decodificar `Z/N` y las tablas asociadas para traducir los tipos 6, 8, 10, 11, 12, 13, 14, 19 y 21 a comportamientos concretos.
4. Inspeccionar emisores de `C0(B)` en el resto del proyecto y verificar si el método es utilizado fuera de `b0/e`.

Fuentes: `smali/a0/b.smali` (`C0(B)`); `smali/b0/e.smali` (`G0`, `O0`, `P0`, `Q0`, `U0`, `V0`, `h1`). Evidencia #38; proyecto #37/#38 idéntico según sección 101.


### 136. Outer -28/subcommand 7: entrega, versionado y caché del catálogo NR_skill (REA #38/#37)

**Hallazgo nuevo:** el catálogo `NRskill` (sin guion bajo) no es únicamente un recurso estático incluido en el cliente. El handler de outer **-28 (0xE4)** también recibe una versión de su contenido desde el servidor, lo parsea, persiste el bloque original y recarga las tablas en memoria.

#### 136.1. Ruta de transporte

- `a0/a.j(LY/a)` es el handler de outer -28 y lee primero un signed byte de subcomando.
- El packed-switch comienza en 6: subcomando **7** cae en `:pswitch_5`.
- Esa rama marca el flujo de entrada, ejecuta `a0/a.c(DataInputStream)` sobre el payload para validar/parsear el catálogo y después hace `reset()` del stream.
- Copia el payload completo restante con `readFully` y lo guarda sin reserializar como `NRskill` mediante `LM/a.Y("NRskill", bytes)`.
- La versión byte leída por el parser se guarda por separado como archivo `NRskillVersion`, un byte.
- La rama activa `b0/l.y0()` y luego `La0/b.o()`; por tanto, el contenido descargado se incorpora al sistema de tablas/caché del cliente. El mensaje no es una consulta de una sola habilidad: entrega el bloque de catálogo.

#### 136.2. Estructura exacta del parser a0/a.c

Todo lo siguiente viene después del byte de subcomando 7:

1. signed byte `skillVersion` → `b0/l.b2`.
2. signed byte `auxCount`; por cada entrada crea un `E/h` y consume un modified UTF. El texto se descarta en este método; no asignar significado.
3. signed byte `groupCount`; reemplaza `b0/l.J1` por un array de `LG/y`.
4. Por cada grupo:
   - crea `LG/y` con índice de bucle;
   - consume un modified UTF sin guardarlo;
   - signed byte `definitionCount`;
   - crea `Z/N[]` en `LG/y.c`.
5. Por cada `Z/N`:
   - signed byte `a`;
   - modified UTF `b`;
   - signed byte `c`;
   - signed byte `d`;
   - signed byte `e`;
   - signed short `f`;
   - modified UTF `i`;
   - modified UTF de localización, convertido por `h0/j.f(resolution, text)` en `g:[String]`;
   - signed byte `actionCount`;
   - crea `h:[Z/K]`.
6. Por cada `Z/K`:
   - signed short `b` (ID/clave);
   - referencia `a` al `Z/N` padre;
   - signed byte `c`;
   - signed int64 `d`;
   - signed short `i`;
   - signed int32 `e`;
   - signed short `g`;
   - signed short `h`;
   - signed byte consumido pero no conservado;
   - signed short `k`;
   - signed short consumido pero no conservado;
   - modified UTF `l`.
   - Inserta cada `Z/K` en `Z/O.a` (Hashtable) bajo su clave Short `b`.

No se encontró en este parser un campo wire para `Z/K.m`; ese campo queda con su valor inicial hasta que otro camino lo modifique.

#### 136.3. Relación con la caché local y carga de NR_skill

- En inicialización, `b0/l` lee los bytes guardados `NRskillVersion` y carga su único byte en `b0/l.b2`.
- `b0/l.y0()` compara cuatro bytes de versión cacheados (`NRdataVersion`, `NRmapVersion`, `NRskillVersion`, `NRitemVersion`) con los cuatro bytes de versión esperados que ya están en memoria. Si todos coinciden, ejecuta la recarga de las tablas locales, incluidos `w0()`, `x0()`, `v0()` y `z0()`; este último abre el recurso distinto `NR_skill` (con guion bajo). La comparación de versiones y la recarga múltiple están confirmadas; no se debe deducir que los dos archivos `NRskill` y `NR_skill` sean idénticos.
- `b0/l.z0()` vuelve a abrir `NR_skill` y reconstruye `b0/l.u1:[Z/M]`, el catálogo de pasos visuales descrito en secciones 133–134.
- El catálogo `Z/N/Z/K` almacenado en `NRskill` por `a0/a.c` es una estructura adicional y separada: `Z/O.a` indexa los `Z/K`; no confundirlo con `b0/l.u1` ni con los arrays `Z/L` de `NR_skill`.

#### 136.4. Distinción entre dos capas que comparten el nombre NR_skill

La evidencia permite distinguir:

- **NR_skill (con guion bajo):** es el recurso local que contiene las definiciones `Z/M` con arrays `Z/L` (secciones 133–134), consumidas por el renderer/secuenciador de acciones.
- **NRskill (sin guion bajo):** llega en outer -28/subcommand 7 y forma grupos, definiciones con textos localizados y acciones indexadas por ID; se usa en el panel/estado de habilidades y en `G0`.

Aunque ambos sistemas participan en la interfaz/ejecución de habilidades, el cliente los carga en estructuras distintas. Son dos nombres de archivo distintos (`NRskill` y `NR_skill`); no asumir que son el mismo archivo ni que un ID de `Z/K` es índice directo de `Z/M`.

#### 136.5. Límites y pendientes

- El subcomando 7 y el almacenamiento de los bytes son confirmados; no se ha localizado aún el request outbound que provoca la entrega inicial ni la regla servidor que decide cuándo actualizarla.
- Los textos descartados en los dos niveles del parser se mantienen como bytes/UTF consumidos, no como campos semánticos inventados.
- Falta asociar los campos `Z/N` y `Z/K` con cada widget/callback de interfaz y correlacionar el ID `Z/K.b` con las entradas del mapa global `Z/O.a`.
- La existencia de una caché versionada no prueba que cada sesión descargue siempre el catálogo; puede reutilizar la copia local si la validación de versiones lo permite.

Fuentes: `smali/a0/a.smali` (`j(LY/a)`, subcmd 7; `c(DataInputStream)`); `smali/b0/l.smali` (lectura de `NRskillVersion`, `y0()`, `z0()`); `smali/Z/N.smali`; `smali/Z/K.smali`; `smali/Z/O.smali`. Evidencia #38; código decodificado idéntico a #37 según sección 101.


### 137. Skillbar: dos arreglos de diez posiciones y sincronización outer -113 (REA #38/#37)

**Hallazgo:** el cliente mantiene dos configuraciones paralelas de diez posiciones para habilidades. Ambas se serializan con el mismo outer ID, y la respuesta del servidor repuebla las dos configuraciones y selecciona la habilidad activa.

#### 137.1. Estado local

- `b0/l.V2:[Z/K]` y `b0/l.W2:[Z/K]` son arreglos independientes de **10 posiciones**.
- Cada posición contiene una referencia a un objeto `Z/K`, o null.
- Al serializar, el cliente no envía el ID corto `Z/K.b`: convierte cada posición al byte `Z/K.a.a` (tipo/código de la definición `Z/N`). Las posiciones vacías se codifican como signed byte **-1**.
- `b0/l.D0()` serializa `V2`; `b0/l.E0()` serializa `W2`. Ambos generan diez bytes y llaman a `a0/b.h([B)`.

#### 137.2. Mensaje outbound

- `a0/b.h([B)` crea outer **-113 (0x8F)**.
- Escribe exactamente diez signed bytes, uno por posición, en el orden de los arreglos.
- No incluye subcomando, ID de entidad ni shorts adicionales.
- El selector UI `0x2b71` modifica `V2` y llama a `D0()`; el selector `0x2b70` modifica `W2` y llama a `E0()`.
- Antes de insertar una habilidad en una posición, el callback la elimina de cualquier otra posición del mismo arreglo. Por tanto, dentro de cada arreglo el cliente evita duplicar el mismo objeto `Z/K` en dos slots.
- Estas acciones proceden del selector que abre el callback UI `0x232b`.

#### 137.3. Respuesta inbound y reconciliación

El dispatcher `M/a.V` recibe outer -113 y:

1. lee exactamente diez signed bytes;
2. llama `b0/l.a0(bytes)` para reconstruir `V2`;
3. llama `b0/l.b0(bytes)` para reconstruir `W2`;
4. llama `b0/l.Z(bytes)` para fijar la habilidad activa local.

En `a0()` y `b0()`, cada byte se busca comparando con `Z/K.a.a` en la lista de habilidades del jugador `b0/e.n0`; si hay coincidencia, se asigna la referencia correspondiente a la posición. El cliente vuelve a crear arreglos de diez entradas y deja null las posiciones sin coincidencia.

En `Z(bytes)`, el primer byte se compara contra las habilidades de `n0`; al encontrar coincidencia, esa instancia se asigna a `b0/e.p0`. Si el arreglo es null/vacío o no se encuentra la coincidencia, el método limpia la selección activa.

#### 137.4. Qué significa y qué no significa

- **Confirmado:** outer -113 sincroniza la disposición de habilidades en dos arreglos de diez slots y la selección de habilidad activa.
- **Confirmado:** el identificador wire por slot es el byte `Z/N.a`, no `Z/K.b`.
- **Inferido con alta confianza:** los arreglos representan dos páginas/modos/listas de asignación, dado que se mantienen y editan por separado (`V2`/ `W2`) pero se devuelven juntos en una sola respuesta. El nombre exacto de cada página no está demostrado.
- **No demostrado:** que el servidor guarde permanentemente estos slots, que el byte -113 sea una confirmación específica de cada una de las dos operaciones, o que el orden de los slots tenga idéntica semántica en todos los modos.

#### 137.5. Vínculo con el panel de habilidades

- `b0/e.F(Z/N)` busca en `b0/e.m0` una acción cuyo tipo `Z/N.a` coincide con el tipo de la definición consultada.
- El panel `b0/y.e(...)` usa `Z/N.b` como nombre, `Z/N.g[]` como descripción localizada y `Z/N.i` como plantilla con sustitución de `Z/K.k`.
- El nivel actual `Z/K.c` se compara con el máximo `Z/N.c`; si coincide, el cliente muestra el texto localizado equivalente a “nivel máximo alcanzado”. Si no coincide, consulta `Z/N.h[Z/K.c]` para la siguiente etapa.
- `Z/K.e` se formatea como tiempo en segundos por `Z/K.a()`; `Z/K.d` se presenta en el panel junto al texto localizado relativo a puntos de potencial; `Z/K.i` se presenta como valor de consumo KI, con sufijo porcentual cuando `Z/N.d==1`.
- El callback `0x232a` muestra detalles de la habilidad/acción; `0x232b` abre el selector de slot; `0x232c` muestra información localizada de aprendizaje/coste. Estos callbacks UI no deben confundirse con outer IDs.

Fuentes: `smali/a0/b.smali` (`h([B)`); `smali/M/a.smali` (`V(LY/a)`, outer -113); `smali/b0/l.smali` (`a0`, `b0`, `Z`, `D0`, `E0`); `smali/Z/c.smali` (callbacks 0x2b70/0x2b71); `smali/b0/y.smali` (panel y callbacks 0x232a/0x232b/0x232c); `smali/b0/e.smali` (`F(Z/N)`). Evidencia #38/#37.


### 138. Outer -30/subcommand 62: actualización de progreso, recursos y estado de habilidades (REA #38/#37)

**Hallazgo:** el paquete genérico outer **-30 (0xE2)** contiene un subcomando **62 (0x3E)** dedicado a actualizar objetos de habilidad `Z/K`. El handler de ese subcomando es `a0/a.x(LY/a)`.

#### 138.1. Enrutamiento y payload común

- El dispatcher principal `a0/a.n(LY/a)` enruta outer -30 a `a0/a.k(LY/a)`.
- `a0/a.k` lee un signed byte de subcomando. Su segundo packed-switch comienza en 0x3D; el valor 0x3E (=62) selecciona `:pswitch_1`, que llama a `a0/a.x`.
- `a0/a.x` lee:
  1. signed short `skillActionId`;
  2. signed byte `updateType`. Si la lectura del byte falla, el método asigna -1 y no entra en las ramas 0/1/2.
- La clave signed short se compara con `Z/K.b` dentro de `b0/e.m0`, o se usa para consultar `Z/O.a` según el subtipo.

#### 138.2. Subtipo 0: progreso/valor auxiliar

- Lee un signed short adicional.
- Busca en `b0/e.m0` el `Z/K` cuyo `b` coincide con `skillActionId`.
- Escribe el short adicional en `Z/K.m`.
- El renderer del panel de habilidades muestra `K.m` como una barra de progreso: lo divide por 10 para presentar el porcentaje y limita visualmente a “MAX” cuando el valor dividido por 10 alcanza 100; la anchura de la barra se calcula como `K.m * 50 / 1000`.
- Por tanto, `K.m` es un valor de progreso en escala 0–1000 según el renderer. No está demostrado si representa experiencia, dominio, carga de entrenamiento u otra magnitud de juego.

#### 138.3. Subtipo 1: preparar recursos gráficos de una habilidad

- Lee un signed byte `resourceGroup`.
- Busca el objeto `Z/K` por `skillActionId` en `m0`.
- Si lo encuentra, itera índices 0..19 y construye claves de caché:
  `Skills_{Z/K.a.a}_{resourceGroup}_{index}`.
- Para cada clave llama `m/l.b(key, m/l.a)`, que consulta o crea una entrada en el caché local de imágenes. No es un paquete de descarga: es preparación/consulta de recursos locales.
- La operación es dependiente de la definición `Z/N.a` de la habilidad y del grupo recibido.

#### 138.4. Subtipo 2: reemplazar una definición/estado de habilidad

- Usa `skillActionId` para resolver un objeto `Z/K` desde `Z/O.a`.
- Si existe, busca y reemplaza la entrada de la misma clase `Z/N.a` en:
  - `b0/e.m0`;
  - `b0/e.n0`;
  - todos los slots coincidentes de `b0/l.W2`;
  - todos los slots coincidentes de `b0/l.V2`.
- Si la habilidad activa `b0/e.p0` tiene el mismo tipo `Z/N.a`, también sustituye esa referencia.
- Después emite una notificación UI con el nombre `Z/N.b` y el nivel `Z/K.c`.
- Esto es consistente con una actualización del estado/versión de una habilidad (por ejemplo, aprendizaje o mejora), pero el subtipo 2 no permite afirmar por sí solo qué acción de usuario la causó ni si el servidor ya la confirmó de forma persistente.

#### 138.5. Vínculo con las otras estructuras de habilidades

- `Z/K.m` no se inicializa en el parser de `NRskill` de la sección 136; el subcomando 62/subtipo 0 es el escritor de red encontrado para ese campo.
- `Z/K.b` es la clave de acción usada por `Z/O.a`; `Z/N.a` es el código de tipo que identifica la definición de habilidad y que aparece en las diez posiciones de la skillbar outer -113.
- `m0` y `n0` son colecciones distintas de `Z/K`; el handler de subtipo 0 solo modifica `m0`, mientras el subtipo 2 reconcilia ambas y también las dos skillbars.
- Así se separan tres identificadores: short `Z/K.b` para la instancia/acción, byte `Z/N.a` para la clase/tipo, y posición 0..9 para el slot de skillbar.

#### 138.6. Pendientes

- Identificar quién solicita/produce cada subtipo 0/1/2 y si existen respuestas posteriores.
- Determinar la semántica real del progreso `K.m` a partir de las pantallas de entrenamiento/aprendizaje y de cualquier otro escritor.
- Rastrear cómo se llena inicialmente `m0` y `n0`, y cuándo el servidor envía la lista completa frente a una actualización incremental.
- Correlacionar `resourceGroup` y los veinte recursos `Skills_...` con los sprites/animaciones consumidos por `NR_skill`.

Fuentes: `smali/a0/a.smali` (`n(LY/a)`, `k(LY/a)`, `x(LY/a)`); `smali/b0/e.smali` (campos `m0/n0/p0`, `F(Z/N)`); `smali/b0/y.smali` (render de `K.m`); `smali/m/l.smali` (lookup/cache `b(String,H0/f)`); `smali/Z/K.smali`; `smali/Z/O.smali`. Evidencia #38/#37.


### 139. Outer -30/subcomandos 61 y 63: sincronización nombrada de skillbars y menú contextual de entidad (REA #38/#37)

#### 139.1. Subcomando 61 (0x3D): actualizaciones por nombre de configuración

- En `a0/a.k`, subcomando 61 selecciona `:pswitch_2`.
- Payload:
  1. modified UTF `kind`;
  2. signed int32 `length`;
  3. exactamente `length` bytes leídos a un array.
- Si `kind == "KSkill"`, llama `b0/l.a0(bytes)` y reconstruye `V2`.
- Si `kind == "OSkill"`, llama `b0/l.b0(bytes)` y reconstruye `W2`.
- Si `kind == "CSkill"`, llama `b0/l.Z(bytes)` y fija la habilidad activa a partir del primer byte.
- Los nombres son cadenas literales del protocolo. El handler no añade otro identificador ni longitud por slot: el contenido del array se interpreta por los mismos métodos de la sección 137.
- Esto es una segunda ruta inbound para actualizar las dos listas y la selección activa, distinta de outer -113, que entrega diez bytes sin nombre en un único mensaje.

#### 139.2. Subcomando 63 (0x3F): lista de opciones contextual para una entidad

- En `a0/a.k`, subcomando 63 selecciona `:pswitch_0`.
- Lee signed byte `count`; si es <=0, no reconstruye la lista.
- Si es positivo, limpia `b0/y.i0`, prepara el menú contextual y, por cada registro, lee:
  1. modified UTF `label`;
  2. modified UTF `secondaryText`;
  3. signed short `actionValue`.
- Añade `actionValue` como texto numérico a `b0/y.i0`, asigna el valor al campo `B` de la entidad objetivo `b0/e.I0`, y crea un elemento de menú `Z/c` con `label`, callback ID **0x2B6B** y la entidad objetivo como objeto asociado; `secondaryText` se guarda en el campo `Z/c.o`.
- Al terminar llama a `b0/H.a()` y `b0/y.L0()` para actualizar/presentar el menú.
- El callback 0x2B6B no tiene un consumidor explícito identificado en el barrido estático actual. Por tanto, está confirmado que el servidor proporciona opciones contextuales, pero el efecto de elegir cada opción sigue pendiente.

#### 139.3. Relación entre las tres rutas de sincronización de skillbar

| Ruta inbound | Contenido | Efecto local |
|---|---|---|
| Outer -113 | 10 signed bytes | Reconstruye V2, W2 y habilidad activa |
| Outer -30/subcmd 61 | UTF kind + int32 length + bytes | Actualiza V2, W2 o habilidad activa según KSkill/OSkill/CSkill |
| Outer -30/subcmd 62 | short ID + byte subtipo + payload opcional | Actualiza progreso, caché gráfica o definición Z/K |

Estas rutas no deben colapsarse en un único parser: sus cabeceras, límites y efectos son diferentes.

Fuentes: `smali/a0/a.smali` (`k(LY/a)`, ramas 0x3D y 0x3F); `smali/b0/l.smali` (`a0`, `b0`, `Z`); `smali/b0/y.smali` (`L0()`); `smali/Z/c.smali`. Evidencia #38/#37.


### 140. Outer -30: subcomandos de recursos, HP/KI, estado de entidades y selección contextual (REA #38/#37)

Esta sección amplía el mapa de `a0/a.k(LY/a)`. Outer -30 es una familia multiplexada: después del ID exterior el cliente lee un signed byte de subcomando. No debe interpretarse como un único paquete de inicialización.

#### 140.1. Subcomandos 1, 2, 19, 21 y 23

| Subcomando | Payload/operación observada | Efecto confirmado |
|---:|---|---|
| 1 | byte índice de grupo + int64 | Selecciona `b0/l.J1[index]` como `b0/e.k0`, guarda el long en `R`, vacía `m0` y `n0`, y limpia `p0`. Es un cambio/reset de grupo de habilidades. |
| 2 | sin campos adicionales | Si el estado local `w` no es 14 ni 9, copia HP máximo `M` a HP actual `L` y KI máximo `N` a KI actual `K`; después ordena `n0` por `Z/N.a` mediante `b0/l.I0()`. |
| 19 | sin campos adicionales | Llama a `b0/e.p()`, que procesa/compacta registros de inventario `Z/l` y fusiona entradas repetidas según su definición/cantidad (sección 38). |
| 21 | signed int32 delta | Suma el delta a `b0/e.h0` (long), actualiza su representación formateada `a`. La tienda usa ese saldo para pagar precios etiquetados literalmente como **gold**, así que `h0` es el saldo de oro. |
| 23 | signed short `Z/K.b` | Resuelve `Z/K` en `Z/O.a`, llama `a0/a.B(K)` para añadir la habilidad a `m0` y, según `Z/N.e`, también a `n0`; si no había habilidad activa puede fijarla en `p0`. Emite una notificación con el nombre de la habilidad. Es la ruta de alta/aprendizaje de una habilidad observada en el cliente. |

En subcomando 2, `L/M` son HP actual/máximo y `K/N` son KI actual/máximo: la pantalla los etiqueta explícitamente como HP y KI. La operación es una restauración local a máximos condicionada por el estado.

#### 140.2. Subcomandos 4, 5 y 6: snapshot y cambios de recursos

- **Subcmd 4:** lee en orden signed int64 `h0`, signed int32 `i0`, signed int64 `L`, signed int64 `K`, signed int32 `j0`; actualiza además strings formateados `a`, `b`, `c` desde esos valores. `h0` corresponde a gold; `i0+j0` es el saldo de gem que utiliza la tienda.
- **Subcmd 5:** lee signed int64 y lo asigna a `L` (HP actual). Compara con el valor anterior y puede dibujar un delta flotante con la etiqueta HP.
- **Subcmd 6:** lee signed int64 y lo asigna a `K` (KI actual). Compara con el valor anterior y puede dibujar un delta flotante con la etiqueta KI; hay además efectos UI condicionados por el aumento.
- `M` y `N` son los máximos mostrados junto a `L` y `K`; estos subcomandos 5/6 no los reemplazan.

#### 140.3. Subcomandos 7–15: actualización de entidades existentes

Todos los subcomandos 7–15 trabajan con un signed int32 de entity ID y resuelven la instancia mediante `b0/l.D(id)`, salvo la rama de subcmd 13 que comprueba primero si el ID es el jugador local. Si la entidad requerida no existe, el handler abandona esa rama.

| Subcmd | Campos posteriores al entity ID | Mutación / efecto |
|---:|---|---|
| 7 | int32 clase/tipo; cuerpo compartido `a0/a.p`; short `d4`; byte `h4`; short `p4` | Actualiza clase y cuerpo completo de una entidad existente, aplica metadatos de evento y llama `m/e.a(entity)`. |
| 8 | signed byte | Asigna el byte a `entity.C`. |
| 9 | int64, int64 | Asigna `entity.L` y `entity.M` (HP actual/máximo). |
| 10 | int64, int64, short, short, short | Asigna `L,M,I,J,i2`; si `i2==-1` y `z==0`, normaliza `i2=0`. |
| 11 | int64, int64, short, short, short | Asigna `L,M,I,J,g2`; si `g2==-1`, llama `entity.x0()`. |
| 12 | int64, int64, short, short, short | Asigna `L,M,I,J,f2`; si `f2==-1`, llama `entity.y0()`. |
| 13 | int64, int64, short, short | Asigna `L,M,I,J`; resuelve primero el singleton local si el ID coincide. |
| 14 | int64, signed byte, int64 opcional | Asigna `L`; byte 3 activa efectos locales 11 y 104; byte 2 llama `entity.y()`; el long final actualiza `M` si está presente. |
| 15 | int64, int64, short, short | Asigna `L,M,p,q`, fija `w=1`, `v=3` y dispara efecto local ID 109. |

Los shorts `I/J/i2/f2/g2` se registran como campos distintos. Aunque algunos métodos auxiliares `x0/y0` reaccionan a sentinelas -1, no se asigna a esos campos un nombre de estadística o pieza visual hasta completar sus consumidores.

#### 140.4. Subcomando 35 (0x23): cambio de marcador de interacción/selección

- Lee int32 entity ID y resuelve si corresponde al singleton local o a otra entidad de `D1`.
- Lee un signed byte y lo asigna a `B0` de la entidad.
- Para la entidad local limpia referencias de interacción `H0` y `J0`, y puede descartar `E0` según el estado de la entidad.
- Para entidad remota, actualiza el byte y puede asignarla como objetivo local `I0` si `entity.J()` devuelve true.
- Después recorre entidades y limpia referencias de interacción cuando sus marcadores coinciden con el marcador local.
- Si el mapa tiene ID 0x82, actualiza además una marca temporal local y el contador `A0=180`. No se infiere que 0x82 sea un modo PvP/arena sin más evidencia.

#### 140.5. Identificadores y límites

- HP actual/máximo: `L/M`; KI actual/máximo: `K/N`, confirmados por la HUD.
- `h0` es saldo de gold; la tienda usa `i0+j0` como saldo combinado de gem. No se asigna significado separado a `i0` y `j0` sin rastrear si representan gemas de distintas fuentes.
- `I/J/i2/f2/g2` son campos de entidad distintos; los cambios se documentan sin atribuirles semántica no probada.
- Los efectos IDs 11, 104 y 109 son instancias/efectos locales disparados por el cliente al procesar el paquete; no prueban cálculo de daño ni resultado servidor.
- La rama de subcmd 7 reutiliza el parser de cuerpo compartido `a0/a.p`, pero opera sobre una entidad ya encontrada; no confundirla con la creación inicial outer -5 de la sección 35.

Fuentes: `smali/a0/a.smali` (`k(LY/a)`); `smali/b0/e.smali` (campos HP/KI, `p()`, `x0()`, `y0()`, `J()`); `smali/b0/l.smali` (`I0()`, `D(id)`); `smali/b0/y.smali` (HUD HP/KI); `smali/m/o.smali`; `smali/m/e.smali`. Evidencia #38/#37.


### 141. Potencial: saldo, menú de inversión en HP/KI y solicitud outer -30/subcmd 16 (REA #38/#37)

**Hallazgo:** el cliente tiene un saldo `b0/e.R` que la interfaz denomina explícitamente *potential points*. Ese saldo se usa para ofrecer aumentos de HP o KI; la elección se envía mediante outer -30/subcomando 16.

#### 141.1. Evidencia del saldo R

- En outer -30/subcmd 1, el cliente lee un byte de índice de grupo y un signed int64, almacena el grupo en `b0/e.k0` y el long en `b0/e.R`.
- El panel `b0/y.B()` lee `b0/e.R` y lo presenta en mensajes localizados que literalmente dicen “potential points”.
- El panel compara el saldo R con los costes disponibles antes de ofrecer las acciones. Si no alcanza, muestra el mensaje de que solo se dispone de cierta cantidad de potential points y que hay que entrenar para obtener más.
- El valor base de incremento se mantiene en `b0/e.o3`; el panel construye opciones para incrementos de escala 1×, 10× y 100×, y crea callbacks UI 0x2328, 0x232E y 0x232F.
- En la rama de HP el texto localizado termina en “for HP?”; en la rama de KI termina en “for KI?”. Por tanto, las dos rutas son inversión de puntos en esos dos recursos.

#### 141.2. Payload outbound exacto

`a0/b.E0(int statSelector, int potentialAmount)` construye:

1. outer **-30 (0xE2)**;
2. signed byte subcomando **16 (0x10)**;
3. signed byte `statSelector` (el índice UI `x0`);
4. signed short `potentialAmount`.

Los callbacks UI observados envían:

| Callback UI | Valor short enviado | Presentación |
|---|---:|---|
| 0x2328 | 3 | opción de incremento pequeña |
| 0x232E | 10 | opción de incremento media |
| 0x232F | 100 | opción de incremento grande |

El selector `x0` elige la rama HP o KI; el valor short es la cantidad de puntos de potencial que el usuario acepta gastar. El código local construye los textos con el incremento que resultaría según `o3` y el coste asociado.

#### 141.3. Relación con actualizaciones de estado

- HP actual/máximo son `L/M`; KI actual/máximo son `K/N` (HUD confirmada).
- El saldo de potencial es `R`, no `h0`. La interfaz de este menú lee `R`; no se debe confundir con el long `h0` del snapshot de recursos outer -30/subcmd 4.
- Outer -30/subcmd 1 y el snapshot outer -42/subtipo de estado pueden establecer `R`; otros handlers pueden modificarlo incrementalmente, pero cada ruta debe documentarse por separado.
- No se ha identificado en el dispatcher `a0/a.k` una respuesta inbound para subcmd 16. Es posible que el servidor responda mediante actualizaciones de HP/KI y saldo en otros mensajes, pero el emparejamiento request/response no está demostrado todavía.

#### 141.4. Distinción de otros comandos de habilidades

- Outer -30/subcmd 16 invierte potencial en HP/KI.
- Outer -30/subcmd 23 añade un objeto `Z/K` aprendido al estado de habilidades.
- Outer -30/subcmd 62 actualiza progreso/caché/reemplazo de una habilidad.
- Outer -113 sincroniza las dos skillbars.
No deben combinarse en un único comando genérico de “subir habilidad”.

Fuentes: `smali/b0/y.smali` (`B()`, textos y callbacks 0x2328/0x232E/0x232F); `smali/a0/b.smali` (`E0(II)`); `smali/a0/a.smali` (`k(LY/a)`, subcmd1); `smali/b0/e.smali` (R, HP/KI). Evidencia #38/#37.


### 142. Outer -42 (0xD6): snapshot de estadísticas y parámetros de inversión de potencial (REA #38/#37)

**Enrutamiento:** el packed-switch principal de `a0/a.n(LY/a)` asigna outer **-42** a `:pswitch_12`. El handler actualiza una colección de campos del singleton local `b0/e` y termina llamando a `b0/H.a()` para refrescar la interfaz.

#### 142.1. Orden exacto del payload

El handler lee secuencialmente:

| Orden | Tipo wire | Campo destino |
|---:|---|---|
| 1 | signed int32 | `k3` |
| 2 | signed int32 | `l3` |
| 3 | signed int32 | `j3` |
| 4 | signed int64 | `M` |
| 5 | signed int64 | `N` |
| 6 | signed int64 | `L` |
| 7 | signed int64 | `K` |
| 8 | signed byte | `C` |
| 9 | signed byte | `o3` |
| 10 | signed byte | `p3` |
| 11 | signed byte | `q3` |
| 12 | signed int64 | `O` |
| 13 | signed int64 | `P` |
| 14 | signed byte | `E` |
| 15 | signed int64 | `R` |
| 16 | signed short | `u3` |
| 17 | signed int32 | `m3` |
| 18 | signed byte | `n3` |
| 19 | signed byte | `D` |
| 20 | signed short | `F` |

No hay contador de longitud en este branch: el parser consume el bloque en el orden fijo indicado.

#### 142.2. Campos con significado confirmado

- `L/M`: HP actual/máximo.
- `K/N`: KI actual/máximo.
- `R`: saldo de potential points, demostrado por el panel de inversión de HP/KI de la sección 141.
- `k3`, `l3`, `j3` y `o3` se consumen directamente por el panel `b0/y.B()` para construir las opciones de inversión y sus umbrales/cantidades. Su fórmula completa y la función individual de cada parámetro requieren más trazado.
- `p3/q3`, `C/E`, `O/P`, `u3/m3/n3/D/F` se almacenan, pero no se les asigna aún una etiqueta funcional.

#### 142.3. Efecto y relación con otros paquetes

- El handler actualiza los valores de estado en bloque y llama a `b0/H.a()`; no envía un paquete de respuesta.
- La interfaz usa `L/M`, `K/N` en la HUD y `R` junto con `k3/l3/j3/o3` en el menú de gasto de potential points.
- Este snapshot ofrece una fuente server-side de valores absolutos, distinta de outer -30/subcmd 5/6 (actualizaciones parciales de HP/KI), subcmd 1 (grupo de habilidades + R) y subcmd 16 (solicitud de gasto).
- No confundir los valores absolutos de este paquete con los deltas incrementales de otros handlers.

#### 142.4. Pendientes

- Rastrear todos los lectores de `O/P`, `C/E`, `p3/q3`, `u3/m3/n3/D/F`.
- Reconstruir algebraicamente el cálculo de costes y beneficios del menú `B()`, usando los parámetros de este snapshot.
- Identificar si outer -42 se envía al entrar al mundo, al abrir el panel de estado o tras eventos concretos.

Fuentes: `smali/a0/a.smali` (`n(LY/a)`, `:pswitch_12`); `smali/b0/y.smali` (`B()`); `smali/b0/e.smali` (campos de estado). Evidencia #38/#37.


### 143. Corrección del ciclo de vida de entidades y significado real de outer -3 (REA #38/#37)

Una auditoría directa de las tablas packed-switch del dispatcher `a0/a.n` detectó un desplazamiento de IDs en la sección 35. La tabla que comienza en -13 mapea explícitamente `:pswitch_53` a -5, `:pswitch_54` a -6, `:pswitch_55` a -7 y `:pswitch_56` a -8. La sección 35 ya fue corregida para reflejar los IDs reales.

#### 143.1. IDs correctos del ciclo de entidad

| Outer ID | Handler | Operación confirmada |
|---:|---|---|
| -5 (0xFB) | `:pswitch_53` | Crear/registrar entidad en `D1`. |
| -6 (0xFA) | `:pswitch_54` | Buscar entidad por int32 ID, generar efecto de salida si aplica y quitarla de `D1` salvo retención. |
| -7 (0xF9) | `:pswitch_55` | Leer int32 ID, buscar entidad, leer dos signed shorts y llamar `Z(x,y,0)`. |
| -8 (0xF8) | `:pswitch_56` | Rama distinta; no es el movimiento descrito en sección 35. |

Por tanto, el ciclo probado es **-5 crear, -7 mover, -6 retirar**. No usar -3 ni -4 para estas tres operaciones.

#### 143.2. Outer -3: delta de recursos, no movimiento

En el dispatcher secundario de `a0/a.n`, la comparación directa con outer **-3** entra en `:cond_1b2` y consume:

1. signed byte `resourceKind`;
2. signed int32 `delta`.

Efectos:

- kind 0: suma `delta` al long `b0/e.m`, que la UI etiqueta literalmente **Power**;
- kind 1: suma `delta` al long `b0/e.R`, saldo de **potential points**;
- kind 2: suma `delta` a ambos `m` (Power) y `R` (potential points);
- después llama `b0/e.n()` para actualizar estado/formato local y, cuando el estado `B0` no es 3, presenta un texto flotante con el signo y la magnitud del delta.
- Si el delta es positivo y hay un objeto contextual activo, hay una rama adicional que puede actualizar el estado de ese objeto; su semántica se mantiene pendiente.

Esto confirma que el paquete -3 es una actualización incremental de recursos en esta ruta, no el mensaje de coordenadas de las entidades. Los dos recursos están identificados por sus etiquetas UI: `m` = Power y `R` = potential points.

#### 143.3. Reglas de implementación

- Mantener separados los IDs -5/-6/-7 del delta outer -3.
- Para -7, conservar el orden ID int32 → X short → Y short y llamar al método de movimiento con modo 0.
- Para -3, conservar signed byte de tipo y signed int32 con signo; no convertir el delta a unsigned.
- No asumir que `m` y `R` comparten unidad o significado: kind 2 actualiza ambos con el mismo delta, pero son campos separados.
- La corrección se aplica también al baseline y prevalece sobre cualquier resumen anterior que mencione -4/-3 como remove/move.

Fuentes: `smali/a0/a.smali` (tablas packed-switch de `n(LY/a)`, `:pswitch_53..`:pswitch_56`, comparación directa con -3); `smali/b0/e.smali` (`Z(III)`, `n()`); `smali/b0/l.smali` (`D(id)`, `D1`). Evidencia #38/#37.


### 144. Outer -107 (0x95), subcomando 2: snapshot de perfil, equipo, habilidades y recursos del jugador (REA #38/#37)

**Enrutamiento:** el dispatcher `a0/a.n(LY/a)` tiene un sparse-switch secundario que asigna outer **-107** a `:sswitch_f`. No es el dispatcher `M/a.V`; la ausencia de rama en `M/a.V` documentada en sección 32 no implica que el cliente no reciba -107 por `a0/a.n`.

#### 144.1. Subcomandos 0 y 1

Después de outer -107, el handler lee un signed byte:

- 0: establece `b0/e.M1=false`.
- 1: establece `b0/e.M1=true`.
- 2: ejecuta el snapshot completo descrito a continuación.
- Otros valores no tienen rama identificada en este handler.

#### 144.2. Inicio y lista de objetos Z/l

Subcomando 2:

1. Llama a `b0/H.a()`.
2. Lee signed short y lo asigna a `b0/e.e2`.
3. Si `z==0`, limpia `i2=0`.
4. Llama a `x0()` y `y0()` sobre el jugador para refrescar el estado/partes.
5. Lee unsigned byte `itemCount` y crea `b0/e.v0:[Z/l]`.
6. Para cada entrada:
   - lee signed short `definitionId`;
   - si es -1, deja la entrada vacía y pasa a la siguiente;
   - si no, crea `Z/l`, resuelve `Z/q` con `Z/r.a(short)` y lo guarda en `Z/l.b`;
   - lee signed int32 y lo guarda en `Z/l.g`;
   - consume dos modified UTF que este handler no almacena;
   - lee unsigned byte `partCount`; si es >0, crea `Z/o[]` y parsea cada parte con `a0/a.u(LY/a)`.
   - según `Z/q.b`, si es 0 copia `Z/q.g` a `b0/e.g2`; si es 1 copia `Z/q.g` a `b0/e.f2`.
- La lista es definition-backed: depende de `NRitem0`/ `Z/r.a` ya cargado y puede incluir subpartes `Z/o`. Es consistente con datos de equipo/objetos del jugador; no asignar nombres de slots a los valores 0/1 sin rastrear toda la tabla de categorías.

#### 144.3. Snapshot de recursos y metadatos

Tras la lista `v0`, lee en orden:

1. signed int64 → `L` (HP actual);
2. signed int64 → `M` (HP máximo);
3. signed int64 → `K` (KI actual);
4. signed int64 → `N` (KI máximo);
5. signed int64 → `O`;
6. modified UTF → `X`;
7. modified UTF → `W0`;
8. signed int64 → `m`;
9. signed int64 → `R` (potential points);
10. signed byte → `o`;
11. signed short → `U0`;
12. signed short → `t3`;
13. signed int64 → `P`.

Los nombres/roles de `O`, `X`, `W0`, `m`, `o`, `U0`, `t3` y `P` quedan pendientes. `L/M`, `K/N` y `R` tienen semántica confirmada por la HUD y el panel de potencial.

#### 144.4. Lista w0 de acciones/habilidades

- Lee signed byte `actionCount` y crea `b0/e.w0:[Z/K]`.
- Por cada entrada lee signed short `actionId`.
  - Si no es -1, resuelve el objeto `Z/K` por `Z/O.a(actionId)` y lo asigna al slot.
  - Si es -1, crea un `Z/K` vacío, pone `a=null` y lee un modified UTF que guarda en `Z/K.l`.
- Después lee signed byte `D` y signed short `F`.
- El renderer/UI se reconstruye según el ancho de pantalla: puede crear una vista secundaria de habilidades o insertar un layout alternativo en la vista actual.
- `w0` es un array diferente de `m0`, `n0`, `V2` y `W2`; no tratarlo como skillbar ni como catálogo `Z/N` sin seguir sus consumidores.

#### 144.5. Qué establece

Este paquete combina en una sola actualización:
- estado de objetos/equipo con definiciones `Z/q` y partes `Z/o`;
- HP y KI actuales/máximos;
- saldo de potential points;
- metadatos textuales del jugador;
- una lista de acciones `Z/K` con placeholders de texto;
- parámetros que controlan la disposición de la interfaz de habilidades.

Es una de las rutas más completas de sincronización del perfil del jugador encontradas. No demuestra por sí sola el momento exacto en que se solicita ni si el servidor la envía siempre al entrar al mundo.

#### 144.6. Relación con el outbound -107

La sección 32 documenta un emisor cliente outer -107 sin payload en una rama alternativa de UI. El receptor de `a0/a.n` espera un subcomando byte. La coincidencia del ID y el uso de la misma conexión hacen plausible una relación request/update, pero no se ha demostrado una pareja causal exacta. Mantener separados el formato outbound vacío y el inbound `subcommand + payload`.

Fuentes: `smali/a0/a.smali` (sparse-switch `-0x6b -> :sswitch_f`); `smali/b0/e.smali` (campos de perfil); `smali/Z/l.smali`, `smali/Z/q.smali`, `smali/Z/o.smali`; `smali/Z/K.smali`, `smali/Z/O.smali`; `smali/b0/y.smali`. Evidencia #38/#37.


### 145. Outer -112 (0x90): cambio de modo visual de objetos de escena b0/u (REA #38/#37)

**Enrutamiento:** el sparse-switch secundario de `a0/a.n` asigna outer **-112** a `:sswitch_10`. El handler lee un signed byte de subcomando y modifica un objeto de la colección `b0/l.G1`.

#### 145.1. Formatos inbound

- **Subcmd 0:** lee un signed byte `objectIndex`, obtiene `b0/l.H(objectIndex)` (acceso directo a `G1.elementAt(index)`) y llama `b0/u.j()`.
- **Subcmd 1:** lee un signed byte `objectIndex`, obtiene el mismo objeto, lee un signed short `spriteId` y llama `b0/u.A(spriteId)`.
- Otros subcomandos no tienen rama identificada.

#### 145.2. Efecto comprobado en el renderer

- `b0/u.A(short)` hace `a=true` y guarda el short en `b`.
- `b0/u.j()` hace `a=false`.
- En el renderer `b0/u.v(canvas)`, el flag `a` decide entre dos rutas:
  - `a=false`: dibuja la animación/recurso normal definido por `Z/x` y su helper `m/f`;
  - `a=true`: dibuja un sprite estático usando el ID `b` mediante `h0/h.b(...)`.
- Por tanto, subcmd0 restaura la ruta de animación normal y subcmd1 fuerza un sprite concreto en ese objeto. El paquete cambia el modo visual del objeto, no sus coordenadas ni su definición base.

#### 145.3. Relación con el sistema de escena

- `G1` es la colección de objetos `b0/u` que se actualiza con `D()` y se dibuja con `v(canvas)` (sección 42).
- El índice wire es una posición signed-byte en esa colección, no un ID global de entidad.
- El short `spriteId` es distinto del índice de objeto. No se convierte a coordenadas ni se interpreta como ID de `Z/q` sin evidencia adicional.
- El uso de sprite alternativo puede representar un estado visual contextual (por ejemplo, objeto activado/abierto), pero no se asigna un nombre funcional a cada valor.

#### 145.4. Reglas de replicación y pendientes

- Preservar el signed byte de índice y el signed short de sprite ID.
- Mantener la diferencia entre restaurar la animación (`a=false`) y activar el sprite alternativo (`a=true,b=spriteId`).
- El acceso es directo a `G1.elementAt(index)`; no hay validación de rango en `b0/l.H(B)` antes del acceso.
- Falta localizar qué eventos de juego generan subcmd0/1 y qué IDs de sprite representan los distintos estados.

Fuentes: `smali/a0/a.smali` (sparse-switch `-0x70 -> :sswitch_10`); `smali/b0/l.smali` (`H(B)`, `G1`); `smali/b0/u.smali` (`A(S)`, `j()`, `v(La0/b)`). Evidencia #38/#37.


### 146. Outer 56 (0x38): actualización de HP con feedback de impacto y número flotante (REA #38/#37)

**Enrutamiento:** `a0/a.n` packed-switch mapea outer **56** a `:pswitch_3f`. Este es uno de los mensajes más claros de resultado de combate: actualiza HP de una entidad y puede producir un indicador flotante y un efecto visual.

#### 146.1. Payload y destino

1. signed int32 `entityId`;
2. signed int64 `newHp` → `entity.L`;
3. signed int64 `reportedAmount`;
4. boolean `styleFlag` (lectura protegida; si falla, usa false);
5. signed byte `effectId` (lectura protegida; -1 significa no crear el efecto).

El destino se resuelve primero contra el ID del jugador local `b0/e.a0().y`; si coincide, usa el singleton local. Si no, busca la entidad remota con `b0/l.D(entityId)`. Si no existe, termina el handler.

#### 146.2. Efectos locales

- Asigna siempre `newHp` a HP actual `L`.
- Si `reportedAmount != -1`, llama a `entity.y()` para actualizar la reacción/estado visual de la entidad.
- Si `effectId != -1`, crea una instancia `m/e` en la posición actual `p/q` de la entidad y la agrega a `m/c`.
- Para el jugador local y entidades remotas, cuando `B0 != 4`, genera un texto flotante en la posición de la entidad:
  - si `reportedAmount == -1`, usa la cadena localizada `Z/Y.v2` con estilo de evento especial;
  - en otro caso, convierte el long a texto y lo presenta con estilo dependiente de `styleFlag`.
- Si `B0==4`, se omite esa presentación flotante, aunque el HP ya se haya actualizado y el efecto visual opcional pueda haberse creado.

#### 146.3. Interpretación y límites

- **Confirmado:** es una actualización server→cliente de HP absoluto acompañada por un valor de evento/feedback y un ID opcional de efecto.
- **Alta confianza:** `reportedAmount` es la magnitud que el cliente muestra como feedback de impacto/curación; su signo/presentación depende de la cadena y del estilo.
- **No demostrado:** que el long sea exactamente el daño neto, el daño bruto, curación o una magnitud anterior a defensas. El cliente no calcula el valor: lo recibe y lo presenta.
- Este paquete no incluye fórmula de daño, defensa, crítico, multiplicadores ni origen de ataque; esos cálculos no pueden reconstruirse a partir de este handler.

#### 146.4. Diferencia frente a otras actualizaciones HP

- Outer -30/subcmd5 actualiza HP local `L` y puede mostrar delta HP, sin entity ID en el payload.
- Outer -30/subcmd9–15 actualiza campos de HP/estado de entidades por ID.
- Outer -42 y -107 incluyen snapshots más amplios.
- Outer 56 es el camino que combina de forma explícita entity ID, nuevo HP, feedback numérico y efecto visual opcional.

Fuentes: `smali/a0/a.smali` (`:pswitch_3f`); `smali/b0/e.smali` (`y()`, `L`, `B0`); `smali/m/e.smali`; `smali/m/c.smali`; `smali/b0/l.smali` (`J0(...)`, `D(id)`). Evidencia #38/#37.


### 147. Outer 84 (0x54): recuperación completa y reposicionamiento de entidad (REA #38/#37)

**Enrutamiento:** `a0/a.n` packed-switch mapea outer **84** a `:pswitch_34`.

#### 147.1. Payload

1. signed int32 `entityId`;
2. signed short `newX`;
3. signed short `newY`.

El handler resuelve primero el singleton local si el ID coincide con `b0/e.a0().y`; de lo contrario busca la entidad remota en `b0/l.D(entityId)`. Si no existe, termina la rama.

#### 147.2. Mutación

Antes de leer las coordenadas:
- copia HP máximo `M` a HP actual `L`;
- copia KI máximo `N` a KI actual `K`.

Después:
- asigna `newX/newY` a `p/q`;
- llama a `b0/e.Y()`.

`Y()` vuelve a asegurar HP/KI al máximo, establece `w=1`, limpia `v/u/t`, dispara el efecto local ID 109, limpia el objeto de selección `h0/k.b` y activa `b0/l.N1`.

#### 147.3. Interpretación y límites

Es una operación server→cliente de **recuperación total + reposicionamiento + reset de estado visual/UI** para una entidad. Es compatible con una reaparición/revive o un traslado restaurador, pero el código cliente no etiqueta el evento como “respawn”; no fijar ese nombre sin localizar el evento que lo origina.

No es equivalente a outer 56: outer 56 actualiza HP y presenta el feedback de impacto; outer 84 restaura HP/KI a máximos, cambia coordenadas y reinicia estados.

Fuentes: `smali/a0/a.smali` (`:pswitch_34`); `smali/b0/e.smali` (`Y()`, campos HP/KI y coordenadas); `smali/b0/l.smali`. Evidencia #38/#37.


### 148. Outer -95 (0xA1): máquina de eventos para objetos b0/u y daño temporizado (REA #38/#37)

**Enrutamiento:** `a0/a.n` packed-switch mapea outer **-95** a `:pswitch_2b`. El payload comienza con un signed byte de subcomando; se identificaron ramas 0–7. Este paquete controla instancias `b0/u` que viven en `b0/l.G1` y pueden vincularse a entidades o a otros objetos.

#### 148.1. Subcomando 0: crear controlador de objeto ligado a entidad

Payload: signed byte 0, int32 `entityId`, signed short consumido sin conservar y signed int64 `parameter`.

- Resuelve la entidad local o remota.
- Crea una nueva instancia `b0/u` con el ID de entidad y el long recibido.
- Para jugador local, la coloca a un offset horizontal de ±40 px según orientación y a la altura actual; para entidad remota usa su posición actual.
- Marca `J=true`, asigna el objeto a `entity.F0` y lo añade a `G1`.
- En la rama local crea además efecto `m/e` ID 18 en la posición del objeto y fija `G0=30`.

#### 148.2. Subcomando 1: enlazar dos objetos

Payload: signed byte 1, int32 `entityId`, signed byte `objectIndex`.

- Resuelve la entidad local/remota.
- Busca `G1[objectIndex]`.
- Si ambos objetos existen, llama `entity.F0.h(otherObject)`.
- `b0/u.h(other)` enlaza el objeto, activa `Y=true`, limpia la referencia directa a entidad `D`, reinicia los índices de animación y calcula orientación/desplazamiento hacia el otro objeto.

#### 148.3. Subcomando 2: asociar objetivo y valor de HP

Payload: signed byte 2, int32 `ownerEntityId`, int32 `targetEntityId`, signed int64 `amount`, signed int64 adicional consumido pero no retenido en esta rama.

- Resuelve entidad propietaria y objetivo.
- Obtiene `owner.F0`.
- Si el objeto ya está en estado enlazado `Y=true`, llama al objetivo `z(amount,0,true,false)`.
- Si todavía no está enlazado, guarda `amount` en `F0.E` y llama `F0.z(target)` para iniciar la secuencia dirigida al objetivo.
- El método `b0/e.z(JJZZ)` resta los valores recibidos de HP/KI actuales, clampa ambos a cero y activa flags/timers de feedback. El objeto `b0/u` llama a este método desde su ciclo de actualización cuando la animación llega a la fase correspondiente.
- Por tanto, el efecto puede aplicar el valor de HP en un momento temporizado de la animación, no necesariamente en el mismo frame de recepción.

#### 148.4. Subcomando 3: enlazar objetivo con magnitudes y feedback

Payload: signed byte 3, int32 `ownerEntityId`, int32 `targetEntityId`, signed int64 `amount`, signed int64 `displayAmount`.

- Resuelve propietario y objetivo, tanto local como remoto.
- Si el objeto está activo, puede aplicar `amount` mediante `target.z(...)`; si no, guarda el valor en `F0.E` e inicia `F0.z(target)`.
- El segundo long se usa para texto flotante: si es el sentinel -1, muestra la cadena especial localizada; si no, presenta el número con estilo de feedback.
- Esta rama conecta el controlador visual, el objetivo y el número que se muestra; no calcula el valor de daño.

#### 148.5. Subcomando 4 y 6: cerrar/resetear controlador

- Subcmd 4: signed byte 4 + int32 `entityId`.
- Subcmd 6: signed byte 6 + int32 `entityId`.
- En ambos casos resuelve entidad local/remota y llama `entity.F0.C()` si existe.
- `b0/u.C()` marca `l0=true`, pone `h=0`, selecciona el estado `n=1`, reinicia contadores de animación y cambia la dirección/velocidad de salida. No elimina inmediatamente el objeto de `G1`; inicia su cierre.

#### 148.6. Subcomando 5: ejecutar definición de habilidad sobre un objeto

Payload: signed byte 5, int32 `ownerEntityId`, signed byte `skillIndex`, int32 `objectIndex`, signed int64 `parameter`, signed int64 `displayAmount`.

- Resuelve la entidad propietaria y el objeto de escena.
- Selecciona `b0/l.u1[skillIndex]` y llama `entity.G0(definition,mode)`; el modo es 0 si el bit 0x02 de la celda del mapa está presente, 1 si no.
- Asigna el objeto de escena a `entity.E0`, actualiza el long `object.h` y llama `object.E()` para recalcular porcentaje/estado visual.
- El segundo long puede generar feedback flotante; el sentinel -1 selecciona la cadena especial.
- Es un vínculo explícito entre el catálogo `NR_skill`, la entidad y un objeto de escena.

#### 148.7. Subcomando 7: retirar todos los objetos del propietario

Payload: signed byte 7 + int32 `entityId`.

- Si el ID corresponde al jugador local, limpia `entity.F0`.
- Recorre `G1` y elimina las instancias cuyo campo `w` coincide con el ID.
- Para entidades remotas hace la misma limpieza de su referencia y de la colección compartida.

#### 148.8. Comportamiento temporal del objeto

- `b0/u.D()` actualiza la animación y los estados de la instancia.
- Si `Y=true` y hay una entidad objetivo `D`, el objeto puede llamar a `D.z(E,F,...)` en el momento de la secuencia; si el objetivo es otro `b0/u`, puede llamar a su método `B()`.
- `E/F` son magnitudes long de HP/KI usadas por la secuencia; el renderer/actualizador no deriva fórmulas de daño, solo entrega esos valores al método de entidad.
- `b0/u.E()` convierte `h/i` a porcentaje (escala 0–100) y cambia la representación visual por tramos de progreso. Este porcentaje es del objeto/acción, no el HP del jugador.
- `C()` inicia el cierre; subcmd7 realiza la retirada final de objetos por propietario.

#### 148.9. Límites

- El sistema demuestra efectos/objetos temporizados que pueden aplicar cambios de HP/KI proporcionados por el servidor, con animación y feedback.
- No demuestra que todos los objetos `b0/u` sean jefes, trampas o NPCs; sus definiciones `Z/x` determinan la función concreta.
- No hay fórmula local de daño en estos handlers: los longs recibidos se almacenan/usan como magnitudes y el cliente solo los resta/aplica en el momento de animación.
- Los shorts/longs consumidos pero no usados deben conservarse en cualquier parser compatible.

Fuentes: `smali/a0/a.smali` (`:pswitch_2b`, outer -95); `smali/b0/u.smali` (`C()`, `D()`, `E()`, `h()`, `z()`); `smali/b0/e.smali` (`z(JJZZ)`, `G0()`); `smali/b0/l.smali` (`G1`, `I(index)`); `smali/m/e.smali`, `smali/m/c.smali`. Evidencia #38/#37.


### 149. Outer -8 a -13: subprotocolo de entidades y objetos de escena (REA #38/#37)

Los IDs -8 a -13 son ramas distintas del dispatcher `a0/a.n`. No deben confundirse con el ciclo de entidades -5/-6/-7 ni con outer -95.

#### 149.1. Outer -8 (0xF8): estado auxiliar de entidad

Payload: signed int32 `entityId`, signed byte `A0`, signed short `h3`, signed short `i3`.

- Resuelve la entidad con `b0/l.D(entityId)`.
- Asigna el byte a `entity.A0`.
- Llama `entity.j1(h3,i3)`, que almacena los dos shorts en `h3/i3`.
- No modifica directamente HP/KI ni coordenadas `p/q`. La semántica funcional de A0/h3/i3 sigue pendiente.

#### 149.2. Outer -9 (0xF7): progreso y finalización de objeto G1

Payload:
1. unsigned byte `objectIndex`;
2. signed int64 `progressValue`;
3. signed int64 `eventAmount`;
4. boolean `styleFlag`;
5. signed byte `effectId`.

Efectos:
- Resuelve `G1[objectIndex]`, asigna `h=progressValue` y llama `E()`, que calcula porcentaje `h*100/i` y selecciona el tramo visual.
- Si `eventAmount==1`, termina la rama sin feedback adicional.
- Si `eventAmount>1`, llama `B()`, que puede mover el objeto a su estado final `n=7`.
- Si `effectId!=-1`, crea un efecto `m/e` en la posición del objeto.
- Con `styleFlag=true`, muestra el valor con estilo de recompensa; si false y `eventAmount==-1`, vuelve a la posición base `r/s` y muestra texto especial; si es >1, muestra la magnitud.
- Es un mensaje de progreso/terminación y feedback para el objeto, no un HP update de entidad.

#### 149.3. Outer -10 (0xF6): HP de entidad asociado a objeto de escena

Payload: unsigned byte `objectIndex`, int32 `entityId`, int64 `newHp`, int64 `newKi`.

- Obtiene `G1[objectIndex]` y la entidad destino.
- Calcula `object.E = entity.L - newHp`, es decir, la diferencia entre el HP actual y el nuevo HP absoluto recibido.
- Asigna `entity.K=newKi`.
- Si el objeto ya está enlazado (`Y=true`), llama `entity.z(object.E,0,true,false)`; si no, llama `object.z(entity)` para iniciar la secuencia dirigida.
- La animación `b0/u.D()` puede aplicar el valor E al objetivo en la fase correspondiente. No se calcula daño: `newHp` llega desde el servidor.

#### 149.4. Outer -11 (0xF5): evento de daño HP/KI con efectos múltiples

Payload:
1. unsigned byte `objectIndex`;
2. signed int64 `hpDelta`;
3. signed int64 `kiDelta` (lectura tolerante a excepción; si falla conserva el valor fallback);
4. boolean `styleFlag`;
5. signed byte `effectId`;
6. signed byte `particleCount`;
7. por partícula: cuatro signed shorts y un signed int32.

Efectos:
- Resuelve el objeto y reinicia flags locales de combate/UI.
- Si el objeto ya está enlazado, aplica `entity.z(hpDelta,kiDelta,false,true)` al jugador local; si no, guarda ambos valores en `object.E/F` y enlaza el objeto al jugador.
- Si `effectId!=-1`, crea `m/e` en la posición del objeto.
- Cada registro de partícula crea un `Z/m` con coordenadas/offsets y un campo int32, añadido a `b0/l.E1`.
- La boolean controla el estilo del texto flotante de magnitud; el valor se presenta junto al objeto.

Esta rama es evidencia directa de que el cliente puede restar HP y KI recibidos del servidor mediante `b0/e.z(JJZZ)`, con efectos y partículas sincronizados.

#### 149.5. Outer -12 (0xF4): cierre, recompensa/feedback y partículas

Payload: unsigned byte `objectIndex`, signed int64 `amount`, boolean `styleFlag`, signed byte `particleCount`, y por entrada cuatro signed shorts + signed int32.

- Si el objeto existe y su estado `n!=0`, llama `C()` para iniciar cierre.
- Presenta `amount` como texto flotante; el estilo cambia con `styleFlag`.
- Crea cada `Z/m` con los cuatro shorts y el int32, y añade los efectos a `E1`.
- No actualiza directamente `entity.L/K` en esta rama.

#### 149.6. Outer -13 (0xF3): estado/progreso de objeto

Payload: unsigned byte `objectIndex`, signed byte `G`, signed byte `H`, signed int64 `progressValue`.

- Resuelve `G1[objectIndex]`.
- Asigna `G` y `H`; si H!=0, inicializa un parámetro de variación/ángulo `X`.
- Restaura posición de animación `j/k` desde `r/s`, fija `n=5`, limpia `l0`.
- Asigna `h=i=progressValue` y llama `E()` para recalcular porcentaje/estado visual.
- Ejecuta el efecto auxiliar `m/o.c(...)` en la posición del objeto.

#### 149.7. Lectura conjunta

- -9/-13 son actualizaciones de progreso/estado de objetos.
- -10/-11 son rutas de HP/KI y daño asociadas a objetos/animaciones.
- -12 cierra el objeto y acompaña la transición con feedback y partículas.
- -8 modifica campos auxiliares de entidad que aún no tienen etiqueta funcional.
- Los objetos se identifican por índice unsigned byte en `G1`, no por ID global de entidad.

Fuentes: `smali/a0/a.smali` (`:pswitch_56..`:pswitch_5b`); `smali/b0/u.smali` (`B()`, `C()`, `D()`, `E()`, `z()`); `smali/b0/e.smali` (`j1(SS)`, `z(JJZZ)`); `smali/Z/m.smali`; `smali/m/e.smali`; `smali/m/c.smali`. Evidencia #38/#37.


### 150. Outer -74 (0xB6): protocolo de sincronización por lotes de recursos privados (REA #38/#37, build optimizado)

**Enrutamiento:** sparse-switch secundario de `a0/a.n` asigna outer **-74** a `:sswitch_e`. El paquete tiene cuatro subcomandos y usa el mismo outer ID en ambas direcciones. El emisor cliente `a0/b.O(byte)` escribe outer -74 con un único byte de subcomando.

#### 150.1. Subcmd 0: iniciar/comprobar versión de lote

- Inbound lee signed byte 0 y signed int32 `remoteVersion`.
- Consulta `LM/a.E(resourceKey)` para obtener la versión guardada localmente.
- Si la versión local existe y coincide, el cliente evita reinicializar el conjunto de recursos y mantiene el estado/caché.
- Si no coincide, invalida/reinicia estado de recursos, limpia referencias de caché y prepara la pantalla/progreso de descarga mediante `b0/E` y `h0/h`.
- La clave de versión es un nombre de recurso/conjunto; no es el nombre de un archivo individual.

#### 150.2. Subcmd 1: declarar cantidad de recursos

- Inbound lee signed short `fileCount`.
- Lo almacena en `b0/E.E` como total para el progreso.
- El cliente responde outbound **outer -74/subcmd 2** mediante `a0/b.O(2)`.

#### 150.3. Subcmd 2: recibir un recurso individual

Payload:
1. modified UTF `remotePath`;
2. signed int32 `length`;
3. exactamente `length` bytes de contenido.

Procesamiento:
- Divide `remotePath` por `/` y conserva el último segmento.
- Construye la clave privada con el prefijo literal `x`, el `clientType` actual y ese último segmento.
- Lee el contenido completo del stream.
- Comprueba si el recurso privado existente es idéntico al payload; si no lo es, lo guarda mediante `LM/a.Y(key,bytes)`.
- Incrementa el contador de recursos recibidos y calcula porcentaje `received*100/total`.
- La versión optimizada omite el write cuando los bytes ya coinciden y omite el retardo artificial por archivo en ese caso. Para un archivo distinto/missing mantiene el pacing según modo.

#### 150.4. Subcmd 3: cerrar lote y guardar versión

- Inbound lee signed int32 `completedVersion`.
- Guarda la versión asociada al conjunto mediante `LM/a.a0(resourceKey, decimalVersion)`.
- El cliente responde outbound **outer -74/subcmd 3** mediante `a0/b.O(3)`.
- Desactiva flags de descarga, actualiza pantalla/cachés, llama `b0/l.X()`, limpia estado temporal y ejecuta `La0/b.G0()` para continuar la carga de recursos/escena.

#### 150.5. Máquina request/response

| Dirección | Outer | Subcmd | Función |
|---|---:|---:|---|
| Server → client | -74 | 0 | versión del conjunto |
| Server → client | -74 | 1 | total de archivos |
| Client → server | -74 | 2 | ACK/continuación después del total |
| Server → client | -74 | 2 | path + length + bytes de cada recurso |
| Server → client | -74 | 3 | versión final del lote |
| Client → server | -74 | 3 | ACK de cierre |

No se observó un ACK cliente por cada archivo individual; el flujo de control visible es por inicio, total y cierre del lote.

#### 150.6. Alcance y cautela sobre la optimización

- La estructura de subcomandos, path, longitud y bytes fue comparada contra el APK original sin parches (SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`). El parser wire es el mismo.
- En el original, esta rama usa `DataInputStream.read([BII)I`, escribe siempre el archivo y aplica el retardo artificial por archivo.
- En el optimizado, usa `readFully`, compara byte-a-byte para evitar escrituras idénticas y omite el retardo artificial cuando el recurso ya existe igual.
- Por tanto, el formato de red no cambió, pero sí cambió el comportamiento local de lectura/escritura/tiempos. El `read()` original puede devolver menos bytes que los solicitados; el build optimizado corrige ese riesgo con `readFully`. La comparación completa de los proyectos se documenta en la sección 162.
- No confundir este outer -74 con outer -32 (petición de un fondo faltante), outer -63 (apariencia dinámica) ni outer -112 (modo visual de objeto de escena).

Fuentes: `smali/a0/a.smali` (`:sswitch_e`); `smali/a0/b.smali` (`O(B)`); `smali/LM/a.smali` (`E`, `D`, `Y`, `a0`); `smali/b0/E.smali`; `smali/b0/l.smali`. Evidencia #38/#37, build optimizado.


### 151. Outer -70 (0xBA): diálogo server-driven con botón de cierre y enlace externo (REA #38/#37)

**Enrutamiento:** packed-switch de `a0/a.n` asigna outer **-70** a `:pswitch_4f`.

#### 151.1. Payload común

1. signed short `dialogCode`, guardado en `b0/e.C0`;
2. modified UTF `messageText`, pasado a `m/b.c(messageText, Z/z)` para registrar/mostrar el contenido;
3. signed byte `dialogType`.

#### 151.2. Tipo 0: diálogo con un botón

- Crea un botón `Z/c` con texto localizado `Z/Y.c1`, callback **1001**, asociado al controlador `m/b.I`.
- Posiciona el botón centrado en la parte inferior del diálogo.
- No lee campos adicionales en esta rama.

#### 151.3. Tipo 1: diálogo con acción externa y cierre

Después del byte de tipo 1 lee dos modified UTF:

1. `actionValue` (guardado como objeto de callback);
2. `actionLabel` (texto del botón).

Crea:
- botón de acción con texto `actionLabel`, callback **1000** y objeto asociado `actionValue`;
- botón de cierre con texto localizado `Z/Y.c1`, callback **1001**.

#### 151.4. Callbacks

- **1000:** interpreta el objeto como String, llama `LH/g.d(string)` para abrir/gestionar el destino externo, finaliza la actividad principal y ejecuta la limpieza de UI asociada.
- **1001:** limpia los controladores/diálogos `m/b.L`, `b0/e.G4` y `m/b.I`; actualiza flags de la UI y puede restablecer el estado de navegación del panel. Es cierre/aceptación del diálogo, no un packet ID.
- Los callbacks 1000/1001 son IDs de UI y no deben confundirse con outer IDs de red.

#### 151.5. Interpretación y límites

Este paquete permite que el servidor muestre texto y, opcionalmente, un botón cuyo valor se entrega a una ruta externa. No demuestra que todos los mensajes sean anuncios ni que el destino sea siempre una URL web; el callback solo confirma que el objeto String se pasa a `LH/g.d`.

Fuentes: `smali/a0/a.smali` (`:pswitch_4f`); `smali/m/b.smali` (`c(String,Z/z)`, `e(int,Object)`); `smali/Z/c.smali`; `smali/LH/g.smali`. Evidencia #38/#37.


### 152. Outer -57 (0xC7): confirmación Sí/No solicitada por entidad (REA #38/#37)

**Enrutamiento:** sparse-switch secundario de `a0/a.n` asigna outer **-57** a `:sswitch_d`. El cliente tiene un serializador dedicado `a0/b.l(byte,int,int,int)` que usa el mismo outer ID.

#### 152.1. Solicitud outbound

- `a0/b.l(0, entityId, _, _)` envía outer -57, signed byte subcmd **0**, signed int32 `entityId`.
- El serializador escribe solamente ese int32 cuando subcmd==0.
- Una llamada observada obtiene el ID desde `b0/e.a0().I0.y`, es decir, la entidad actualmente seleccionada como objetivo/interacción.

#### 152.2. Respuesta inbound

Outer -57 inbound lee:
1. modified UTF `messageText`;
2. signed int32 `argA`;
3. signed int32 `argB`.

Llama a `b0/l.u(argA,argB,messageText)`, que crea un popup de confirmación con dos botones localizados:
- **“Ya”** (sí), callback UI **0x2EE2**;
- **“Tidak”** (no), callback UI **0x2EE3**.

El objeto asociado conserva `argA/argB` para enviarlos en la respuesta.

#### 152.3. Decisión outbound

- Callback 0x2EE2 (Sí) envía outer -57/subcmd **1** + dos signed int32 (`argA,argB`).
- Callback 0x2EE3 (No) envía outer -57/subcmd **2** + los mismos dos signed int32.
- El serializer `a0/b.l` escribe ambos ints para subcmd 1 y 2.
- Los callbacks son IDs UI; los subcomandos 1/2 son valores wire.

#### 152.4. Interpretación y límites

Es un diálogo de confirmación server-driven asociado a una entidad objetivo. El texto y los dos parámetros los decide el servidor; el cliente solo presenta Sí/No y devuelve la elección junto con los parámetros. No se asigna significado funcional a `argA/argB` sin rastrear el origen servidor o los consumidores de cada respuesta.

Fuentes: `smali/a0/a.smali` (`:sswitch_d`); `smali/a0/b.smali` (`l(BIII)`); `smali/b0/l.smali` (`u(IILjava/lang/String;)`); `smali/Z/c.smali` (callbacks 0x2EE2/0x2EE3). Evidencia #38/#37.


### 153. Outer -14 (0xF2): partícula única asociada a entidad (REA #38/#37)

**Enrutamiento:** sparse-switch secundario de `a0/a.n` asigna outer **-14** a `:sswitch_c`.

#### 153.1. Payload y destino

1. signed int32 `entityId`;
2. signed short `offsetX`;
3. signed short `offsetY`;
4. signed short `effectParameter`.

El handler resuelve la entidad con `b0/l.D(entityId)`. Si no existe, cierra el mensaje y abandona la rama.

#### 153.2. Construcción

- Crea una instancia `Z/m` usando `offsetX`, `offsetY`, la posición actual `entity.p/q` y el último short como parámetro adicional.
- Añade la instancia a `b0/l.E1`, colección que procesa efectos/partículas temporales del mundo.
- No modifica HP/KI, coordenadas ni el registro de entidades.

#### 153.3. Límites

El paquete crea un único efecto asociado a la posición actual de una entidad. El significado exacto de `effectParameter` y el mapping de offsets a píxeles/frames dependen del renderer `Z/m`; no se etiqueta como daño ni como skill.

Fuentes: `smali/a0/a.smali` (`:sswitch_c`); `smali/Z/m.smali`; `smali/b0/l.smali` (`D(id)`, `E1`). Evidencia #38/#37.


### 154. Método común b0/e.z(JJZZ): aplicación local de HP/KI y feedback de daño (REA #38/#37)

Este método es el consumidor común de magnitudes de HP/KI recibidas por varios paquetes de combate y objetos de escena. No es un cálculo de daño: aplica dos deltas ya suministrados.

#### 154.1. Operación numérica

Con parámetros `hpDelta`, `kiDelta`, `showStyle`, `suppressOrMode`:

1. Guarda los dos booleanos en `V/U`.
2. Calcula `L = L - hpDelta` (HP actual).
3. Calcula `K = K - kiDelta` (KI actual).
4. Si el resultado de HP o KI queda negativo, lo fija en cero.
5. Reinicia los contadores/timers globales de feedback de daño `b0/l.y0/x0/v0/u0`.

No aplica defensa, armadura, crítico, resistencia, multiplicadores ni una fórmula a partir de atributos. Los deltas entran como argumentos.

#### 154.2. Feedback visual

- Si `hpDelta<=0`, presenta la cadena localizada `Z/Y.v2` en la posición de la entidad.
- Si `hpDelta>0`, construye el texto `"-" + hpDelta` y lo muestra con estilo distinto según el booleano `showStyle`.
- El segundo booleano y el estado `B0` controlan si se muestra el texto en pantalla.
- Si `hpDelta>0`, cambia `F2=6` para la reacción/estado de daño.
- Siempre dispara efecto local ID **80** mediante `m/o.d(80,entity,1)`.
- Si `W=true`, limpia ese flag y restablece `W2/X2` mediante `J0(short,short)`.

#### 154.3. Consumidores identificados

- Outer -95/subcmd 2/3 y outer -11 usan este método para aplicar magnitudes a una entidad objetivo.
- El ciclo de objeto `b0/u.D()` puede invocarlo al alcanzar una fase de animación.
- Los paquetes outer 56 y outer -30 HP update usan otras rutas para asignar HP absoluto y mostrar feedback, por lo que no deben forzarse a este método.

#### 154.4. Conclusión para el modelo de combate

El cliente ejecuta la resta y los efectos de presentación, pero el valor de daño/curación que entra en `z()` viene de la red o de un controlador de objeto alimentado por la red. No se encontró en este método una fórmula de daño basada en ataque/defensa. La fórmula autoritativa, si existe, debe estar en el servidor o en otro cliente/servidor distinto.

Fuentes: `smali/b0/e.smali` (`z(JJZZ)`); `smali/b0/u.smali` (`D()`); `smali/a0/a.smali` (handlers outer -95/-11); `smali/m/o.smali`. Evidencia #38/#37.


### 155. Consumidores UI de w0: lista de habilidades del perfil, separada de skillbars (REA #38/#37)

La sección 144 identifica `w0:[Z/K]` en el snapshot outer -107/subcmd2. El trazado de sus consumidores confirma que no es otra skillbar:

- `b0/y.J0()` configura la pantalla `D=30`, calcula el número de filas como `v0.length + w0.length` y establece el área de scroll.
- `b0/y.m0(canvas)` recorre primero `v0:[Z/l]` y después `w0:[Z/K]`, dibujando ambas colecciones en una lista común.
- Para cada `Z/K` con `a!=null`, el renderer muestra `Z/N.b` como nombre, `Z/K.c` como nivel y `Z/N.f` como icono.
- Para un `Z/K` placeholder con `a==null`, muestra `Z/K.l` y un icono por defecto.
- Por tanto, `w0` es una lista de entradas de habilidad/acción visibles en la pantalla de perfil/equipo; no equivale a `V2/W2` (skillbars), ni a `m0/n0` (colecciones activas de habilidades).

Esto confirma que el cliente mantiene al menos cuatro estructuras diferentes con objetos relacionados con habilidades: `w0` (lista de perfil), `m0/n0` (colecciones de habilidades cargadas/activas), `V2/W2` (dos barras) y `p0` (selección activa). Sus sincronizaciones deben mantenerse separadas.

Fuentes: `smali/b0/y.smali` (`J0()`, `m0(La0/b)`); `smali/a0/a.smali` (parser outer -107/subcmd2); `smali/Z/K.smali`, `smali/Z/N.smali`. Evidencia #38/#37.


### 156. Outer 112 (0x70): menú server-driven de grupos y opciones (REA #38/#37)

**Enrutamiento:** sparse-switch secundario de `a0/a.n` asigna outer **112** a `:sswitch_0`. Después del ID exterior lee un signed byte de subcomando.

#### 156.1. Subcmd 0: texto/código del panel

- Lee signed short y lo guarda en `b0/y.f2`.
- Lee modified UTF y lo guarda en `b0/y.e2`.
- No lee más campos en esta rama.

#### 156.2. Subcmd 1: grupos y opciones

- Lee signed byte `groupCount`.
- Dimensiona:
  - `b0/e.y0:[[String]]`;
  - `b0/e.z0:[[short]]`;
  - `b0/y.W1:[[String]]`.
- Por cada grupo:
  1. lee modified UTF `groupLabel`;
  2. pasa el texto por `b0/C.n`, que puede dividirlo en dos strings; si solo devuelve uno, el segundo se deja vacío;
  3. lee signed byte `optionCount`;
  4. por cada opción lee signed short `optionValue` y modified UTF `optionLabel`.
- Guarda las etiquetas y valores en arrays paralelos y asigna `W1` a `b0/y.P[25]`.
- Llama `b0/y.l1()` y `n1()`; `l1()` configura la pantalla de menú y termina en estado `D=24`, mientras `n1()` prepara el panel/overlay.

#### 156.3. Consumidores UI

- `b0/y.O0()` calcula el número de filas y scroll a partir de `y0` para el grupo seleccionado.
- `b0/y.T(canvas)` dibuja el valor short como icono/indicador y presenta el texto de cada opción.
- `W1/P[25]` conserva la estructura de etiquetas del menú; `z0` conserva los valores numéricos asociados.
- Los shorts son valores de opción suministrados por el servidor, no índices de entidad ni IDs de paquete.

#### 156.4. Límites

El paquete confirma una pantalla de menú con grupos y opciones cuyos textos/valores vienen del servidor. No se asigna a cada opción un significado (misión, tienda, viaje, entrenamiento, etc.) ni se afirma qué paquete se envía al elegirla; falta completar el trazado del callback de estado D=24.

Fuentes: `smali/a0/a.smali` (`:sswitch_0`); `smali/b0/y.smali` (`l1()`, `O0()`, `n1()`, `T(La0/b)`); `smali/b0/e.smali` (y0/z0); `smali/b0/C.smali`. Evidencia #38/#37.


### 157. Outer 94 (0x5E): mensaje de sistema en el canal de chat (REA #38/#37)

**Enrutamiento:** sparse-switch secundario de `a0/a.n` asigna outer **94** a `:sswitch_1`.

- Payload: un modified UTF `messageText`.
- El handler llama `b0/q.a(0,messageText)`.
- `b0/q.a` decodifica el texto con `b0/C.c`, evita duplicar el último mensaje si es idéntico, limita el historial local a un máximo aproximado de 10 entradas (cuando excede el límite elimina las primeras cinco) y agrega el texto al canal `Z/j`.
- El parámetro de canal es 0, por lo que este handler crea una línea de chat/mensaje de sistema sin entidad emisora.
- No hay entity ID, coordenadas ni datos de avatar en este paquete.

Fuentes: `smali/a0/a.smali` (`:sswitch_1`); `smali/b0/q.smali` (`a(ILjava/lang/String;)`); `smali/Z/j.smali`. Evidencia #38/#37.

### 158. Outer 92 (0x5C): chat de sistema o mensaje de jugador con avatar (REA #38/#37)

**Enrutamiento:** sparse-switch secundario de `a0/a.n` asigna outer **92** a `:sswitch_2`.

#### 158.1. Payload

1. modified UTF `senderName`;
2. modified UTF `messageText`, decodificado con `b0/C.c`;
3. si `senderName` no es cadena vacía:
   - signed int32 `entityId`;
   - cinco signed shorts en orden: `e2,d2,g2,h2,f2`;
   - signed byte adicional consumido sin guardarse.
4. Si `senderName` es vacío, no lee el bloque de entidad.

#### 158.2. Efecto

- **senderName vacío:** concatena el texto decodificado y lo añade al canal de sistema `b0/l.E2` mediante `b0/q.a(0,text)`.
- **senderName no vacío:** crea una entidad de presentación `b0/e` con ID, partes/atributos `e2,d2,g2,h2,f2` y nombre `X=senderName`; agrega el mensaje al canal `b0/l.F2` con esa entidad asociada para mostrar la identidad/avatar del emisor.
- Si el panel de chat está abierto en estado UI 8, actualiza el panel para mostrar el mensaje nuevo.

#### 158.3. Límites

El paquete es un mensaje de chat con datos opcionales de avatar. La entidad creada es de presentación para el canal de chat; este handler no la registra en `D1` como entidad activa del mundo ni le asigna HP/KI/posición.

Fuentes: `smali/a0/a.smali` (`:sswitch_2`); `smali/b0/q.smali` (`a`, `b`); `smali/b0/e.smali`; `smali/Z/j.smali`. Evidencia #38/#37.


### 159. Outer 90 (0x5A): actualización de atributos/subpartes de un objeto del jugador (REA #38/#37)

**Enrutamiento:** sparse-switch secundario de `a0/a.n` asigna outer **90** a `:sswitch_3`, que delega en `a0/a.A(LY/a)`.

#### 159.1. Payload

1. unsigned byte `itemIndex`;
2. signed int32 consumido pero no conservado;
3. signed byte consumido pero no conservado;
4. secuencia sentinel-terminated de registros `Z/o`, leídos con `a0/a.u(LY/a)`.

No hay contador de registros en esta rama. La secuencia termina cuando `a0/a.u` lee el tipo sentinel -1 y devuelve null, o cuando ocurre una excepción de lectura.

#### 159.2. Destino y mutación

- Resuelve `b0/l.O1.v0[itemIndex]` (entrada `Z/l` del perfil del jugador).
- Reemplaza `Z/l.c` por un vector nuevo.
- Añade cada `Z/o` devuelto por `a0/a.u` hasta el sentinel.
- El parser `a0/a.u` lee signed short `type` + signed int32 `value`; los tipos 22/23 convierten el valor a escala /1000 y se remapean a tipos 6/7; tipo -1 termina la lista.

#### 159.3. Interpretación

Es una actualización incremental de la lista de atributos/subpartes asociada a un objeto concreto del jugador, no un reemplazo de todo el inventario ni una creación de entidad. Los campos `Z/o.a` y `Z/o.b` se usan después por el renderer y por las descripciones del objeto.

No se asignan nombres como ataque, defensa, crítico o bonificación a cada tipo numérico hasta terminar de mapear la tabla `b0/l.k` y sus consumidores.

Fuentes: `smali/a0/a.smali` (`:sswitch_3`, `A(LY/a)`, `u(LY/a)`); `smali/Z/l.smali`; `smali/Z/o.smali`; `smali/b0/l.smali` (`O1`). Evidencia #38/#37.


### 160. Outer 54 (0x36): ejecutar acción NR_skill y vincular secuencia de objetos G1 a entidad (REA #38/#37)

**Enrutamiento:** sparse-switch secundario de `a0/a.n` asigna outer **54** a `:sswitch_4`.

#### 160.1. Payload

1. signed int32 `entityId`;
2. unsigned byte `skillIndex`;
3. hasta diez signed bytes `objectIndex`, cada uno índice en `b0/l.G1`.

No hay contador de objetos explícito: el handler intenta leer hasta diez índices y termina el bucle cuando la lectura lanza excepción. Cada índice se resuelve con `G1.elementAt(index)`.

#### 160.2. Efecto

- Resuelve la entidad con `b0/l.D(entityId)`; si no existe, cierra el mensaje.
- Resuelve `b0/l.u1[skillIndex]` (definición `Z/M` de `NR_skill`).
- Llama `entity.G0(definition,mode)`; el modo es 0 si el bit 0x02 de la celda de mapa bajo la entidad está presente, 1 si no.
- Reúne los objetos `b0/u` recibidos en un array temporal.
- Si hay al menos uno, asigna el array a `entity.L0`, limpia `entity.I0` y asigna el primer objeto a `entity.E0`.
- Ajusta la dirección `entity.x` a 1 o -1 comparando la posición horizontal de la entidad con `firstObject.j`.

#### 160.3. Interpretación

Es una orden server→cliente que combina una definición de habilidad con una secuencia de objetos visuales/temporizados del escenario. Vincula la habilidad de la entidad con instancias `b0/u`; no contiene un valor de daño explícito ni calcula HP/KI.

El máximo de diez índices y el fin por excepción son parte del parser observado; no reemplazar por un contador inventado. El significado de cada índice depende del orden de `G1` ya construido para el mapa.

Fuentes: `smali/a0/a.smali` (`:sswitch_4`); `smali/b0/e.smali` (`G0()`, `L0/E0/I0/x`); `smali/b0/l.smali` (`u1`, `G1`, `D(id)`); `smali/b0/u.smali`. Evidencia #38/#37.


### 161. Outer 50 (0x32): catálogo de entradas descargables con título, descripción e indicador local (REA #38/#37)

**Enrutamiento:** sparse-switch secundario de `a0/a.n` asigna outer **50** a `:sswitch_5`.

#### 161.1. Payload

- signed byte `entryCount`;
- por cada entrada:
  1. signed short `entryId`;
  2. modified UTF `title`;
  3. modified UTF `description`.

El handler limpia `b0/y.P2` y crea un `b0/k` por registro con:
- `c=entryId`;
- `a=title`;
- `b=description`;
- `d=(LM/a.D(decimal(entryId)+".") != -1)`, indicador de que existe localmente el recurso/archivo asociado.

#### 161.2. UI y selección

- El renderer de `b0/y.T(canvas)` dibuja el título `a`; si `d=false`, muestra una animación/icono de descarga.
- Al seleccionar una entrada, `b0/y.o1()` marca `d=true`, persiste un marcador local con `LM/a.Z(1,decimal(entryId)+".")`, divide `description` en líneas y las guarda en `b0/y.Q2` para la vista de detalle.
- La vista de detalle calcula filas y scroll a partir del texto dividido; el ID y la descripción siguen asociados a la entrada seleccionada.

#### 161.3. Interpretación y límites

Es un catálogo server-driven de entradas asociadas a recursos locales descargables, con título y texto de detalle. El renderer y la comprobación de archivo son compatibles con un catálogo de mapas/misiones/episodios, pero el código analizado no proporciona una etiqueta inequívoca; no fijar cuál de esas categorías es sin rastrear el origen del catálogo y la acción posterior de descarga.

El booleano `d` refleja la comprobación local de un marcador/recurso, no un estado online/offline del servidor.

Fuentes: `smali/a0/a.smali` (`:sswitch_5`); `smali/b0/y.smali` (`T(La0/b)`, `o1()`, `P2/Q2`); `smali/b0/k.smali`; `smali/LM/a.smali` (`D`, `Z`). Evidencia #38/#37.


### 162. Comparación integral del APK original y el optimizado: alcance real de las diferencias (REA pristine + REA #37/#38)

**Objetivo:** comprobar si las conclusiones de protocolo extraídas de los builds optimizados describen también el cliente original sin parches.

#### 162.1. Artefactos y hashes

- APK original 2.5.0 descargado por el workflow desde la fuente de distribución configurada:
  - SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.
- APK optimizado analizado por REA #37/#38:
  - SHA-256: `6d100101bdfdc055c1a2bbf814e5c69d2df5236d1edcc5a05b2d2253efc8a8ff`.
- Ambas decodificaciones contienen exactamente **580 archivos Smali**; no hay archivos Smali presentes solo en una de las dos.
- Comparación SHA-256 archivo por archivo: **571 archivos idénticos y 9 archivos distintos**.
- REA sobre el original ejecutó package inspection + 9 class inspections; los 10 archivos `.exit` terminaron en código 0.

#### 162.2. Clases y métodos modificados

| Clase | Métodos distintos | Área |
|---|---|---|
| `M/a` | `X(String,String,String)`, `D(String,[B)` | Caché/consulta de recursos locales |
| `a0/a` | `n(LY/a;)` | Recepción de recursos outer -74 |
| `b0/E` | `f()`, `s()` | Pantalla/estado de descarga |
| `b0/e` | `cachePlayerSprite(Z)`, `l0(La0/b;)` | Caché de sprites del jugador |
| `b0/t` | `b(La0/b;)` | Caché/render de listas UI |
| `m/c` | `b(La0/b;III)` | Render compartido de efectos |
| `m/e` | `d(La0/b;)` | Render de efecto |
| `m/f` | `a(IIIII,La0/b;)`, `b(DataInputStream)`, `d(String)`, `e(B,[B)` | Caché/carga/lookup de sprites |
| `m/n` | `a(La0/b;)` | Render de partículas |

No se detectaron diferencias en `a0/b` (serializadores), `M/a.V` (dispatcher gameplay), `b0/l` (registro de entidades), `b0/u` (objetos de escena), `b0/y` (pantallas/render UI) ni en los métodos de combate `b0/e.z`, `G0`, `Y`.

#### 162.3. Diferencia wire dentro de a0/a.n

El único método de protocolo modificado es `a0/a.n(LY/a;)`, pero el diff se limita al subcomando 2 de outer -74:
- Original: `read([BII)I` → `LM/a.Y(key,bytes)` siempre → retardo artificial por archivo.
- Optimizado: `readFully([BII)V` → compara con `LM/a.D(key,bytes)` → solo escribe si es distinto → omite retardo si ya era idéntico.
- El prefijo del paquete, UTF path, int32 length y bytes de contenido no cambiaron.
- El resto de `a0/a.n` es idéntico; por ello los demás handlers inbound de ese dispatcher (incluidos -45, -95, -74 subcmd0/1/3, -107, -112, -57, -14, 50, 54, 90, 92, 94 y 112) tienen el mismo código Smali original/optimizado.

#### 162.4. Consecuencia para el estudio

- Los hallazgos de protocolo y gameplay documentados en las secciones 59–161 son aplicables al APK original, salvo la diferencia local de I/O/pacing de outer -74/subcmd2 indicada en sección 150.
- Los hallazgos de rendimiento/cache/render deben marcarse como comportamiento del build optimizado cuando correspondan a los 8 métodos de render/cache listados arriba.
- La comparación #37/#38 demuestra que los dos artefactos optimizados son iguales en Smali; la comparación original/pristine ahora demuestra exactamente qué cambios se introdujeron respecto del APK distribuido.
- No se ha modificado el APK original ni se ha probado una sesión real de juego; esto es análisis estático de los binarios.

Fuentes: REA pristine artifact del workflow `research-original-audit-20261209`; `report/original-sha256.txt`, `report/optimized-sha256.txt`, `report/rea-original/*`; comparación de los 580 archivos `.smali` entre `decoded-original` y `decoded`; scripts en `patches/`. Evidencia #37/#38 + original pristine.


### 163. Outer 40/41/43: configuración, avance de etapa y progreso de panel Z/T (REA #38/#37)

Este trío actualiza el objeto `b0/e.q0:Z/T`, que el renderer presenta como un panel de progreso por etapas. No se asigna un nombre funcional (entrenamiento, misión, evento) sin evidencia de la fuente de contenido.

#### 163.1. Outer 40 (0x28): crear configuración de progreso

Packed-switch `:pswitch_41`. Payload:
1. signed short `c`;
2. signed byte `a`;
3. modified UTF `d` (decodificado);
4. modified UTF `e` (decodificado);
5. signed byte `count`;
6. por entrada:
   - modified UTF `f[i]` (decodificado);
   - signed byte `Q1[i]`;
   - signed short `R1[i]`;
   - modified UTF `g[i]` (decodificado);
   - inicializa `b[i]=-1`;
7. signed short `h` (si falla la lectura, -1);
8. hasta `count` signed shorts que rellenan `b[i]`; si la lectura falla, conserva los valores anteriores/fallback.

Crea `Z/T(c,a,d,e,f,b,h,g)` y lo asigna a `q0`. Si existe `H0:Z/z`, llama `Z/z.k1()`; después llama `b0/e.M0()`. Ajusta `f0/a.N=150` como parámetro de transición UI.

#### 163.2. Outer 41 (0x29): avanzar etapa

Packed-switch `:pswitch_40`. No lee payload:
- `f0/a.N=100`;
- incrementa `q0.a` en 1;
- pone `q0.h=0`;
- llama `Z/z.k1()` y `b0/e.M0()`.

Esto es una transición local de etapa y reinicio del contador de progreso.

#### 163.3. Outer 43 (0x2B): actualizar progreso actual

Sparse-switch `:sswitch_6`. Payload:
1. signed short `progress`;
2. intenta leer dos signed shorts adicionales.

Efectos:
- llama `b0/H.a()`;
- asigna `q0.h=progress`;
- fija `f0/a.N=50`;
- si `H0` existe, llama `Z/z.k1()`;
- los dos shorts opcionales se guardan en `b0/e.A1/B1`.

#### 163.4. Renderer y semántica confirmada

- El renderer lee `q0.h` como progreso actual y `q0.b[i]` como umbrales/objetivos por etapa.
- Construye texto `h / b[i]`; cuando ambos coinciden, dibuja el estado de finalización con una ruta visual distinta.
- Usa `q0.d/e/f/g` como textos descriptivos y `Q1/R1` como parámetros de cada línea.
- `a` es un contador/índice de etapa incrementado por outer 41; `h` es el progreso dentro de la etapa.

#### 163.5. Límites

El cliente demuestra un panel de progreso por etapas con valores y textos suministrados por el servidor. No demuestra qué actividad del juego produce el progreso ni qué condición del servidor provoca el avance de etapa.

Fuentes: `smali/a0/a.smali` (`:pswitch_40`, `:pswitch_41`, `:sswitch_6`); `smali/Z/T.smali`; `smali/b0/e.smali` (`M0`, `q0`, `A1/B1`); `smali/Z/z.smali`; `smali/b0/y.smali` (renderer de q0). Evidencia #38/#37 y original pristine.


### 164. Outer 38 (0x26): diálogo persistente Z/z por ID (REA #38/#37)

**Enrutamiento:** packed-switch de `a0/a.n` asigna outer **38** a `:pswitch_43`.

#### 164.1. Payload

1. signed short `dialogId`;
2. modified UTF `text`, decodificado con `b0/C.c`;
3. intenta leer signed short `dialogCode`; si falla, conserva el valor por defecto.

#### 164.2. Actualización o creación

- Recorre `b0/l.H1`, colección de diálogos `Z/z`.
- Si encuentra un objeto cuyo `Z/z.k5.a == dialogId`, llama `m/b.f(text,existingDialog)`, actualiza la UI mediante `b0/y.N()` y termina. Es una continuación/actualización del diálogo existente.
- Si no existe:
  - crea un nuevo `Z/z` con `dialogId` y el contexto/canal actual de `b0/l.E2`;
  - si el tipo interno del diálogo es 5, actualiza `b0/e.y=5`;
  - asigna `dialogCode` a `b0/e.C0` si la lectura opcional tuvo éxito;
  - llama `m/b.f(text,newDialog)` y refresca la UI.

#### 164.3. Interpretación

Es un mensaje server-driven de diálogo con identidad persistente: el short permite continuar un diálogo ya abierto o crear uno nuevo. El texto se entrega al sistema `m/b`, que gestiona el contenido/ventana. No es una entidad activa del mundo ni un mensaje de chat ordinario.

El significado de `dialogId`, `dialogCode` y de los tipos internos de `Z/z` sigue pendiente de asociar con NPC/actividad específica.

Fuentes: `smali/a0/a.smali` (`:pswitch_43`); `smali/Z/z.smali`; `smali/m/b.smali` (`f(String,Z/z)`); `smali/b0/l.smali` (`H1/E2`); `smali/b0/y.smali` (`N()`). Evidencia #38/#37 y original pristine.


### 165. Outer 27 (0x1B): menú server-driven de acciones con respuesta short (REA #38/#37)

**Enrutamiento:** sparse-switch secundario de `a0/a.n` asigna outer **27** a `:sswitch_8`.

#### 165.1. Payload inbound

1. modified UTF consumido por el handler, sin almacenarse en este camino;
2. signed byte `optionCount`;
3. por opción:
   - modified UTF `optionLabel`;
   - signed short `optionValue`.

El handler crea un `Z/c` por opción, con texto `optionLabel`, owner `f0/a.x`, callback UI **0x15AF3** y objeto asociado `Short(optionValue)`. El vector se pasa a `b0/t.e(options)` para mostrar el menú.

#### 165.2. Respuesta outbound

- Al elegir una opción, `f0/a.e(0x15AF3,Short)` construye outer **27** y escribe un único signed short con el `optionValue` seleccionado.
- El valor es el código de acción que suministró el servidor; no es el índice visual del botón ni un ID de entidad.
- El callback UI 0x15AF3 no es un packet ID.

#### 165.3. Interpretación y límites

Es un menú genérico server-driven: el servidor decide etiquetas y códigos, el cliente los presenta y devuelve el short elegido. El UTF inicial no se usa por este handler; no asignar significado (título, descripción o token) sin hallar otro consumidor.

La acción concreta asociada a cada `optionValue` se resuelve en servidor y no se puede inferir solo del cliente.

Fuentes: `smali/a0/a.smali` (`:sswitch_8`); `smali/b0/t.smali` (`e(Lh0/g;)`); `smali/Z/c.smali`; `smali/f0/a.smali` (`e(ILjava/lang/Object;)`, callback 0x15AF3); `smali/a0/b.smali` (outer 27 serializer). Evidencia #38/#37 y original pristine.


### 166. Outer 29 (0x1D): lista server-driven de puntos/entradas y pantalla D=3 (REA #38/#37)

**Enrutamiento:** sparse-switch secundario de `a0/a.n` asigna outer **29** a `:sswitch_7`, que delega en `b0/l.c0(message)`.

#### 166.1. Payload

- signed byte `entryCount`;
- por cada entrada:
  1. signed byte `n[i]`;
  2. signed byte `o[i]`;
  3. signed byte `p[i]`;
  4. signed byte `q[i]`;
  5. signed byte `hasDetails`;
  6. si `hasDetails==1`: modified UTF `t[i]`, signed int32 `r[i]`, modified UTF `u[i]`, signed int32 `s[i]`.

El parser dimensiona ocho arrays paralelos en `b0/l`: cuatro arrays byte `n/o/p/q`, dos arrays int `r/s` y dos arrays String `t/u`.

#### 166.2. Efecto UI

Después de leer la lista:
- asigna `b0/y.D=3`;
- llama `S0(0)`, `Q0()`;
- reinicia `m/n`;
- llama `n1()` para reconstruir el panel.

El renderer `b0/l.d(canvas)` consume los arrays para dibujar los elementos y sus metadatos opcionales. Es una pantalla de lista/entradas asociadas al sistema de mapa/escena.

#### 166.3. Límites

El formato de registros y la transición a D=3 están confirmados. Los cuatro bytes y los pares UTF/int se conservan como campos paralelos, pero no se asignan significados como coordenada, portal, misión o precio hasta rastrear la selección y la tabla de definiciones. No es el mismo catálogo outer 50 (P2) ni el menú de acciones outer 27.

Fuentes: `smali/a0/a.smali` (`:sswitch_7`); `smali/b0/l.smali` (`c0(LY/a;)`, `d(La0/b;)`); `smali/b0/y.smali` (estado D=3). Evidencia #38/#37 y original pristine.


### 167. Outer 20 (0x14): objeto de evento/marker ligado a mapa (REA #38/#37)

**Enrutamiento:** sparse-switch secundario de `a0/a.n` asigna outer **20** a `:sswitch_a`. El handler acepta un primer signed byte 0 y delega en `a0/a.w(message,0)`, que lee un segundo byte como subtipo interno.

#### 167.1. Subtipo interno 0: crear evento

Payload después de los dos bytes de control:
1. signed short `mapId`;
2. modified UTF `title`;
3. modified UTF `description`;
4. signed int32 `value`;
5. signed short `threshold`;
6. signed byte `extraState`.

Crea `Z/k` y lo guarda en `b0/l.i4`. Los campos confirmados:
- `l=mapId`;
- `j=title`, `k=description`;
- `b=value` (si <=0, constructor aplica fallback 1);
- `m=threshold`;
- `g=extraState`;
- `a=0`, `h=i=0`;
- `n` se inicializa con el reloj local.

#### 167.2. Subtipo interno 1: posición

- Lee dos signed int32 `x/y`.
- Si `i4` existe, actualiza `a=0`, `c=x`, `d=y`.

#### 167.3. Subtipo interno 2: cerrar/activar ruta

- Lee signed byte `mode`; solo 1 y 2 se conservan como modos especiales, cualquier otro valor se normaliza a 0.
- Limpia `b0/l.i4`.
- Llama `b0/l.l(mode,-1,0,currentMapX,currentMapY,0,-1,0,null)` para cambiar el estado/panel de mapa asociado.

#### 167.4. Subtipo interno 4: flags de estado

- Lee dos signed bytes.
- Si `i4` existe, los asigna a `h` e `i`.

#### 167.5. Subtipo interno 5: valor/tiempo

- Lee signed short `value`.
- Si `i4` existe, asigna `m=value` y actualiza `n` con el reloj local.

#### 167.6. Renderer y límites

- El renderer de `b0/l` usa `i4` para mostrar el evento solo cuando el `mapId` coincide con el mapa actual y se cumplen los flags de estado.
- Los textos `title/description`, posición `c/d`, parámetro `value`, umbral `threshold`, flags `g/h/i` y timestamp `n` se mantienen en el objeto.
- El sistema es un evento/marker asociado a un mapa con estados y temporización. Puede representar una actividad o punto especial, pero no se etiqueta como jefe, portal, misión o evento temporal concreto sin el origen del contenido.
- No confundir este objeto `Z/k` con `b0/u` scene objects ni con el catálogo P2 de outer 50.

Fuentes: `smali/a0/a.smali` (`:sswitch_a`, `o(LY/a;)`, `w(LY/a;I)`); `smali/Z/k.smali`; `smali/b0/l.smali` (`i4`, `l0()`, `l()`). Evidencia #38/#37 y original pristine.


### 168. Outer 20/subtipo 2: cierre del marker y creación de una instancia Z/h en las listas de escena (REA #38)

**Objetivo:** seguir el efecto local del subtipo 2 más allá de la limpieza de `b0/l.i4`, sin atribuirle un significado de gameplay que el cliente no demuestra.

#### 168.1. Parámetros entregados al helper

Después de leer el signed byte `mode`, el handler normaliza el valor: 1 y 2 se conservan; cualquier otro valor pasa a 0. Luego limpia `b0/l.i4` y llama:

`b0/l.l(mode, -1, 0, f0/a.V, f0/a.W, 0, -1, 0, null)`

La llamada no construye ni envía un paquete de red. Es una creación local de objeto.

#### 168.2. Construcción de Z/h

`b0/l.l(IIIIIIIS[LZ/F;)V` crea una instancia `Z/h` y asigna los argumentos a sus campos:
- `f = mode`;
- `g = -1`;
- `e = 0`;
- `l/m = f0/a.V / f0/a.W` (inicialmente centro de pantalla X/Y; el primer update de `Z/h.r()` cambia `m` al valor inicial de `x=0`);
- `r = 0`;
- `p = -1`;
- `E = 0`;
- `J` queda sin asignar porque el último argumento es null.

Inicializa además sus vectores/arreglos de estado, temporizador `F`, contadores y flags `G/H`. Llama a `Z/h.c()` y `Z/h.a()` antes de registrarlo. La función exacta de este modo se detalla en la sección 169: es una animación visual transitoria.

#### 168.3. Clasificación y ciclo de vida

`b0/l.k(Z/h)` selecciona una de cuatro colecciones estáticas de `Z/f` según `Z/h.r`:
- `r == 0` → `Z/f.d`;
- `r == 1` → `Z/f.b`;
- `r == 2` → `Z/f.c`;
- cualquier otro valor → `Z/f.a`.

Como esta llamada concreta fija `r=0`, la instancia creada por outer 20/subtipo 2 se agrega a `Z/f.d`.

El ciclo general de `Z/f` confirma que no es un simple dato descartable:
- `Z/f.f()` recorre las instancias y actualiza sus contadores/estado; `b0/l` invoca este método para las cuatro colecciones en su ciclo de actualización.
- `Z/f.d(La0/b)` recorre la colección y dibuja las instancias que no tienen el flag `G` activado; `b0/l` llama a los renderers de estas colecciones desde sus rutas de dibujo.
- `Z/f.e()` marca las instancias como terminadas (`G=true`) y las elimina de la colección.

#### 168.4. Qué podemos y qué no podemos concluir

Confirmado: el subtipo 2 cierra el marker `Z/k` y crea un objeto local `Z/h` asociado inicialmente al centro de pantalla, no a coordenadas del mapa, que entra en el grupo `Z/f.d` y participa en actualización/renderizado.

No confirmado: que `Z/h` sea una ruta de navegación, una misión, un portal, una flecha de destino o un indicador de jefe. Los campos `f/g/e/l/m/p/E` y los modos 0/1/2 necesitan trazarse dentro de `Z/h.c()`, `Z/h.a()` y sus consumidores antes de darles esos nombres.

**Implicación para un servidor compatible:** no basta con implementar el cambio de `i4` a null; el paquete puede desencadenar también la construcción local de esta instancia auxiliar. Hay que preservar el orden: leer mode → normalizar → limpiar marker → construir `Z/h` con centro de pantalla → inicializar → insertar en la colección `r=0`.

Fuentes: `smali/a0/a.smali` (`w(LY/a;I)`, subtipo 2); `smali/b0/l.smali` (`l(IIIIIIIS[LZ/F;)V`, `k(LZ/h;)`, ciclo de actualización/render); `smali/Z/h.smali` (`a()`, `c()`); `smali/Z/f.smali` (`d`, `e`, `f`). Evidencia REA #38. No se asigna semántica server-side.


### 169. Identificación del objeto Z/h creado por outer 20/subtipo 2: efecto animado de pantalla, no ruta del mapa (REA #38)

Esta sección corrige expresamente la hipótesis provisional de la sección 168: los dos enteros entregados a `b0/l.l` no son coordenadas del mapa. Son `f0/a.V` y `f0/a.W`, inicializados como la mitad de las dimensiones de pantalla `T` y `U`.

#### 169.1. Mapeo exacto de modo a recurso visual

El primer argumento de `b0/l.l` se guarda en `Z/h.f`. Para los tres valores admitidos por outer 20/subtipo 2:
- modo 0 → `Z/h.k(0)` crea `Lg0/a(4)`;
- modo 1 → `Z/h.k(1)` crea `Lg0/a(5)`;
- modo 2 → `Z/h.k(2)` crea `Lg0/a(6)`.

El constructor `Lg0/a(int)` intenta cargar `/e/e_{id}.png`. Si encuentra el bitmap, obtiene su ancho, alto y cantidad de frames a partir de la tabla estática `Z/h.Z`. Por tanto, los tres modos seleccionan tres sprite sheets de efectos `e_4.png`, `e_5.png` y `e_6.png`; no seleccionan una categoría de ruta ni un destino de mapa.

#### 169.2. Inicialización y trayectoria en pantalla

Después de `k(mode)`, `Z/h.a()` configura:
- duración interna `i=100` ticks;
- destino vertical `z = f0/a.U / 3 + 10`;
- velocidad inicial `v=10`;
- posición vertical acumulada `x=0`;
- flag `H=false`.

En cada ciclo de actualización, `Z/f.f()` incrementa `s` y, para `f=0/1/2`, llama a `Z/h.r()`. Este método:
1. fija `l=f0/a.V` (centro horizontal de pantalla);
2. asigna `m=x` (posición vertical actual);
3. marca `G=true` cuando `s>i`;
4. incrementa `v` en 1 por tick, con tope 15;
5. avanza `x) sumando la velocidad, limitado por `z`;
6. al alcanzar `z`, activa `H`.

La coordenada vertical inicial es, por tanto, 0 en el primer update; el objeto asciende/avanza desde la parte superior central hacia `U/3+10`, no hacia una posición de mundo. El valor inicial `m=f0/a.W` asignado por el constructor solo es transitorio: `r()` lo reemplaza en el primer tick.

#### 169.3. Renderizado y finalización

La ruta de dibujo de `Z/f.d(La0/b)`, para `f=0/1/2`, usa `Z/h.b`:
- frame = `(s / 5) % frameCount`;
- posición = `(l,m)`;
- pasa el modo de dibujo `0x21` al renderer `Lg0/a.a(...)`.

Así, el frame avanza cada cinco ticks. La colección actualiza y dibuja el objeto mediante el ciclo general de `Z/f`; al quedar `G=true`, la instancia se retira de la colección. El umbral de vida es superior a 100 ticks según la comparación `s>i`, salvo que ocurra una excepción o limpieza externa.

#### 169.4. Conclusión corregida

Outer 20/subtipo 2:
1. lee un byte de modo y normaliza a 0, 1 o 2;
2. elimina el marker `Z/k` de `b0/l.i4`;
3. crea una animación visual transitoria en la colección `Z/f.d`;
4. la animación usa `/e/e_4.png`, `/e/e_5.png` o `/e/e_6.png`;
5. se dibuja centrada horizontalmente y progresa verticalmente por la pantalla durante su ciclo.

**No es evidencia de una ruta, portal, misión o waypoint del mapa.** El significado de gameplay del evento que provoca este efecto sigue dependiendo del contexto de servidor que envía el subtipo 2; lo que sí queda identificado es el efecto local del cliente.

#### 169.5. Precaución para implementar el protocolo

No convertir los argumentos `f0/a.V/W` en coordenadas de mundo ni multiplicarlos por 24. Son valores de layout derivados del tamaño de pantalla. Mantener el modo como signed byte de entrada y normalizar exactamente: 1→1, 2→2, cualquier otro→0.

Fuentes: `smali/a0/a.smali` (handler outer 20, subtipo 2); `smali/com/blue/dragonball/MainActivity.smali` (inicialización `V=T/2`, `W=U/2`); `smali/b0/l.smali` (`l(IIIIIIIS[LZ/F;)V)); `smali/Z/h.smali` (`a()`, `k(I)`, `r()`); `smali/Z/f.smali` (`d(La0/b;)`, `f()`); `smali/g0/a.smali` (carga y dibujo de sprite sheet). Evidencia REA #38.


## 170. Catálogo detallado del motor de efectos Z/h, modos 16–26 y activación desde outer -45 (REA #38)

**Alcance de evidencia:** inspección del Smali decodificado por REA #38. Esta sección demuestra la implementación del cliente. No revela la semántica autoritativa de cada acción en el servidor ni asigna nombres de habilidades a los códigos numéricos.

### 170.1. Estructura del motor y ciclo de vida

`Z/h` es una máquina de estados de efectos visuales. Los campos más relevantes observados en sus consumidores son:
- `f`: modo de efecto (se compara con 0–3, 9–11 y 16–26).
- `g`: variante del modo.
- `e`: clave numérica que entra en el nombre del recurso `Skills_{grupo}_{e}_{frame}`.
- `I`: entidad de referencia para efectos asociados a un actor.
- `K`: objetivo puntual `Z/F`; `J`: lista opcional de objetivos.
- `Y`: array de hojas de sprites `g0/a`; `a`: vector de partículas/elementos `Z/F`.
- `s`: contador de actualización; `E`: duración configurada; `F`: marca temporal de inicio; `G`: marca de finalización.
- `r`: bucket de dibujo/actualización, no un tipo de habilidad.

El constructor genérico `b0/l.l(...)` crea `Z/h`, llama a `c()` para resolver los recursos, llama a `a()` para inicializar el estado y lo registra. `b0/l.k(Z/h)` selecciona cuatro vectores de `Z/f`: `r=0 → Z/f.d`, `r=1 → Z/f.b`, `r=2 → Z/f.c`, cualquier otro valor → `Z/f.a`. El constructor asociado `b0/l.m(...)` crea una instancia vinculada a una copia/estado de entidad y puede recibir un objetivo puntual.

Cada bucket se actualiza desde `Z/f.f()`: recorre sus objetos en orden inverso, incrementa `s`, despacha la rutina de actualización por modo y retira los objetos marcados `G` o que fallen en el procesamiento. El dibujo se realiza por separado mediante `Z/f.d(La0/b)`, con rutinas distintas para sprites simples, composiciones y partículas. `Z/f.e()` marca para terminar los objetos del bucket correspondiente. Por tanto, creación, actualización, render y limpieza son fases separadas.

### 170.2. Tabla corregida de recursos de sprites

`Z/h.c()` construye nombres exactos con el formato `Skills_{grupo}_{e}_{frame}` y llama a `LM/a.q(nombre)`. Si no encuentra ese recurso, usa una hoja local `/e/e_{fallback}.png`. La tabla obtenida directamente del packed-switch es:

| Modo `f` | Variante `g` | Grupo y frames `Skills` | Fallback local si no existe |
|---:|---:|---|---|
| 16 | 0 | grupo 24, frame 7 | `e_28.png` |
| 16 | 1 | grupo 24, frame 2 | `e_23.png` |
| 16 | otros | no construye `Y` | sin fallback asignado por esta rama |
| 17 | cualquiera | grupo 25, frame 2 | `e_16.png` |
| 18 | cualquiera | grupo 24, frame 0 | `e_9.png` |
| 19 | cualquiera | grupo 25, frame 0 | `e_14.png` |
| 20 | cualquiera | grupo 26, frame 0 | `e_21.png` |
| 21 | cualquiera | grupo 24, frame 1 | `e_10.png` |
| 22 | cualquiera | grupo 25, frame 1 | `e_15.png` |
| 23 | cualquiera | grupo 26, frame 1 | `e_22.png` |
| 24 | cualquiera | grupo 24, frames 2, 3, 4 | `e_11.png`, `e_12.png`, `e_13.png` |
| 25 | cualquiera | grupo 25, frames 3, 4, 5, 6 | `e_17.png`, `e_18.png`, `e_19.png`, `e_20.png` |
| 26 | 0 | grupo 26, frames 4, 3 | `e_26.png`, `e_24.png` |
| 26 | 1 | grupo 26, frames 5, 3 | `e_26.png`, `e_24.png` |
| 26 | 2 | grupo 26, frames 6, 3 | `e_27.png`, `e_24.png` |

Esta tabla corrige cualquier asignación provisional distinta que se haya hecho durante la lectura inicial. En particular, el modo 16 usa grupo 24 (frame dependiente de `g`) y el modo 20 usa grupo 26.

Ruta de resolución: `LM/a.q(nombre)` consulta `m/l.b(nombre, caché)`; esta busca una clave local `{clientType}ImgByName_Erree{nombre}` mediante `LM/a.C`. Si hay bytes guardados, el primer byte se usa como metadato/ancho de frame y el bitmap se decodifica; si no, se intenta el recurso empaquetado `/x{clientType}/{nombre}` mediante el AssetManager. El número de frames se obtiene dividiendo el ancho del bitmap por ese byte. Si `LM/a.q` no obtiene una imagen, `Z/h.c()` construye el fallback `Lg0/a(int)`, que carga `/e/e_{n}.png`. No se ha demostrado que el catálogo `ImageSource` ni el paquete numérico -110 sean la fuente de esos nombres `Skills_`.

### 170.3. Comportamiento de actualización y dibujo por modo

- **16:** usa el primer sprite de `Y`; el modo de mezcla cambia según `g` (0 usa `0x21`, otros usan 3). Su actualización mueve los elementos `Z/F` hijos mediante sus velocidades y los retira cuando llegan a su límite; la instancia principal termina al alcanzar su límite interno `i`. No se asigna un nombre de habilidad.
- **17:** al inicializar, ajusta la posición según el ancho/alto del sprite y el parámetro `p`; su vida se controla por `E` en milisegundos si `E>0`, o por el total de frames multiplicado por `k` si no. Se usa también como efecto hijo de otras secuencias.
- **18:** sigue la posición del actor `I`; establece un patrón de frames `c[]`. Con `g=0`, el patrón repite 0,1,2 en bloques de tres; con otra variante cubierta por la rama, repite 3,4,5,6. La rutina `e()` dibuja el frame indicado por `c[s % c.length]`.
- **19–20:** siguen al actor y dibujan el frame por el contador `s/k`; admiten duración `E` o terminación por agotamiento de frames.
- **21–23:** se anclan al actor y actualizan continuamente su posición. Los offsets confirmados son: modo 21: `x = actor.p - facing*3`, `y = actor.q`; modo 22: `x = actor.p + facing*20`, `y = actor.q - 4`; modo 23: `x = actor.p`, `y = actor.q - 50`. Al inicializar reproducen, respectivamente, los sonidos ID 31, 38 y 37 a volumen 0,5. La vida se limita por `E` o por cantidad de frames.
- **24:** usa una composición con sprites y una secuencia de subframes. La inicialización registra dimensiones del primer sprite y distancia horizontal al objetivo `K`, crea un patrón inicial de seis pasos y reproduce sonido ID 32 a volumen 0,5. `x()` avanza la composición en pasos de 20 unidades hasta el límite calculado, sigue la posición del actor y cambia a una segunda secuencia de frames antes de terminar. El renderer `g()` compone las partes; se documenta como efecto compuesto enlazado a objetivo, no se le asigna el nombre “rayo” u otra habilidad.
- **25:** `n()` crea hasta 15 registros `Z/F` dirigidos a las coordenadas de `K`. Distribuye sus inicios por retrasos `j = E/15`; calcula velocidades horizontal y vertical para cada registro. `w()` activa cada elemento cuando llega su retraso, crea un efecto hijo modo 17 cerca del actor, mueve cada registro hacia su destino y lo marca completado al llegar. El último elemento usa una pareja de sprites distinta y sonidos ID 34/33 (hex 0x22/0x21). Se puede describir estructuralmente como una secuencia escalonada de quince proyectiles, sin inferir el nombre de la habilidad.
- **26:** `p()` inicializa una secuencia multifase con arrays de frames/estados y distribuye `P` objetivos a intervalos angulares `O = 360/P` (P es la longitud de `J`, o 1 si no hay lista). Calcula arrays de posiciones `S/T` alrededor del centro y genera efectos hijos modo 16; reproduce sonido ID 35 a volumen 0,5. `y()` avanza las fases, ajusta los ángulos/posiciones y al completar aplica las coordenadas calculadas a los objetos o entidades listados en `J`. Para referencias de tipo 0 localiza un `b0/u` por ID y escribe flags/posiciones `K,j0,L,M`; para el otro tipo localiza un `b0/e` y escribe `C4,U1,E4,F4`. El significado de esos flags sigue sin resolverse. Esta operación confirma redistribución/actualización de objetivos, no una categoría de habilidad concreta.

### 170.4. Activación desde red y correspondencia con modos 18–26

El dispatcher de paquetes de `a0/a.n(Y/a)` asigna outer **-45 (0xD3)** a la familia de acciones. Para el subtipo 0x15, la estructura leída es:
1. subtipo signed byte (= 21), ID de entidad actor signed int32 y código signed short;
2. dos signed shorts inicializan las coordenadas `b/c` del objetivo `Z/F`;
3. dos signed shorts adicionales, un signed byte y un signed-byte count;
4. por cada entrada: signed byte `a`; si `a==0`, un signed byte ID de objeto en `l`; en otro caso, un signed int32 ID de entidad en `l`;
5. un signed byte final, con fallback -1 si no puede leerse.

El actor se resuelve contra la entidad local o el registro de entidades y recibe `b0/e.i(1, código, objetivo, shortA, shortB, byteA, listaObjetivos, byteFinal)`. La rutina solo crea los efectos descritos cuando su parámetro de activación es 1. La asociación observada es:

| Código signed short recibido | Primer efecto | Segundo efecto |
|---:|---|---|
| 0x18 | modo 18, variante 1 | modo 24, variante 0, con objetivo puntual |
| 0x19 | modo 19, variante 1 | modo 25, variante 0, con objetivo puntual |
| 0x1A | modo 20, variante 0 | modo 26, con la lista `J` de objetivos |

El subtipo 0x14 de outer -45 es diferente: lee un paquete corto de parámetros de acción y llama a `b0/e.h(...)` en el actor para actualizar estado/animación; no debe fusionarse con el parser de objetivos del subtipo 0x15.

No se ha probado una correspondencia uno-a-uno entre cada byte de las peticiones outbound outer -45 y estos subtipos/eventos inbound. Tampoco se conocen los nombres server-side de los códigos 0x18/0x19/0x1A, ni sus fórmulas de daño. Los eventos visuales y de posición deben mantenerse separados de los paquetes que sincronizan HP/KI.

### 170.5. Conclusiones y límites

1. Los modos 16–26 ya no deben tratarse como una caja negra común: cada uno tiene una ruta de recursos, actualización y dibujo diferenciada.
2. Los códigos 0x18–0x1A del evento inbound -45 se traducen de forma demostrable a parejas de efectos locales 18/24, 19/25 y 20/26.
3. Los subtipos de objetivos pueden referenciar tanto objetos `b0/u` como entidades `b0/e`; el modo 26 escribe coordenadas/flags sobre ambos tipos.
4. Una secuencia visual o de movimiento no demuestra daño, consumo de KI ni semántica de combate autoritativa. Esos datos deben seguirse en las rutas separadas de HP/KI y de impacto.

Fuentes inspeccionadas: `smali/Z/h.smali` (`a,c,m,n,o,p,q,t,v,w,x,y)); `smali/Z/f.smali` (`d,e,f`); `smali/b0/l.smali` (`l,m,k`); `smali/b0/e.smali` (`h,i`); `smali/a0/a.smali` (handler outer -45/subtipo 0x14–0x15); `smali/LM/a.smali` (`q`); `smali/m/l.smali` (`b`); `smali/h0/c.smali` (`d`). Evidencia REA #38 solamente para esta sección.


## 171. Sincronización ImageSource (outer -111) y transferencia binaria numérica (outer -110) (REA #38)

**Alcance de evidencia:** Smali REA #38. Los dos protocolos se procesan en la fase de predespacho `LM/a.V(LY/a;)`, invocada desde el lector central `a0/a.n(LY/a;)` antes del dispatcher general del mismo mensaje. El lector de conexión de `G/i` entrega los paquetes a `a0/a.n`. Esto vincula las ramas -111/-110 con el flujo normal de recepción del cliente.

### 171.1. Outer -111 (0x91): catálogo ImageSource

**Entrada recibida:** `LM/a.V` reconoce outer -111 y lee:
1. signed short `count`;
2. por cada entrada: modified UTF `name` + signed byte `type`.

Crea `b0/o(name,type)` y reemplaza el vector estático `b0/o.c` con la lista recibida. Después ejecuta `b0/o.a()` y `b0/o.b()`.

**Carga del índice previo:** `b0/o.a()` lee mediante `LM/a.C("ImageSource")` el archivo privado versionado `ImageSource2.5.0`, si existe. Ese archivo tiene formato:
- signed short count;
- count veces: modified UTF name + signed byte type.

Las entradas recuperadas se guardan en `b0/o.d`. En el mismo método el cliente llama a `La0/b.S(listaVacia)`, que construye otro outer -111 con signed short count = 0. Por tanto, la respuesta local observada a la recepción de una lista es un mensaje outer -111 vacío; el código inspeccionado no demuestra que el cliente devuelva el catálogo persistido.

**Persistencia del catálogo recibido:** `b0/o.b()` serializa `b0/o.c` como signed short count + pares modified UTF name/signed byte type y lo escribe con `LM/a.Y("ImageSource", bytes)`, quedando bajo la clave local versionada `ImageSource2.5.0`.

**Asimetría de serialización:** el emisor `La0/b.S(Vector)` escribe signed short count y, por cada elemento, solo el modified UTF `name`; no escribe el byte `type`. La rama receptora, en cambio, sí espera un byte `type` por entrada. No se debe modelar ambos sentidos como estructuras simétricas.

**Límite semántico:** en el código inspeccionado `b0/o.d` y el tipo de `b0/o` no aparecen conectados al lookup `LM/a.q → m/l.b` que resuelve `Skills_{grupo}_{e}_{frame}`. No se ha demostrado que ImageSource sea la descarga de las imágenes de habilidades. Esta ruta confirma sincronización/persistencia de nombres y tipos, no el transporte de bytes de cada imagen.

### 171.2. Outer -110 (0x92): recurso binario identificado por int32

La rama de outer -110 lee primero un signed byte de modo:

- **Modo 1:** lee un int32 `resourceId`, lo convierte a cadena decimal y llama a `LM/a.C(String.valueOf(resourceId))`. Si el recurso existe en el almacenamiento local, llama a `La0/b.v0(resourceId, bytes)`; si falta, llama a `La0/b.v0(-1, null)`.
- **Modo 0:** lee int32 `resourceId`, signed short `length` y `length` bytes. Persiste los bytes mediante `LM/a.Y(String.valueOf(resourceId), bytes)`.

El emisor `La0/b.v0(int, byte[])` construye outer -110 con:
1. signed byte 1;
2. int32 ID;
3. si `bytes != null`: signed short longitud y bytes crudos.

En consecuencia, la respuesta local a un modo 1 contiene [1, resourceId, length, bytes] cuando hay caché, o [1, -1] cuando no existe. El modo 0 es la ruta observada para almacenar un blob recibido.

Las funciones `LM/a.C` y `LM/a.Y` operan sobre almacenamiento privado con sufijo de versión `2.5.0`. La semántica del ID numérico, el formato interno de esos blobs y qué subsistema los solicita siguen sin estar identificados.

### 171.3. No confundir los tres mecanismos de recursos

Quedan diferenciados tres caminos que podrían parecer equivalentes, pero no tienen un puente demostrado:
1. **Sprites de habilidades:** nombres `Skills_{grupo}_{e}_{frame}`, lookup por `LM/a.q`, caché `{clientType}ImgByName_Erree{nombre}` o AssetManager `/x{clientType}/{nombre}`, con fallback local `/e/e_n.png`.
2. **Catálogo ImageSource:** lista de nombres UTF + byte de tipo, guardada como `ImageSource2.5.0`; el emisor -111 transmite solo nombres.
3. **Blobs numéricos:** clave int32 convertida a texto, formato outer -110 y almacenamiento local bajo esa clave.

No se debe asumir que el paquete -111 entrega imágenes, que el -110 alimenta automáticamente `Skills_`, o que el byte `type` de ImageSource especifica el formato de un blob numérico sin localizar una llamada que conecte esas rutas.

### 171.4. Pendientes concretos

- Encontrar el disparador server-side que inicia la lista ImageSource y el motivo del mensaje vacío enviado por el cliente.
- Identificar quién consume `b0/o.d` y el significado del byte `type` fuera de la propia persistencia.
- Identificar emisores/consumidores funcionales de los IDs numéricos -110.
- Localizar el flujo que puede escribir claves `{clientType}ImgByName_Erree{nombre}` o demostrar que solo se abastece desde archivos empacados.
- Comprobar si otros clientes/versiones del APK usan una variante de estos formatos.

Fuentes: `smali/G/i.smali` (reader → `a0/a.n`); `smali/a0/a.smali` (`n` predespacho); `smali/LM/a.smali` (`V,C,Y`); `smali/b0/o.smali` (`a,b`); `smali/a0/b.smali` (`S,v0`); `smali/m/l.smali` (`b`); `smali/h0/c.smali` (`d`). Evidencia REA #38 solamente para esta sección.


## 172. Tres vías independientes de transferencia de recursos gráficos: nombre, effectdata e ID numérico (REA #38)

**Alcance:** Smali decodificado de REA #38. Esta sección diferencia tres mecanismos de recursos que coexisten en el cliente. No se ha demostrado que compartan el mismo catálogo o almacenamiento.

### 172.1. Outer 0x42: solicitud y respuesta de imagen por nombre

**Solicitud saliente**
- `m/l.b(name, cache)` busca primero el nombre en el diccionario en memoria `m/l.a`.
- Si no existe, consulta el almacenamiento privado mediante `LM/a.C` con la clave `{clientType}ImgByName_Erree{name}`.
- Si tampoco existe una imagen decodificable, crea outer `0x42` (66 decimal), escribe únicamente `writeUTF(name)` y lo envía por la conexión primaria `g0/b.j(...)`.
- La entrada `h0/e` conserva un contador de reintento. Al agotarse, vuelve a emitir la solicitud y restablece el contador a 200 llamadas/actualizaciones de consulta. No envía un segundo byte de tipo en la solicitud.

**Respuesta entrante**
- El dispatcher de `a0/a.n` tiene una rama para outer `0x42`, que ejecuta `a0/a.t(...)`.
- El parser lee: modified UTF `name`, signed byte `type`, y un bloque binario mediante `LM/a.O(...)`.
- Intenta decodificar el bloque con `Ld0/a.a(bytes)`. Si la decodificación falla, conserva bitmap null; luego llama `m/l.a(name, bitmap, type)`.
- `m/l.a` inserta/reemplaza una entrada `h0/e` en el Hashtable en memoria `m/l.a`; almacena el bitmap, el byte `type` y marcas temporales. Esta ruta no llama a `LM/a.Y`: el handler de respuesta por sí solo no persiste el bloque recibido en disco.
- El byte `type` se almacena en `h0/e.d`; su semántica exacta no se asigna aquí.

**Particularidad de reintento:** si la respuesta llega sin bitmap decodificable, la entrada puede permanecer sin imagen y volver a solicitarse después del periodo de enfriamiento. No asumir que la recepción de un paquete 0x42 garantiza que el bitmap quedó válido.

### 172.2. Outer -66 (0xBE): definición effectdata por ID short más imagen

**Consumidor que origina la solicitud**
- `m/e.<init>(...)` crea/consulta una definición `m/f` identificada por un ID entero.
- Busca en el vector `m/e.z` una instancia `m/f` cuyo campo `f` coincide con el ID.
- Si no existe, intenta abrir `/x{clientType}/effectdata/{id}/data` mediante `LM/a.Q`.
- Si el archivo está disponible, lo parsea con `m/f.c(path)` o, para IDs/rutas entre 101 y 199, con `m/f.d(path)`. También intenta cargar la imagen local `/x{clientType}/effectdata/{id}/img.png`.
- Si falta el archivo `data`, llama `a0/b.H((short)id)`. El emisor construye outer `-66` (0xBE) y escribe exclusivamente un signed short con el ID.

**Respuesta entrante**
El handler de outer -66:
1. lee signed short `id`;
2. lee bloque de datos `dataBlock` mediante `LM/a.O`;
3. obtiene signed byte `mode`;
4. busca el objeto existente con `m/e.b(id)`;
5. si `mode==0`, parsea `dataBlock` mediante `m/f.b(DataInputStream)`; en caso contrario usa `m/f.e(mode, dataBlock)`;
6. lee un segundo bloque mediante `LM/a.O`, lo decodifica como bitmap con `Ld0/a.a` y lo guarda en `m/f.a`;
7. llama a `LM/a.i()` para actualizar la referencia de tiempo del subsistema.

El parser `m/f.b` demuestra que el primer bloque es una estructura variable, no un archivo PNG simple: empieza con un signed-byte count de registros `m/k`, continúa con un signed-short count de subestructuras `H/b` que contienen arrays de shorts/bytes y sigue con arrays adicionales. `m/f.e` ofrece una variante: cuando `mode==1`, algunos campos de cada `m/k` se leen como unsigned bytes; en los demás modos observados se leen como signed shorts. Los nombres semánticos de los campos siguen pendientes.

**Alias local importante:** el constructor de `m/e` guarda primero el ID original en `m/f.f`; para IDs originales 42–46 (0x2A–0x2E), el path local de recurso se remapea a `effectdata/106/...`. Por tanto, la clave del objeto solicitado y la ruta de disco no siempre usan el mismo número. Al estar remapeado a 106, usa además la variante de parser para IDs 101–199. Mantener este alias explícito.

**Límite:** el handler presupone que el objeto `m/f` correspondiente ya existe en `m/e.z`; si falta, la ruta puede fallar y caer en la captura de excepción general. No se inventa una respuesta sustitutiva.

### 172.3. Outer -110 (0x92): blob numérico, sin vínculo probado con los anteriores

La ruta documentada en sección 171 permanece separada:
- modo 1: consulta almacenamiento local por ID int32 convertido a cadena y devuelve bloque disponible o el sentinel -1;
- modo 0: recibe ID, longitud short y bytes, y los persiste.

No se encontró llamada en estas rutas que convierta el catálogo `ImageSource` (-111), los nombres `Skills_...`/imágenes por nombre (0x42) y los blobs -110 en un único gestor de recursos. Deben seguir siendo parsers y caches distintos hasta que aparezca un puente explícito.

### 172.4. Fragilidad compartida del lector binario LM/a.O

`LM/a.O` lee un signed int32 de longitud. Si es mayor que 1, reserva un array de ese tamaño y ejecuta una sola llamada `DataInputStream.read(array)`; ignora el número de bytes devueltos y no llama a `readFully`. Si la longitud es 1 o menor, o si ocurre una excepción, devuelve null. Se utiliza al menos en las respuestas 0x42 y -66, y en el parser -66 para ambos bloques.

Esto es una propiedad/fragilidad del cliente original, no una regla que deba copiarse en un servidor nuevo. Un servidor compatible puede emitir el mismo formato de bytes y usar lecturas completas y límites de tamaño seguros en su propia implementación.

Fuentes inspeccionadas: `smali/m/l.smali` (`a,b`); `smali/a0/a.smali` (`t`, dispatch 0x42 y -66); `smali/a0/b.smali` (`H(S)`); `smali/m/e.smali` (constructores y `b(I)`); `smali/m/f.smali` (`b(DataInputStream)`, `c(path)`, `d(path)`, `e(mode,bytes)`); `smali/M/a.smali` (`O(LY/a)`). Evidencia REA #38.


## 173. Outer -95 (0xA1): mapa completo de subcomandos de efecto, impacto, progreso y limpieza (REA #38)

**Alcance:** contraste directo del handler `:pswitch_2b` de `a0/a.n(Y/a)` en REA #38 con la descripción previa de sección 74 (REA #37). Outer -95 sí aparece en REA #38 y conserva el núcleo de la ruta de impacto. El handler lee primero un signed byte de subcomando. Las ramas reconocidas aquí son 0, 1, 2, 3, 5, 6 y 7; no hay una rama 4 en este handler.

### 173.1. Subcomando 0: crear objeto b0/u asociado a una entidad

Payload: int32 entity ID, signed short y int64.

- Si el ID corresponde al jugador local, construye un `b0/u` asociado a su campo `F0`; calcula la posición horizontal inicial con un offset de ±40 según la dirección de la entidad, conserva la posición vertical, crea además un `m/e` con selector 0x12 en la posición del objeto y registra el objeto en `b0/l.G1`. Marca `J=true` y establece `G0=30` en la entidad.
- Si el ID corresponde a una entidad remota existente, crea un `b0/u` asociado a ella con su posición inicial, lo asigna a `F0`, marca `J=true` y agrega el objeto a `G1`.
- Si no se resuelve una entidad remota y no existe ya el objeto asociado en la búsqueda correspondiente, la rama puede crear un objeto genérico en posición inicial centinela (-100,-100) y registrarlo en `G1`.

No se identifica el nombre del sistema que representa este objeto. La evidencia demuestra creación/registro y asociación con el campo `F0`.

### 173.2. Subcomando 1: enlazar objeto de G1 con la entidad

Payload: int32 entity ID + signed byte índice de objeto en `b0/l.G1`.

Resuelve entidad local/remota, obtiene el objeto indexado y ejecuta `entity.F0.h(object)`. En la rama de entidad remota requiere que la entidad y el objeto existan. Es una operación de enlace entre objetos `b0/u`, no un cambio directo de HP/KI.

### 173.3. Subcomando 2: impacto enlazado a origen y destino

Payload:
1. int32 source entity ID;
2. int32 target entity ID;
3. int64 `amountA`;
4. int64 `amountB`.

El parser consume ambos longs, pero la rama de impacto usa `amountA` y no utiliza `amountB` en el cálculo inspeccionado. Resuelve entidades locales/remotas y toma el objeto `F0` del origen:
- si el efecto ya está en estado activo/listo (`b0/u.Y=true`), aplica inmediatamente `target.z(amountA,0,false,true)`;
- si no está listo, guarda `amountA` en `F0.E` y enlaza el objetivo mediante `F0.z(target)`. Cuando el ciclo de animación del objeto llega a su estado terminal, `b0/u.F()` ejecuta `target.z(E,F,false,true)`.

En `b0/e.z(JJZZ)`, el primer long se resta de `entity.L` y el segundo de `entity.K`; ambos campos se limitan a cero si quedan negativos. Para este subcomando, el segundo argumento que efectivamente llega a `z` es cero. Por eso la operación observable del cliente es un decremento de `L` asociado al impacto del origen sobre el destino. Las reglas autoritativas de servidor, defensa, crítico, multiplicadores y redondeo no se deducen de esta rutina.

**Confirmación REA #38:** el mismo outer -95/subcomando 2 y el mismo patrón de aplicar inmediatamente o diferir el valor a través de `F0.E` están presentes en el artefacto #38. La lectura del segundo long permanece separada del cálculo utilizado.

### 173.4. Subcomando 3: progreso y feedback numérico de objeto enlazado

Payload: int32 entity ID, int32 índice de objeto G1, int64 progreso/valor `h`, int64 valor auxiliar.

- Resuelve la entidad y el objeto de `G1`; enlaza el objeto al `F0` de la entidad mediante `F0.h(object)` cuando esa referencia está disponible.
- Escribe el primer long en `object.h` y llama `object.E()`, que calcula el porcentaje `(h*100)/i` documentado en sección 75/87.
- Si el valor auxiliar es cero, restablece la posición `j/k` del objeto a los valores guardados `r/s` y emite el texto localizado `Z/Y.v2`.
- Si no es cero, muestra una cadena con prefijo `-` y ese valor en la posición del objeto.

Es una actualización de progreso/feedback y posición, no la rama de impacto HP del subcomando 2.

### 173.5. Subcomando 5: aplicar definición Z/M y enlazar objeto de escena

Payload: int32 entity ID, signed byte índice de definición, int32 índice de objeto G1, int64 valor auxiliar A, int64 valor de progreso B.

- Resuelve entidad y objeto. Consulta flags del mapa en la posición de la entidad; si el bit 0x02 está activo, toma la definición de `b0/l.u1[index]` y llama `entity.G0(definition,0)`; de otro modo usa modo 1.
- Establece `entity.E0=object` y determina el signo/dirección `entity.x` comparando la posición horizontal de la entidad y la del objeto.
- Guarda B en `object.h` y llama `object.E()`.
- A controla la presentación auxiliar: con cero restaura `j/k) desde `r/s` y muestra `Z/Y.v2`; con valor distinto de cero muestra una cadena con prefijo `-` en el objeto.

Esta rama integra definición, estado relacional y progreso de `b0/u`. No se asigna semántica a Z/M ni se le llama montura, transformación, equipo u otra mecánica concreta.

### 173.6. Subcomandos 6 y 7: transición y limpieza

- **6:** payload int32 entity ID. Resuelve la entidad y llama `entity.F0.C()`. `b0/u.C()` marca el objeto en una fase de terminación/transición (`l0=true`), reinicia `h=0`, ajusta `n=1`, `o=-3`, `p=-l` y `q=0`. No elimina directamente el objeto de `G1`.
- **7:** payload int32 entity ID. Si es el jugador local, limpia `F0); en cualquier caso elimina de `G1` los objetos cuyo campo `w` coincide con ese ID y, si la entidad remota existe, limpia también su `F0`. Es la ruta de retirada explícita de los objetos asociados a ese ID.

### 173.7. Ausencia de subcomando 4 y límites

- El handler prueba ramas para 0, 1, 2, 3, 5, 6 y 7. El valor 4 no tiene una rama dedicada en este método.
- El campo `w` de `b0/u` se usa para la limpieza por ID; no se le asigna un significado más específico.
- La familia mezcla creación/enlace de efectos, impacto, progreso, aplicación de definición y limpieza. No se puede modelar como un único paquete de ataque.
- La coincidencia estructural con REA #37 en subcomando 2 fortalece el análisis, pero la descripción ampliada de subcomandos 3/5/6/7 de esta sección se basa en la lectura detallada de REA #38.

Fuentes: `smali/a0/a.smali` (handler outer -95 `:pswitch_2b`); `smali/b0/e.smali` (`z(JJZZ)`, `G0`); `smali/b0/u.smali` (`h`, `E`, `F`, `z`, `C`); `smali/b0/l.smali` (colecciones `G1`, resolución D/I); `smali/b0/J.smali` (flags de celda); `smali/m/e.smali` (instancia de efecto 0x12). Evidencia REA #38.


## 174. Diferenciar outer -9, -10 y -11: progreso, sincronización HP y decrementos HP/KI (REA #38)

**Alcance:** contraste de los handlers `:pswitch_57`, `:pswitch_58` y `:pswitch_59` de `a0/a.n(Y/a)` en REA #38. La tabla packed-switch correspondiente cubre outer -9, -10 y -11, respectivamente; no son subcomandos de outer -95.

### 174.1. Outer -9 (0xF7): progreso de objeto y feedback

- Lee unsigned byte como índice en `b0/l.G1`.
- Lee int64 y lo asigna a `b0/u.h`; llama `b0/u.E()`, que calcula porcentaje truncado `(h*100)/i` y elige recursos de UI según umbrales 30 y 60.
- Lee un segundo int64 de control. Si vale exactamente 1, cierra el mensaje y retorna sin leer los dos campos siguientes. Si es mayor que 1, llama `b0/u.B()`.
- Solo después lee boolean y signed byte. El boolean gobierna la ruta de texto/feedback; el byte -1 suprime la creación del registro visual adicional, y otros valores se pasan al constructor `m/e`.

Este paquete actualiza progreso/estado de un objeto `b0/u`; no escribe directamente los campos de recurso `L/K` de una entidad. Mantener el retorno temprano y el tail condicional.

### 174.2. Outer -10 (0xF6): valor HP derivado y aplicación inmediata o diferida

Payload: unsigned byte índice G1, int32 entity ID, int64 valor objetivo. El handler:
1. resuelve el objeto `b0/u` y la entidad;
2. calcula `delta = entity.L - receivedValue` y guarda `delta` en `object.E`;
3. intenta leer un int64 adicional; si existe, lo asigna directamente a `entity.K`;
4. si `object.Y=true`, aplica `entity.z(delta,0,false,true)`; si no, enlaza la entidad al objeto mediante `object.z(entity)`, que terminará aplicando E al finalizar la animación.

Como `b0/e.z` calcula `L = max(0, L - delta)`, con el L inicial sin cambios entre cálculo y aplicación el resultado equivale a `receivedValue`. Si la aplicación se difiere y L cambia antes de que finalice la animación, el resultado puede diferir de ese valor objetivo; por eso se describe como una sincronización basada en delta derivado, no como una asignación incondicional directa. El long opcional actualiza K directamente y no se resta en esta rama.

### 174.3. Outer -11 (0xF5): decremento de recursos del jugador local

- Lee unsigned byte índice de `b0/l.G1`; si no resuelve un objeto, la rama no continúa.
- Limpia dos flags transitorios del jugador local.
- Lee un int64 obligatorio y trata de leer un segundo int64 opcional; si falta, el valor auxiliar conserva el cero inicial.
- Si `object.Y=true`, aplica inmediatamente al singleton local `b0/e.a0()` la llamada `z(first, second, false, true)`.
- Si no está listo, guarda ambos longs en `object.E/F` y enlaza el objeto al jugador local con `object.z(localPlayer)`; el ciclo `b0/u.F()` aplica ambos al terminar la animación.

Dado que `z(JJZZ)` resta el primer long de `L` y el segundo de `K`, esta rama es un decremento de ambos recursos del jugador local, con posible aplazamiento hasta el cierre de la animación. No es la misma semántica que -10.

### 174.4. Tabla de lectura segura

| Outer | Registro principal | Datos de recursos | Momento de aplicación | Interpretación demostrable del cliente |
|---:|---|---|---|---|
| -9 | índice unsigned de G1 | long a `h`, long de control, boolean y byte condicionales | actualización de progreso | porcentaje/estado/feedback de `b0/u` |
| -10 | índice G1 + entity ID | long convertido a delta desde `entity.L`; long opcional se asigna a `entity.K` | inmediata o al completar efecto | sincronización de `L` hacia el valor recibido, con deriva potencial si se aplaza; `K` opcional directo |
| -11 | índice G1 | dos longs, segundo opcional | inmediata o al completar efecto | decremento de `L/K` del jugador local |

No derivar todavía fórmulas de daño, mitigación, críticos o coste de habilidad a partir de estas ramas. Son rutas de entrega/sincronización de valores al cliente. Separar el cálculo autoritativo del servidor de la presentación/temporización local.

Fuentes: `smali/a0/a.smali` (dispatch -9/-10/-11); `smali/b0/u.smali` (`E`, `B`, `z`, `F`); `smali/b0/e.smali` (`z(JJZZ)`). Evidencia REA #38.


## 175. Catálogo de habilidades, precarga de sprites y arreglos de diez ranuras (REA #38 optimizado)

**Alcance y cautela:** los métodos descritos se leyeron en REA #38, cuyo APK analizado es una compilación optimizada. La estructura de estos parsers no muestra una alteración protocolaria obvia en las ramas documentadas, pero se debe contrastar el APK original antes de convertirlo en especificación definitiva.

### 175.1. Outer -30, subcomando 1: actualización de definición/recursos de habilidad

El dispatcher outer -30 llama a `a0/a.k(LY/a;)`. Este parser lee un signed byte de subcomando. El valor 1 delega en `a0/a.x(LY/a;)`, que consume:

1. signed short `skillKey`;
2. signed byte `mode` (si esa lectura falla, el código conserva -1).

Ramas:
- **mode 0:** lee otro signed short y, en `b0/e.m0`, busca `Z/K` cuyo campo `b` coincide con `skillKey`; almacena el short adicional en `Z/K.m`. No se ha identificado la semántica de `m`.
- **mode 1:** lee signed byte `resourceGroup`; busca el objeto `Z/K` cuyo `b` coincide con `skillKey`. Para frames 0..19 crea los nombres `Skills_{Z/K.a.a}_{resourceGroup}_{frame}` y consulta cada uno mediante `m/l.b(name, m/l.a)`. Si falta en caché/almacenamiento local, `m/l.b` emite la solicitud 0x42 documentada en sección 172. Después actualiza/reemplaza las referencias de ese tipo de habilidad en las colecciones `b0/e.m0`, `b0/e.n0`, los dos arreglos de ranuras `V2/W2` y la selección `p0`, cuando corresponda.
- **otro mode, incluido el sentinel -1:** resuelve `skillKey` mediante `Z/O.a(short)` y reemplaza la entrada de tipo equivalente en las listas `m0/n0`, ranuras `V2/W2` y habilidad seleccionada `p0`. Si hay selección, actualiza el texto de UI con las cadenas localizadas y los campos de descripción de `Z/N`/`Z/K`.

Esto demuestra una ruta de actualización de habilidad que puede precargar hasta veinte nombres de imagen por grupo. Los veinte índices son nombres/frames solicitados; no se prueba que todos existan en servidor o que el servidor responda a todos.

### 175.2. Outer -30, subcomando 2: tres identificadores de listas de habilidad

Esta rama lee:
1. modified UTF `name`;
2. signed int32 `length`;
3. reserva `byte[length]` y ejecuta una sola llamada `DataInputStream.read(bytes)` (no comprueba que se hayan leído todos los bytes).

El nombre determina el consumidor:
- `KSkill` → `b0/l.a0(bytes)`, configura `V2`;
- `OSkill` → `b0/l.b0(bytes)`, configura `W2`;
- `CSkill` → `b0/l.Z(bytes)`, elige `b0/e.p0`.

Los bytes de KSkill/OSkill se interpretan como códigos de tipo `Z/N.a`, que se resuelven contra el catálogo local `b0/e.n0`. Si el bloque es null, las funciones copian por defecto hasta diez entradas iniciales de `n0` y serializan la lista resultante. Para CSkill, si el bloque está vacío/null, selecciona la primera habilidad disponible; si trae al menos un byte, busca el tipo correspondiente en `n0`.

El nombre UTF `KSkill`, `OSkill` o `CSkill` es un selector de rama de este bloque de estado, no un opcode de red independiente.

### 175.3. Outer -113 (0x8F): serializar arreglos de diez ranuras

El método `a0/b.h(byte[])` construye outer **-113 (0x8F)** y escribe diez bytes, uno por índice de `b0/l.W2`. El emisor no añade count ni longitud: la longitud queda implícita en el arreglo de diez ranuras.

Cada byte:
- contiene `Z/K.a.a` (tipo `Z/N.a`) cuando la ranura tiene una habilidad;
- es -1 cuando la ranura está vacía.

Dos preparadores producen los bloques:
- `b0/l.D0()` serializa `V2` a diez bytes y llama a `a0/b.h`;
- `b0/l.E0()` serializa `W2` y llama a `a0/b.h`.

Los call sites de UI en `Z/c` insertan o mueven una referencia `Z/K` a una ranura de V2 o W2, eliminan referencias duplicadas de ese mismo objeto en el arreglo y disparan D0/E0. La estructura demuestra dos grupos independientes de diez ranuras editables. Los nombres KSkill/OSkill sugieren dos categorías, pero no se les asigna una traducción funcional sin evidencia de UI adicional.

La auditoría del dispatcher central de recepción `a0/a.n` no encontró un handler de entrada para outer -113 en sus tablas sparse/packed. Esta es evidencia negativa acotada a ese dispatcher; el cliente observado lo emite, pero no se afirma que no exista otra ruta indirecta.

### 175.4. Outer 0x22: comunicar la habilidad seleccionada

`b0/l.Z(bytes)` establece `b0/e.p0` con una entrada de `n0`; si encuentra una habilidad seleccionada, llama `a0/b.r0(typeId)`. Este serializer construye outer **0x22** y escribe un único signed short: el campo `Z/N.a` de la habilidad seleccionada.

Por tanto, la elección de habilidad activa usa un mensaje distinto del envío de los arreglos de ranuras 0x8F. No confundir `skillKey` (short que identifica una entrada `Z/K.b` en el parser -30/1), `Z/N.a` (tipo de habilidad enviado por 0x22/0x8F) y `resourceGroup` (byte intermedio de los nombres Skills).

### 175.5. Flujo conjunto confirmado

1. El cliente recibe outer -30/subcomando 1 con skillKey/mode.
2. Si mode=1, construye veinte nombres Skills para skillType + resourceGroup.
3. `m/l.b` consulta caché y, cuando falta la imagen, solicita cada nombre con outer 0x42.
4. El estado de las ranuras V2/W2 se sincroniza mediante outer -113 (10 bytes).
5. La habilidad actualmente seleccionada se comunica separadamente mediante outer 0x22 (un signed short).

Los pasos 4 y 5 son serializaciones salientes observadas; no se ha encontrado en el dispatcher central un parser que empareje esos mismos opcodes como respuestas entrantes. No inferir el estado server-side más allá de lo que estos mensajes codifican.

Fuentes: `smali/a0/a.smali` (`k`, `x`, dispatcher `n`); `smali/a0/b.smali` (`h([B)`, `r0(I)`); `smali/b0/l.smali` (`a0`, `b0`, `Z`, `D0`, `E0`); `smali/Z/c.smali` (reordenación UI de V2/W2); `smali/M/a.smali` (`q(String)`); `smali/m/l.smali` (`b(String,cache)`). Evidencia REA #38 optimizado.


## 176. Estructura interna de effectdata y consumidores del renderer (REA #38 optimizado)

**Alcance:** parser y consumidores de `m/f`/`m/e` observados en el APK optimizado REA #38. La estructura de lectura del recurso se describe como observación de esta compilación; se requiere comparación con el APK original antes de fijarla como especificación inmutable.

### 176.1. Definición cacheada y ciclo de instancia

- `m/e.z` es el vector de definiciones `m/f`, consultado por ID mediante `m/e.b(id)`.
- Una instancia `m/e` conserva el ID de definición `a`, referencia opcional a una entidad `f`, posición/offsets, índice de frame `h` y otros parámetros de modo/estado.
- El constructor obtiene o crea `m/f`; cuando el archivo local está disponible, carga `/x{clientType}/effectdata/{id}/data` y `img.png`. Si falta `data`, solicita la definición mediante outer -66.
- `m/e.e()` avanza el estado/índice del efecto; `m/e.d(renderer)` obtiene `m/f` y llama a `m/f.a(frame,x,y,mode,offset,renderer)`. La definición por sí sola no representa una instancia visible: varias instancias pueden usar el mismo objeto cacheado `m/f`.

### 176.2. Estructura de la definición binaria, variante base

En `m/f.b(DataInputStream)`, la lectura comienza así:

1. signed byte `spriteCount`;
2. por cada entrada de sprite, un `m/k` con:
   - signed byte `spriteId` (`a`);
   - cuatro unsigned bytes convertidos a short (`b,c,d,e`), usados por el dibujador como rectángulo de origen dentro de la imagen atlas;
3. signed short `frameCount`;
4. por cada frame:
   - signed byte `componentCount`;
   - por componente: signed short offsetX, signed short offsetY, signed byte spriteId;
5. signed short `extraCount`, seguido de `extraCount` signed shorts.

El renderer selecciona `c[frame]`, itera sus componentes, usa cada `spriteId` para localizar el rectángulo `m/k`, y dibuja el recorte del atlas en `baseX+offsetX, baseY+offsetY`. El modo de dibujado admite ramas -1, 0, 1 y 2 con colocación/reflejo/ajustes distintos; los nombres semánticos de esos modos no están demostrados.

Para definiciones con ID `m/f.f >= 201`, la variante base lee los shorts extra y también agrupa secuencias en la matriz `e[16]` usando el desplazamiento constante 500. Para IDs menores, conserva la lista lineal `d`. Los valores no se renombran como partes del cuerpo, capas, sonidos o habilidades.

### 176.3. Variantes de parser effectdata

- `m/f.c(path)` abre un recurso local y usa el parser base `b(DataInputStream)`.
- `m/f.d(path)` abre el formato local de IDs entre 101 y 199. Usa los mismos conceptos de tabla de sprites y frames, pero su rama tiene lectura separada; los rectángulos de sprite son cuatro unsigned bytes.
- `m/f.e(mode,bytes)` parsea la variante que llega desde el paquete -66: el primer signed byte es spriteCount. Cada sprite lee signed byte ID; si mode==1, b/c son unsigned bytes; en otro modo, b/c son signed shorts; d/e son unsigned bytes. Sigue signed short frameCount y las listas de componentes con offsets short/short e ID byte, y finalmente signed short extraCount + shorts.

No se debe asumir que los bytes de definición son PNG u otro formato de imagen: la imagen del atlas viaja en el segundo bloque de -66 y se decodifica separadamente. El primer bloque define cómo recortar/posicionar piezas del atlas.

### 176.4. Uso transversal en renderers

La auditoría de llamadas a `m/f.a(...)` encuentra consumidores en `m/c`, `m/e`, `b0/e`, `b0/u`, `b0/s`, `b0/x`, `b0/a`, `b0/c`, `b0/d` y `b0/r`. Esto descarta la hipótesis de que effectdata sea exclusivo de las habilidades del jugador: el mismo motor de definición/atlas se utiliza desde entidades y otros renderers de escena. No se asignan etiquetas funcionales concretas a cada clase solo a partir de su nombre ofuscado.

### 176.5. Límite de interpretación

La relación demostrada es: ID → definición `m/f` cacheada → tabla de atlas + frames/composición → instancia `m/e` → render en una o más ubicaciones. No se puede inferir por el ID si el recurso representa un ataque, impacto, aura, mascota, decoración, animación ambiental u otra categoría. Esa clasificación requiere seguir cada constructor/call site y su estado de entidad.

Fuentes: `smali/m/e.smali` (constructores, `b`, `d`, `e`); `smali/m/f.smali` (`b`, `c`, `d`, `e`, `a`); `smali/m/k.smali`; `smali/H/b.smali`; llamadas a `m/f.a` en las diez clases citadas. Evidencia REA #38 optimizado.


## 177. Auditoría de procedencia: REA #37/#38 examinaron APK optimizados, no el original (verificación de artefactos)

Esta auditoría corrige una posible ambigüedad de procedencia que afecta la interpretación de las secciones nuevas y de otros hallazgos marcados REA #37/#38.

Los manifiestos de hash dentro de los dos artefactos descargados indican el mismo binario original de entrada:
- `input/game-original.apk`: SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

Pero los APK que REA decodificó dentro de los ZIP son compilaciones optimizadas diferentes:
- REA #37 `Chú-Be-Rong-2.5.0-optimized.apk`: SHA-256 `ba8e035a9b95c9efd66c39f0f8f491ed124eb6a0b4eadc4b53587d2071a7206d`.
- REA #38 `Chú-Be-Rong-2.5.0-optimized.apk`: SHA-256 `02945b5e8041903f56e960bdc73ccc2a374d91780dedb4f726d0725cae4db71d`.

### 177.1. Cambio de optimización confirmado en m/f

En `m/f.smali` de REA #38 se detecta una adición explícita:
- campo nuevo `j:[Lm/k;`;
- en `m/f.a(...)`, creación perezosa de una tabla de 256 posiciones;
- cada `m/k` se indexa por `spriteId & 0xff`, reteniendo la primera entrada si hay duplicados;
- la ruta de dibujo consulta esa tabla por índice directo;
- los parsers `b`, `d` y `e` invalidan la tabla poniendo `j=null` después de reemplazar `b`.

El propio Smali contiene comentario de la caché directa. Por lo tanto, esta estructura es una optimización añadida a la compilación analizada, no una característica que se atribuya al cliente original. La lógica de recorte/posición observada puede describir la estructura de uso actual, pero el algoritmo de búsqueda interno y el campo `j` deben excluirse de una especificación del original.

### 177.2. Regla de evidencia desde ahora

- Las secciones apoyadas en #37/#38 describen comportamiento del **APK optimizado inspeccionado** hasta que se contrasten con el binario original.
- Cuando una modificación sea visible y separable (como la caché `m/f.j`), se identifica como parche de optimización y no como protocolo.
- El hash del APK original está identificado, pero el archivo original no vino dentro de los ZIP descargados; su comparación binaria/source-level sigue pendiente.
- Las diferencias entre los dos APK optimizados no se tratan como comportamiento de juego sin explicar su posible origen en parches.
- No se inicia otra optimización ni se usa esta caché como requisito de un servidor compatible.

Fuentes: `report/original-sha256.txt` y `report/optimized-sha256.txt` de REA #37/#38; `smali/m/f.smali` de `Chú-Be-Rong-2.5.0-optimized.apk` en REA #38. Evidencia de hashes #37/#38; detalle del parche #38.


## 178. Semántica del byte type de imágenes 0x42 y reutilización para banners (REA #38 optimizado)

**Alcance:** REA #38 optimizado; la relación de carga se observa en los métodos `m/l.b`, `M/a.q`, `g0/a` y el handler outer 0x18/subtipo 2 de `a0/a.y`. La comparación con el APK original continúa pendiente.

### 178.1. El byte type es el número de frames verticales

La entrada `h0/e` guarda la imagen decodificada y el byte `d` recibido en la respuesta 0x42. El wrapper `M/a.q(name)` hace:
1. consulta `m/l.b(name, m/l.a)`;
2. si el bitmap existe, calcula `frameCount = imageHeightScaled / type`;
3. construye `g0/a(bitmap, imageWidthScaled, frameCount)`.

`d0/a.c()` devuelve la altura del bitmap dividida por el factor global de escala `La0/b.h`; `d0/a.e()` devuelve el ancho dividido por el mismo factor. El constructor `g0/a(Ld0/a;II)` conserva el ancho, el número de frames y calcula la altura por frame como `scaledHeight / frameCount`.

El renderer `g0/a.a(frame,x,y,...)` limita el índice al máximo, calcula `sourceY = frameIndex * frameHeight` y dibuja la franja correspondiente del bitmap. Por tanto, el byte `type` de 0x42 actúa como **cantidad de franjas/frames apilados verticalmente**, no como un tipo arbitrario ni como el ancho de frame.

Consecuencia: un servidor compatible debe entregar la misma imagen y el byte de cantidad de frames en concordancia. Si el byte no coincide con el número de filas reales, el cliente calculará una altura por frame incorrecta y recortará regiones equivocadas. El cliente no valida explícitamente que el alto sea divisible exactamente por ese byte.

### 178.2. 0x42 es un cargador genérico de imágenes con consumidores distintos

Además de las claves `Skills_{skillType}_{resourceGroup}_{index}` de sección 175, `a0/a.y` crea claves `banner_{id}` y llama al mismo `m/l.b(name,m/l.a)`. Esta rama se encuentra en el handler de outer **0x18**, subtipo 2:
- lee int32 de entidad/propietario;
- lee signed byte de categoría;
- lee signed short `bannerId`;
- forma la cadena `banner_{bannerId}`;
- invoca el loader común por nombre;
- guarda metadatos de selección/propietario en `Lf0/a.q0`.

El mismo método outer 0x18 tiene otras subramas para ajustar selección, temporizador o lista de opciones; no se confunden con la petición de bytes 0x42. El cargador por nombre, por tanto, es compartido por imágenes de habilidades y de banners, y potencialmente por otros nombres.

### 178.3. Flujo efectivo de una imagen de habilidad

1. Outer -30/subcmd 1/mode 1 construye el nombre `Skills_{type}_{group}_{0..19}`.
2. `m/l.b` consulta la caché y el archivo privado `{clientType}ImgByName_Erree{name}`.
3. Si falta, solicita outer 0x42 con UTF name.
4. La respuesta 0x42 trae UTF name + signed byte `type` (cantidad de frames verticales) + longitud int32 + bytes.
5. El handler decodifica el bitmap y conserva `type` en `h0/e.d`.
6. `M/a.q(name)` transforma la entrada en un `g0/a` capaz de dibujar una franja vertical por índice de frame.
7. `Z/h.c()` incorpora ese `g0/a` en el array `Y` del efecto.

No se ha demostrado que cada uno de los veinte nombres sea un frame individual de animación temporal; cada nombre puede resolver a una imagen vertical que contiene varios frames internos. Mantener separadas la posición de nombre (0..19) y la secuencia de frames verticales indicada por `type`.

Fuentes: `smali/m/l.smali` (`b)); `smali/M/a.smali` (`q(String)`); `smali/d0/a.smali` (`c()`, `e()`); `smali/g0/a.smali` (constructor y renderer `a`); `smali/a0/a.smali` (`y(LY/a;)`, dispatcher outer 0x18); `smali/Z/h.smali` (`c()`). Evidencia REA #38 optimizado.


## 179. Ciclo de vida de m/e: definiciones, instancias globales, efectos ligados a entidad y capas de dibujo (REA #37/#38 optimizados)

**Alcance y procedencia:** la clase `m/e.smali` extraída del informe REA #37 y la clase decodificada en REA #38 tienen el mismo SHA-256 de texto Smali: `dc3149688165d727480ede54a96e527aeb63be4541e54251d91704a70fadcaf5`. Esto confirma que el código de esta clase coincide exactamente en ambos builds optimizados. No equivale a comparación con el APK original.

### 179.1. Cuatro estructuras distintas que no deben mezclarse

- **`m/e.z`:** caché de definiciones `m/f`, consultada linealmente por el ID original mediante `m/e.b(id)`. Contiene la tabla de sprites, frames y referencia al atlas.
- **`m/c.a`:** lista global de instancias activas `m/e`. `m/c.a(instance)` simplemente agrega una instancia. Esta lista es actualizada por el ciclo del mundo y dibujada en varias pasadas de la escena.
- **`b0/e.V3`:** lista por entidad de instancias `m/e` ligadas a un actor concreto. Su actualización se ejecuta desde `b0/e.N0()`, y su dibujo desde el renderer de entidad `b0/e.c0(renderer)`.
- **Campos individuales `b0/e.P1` y `b0/e.Q1`:** dos referencias de efecto separadas, también actualizadas desde `b0/e.O0()` y dibujadas individualmente en `b0/e.c0()`. No pertenecen a `V3` ni a la lista global `m/c.a`.

La existencia de una definición en `m/e.z` no significa que el efecto esté actualmente visible. Una o más instancias `m/e` pueden compartir esa definición; cada instancia mantiene su propia posición, frame, temporizador, modo y referencia opcional a entidad.

### 179.2. Caché de definiciones y política de seguimiento

En el constructor global `m/e(id,x,y,layer,repeat,delay)`:
- Si la definición `m/f` ya está en `z`, se reutiliza.
- Si falta, se intenta cargar `/x{clientType}/effectdata/{pathId}/data` y `img.png`. IDs originales 42–46 se remapean a ruta local 106; IDs originales 101–199 usan el parser local alternativo.
- Si falta `data`, se solicita mediante outer -66 con signed short `pathId`, y se inserta una definición vacía para que la respuesta pueda completarla.
- La instancia se añade al registro global `m/c.a` por su creador, no automáticamente por este constructor.

La lista `m/e.A` registra IDs de definiciones nuevas para controlar la retención. La comprobación se hace antes de agregar: si ya tiene más de 20 elementos, elimina la entrada más antigua y quita del vector `z` la definición correspondiente; luego agrega el ID nuevo. El tamaño posterior a una inserción se mantiene en torno a 21 (no es un límite estricto de 20). `m/e.B` registra cadenas de ID sin duplicados en el constructor, pero en el Smali inspeccionado no tiene un consumidor externo visible; se limpia durante preparación/reset de escena. `m/e.C` solo aparece consultada por tamaño en un punto de UI y no se encontró una ruta de inserción/consumo que permita asignarle función.

### 179.3. Creación de efectos globales configurados por escena

El helper `a0/a.e(key,value)` recibe pares UTF desde el bloque de configuración de escena procesado por `a0/a.g(LY/a;)`. Para la clave literal `eff`:
- si `b0/y.v2 > 0`, omite la creación;
- divide `value` por puntos y convierte los campos a enteros;
- requiere al menos cuatro campos y crea una instancia global `m/e`;
- la correspondencia hacia el constructor es: campo 0 = ID effectdata; campo 1 = layer `o`; campos 2 y 3 = coordenadas `i/j`; campo 4 opcional = contador/repetición `k` (por defecto -1); campo 5 opcional = intervalo `l` (por defecto 1);
- si hay campo 6, sustituye el modo `b`; si hay campo 7, establece `c`; si hay campo 8, establece `d`;
- agrega la instancia a `m/c.a`.

En este contexto, `o` actúa como selector de pasada/capa de dibujo; `i/j` son coordenadas de la instancia en la escena. No se asignan nombres semánticos a los IDs ni a los modos numéricos.

### 179.4. Actualización y dibujo de la lista global

- El ciclo principal de `b0/l.g()` recorre `m/c.a` y llama `m/e.e()` a cada instancia después de actualizar entidades y antes de completar otras tareas de objetos de escena.
- El renderer `b0/l.d(renderer)` recorre la misma lista en varios puntos de la composición y filtra por `m/e.o`. Se observan pasadas para `o=5`, `o=2` y `o=3`, intercaladas con render de mapa, entidades y objetos. No deben colapsarse en una única capa.
- El helper `m/c.b(renderer,offsetX,offsetY,layer)` ofrece otra ruta de dibujo: solo renderiza instancias cuyo `o=-layer`, desplaza `i/j` por el offset de cámara y dibuja `h` mediante `m/f.a`. Se invoca desde `f0/a.t(...)` durante el render de capas.
- `m/e.d(renderer)` no dibuja si `n=false), si no se encuentra definición `m/f` o si la imagen del atlas es null. De otro modo delega en `m/f.a(frame=h,x=i,y=j,q,o,renderer)`.

Por tanto, la definición binaria y atlas son datos compartidos; posición, frame, delay y repetición pertenecen a cada instancia.

### 179.5. Máquina de actualización de instancia

Los campos de control se usan así en `m/e.e()`:
- `b`: modo de reproducción/seguimiento.
- `g`: índice actual dentro del array de frames `y`.
- `h`: valor de frame que se entrega al renderer.
- `k`: contador de repeticiones/restantes en las ramas que lo usan.
- `l`: intervalo de ticks/actualizaciones para avanzar en determinados modos.
- `m`: contador de espera entre avances.
- `c/d`: límites de frame opcionales.
- `n`: permiso de dibujo; al terminar algunas secuencias se establece en false.
- `f`: entidad asociada cuando la instancia fue construida con el constructor entity-bound.

Para modos de instancia que requieren entidad:
- modo 4 sigue `f.p/f.q` y avanza los frames de `m/f.d`;
- modo 5 selecciona una secuencia desde `m/f.e[entity.w]` (si el índice excede el arreglo, vuelve a 0), sigue la posición de entidad y coloca el efecto con offset según dirección `entity.x` y estado `entity.v3`;
- otros modos pueden seleccionar/repetir rangos, iniciar con frame aleatorio, esperar proximidad del jugador o detenerse al acabar el array.

Los IDs 42–46 tienen una ruta especial: usan cinco arrays fijos de diez pasos (42: 0→1; 43: 2→3; 44: 4→5; 45: 6→7; 46: 8→9), cinco valores iniciales repetidos y cinco finales repetidos, sin depender del array lineal `m/f.d`.

Al alcanzar el final del array, algunas ramas apagan `n`; otras reinician `g`, decrementan `k` o esperan `l`. Si `l=-1`, el método intenta retirar la instancia de `m/c.a`; una excepción de actualización también registra el error y la retira de esa lista. En instancias ligadas a entidad que viven en `V3`, la retirada explícita puede llegar por el método `b0/e.p0` y los mensajes de red descritos en sección 180. No se debe asumir que toda instancia finalizada se elimina automáticamente de todas las listas.

### 179.6. Reinicio de escena

Durante preparación/reset de escena:
- `a0/a.g` elimina todas las instancias de `m/c.a` y limpia `m/e.B` antes de leer la lista de pares clave/valor, que puede crear nuevos `eff`.
- `f0/a.g` también limpia `m/c.a` y `m/e.B` durante otra ruta de reinicialización de escena/UI.
- El vector `m/e.z` (definiciones cacheadas) no se borra en estos mismos bloques; tiene su propia política de retención/evicción.

Fuentes: `smali/m/e.smali` (ambos constructores, `a`, `b`, `c`, `d`, `e`); `smali/m/c.smali` (`a`, `b`); `smali/b0/l.smali` (`g`, `d`); `smali/b0/e.smali` (`O0`, `N0`, `c0`, `p0`); `smali/f0/a.smali` (`t`, reset); `smali/a0/a.smali` (`g`, `e`). Evidencia optimizada #37/#38, clase `m/e` idéntica entre ambos.


## 180. Outer -128 (0x80): alta, reemplazo y retirada de efectos m/e ligados a una entidad (REA #38 optimizado)

**Alcance:** dispatcher `M/a.V(LY/a;)` mapea outer -128 (0x80) a `M/a.R(LY/a;)`. El comportamiento de la lista `V3` y del objeto `m/e` está directamente probado en cliente.

### 180.1. Subtipo 0: reemplazar/añadir efecto en entidad

Payload:
1. signed byte `subtype=0`;
2. int32 `entityId`;
3. signed short `effectId`;
4. signed byte `layer`;
5. signed byte `repeat`;
6. signed short `delay`;
7. signed byte `variant/mode`.

Resuelve el actor como singleton local si `entityId == b0/e.a0().y`, de otro modo busca en el registro `b0/l.D(entityId)`. Si no hay entidad, no crea nada.

Si existe:
- crea `m/e(effectId, entity, layer, repeat, delay, variant/mode)`;
- elimina primero de `entity.V3` una instancia previa cuyo `m/e.a` coincida con `effectId`, mediante `entity.p0(0,effectId)`;
- agrega la instancia nueva a `entity.V3`.

El constructor entity-bound guarda la referencia `f=entity`, pone `b=4` por defecto, y usa `b=5` para el ID especial 0x4E. El efecto normal de modo 4 sigue la posición `p/q` de la entidad; la variante 5 usa una secuencia `m/f.e[entity.w]` y offsets dependientes de la dirección/estado del actor.

### 180.2. Subtipo 1: retirar una instancia por ID

Payload: signed byte `subtype=1`, int32 `entityId`, signed short `effectId`.

Resuelve la entidad de la misma forma y llama `entity.p0(0,effectId)`. El método busca en `V3` una instancia cuyo campo `a` coincide con `effectId` y elimina una coincidencia de la lista.

### 180.3. Subtipo 2: limpiar la lista de efectos de la entidad

Payload: signed byte `subtype=2`, int32 `entityId`.

Resuelve la entidad y llama `entity.p0(-1,0)`. Cuando el primer argumento es -1, `p0` ejecuta `V3.removeAllElements()`: limpia todos los efectos ligados a ese actor.

### 180.4. Diferencia con la ruta de h2 y los efectos globales

Hay tres vías que pueden producir instancias `m/e`, pero sus listas y parámetros no son intercambiables:
1. `eff` de escena → constructor global → `m/c.a`.
2. Outer -128/subtipo 0 → constructor entity-bound → `entity.V3`; subtipo 1 elimina por ID y subtipo 2 limpia toda la lista.
3. `m/e.a(entity)`, llamado después de ciertas actualizaciones de estado del actor, limpia IDs 201..1999 de `V3`; si `entity.h2` está en ese intervalo crea una instancia nueva en modo 5 y la agrega a `V3`.

La tercera vía no demuestra que `h2` sea idéntico al identificador de cada recurso `-63`; solo se constata que este método usa `h2` como ID para el constructor effectdata en ese rango. No fusionar los dos espacios de recursos sin localizar una conversión explícita.

### 180.5. Ciclo por entidad y condiciones de dibujo

- `b0/e.O0()` ejecuta la actualización normal de la entidad; en su rutina `N0()` recorre `V3` y llama a `m/e.e()` para cada instancia.
- `b0/e.c0(renderer)` es el renderer del actor y recorre `V3` en más de una pasada: hay un grupo que prueba `o=0` y el estado de la entidad, otro que dibuja IDs `a>=201`, y otras ramas que vuelven a filtrar por capa/estado. El efecto se dibuja con `m/e.d(renderer)`, que exige `n=true`, definición presente e imagen de atlas válida.
- La finalización visual (por ejemplo, `n=false`) no equivale necesariamente a retirar el objeto de `V3`; los subtipos 1 y 2 del paquete son las rutas de retirada/limpieza explícitas observadas.

### 180.6. Precauciones de implementación

- Leer los campos exactamente en este orden y con signedness indicada.
- El índice de entidad es int32 y no puede sustituirse por el índice del vector.
- El ID de efecto es signed short.
- Reemplazar primero una coincidencia de ID y luego agregar la nueva.
- Mantener los efectos entity-bound fuera de `m/c.a` salvo que aparezca otra ruta explícita.
- Mantener la limpieza total de subtype 2 separada de la retirada individual subtype 1.

Fuentes: `smali/M/a.smali` (`V`, dispatch 0x80 y `R`); `smali/m/e.smali` (constructor entity-bound, `a`, `e`, `d`); `smali/b0/e.smali` (`N0`, `O0`, `c0`, `p0`); `smali/b0/l.smali` (`D`, `g`). Evidencia optimizada #38; clase `m/e` comparada con #37.


## 181. Máquina de reproducción m/e: modos 0–5, repetición, proximidad y anclaje a entidad (REA #38 optimizado)

**Alcance:** lectura directa de `m/e.<init>`, constructor entity-bound, `m/e.e()` y `m/e.d()`. La clase `m/e` coincide byte-for-byte entre REA #37/#38, pero ambos artefactos contienen un APK optimizado y aún falta la comparación con el APK original.

### 181.1. Valores iniciales y selección automática de modo

**Constructor global** `m/e(id,x,y,layer,repeat,delay)`:
- guarda `a=id`, `i=x`, `j=y`, `o=layer`, `k=repeat`, `l=delay`;
- `c=d=-1`, `n=true`, `m=0`, `q=0`;
- establece `b=1` por defecto;
- si `id==0x4E` (=78), establece `b=4`.

**Constructor entity-bound** `m/e(id,entity,layer,repeat,delay,variant)`:
- guarda `f=entity`, `a=id`, `o=layer`, `k=repeat`, `l=delay`, `p=variant`;
- establece `c=d=q=-1`, `n=true`;
- establece `b=4` normalmente y `b=5` cuando `id==0x4E`.

En instancias creadas desde configuración `eff`, los campos opcionales de la cadena pueden sobrescribir `b,c,d`. No asumir que todos los objetos globales permanecen en modo 1.

### 181.2. Resolución de la secuencia de frames

En cada `e()`, el motor obtiene la definición `m/f` por ID y detiene la actualización si falta definición o atlas.
- Para `b==5`, el array de frames `y` se selecciona de `m/f.e[entity.w]`; si el índice de estado excede el número de filas, usa la fila 0. Si la fila es null, usa un array fallback de un solo elemento con valor 0.
- Para los demás modos, `y=m/f.d`, la secuencia lineal de frames de la definición.
- En la primera actualización, `x=false` se vuelve true. Para secuencias de más de un frame y modos distintos de 1, el índice inicial `g` puede elegirse aleatoriamente dentro del intervalo válido. Para modo 0, además se elige entre los límites configurados `c/d`.
- `h` recibe el valor del array `y[g]` y es el frame que se entrega al renderer.

### 181.3. Tabla operacional de los modos

| `b` | Comportamiento demostrado | Posición/selección |
|---:|---|---|
| 0 | Reproducción condicionada por proximidad local. Comprueba si el jugador local está dentro de una región rectangular de 100×100 centrada en `i/j`. La transición `e` cambia el tratamiento del rango `c..d`; si no se activa esa condición, la secuencia avanza y puede volver al primer límite. | Posición fija `i/j`; frame inicial/rango puede ser aleatorio. |
| 1 | Reproducción lineal de la secuencia `m/f.d`, sin selección aleatoria inicial. En el fin de secuencia aplica la política de repetición `k` y puede ocultar la instancia cuando `k==1`. | Posición fija `i/j`. |
| 2 | Avanza frames y aumenta un contador `m`; cuando alcanza el intervalo `l`, reinicia el contador y elige un retardo auxiliar aleatorio `q` entre 0 y 1. Al alcanzar el final reinicia `g=0` y retorna, por lo que funciona como una secuencia repetitiva. | Posición fija `i/j`; retardo variable. |
| 3 | Avanza linealmente como los modos 1/3 agrupados en el switch; al terminar, pone `n=false`. | Posición fija `i/j`. |
| 4 | Usa `m/f.d` y sigue en cada actualización las coordenadas `entity.p/entity.q`. Al alcanzar el final aplica la política `k`; con `k=-1` puede reiniciar el frame, y con repeticiones finitas termina y llama a `entity.p0(0,id)` al agotarse. | Anclado a entidad, posición exacta del actor. |
| 5 | Usa secuencia dependiente de estado `m/f.e[entity.w]`; sigue al actor con offsets según dirección `entity.x` y byte de estado `entity.v3`. Actualiza el frame y repeticiones de forma parecida al modo 4. | Anclado a entidad con offsets. |

**Precisión sobre modo 0:** el método prueba proximidad usando un rectángulo con esquinas `(i-50,j-50)` y `(i+50,j+50)` contra las coordenadas del jugador local. El código también compara `g` con `c/d` para activar el estado `e`. No se asigna un nombre de juego a este disparador de proximidad.

### 181.4. Retardo y repetición: diferencias importantes

- `k` es el número de repeticiones restante en las ramas que lo consumen; `-1` representa la rama sin decremento finito observada.
- `l` no tiene un único significado global: en modo 2 es el intervalo que alimenta el contador `m`; con `l=-1` la instancia se elimina de la lista global `m/c.a` al llegar al terminal de secuencia.
- En algunos modos `n=false` solo oculta el efecto; no garantiza la retirada de `V3`.
- Para instancias globales, la retirada se realiza explícitamente desde `m/c.a` en ramas concretas (por ejemplo, `l=-1`, repetición finita agotada o excepción).
- Para instancias entity-bound, el agotamiento de repetición puede delegar en `entity.p0(0,id)`; la retirada externa por paquetes -128/subtipo 1 o 2 sigue siendo una ruta separada.

### 181.5. Dibujo y separación entre definición e instancia

`m/e.d(renderer)` consulta otra vez la definición `m/f` por `a`, toma `h` como frame, `i/j` como posición, `q` como ajuste/estado de dibujo y `o` como capa/modo, y delega en `m/f.a(...)`. Si `n=false`, la definición no está disponible o el atlas es null, no dibuja. La instancia mantiene su propio frame/posición/repetición aunque varias instancias compartan la misma definición cacheada.

**No confundir**:
- `m/f.d`: secuencia lineal de frames de una definición;
- `m/f.e[state]`: secuencia específica por estado, usada por modo 5;
- `m/e.g/h`: posición/frame actual de una instancia;
- `m/e.o`: selector que el renderer usa para ordenar/filtrar capas;
- `m/e.k/l`: contadores de repetición y temporización usados por los modos.

Fuentes: `smali/m/e.smali` (`<init>(IIIIII)`, `<init>(ILb0/e;IIIB)`, `e()`, `d()`); `smali/m/f.smali` (campos `d/e` y parsers); `smali/b0/e.smali` (`p0`); `smali/b0/l.smali` (ciclo global); `smali/m/c.smali` (lista global). Evidencia REA #38 optimizado; clase m/e idéntica al Smali reportado en #37.


## 182. Generadores locales adicionales de m/e: flags de entidad, objetos de escena y ambiente del mapa (REA #38 optimizado)

**Objetivo:** inventariar creadores locales de instancias globales `m/e` que no dependen directamente de `eff` ni del parser outer -128. Los booleanos/códigos internos se conservan como tales; no se asignan nombres de mecánica.

### 182.1. Efectos creados por la actualización de entidad b0/e.O0()

En el ciclo `b0/e.O0()`, después de las guardas generales de entidad, aparecen estas ramas:

| Guarda observada | Instancia creada/actualizada | Parámetros observados |
|---|---|---|
| `N3=true` | ID `0x29` (41) | en `(p,q)`, layer 3, repeat 1, delay 1; cada 10 ticks globales `f0/a.M` |
| `K3=true` | ID `0x27` (39) | en `(p,q)`, layer 3, repeat 3, delay 1; la guarda se limpia al crearla |
| `B3=true` | slot `P1`, ID `0x21` (33) | en `(p,c3+0x49)`, layer 3, repeat 3, delay 1; creado por la rama temporizada y luego actualizado cada tick mediante `e()`, ajustando su posición a `p,c3+0x49` |
| `C3=true` | slot `Q1`, ID leído de datos por entidad | busca en `f0/a.q0` la clave decimal del entity ID; interpreta la cadena como dos shorts separados por coma. El primero es el ID effectdata; el segundo se multiplica por 1000 y se suma al reloj de `LM/a.i()` para guardar `Q1.r`. Layer 1, repeat -1, delay -1; luego se actualiza y sigue `p,c3+0x49`. |

Estas referencias `P1/Q1` no se añaden a `m/c.a` ni a `V3`; se mantienen como campos individuales de la entidad y se actualizan/dibujan dentro de su ciclo `O0/c0`. El método `O0` puede retornar antes de estas ramas si `C4`, `U1` o `M2` están activos; preservar el orden de guardas.

### 182.2. Efectos generados durante la actualización de b0/u

En `b0/u.D()`, la actualización del objeto global de escena puede crear:
- Si `p0=true`, cada 10 ticks globales crea ID `0x29` (41) en `(j,k)`, layer 3, repeat 1, delay 1.
- Si `g!=0`, cada 2 ticks globales crea una instancia cuyo ID es el propio `g`, en `(j,k+0x18)`, layer 3, repeat 5, delay 1.
- Una rama anterior, si `o0=true`, genera además un efecto mediante `m/o.c(0x71,j,k,2)` cada cinco ticks. Este último no es una instancia `m/e`; se registra para no mezclar ambos motores de efectos.

El valor `g` es un campo del objeto `b0/u` y se usa directamente como ID effectdata; no se interpreta aquí como tipo de objeto o categoría de juego.

### 182.3. Efectos periódicos de escena/mapa en b0/l.d(renderer)

En la ruta de dibujo de `b0/l.d`, cuando el flag de escena `Q0=true`:
- incrementa el contador `R0`;
- crea un efecto ID `0x13` (19) en una X aleatoria entre `mapCenterX-50` y `mapCenterX+50`, Y=0x154 (340), layer 2, repeat 1, delay -1, cuando se cumple la condición de módulo del frame;
- crea un efecto ID `0x12` (18) en X aleatoria entre `mapCenterX-5` y `mapCenterX+5`, Y aleatoria entre 0x12C (300) y 0x140 (320), layer 2, repeat 1, delay -1, en la condición de módulo 15.

El método también usa `R0==100` para llamar a `j(mapCenterX,300)`. El hecho de que el código cree esos IDs bajo `Q0` permite clasificarlos como efectos periódicos de una ruta de escena/mapa, pero no demuestra su apariencia o significado de gameplay. Las cadencias de la primera rama dependen del valor actual del registro de módulo y de la condición de frame; se evita asignar un número de ticks donde el registro no se mantiene constante en el flujo completo.

### 182.4. Evento de entidad I(): efecto 0x6B

`b0/e.I()` establece `U1=true` y crea una instancia global con:
- ID `0x6B` (107);
- X = `entity.p`;
- Y = `entity.q+0x19`;
- layer 3, repeat 15, delay 1.

La rutina `I()` se invoca desde otras rutas de estado/evento, incluida la rama subtipo 2 de outer -65 ya documentada. No se asigna nombre semántico al evento ni al recurso 107.

### 182.5. Otras familias de callsites localizadas

La búsqueda global de invocaciones al constructor `m/e(IIIIII)` en el árbol REA #38 encontró además creaciones desde:
- `Z/V.b()`, `Z/z.c0()`, `b0/s.O0/k1/r()`, `b0/c.v()`, `b0/d.v()`, `b0/i.g()`, `b0/y.p1()`;
- `b0/l.i()`, `b0/l.m0()`, `b0/l.n()`;
- `b0/e.G0()`, `b0/e.l()`, `b0/e.z0()`, `b0/e.l0()`;
- ramas de parser central `a0/a.n()` distintas del handler de outer -128;
- `M/a.V()` (otro handler de paquete).

Estas llamadas son evidencia de que el efecto visual se utiliza transversalmente en lógica de entidad, objetos de escena, UI/estado y eventos entrantes. En esta pasada no se renombra el significado de todos esos productores: para hacerlo habrá que vincular individualmente cada método con su caller y con el estado/código que habilita la rama. La lista no sustituye el inventario de las instancias globales, entity-bound y slots separados de secciones 179–180.

### 182.6. Modelo consolidado de creación

El cliente observado tiene al menos estas rutas distintas de producción de `m/e`:
1. **Configuración remota de escena:** clave `eff` → instancia global `m/c.a`.
2. **Evento remoto entity-bound:** outer -128/subtipo 0 → `entity.V3`.
3. **Apariencia/estado de entidad:** `m/e.a(entity)` sustituye IDs effectdata 201–1999 en `V3` usando `h2`.
4. **Flags locales de entidad:** `O0()` crea/actualiza `P1/Q1) o agrega IDs 41/39 globales.
5. **Flags locales de objeto de escena:** `b0/u.D()` agrega IDs 41 o el ID dinámico `g`.
6. **Condiciones de escena/mapa:** `b0/l.d()` produce los IDs 19/18 bajo `Q0`.
7. **Eventos de estado y subclases:** varios métodos de entidades/objetos crean IDs fijos o dinámicos en `m/c.a`.

No todos esos efectos tienen el mismo ciclo de vida ni pertenecen al mismo contenedor. Mantener `m/c.a`, `V3`, `P1/Q1` y `m/o` separados en el modelo compatible.

Fuentes: `smali/b0/e.smali` (`O0`, `I`, `l`, `l0`); `smali/b0/u.smali` (`D`); `smali/b0/l.smali` (`d`); `smali/m/e.smali` (constructores); búsqueda completa de callsites `Lm/e;-><init>(IIIIII)V` y `Lm/e;->a(Lb0/e;)V` en REA #38. Evidencia optimizada #38; los subcomponentes `m/e` se cotejaron parcialmente con #37.


## 183. Campo h2: clave compartida que dispara dos solicitudes distintas (-63 y -66) (REA #38 optimizado)

**Corrección de precisión a la sección 180.4:** el mismo campo `b0/e.h2` sí se usa como valor numérico en ambas rutas. Los parsers/cachés de destino continúan siendo diferentes; lo que comparten es el número de origen, no el formato ni el contenido devuelto.

### 183.1. Entrada y almacenamiento del campo

- El cuerpo común de entidad lee `h2` como signed short y lo almacena en `b0/e.h2`.
- El parser incremental de entidad usa `C0(..., ..., ..., h2)` para actualizar el mismo campo, y varias ramas de paquetes llaman a `m/e.a(entity)` después de cambiar apariencia/estado.
- Por ser signed short, los valores negativos y positivos mantienen el signo al entrar en el campo.

### 183.2. Primera ruta: outer -63/0xC1 para partes de apariencia

En `b0/e.e0(...)`:
- si `h2 >= 0` y `entity.w != 14`, consulta `La/b.g` usando la cadena decimal de h2;
- si no hay entrada, crea un objeto pending `La/b`, lo inserta en ese Hashtable y envía outer **-63 (0xC1)** con un único signed short igual a h2;
- al llegar la respuesta -63, el handler almacena un array de signed shorts `La/b.c` bajo la misma clave numérica. El renderer utiliza esos shorts como IDs de sprite/parte.

Por tanto, para valores 0..32767 (sujeto al límite del signed short) el renderer puede consultar esta vía, salvo el estado w==14.

### 183.3. Segunda ruta: effectdata por el mismo h2 cuando 201 ≤ h2 < 2000

`m/e.a(entity)`:
1. ejecuta `entity.p0(0, 201..1999)` para retirar instancias V3 asociadas a cada ID de ese intervalo;
2. lee el mismo `entity.h2`;
3. si `201 <= h2 < 2000`, crea `m/e(h2, entity, layer=2, repeat=-1, delay=10, variant=1)`;
4. establece explícitamente modo de reproducción `b=5`;
5. retira una instancia previa con ese mismo ID y agrega la nueva a `entity.V3`.

El constructor de la instancia consulta el catálogo `m/e.z` por el mismo ID y, cuando falta su definición local `/x{clientType}/effectdata/{h2}/data`, puede enviar outer **-66 (0xBE)** con ese ID convertido a signed short. Si la definición existe pero no hay atlas, la instancia no queda lista para dibujar hasta que el atlas se encuentre disponible.

El modo 5 toma la secuencia de frames `m/f.e[entity.w]`, por lo que el estado de la entidad `w` selecciona la variante animada, mientras `h2` selecciona la definición effectdata.

### 183.4. Matriz de efectos del mismo valor h2

| Valor de `h2` | Ruta -63 de apariencia (si w != 14) | Ruta effectdata / -66 |
|---|---|---|
| h2 < 0 | No | No |
| 0 ≤ h2 < 201 | Sí | No |
| 201 ≤ h2 < 2000 | Sí | Sí, crea instancia modo 5 |
| h2 ≥ 2000 | Sí | No |

La columna -63 presupone que el render path `e0()` se ejecute y que la clave aún no esté en `La/b.g`. La columna -66 presupone que `m/e.a(entity)` sea invocado para la entidad y que la definición no esté ya cacheada o disponible localmente.

**Excepción:** si `entity.w==14`, la ruta -63 no se ejecuta desde `e0()`; la condición del método `m/e.a(entity)` no contiene esa excepción, por lo que su ruta effectdata puede seguir ejecutándose cuando h2 está en el intervalo 201..1999.

### 183.5. Consecuencias para la especificación compatible

- No separar el campo de origen en dos campos ficticios de protocolo: el cliente recibe un único `h2`.
- Mantener dos respuestas independientes: `-63 → array de short sprite IDs`; `-66 → definición estructurada + atlas`.
- Si h2 está en 201..1999, un servidor compatible podría tener que satisfacer ambas solicitudes a partir de dos espacios de datos diferentes.
- No sustituir automáticamente un payload de -63 por datos effectdata, ni viceversa.
- El mismo ID compartido no demuestra que el valor sea semánticamente un ID de habilidad, aura, armadura, transformación o NPC. Solo demuestra el doble uso visual.

Fuentes: `smali/b0/e.smali` (`e0`, `C0`); `smali/m/e.smali` (`a(Lb0/e;)`, constructor entity-bound); `smali/a0/a.smali` (lectura h2 y callsites de `m/e.a`); `smali/La/b.smali` y handler -63. Evidencia REA #38 optimizado; clase `m/e` idéntica a #37.


## 184. Resolución del alias effectdata 42–46 → 106: recurso local compartido, no bug confirmado (REA #38 optimizado)

**Objetivo:** cerrar la posible discrepancia entre el ID original de la instancia, el ID utilizado para buscar el archivo y el ID de solicitud outer -66.

### 184.1. Comportamiento del constructor

En ambos constructores global y entity-bound de `m/e`:
1. el objeto nuevo `m/f` recibe primero `f = originalEffectId`;
2. si el ID está en el rango 42..46 (0x2A..0x2E), la variable usada para construir el path local se sustituye por 106 (0x6A);
3. el constructor intenta cargar `/x{clientType}/effectdata/106/data` y `/x{clientType}/effectdata/106/img.png`;
4. si los archivos están presentes, parsea la definición en el objeto `m/f` cuyo campo `f` sigue siendo el ID original 42..46;
5. solo si falta el archivo `data`, envía outer -66 con signed short 106.

La definición se registra en `m/e.z` bajo el ID original, no bajo 106. El método de búsqueda `m/e.b(id)` compara exactamente con `m/f.f`; no aplica ningún alias.

### 184.2. Verificación del paquete de recursos

El ZIP decodificado incluye los assets locales para los cuatro directorios de tipo de cliente:
- `x1/effectdata/106/data`: 227 bytes, SHA-256 `b7602310dbb1d0c668b972d27713b24a1d74feea7a9bb1b8398673df8273e59c`.
- `x2/effectdata/106/data`: mismos 227 bytes y mismo SHA-256.
- `x3/effectdata/106/data`: mismos 227 bytes y mismo SHA-256.
- `x4/effectdata/106/data`: mismos 227 bytes y mismo SHA-256.

Los atlas `img.png` no son iguales porque se distribuyen en escalas distintas:
- x1: 156×22;
- x2: 312×44;
- x3: 468×66;
- x4: 624×88.

No aparecen directorios locales `effectdata/42`, `43`, `44`, `45` o `46` en esos cuatro árboles; los cinco IDs reutilizan el path 106. La estructura `data` común describe 10 registros de rectángulo de sprite y 10 registros de composición con 3,3,4,4,5,5,2,2,2,2 componentes, respectivamente. El parser especial `m/f.d(path)` es el que lee esta forma para IDs 101..199. El contador final de la secuencia lineal `d[]` es cero en este archivo; el lector deja dos bytes finales sin consumir.

### 184.3. Resolución de la aparente incompatibilidad de -66

El handler de respuesta outer -66 recibe un signed short `responseId` y llama a `m/e.b(responseId)`. Si no existe una entrada exacta, la rama intenta usar el resultado sin una guarda null antes de procesar el payload. Por tanto, una respuesta ID 106 solo podría rellenar un objeto registrado con `m/f.f==106`; el constructor de un efecto original 42..46 no crea tal entrada, sino una con `f==42..46`.

Sin embargo, en los directorios x1–x4 del cliente el alias local 106 está empaquetado, por lo que la ruta normal carga ambos bloques localmente y **no necesita enviar la solicitud -66** para esos cinco IDs. No se declara bug del flujo normal.

Si esos archivos faltaran (por ejemplo, una variante/build no empaquetada), el ID que el servidor debe devolver y la posible existencia de una entrada 106 precreada no están probados por el código estático disponible. Se registra como caso de fallback pendiente, no como conclusión sobre un servidor remoto.

### 184.4. Implicación para la emulación

- Tratar 42..46 como IDs lógicos de instancia/definición.
- Para la resolución local, mapear sus archivos de definición/atlas al recurso compartido 106, manteniendo el atlas escalado según `clientType`.
- No registrar las definiciones lógicas 42..46 con ID 106 en `m/e.z`; el cliente conserva el original.
- No enviar respuestas outer -66 con ID 106 para una instancia lógica 42..46 a menos que se demuestre que existe una entrada `m/f.f==106` correspondiente.
- En condiciones normales del paquete x1–x4, no hay transferencia de red: el par de archivos local resuelve el recurso.

Fuentes: `smali/m/e.smali` (ambos constructores, método `b(I)`); `smali/a0/a.smali` (handler -66); `decoded/assets/x1..x4/effectdata/106/{data,img.png}`; hashes calculados de los cuatro archivos data. Evidencia REA #38 optimizado.


## 185. Actualización incremental de h2 y re-aplicación de efectos entity-bound (outer -64, -90, -6 y preparación -30) (REA #38 optimizado)

### 185.1. Outer -64 (0xC0): setter explícito de h2

El dispatcher central `a0/a.n` asigna outer signed byte **-64 (0xC0)** a la rama `:pswitch_49`. Su payload es exactamente:
1. signed int32 `entityId`;
2. signed short `newH2`.

El handler resuelve el singleton local cuando el ID coincide con su `y`, o busca una entidad remota con `b0/l.D(entityId)`. Si no encuentra la entidad, cierra el mensaje y retorna. Si existe:
- asigna `entity.h2 = newH2`;
- llama inmediatamente a `m/e.a(entity)` para reemplazar/crear el efecto ligado a h2 según la regla 201..1999 de sección 183;
- si `newH2==0x1E` y la entidad tiene flag `f0=true`, activa el flag global `b0/l.x4`.

Esta es la ruta incremental explícita que cambia h2 y solicita re-aplicar su efecto. Mantener ID de entidad int32 y h2 signed short.

### 185.2. Otros callsites que reevalúan m/e.a(entity)

La búsqueda global de invocaciones directas a `Lm/e;->a(Lb0/e;)V` en el Smali #38 encontró cuatro puntos en `a0/a.smali`:
- **`a0/a.k(LY/a;)`**, rama del paquete de inicialización outer -30: después de aplicar los campos iniciales de apariencia/estado de la entidad local y sus campos d4/h4/p4 llama a `m/e.a`. Es preparación de la entidad inicial, no un setter independiente de h2.
- **outer -90 (0xA6), `:pswitch_26`:** después de procesar la actualización de estado/definición de una entidad, vuelve a ejecutar `m/e.a`. Este handler no escribe h2 en el fragmento observado; reevalúa el campo vigente.
- **outer -64 (0xC0), `:pswitch_49`:** asigna h2 desde short y después llama `m/e.a`; es el setter explícito de 185.1.
- **outer -6 (0xFA), `:pswitch_54`:** tras actualizar estado de entidad y sincronizar `y1` mediante `b0/l.K`, vuelve a llamar `m/e.a`. Este callsite vuelve a aplicar h2 existente; no es la asignación explícita de h2.

Los cuatro callsites se deben conservar como puntos de re-evaluación del efecto. Solo el paquete -64 descrito aquí demuestra una escritura directa de h2 dentro del handler correspondiente.

### 185.3. Secuencia de sustitución del efecto por h2

En `m/e.a(entity)`:
1. recorre IDs 201..1999 y pide a `entity.p0(0,id)` eliminar cualquier efecto entity-bound de ese intervalo;
2. lee el h2 actual;
3. si h2 está entre 201 y 1999, crea `m/e(h2, entity, layer=2, repeat=-1, delay=10, variant=1)`;
4. fuerza `b=5`;
5. vuelve a eliminar una posible instancia con el mismo ID y la agrega a `entity.V3`.

La creación puede cargar definición/atlas local o solicitar outer -66 si faltan archivos. Esto no altera la ruta independiente -63 de partes de apariencia activada por el renderer cuando h2>=0 y `entity.w!=14`.

Fuentes: `smali/a0/a.smali` (`n`, `k`, ramas `:pswitch_26`, `:pswitch_49`, `:pswitch_54`); `smali/m/e.smali` (`a(Lb0/e;)`); `smali/b0/e.smali` (`p0`). Evidencia REA #38 optimizado.


## 186. Segundo motor visual m/d: tablas NR_effect, animaciones por ID y buckets de actualización/render (REA #38 optimizado)

**Alcance:** clases `m/d`, `m/o`, `m/g`, loader `b0/l.x0()` y callsites estáticos. Este motor es distinto de `m/e` (effectdata), `Z/h` (Skills) y `m/n` (trayectorias con tabla NR_dart).

### 186.1. Tabla NR_effect y estructura por frame

`b0/l.x0()` carga bytes privados mediante `LM/a.C("NR_effect")` y construye `b0/l.y1:[La0/b]`:
1. signed short: cantidad total de definiciones;
2. por cada índice de definición, consume un signed short que no se conserva en el objeto;
3. signed byte: cantidad de frames de esa definición;
4. por cada frame crea un `Z/e` con:
   - signed short `c`: ID de sprite/imagen que consume el renderer;
   - signed byte `a`: offset X;
   - signed byte `b`: offset Y.

Los arrays se guardan por posición de tabla, sin un ID explícito almacenado en cada `La0/b`. Los constructores `m/o` y `m/g` reciben un `effectIndex` de base 1 y hacen `y1[effectIndex-1]`. Así, el índice lógico es distinto del ID de sprite de cada frame. No se asignan nombres semánticos a las definiciones.

### 186.2. Buckets estáticos de m/d

La clase abstracta `m/d` posee seis vectores globales:
- `a`: contiene instancias `m/g`;
- `b`: contiene `m/o` y `m/n`, además de la instancia especial `m/b`;
- `c`: vector de limpieza diferida; en `b0/l.g()` cada entrada se quita de `b` y luego se elimina de `c`. En el árbol inspeccionado no se encontró una inserción normal en `c`;
- `d`, `e`, `f`: colecciones adicionales del mismo motor, actualizadas por el ciclo general; no se asignan productores/semánticas exhaustivas a todos los buckets en esta pasada.

Cada instancia implementa `a(renderer)` para dibujar y `b()` para avanzar/eliminar. `b0/l.g()` realiza la actualización tras el ciclo principal de entidades/objetos: procesa primero `c` como limpieza, luego recorre `b`, `d`, `e`, `f` y `a`, llamando a `b()` en cada elemento. El orden es importante porque las rutinas pueden retirar sus propias instancias.

### 186.3. Instancia m/o: sprite temporal NR_effect

Las fábricas observadas:
- `m/o.c(effectIndex,x,y,repeat)`: posición fija, repetición convertida a short; añade a `m/d.b`.
- `m/o.d(effectIndex,entity,repeat)`: sigue `entity.p/q` en el renderer; añade a `m/d.b`.
- `m/o.f(effectIndex,object)`: sigue `b0/u.j/k`, repetición 1; añade a `m/d.b`.
- `m/o.g(effectIndex,x,y,extra)`: posición fija, repetición 1 y guarda un parámetro extra de dibujo; añade a `m/d.b`.

Dibujo:
- puede actualizar la posición desde una entidad o un `b0/u`;
- toma `Z/e[h]`, suma offsets `a/b` a `i/j` y dibuja el sprite `c` con `h0/h.b(..., mode=3)`;
- dibuja solo si el punto resultante está dentro de la región aceptada por `f0/a.n(x,y)`;
- utiliza el contador de coste `b0/l.R2`: cuando el renderer tiene `La0/b.h==1`, incrementa el contador y solo dibuja si queda por debajo de 11.

Actualización:
- incrementa `h` por tick;
- al superar el último frame, decrementa `m` (repeticiones short);
- si `m<=0`, elimina la instancia de `m/d.b`; de lo contrario reinicia `h=0`;
- una instancia ligada a entidad remota se elimina cada 11 ticks si esa entidad ya no está en `b0/l.D1`. El singleton local no se elimina por esa comprobación.

### 186.4. Instancia m/g: animación breve en bucket a

`m/g.c(effectIndex,x,y)`:
- usa la misma tabla `y1[effectIndex-1]`;
- guarda posición fija;
- fija repetición short = 2;
- inserta en `m/d.a`.

Cada actualización avanza un frame. Al llegar al final decrementa la repetición; cuando llega a cero se elimina de `m/d.a`, y si aún quedan repeticiones reinicia frame 0. El renderer suma los offsets `Z/e.a/b`, dibuja sprite `Z/e.c` mediante `h0/h.b(..., mode=3)` y comparte un presupuesto separado de coste: incrementa `R2` en renderer mode 1 y dibuja solo cuando `R2<8`.

La ruta de dibujo de bucket `a` aparece en el renderer de la pantalla/UI `b0/y`, separado de las pasadas principales de `b0/l.d`.

### 186.5. Orden de dibujo y presupuesto

`b0/l.d(renderer)` reinicia `R2=0` y, si la escena permite dibujar:
1. dibuja el bucket `f` antes de una parte de la composición;
2. dibuja el bucket `b` en una pasada posterior, excluyendo instancias `m/b` (que tienen renderer separado);
3. dibuja `e` solamente si `f0/a.r()` es false;
4. dibuja `d` en otra pasada posterior.

El bucket `a` se dibuja desde `b0/y`, no dentro de esta secuencia de mundo. `m/o` y `m/g` consumen el presupuesto `R2` con umbrales 11 y 8, respectivamente. `m/n` dibuja su composición propia y no usa esos umbrales en el método `a()` inspeccionado.

### 186.6. Productores concretos localizados

- `m/o.c` aparece en múltiples métodos de `b0/e`, `b0/u`, `b0/c`, `b0/d`, `b0/a`, `b0/x`, `Z/m`, `Z/u`, `Z/V`, `M/a`, `a0/a` y `b0/l`.
- `m/o.d` aparece en rutas de entidad/impacto y también como efecto final de la trayectoria `m/n` (IDs 0x50 y 0x51).
- `m/o.f` se llama en tres ramas de `b0/u` y liga el sprite a la posición de ese objeto.
- `m/o.g` aparece en `Z/V` y `b0/e`, con parámetro adicional específico de dibujo.
- `m/g.c` aparece en dos callsites de `b0/y`.

Los métodos/callsites son muchos y no se etiquetan por nombre de gameplay solo por su clase contenedora. La lista prueba uso transversal, no el significado de cada ID.

Fuentes: `smali/m/d.smali`, `m/o.smali`, `m/g.smali`; `smali/b0/l.smali` (`x0`, `g`, `d`); callsites de `Lm/o;` y `Lm/g;`. Evidencia REA #38 optimizado.


## 187. m/n: trayectoria dinámica con destino de entidad, partículas y resolución de impacto (REA #38 optimizado)

**Alcance:** clase `m/n`, tabla `NR_dart` y callsites encontrados. La clase extiende `m/d` y se registra en el mismo bucket `m/d.b` que `m/o`; no reutiliza el formato NR_effect ni effectdata.

### 187.1. Tabla NR_dart → Z/d

`b0/l.w0()` lee la clave local `NR_dart`:
1. signed short: número de registros; reserva `b0/l.w1:[LZ/d;`;
2. por registro consume un signed short inicial que no se almacena;
3. lee signed short `h`;
4. lee signed short y lo multiplica por 256 antes de guardarlo como int `i`;
5. lee signed short `g`;
6. lee signed short count + count signed shorts en `c`;
7. lee signed short count + count signed shorts en `d`;
8. repite el mismo formato para `e` y `f`;
9. lee signed short count de `a[][]`, luego por fila signed short length + shorts;
10. lee signed short count de `b[][]`, luego por fila signed short length + shorts.

`Z/d` conserva esos arrays y scalars. Los nombres internos se mantienen tal cual; el renderer usa `a/b` como tablas de frames/ángulo y `c/d/e/f` en generación de partículas y efectos. La función exacta de cada campo no se renombra sin comparar sus valores y consumidores con datos reales.

### 187.2. Fábrica y campos iniciales

`m/n.c(startX,startY,longA,longB,targetEntity,typeIndex)`:
- obtiene `Z/d = b0/l.w1[typeIndex]` (índice directo, **sin restar 1**, a diferencia de `m/o`);
- guarda startX/startY en `k/l`, los longs en `n/o` y la entidad destino en `p`;
- inicializa rapidez `g=Z/d.i`;
- calcula ángulo `i = b0/C.b(target.p-startX, target.q-startY)` (cuando target existe; las rutinas usan coordenadas cero si no hay entidad);
- calcula un primer componente de velocidad fija `j = sin/cos-table(i) * g >> 10`;
- registra la instancia en `m/d.b`.

Si el origen horizontal está dentro de la banda visible `[b0/l.h1, b0/l.h1 + screenWidth]`, reproduce sonido ID 14 para `typeIndex==13`, en otro caso sonido ID 16, ambos a volumen 0,2. No se asigna significado de gameplay a esos IDs de sonido.

### 187.3. Tabla angular y orientación de sprite

Constantes:
- límites de sector `u[]`: 0, 15, 37, 52, 75, 105, 127, 142, 165, 195, 217, 232, 255, 285, 307, 322, 345, 370 grados;
- mapa de orientación `v[]`: [0,0,0,7,6,6,6,2,2,3,3,4,5,5,5,1];
- patrón temporal `w[]` de 25 entradas: ciclo repetido [0,1,2,1].

`m/n.d(angle)` busca el intervalo inclusivo de `u` y devuelve sector 0..15; si queda fuera retorna 0. En dibujo, el motor usa `360-angle`, consulta el patrón `w` con un frame global, y el mapa `v` para seleccionar los índices de las tablas `Z/d.a/b`. Esto transforma la dirección de movimiento en una orientación y secuencia de sprites.

### 187.4. Actualización de trayectoria

Cada `b()` realiza hasta `Z/d.h` subpasos:
- si `Z/d.c` tiene elementos, agrega una muestra `m/p(startX,startY)` a la cola de partículas `q`;
- actualiza el vector hacia el objetivo: `targetX=entity.p`, `targetY=entity.q-10`;
- incrementa un contador de vida `m`;
- para entidades en los estados `w=5` o `w=14`, suaviza la posición de lanzamiento hacia el actor con `current + (actor-current)/2`;
- el límite interno de tiempo es 600 subpasos cuando `b0/J.q==0`, o 60 en otro caso;
- recalcula el ángulo al objetivo. Si la diferencia angular/ distancia satisface las guardas, actualiza la dirección por pasos de 15 grados (±0x0F) en lugar de girar instantáneamente;
- acelera `g` en 0x400 por subpaso hasta un máximo de 0x2000;
- calcula los componentes de velocidad con las tablas trigonométricas del cliente en formato fijo 10-bit, suma esos componentes a `k/l` y conserva los 10 bits fraccionarios en `r/s`.

La condición terminal combina cercanía del objetivo (guardas de distancia alrededor de 16 unidades) y expiración del contador; no debe reemplazarse por una colisión de tile o hitbox de servidor sin evidencia adicional.

### 187.5. Al finalizar: impacto, daño delegado y efectos secundarios

Cuando entra en la rama terminal:
- si hay entidad destino válida (`p.y>=0`) y `longB != -1`:
  - si `longB == -100`, crea el efecto `m/o.d(0x50,target,1)`;
  - en otro caso llama `target.z(longA,longB,false,true)`, que usa la misma rutina de entidad que resta los longs a `L/K`;
- quita la trayectoria de `m/d.b`;
- si `longB != -100`, crea `m/o.d(0x51,target,1)`;
- si la posición horizontal del impacto cae dentro de la banda visible, reproduce sonido ID 17 a volumen 0,5.

Por tanto, `m/n` puede ser tanto un movimiento con actualización de recursos como un evento visual especial (longB=-100) o visual sin aplicación de recursos (longB=-1). El cliente entrega los valores que recibió/calculó a `b0/e.z`; la fórmula autoritativa de impacto/daño sigue siendo del servidor y no se deduce del movimiento.

### 187.6. Cola de partículas y dibujo

- `q` contiene muestras `m/p` asociadas al camino; al avanzar cada subpaso, incrementa el índice/frame de las muestras existentes y elimina una muestra cuando supera `Z/d.c.length`.
- `a(renderer)` dibuja la cola usando `Z/d.d` con posiciones de cada `m/p`, dibuja el núcleo del proyectil usando `Z/d.b[][]` y `Z/d.a[][]` según orientación/frame global, y añade destellos aleatorios con arrays `e/f` sujetos al threshold `Z/d.g`.
- Los recortes se entregan al helper `h0/h.b(..., mode=3)`. No comparte el renderer `m/f` de effectdata ni el atlas `Z/e` de NR_effect.

### 187.7. Call sites y códigos de tipo observados

La búsqueda exhaustiva del call signature `m/n.c(IIJJLb0/e;I)` encontró:
- `b0/c.F()`: llama con typeIndex 24 y valores de long/objetivo extraídos de arrays del objeto `b0/c`;
- `b0/d.F()`: llama con typeIndex 24 y valores análogos de arrays de `b0/d`;
- `b0/u.D()`: usa typeIndex 25 y longs `-100/-100` en una rama con destino construido desde una entidad;
- `b0/u.F()`: usa un typeIndex dinámico `Z/x.g` y los longs `b0/u.E/F`; otra rama construye una entidad auxiliar para servir de destino;
- `a0/a.k(LY/a;)`, parser de outer -30: usa typeIndex 29 y longs `-1/-1` para una instancia ligada al jugador local.

Los números 24, 25 y 29 son índices directos en `NR_dart`, no IDs de sprite ni índices de `NR_effect`. El uso de -100 y -1 es un sentinel de la rutina m/n, no un valor de daño. No se han asignado nombres de ataque o proyectil a estas clases de origen.

Fuentes: `smali/m/n.smali` (`c`, `d`, `a`, `b`); `smali/Z/d.smali`; `smali/b0/l.smali` (`w0`, campo `w1`, update `g`, renderer `d`); callsites en `b0/c`, `b0/d`, `b0/u`, `a0/a`. Evidencia REA #38 optimizado.


## 188. NR_arrow y Z/b: recurso direccional corto ligado a la secuencia Z/L (REA #38 optimizado)

### 188.1. Tabla NR_arrow

`b0/l.v0()` carga los bytes versionados `NR_arrow` mediante `LM/a.C("NR_arrow")`:
1. signed short `recordCount`;
2. para cada registro, signed short consumido y descartado;
3. tres signed shorts conservados en un array `La0/b.a:[I`.

La tabla se almacena en `b0/l.v1`. Los tres valores de cada fila son IDs de sprite usados por el renderer, no IDs de definición de habilidad ni IDs de paquete. El consumidor que selecciona una fila es `b0/e.e1()` cuando el campo `Z/L.k` del paso actual está entre 1 y 99: usa `v1[k-1]`.

La tabla llega dentro del paquete de recursos versionado outer **-87 (0xA9)**. El parser común `a0/a.a(DataInputStream)` lee un byte de versión y bloques length-prefixed que persiste bajo claves privadas, entre ellas `NR_dart`, `NR_arrow`, `NR_effect`, `NR_image`, `NR_part` y `NR_skill`. El loader local de NR_arrow no abre directamente assets APK: lee la copia versionada privada creada por esa ruta.

### 188.2. Creación de Z/b desde Z/L.k

Cuando el paso activo de la secuencia `Z/L` tiene `1 <= k <= 99`:
- se obtiene `NR_arrow[k-1]`;
- se crea una instancia `Z/b` y se asocia a la entidad propietaria;
- `a=2` es el contador corto de actualizaciones;
- la posición inicial es `b=owner.p + Z/L.l`, `c=owner.q + Z/L.m`;
- se guarda en el slot individual `owner.y2`.

No se agrega a `m/d`, `m/c.a` ni `V3`; es un helper individual asociado al ciclo de la entidad.

### 188.3. Destino y movimiento

En cada `Z/b.b()`:
1. Si el propietario no tiene ni `E0` (objeto `b0/u`) ni `I0` (entidad), llama `a()` y termina.
2. Si existe `E0`, el destino es `(E0.j, E0.k - E0.u/4)`; si no, usa `(I0.p, I0.q - I0.b0/4)`.
3. Calcula `dx=targetX-currentX`, `dy=targetY-currentY`, y `sum=dx+dy`.
4. El divisor de interpolación es 3 si `sum < 60`; de lo contrario, 4. El bloque posterior que compara `sum < 30` solo se ejecuta después de superar la comprobación `sum < 60`, por lo que es inalcanzable. No se usa `abs(dx)+abs(dy)`.
5. Cada eje salta directamente al destino cuando su delta está estrictamente entre -5 y 5; en otro caso multiplica el delta por 4, suma el resto fraccional del eje, desplaza a la derecha por el divisor, actualiza la coordenada y conserva los 4 bits bajos como resto.
6. Construye la caja de llegada:
   - destino E0: centro `(E0.j,E0.k)` con semiextensiones `E0.t/4` y `E0.u/4`;
   - destino I0: X entre `targetX-5` y `targetX+5`; Y centrado en `targetY` con semiextensión `I0.b0/4`.
7. Decrementa `a` si es positivo. Cuando `a==0` o la posición actual está dentro de la caja, llama a `a()`.

La comparación usa la suma firmada de dx+dy; por ello no se debe simplificar esta fórmula como distancia Manhattan. La instancia se crea con a=2, por lo que dispone como máximo de dos llamadas de update antes de terminar, salvo llegada más temprana.

### 188.4. Orientación y dibujo

`b0/e.c0(renderer)` dibuja `y2`:
- calcula el ángulo hacia el destino mediante `b0/C.b(dx,-dy)`;
- encuentra un sector en la tabla `Z/b.k[18]`, con límites [0,15,37,52,75,105,127,142,165,195,217,232,255,285,307,322,345,370];
- selecciona uno de tres IDs de sprite de la fila `NR_arrow` mediante `Z/b.j[25]`, que repite 0,1,2,1;
- usa `Z/b.l[16]` para traducir el sector a la orientación/índice de la tabla de sprites;
- dibuja con `h0/h.b(...,mode=3)` en la posición actual `b/c`.

Así, `NR_arrow` es una definición compacta de tres sprites por variante; el ángulo determina la orientación y el contador global determina cuál de los tres sprites se dibuja. No se asignan nombres de direcciones ni se identifica como una habilidad concreta sin inspeccionar las imágenes y su contexto.

### 188.5. Actualización y retirada

En el ciclo `b0/e.O0()`, se invoca `e1()` para preparar el paso activo y luego, si `y2!=null`, se llama `y2.b()` en cada actualización. El render se ejecuta por separado en `b0/e.c0()`. La limpieza `Z/b.a()`:
- borra el slot `owner.y2`;
- pone a cero sus coordenadas, restos y destino;
- llama `owner.u0()` para recalcular estado.

Fuentes: `smali/b0/l.smali` (`v0()`, `y0()`); `smali/Z/b.smali` (`a`, `b`, tablas estáticas); `smali/b0/e.smali` (`e1`, `O0`, `c0`); `smali/a0/a.smali` (parser de recursos outer -87). Evidencia REA #38 optimizado.


## 189. Z/E: trayectoria NR_dart ligada a una entidad y diferencia respecto de m/n (REA #38 optimizado)

### 189.1. Selección desde Z/L.k

Cuando `b0/e.e1()` procesa el paso actual:
- `k==0`: no crea helper;
- `1<=k<=99`: usa `Z/b` con `NR_arrow[k-1]`;
- `k>=100`: selecciona `NR_dart[k-100]` y crea `Z/E`.

Este último índice es directo en la tabla `b0/l.w1` después de restar 100. El objeto resultante se guarda en el slot individual `owner.z2`; no se agrega al bucket global `m/d.b`.

### 189.2. Inicialización

La nueva instancia:
- conserva la entidad dueña `a`, la definición `Z/d` en `b` y el descriptor `Z/M` actual en `l`;
- crea un vector de partículas `c`;
- marca `k=true`;
- inicializa `g/h` como posición de lanzamiento derivada de `owner.p/q`, de `Z/L.l/m`, de la dirección del dueño y de un ajuste según destino;
- obtiene rapidez inicial `f=Z/d.i`;
- calcula el ángulo inicial `d` hacia el destino `E0` si existe; de lo contrario usa `I0`;
- calcula el componente inicial de velocidad en formato fijo de 10 bits mediante las tablas trigonométricas del cliente.

El destino preferente es `E0` (objeto de escena `b0/u`); si no existe, usa `I0` (entidad). Si no existe ninguno, `b()` llama a la rutina de finalización.

Al crear el helper, el tipo de la habilidad seleccionada `p0.a.a` puede disparar sonidos:
- type 1 → ID 19, volumen 1.0;
- type 3 → ID 15, volumen 0.3;
- type 2 → ID 16, volumen 0.3;
- type 11 → ID 26, volumen 0.3.
Los IDs son índices de sonido locales; no se etiquetan como nombres de audio.

### 189.3. Seguimiento, giro y aceleración

Cada `Z/E.b()`:
1. Requiere que `k=true` y que exista E0 o I0.
2. Ejecuta `Z/d.h` subpasos por llamada.
3. Puede agregar muestras `m/p(g,h)` a la cola `c` cuando la definición contiene la secuencia de partículas `Z/d.c`.
4. Calcula el punto objetivo:
   - usa `target.c()` como X y desplaza ±10 según la relación horizontal entre propietario y destino;
   - usa `target.g()-target.f()/2` como Y;
   - si el propietario está a la derecha del destino, añade +10 al X; en caso contrario, -10.
5. Si `abs(dx)<20` y `abs(dy)<20`, la trayectoria entra en la rama de llegada. Cuando el destino I0 tiene `f0=true`, llama a `I0.z(I0.T,0,I0.V,I0.U)`; después finaliza `Z/E`.
6. En otro caso recalcula el ángulo mediante `b0/C.b(dx,dy)`. Modifica `d` gradualmente en incrementos/decrementos máximos de 15 grados, con normalización circular; puede corregir directamente cuando el error angular o la magnitud de desplazamiento supera las guardas del código.
7. Aumenta la rapidez `f` en 0x400 por subpaso hasta 0x2000.
8. Calcula las velocidades X/Y mediante seno/coseno en punto fijo 10-bit; conserva los diez bits fraccionarios en `i/j` y suma la parte entera a `g/h`.

No hay un contador de vida 600/60 en esta clase: ese límite pertenece a `m/n` (sección 187). Z/E normalmente termina por ausencia de destino, llegada al rectángulo de proximidad o limpieza de estado.

### 189.4. Llegada y finalización

`Z/E.a()`:
- si el punto está dentro de la banda horizontal visible y el dueño no tiene `G2=true`, reproduce sonido ID 17 a volumen 0.5;
- llama `owner.u0()`;
- si `G2=true`, limpia G2 y, bajo las guardas de G1/f0/estado w, puede limpiar G1. Si el campo `z==2`, obtiene el identificador de habilidad desde el jugador local `p0.b` o el descriptor de la entidad `D0`; si no está en 0x4D..0x53, solicita un efecto `b0/l.j(g,h)`. Para otros valores de z solicita también `b0/l.j(g,h)`;
- borra `owner.z2`, pone `A2=false`, limpia `B2/C2` y llama a `owner.L0()`.

El impacto sobre recursos se encuentra en la rama de llegada de la sección 189.3, no en el destructor por sí solo. El cálculo autoritativo del impacto no se puede deducir de este helper.

### 189.5. Render

El renderer `b0/e.c0(renderer)`:
- convierte el ángulo actual `d` a la orientación `360-d`;
- utiliza `m/n.d()`, `m/n.w` y `m/n.v` para mapear el sector a entradas de las tablas `Z/d.a/b`;
- dibuja las muestras de cola con `Z/d.c/d`;
- dibuja el núcleo con `Z/d.a/b`;
- añade destellos aleatorios sujetos al umbral `Z/d.g`;
- usa `h0/h.b(...,mode=3)`.

### 189.6. Diferencia exacta respecto de m/n

Ambos consumen registros `Z/d` de `NR_dart`, pero no son la misma instancia:
- **m/n:** clase `m/d`, bucket global, creada por factories con startX/startY, longA/longB, target y typeIndex; puede aplicar `target.z(longA,longB,false,true)` o crear efectos m/o IDs 0x50/0x51 al terminar; controla el número de subpasos/vida según la definición y el mapa.
- **Z/E:** helper individual en `owner.z2`, creado por el paso `Z/L.k>=100`; anclado a una entidad dueña y con destino E0/I0; llegada al destino puede aplicar `I0.z(I0.T,0,I0.V,I0.U)`; su cleanup borra la secuencia de acción `B2/C2` y puede crear `b0/l.j(g,h)`.

Compartir NR_dart solo significa que comparten las definiciones de trayectoria/partículas; no significa que compartan protocolo de creación, ownership, impacto o lifecycle.

Fuentes: `smali/Z/E.smali` (`a`, `b`); `smali/b0/e.smali` (`e1`, `O0`, `c0`); `smali/b0/l.smali` (`w0`, `w1`); `smali/Z/d.smali`; `smali/m/n.smali`. Evidencia REA #38 optimizado.


## 190. Outer -45 (0xD3), subcomandos 7 y 8: activación de secuencia de acción Z/M y preparación del paso Z/L (REA #38 optimizado)

### 190.1. Selector de dispatch y prefijo wire

El sparse/packed dispatcher de `a0/a.n(LY/a;)` asigna outer -45 (0xD3) a `:pswitch_15`. El handler lee un prefijo común:
1. signed byte `subcommand`;
2. signed int32 `entityId`;
3. signed short `descriptorIndex`.

La tabla `b0/l.u1:[Z/M]` contiene las definiciones `Z/M` que consumen las rutinas de secuencia `H0/e1/v0`. El signed short del paquete actúa como índice directo en esa tabla; no es el ID de imagen ni el valor `Z/L.k`.

### 190.2. Subcomando 7: asignar descriptor a la entidad

- Resuelve `entityId` como singleton local si coincide con `b0/e.a0().y`; en otro caso usa `b0/l.D(entityId)`.
- Si se encuentra la entidad, llama `entity.v0(b0/l.u1[descriptorIndex],0)`.
- En la rama de entidad remota, además llama a `h0/c.h()` después de la asignación.

`v0(Z/M,0)`:
- guarda el descriptor en `B2`;
- resuelve un descriptor derivado `C2` mediante remapeos de rangos del campo `Z/M.a` y tablas `b0/l.u1`;
- reinicia `l2` (índice de paso), offsets e índices de frame de hasta tres capas `m2/n2/o2`;
- limpia handles de las capas `v2/w2/x2`;
- fija `E2=0`.

La secuencia queda preparada, pero la construcción de los sprites/ayudas se produce después durante `b0/e.e1()`, llamado por el ciclo `O0()` de la entidad. El método e1 consulta `H0()[l2]`, resuelve hasta tres capas de `NR_effect` (`Z/L.b/e/h)), toma sus offsets `c/d,f/g,i/j` y evalúa el campo `Z/L.k` para crear `Z/b` o `Z/E`.

### 190.3. Subcomando 8: estado/timer y rama remota de descriptor

- Para el singleton local, lee un signed short adicional y lo asigna a `Z0`; guarda `System.currentTimeMillis()` en `b1`. No llama a `v0` en esa rama local.
- Para una entidad remota, llama primero a `h1(true)`, lee el signed short adicional y lo asigna a `Z0`, guarda timestamp `b1`, y llama a `h0/c.h()`.
- Al final, si se trata de una entidad remota existente, el handler también llama a `entity.v0(b0/l.u1[descriptorIndex],0)`. Para la entidad local no se ejecuta esa asignación de descriptor por subcomando 8.

Por tanto, el subcomando 8 no es simplemente el mismo que 7: combina actualización del valor temporal `Z0` y timestamp, y solo en la rama remota prepara además el descriptor de acción.

### 190.4. Relación con subcomandos 20/21 del mismo outer -45

Outer -45 tiene también ramas 20 y 21:
- **20:** lee un paquete de datos del actor y llama `b0/e.h(...)`; actualiza el estado/descriptor de acción que alimenta la secuencia visual.
- **21:** lee un `Z/F` de destino, campos short, lista opcional de objetivos (cada uno puede ser objeto `b0/u` por byte o entidad por int32), y un byte final opcional; llama `b0/e.i(...)`. Sus códigos 0x18/0x19/0x1A activan las parejas Z/h 18/24, 19/25 y 20/26, según sección 170.

No fusionar:
- subcomandos 7/8: asignan/reasignan descriptor `Z/M` y reinician el secuenciador de pasos `Z/L`;
- subcomando 20: actualiza estado/acción del actor;
- subcomando 21: crea un conjunto concreto de efectos Z/h con datos de objetivos.

### 190.5. Límites de interpretación

- No se ha demostrado que cada valor de `Z/M.a` equivalga a un ID permanente de skill del servidor.
- Los remapeos de `v0()` traducen rangos internos de tipo/estado a otros índices `u1`; no los renombramos como transformación, combo, ataque o movimiento hasta resolver el catálogo `NR_skill`.
- Los IDs `Z/L.k` seleccionan un helper visual de la secuencia, no el paquete de red directo.
- El helper `Z/E` puede aplicar al objetivo valores `T/V/U` mantenidos por el actor, pero eso no demuestra el cálculo autoritativo de HP/KI del servidor.

Fuentes: `smali/a0/a.smali` (`n`, handler `:pswitch_15`); `smali/b0/e.smali` (`v0`, `e1`, `H0`, `O0`, `h`, `i`); `smali/b0/l.smali` (`u1`, `v1`, `w1`, `y1`); `smali/Z/b.smali`; `smali/Z/E.smali`. Evidencia REA #38 optimizado.


## 191. Auditoría global de outer -45 outbound C0(byte): conjunto completo de emisores REA #38 (optimizado)

**Cobertura:** búsqueda literal de todas las invocaciones `->C0(B)V` en los 580 archivos Smali recuperados del artefacto REA #38. El resultado es exactamente **19 callsites**, todos dentro de `b0/e.smali`, sin invocaciones de ese método en las otras clases examinadas. Esto cierra el pendiente de cobertura de sección 135 para el árbol #38. No descarta otros serializadores que construyan outer -45 sin usar C0.

### 191.1. Formato wire definitivo de este emisor

`a0/b.C0(byte)`:
1. crea `LY/a` con opcode signed byte -45 (hex `0xD3`);
2. escribe exactamente un byte mediante `DataOutputStream.writeByte(argument)`;
3. entrega el mensaje a `g0/b.j(LY/a;)`;
4. cierra/libera el contenedor del mensaje.

No incluye en ese método entity ID, skillIndex, timestamp ni longitud. Los códigos positivos se envían como un único byte de valor 0..10.

### 191.2. Inventario exhaustivo de callsites

| Método emisor | Veces | Byte(s) | Contexto observado |
|---|---:|---:|---|
| `b0/e.G0(Z/M,int)` | 10 | 0, 1, 3, 4, 6, 7, 8, 9, 10 | Acciones del descriptor seleccionado; códigos 1/3 alternan el flag Y0; otros tipos seleccionados toman sus ramas específicas. |
| `b0/e.O0()` | 2 | 2, 4 | 2 aparece tras una rama de estado/recurso con texto local; 4 cuando el tipo seleccionado del jugador cae en 0x4D..0x53. |
| `b0/e.P0()` | 1 | 3 | Envía 3 solo cuando Y0 estaba activo; limpia Y0 y reinicia un panel/estado local. |
| `b0/e.Q0()` | 1 | 3 | Igual guarda Y0; reinicia estado y contador local de esta ruta. |
| `b0/e.U0()` | 1 | 3 | Llama primero a B0(), reinicia Y1; si Y0 está activo, limpia y envía 3. |
| `b0/e.V0()` | 1 | 3 | Rama de estado/posición; si Y0 estaba activo y pasa sus guards, limpia Y0 y envía 3. |
| `b0/e.h1(boolean)` | 3 | 4 | Las tres referencias usan el mismo registro constante 4; se alcanzan solo en ramas específicas del helper de estado. |

Suma: 10 + 2 + 1 + 1 + 1 + 1 + 3 = **19**.

### 191.3. Conjunto exacto de valores emitidos

Los valores distintos de byte C0 observados en REA #38 son:

`{0, 1, 2, 3, 4, 6, 7, 8, 9, 10}`.

No se encontraron emisiones C0 con los bytes 5, 11 ni valores fuera de ese conjunto en la búsqueda completa del árbol. Esto no demuestra que el servidor no pueda enviar esos valores como otros subcomandos, ni que no exista un serializador distinto para outer -45.

### 191.4. Tabla corregida de G0

Esta tabla prevalece sobre cualquier resumen anterior que asigne otra correspondencia:

| `Z/N.a` | Byte outbound | Condición/acción local |
|---:|---:|---|
| 6 | 0 | activa `b0/l.S` y el contador local de recurso asociado; se reproduce sonido local ID 21 (0x15). |
| 8 | 1 o 3 | si `Y0=false`, inicia estado y guarda timestamp (`1`); si `Y0=true`, cierra/reset (`3`). |
| 10, 11 | 4 | comando emitido para ambos tipos. |
| 13 | 6 | requiere las guards de estado; limpia UI, reinicia K2 y activa x3. |
| 14 | 7 | cierra UI y después llama a `h1(true)`. |
| 12 | 8 | emite el byte 8. |
| 19 | 9 | emite y retorna. |
| 21 | 10 | emite y retorna. |

No se observó envío C0 en la rama `Z/N.a==7`; esa rama solo actualiza contador de sonido local. El tipo 15 tampoco tiene un envío directo propio en el bloque inspeccionado.

### 191.5. Relación direccional con los handlers inbound

El handler central de `a0/a.n` para outer -45 tiene ramas inbound 0, 20 y 21, descritas en sección 132/190. No tiene branches inbound 1..10 en ese mismo método. Por tanto:
- el byte 0 outbound no debe confundirse automáticamente con el subtipo 0 inbound;
- los bytes 1..10 no tienen correspondencia directa identificada con subcomandos de respuesta en este parser;
- no hay base para llamar ACK a los valores outbound;
- el emparejamiento con efectos/respuestas debe encontrarse por comportamiento y por otras familias, no por igualdad numérica.

### 191.6. Corrección de trazabilidad

La sección 135 ya registraba el valor 9 y la tabla corregida 14→7, 12→8 y 21→10. La revisión actual no añade un nuevo valor wire; añade cobertura global demostrada y cierra el inventario de los 19 callsites en #38. La afirmación previa en el diálogo de que el byte 9 “no figuraba” fue incorrecta: sí figuraba en la sección 135.

Fuentes: búsqueda global literal `->C0(B)V` en los 580 Smali de REA #38; `smali/a0/b.smali` (`C0(B)`); `smali/b0/e.smali` (`G0,O0,P0,Q0,U0,V0,h1`). Evidencia REA #38 optimizado.


## 192. Cadena local de selección y ejecución de una acción Z/K → Z/M → G0 → outer -45 (REA #38 optimizado)

### 192.1. Selección de una opción Z/K

`b0/l.B(Z/K)` recibe la opción seleccionada:
- limpia el estado de UI `j0` mediante su helper `B0()`;
- emite `a0/b.r0(type)`, donde `type=Z/K.a.a`, outer **0x22** con un solo signed short;
- guarda la referencia seleccionada en `b0/e.p0`;
- llama a `b0/e.i1()`;
- reinicia el control local `b0/l.P`.

Esto separa la comunicación de habilidad activa (0x22/type short) de la acción concreta posterior (outer -45/byte).

### 192.2. Resolución del descriptor y modo del mapa

`b0/e.i1()`:
1. pone `b0/l.P=0`;
2. obtiene `index = localPlayer.p0.b` (signed short de `Z/K`);
3. resuelve `descriptor = b0/l.u1[index]` (tabla `NR_skill` de `Z/M`);
4. lee la posición actual `localPlayer.p/q`;
5. consulta `b0/J.p(p,q,2)`, que comprueba el bit 0x02 de las flags de la celda;
6. invierte el booleano y llama `localPlayer.G0(descriptor,mode)`.

Por tanto, el short que se envía en 0x22 (`Z/K.a.a`) y el short usado como índice de descriptor (`Z/K.b`) no son el mismo dato. Un servidor compatible no debe sustituir el type ID por el índice del catálogo `Z/M`.

El mismo `G0` recibe invocaciones desde lógica interna de entidad, ciertos controles de `b0/i` y el parser inbound outer -45/subtipo 0. Por eso G0 no es exclusivamente un botón manual; distingue la rama local mediante el flag `f0`.

### 192.3. Guardas locales antes de emitir

En la rama local (`f0=true`), `G0` no envía inmediatamente:
- retorna si `O3=true`;
- para el tipo `Z/N.a==9`, aplica una guarda adicional comparando los valores largos locales `L` y `M/10`;
- valida la relación con `E0` (objeto `b0/u`) e `I0` (entidad objetivo) y puede llamar `L0()` para reajustar/limpiar relaciones;
- para el tipo 23 inspecciona flags/estado del objetivo y del dueño;
- comprueba flags `N3/L3`, el helper `z2`, la condición `b0/J.d()` y el estado temporal/cooldown de `Z/K`;
- si la diferencia `now - Z/K.f` no satisface el intervalo `Z/K.e`, establece `Z/K.j=true` y retorna; al superar la guarda, actualiza `Z/K.f=now`.

Estas condiciones se preservan como ramas client-side; no se declara que sean validaciones autoritativas del servidor.

### 192.4. Coste local usando Z/K.i y Z/N.d

Tras pasar las guardas temporales, el campo `Z/N.d` decide cómo modificar el campo `b0/e.K`:
- `d==2`: establece `K=1`;
- `d==1`: resta `(Z/K.i * b0/e.N) / 100` usando aritmética long entera;
- cualquier otro valor: resta `Z/K.i` como cantidad fija.

Luego:
- decrementa `localPlayer.U0` en 1;
- establece `b0/l.v0=true`;
- restablece `b0/l.u0=0`;
- limita `K) a cero cuando queda negativo.

En este punto el cliente ha actualizado su estado local de recurso/acción; la autoridad y reconciliación remota no se deducen de este método. Los campos se conservan con sus nombres ofuscados para no inventar si K es KI, energía u otro recurso.

### 192.5. Emisión del comando

Después del coste y únicamente para la rama local, `G0` compara `Z/N.a` con los códigos de sección 191 y puede llamar a `C0(byte)`. Por ejemplo:
- tipo 6 → byte 0;
- tipo 8 → byte 1/3;
- tipos 10/11 → byte 4;
- tipo 13 → byte 6;
- tipo 14 → byte 7;
- tipo 12 → byte 8;
- tipo 19 → byte 9;
- tipo 21 → byte 10.

No todas las ramas tienen un comando: tipo 7 reproduce sonido local, pero no tiene C0 en ese bloque. Los métodos O0/P0/Q0/U0/V0/h1 también envían bytes 2/3/4 al salir de otros estados. Mantenerlos en el inventario general de emisores, no atribuirlos todos a selección de habilidad.

### 192.6. Implicación de protocolo

La cadena observada queda:
1. selección de `Z/K` y mensaje 0x22 con type ID;
2. resolución local de `Z/M` por `Z/K.b`;
3. guards de estado/objetivo/cooldown;
4. modificación local del recurso K;
5. posible outer -45 con un byte de comando.

No está demostrado que el servidor use exactamente el mismo `Z/M` o repita las mismas fórmulas. El parser inbound -45/subcmd0 también indexa `u1`, pero tiene un payload diferente y un flujo de dirección distinto.

Fuentes: `smali/b0/l.smali` (`B(Z/K)`); `smali/b0/e.smali` (`i1()`, `G0`); `smali/a0/b.smali` (`r0(I)`, `C0(B)`); `smali/b0/J.smali` (`p(III)`, flags de tile); `smali/Z/K.smali`, `smali/Z/N.smali`, `smali/Z/M.smali`. Evidencia REA #38 optimizado.


## 193. Cobertura completa del parser inbound outer -45 (0xD3): subcomandos 0–8, 20 y 21 (REA #38 optimizado)

**Corrección sustancial a la sección 132:** la lectura completa de `a0/a.n(LY/a)` muestra que la rama de outer -45 no se limita a subcomandos 0, 20 y 21. También procesa 1, 3, 4, 5, 6, 7 y 8. El valor 2 no tiene rama dedicada. Esta sección prevalece sobre el resumen incompleto de sección 132 en cuanto a cobertura del parser.

### 193.1. Prefijo común

Para los subcomandos de la rama `:pswitch_15`:
1. signed byte `subcommand`;
2. signed int32 `entityId`;
3. signed short `descriptorIndex`.

El handler resuelve el singleton local si `entityId == b0/e.a0().y`; en caso contrario busca la entidad remota mediante `b0/l.D(entityId)`. No confundir el short `descriptorIndex` con el type ID `Z/K.a.a` que se comunica por outer 0x22.

### 193.2. Matriz de subcomandos recibidos

| Subcomando | Tail adicional | Efecto client-side |
|---:|---|---|
| 0 | Dos listas contadas después de la cabecera; ver 132.2 | Ejecuta descriptor G0 para entidad remota según bit de mapa, actualiza objetos G1 y feedback/estados locales/remotos para tipos 42–48. |
| 1 | Ninguno | Para una entidad remota encontrada, establece `Y0=true`; la rama del singleton local no establece ese flag en este bloque. |
| 2 | Sin rama reconocida | No tiene handler dedicado en este método. |
| 3 | Ninguno | Limpia `Y0` del destinatario; en el jugador local también cierra/reset el panel correspondiente. |
| 4 | signed short | Actualiza `Z0` y timestamp `b1`; la ruta local guarda `receivedShort-1000`, la ruta remota guarda el short recibido y además recalcula flags de acción mediante `h1(boolean)` según `entity.z`, mapa y rangos del descriptor. |
| 5 | Ninguno | Ejecuta `entity.L0()` para limpiar/terminar el estado temporal de acción del destinatario. |
| 6 | Ninguno | Asigna descriptor `b0/l.u1[descriptorIndex]` llamando a `entity.v0(descriptor,0)`; para entidad remota también refresca `h0/c.h()`. |
| 7 | signed short | Actualiza `Z0` y timestamp `b1`; el objetivo remoto llama primero a `h1(true)` y refresca `h0/c.h()`. La ruta local no hace la misma llamada `h1`. |
| 8 | Ninguno | En entidad remota encontrada, asigna `b0/l.u1[descriptorIndex]` mediante `v0(descriptor,0)`; no hay la misma rama para el singleton local. |
| 20 | byte, byte, short, byte booleano, byte, byte opcional/tolerante | Actualiza parámetros de estado/acción mediante `entity.h(shortIndex, boolean, byteA, byteB, byteC, shortValue)`; el último byte leído después del parámetro usado se consume sin almacenarse. |
| 21 | dos shorts de Z/F, dos shorts adicionales, byte, count + lista targets, byte opcional | Construye un descriptor de destino y llama a `entity.i(...)`; la lista puede referirse a objetos G1 por byte o entidades por int32. Ver sección 170 para los códigos de efectos. |

### 193.3. Subcomando 4: detalle de la actualización temporizada

Para entidades remotas, después de resolver el actor:
- examina `entity.z`;
- examina el modo de mapa `b0/J.q`, con tratamiento especial cuando es `0xAA`;
- usa los rangos del índice recibido `0x46..0x4C` y `0x4D..0x53` para elegir si llama a `h1(false)` o `h1(true)` en varias combinaciones de `z` y modo de mapa;
- guarda el short de cabecera `descriptorIndex` en `entity.D0`;
- si el índice cae en `0x46..0x4C`, establece `entity.G2=true`;
- lee un signed short de cola en `entity.Z0` y guarda `System.currentTimeMillis()` en `entity.b1`.

Para el singleton local, este subcomando lee el signed short de cola y guarda `Z0=short-1000`, junto al timestamp `b1`. Esta asimetría debe preservarse.

No se asigna semántica a `D0`, `G2` o `Z0` más allá de sus usos observables en la secuencia de acción.

### 193.4. Subcomandos 6 y 8: descriptor y secuenciador Z/M–Z/L

`b0/e.v0(Z/M,int)`:
- conserva el descriptor recibido en `B2`;
- calcula y guarda un descriptor derivado `C2`;
- reinicia `E2`, índice de paso `l2`, índices auxiliares `m2..u2`, los offsets/estados `s2`, y los tres handles de sprite `v2/w2/x2`;
- el descriptor derivado aplica remapeos de rangos:
  - 0..6 → tabla `u1[0..6]`;
  - 14..20 → tabla `u1[14..20]`;
  - 28..34 → rango dependiente de `v3` (incluye base 0x1C o 0x69);
  - 63..69 → tabla `u1[63..69]`;
  - 107..109 → tabla `u1[107..109]`;
  - el resto conserva el descriptor original.

El secuenciador de la entidad `e1()` se ejecuta más adelante desde `O0()`: lee la fase actual de `B2/C2`, recorre sus entradas `Z/L`, toma hasta tres capas `Z/L.b/e/h`, carga referencias de recursos `NR_effect` y, según `Z/L.k`, crea `Z/b` (1..99) o `Z/E` (>=100). Ver secciones 188–190.

Así, subcomando 6/8 no crea necesariamente el proyectil en el instante de lectura; configura el descriptor/estado que las siguientes actualizaciones de la entidad ejecutarán.

### 193.5. Subcomandos 1/3/5/7 como transiciones de estado

- 1 y 3 son operaciones de bandera `Y0` (encender/apagar); el subcomando 3 también limpia el panel local.
- 5 llama a `L0()`, que limpia `H2/I2/G2/A2`, puede limpiar `G1` bajo condiciones de jugador local y resetear `b0/l.P`.
- 7 actualiza una marca temporal de duración `Z0/b1` y, en la rama remota, ejecuta `h1(true)` y refresca la UI/estado.
- 4 también actualiza la pareja `Z0/b1`, pero usa una regla de valor distinta para el singleton local y condiciones adicionales por mapa/índice para entidades remotas.

No deben reducirse a una familia “ACK de habilidad”: cada uno modifica un estado distinto.

### 193.6. Dirección y no equivalencia con C0 outbound

El emisor `C0(byte)` (secciones 191–192) usa el mismo outer -45, pero envía solo un byte. Este parser inbound primero espera byte + int32 + short y luego un tail dependiente de subcomando. En este parser, los subcomandos 0,1,3,4,5,6,7,8,20,21 no son una repetición de los bytes C0 0..10 en el sentido de ACK. La coincidencia de outer opcode no hace simétricos los dos formatos.

Fuentes: `smali/a0/a.smali` (handler outer -45, `:pswitch_15`); `smali/b0/e.smali` (`v0`, `e1`, `L0`, `h1`, `G0`, `h`, `i`); `smali/b0/l.smali` (`u1`); `smali/Z/L.smali`, `smali/Z/M.smali`. Evidencia REA #38 optimizado.


## 194. Outer -45/subcomando 0: expansión de las dos listas y efectos temporales en G1/entidades (REA #38 optimizado)

Esta sección amplía la sección 193.2 para documentar el consumo posterior de los dos bloques contados del subcomando 0.

### 194.1. Primer bloque: referencias indexadas a objetos G1

Después de la cabecera común `subcommand=0, entityId, descriptorIndex` y del posible `G0(descriptor,mode)` sobre una entidad remota, el parser lee:
- signed byte `countA`;
- por cada entrada: signed byte `objectIndex`, signed byte `counter`.

Para `0x2A <= descriptorIndex <= 0x30` (42..48):
1. toma `b0/l.G1.elementAt(objectIndex)` y lo convierte a `b0/u`;
2. pone `object.d=true`;
3. guarda `counter` en `object.e`;
4. guarda `System.currentTimeMillis()` en `object.f`.

Para descriptorIndex fuera del rango 42..48, el parser sigue consumiendo los pares pero no aplica esta mutación en este bloque. No hay validación local explícita de rango de `objectIndex` antes de `Vector.elementAt`; una referencia inválida puede caer en el catch general del handler.

**Consumidor:** `b0/u.D()`:
- mientras `d=true`, crea un efecto visual de `m/o` ID 11 en la posición `(j,k)` cada cinco ticks globales (`f0/a.M % 5 == 0`);
- cuando transcurre al menos un segundo desde `f`, decrementa `e` en 1 y actualiza `f`;
- cuando el nuevo `e` queda por debajo de cero, limpia `d=false` y pone `e=0`;
- la llamada `t()` y otras ramas del update siguen operando con el objeto mientras la condición temporal esté activa.

Es, por tanto, una activación temporal sobre un objeto ya existente en `G1`, con índice de vector y contador en segundos. No se renombra como recolección, reparación, construcción ni otra acción concreta.

### 194.2. Segundo bloque: referencias a entidades y contador de estado

Después del primer bloque, el parser lee:
- signed byte `countB`;
- por cada entrada: signed int32 `targetEntityId`, signed byte `counter`.

Para `0x2A <= descriptorIndex <= 0x30`:
- si `targetEntityId) coincide con el ID del jugador local:
  - solo continúa si `H2=false` e `I2=false);
  - pone `b0/l.R=true);
  - pone `localPlayer.X0=true);
  - guarda el byte en `localPlayer.a1);
  - guarda el timestamp en `localPlayer.c1);
  - pone `localPlayer.G1=true).
- si el ID no es el local, busca `b0/l.D(targetEntityId)`; si existe y tiene `H2=false), `I2=false):
  - pone `target.X0=true);
  - pone `target.Z0=counter);
  - pone `target.a1=counter);
  - guarda timestamp en `target.c1).

Para otros índices de descriptor, o cuando las guardas H2/I2 no se cumplen, las entradas se consumen sin esta actualización. Si una entidad remota no existe, la entrada también se ignora.

**Consumidor:** `b0/e.O0()`, rama `X0=true`:
- genera el efecto visual `m/o` ID 11 en la posición de la entidad cada cinco ticks globales;
- fija `g0=0x17`;
- una vez por segundo decrementa `a1) y refresca `c1);
- si `a1) cae por debajo de cero, limpia `X0=false) y pone `Z0=0);
- para el singleton local, además limpia `G1=false`, reinicia `b0/l.Q=0` y `b0/l.R=false);
- las ramas de animación/estado que dependen del tile actual continúan durante la ventana temporal.

En la ruta local, el parser no copia el byte a `Z0`; guarda `a1` y los flags globales/locales. En la ruta remota, guarda el mismo byte en ambos `Z0` y `a1`. Preservar esta asimetría.

### 194.3. Modelo de subcomando 0 después de parsear ambos tails

El subcomando 0 no es una sola orden indivisible:
1. resuelve descriptor/entidad y puede iniciar `G0` para actor remoto;
2. aplica un bloque de temporización sobre objetos `G1` (índice byte → b0/u.d/e/f);
3. aplica un segundo bloque de temporización sobre entidades (ID int32 → X0/a1/c1 y otros flags);
4. los dos tipos de estado producen efectos visuales locales ID 11 mediante `m/o`, pero tienen propietarios y ciclos de actualización diferentes.

Los counts son signed byte; el parser no los convierte a unsigned. El índice de G1 es signed byte también. Los IDs de entidad son int32. No intercambiar los dos esquemas.

Fuentes: `smali/a0/a.smali` (handler outer -45/subcmd0); `smali/b0/u.smali` (`D()`); `smali/b0/e.smali` (`O0()`); `smali/b0/l.smali` (G1). Evidencia REA #38 optimizado.


## 195. Outer -45/subcomando 20: estado temporal de animación, parámetros de secuencia y posible doble aplicación de coste (REA #38 optimizado)

### 195.1. Payload y asignación exacta de argumentos

Después de la cabecera común:
1. signed byte `wireA`;
2. signed byte `wireB`;
3. signed short `wireShort`;
4. signed byte `wireBool`, convertido a boolean (`!=0`);
5. signed byte `wireC`;
6. intenta leer un byte adicional; si falla, se ignora.

Llama:
`entity.h(descriptorIndex, wireBool, wireA, wireC, wireB, wireShort)`.

El último byte adicional no se pasa al método; el parser lo consume de forma tolerante a error. Si no hay entidad local/remota que resolver, no se llama a `h`.

### 195.2. Campos y temporizador de la rutina h()

`b0/e.h(S,Z,B,B,B,S)`:
- activa `q4=true`;
- establece `s4 = f0/a.s + 10,000` (deadline del reloj de juego utilizado por esta rutina);
- guarda `u4=descriptorIndex`;
- guarda `r4=wireBool`;
- guarda `t4=wireA`;
- guarda `x=wireB` (quinto parámetro de h);
- reinicia `y4=0) y `z4=0`;
- toma `wireShort` para los efectos secundarios que crea según `u4`.

En cada `b0/e.O0()`, si `q4=true`:
- compara el reloj global `f0/a.s` con `s4`;
- si venció el deadline, o si `entity.w` es 14 o 5, pone `s4=0` y `q4=false`;
- llama a `j()` para actualizar el frame/estado de la secuencia y, si `S0=true`, llama a `d1()`;
- retorna de `O0()` sin ejecutar las ramas normales posteriores de actualización.

### 195.3. Secuencias locales v4/w4/x4 seleccionadas por wireA y wireBool

La rutina construye tres arrays de bytes; el renderer/actualizador `j()` usa el array correspondiente a `z4`. En esta ruta h() lo deja en 0, por lo que la secuencia principal seleccionada es `v4`. Los arrays quedan registrados completos:

| wireA = t4 | wireBool = r4 | `v4` | `w4` | `x4` |
|---:|---|---|---|---|
| 1 | false | [20,20,20,20,20,20,19] | [20] | [0] |
| 1 | true | [31,31,31,31,31,31,30] | [31] | [12] |
| 2 | false | [20] | [13,13,13,14,14,14] | [0] |
| 2 | true | [31] | [26,26,26,27,27,27] | [12] |
| 4 | false | [17,17,17,18,18,18] | [18] | [0] |
| 4 | true | [7,7,7,12,12,12,12] | [12] | [12] |
| 3 | false | [24,24,24,17,17,17,18,18,18] | [20] | [0] |
| 3 | true | [23,23,23,7,7,7,12,12,12,12] | [31] | [12] |

Para `wireA` fuera de 1,2,3,4, este método no reemplaza estos arrays; pueden conservar los valores que ya hubiera en la entidad. No normaliza wireA.

El método `j()` copia el byte seleccionado de `v4` (porque z4=0 en h()) a `g0`. Además, si `wireBool=true` y `y4<20`, establece `s=-3` y desplaza temporalmente `q) tres unidades hacia arriba. `y4` avanza en cada llamada a `j()`; el resto de secuencias `w4/x4` se mantiene para otros estados de `z4`.

### 195.4. Efectos secundarios de acción por u4

Según `u4` (short de la cabecera común):
- `0x18`: crea instancias effectdata `m/e` ID `0x12` y `0x15`;
- `0x19`: crea IDs `0x13` y `0x16`;
- `0x1A`: crea IDs `0x14) y `0x17`.

Las llamadas pasan `wireC` como parámetro numérico adicional y `wireShort` como parámetro short del constructor/instancia; los nombres semánticos exactos de esos argumentos no están demostrados. Esta es la pareja de efectos de la rutina h() para subcomando20; no debe confundirse con la rutina i() del subcomando21, que usa su propia correspondencia 18/24, 19/25 y 20/26.

### 195.5. Coste local aplicado por h()

Si la entidad resuelta es el jugador local (`f0=true`):
- guarda timestamp en `p0.f) de la opción actualmente seleccionada;
- usa `p0.a.d` para calcular el ajuste de `K`:
  - d=2 → establece `K=1`;
  - d=1 → resta `(p0.i * N)/100`;
  - otro valor → resta `p0.i`;
- decrementa `U0) en 1;
- pone `b0/l.v0=true), `b0/l.u0=0);
- limita K a cero si queda negativo.

Esto coincide en forma con el cálculo local de coste de `G0()` documentado en sección192. Por ello existe una **posible doble aplicación** si el servidor devuelve subcomando20 al mismo cliente que ya aplicó el coste local al iniciar la acción. El código estático no establece si el servidor excluye al emisor, si el paquete se usa solo para otros actores, o si la reconciliación posterior compensa el valor. No se afirma que el juego realmente descuente dos veces; se marca como punto que requiere una traza autorizada o prueba en cliente.

### 195.6. Diferencia respecto del subcomando 21

- 20 llama a `h()`, activa `q4), configura la secuencia byte `v4/w4/x4`, crea IDs effectdata 0x12–0x17 según `u4` y puede aplicar coste local.
- 21 llama a `i()`, establece `z4=1`, mantiene un objeto `Z/F` principal más lista de objetivos, y sus códigos 0x18/0x19/0x1A activan parejas Z/h 18/24, 19/25 y 20/26.
- Ambos comparten el short de la cabecera como parámetro de acción, pero tienen estructuras wire posteriores, efectos y ciclo de vida diferentes.

Fuentes: `smali/a0/a.smali` (outer -45/subcmd20/21); `smali/b0/e.smali` (`h(SZBBBS)`, `j()`, `O0()`, `i(...)`); `smali/b0/u.smali` (`D()`). Evidencia REA #38 optimizado.


## 196. Outer -113 (0x8F): sincronización entrante de diez ranuras y eco de selección por outer 0x22 (REA #38; código de dispatch contrastado con #37)

**Corrección a la cobertura anterior:** la sección 175 decía correctamente que `a0/a.n` no tenía una rama principal para outer -113, pero eso no significaba que el mensaje careciera de receptor. `a0/a.n` invoca `LM/a.V(LY/a;)` **antes** de leer/ejecutar su propio switch. El predespachador reconoce -113 y consume el paquete allí.

### 196.1. Emisión cliente: outer -113 contiene diez bytes sin contador

El método `a0/b.h(byte[])` construye outer **-113 (0x8F)** y recorre `b0/l.W2.length`, escribiendo cada elemento del array como un byte mediante `DataOutputStream.writeByte`. No escribe count, longitud ni subcomando.

Los preparadores locales son:
- `b0/l.D0()`: convierte `V2:[Z/K]` en un array byte; cada ranura contiene `Z/K.a.a` (campo `Z/N.a`) o `-1` si está vacía; después llama a `a0/b.h`.
- `b0/l.E0()`: hace lo mismo con `W2:[Z/K]`.
- `V2` y `W2` se inicializan con diez elementos; `a0([B)` y `b0([B)` también recrean arrays de longitud 10. En esta ruta concreta, por tanto, el payload emitido es exactamente **10 bytes**.

Las funciones de UI que reordenan/insertan o eliminan duplicados en las barras llaman a `D0()` o `E0()`. El método de serialización usa `W2.length` como límite del bucle, aunque el array pasado se genere desde V2 en el caso de D0; las dos barras tienen longitud 10 en el estado normal documentado.

### 196.2. Receptor real: predespacho `LM/a.V` antes del dispatcher principal

El orden de `a0/a.n(LY/a;)` es:
1. ejecutar `LM/a.x()` (preparación local);
2. entrar al bloque de recepción;
3. llamar `LM/a.V(p1)`;
4. solo después leer `p1.a` y ejecutar el dispatcher principal `a0/a.n`.

En `LM/a.V`, la comparación inicial detecta el outer byte `-0x71` (= -113). La rama:
1. crea un array de diez bytes;
2. realiza diez lecturas `DataInputStream.readByte()`, en orden;
3. pasa **el mismo array**, en este orden, a:
   - `b0/l.a0(byte[])`;
   - `b0/l.b0(byte[])`;
   - `b0/l.Z(byte[])`.

Esto es un receptor server→client efectivo para outer -113. La precisión importante es que pertenece al predespacho `LM/a.V`, no al switch principal enumerado en la sección 126.

### 196.3. Mutación de las dos barras al recibir los diez bytes

Cada uno de los dos primeros consumidores recrea su array de diez referencias:
- `a0(byte[])` reemplaza `V2`;
- `b0(byte[])` reemplaza `W2`.

Para cada posición recibida, recorre `b0/e.n0` (catálogo local de entradas `Z/K`) y compara el byte recibido con `Z/K.a.a` / `Z/N.a`. Si encuentra coincidencia, asigna esa referencia a la ranura correspondiente. Si no encuentra coincidencia —incluido el sentinel `-1`— la ranura queda `null`.

**Consecuencia observable:** el mismo vector de diez bytes se aplica primero a V2 y después a W2. Tras una respuesta -113 normal, ambas barras quedan reconstruidas a partir de la misma secuencia de códigos; no son dos bloques separados dentro de este paquete. No se infiere por qué el servidor elige sincronizarlas así.

### 196.4. Tercer consumidor: la primera ranura también determina p0

`b0/l.Z(byte[])` no vuelve a reconstruir una barra. Si el array recibido existe y no está vacío, toma exclusivamente `array[0]`, busca el `Z/K` correspondiente en `b0/e.n0` y, si lo encuentra, asigna esa entrada a `b0/e.p0` (selección activa).

Si el array es null o vacío, el método elige la primera entrada de `n0` cuando existe. Si el array no está vacío pero su primer byte no coincide con ninguna entrada, este método no reemplaza `p0` por una coincidencia nueva; el estado previo puede permanecer.

### 196.5. Efecto derivado: outer 0x22 comunica la selección activa

Al terminar `Z(byte[])`, si `b0/e.p0` no es null, el cliente llama a `a0/b.r0(int)`. Este serializer construye outer **34 decimal (0x22)** y escribe un único `writeShort`:
- valor de origen: `p0.a.a`, campo `Z/N.a` de la habilidad seleccionada;
- codificación wire: un signed short, sin byte de subcomando, count ni payload adicional.

Así, la respuesta recibida por -113 puede producir como efecto local otro mensaje cliente→servidor, outer 0x22, que informa la selección activa. La emisión depende de que exista `p0` después de procesar la primera entrada o conservar la selección previa.

### 196.6. Cobertura inbound de outer 0x22 y límite de la conclusión

Se revisaron los dominios de recepción ya inventariados:
- el predespachador `LM/a.V`;
- el dispatcher principal `a0/a.n`.

No aparece una rama receptora para outer **0x22** en ninguno de esos dos dispatchers. Por tanto, dentro de las rutas de recepción inspeccionadas, 0x22 es una salida observada y no tiene parser de respuesta identificado. Esto **no** demuestra que el servidor no envíe mensajes posteriores relacionados: solo limita la afirmación al código de dispatch del cliente inspeccionado.

### 196.7. Reglas de compatibilidad y distinciones

- Outer -113 es una secuencia fija de diez signed bytes leídos con `readByte`; no añadir longitud/count.
- El sentinel de ranura vacía es byte `-1`; los demás valores son códigos de `Z/N.a`, no índices de array.
- En inbound se actualizan V2 y W2 con el mismo bloque; no inventar dos arrays de diez bytes dentro del mismo paquete.
- La primera ranura alimenta la selección p0; el resto alimenta las ranuras, pero no la selección activa.
- Outer 0x22 contiene un short, aunque el valor fuente `Z/N.a` sea un byte en el catálogo local.
- No confundir 0x22 con el paquete de solicitud de acción ni asignarle un significado de gameplay más amplio que “comunicar el tipo de la selección activa” demostrado por el callsite.

Fuentes: `smali/a0/b.smali` (`h([B)`, `r0(I)`); `smali/M/a.smali` (`V(LY/a;)`, rama `-0x71`); `smali/a0/a.smali` (`n(LY/a;)`, orden de predespacho); `smali/b0/l.smali` (`D0()`, `E0()`, `a0([B)`, `b0([B)`, `Z([B)`, callsites de edición de ranura). Evidencia REA #38; árboles Smali #37/#38 idénticos según sección 101. El comportamiento remoto del servidor no se deduce de este análisis.


## 197. Dos sondas temporales independientes: outer -120 (0x88) y -121 (0x87) (REA #38)

**Clasificación demostrada:** ambos mensajes son paquetes vacíos que el cliente emite y vuelve a emitir al recibir el mismo outer ID. El cliente mide dos intervalos separados y los muestra con las etiquetas de depuración “check Controller” y “check Map”. No se infiere que sean el keep-alive general de la conexión ni se mezclan con el ping de otros subsistemas.

### 197.1. Los dos serializadores outbound son vacíos

- `a0/b.s0()` construye outer **-120 (0x88)**, escribe cero bytes de payload, lo envía por el wrapper de conexión guardado en `a0/b.a` y actualiza `a0/b.c` con `System.currentTimeMillis()`.
- `a0/b.t0()` hace lo mismo con outer **-121 (0x87)** y actualiza `a0/b.d`.
- No se serializa ID, secuencia, timestamp ni subcomando. Cada mensaje consta únicamente del byte outer que ya incorpora `LY/a`.

### 197.2. El inicio local observado: comando de texto `pingABCD`

El widget `h0/b` recibe el texto escrito y, al procesar su evento de envío (`0x1F40)), aplica un intervalo mínimo local de 1000 ms antes de pasar el texto a su listener `b0/m`. La implementación usada por `b0/l` compara el texto con el literal `pingABCD`.

Cuando coincide:
1. llama a `a0/b.s0()` (outer -120);
2. llama a `a0/b.t0()` (outer -121);
3. invierte el booleano `b0/l.c4`.

Después de ejecutar los dos probes y alternar c4, el callback continúa por la ruta normal de envío de chat y, si el texto no está vacío, también emite outer +44 (0x2C) con el UTF pingABCD. No hay return en la rama del literal. Por tanto, el comando produce dos probes vacíos y el mensaje de texto normal; no es un opcode ni un paquete de red entrante llamado pingABCD.

### 197.3. Repetición programada: condición literal y cautela

El ciclo `f0/a.a()` consulta `b0/l.c4`. Cuando está activo:
- obtiene `now = System.currentTimeMillis()`;
- calcula `a0/b.c - now` y, si el resultado es mayor que 5000, llama a `s0()`;
- calcula `a0/b.d - now` y, si también es mayor que 5000, llama a `t0()`.

Los serializadores anteriores asignan c/d al tiempo actual al enviar. Por ello, con un reloj que avanza normalmente, la diferencia literal `timestamp - now` es cero o negativa después de un envío reciente; no es la forma usual `now - timestamp` de medir tiempo transcurrido. Se conserva esta observación tal cual y se marca como posible condición invertida o temporizador dependiente de algún ajuste externo no identificado; no se “corrige” en una especificación compatible.

### 197.4. Respuesta entrante: medición y nueva emisión del mismo outer

El predespachador `M/a.V(LY/a;)`, llamado antes del switch principal `a0/a.n`, incluye ambos IDs en la tabla packed-switch que empieza en -0x80:
- **-120 / 0x88:** ejecuta `now = M/a.i()` (que devuelve `System.currentTimeMillis()`), calcula `e = now - a0/b.c` y luego llama a `a0/b.s0()`. Así registra el intervalo asociado a Controller y vuelve a enviar el mismo outer vacío.
- **-121 / 0x87:** calcula `f = now - a0/b.d` y luego llama a `a0/b.t0()`. Registra el intervalo asociado a Map y vuelve a enviar el mismo outer vacío.

Las dos respuestas son independientes; recibir una no ejecuta el handler de la otra. Como el paquete entrante no contiene payload, la medición se basa exclusivamente en el timestamp local del último envío.

### 197.5. Uso visible de las métricas

`b0/C.i(La0/b)` construye dos textos de diagnóstico:
- `check Controller= ` + `a0/b.e`;
- `check Map= ` + `a0/b.f`.

Los dibuja a través del panel `h0/j`. Esto confirma que e/f son los dos intervalos medidos por los handlers -120 y -121; no son datos de daño, reloj de juego ni coordenadas.

### 197.6. Límites y reglas de compatibilidad

- Mantener dos IDs distintos: -120 (0x88) Controller y -121 (0x87) Map, ambos sin payload.
- Cada handler entrante calcula su propia diferencia, actualiza su propio timestamp y emite de nuevo el mismo outer.
- No fusionarlos con outer -38 (0xDA), -33 (0xDF), el canal de recursos ni con el mensaje 0x42 de imágenes.
- El nombre `pingABCD` es una cadena de disparo en la ruta local de texto; no se transmite como valor dentro de los paquetes 0x88/0x87.
- El cliente demuestra esta secuencia, no el comportamiento exacto del servidor ni la frecuencia efectiva de los mensajes en una sesión real.

Fuentes: `smali/a0/b.smali` (`s0()`, `t0()`); `smali/M/a.smali` (`V(LY/a;)`, ramas -0x78/-0x79, `i()`); `smali/h0/b.smali` (evento de envío de texto y throttling); `smali/b0/l.smali` (`b(String,String)`, literal `pingABCD`); `smali/f0/a.smali` (chequeo temporal); `smali/b0/C.smali` (renderizado de e/f). Evidencia REA #38.


## 198. Tres mensajes de control vacíos sin receptor identificado en los dispatchers principales: outer -38, -33 y -23 (REA #38)

**Alcance:** los tres serializers están confirmados y sus callsites cliente están trazados. Ninguno contiene payload. En la cobertura de recepción documentada (`M/a.V` y `a0/a.n`) no se encontró un handler inbound con esos IDs. No se asigna significado server-side a los mensajes.

### 198.1. Outer -38 (0xDA): `a0/b.B()`

- Construye outer **-38 (0xDA)**, envía inmediatamente mediante el wrapper primario `Lg0/b` y no escribe payload.
- Callsite A: `h0/d.g()`. Cuando la secuencia de flags `D=true`, `E=false`, `H=false`, `F=false`, `G=false` se cumple, pone `D=true`, solicita `System.gc()` y envía `B()`. La asignación de D antes del envío evita repetir esa misma rama en el siguiente ciclo salvo que otra ruta restablezca el flag.
- Callsite B: `b0/E.g()`. En la fase controlada por `b0/E.y`, incrementa el contador `z`; al alcanzar 100, crea `h0/d` si falta, llama a `h0/d.j()`, envía `B()` y desactiva `y`.
- Estas llamadas prueban que el paquete está acoplado a transiciones/temporización de UI/estado local. No prueban que sea un keep-alive, un acuse de recibo ni una petición de descarga.

### 198.2. Outer -33 (0xDF): `a0/b.M()`

- Construye outer **-33 (0xDF)**, sin payload, y lo envía por el wrapper primario.
- Callsite de UI: `Z/X.e(callback,object)`, rama callback **2**. Si `b0/e.O()` devuelve un objeto, el cliente manda primero `a0/b.i()` (paquete de movimiento `-7` si sus guardas internas se cumplen), llama a `b0/H.c()`, luego manda `M()` y activa la bandera `b0/e.a5`.
- Callsite de actualización de entidad: `b0/e.O0()` y `b0/e.U0()`. En las ramas de movimiento/interacción con `f0=true`, `a5=false` y `Q()=true`, el cliente consulta `b0/J.e()`. Si devuelve true, manda `M()`; después activa las banderas de control y ejecuta las actualizaciones locales asociadas.
- `b0/J.e()` devuelve true únicamente cuando el selector global `b0/J.q` vale **0x27, 0x28 o 0x29**. La condición local queda confirmada; el nombre o la función real de esos modos no se deduce de este método.

### 198.3. Outer -23 (0xE9): `a0/b.h0()`

- Construye outer **-23 (0xE9)**, sin payload, y lo envía por el wrapper primario.
- Comparte el flujo de `b0/e.O0()` / `U0()` anterior, pero en la rama donde `Q()=true` y `b0/J.e()` devuelve false, el cliente envía `h0()` en lugar de `M()`.
- En `Z/X.e(callback 2)`, si no se toma la rama con `b0/e.O()` pero `b0/e.P()` devuelve un objeto, el cliente envía primero `a0/b.i()` y luego `h0()`, antes de actualizar las banderas locales.
- Por tanto, -33 y -23 son salidas alternativas asociadas a condiciones locales distintas; no se deben fusionar como un único “cerrar” o “confirmar”.

### 198.4. Comprobación inbound y límites

- Los IDs -38, -33 y -23 no aparecen como ramas de recepción en los dos dispatchers centrales inventariados: predespachador `M/a.V` y dispatcher principal `a0/a.n`.
- Se trata de evidencia negativa acotada a esos caminos de recepción del cliente. No demuestra que el servidor no responda por otro canal, que ignore estos mensajes o que tengan idéntica semántica.
- Los tres paquetes son de una sola dirección en el código cliente observado y no llevan datos que permitan inferir destino, entidad, razón o estado remoto.
- Para un parser compatible, conservar los IDs y sus payloads vacíos; no añadir un byte de estado por analogía con otros serializers.

Fuentes: `smali/a0/b.smali` (`B()`, `M()`, `h0()`, `i()`); `smali/h0/d.smali` (`g()`); `smali/b0/E.smali` (`g()`); `smali/Z/X.smali` (`e(ILjava/lang/Object;)`); `smali/b0/e.smali` (`O0()`, `U0()`, `Q()`); `smali/b0/J.smali` (`e()`). Evidencia REA #38; análisis estático cliente solamente.


## 199. Arquitectura de doble TCP, negociación del canal auxiliar y framing XOR (REA #38; código contrastable con #37)

**Alcance:** esta sección reconstruye los dos objetos de conexión, la negociación del segundo socket, el handshake de clave, el framing de paquetes, los dispatchers compartidos y las rutas de salida observadas. Describe el cliente, no la lógica interna del servidor.

### 199.1. Dos conexiones físicas independientes: `g0/b.t` y `g0/b.u`

El inicializador estático de `g0/b` crea dos instancias distintas del mismo tipo:
- `t`: conexión principal.
- `u`: conexión auxiliar.

Cada objeto mantiene su propio:
- `Socket` envuelto en `La0/b`;
- `DataInputStream` y `DataOutputStream`;
- cola de salida `LG/m.g` (un `Vector` separado por instancia);
- hilo de conexión `h`, lector `i` y escritor `j`;
- clave XOR `n:[B`, cursor de entrada `o`, cursor de salida `p` y flag `m`;
- flags de conectado/en conexión (`e/f`) y timestamps/contadores.

No son dos referencias al mismo socket: son dos instancias con estado de transporte y cifrado independiente.

### 199.2. Roles: solo el socket principal puede negociar el auxiliar

- El constructor de `g0/b` deja `r=true` por defecto.
- En `MainActivity.onCreate`, la instancia `t` recibe el callback `La0/a.d()`; la instancia `u` recibe también el resultado de `La0/a.d()`. Este getter devuelve el singleton estático `La0/a.b`, de modo que **ambas conexiones comparten el mismo objeto parser/dispatcher**.
- En esa misma inicialización se asigna explícitamente `u.r=false`. No se encontró una escritura equivalente para `t.r`; por tanto, `t.r` conserva true.
- El handler de handshake `G/i.a(LY/a;)` solo inicia `u.f(port,host)` cuando la conexión que recibió el handshake tiene `r=true` y `u.i()==false`.

Consecuencia: el primer handshake recibido por `t` puede abrir `u`; el handshake recibido después por `u` no puede abrir una tercera conexión. La decisión está en el flag de rol local, no en un ID de outer separado.

### 199.3. Dirección/puerto iniciales y negociación del destino auxiliar

**Socket principal**
- `f0/a.f()` consulta `g0/b.t.i()`; si no está conectado, invoca `t.f(LH/g.c, LH/g.b)`.
- Los valores estáticos de respaldo son host `112.213.94.23` y puerto `0x386d = 14445`.
- El flujo de selección de servidores puede sustituir ambos campos con el host/puerto del servidor elegido. Los valores estáticos son defaults del cliente, no prueba de que sean el destino final de una sesión ni de disponibilidad actual.

**Socket auxiliar**
- El handshake inbound outer **-27 (0xE5)** trae un endpoint adicional: modified UTF `host` y signed int32 `port`.
- El handler guarda esos campos en `LH/g.d` y `LH/g.e`.
- Si el origen es `t` (`r=true`) y `u` aún no está conectado, inicia `u.f(port,host)`.
- El cliente no obtiene el endpoint auxiliar de una segunda entrada de la lista de servidores en el código seguido aquí: lo recibe en el handshake de la conexión principal.

### 199.4. Secuencia de apertura y outer -27 (0xE5)

Para cada conexión, `g0/b.f(port,host)`:
1. no hace nada si `e) ya indica conectado o `f) indica conexión en curso;
2. aplica una separación mínima de 50 ms usando `s`;
3. limpia el estado criptográfico local (`m=false`, clave/cursors mediante `c()`);
4. inicia un hilo `androidx/activity/a` con host y puerto.

La rutina abre `new Socket(host,port)`, llama a `Socket.setKeepAlive(true)`, obtiene ambos streams, inicia un hilo escritor `LG/m` y un hilo lector `G/i`, guarda timestamp `q` y envía directamente un paquete **outer -27 (0xE5) vacío**. Después limpia el flag `f) y llama al callback compartido `La0/a.l(r)` para la inicialización correspondiente al rol.

El paquete -27 es, por tanto, la primera señal de cliente→servidor de una conexión recién abierta. `setKeepAlive(true)` es la opción nativa TCP del socket y no es el protocolo de diagnóstico de aplicación `0x88/0x87` documentado en sección 197.

### 199.5. Respuesta handshake -27: clave y endpoint

La respuesta server→client outer **-27 (0xE5)** se trata en el lector `G/i` antes del dispatcher normal. Su payload se consume en este orden:
1. signed byte `keyLength`;
2. `keyLength` bytes de clave;
3. modified UTF `secondaryHost`;
4. signed int32 `secondaryPort`.

Transformación de la clave:
- Se conserva `key[0]).
- Para i desde 1 hasta keyLength-1: `key[i] = key[i] XOR key[i-1]`, usando el byte anterior **ya transformado**.
- La conexión marca `m=true) al terminar esa transformación.

La clave decodificada se guarda en la instancia `g0/b` que recibió la respuesta. Así, t y u pueden tener claves y cursores distintos, a pesar de compartir el callback de parsing.

El handshake no lleva un campo explícito de “rol” en el payload descrito; el rol se decide leyendo `g0/b.r` del objeto local.

### 199.6. Framing de entrada: longitud de 16 bits y ocho excepciones de 24 bits

El lector `G/i.b()` lee primero el outer ID como byte. Si `m=true), decodifica ese byte con XOR usando cursor de entrada `o).

**Ruta ordinaria**
- Si el outer no está en la lista especial, lee una longitud unsigned short big-endian.
- Con `m=true), lee dos bytes separados y aplica XOR a cada uno usando `o), componiendo `(high << 8) | low`.
- Con `m=false), usa directamente `readUnsignedShort()`.

**Ruta especial de longitud de 24 bits**
Los ocho outer IDs reconocidos por la rama especial son:
- -32 (0xE0);
- -66 (0xBE);
- 11 (0x0B);
- -67 (0xBD);
- -74 (0xB6);
- -87 (0xA9);
- 66 (0x42);
- 12 (0x0C).

Para ellos:
1. lee tres bytes;
2. aplica el decodificador XOR `g0/b.b(byte)` a cada uno;
3. suma `0x80` a cada resultado;
4. combina en este orden: `(byte1+128) << 16 | (byte2+128) << 8 | (byte3+128)`.

**Corrección de endianess:** el orden observado es big-endian (primero byte más significativo), no little-endian. La rutina especial invoca el XOR de entrada directamente en esos tres bytes; a diferencia de la ruta ordinaria, no muestra una guarda `if (m)` alrededor de esas tres llamadas. Estos outer deben interpretarse como una familia que espera esa cabecera especial en el flujo observado; no se debe inventar una cabecera 16-bit alternativa para ellos.

Tras calcular la longitud, el lector acumula bytes en un array hasta completar la cantidad solicitada. Si `m=true), descifra luego cada byte del payload con el mismo cursor de entrada `o`.

### 199.7. Framing de salida: siempre longitud de 16 bits en el escritor observado

`g0/b.a(connection,packet)`, usado por el hilo escritor `LG/m`, escribe:
1. outer ID, cifrado con cursor de salida `p` si `m=true`;
2. longitud del payload como **dos bytes big-endian** (o `writeShort` si no hay XOR);
3. payload, byte a byte con XOR usando cursor `p` si `m=true`;
4. flush.

No hay rama especial de tres bytes en este escritor. Existe, por tanto, una asimetría cliente observada: la entrada acepta cabecera especial de 24 bits para los ocho IDs anteriores, mientras que la salida de este cliente conserva la cabecera de 16 bits incluso al construir esos mismos outer IDs. No normalizar esta diferencia por intuición.

### 199.8. XOR: estado separado por dirección, no TLS

- Entrada usa cursor `o`; salida usa cursor `p`.
- Cada cursor avanza byte a byte y vuelve a cero al alcanzar la longitud de la clave.
- Ambas direcciones aplican XOR con bytes sucesivos de la misma clave ya transformada.
- `g0/b.c()` descarta la clave y reinicia ambos cursores; `m=false` se fija explícitamente al iniciar una nueva conexión.
- La ruta usa `java.net.Socket` y streams Java; en este camino no se observa TLS. El XOR es ofuscación/framing propietario del cliente y no debe describirse como cifrado criptográfico seguro.

### 199.9. Un parser compartido, colas independientes

- Para outer -27, el lector de cada socket ejecuta el handler de handshake de su instancia `g0/b`.
- Para los demás paquetes, ambos lectores invocan `La0/a.n(LY/a;)` mediante el mismo callback singleton.
- Ese método ejecuta su predespachador `LM/a.V` y después los dispatchers de protocolo ya documentados.
- La identidad del socket no se entrega como argumento a `La0/a.n`; el parser ordinario no recibe explícitamente “vino de t” o “vino de u”.
- La cola de salida sí es independiente: cada `g0/b.j(packet)` agrega el paquete a su propio `LG/m). El escritor asociado envía la cola por el socket de esa instancia.

Implicación arquitectónica: la futura réplica debe separar dos contextos de transporte (socket, clave, cursores, cola, rol), pero puede compartir el parser/estado de sesión de protocolo cuando el cliente no distingue la fuente del paquete.

### 199.10. Rutas de salida que prefieren u cuando está disponible

Varios métodos del wrapper `a0/b` escogen `g0/b.u` si `u.i()==true) y `u.f==false); de lo contrario eligen `t`. Tras encolar, restauran el selector global del wrapper a `t`. La condición demuestra fallback al socket principal cuando el auxiliar no está listo.

| Método wrapper | Outer | Payload que escribe | Nota de contexto ya conocida |
|---|---:|---|---|
| `F(short)` | -32 (0xE0) | signed short | Solicitud de recurso mapBackGround faltante (sección 42/105). |
| `G0()` | -87 (0xA9) | vacío | Usado para iniciar/consultar carga del conjunto versionado (secciones 111/188). |
| `H0()` | 8 (0x08) | vacío | Significado exacto y respuesta siguen abiertos. |
| `I0()` | 6 (0x06) | vacío | Significado exacto y respuesta siguen abiertos. |
| `J0()` | 7 (0x07) | vacío | Significado exacto y respuesta siguen abiertos. |
| `O(byte)` | -74 (0xB6) | signed byte subcomando | Control de lote de recursos (sección 150). |
| `S(Vector)` | -111 (0x91) | signed short count + modified UTF por entrada | Sincronización ImageSource (sección 171); no escribe el byte type que sí existe en el receptor. |
| `j0(int)` | -67 (0xBD) | signed int32 | Significado exacto, respuesta y consumidor pendientes. |

Estos son los métodos del wrapper central en los que la selección u/t aparece explícitamente en el código inspeccionado. No significa que todo el tráfico del juego vaya por u: numerosos serializers siguen usando el destino actual/default `t`, y otros callsites crean mensajes fuera de `a0/b`.

### 199.11. Inicialización por rol y mensajes de arranque

Tras enviar el handshake vacío -27, `La0/a.l(r)` separa la inicialización:
- **r=true (t):** asigna `b0/E.I=2), llama al wrapper compartido `a0/b.D().y0()` para el mensaje de lista/bootstrap outer -29 con subcomando 2 y después llama a `e()` para el outer 0x7E que lleva un modified UTF si el valor local `LM/a.l` no es null.
- **r=false (u):** ejecuta una rama de preparación de payload con el mismo núcleo de datos de cliente (clienttype/config flags/dimensiones/platform+versión) y contempla enviar el outer -29/subcmd2 por u; el comportamiento de la rama cuando el recurso `res\\info` existe no queda explicado de forma segura por esta lectura estática. También puede enviar el outer 0x7E si `LM/a.l` está disponible, prefiriendo u si está conectado y no está conectando; de lo contrario usa t.
- El texto/campo llevado por outer 0x7E se transmite como un modified UTF y su semántica no queda identificada aquí. No llamarlo credencial/token sin otra evidencia.

Los dos mensajes de arranque -29/subcmd2 y 0x7E siguen siendo distintos del outer -27 de negociación de clave/segundo endpoint.

### 199.12. Watchdog de conexión y limpieza por socket

- El hilo de apertura marca `f=true) y `e=true) antes de intentar completar el socket.
- Lanza un watchdog que duerme 20 000 ms. Si al despertar `f) aún sigue true, cierra el socket, marca el estado global de aborto `g0/b.v=true), limpia `e/f) de esa instancia y llama al callback `La0/a.m(r)`.
- La rutina de conexión, una vez que crea streams y lanza writer/reader, envía outer -27 y baja `f=false); por tanto, el watchdog observa el estado de conexión en curso, no implementa por sí mismo un heartbeat de juego.
- El hilo de apertura espera 500 ms entre reintentos mientras la bandera global `g0/b.v` no solicite detener el bucle.
- `g0/b.c()` cierra socket/streams, reinicia clave y cursores, limpia `e/f), interrumpe los hilos asociados y si `r=true) reinicia `b0/E.I). La instancia `u) se limpia por su propio objeto; la función de cierre coordinado de ambos sockets se sigue documentando en los callsites de escena/sesión.

### 199.13. Pendientes abiertos

1. Identificar, outer por outer, qué respuestas entran por t y cuáles por u en sesiones reales o callsites donde haya una ruta inequívoca.
2. Cerrar significado y lifecycle de outbound 0x08, 0x06, 0x07 y -67.
3. Seguir el destino y el uso del dato UTF de outer 0x7E.
4. Determinar qué orden y dependencias exige el servidor entre el handshake -27 del principal y el del auxiliar.
5. Revisar si los paquetes especiales de 24 bits siempre llegan cifrados y documentar límites/validación de longitud del cliente.
6. Seguir todos los callsites de cierre que actúan sobre t, u o ambos, y si las colas se vacían antes de reconectar.

Fuentes: `smali/g0/b.smali` (construcción, envío, colas, cifrado y limpieza); `smali/androidx/activity/a.smali` (apertura de Socket, watchdog, handshake saliente); `smali/G/i.smali` (reader, parser de frames, handshake entrante); `smali/G/m.smali` (cola de salida); `smali/a0/a.smali` (`d()`, `l(Z)`, `m(Z)`, `n(LY/a;)`); `smali/a0/b.smali` (rutas de wrapper); `smali/f0/a.smali` (inicio/cierre); `smali/H/g.smali` (defaults de host/puerto); `smali/com/blue/dragonball/MainActivity.smali` (roles y callback compartido). Evidencia REA #38; el proyecto decodificado #37/#38 se documentó idéntico en sección 101. No se ha probado el servidor remoto.


## 200. Pérdida de conexión, limpieza de cola y cierre selectivo de t/u (REA #38)

**Objetivo:** separar cuatro acciones que en una lectura superficial pueden parecer equivalentes: detectar socket disponible, vaciar mensajes pendientes, cerrar un socket y cerrar ambos canales.

### 200.1. Cuatro métodos con efectos distintos

En `g0/b`:

- `i()`: devuelve true solamente si `e=true), el wrapper `d) existe, el objeto Socket contenido en `d.a) existe y el `DataInputStream b) existe. No prueba que el servidor esté respondiendo ni comprueba la cola.
- `d()`: entra en el monitor de la conexión y ejecuta `removeAllElements()` en el Vector de salida `g.b`. **Vacía la cola, pero no cierra el socket.**
- `c()`: cierra el Socket (si existe), pone `e/f=false), descarta `d/a/b), cierra streams, interrumpe los hilos escritor/lector y el hilo de conexión cuando corresponde, descarta la clave `n) y reinicia cursores `o/p). Si `r=true), restablece `b0/E.I=0). También reinicia el flag estático `La0/a.e`.
- `e()`: simplemente delega en `c()`.

La cola y el transporte, por tanto, tienen limpieza independiente.

### 200.2. La ruta de escritor confirma la vida de la cola

Cada conexión posee un único objeto `LG/m` creado en el constructor de `g0/b`; este objeto conserva un Vector final. El writer:
- solo extrae y envía mensajes cuando `e=true) y `m=true);
- toma siempre el primer elemento y lo elimina antes de invocar el serializador de socket;
- duerme 10 ms cuando no tiene trabajo o no se encuentra en el estado de envío;
- continúa mientras la conexión siga marcada `e=true).

La cola pertenece a la instancia `g0/b`, no al hilo writer concreto. Cuando un cierre interrumpe el hilo, el Vector no desaparece por ello.

### 200.3. Excepciones/EOF en el lector: decisión dependiente de rol y tiempo

Cuando el loop de lectura de `G/i.run()` termina por excepción/fin de flujo:
1. si la instancia sigue `e=true) y tiene callback, calcula `currentTimeMillis() - q), donde `q) se estableció al crear los streams;
2. si han pasado más de 500 ms, usa el flag `r) para escoger la rama de recuperación:
   - `r=false) (auxiliar): hay rutas que actualizan el panel de descarga/estado; en el estado de conexión/error correspondiente llama `M/a.I(false)` si el panel de error está habilitado;
   - `r=true) (principal): si el wrapper del socket principal aún existe, llama `M/a.I(true)`;
3. si no han pasado más de 500 ms, llama al callback `La0/a.m(r)` para que la clase de protocolo/UI decida qué hacer según el rol;
4. al final, si el wrapper `d) aún existe, llama a `g0/b.c()` para cerrar esa instancia.

El callback `La0/a.m(false)` tiene un caso particular para el estado de descarga `b0/E); en el resto de la rama aplicable usa `M/a.H(false)`. Para `m(true)`, comprueba que exista el wrapper de t antes de llamar `M/a.H(true)`. No se debe convertir esta bifurcación en un mismo error genérico para ambos canales.

### 200.4. Qué hacen M/a.H e M/a.I realmente

Ambos reciben un booleano de rol:
- true selecciona `g0/b.t`;
- false selecciona `g0/b.u`.

En los dos métodos se llama `g0/b.d()` sobre la instancia seleccionada, vaciando su Vector de salida. Después actualizan banderas y paneles locales de conexión/servidor según la pantalla actual.

No serializan un outer, no notifican al servidor y no son por sí solos el cierre del Socket. La operación de cierre final es `g0/b.c()` cuando la ruta la ejecuta.

### 200.5. Cierre de un solo canal frente a reinicio completo

Se encontraron rutas de UI que llaman directamente `g0/b.t.c()` sin ejecutar a la vez `u.c()` (por ejemplo, varios cambios de estado/selección en `h0/c`, `b0/y`, `b0/E`, `b0/j` y `b0/F`). Son cierres dirigidos al principal; no etiquetarlos como “desconectar todo”.

En cambio, `f0/a.g()` limpia estructuras locales de recursos/imagen y ejecuta explícitamente, en orden:
1. `g0/b.t.c()`;
2. `g0/b.u.c()`.

Esta ruta sí cierra ambos sockets. También hay otras rutas globales cuyo alcance debe comprobarse en sus callsites antes de afirmar que siempre apagan t y u.

### 200.6. Riesgo de cola residual al reconectar (hallazgo estático, no incidencia reproducida)

- `g0/b.c()` no llama a `g0/b.d()` ni ejecuta `removeAllElements()` sobre `g.b`.
- `g0/b.d()` sí limpia la cola y se invoca desde `M/a.H/I`, pero los callsites directos que cierran t no pasan necesariamente por esos métodos.
- La instancia `g0/b` conserva el mismo objeto writer `g) y su Vector final a través de reconexiones; el nuevo writer thread usa ese mismo Vector.

Por estructura, una ruta de cierre que no haya vaciado la cola puede dejar paquetes pendientes para que la siguiente conexión de esa instancia los procese cuando vuelva a estar activa y con `m=true). **Esto es un riesgo posible que se deriva del ciclo de vida estático, no una reproducción observada:** falta comprobar si las guardas y el estado de sesión eliminan o invalidan esos elementos antes de que ocurra.

### 200.7. Watchdog de apertura: no confundirlo con el cierre por socket caído

La tarea watchdog creada al abrir el socket espera 20 s. Solo interviene si el flag `f) todavía indica conexión en curso:
- cierra el objeto Socket;
- marca la bandera global `g0/b.v=true` para cortar el bucle de reintentos;
- baja `e/f) de esa instancia;
- llama al callback `La0/a.m(r)`.

La rutina de conexión espera 500 ms entre intentos mientras la bandera global no indique detenerse. Si logra abrir streams y enviar el outer -27, cambia `f=false); el watchdog ya no debería tratarlo como intento pendiente. No es un ping ni una supervisión de actividad del mundo.

### 200.8. Consecuencias para la réplica

- Mantener por canal operaciones separadas: `isConnected`, `clearPendingQueue`, `closeSocket`, `resetCipher`.
- No asumir que cerrar t cierra u ni que cerrar un socket vacía automáticamente su cola.
- Al implementar reconexión, decidir explícitamente si se descartan los paquetes pendientes; el cliente original no lo hace dentro de `c()` por sí solo.
- No reenviar automáticamente mensajes antiguos sin validar primero su vigencia de sesión. El comportamiento original necesita confirmación dinámica.

Fuentes: `smali/g0/b.smali` (`i()`, `c()`, `d()`, `e()`); `smali/G/m.smali` (writer y Vector); `smali/G/i.smali` (reader, caída y watchdog); `smali/a0/a.smali` (`m(Z)`); `smali/M/a.smali` (`H(Z)`, `I(Z)`); `smali/f0/a.smali` (cierre coordinado); `smali/h0/c.smali`, `smali/b0/y.smali`, `smali/b0/E.smali`, `smali/b0/j.smali`, `smali/b0/F.smali` (rutas de cierre primario). Evidencia REA #38; comportamiento en servidor no inferido.


## 201. Outer 0x7E: identificador de paquete Android en el arranque de cada canal (REA #38)

### 201.1. Fuente del valor UTF

En `MainActivity.onCreate`, el cliente llama `Context.getPackageName()` y guarda el resultado en `LM/a.l`. Por tanto, el campo no es una credencial, token, clave de sesión ni nombre de cuenta: es el **identificador de paquete Android** de la aplicación que ejecuta el código.

### 201.2. Serialización y callsites

El método `a0/b.e()` construye outer **126 (0x7E)** y escribe un único modified UTF tomado de `LM/a.l`. Lo envía mediante el wrapper de conexión que ese objeto tenga seleccionado.

También `La0/a.l(boolean role)` crea outer 0x7E y escribe el mismo valor UTF:
- En inicialización de rol principal, se llama después del bootstrap -29/subcmd2.
- En la rama auxiliar, el código elige `g0/b.u` cuando está conectado y no está en fase de conexión; si no, conserva la ruta por t.
- Si `LM/a.l` es null, ambos callsites omiten el mensaje.

Así, el paquete forma parte del arranque de conexión y puede emitirse tanto en el flujo primario como en el flujo auxiliar, pero no contiene datos variables de usuario.

### 201.3. Comprobación de recepción

Se revisaron los dos puntos centrales de recepción:
- `LM/a.V(LY/a;)`, el predespachador;
- `a0/a.n(LY/a;)`, el dispatcher principal, incluyendo sus sparse-switch y packed-switch.

No aparece una rama para outer **0x7E** en ninguno. Esta es evidencia negativa acotada a esos dispatchers; no permite afirmar que el servidor no lo procese ni que no pueda enviar alguna señal posterior por otro ID.

### 201.4. Distinciones importantes

- **0x7E:** modified UTF con el package name de Android.
- **-27 (0xE5):** handshake de transporte; petición vacía outbound y respuesta con clave + endpoint auxiliar.
- **-29 (0xE3)/subcmd2:** registro/bootstrap del cliente con clienttype, flags, dimensiones y plataforma/versión.
- No etiquetar 0x7E como token o autenticación. El motivo server-side exacto por el que solicita el package name sigue sin demostrarse.

Fuentes: `smali/com/blue/dragonball/MainActivity.smali` (assignment de `LM/a.l`); `smali/a0/b.smali` (`e()`); `smali/a0/a.smali` (`l(Z)`, dispatch `n()`); `smali/M/a.smali` (`V()`). Evidencia REA #38; sin tráfico remoto observado.


## 202. Outer -28 (0xE4): manifiesto de versiones y cuatro rutas de recursos/cache (REA #38)

**Alcance:** reconstrucción del handler inbound `a0/a.j(LY/a;)`, invocado por el dispatcher central para outer -28. Esta sección vincula el manifiesto de versión con los emisores de control  -87, 6, 7 y 8 y con los archivos locales que el cliente lee/escribe. No atribuye al servidor una implementación interna más allá de los bytes que el cliente espera.

### 202.1. Subcomando 4: manifiesto compacto de cuatro versiones

El handler lee signed bytes, en este orden:
1. `d2`;
2. `e2`;
3. `f2`;
4. `g2);
5. un quinto signed byte que consume y no conserva.

Los cuatro primeros se comparan con versiones locales:
- `d2` ↔ `Z1`, almacenada como `NRdataVersion`;
- `e2` ↔ `a2`, almacenada como `NRmapVersion`;
- `f2` ↔ `b2`, almacenada como `NRskillVersion`;
- `g2` ↔ `c2`, almacenada como `NRitemVersion`.

El código marca los indicadores locales de disponibilidad/carga y trata cada familia por separado. Cuando un byte coincide, intenta abrir el archivo local correspondiente y ejecutar su parser; si no coincide, emite una solicitud vacía específica.

### 202.2. Cuatro comparaciones y solicitudes resultantes

| Comparación | Cache que usa si coincide | Si no coincide, request saliente |
|---|---|---|
| `d2 == Z1` | Paquete `NRdata` ya cargado/cacheado en sus componentes | outer **-87 (0xA9)**, vacío, mediante `G0()` |
| `e2 == a2` | `NRmap`, abierto y parseado mediante `a0/a.b(DataInputStream)` | outer **6 (0x06)**, vacío, mediante `I0()` |
| `f2 == b2` | `NRskill`, abierto y parseado mediante `a0/a.c(DataInputStream)` | outer **7 (0x07)**, vacío, mediante `J0()` |
| `g2 == c2` | `NRitem0`, `NRitem1`, `NRitem100` y, si existe, `NRitem101`, con `a0/a.h(DataInputStream,false)` | outer **8 (0x08)**, vacío, mediante `H0()` |

Los campos locales `Z1/a2/b2/c2` se hidratan desde archivos de versión privados durante la carga de recursos. Los emisores 6/7/8/-87 tienen sus rutas de selección de canal en el wrapper y prefieren u cuando está listo, con fallback a t (sección 199).

### 202.3. Respuestas de NRdata: outer -87 (0xA9)

El dispatcher principal asigna outer -87 al handler que:
1. conserva el flujo y marca el límite;
2. llama `a0/a.a(DataInputStream)` para parsear el bloque;
3. vuelve al inicio del payload;
4. consume el payload completo;
5. escribe `NRdataVersion` a partir de `Z1`;
6. limpia el flag `h0/d.E` y llama a `b0/l.y0()` para reevaluar las versiones.

El parser `a0/a.a` lee:
- signed byte de versión → `Z1`;
- seis bloques binarios length-prefixed mediante `LM/a.P`, almacenados por `LM/a.Y` bajo:
  1. `NR_dart`;
  2. `NR_arrow`;
  3. `NR_effect`;
  4. `NR_image`;
  5. `NR_part`;
  6. `NR_skill`.

El método también intenta borrar una ruta local literal `NRdata`; la caché real que queda es el conjunto de componentes anteriores más su marcador `NRdataVersion`. No confundir este bundle con los ficheros `NRmap`, `NRskill` o `NRitem*` transferidos por las otras ramas.

### 202.4. Respuesta de NRmap: outer -28/subcmd 6

La rama para subcmd 6:
- marca y analiza el payload con `a0/a.b(DataInputStream)`;
- ese parser lee un signed-byte version → `a2`, seguido de una tabla short-counted de UTFs y registros de definiciones;
- restaura el comienzo del stream y lee el bloque completo;
- persiste todos los bytes bajo `NRmap`;
- guarda el byte `a2` en `NRmapVersion`;
- limpia el indicador `h0/d.F` y llama a `b0/l.y0()`.

El cache-hit posterior usa `LM/a.C("NRmap")` y el mismo parser `a0/a.b`. Se conserva el bloque original, no solo la tabla ya interpretada.

### 202.5. Respuesta de NRskill: outer -28/subcmd 7

La rama para subcmd 7:
- marca el stream, lo pasa por `a0/a.c(DataInputStream)`, restaura el inicio y obtiene el bloque íntegro;
- el parser lee la versión signed-byte → `b2` y construye la colección de datos de habilidad del cliente;
- persiste el payload en `NRskill`;
- guarda `b2` en `NRskillVersion`;
- limpia `h0/d.G` y llama a `b0/l.y0()`.

El cache-hit lee `NRskill` y reutiliza `a0/a.c`. Este paquete de catálogo es distinto de la lista de habilidades activas/skillbars y de los mensajes 0x22/-113 descritos en secciones 175 y 196.

### 202.6. Respuesta de objetos: outer -28/subcmd 8

La rama para subcmd 8 llama `a0/a.h(DataInputStream,true)`. El parser:
- lee un signed-byte versión → `c2`;
- lee un byte de tipo de contenido;
- según esa clase de contenido, construye estructuras locales de definiciones y, cuando el argumento de persistencia es true, guarda el bloque raw en uno de varios archivos:
  - `NRitem0`;
  - `NRitem1` (junto con `NRitemVersion` usando `c2`);
  - `NRitem100`;
  - `NRitem101`.
- El tipo intermedio 2 contiene una rama que no persiste un bloque en los fragmentos inspeccionados; no asignarle un significado adicional sin rastrear esa variante.

En cache-hit, el manifiesto vuelve a abrir esos archivos individualmente y llama `a0/a.h(...,false)`, para evitar reescribirlos al disco. Esto prueba que la respuesta 8 es un conjunto de variantes de catálogo de objetos, no un único archivo uniforme con un único esquema. Los detalles semánticos de cada subformato aún requieren mapear sus consumidores.

### 202.7. Corrección explícita a la sección 39: el mapa vivo entra por subcmd 10, no 15

La sección 39.2 ya describía correctamente la rama como outer -28/subcmd 10; las menciones posteriores a subcmd **15** en 39.4 y 39.5 y en el resumen 39.6 eran errores de rotulación. La comprobación directa del switch de `a0/a.j` confirma:
- el dispatcher central mapea outer -28 a `a0/a.j`;
- `a0/a.j` consume un signed-byte subcommand;
- la tabla packed cubre 6–10, de modo que el valor 10 cae en `:pswitch_3`;
- esa rama lee width/height, el grid row-major, llama `a0/a.g(Y/a)`, consume el flag de mapa y finalmente realiza `b0/l.J().f()`;
- **no existe una rama de subcmd 15 en ese handler**.

Por tanto, las referencias a “outer -28/subcmd15” deben leerse como “outer -28/subcmd10”. La estructura de cuadrícula, los dos shorts de coordenadas, los metadatos de escena y el switch de pantalla documentados en la sección 39 no cambian; se corrige solo el identificador del subcomando. Esta confirmación procede de REA #38; el árbol Smali de REA #37/#38 se registró idéntico en sección 101.

### 202.8. Secuencia de negociación reconstruida (orden lógico, no orden absoluto de llegada)

1. Outer -28/subcmd4 anuncia cuatro versiones remotas.
2. El cliente compara cada una con su marcador local.
3. Por cada diferencia, emite el request vacío de su familia (-87, 6, 7 u 8) a través de la ruta de canal que corresponda.
4. Las respuestas llegan por sus respectivos handlers: -87 o -28/subcmd6/7/8.
5. El cliente guarda los bytes versionados y después reevalúa las banderas con `b0/l.y0()`.
6. Cuando el paquete coincide con la versión local, el cliente parsea los ficheros de caché en vez de pedirlos otra vez.

No se asume que las cuatro respuestas lleguen en un orden fijo ni que el servidor complete todas las familias si sus versiones ya coinciden.

### 202.9. Límites y precauciones para un servidor compatible

- Mantener byte signed/version tal cual; no convertirlo a int de otro ancho sin evidencia.
- El quinto byte del manifiesto subcmd4 se consume pero el código inspeccionado no lo almacena ni le asigna un uso.
- Mantener outer -87 separado de outer -28/subcmd6/7/8: son paquetes y esquemas distintos.
- NRdata se divide en seis blobs con longitudes propias; NRmap y NRskill conservan payloads completos; los datos de objetos se dividen en variantes según su segundo byte.
- El manejador de recursos llama a `b0/l.y0()` al terminar cada bloque; no colapsar todas las respuestas en una carga monolítica.
- No inferir que el cliente hace checksum o validación criptográfica de versiones: la comparación observada es igualdad de bytes.

Fuentes: `smali/a0/a.smali` (`n()`, `j()`, `a(DataInputStream)`, `b(DataInputStream)`, `c(DataInputStream)`, `h(DataInputStream,boolean)`); `smali/b0/l.smali` (carga de marcadores locales, `y0()`); `smali/a0/b.smali` (`G0/I0/J0/H0`); `smali/M/a.smali` (predespacho no maneja 0x7E y predespacho/dispatcher relacionados). Evidencia REA #38 y comparación estática #37/#38; no se ha probado el servidor remoto.


## 203. Outer -67 (0xBD): solicitud y entrega de imágenes Small{id}, con cache y cola diferida (REA #38)

### 203.1. Catálogo/estado previo: outer -77 (0xB3)

El dispatcher principal `a0/a.n` recibe outer **-77 (0xB3)** en la rama `:cond_16d`. El payload es:
1. signed short `count`;
2. exactamente `count` signed bytes.

El cliente reemplaza:
- `h0/h.f:[B` con los bytes recibidos;
- `h0/h.h:S` con el count;
- `h0/h.c:[Z/P` con un array nuevo de la misma longitud.

Cada byte en `f[id]` se usa como una huella compacta de la imagen Small{id}: al validar el blob local, `h0/h.a(id)` calcula `blob.length % 127` y lo compara con `f[id]`. No es CRC/hash criptográfico: es una comprobación local de longitud módulo 127. Si el vector `f` aún no existe, el cache local no puede validarse con este criterio.

### 203.2. Lookup de imagen y fallback local

`h0/h.a(int id)` crea o rellena el wrapper `Z/P` en `h0/h.c[id]`:
1. prueba primero la imagen local empaquetada `/SmallImage/Small{id}.png` mediante `LM/a.z(path)`;
2. si existe, construye `Z/P(bitmap,id)` y termina;
3. si no existe y `clientType == 1`, usa la imagen placeholder `h0/h.e`;
4. para otros clientType, consulta el blob privado con clave `{clientType}Small{id}` mediante `LM/a.C`;
5. si el blob existe y `h0/h.f` está disponible, valida `blob.length % 127 == f[id]`; si no hay tabla f, la ruta acepta el blob sin esa comparación;
6. si el blob es aceptado, intenta decodificarlo con `Ld0/a.a(bytes)` y lo coloca en `Z/P.a`;
7. si falta, no coincide o no decodifica, deja un placeholder en el wrapper y pide el ID al servidor.

El índice usado en `h0/h.c` es el ID numérico recibido; no se introduce un offset ni se resuelve a través de la tabla NR_image en esta ruta.

### 203.3. Solicitud outbound: outer -67 con un solo int32

El serializer `a0/b.j0(int id)` construye outer **-67 (0xBD)** y escribe exclusivamente:
- signed int32 `id`.

El wrapper selecciona `g0/b.u` si está conectado y no está en conexión; si no, usa `g0/b.t` (fallback definido en sección 199).

El envío puede ser inmediato o diferido:
- Si la pantalla activa es exactamente `Lf0/a.m1`, `h0/h.a(id)` manda el request inmediatamente.
- En otra pantalla, agrega el objeto `Z/P` a la cola estática `h0/h.g`; el ID para enviar después es `Z/P.b`.

### 203.4. Drenado de la cola SmallImage

El ciclo `f0/a.a()` procesa como máximo una entrada pendiente por llamada, bajo estas guardas:

- En la pantalla `m1`: solo cuando `f0/a.M % 2 == 0` y la cola `h0/h.g` no está vacía. Envía el ID del primer `Z/P` con `j0(id)` y luego elimina esa entrada del índice cero.
- Fuera de `m1`: solo cuando `f0/a.w0 == 2`, `currentTimeMillis() > f0/a.x0`, `M % 2 == 0` y existe pantalla activa. Si la pantalla actual es el mundo `b0/l.J()`, además reinicia determinados flags de efectos/descarga. Después envía y retira únicamente el primer elemento pendiente.

La cola preserva orden FIFO y evita emitir todos los IDs en una sola actualización. La retirada ocurre después de encolar el request, no después de confirmar que el servidor ya entregó la imagen.

### 203.5. Respuesta inbound: outer -67 con ID + bloque binario

El dispatcher principal mapea outer -67 a `:pswitch_4c`. El handler lee:
1. signed int32 `id`;
2. bloque binario `LM/a.O(message)`.

`LM/a.O` lee un signed int32 `length`; si `length > 1`, reserva `byte[length]` y ejecuta una sola llamada `DataInputStream.read(bytes)`, sin comprobar el número de bytes leídos ni usar `readFully`. Si la longitud es 1 o menor o ocurre excepción, devuelve null. Esta es una fragilidad del lector del cliente, no una restricción que deba copiar un servidor nuevo.

Si `h0/h.c` ya existe, el handler toma `h0/h.c[id]`, intenta decodificar el blob con `Ld0/a.a(bytes)` y asigna la imagen al campo `Z/P.a`. Si la decodificación falla, instala un bitmap placeholder de fallback. Si el bloque es no-null y `clientType > 1`, persiste los bytes crudos bajo `{clientType}Small{id}` usando `LM/a.Y`.

Si el array `h0/h.c` aún no está inicializado, el paquete se consume pero esta rama no tiene wrapper de destino en el que colocar el bitmap.

### 203.6. Framing exterior e interior

Outer -67 (0xBD) está incluido en la lista de ocho IDs cuya **longitud de frame entrante** usa tres bytes sesgados por +128 (sección 199). Dentro de ese payload existe otra longitud distinta: el signed int32 que precede a los bytes de imagen y que consume `LM/a.O`.

No confundir:
- longitud exterior del paquete TCP: framing especial 24-bit para el outer -67;
- longitud del blob SmallImage: signed int32 dentro del payload, seguida de bytes crudos.

El serializer cliente de salida sigue utilizando la longitud de frame 16-bit común, según la asimetría documentada en sección 199.

### 203.7. Reglas de compatibilidad y límites

- Request: outer -67 + int32 ID.
- Response: outer -67 + int32 ID + int32 length + blob bytes.
- Outer -77 precede/acompaña el catálogo de validación: short count + count signed bytes de longitud módulo 127.
- Mantener IDs como índices directos en `h0/h.c`, no como posiciones relativas ni claves NR_image.
- El cliente no confirma expresamente cada imagen recibida en esta ruta.
- No inferir el significado semántico de IDs Small ni que todos existan para todos los clientType.

Fuentes: `smali/h0/h.smali` (`a(I)`, `g)); `smali/Z/P.smali`; `smali/a0/a.smali` (outer -77, `:pswitch_4c`); `smali/a0/b.smali` (`j0(I)`); `smali/M/a.smali` (`O(LY/a;)`); `smali/f0/a.smali` (cola diferida). Evidencia REA #38; sin sesión real observada.


## 204. Outer -74 (0xB6): descarga de recursos por ruta, control de versión ResVersion y progreso (REA #38 optimizado)

**Diferenciación:** este protocolo transfiere archivos individuales identificados por una ruta/filename. Es independiente de los paquetes versionados NRdata/NRmap/NRskill/NRitem de sección 202, y también distinto de los blobs numéricos -110 y las imágenes Small -67.

### 204.1. Entrada de control: subcomando 0 y versión remota

El dispatcher principal recibe outer **-74 (0xB6)** en `:sswitch_e`. Si `b0/E.w` ya está activo, el handler cierra/abandona este mensaje antes de procesarlo. En el caso normal lee un signed byte `subcommand`.

Para **subcommand 0**:
1. lee un signed int32 `remoteVersion`;
2. lee la preferencia local `LM/a.E("ResVersion")` como texto UTF-8;
3. si es una cadena no vacía, intenta convertirla a int; si no existe, utiliza -1;
4. compara el valor local con el int32 remoto.

Si coinciden, el cliente:
- inicializa/limpia los recursos de imagen grandes mediante `h0/h.c()`;
- pone `b0/E.J=true`;
- limpia `b0/G.k` (bitmap temporal);
- continúa la inicialización de pantalla/estado que corresponda.

Si no coinciden, llama a `b0/E.r()`, que reinicia contadores/flags de descarga y, cuando aún no hay confirmación, presenta una opción localizada **“Download”** (`Z/Y.U5`) mediante el control `LZ/c`.

### 204.2. Inicio elegido por el usuario: subcomando 1

El control “Download” usa callback ID **2** de `b0/E.e(int,Object)`. Ese callback:
- pone `b0/E.w=false`;
- construye el overlay de progreso/cancelación;
- si `b0/E.G) indica que todavía no se ha iniciado, emite `a0/b.O((byte)1)`.

El serializer `a0/b.O(byte)` construye outer -74 y escribe un único signed byte. El request inicial del cliente es por tanto **[-74, subcommand 1]**, sin versión, ruta, nombre de archivo ni tamaño. El wrapper lo envía por u cuando está disponible, con fallback a t.

### 204.3. Respuesta de preparación: subcomando 1 y total de archivos

Cuando el servidor envía outer -74/subcommand **1**, el handler:
1. lee un signed short;
2. lo guarda en `b0/E.E` como total esperado de recursos/archivos;
3. emite outer -74/subcommand **2** mediante `a0/b.O((byte)2)`.

Este es un segundo paso explícito del protocolo: el cliente no comienza a recibir archivos antes de guardar este total y responder con 2.

### 204.4. Entrega de cada archivo: subcomando 2

Para cada mensaje outer -74/subcommand **2**, el cliente:
1. pone `La0/a.c=true` para marcar la fase de transferencia;
2. lee modified UTF `remotePath`;
3. divide el texto por `/` y conserva únicamente el último segmento `basename`;
4. construye la clave local `x{clientType}{basename}`;
5. lee signed int32 `length`;
6. reserva `byte[length]` y lee todos los bytes mediante `readFully`;
7. compara el archivo privado existente con el bloque completo mediante `LM/a.D(key,bytes)`;
8. solo si difiere o falta, lo escribe mediante `LM/a.Y(key,bytes)`.

La carpeta/directorio original de `remotePath` no se conserva en la clave: dos rutas distintas con el mismo basename y clientType colisionarían en el mismo nombre privado. El código tampoco transmite aquí una categoría o tipo de recurso aparte del path.

Progreso:
- incrementa `b0/E.F` por cada archivo recibido;
- calcula `b0/E.D = F * 100 / E`, donde E es el total comunicado en subcommand 1.
- En el build optimizado, un archivo idéntico omite tanto la escritura como el retardo artificial por archivo. Para archivos que difieren, permanece la rama de pacing dependiente del modo `LM/a.m`; la comparación con el APK original está delimitada en la sección 162.

### 204.5. Finalización: subcomando 3 y confirmación de versión

Para outer -74/subcommand **3**:
1. pone `La0/a.c=false`;
2. lee un signed int32 `completedVersion`;
3. convierte ese número a texto decimal y lo almacena mediante `LM/a.a0("ResVersion", decimal)`;
4. emite outer -74/subcommand **3** como confirmación;
5. reinicia/limpia temporizadores, overlays, bitmaps temporales y estructuras de escena que correspondan;
6. llama a `b0/l.X()` para reevaluar el estado del mundo/recursos;
7. emite también outer **-87 (0xA9)** vacío mediante `a0/b.G0()`, iniciando la comprobación/carga del bundle NRdata.

La confirmación -74/3 y la solicitud -87 son mensajes distintos y consecutivos: no convertir el final de la descarga de archivos individuales en una respuesta del bundle NRdata.

### 204.6. Payloads compactos del intercambio

| Dirección | Outer | Payload |
|---|---:|---|
| Cliente → servidor (usuario acepta Download) | -74 | signed byte 1 |
| Servidor → cliente (anuncia cantidad) | -74 | signed byte 1 + signed short total |
| Cliente → servidor (confirma preparación) | -74 | signed byte 2 |
| Servidor → cliente (archivo) | -74 | signed byte 2 + modified UTF path + signed int32 length + bytes |
| Servidor → cliente (finalización) | -74 | signed byte 3 + signed int32 version |
| Cliente → servidor (ack final) | -74 | signed byte 3 |
| Cliente → servidor (reconsulta bundle) | -87 | payload vacío |

Subcommand 0 entrante es el anuncio inicial de versión: signed byte 0 + signed int32 remoteVersion.

### 204.7. Guardas, límites y notas de compatibilidad

- Subcomandos observados: 0/1/2/3; conservar la dirección: 0 es server→client, 1 es bidireccional en fases distintas, 2 idem, 3 idem.
- El total es signed short; el tamaño de cada archivo es signed int32.
- El cliente conserva solo basename en caché, con prefijo `x{clientType}`; no recrea el path remoto.
- La lectura de archivos en esta ruta usa `readFully` en el build optimizado, a diferencia del helper `LM/a.O` usado por SmallImage.
- No inferir que `ResVersion` sea la misma versión de NRdata/NRmap/NRskill/NRitem; es un marcador separado y se negocia con outer -74.
- El resultado describe el flujo cliente/formatos; no prueba cómo el servidor descubre, enumera ni organiza los recursos en disco.

Fuentes: `smali/a0/a.smali` (`:sswitch_e`, outer -74); `smali/a0/b.smali` (`O(byte)`, `G0()`); `smali/b0/E.smali` (`e(ILjava/lang/Object;)`, `r()`, `f()`); `smali/M/a.smali` (`E(String)`, `O(LY/a;)`, `a0(String,String)`, `D(String,[B)`); `smali/h0/h.smali` (`c()`); `smali/f0/a.smali`. Evidencia REA #38 optimizado; no se ha probado la negociación contra un servidor real.


## 205. Outer -111 (0x91): el cliente observado siempre envía un catálogo vacío en su sincronización local (ampliación de sección 171; REA #38)

La sección 171 documentó el formato genérico del serializer `a0/b.S(Vector)` y el formato inbound del catálogo. El trazado de todos los callsites de `S(Vector)` y del método `b0/o.a()` permite precisar el comportamiento efectivo del cliente:

- `b0/o.a()` crea un `Vector` nuevo vacío al inicio.
- Si el archivo local `ImageSource` no existe, llama `a0/b.S(vector)` con ese vector vacío y retorna inmediatamente.
- Si existe, parsea el archivo local en `b0/o.d`, pero no añade esos registros al vector temporal que va a enviar; al final vuelve a llamar `S(vector)` con el mismo vector vacío.
- Los dos callsites observados de `a0/b.S(Vector)` pertenecen a esos dos caminos de `b0/o.a()`. No se encontraron otros callsites del serializer.

Por tanto, el intercambio efectivo del cliente es:
1. Recibe outer -111 con short count y registros UTF name + signed byte type.
2. Reemplaza `b0/o.c` por el catálogo recibido.
3. Carga, si existe, el catálogo previo `ImageSource` en `b0/o.d`.
4. Emite outer -111 con **short count = 0**; no envía nombres ni bytes type en esta salida.
5. Persiste el catálogo recibido de `b0/o.c` bajo `ImageSource2.5.0`.

Esto estrecha la interpretación del paquete vacío: es el comportamiento real de sincronización del cliente observado, pero el significado server-side (acuse, solicitud de reemplazo, señal de disponibilidad u otro) sigue sin demostrarse.

**Regla de implementación:** no llenar el vector outbound con `b0/o.d` por inferencia; el cliente actual envía cero entradas. Mantener asimetría: inbound acepta name+type, outbound serializa solo name y en los callsites observados no serializa ninguna entrada.

Fuentes: `smali/b0/o.smali` (`a()`, `b()`); `smali/a0/b.smali` (`S(Vector)`). Evidencia REA #38.


## 206. Tres rutas binarias de recursos especiales: outer -66, -32 y 11 (REA #38 optimizado)

**Punto común de framing:** los tres outer están en la familia de entrada con longitud exterior de 24 bits sesgada por +128 (sección 199). Sus longitudes internas no son equivalentes: cada paquete tiene su propio contenido y sus propios consumidores.

### 206.1. Outer -66 (0xBE): definición de efecto + imagen

**Petición cliente**
- Serializer: `a0/b.H(short)`.
- Payload: un único signed short con el ID de efecto.
- Callsite principal: constructor de `m/e`, que crea o recupera un `m/f` y lo registra en la colección global `m/e.z`.
- La ruta local comprueba `/x{clientType}/effectdata/{id}/data` y la imagen `/effectdata/{id}/img.png`. Para IDs 42–46 (0x2A–0x2E), la variable local de ruta se remapea a 106 (0x6A).
- Si el bloque local no existe, el constructor envía `H(short)`. Este método usa el `g0/b` actualmente seleccionado en el wrapper `a0/b`; a diferencia de `F(short)` del outer -32, no realiza por sí mismo una selección explícita u/t. El singleton wrapper se inicializa en el canal principal, aunque sus callers pueden seleccionar/alterar el objeto actual.
- Si el recurso local existe, `m/f` lo parsea por `c(path)` o `d(path)` según el rango del ID y carga la imagen. Las dos rutas de parser local no deben fusionarse sin conservar sus diferencias de layout.

**Respuesta servidor**
El dispatcher `a0/a.n` resuelve outer -66 en `:pswitch_4b`. El payload se lee así:
1. signed short `effectId`;
2. blob binario 1: signed int32 length + bytes, mediante `LM/a.O`;
3. signed byte `mode`;
4. blob binario 2: signed int32 length + bytes, mediante `LM/a.O`.

El blob 1 actualiza el parser de definición:
- si mode == 0, se envuelve en `ByteArrayInputStream/DataInputStream` y se pasa a `m/f.b(...)`;
- si mode != 0, se pasa a `m/f.e(mode,bytes)`.

El segundo blob se decodifica como imagen mediante `Ld0/a.a(bytes)` y se asigna a `m/f.a`. `m/f` conserva, entre otros campos, el atlas bitmap `a`, las regiones de sprite `b`, grupos/frames `c` y dimensiones `h/i`. Esta es una definición de efecto con su textura/atlas, no una SmallImage.

**Precaución de alias 42–46 → 106**
- El constructor asigna `m/f.f = originalEffectId` antes de remapear el ID local a 106.
- El request saliente usa el valor ya remapeado (106).
- El handler inbound llama `m/e.b(responseEffectId)`, que busca coincidencia exacta contra `m/f.f`.
- Por tanto, la ruta estática muestra una posible discordancia si el servidor responde con 106 y no existe un objeto registrado con `m/f.f == 106`. No afirmar que sea un bug reproducido: puede haber una respuesta con ID original u otra instancia registrada con 106. Falta verificar el ID devuelto en una sesión autorizada o en otra versión del cliente.

**Fragilidad de lectura:** `LM/a.O` lee int32 length y ejecuta una sola llamada `read(bytes)`; no garantiza llenar todo el buffer. Esto es un defecto/riesgo del lector cliente. Una implementación nueva debe leer el número exacto anunciado, no imitar esa lectura parcial.

### 206.2. Outer -32 (0xE0): imagen de fondo/recurso indexada por short

**Petición**
- Serializer: `a0/b.F(short)`.
- Payload: un único signed short con ID de recurso.
- Selección de canal: usa `g0/b.u` si `u.i()==true` y `u.f==false`; de lo contrario elige `g0/b.t`. Por tanto, este request prefiere explícitamente el canal auxiliar disponible.
- Callsite confirmado en el fondo del mapa: `h0/a` resuelve la definición `b0/J.a(short)`, busca `/mapBackGround/{resourceId}.png` o el asset alternativo `{mode}bgItem{resourceId}`; al faltar el recurso solicita `F(short)`.
- También hay callsites desde `a0/a`, `b0/D` y `b0/j` que usan el ID `h0/a.c` y la misma caché `h0/a.m`. Esto indica que -32 abastece la familia de imágenes indexadas por IDs de fondo/elemento compartida por varias rutas visuales; no limitarlo exclusivamente a un único renderer.

**Respuesta**
El dispatcher asigna outer -32 a `:pswitch_c`. El payload es:
1. signed short `resourceId`;
2. signed int32 `length`;
3. `length` bytes de imagen.

El cliente:
- intenta decodificar los bytes con `Ld0/a.a(bytes)`;
- almacena el bitmap en `h0/a.m`, usando la cadena decimal del ID como clave;
- si falla la decodificación, instala un bitmap placeholder para esa clave;
- si la decodificación tiene éxito y `clientType > 1`, persiste los bytes originales con clave privada `{clientType}bgItem{resourceId}`;
- llama `LM/a.d(shortId,bitmap)` para actualizar el registro/recurso correspondiente.

El handler usa una sola llamada `DataInputStream.read(bytes,0,length)`, no `readFully`. El servidor compatible debe enviar el bloque completo y no depender de ese comportamiento parcial del cliente.

### 206.3. Outer 11 (0x0B): actualización visual de definiciones compartidas por ID

**Petición cliente**
- Serializer: `a0/b.l0(int)`.
- Payload: el argumento convertido a signed short.
- Callers observados: `b0/a`, `b0/c`, `b0/d`, `b0/x`, `b0/u` y `b0/e`. En esos callsites el ID procede de `b0/u.C` o del índice de definición que usa el objeto visual.
- Los subtipos concretos de objeto establecen IDs 0x46 (70), 0x47 (71) y 0x48 (72); sus métodos cargan localmente `/effectdata/100/101/108/109` u otros assets asociados. Cuando falta el bloque visual, emiten `l0(C)`.
- `l0` escribe el short y usa el objeto de conexión actualmente almacenado en `a0/b.a`; no fuerza explícitamente el auxiliar como sí lo hace -32. En los callsites revisados, el wrapper se obtiene de `a0/b.D()`.

**Respuesta**
La recepción se maneja en el pre-switch de `a0/a.n`, en `:cond_161`. El payload es:
1. signed short `definitionId`;
2. signed byte `mode`;
3. blob de definición: int32 length + bytes, vía `LM/a.O`;
4. blob de imagen/atlas: int32 length + bytes, también vía `LM/a.O`.

El primer blob actualiza `b0/u.r0[definitionId].f`:
- mode == 0: parsea con `m/f.b(DataInputStream)`;
- mode != 0: parsea con `m/f.e(mode,bytes)`.

Después propaga las dimensiones de ese `m/f` (`h/i`) a los objetos activos cuyo `b0/u.C` coincide con `definitionId`:
- elementos de escena en `b0/l.G1`;
- entidades registradas en `b0/l.D1`, mediante `entity.F0`;
- entidad local controlada, mediante su `F0`.

El segundo blob se decodifica como bitmap y se almacena en `b0/u.r0[definitionId].f.a`. Así, el paquete actualiza el modelo visual compartido (estructura + atlas) y después refresca las dimensiones de todas las instancias activas de ese tipo.

**Diferencia con -66:** los dos handlers comparten el parser `m/f` y el patrón de dos blobs, pero la clave y el consumidor son distintos: -66 busca el `m/f` de la colección `m/e.z` por ID de efecto; 11 usa el índice `b0/u.r0[definitionId]` y propaga dimensiones a objetos/entidades activas. No mezclar sus IDs, tablas ni estados.

### 206.4. Límites comunes y compatibilidad

- Outer -66, -32 y 11 usan entrada de longitud exterior 24-bit especial; sus payloads internos empiezan con short ID o campos propios.
- -66 y 11 contienen dos blobs internos; -32 contiene un solo blob de imagen.
- Cada blob interno usa signed int32 length en los helpers observados.
- El cliente utiliza `LM/a.O` en estas rutas, que hace una sola lectura; un parser/servidor nuevo debe cumplir exactamente el length y evitar truncar datos.
- No asignar semánticas de gameplay al ID sin seguir su consumidor local.
- La selección de canal no es igual: -32 prefiere u con fallback a t; -66 y 11 usan el wrapper actual recibido por los serializers.

Fuentes: `smali/a0/a.smali` (`:pswitch_c`, `:pswitch_4b`, `:cond_161`); `smali/a0/b.smali` (`F(S)`, `H(S)`, `l0(I)`); `smali/m/e.smali` (creación/cache de efectos y alias 42–46); `smali/m/f.smali` (parsers `b`/`e`); `smali/h0/a.smali` (caché y renderer de fondos); `smali/b0/u.smali`, `smali/b0/a.smali`, `smali/b0/c.smali`, `smali/b0/d.smali`, `smali/b0/x.smali` (índices visuales y request 11). Evidencia REA #38 optimizado; cliente solamente.



## 207. Outer +12 (0x0C) y +66 (0x42): catálogo de objetos y solicitud de imagen por nombre (REA #38)

### 207.1. Outer +12 (0x0C): push de definiciones de objetos

En el dispatcher central `a0/a.n`, outer **+12 (0x0C)** entra en `:cond_160` y delega en `a0/a.z(packet)`. El método:
1. lee un signed byte `subcommand`;
2. si subcommand == 0, llama a `a0/a.h(DataInputStream,true)`;
3. captura excepciones sin emitir una petición de red desde este método.

El parser reutilizado `a0/a.h(...,true)` es el mismo parser de catálogo tipado usado por outer -28/subcmd 8:
- signed byte de versión;
- byte de tipo de contenido;
- ramas específicas que leen/crean definiciones y persisten raw data según formato en `NRitem0`, `NRitem1`, `NRitem100` y `NRitem101`, cuando corresponde;
- el tipo intermedio 2 sigue siendo una variante cuyo tratamiento completo no está semánticamente explicado.

Tras ejecutar `z(packet)`, el dispatcher limpia `h0/d.H`, llama a `b0/l.y0()` para reevaluar estado/carga de recursos y llama a `f0/a.j()` para refrescar UI/escena.

**Relación con outer -28/8:** ambos terminan llamando al mismo parser de catálogo de objetos, pero no son el mismo mensaje. -28/8 forma parte de la negociación de versiones y se solicita con outer 8 cuando el marcador local no coincide; +12 tiene su propio outer, subcomando 0 y refresco posterior. No se identificó un serializer outbound del cliente para outer +12 ni un disparador de solicitud; describirlo como actualización entrante observada, sin asegurar que el servidor sea el único emisor posible.

### 207.2. Outer +66 (0x42): solicitud y respuesta de imagen por nombre

**Corrección expresa de la versión anterior de esta sección:** +66 sí tiene emisor cliente y parser inbound. La rama `:cond_1bc` citada anteriormente no corresponde al outer 0x42; este paquete se enruta mediante el packed-switch que comienza en 0x3E y su índice 0x42 cae en `:pswitch_38`.

**Solicitud outbound**
- El emisor está en `m/l.b(String name, Lh0/f cache)`.
- Busca primero `name` en el diccionario de caché que recibe como segundo argumento.
- Si no existe, crea un `h0/e` nuevo y consulta el blob privado `{clientType}ImgByName_Erree{name}` mediante `LM/a.C`.
- Si el blob privado existe, el primer byte se copia a `h0/e.d` y el bloque completo se intenta decodificar con `Ld0/a.a(bytes)`.
- Si no hay bitmap válido, decrementa `h0/e.c`. Cuando el valor es <= 0 construye outer **+66 (0x42)** y escribe un único modified UTF `name`. Lo envía por el wrapper devuelto por `a0/b.D()`; esta ruta no selecciona explícitamente u.
- El objeto `h0/e` se conserva en caché incluso cuando la imagen falta. Como su contador queda en 0 o negativo, cada llamada posterior que siga encontrando `bitmap == null` vuelve a cumplir `c <= 0` y puede reemitir el request. No se observa un temporizador de backoff dentro de este método.

**Respuesta inbound**
- El packed-switch principal `a0/a.n` empieza en outer 0x3E; sus entradas 0x3E–0x42 se asignan a `:pswitch_3c` … `:pswitch_38`.
- La entrada 0x42 llama explícitamente a `a0/a.t(LY/a;)`.
- El payload se lee en este orden:
  1. modified UTF `name`;
  2. signed byte `type`;
  3. bloque binario `LM/a.O(packet)`, es decir signed int32 length + bytes;
- El handler decodifica el bloque con `Ld0/a.a(bytes)`; si falla, usa bitmap null.
- Finalmente llama `m/l.a(name, bitmap, type)`, que crea/reemplaza la entrada `h0/e` en la Hashtable estática `m/l.a`, fija el timestamp `b=0`, el byte `d=type` y el bitmap decodificado.

La respuesta se asocia por igualdad del nombre UTF, no por ID numérico. El handler de recepción actualiza la caché en memoria; no llama directamente a `LM/a.Y` para persistir el bloque recibido. La lectura posterior de la clave privada `{clientType}ImgByName_Erree{name}` existe, pero no prueba que esta respuesta concreta la escriba otro subsistema.

**Doble longitud:** el outer 0x42 está en la familia cuya longitud exterior entrante es de 24 bits sesgados por +128 (sección 199); dentro de ese payload, `LM/a.O` lee otra longitud signed int32 para los bytes de imagen. La salida cliente→servidor usa el framing exterior habitual de 16 bits en el writer observado.

### 207.3. Tabla de distinción de outer +12 y +66

| Outer | Dirección/formato | Efecto cliente demostrado |
|---:|---|---|
| +12 (0x0C) | Server→client: subcmd byte 0 + catálogo typed NRitem | Reutiliza `a0/a.h(...,true)`, persiste las variantes NRitem pertinentes y refresca recursos/UI. |
| +66 (0x42) | Client→server: modified UTF name | Solicita una imagen que falta en caché por su nombre lógico. |
| +66 (0x42) | Server→client: modified UTF name + signed byte type + int32 blob length + bytes | Decodifica la imagen y actualiza la entrada `h0/e` correspondiente en `m/l.a`. |

### 207.4. Límites y reglas de compatibilidad

- Para +12, el subcommand observado es 0; conservar la distinción con -28/subcmd8 aunque ambos llamen al mismo parser.
- Para +66 outbound, no añadir ID, byte de tipo ni longitud interna: el payload del request es solo un modified UTF name.
- Para +66 inbound, la respuesta debe repetir el mismo nombre, añadir el signed byte de tipo y después el bloque con length int32.
- No asumir que el byte `type` sea número de frames sin más prueba. El renderer divide ancho de bitmap por `h0/e.d` y usa ese resultado como cantidad de frames al construir `g0/a`; puede describirse como divisor/cantidad de subframes observada.
- La entrada recibida se guarda en el Hashtable del proceso; no está demostrado que la respuesta 0x42 se persista automáticamente a disco.
- El uso de `LM/a.O` tiene el riesgo de lectura parcial ya descrito; el servidor debe entregar el blob completo.
- El hecho de que el outer 0x42 use framing largo de entrada no cambia el esquema de contenido UTF+byte+blob ni el framing de salida.

Fuentes: `smali/m/l.smali` (`b(String,Lh0/f;)`, `a(String,Ld0/a;B)`); `smali/a0/a.smali` (`t(LY/a;)`, dispatcher `:pswitch_38`, tabla `:pswitch_data_3`, `x(LY/a;)`, `y(LY/a;)`); `smali/h0/e.smali`; `smali/M/a.smali` (`q(String)`); `smali/LM/a.smali` (`O`). Evidencia REA #38 optimizado; sin tráfico remoto capturado.

### 207.5. Callers que solicitan nombres de imagen conocidos

Se encontraron tres callsites directos del método `m/l.b(name,cache)`:
1. **Outer -30/subcommand 1, mode 1 — familia Skills:** para la entrada de habilidad que coincide por `Z/K.b`, toma el tipo local `Z/K.a.a` y el byte `resourceGroup` recibido, y solicita 20 nombres:
   `Skills_{skillType}_{resourceGroup}_{frame}`, con `frame=0..19`.
   Estos requests son lazy: cada nombre consulta primero el caché y solo emite 0x42 si no tiene bitmap local válido.
2. **Outer 24 (0x18), subcommand 2 — banners:** lee signed int32 `bannerKey`, signed byte `variant` y signed short `bannerIndex`; usa el nombre `banner_{bannerIndex}` con la misma caché y guarda además el string compuesto `{bannerIndex},{variant}` asociado a `bannerKey` en `f0/a.q0`. Así la UI puede resolver el dato de banner a su imagen nombrada.
3. **`M/a.q(String)` — lookup genérico de renderer:** delega también en `m/l.b(name,m/l.a)`; si ya existe bitmap, crea un `g0/a` usando ancho de imagen dividido por `h0/e.d` como número de frames (mínimo 1). Si falta bitmap, retorna null mientras la solicitud puede quedar emitida/pendiente.

Además del callsite genérico, se localizaron numerosos consumidores de `M/a.q` dentro de `Z/h` y `b0/e`, por lo que la ruta 0x42 no se limita a las imágenes de habilidades ni banners. No se asigna una categoría de juego a los nombres dinámicos construidos por esos consumidores hasta seguir cada uno de sus formatos.

Fuentes: `smali/a0/a.smali` (`x`, `y`); `smali/M/a.smali` (`q`); `smali/m/l.smali`; `smali/h0/e.smali`. Evidencia REA #38.


## 208. Outer +42 decimal (0x2A): formulario “Cập nhật thông tin” y respuesta de un byte (REA #38)

**Distinción de IDs:** +42 decimal es **0x2A**. No es outer +66 decimal (**0x42**) de imágenes por nombre, documentado en sección 207. Comparten únicamente que sus representaciones hexadecimales contienen los dígitos 4/2; son códigos distintos.

### 208.1. Pantalla y campos que el cliente conserva

El predespachador `M/a.V` reconoce outer **+42 (0x2A)** antes del dispatcher principal. Su respuesta tiene un único signed byte; si `f0/a.f0` todavía es null, construye `b0/B(byte)`, guarda la instancia global y finalmente llama a `b0/B.f()`.

El constructor `b0/B(byte)` prepara una pantalla cuyo encabezado visible en el método de dibujo es el literal vietnamita **“Cập nhật thông tin”** (“Actualizar información”). Conserva cinco controles `h0/i` como campos de instancia:

| Campo local | Etiqueta configurada en el cliente | Orden del control en la pantalla |
|---|---|---:|
| `l` | “Số điện thoại” (número de teléfono) | 1 |
| `h` | “Họ và tên” (nombre completo) | 2 |
| `i` | “Ngày sinh” (día de nacimiento) | 3 |
| `j` | “Tháng sinh” (mes de nacimiento) | 4 |
| `k` | “Năm sinh” (año de nacimiento) | 5 |

El constructor también instancia temporalmente cuatro controles con etiquetas de dirección, documento nacional/pasaporte, fecha de expedición y lugar de expedición, pero esos objetos locales no se guardan en campos de `b0/B` ni se dibujan en `b0/B.d(La0/b)`. No asumir que sean campos activos del formulario ni que su contenido llegue al servidor.

### 208.2. Byte de respuesta y ciclo de presentación

La rama de `M/a.V` para `packet.a == 0x2A`:
1. llama a `Lf0/a.j()` para actualizar/cerrar el estado previo;
2. limpia flags locales `h0/d.C` y `b0/e.c5`;
3. lee un signed byte `mode`;
4. si `f0/a.f0` es null, crea `new b0/B(mode)` y almacena esa instancia;
5. llama a `f0/a.f0.f()`.

`b0/B.f()` prepara el overlay/pantalla, aplica estado de foco/habilitación a los controles y llama al `f()` de la superclase. No lee más bytes del paquete, no emite un acuse adicional y no serializa ningún campo de vuelta en esta rama.

El constructor usa `mode == 1` para precargar textos de ejemplo en sus controles (p. ej. número, nombre, día/mes/año, dirección y campos de documento). Ese modo cambia valores iniciales locales del formulario; no debe interpretarse como un booleano genérico de “éxito” sin evidencia adicional.

### 208.3. Envío del formulario: outer +42 con nueve modified UTF

El callback de formulario `b0/B.e(callback,object)`, rama **0x7D8**, comprueba que los cinco controles persistentes `h/i/j/k/l` no estén vacíos. Después ejecuta validación adicional sobre `h.g`:
- cuando `Z/Y.r5 == 2`, exige que el texto contenga tanto `@` como `.`;
- en la otra rama, intenta parsearlo como long y revisa longitud de 8–12 caracteres y prefijo `0` o `84`.

**Observación no resuelta:** el control `h` tiene etiqueta visible “Họ và tên” (nombre completo), pero esta validación lo trata como dirección de correo o número telefónico según `r5`. El control `l` está etiquetado como número de teléfono y solo aparece en la comprobación de no vacío del fragmento inspeccionado. Mantener documentada esta discordancia; no intercambiar campos basándose en lo que parezca más lógico.

Si las validaciones pasan, construye outer **+42 (0x2A)** y ejecuta nueve llamadas `DataOutputStream.writeUTF`, en este orden:

| Posición | Origen | Valor transmitido |
|---:|---|---|
| 1 | `i.g` | Día de nacimiento |
| 2 | `h.g` | Texto del campo “Họ và tên” |
| 3 | `k.g` | Año de nacimiento |
| 4 | literal | cadena vacía |
| 5 | literal | cadena vacía |
| 6 | literal | cadena vacía |
| 7 | literal | cadena vacía |
| 8 | `j.g` | Mes de nacimiento |
| 9 | `l.g` | Texto del campo “Số điện thoại” |

No se escriben subcomando, count, valores numéricos ni identificador de entidad. Las nueve posiciones son modified UTF; incluso las cuatro posiciones vacías serializan su longitud UTF correspondiente.

### 208.4. Par request/response y lo que no demuestra

- **Client→server +42:** nueve modified UTF en el orden de 208.3.
- **Server→client +42:** exactamente un signed byte `mode`, interpretado por el constructor/reutilización de la pantalla.
- No se observó una confirmación estructurada con status, mensaje de error o eco de los nueve campos en esta ruta.
- La respuesta reinicia/prepara la pantalla de actualización; no equivale por sí sola a un “guardado exitoso”.
- El cliente envía este paquete por el wrapper obtenido de `a0/b.D()`, sin forzar explícitamente el canal auxiliar. No inferir que siempre sale por t si el wrapper global puede cambiar el destino.
- En el inventario de emisores estáticos revisado, `b0/B.e` es el único constructor encontrado para outer +42 decimal. No se descarta una vía dinámica fuera de ese patrón.

Fuentes: `smali/b0/B.smali` (constructor, `d(La0/b)`, `e(ILjava/lang/Object;)`, `f()`); `smali/M/a.smali` (`V(LY/a;)`, rama 0x2A); `smali/h0/i.smali`. Evidencia REA #38; no se ha observado una sesión real del formulario.


## 209. Outer -85 (0xAB): desafío de selección de caracteres tipo CAPTCHA (REA #38)

**Identificación de la interfaz:** el cliente carga la textura local literal /mainImage/myTexture2dmobCapcha.png. La rama de interacción dibuja además el bitmap recibido como parte del mismo panel, trabaja sobre una cadena de caracteres y envía el carácter de la posición tocada. Esto permite clasificar la experiencia del cliente como una pantalla CAPTCHA/selección de caracteres; el algoritmo que el servidor usa para validar la respuesta sigue sin conocerse.

### 209.1. Respuesta entrante: tres modos

Outer -85 (0xAB) entra por el packed-switch principal de a0/a.n con base -0x58; el ID -0x55 cae en :pswitch_22.

El handler lee primero un signed byte mode:

**mode 0 — cargar/reiniciar el reto**
1. lee un unsigned short imageLength;
2. reserva byte[imageLength] y hace una sola llamada DataInputStream.read(bytes,0,imageLength);
3. decodifica el bloque con Ld0/a.a(bytes) y lo guarda en b0/l.j3;
4. asigna b0/l.r0 = "-----";
5. lee un modified UTF text y lo guarda en b0/l.l0;
6. crea b0/l.q0 como int array con longitud igual a text.length();
7. crea un nuevo helper b0/l.v = new b0/u();
8. limpia el control actual h0/k.c.

El tamaño binario de imagen usa unsigned short, no int32. La lectura hace un solo read y no comprueba que se hayan recibido todos los bytes; un servidor compatible debe suministrar el bloque completo.

**mode 1 — cambiar estado visual**
- establece Z/w.m = true;
- no lee campos adicionales.

**mode 2 — cerrar/continuar el panel**
- establece Z/w.h = true;
- restaura h0/k.c con la referencia de control b0/l.j;
- no lee campos adicionales.

No se observa un string de resultado, código de error o contador de intentos en los modos 1/2.

### 209.2. Renderizado del reto

Z/w carga estáticamente la textura local /mainImage/myTexture2dmobCapcha.png. En b0/l.m0(La0/b):
- se dibuja el bitmap dinámico b0/l.j3;
- se dibuja la textura Z/w.a;
- se muestra el string de interacción b0/l.r0;
- el booleano Z/w.m altera la animación/posición del panel y se vuelve a poner false después de cinco incrementos de su contador;
- el booleano Z/w.h activa un efecto temporal, limpia b0/l.v y desplaza el panel fuera de la zona visible.

El texto recibido en l0 se utiliza para determinar el número/posición de las celdas de caracteres; q0 guarda el estado de selección por índice.

### 209.3. Selección táctil y request outbound

El método b0/l.Q0() procesa la entrada táctil. Cuando:
- el panel de caracteres tiene un b0/l.v activo;
- el puntero está dentro de la región calculada a partir de l0.length() y del ancho de celda;
- las banderas de toque f0/a.B y f0/a.C están activas;
- el índice calculado coincide con la celda seleccionada;

el cliente actualiza el estado de q0, reorganiza el texto temporal r0 y crea outer -85 (0xAB).

El único campo del payload outbound se escribe con DataOutputStream.writeChar(l0.charAt(index)). Esto representa un **UTF-16 code unit de dos bytes big-endian**, no:
- un byte del alfabeto;
- modified UTF;
- un int32 con el índice;
- la cadena completa l0.

No hay un byte de modo ni un identificador de celda en el request. El carácter elegido identifica la respuesta que el cliente transmite.

### 209.4. Ciclo request/response reconstruido

| Dirección | Outer | Payload |
|---|---:|---|
| Servidor → cliente: nuevo reto | -85 | signed byte 0 + unsigned short imageLength + image bytes + modified UTF text |
| Cliente → servidor: selección de carácter | -85 | un UTF-16 code unit vía writeChar |
| Servidor → cliente: transición visual 1 | -85 | signed byte 1 |
| Servidor → cliente: transición visual 2 | -85 | signed byte 2 |

El cliente demuestra que el servidor puede reemplazar la imagen/texto del reto y que el cliente devuelve caracteres individuales. No se puede afirmar desde este código si mode 1 representa acierto, intento aceptado, animación intermedia u otra transición. Mode 2 lleva al panel de vuelta al control anterior, pero tampoco contiene un campo de éxito.

### 209.5. Límites y compatibilidad

- Mantener imageLength como unsigned short para mode 0.
- El campo de texto es modified UTF y se conserva tal cual en l0.
- El request outbound es exactamente dos bytes de writeChar; no enviar el índice.
- Los modos 1 y 2 no tienen payload adicional.
- No suponer que la respuesta de modo 1/2 confirma por sí sola validación positiva/negativa.
- La textura local identifica explícitamente esta UI como captcha, pero el criterio, la generación del reto y la política de intentos son server-side desconocidos.

Fuentes: smali/a0/a.smali (:pswitch_22); smali/b0/l.smali (Q0(), m0(La0/b), campos j3/l0/q0/r0/v); smali/Z/w.smali (textura y estados). Evidencia REA #38; no hay validación real de servidor capturada.


## 210. Chat general +44 (0x2C) y mensaje directo -72 (0xB8) desde el widget de texto (REA #38)

### 210.1. Ruta de entrada y callback

b0/l implementa la interfaz b0/m. El widget h0/b, al confirmar la entrada de texto, obtiene:
- el texto de h0/i.g;
- el modo/etiqueta de la ventana de entrada h0/b.k;

y llama a b0/m.b(text,label). Antes de entregar el callback, h0/b aplica un intervalo mínimo de 1000 ms desde su último envío. El callback b0/l.b(String,String) desactiva el estado local de edición h0/b.b.

### 210.2. Chat directo: outer -72 (0xB8)

Si label coincide exactamente con Z/Y.G2, cuyo literal observado en esta localización es “Chat dengan pemain” (“Chat con jugador”):
1. lee el identificador objetivo de b0/l.F2.o;
2. compara ese ID con el ID de la entidad local b0/e.a0().y;
3. si son iguales, retorna sin enviar;
4. si son distintos, llama a a0/b.j(targetId,text).

El serializer a0/b.j(int,String) construye outer -72 (0xB8) y escribe:
1. signed int32 targetId;
2. modified UTF text.

No incluye subcomando, count o ID de emisor; el target viaja antes del texto.

### 210.3. Chat no directo: outer +44 (0x2C)

Cuando la etiqueta no es Z/Y.G2:
- si el texto es la cadena vacía, no envía;
- en otro caso construye outer +44 (0x2C) y escribe un único modified UTF text;
- lo envía por el objeto de conexión que el wrapper a0/b.D() tenga seleccionado.

No hay target ID, channel byte, timestamp ni contador adicional en este serializer. Por su callback y por la distinción con “Chat dengan pemain”, esta es la ruta de texto general/no-directo del widget.

### 210.4. Relación con pingABCD

El literal pingABCD se procesa antes de la serialización normal:
- llama a los probes vacíos -120 y -121;
- invierte b0/l.c4;
- **no retorna**; el mismo texto sigue hacia el serializer +44 si la etiqueta de entrada no era la de chat directo.

Esto corrige y amplía la sección 197: el usuario no solo activa el modo de diagnóstico, también manda literalmente pingABCD como mensaje ordinario por +44. Si la etiqueta sí es chat directo, la rama privada retorna antes y no ejecuta este caso de diagnóstico.

Las cadenas icon y big se comparan en la ruta normal y consultan la tabla estática b0/C.a, pero en el bloque observado no cambian el outer ni agregan payload: terminan igualmente en +44 con el texto original.

### 210.5. Recepción y límites

**Corrección por auditoría del sparse-switch de a0/a.n:** sí existe una rama inbound para outer +44 (0x2C), descrita con detalle en la sección 214. El cliente recibe int32 entityId + modified UTF text y lo añade al sistema de burbujas de la entidad emisora. No se encontró una rama inbound para outer -72 (0xB8) en los dispatchers revisados; el formato de entrega de mensajes privados sigue sin confirmarse.

### 210.6. Reglas para un parser compatible

- +44: un modified UTF, sin target.
- -72: int32 target + modified UTF, en ese orden.
- Mantener el guard de no enviarse un mensaje directo al ID local.
- Respetar el throttling de 1000 ms del widget si se replica el comportamiento de UI.
- No confundir el literal de depuración pingABCD con un opcode ni con un mensaje recibido.

Fuentes: smali/b0/m.smali (interfaz); smali/h0/b.smali (callback y throttle); smali/b0/l.smali (b(String,String)); smali/a0/b.smali (j(int,String)). Evidencia REA #38.


## 211. Tres salidas del ciclo de escena/movimiento: outer -39, -114 y -78 (REA #38)

### 211.1. Outer -39 (0xD9): señal vacía al activar el screen de mundo

b0/l.f() es el override de entrada del screen de mundo:
- recorre m/a.z y, si encuentra registros de efecto con campo q == 0 o q == 12, solicita la parada del reproductor multimedia asociado;
- limpia los flags h0/d.C y b0/e.c5;
- si b0/l.U0 == false, construye outer -39 (0xD9) sin payload y lo envía mediante el wrapper actual a0/b.D();
- configura estados de los objetos de control E2/F2, pone V0=true, restablece U0=false y finalmente llama a h0/k.f() mediante invoke-super, que activa esta pantalla.

El método se invoca después de la carga de mundo/mapa (incluida la ruta outer -28/subcmd10), y desde callbacks de transición de las clases b0/g y b0/v. La señal -39 está por tanto acoplada a la activación/reentrada del screen de mundo, no a un paquete con contenido de mapa.

No aparece parser de entrada para -39 en M/a.V ni a0/a.n. El significado remoto —si sirve como notificación de cambio de pantalla, estado de sesión o alguna otra cosa— no se puede establecer solo desde el cliente.

### 211.2. Outer -114 (0x8E): probe vacío condicionado al estado de escena

b0/l.g() se invoca desde varios ciclos de actualización/render del juego (b0/A, b0/g, b0/v, b0/i). Una de sus ramas envía outer -114 (0x8E) vacío únicamente cuando se cumplen todas estas guardas:

1. b0/l.a3 == true;
2. el contador global de frame f0/a.M es múltiplo de 20 (la rama temprana de g());
3. b0/l.b3 == true y b0/l.c3 == false;
4. el estado b0/e.w de la entidad local no es 14 ni 5;
5. b0/e.Y0 == false, b0/e.H2 == false y b0/e.X() == false;
6. existe al menos un objeto de escena en b0/l.G1 cuyo campo b0/u.n no es 0 ni 1;
7. ningún slot no-null del array de objetos local b0/e.t0 tiene definición Z/q.b == 6;
8. además, f0/a.M % 150 == 0.

El paquete no incluye entity ID, contador, subcomando, coordenadas ni valor temporal. La única relación demostrada es que se emite desde el update del screen bajo una conjunción estrecha de flags/estado de entidad/escena/inventario.

El flag b3 se puede fijar desde la rama de predespacho inbound -116, que lee un signed byte y lo convierte a booleano (true solo si vale 1). El flag c3 es limpiado por a0/a.f(byte); los significados funcionales completos de ambos siguen abiertos.

No se encontró un receiver de outer -114 en M/a.V ni en el switch principal a0/a.n. Describirlo como probe/control outbound del cliente, sin inventar un keep-alive genérico ni una respuesta server-side.

### 211.3. Outer -78 (0xB2): segundos transcurridos por cada 100 paquetes de movimiento -7

El serializer de movimiento a0/b.i() construye outer -7, guarda la posición enviada y, después de encolar el paquete, incrementa b0/l.M1.

Dentro del update b0/l.g():
- cuando M1 == 1, guarda System.currentTimeMillis() en b0/l.d3;
- cuando M1 == 100, reinicia M1=0, calcula currentTimeMillis() - d3, convierte el intervalo a segundos enteros y construye outer -78 (0xB2);
- el payload de -78 es un único signed int32 con el número de segundos calculado.

Por tanto, -78 reporta un intervalo temporal asociado a un lote de 100 paquetes de movimiento -7 enviados. No transporta la velocidad del jugador, las coordenadas ni los 100 paquetes; el propio contador M1 y el timestamp d3 se mantienen localmente.

No se encontró handler inbound para -78 en M/a.V ni a0/a.n. El objetivo server-side del informe temporal sigue sin estar probado.

### 211.4. Resumen y cautelas

| Outer | Dirección | Payload | Disparador cliente |
|---:|---|---|---|
| -39 (0xD9) | Cliente → servidor | vacío | entrada/reentrada del screen de mundo, salvo guard U0 |
| -114 (0x8E) | Cliente → servidor | vacío | estado de escena condicionado y contador de frame |
| -78 (0xB2) | Cliente → servidor | signed int32 segundos | al alcanzar 100 paquetes -7 |

Los tres son independientes. No comparten payload, temporizador ni respuesta identificada. No se debe clasificar ninguno como keep-alive global sin evidencia adicional.

Fuentes: smali/b0/l.smali (f(), g()); smali/a0/b.smali (i()); smali/a0/a.smali (f(B), dispatch -85); smali/M/a.smali (handler de flag -116 y tabla de predespacho); smali/b0/A.smali, b0/g.smali, b0/v.smali, b0/i.smali (callers de ciclo). Evidencia REA #38.


## 212. Segundo formato outbound de outer -45: subcomando 20 desde selección de Z/K (11 bytes; REA #38)

**Corrección de alcance:** las secciones 191–192 inventarían exhaustivamente los 19 callsites del serializer a0/b.C0(byte) (outer -45 con un solo byte), pero ese inventario no cubría todos los mensajes que construyen LY/a(-45) directamente. b0/l.y(Z/K) es otro emisor real de outer -45 y produce una estructura completamente distinta.

### 212.1. Guards de entrada y opción seleccionada

Al entrar en b0/l.y(Z/K):
1. retorna si b0/e.A2 == true;
2. retorna si b0/l.S() indica que la acción no debe ejecutarse en el estado actual;
3. lee b0/e.q0.c y requiere que sea mayor que 1;
4. asigna la opción recibida a b0/e.p0 antes de evaluar las ramas siguientes.

La opción Z/K contiene a:Z/N; su identificador/type byte es Z/K.a.a. El predicado Z/N.a() devuelve true solo cuando Z/N.e == 4. Ese valor de categoría es el que habilita la emisión directa -45/subcmd20 descrita aquí; no se debe generalizar a todas las opciones de la barra.

### 212.2. Rama de cambio entre opciones: outer 0x22 separado

Antes de la rama subcmd20, si b0/l.k0 (opción previamente seleccionada en la interfaz) no es la misma referencia Z/K que p1 y k0 no es null:
- envía a0/b.r0(typeId), es decir outer +34 decimal (0x22), payload signed short;
- limpia estado local mediante B0();
- guarda la nueva opción en k0;
- reinicia j0=-1 y b0/l.P=0;
- retorna sin enviar el outer -45 de esta llamada.

Esto separa el anuncio de selección 0x22 de la orden de acción -45/20. No afirmar que los dos mensajes se envían siempre juntos.

### 212.3. Condición exacta para emitir outer -45/subcmd20

Cuando no se toma el retorno anterior, el método comprueba:
- que b0/e.p0 no sea null;
- que b0/e.p0.a.a() devuelva true, equivalente a Z/N.e == 4.

Entonces construye LY/a con outer -45 (0xD3) y escribe exactamente estos campos, en orden:

| Offset | Campo | Tipo wire | Fuente |
|---:|---|---|---|
| 0 | subcommand = 20 (0x14) | signed byte | literal 0x14 |
| 1 | selectedType | signed byte | p1.a.a (Z/N.a) |
| 2–3 | playerX | signed short | b0/e.p |
| 4–5 | playerY | signed short | b0/e.q |
| 6 | actorState | signed byte | b0/e.x, convertido a byte |
| 7–8 | targetX | signed short | objeto/entidad destino si disponible; si no, -1 |
| 9–10 | targetY | signed short | objeto/entidad destino si disponible; si no, -1 |

**Longitud total del payload: 11 bytes.** No contiene entityId int32, descriptorIndex short ni lista de objetivos.

### 212.4. Resolución de las coordenadas destino

La pareja targetX/targetY comienza en -1/-1.

1. Si el objeto objetivo actual b0/e.E0 existe, usa:
   - targetX = (short) E0.j;
   - targetY = (short) E0.k.
2. Si la entidad objetivo b0/e.I0 también existe y las banderas U2 y V2 de esa entidad son ambas false, sobrescribe la pareja anterior con:
   - targetX = (short) I0.p;
   - targetY = (short) I0.q.

Por tanto, la prioridad final es: entidad I0 válida sobre objeto E0; E0 solo si no hay una I0 aceptada; -1/-1 si ninguno puede proporcionar coordenadas.

Los valores de las coordenadas se convierten a signed short en el serializer. Preservar ese truncamiento/casting del cliente.

### 212.5. Callers: entrada táctil, selección periódica y revalidación de estado

Los cuatro callsites directos de b0/l.y(Z/K) están en la propia clase b0/l:

- **Q0() — control táctil:** después de calcular la ranura tocada de W2, obtiene la opción Z/K y llama a y() si la entrada no es null. Es el camino de selección por toque.
- **g() — ciclo de actualización:** escoge candidatos entre los arrays de opciones W2 o V2, usando campos/costes y el estado del jugador para elegir una entrada; luego llama a y() y actualiza el objetivo mediante w(E0). Es una ruta de selección/revisión automática del estado, no un evento de toque directo.
- **x(boolean) — revalidación de acción/objetivo:** en la rama donde la opción actualmente almacenada en b0/e.p0 está presente y su tipo satisface el predicado Z/N.e==4, llama de nuevo a y(p0). Este método es llamado por cambios del objetivo y por varios controles/estados del screen.
- Los callsites de g() pueden converger desde más de una rama de selección interna; siguen siendo el mismo método emisor y no agregan campos wire.

La ejecución de y() no significa automáticamente que se envíe -45: primero se aplican sus guards; además, la rama de cambio de referencia puede emitir 0x22 y retornar antes de la rama -45/20.

### 212.6. Diferencia crítica con los otros dos formatos de outer -45

Outer -45 tiene al menos tres esquemas cliente→servidor probados:

1. **a0/b.C0(byte)** (secciones 191–192): solo un byte de payload; 19 callsites conocidos y códigos {0,1,2,3,4,6,7,8,9,10}.
2. **b0/l.y(Z/K)** (esta sección): 11 bytes; byte 20, type byte, player coordinates, actor state y target coordinates.
3. **Handler inbound a0/a.n** (secciones 190/193/195): server→client comienza con byte subcommand + int32 entityId + short descriptorIndex y después lee el tail que corresponda.

No son intercambiables. En particular, el paquete outbound de 11 bytes de esta sección no empieza con entityId int32 ni short descriptorIndex. El handler inbound de subcmd20 tampoco debe reutilizarse como parser simétrico del request que emite b0/l.y().

### 212.7. Estado local tras el envío

Cuando termina el intento de envío (incluido el catch de excepción del serializer):
- llama B0() para limpiar el estado de selección/control;
- asigna la opción recibida a b0/l.k0;
- establece b0/l.j0=-1;
- reinicia b0/l.P=0.

El método no espera una respuesta explícita ni conserva un ID de solicitud. La respuesta remota, si la hay, tendría que entrar por otra rama/paquete ya existente; no se identifica una correspondencia exclusiva con este emisor.

Fuentes: smali/b0/l.smali (y(Z/K), Q0, g, x); smali/Z/N.smali (a()); smali/b0/e.smali (campos p/q/x, E0/I0, p0); smali/a0/b.smali (r0(I), C0(B)). Evidencia REA #38 optimizado; sin captura de sesión real.


## 213. Outer -7 (0xF9): confirmación bidireccional del movimiento y asimetría de payload (REA #37/#38)

**Objetivo:** contrastar en REA #38 el emisor cliente→servidor que se había descrito en la sección 97 y ponerlo en paralelo con el receptor servidor→cliente de la sección 78. Los archivos relevantes de #37 y #38 (a0/b.smali, a0/a.smali, b0/e.smali, b0/l.smali, b0/J.smali) tienen SHA-256 idéntico entre ambas ejecuciones. Esto confirma la coincidencia del código optimizado; no equivale a contraste contra el APK original.

### 213.1. Cliente → servidor: serializador a0/b.i()

El método crea outer **-7 (0xF9)** y solo intenta enviarlo cuando se cumplen todas estas condiciones:

- b0/e.a5 == false;
- la posición local actual (p,q) difiere de la última posición transmitida (D1,E1) en al menos un eje;
- La0/a.d == false;
- la bandera de estado b0/e.e == false;
- q > 0;
- b0/e.M3 == false.

Antes de escribir el payload, copia el p y q actuales a D1 y E1. Luego serializa:

| Orden | Campo | Tipo | Regla |
|---:|---|---|---|
| 1 | Indicador de celda | signed byte | 1 si b0/J.o(p/24,q/24) == 0; 0 en otro caso |
| 2 | X local | signed short | b0/e.p |
| 3 | Y local | signed short opcional | Solo se escribe si el delta vertical calculado al entrar al método era distinto de cero |

La condición de Y se basa en el delta calculado **antes** de actualizar D1/E1; no se debe recalcular comparándolo contra el valor recién copiado. El primer byte depende de que el valor entero de flags de la celda sea exactamente cero. No se asigna significado de “caminable”, “seguro” o “bloqueado” a ese byte sin más evidencia.

El wrapper a0/b.D() mantiene a0/b.a apuntando a g0/b.t, el canal TCP primario. Por tanto, este emisor concreto de movimiento usa el canal primario; no se debe inferir el canal a partir de otros wrappers de recursos que prefieren u.

Después de encolar el mensaje incrementa b0/l.M1. La captura estática muestra que D1/E1 ya se actualizaron antes del intento de escritura/envío y que el catch no los restaura. Si ocurre una excepción antes de que el mensaje quede encolado, podría quedar suprimido un reintento para la misma posición hasta que cambie p/q; esto es un riesgo estático, no un fallo reproducido.

### 213.2. Servidor → cliente: mismo outer, estructura distinta

El handler entrante de a0/a.n(Y/a) para outer -7 busca primero un entityId signed int32 en b0/l.D1. Si encuentra la entidad, lee dos signed shorts y llama entity.Z(x,y,0). Si no encuentra la entidad, la rama termina sin consumir esos dos shorts.

Así, las dos direcciones usan el mismo outer ID, pero no comparten esquema:

| Dirección | Outer | Payload observado |
|---|---:|---|
| Cliente → servidor | -7 | byte indicador + X short + Y short condicional |
| Servidor → cliente | -7 | entityId int32 + X short + Y short |

No es un eco ni una serialización simétrica. Un parser debe seleccionar el esquema por dirección y conservar la búsqueda previa a la lectura de coordenadas en la ruta entrante.

### 213.3. Relación con el movimiento local y límites

- a0/b.i() transmite la posición del singleton local; la recepción -7 actualiza una entidad del registro remoto b0/l.D1.
- Ambos caminos convergen en el modelo de coordenadas de entidades, pero no comparten payload ni lookup.
- El byte de celda se calcula con coordenadas de píxel divididas por 24, usando la tabla b0/J.h; el significado semántico de su valor sigue abierto.
- Los umbrales de interpolación/salto de entity.Z(x,y,0) pertenecen al cliente. No son límites de mapa ni reglas anti-cheat demostradas.
- El contador M1 se incrementa tras el envío de movimiento y alimenta el informe temporal outer -78 descrito en la sección 211; no forma parte del payload -7.

**Fuentes:** smali/a0/b.smali (D(), i()); smali/a0/a.smali (dispatcher n(Y/a), rama inbound -7); smali/b0/e.smali (campos p/q/D1/E1, método Z(III)); smali/b0/J.smali (o(II)); smali/b0/l.smali (contador M1 y callsites). Evidencia REA #37 y #38 optimizados; los cinco archivos relevantes coinciden byte por byte entre ambos árboles. Sin tráfico real capturado ni contraste con el APK original.


## 214. Corrección del chat entrante: outer +44 (0x2C) lleva entityId + texto (REA #37/#38)

**Motivo de la corrección:** una auditoría posterior del sparse-switch al final de a0/a.n detectó una rama explícita para el valor hexadecimal 0x2C. La sección 210 había descrito correctamente el emisor outbound, pero su afirmación de que no había receptor inbound para +44 era incompleta.

### 214.1. Cliente → servidor: envío general

El serializer a0/b.m(String) construye outer +44 (0x2C) y escribe un único modified UTF con el texto. No incluye entityId, canal, timestamp ni subcomando en el payload inspeccionado.

### 214.2. Servidor → cliente: entrega del mensaje

En a0/a.n(Y/a), la rama sparse-switch para +44 lee, en este orden:

1. signed int32 entityId;
2. modified UTF text.

Después compara entityId con el ID de la entidad local b0/e.a0().y:
- si coincide, usa la entidad singleton local;
- si no coincide, busca la entidad en el registro activo mediante b0/l.D(entityId);
- si no encuentra entidad, cierra/libera el mensaje y retorna sin mostrarlo;
- si encuentra entidad, llama entity.m(text).

Por tanto, el paquete entrante identifica al **emisor** por entityId; el texto no se asocia a un destinatario en el cliente mediante este payload.

### 214.3. Destino visual: burbuja asociada a la entidad emisora

b0/e.m(String) crea Z/j en entity.n si todavía no existe y llama Z/j.a(text,0,null,false). Z/j mantiene una colección de mensajes B0/p, elimina el más antiguo cuando el tamaño previo supera 10 y agrega el nuevo. Su método de dibujo Z/j.c(...) representa el contenido junto a la entidad, usando además la textura local /mainImage/myTexture2dgocnhon.png.

Esto confirma que +44 inbound alimenta el sistema de texto/burbuja ligado a la entidad que envió el mensaje. No es simplemente el mismo payload que el outbound reflejado: el servidor añade el entityId del emisor.

### 214.4. Qué pasa con el mensaje directo -72 (0xB8)

El emisor outbound -72 sigue confirmado como int32 targetId + modified UTF text. No se encontró un branch de recepción -72 en el sparse-switch a0/a.n ni en el dispatcher M/a.V inspeccionado. No se puede concluir que no exista entrega privada: el servidor podría entregarla por +44 o por otro outer ID, pero el código del cliente inspeccionado no permite decidirlo.

### 214.5. Esquemas por dirección y cautelas

| Dirección | Outer | Payload |
|---|---:|---|
| Cliente → servidor, general | +44 | modified UTF text |
| Servidor → cliente, mensaje asociado a entidad | +44 | signed int32 entityId + modified UTF text |
| Cliente → servidor, directo | -72 | signed int32 targetId + modified UTF text |
| Servidor → cliente, directo | no identificado | pendiente |

No asumir simetría por compartir outer +44. Mantener el ID entrante como identidad de emisor, no como target. La entrega privada permanece sin resolver.

**Fuentes:** smali/a0/a.smali (sparse-switch 0x2C y rama :cond_1a9); smali/a0/b.smali (m(String), j(int,String)); smali/b0/e.smali (m(String), entidad local); smali/b0/l.smali (D(int)); smali/Z/j.smali (a(String,int,b0/e,boolean), c(La0/b,III)); smali/b0/p.smali. Evidencia REA #37/#38 optimizados; sin tráfico real capturado ni contraste con APK original.


## 215. Outer +45 decimal (0x2D): actualización de progreso de un objeto G1 y texto flotante (REA #37/#38)

**Distinción:** este es outer **+45 decimal (0x2D)**. No es outer **-45 (0xD3)**, la familia de acciones/estados documentada en las secciones 190–195 y 212.

### 215.1. Parser entrante y formato condicional

El sparse-switch de a0/a.n(Y/a) contiene una rama explícita para +45 (0x2D). El handler:

1. lee un unsigned byte index;
2. intenta resolver b0/l.G1.elementAt(index) como b0/u;
3. si la búsqueda falla (por ejemplo, índice fuera de rango), convierte el resultado en null;
4. solo si obtuvo un objeto válido, lee un signed int64;
5. asigna ese long únicamente a b0/u.h; b0/u.i permanece como denominador/valor base independiente;
6. llama b0/u.E();
7. crea un texto flotante con b0/l.J0(Z/Y.v2, object.j, object.k-object.u, -2, 4).

**Importante:** la lectura del int64 es condicional al éxito de la resolución del índice. Preservar esta estructura del parser; no describirlo como un payload fijo de nueve bytes en todas las ramas.

### 215.2. Efecto del long recibido

b0/u.E() calcula:

f0 = (int) ((h * 100) / i)

Es una división entera, con truncamiento. Si el resultado llega a 100 o más, también actualiza g0. Después reinicia i0 y elige una textura local según el porcentaje:
- menor que 30: b0/l.N2;
- desde 30 y menor que 60: b0/l.O2;
- 60 o más: b0/l.Q2.

Esto demuestra que h/i alimentan una presentación porcentual/por-tramos del objeto. No identifica por sí solo qué actividad de juego representa ese porcentaje ni si h es tiempo, cantidad, avance o una métrica distinta.

### 215.3. Texto flotante asociado

En la localización inspeccionada, Z/Y.v2 contiene el literal indonesio “Meleset” (aproximadamente “fallado/miss”). b0/l.J0 almacena el texto y sus coordenadas en un conjunto de cinco slots de mensajes flotantes; el renderer procesa esos slots durante el ciclo de escena.

La evidencia permite afirmar que el handler actualiza la presentación del objeto y muestra ese texto en sus coordenadas derivadas. No permite asignar un nombre definitivo a la acción o al tipo de objeto.

### 215.4. Esquema y cautelas

| Dirección | Outer | Payload |
|---|---:|---|
| Servidor → cliente | +45 (0x2D) | unsigned byte índice G1; si resuelve, signed int64 valor |

- El índice referencia la posición actual del vector G1, no un entityId int32.
- La ruta +45 modifica únicamente h. El denominador i ya procede de la definición/constructor del objeto o de actualizaciones separadas (ver sección 216). E() calcula (h * 100) / i con aritmética signed long antes de convertir a int; puede haber overflow en la multiplicación, y i==0 provoca ArithmeticException. Por tanto, esta ruta sí se comporta estructuralmente como una actualización del numerador h respecto de un denominador i preexistente, aunque el significado de dominio de ambos valores sigue sin identificarse.
- No se identificó un emisor cliente→servidor emparejado para +45.
- Mantener +45 separado de -45; la coincidencia del valor absoluto 45 no significa que compartan protocolo.

**Fuentes:** smali/a0/a.smali (sparse-switch 0x2D, rama :cond_1a8); smali/b0/u.smali (campos h/i y método E()); smali/b0/l.smali (G1 y J0()); smali/Z/Y.smali (literal v2); smali/b0/l.smali (ciclo/render de mensajes flotantes). Evidencia REA #37/#38 optimizados; a0/a, b0/u, b0/l y Z/j coinciden byte por byte entre ambos árboles para las clases comprobadas. Sin tráfico real capturado ni contraste con APK original.


## 216. Outer -84 (0xAC): actualización independiente del denominador de progreso de G1 (REA #37/#38)

El packed-switch de a0/a.n(Y/a) mapea outer **-84 (0xAC)** a la rama :pswitch_21.

### 216.1. Payload y lookup

1. Lee un unsigned byte index.
2. Intenta resolver b0/l.G1.elementAt(index) como b0/u.
3. Si la resolución falla, captura la excepción, deja el objeto en null y no consume el long.
4. Si encuentra el objeto, lee un signed int64 y lo asigna únicamente a b0/u.i.
5. La rama termina sin llamar directamente a b0/u.E().

Formato condicional: unsigned byte index + signed int64 si el índice es válido. No es un entityId.

### 216.2. Relación con outer +45 (0x2D)

La sección 215 documenta outer +45: mismo lookup por índice G1, pero lee un signed int64 y lo asigna a b0/u.h; después llama E(), que calcula el porcentaje usando h/i y actualiza la presentación por tramos.

Por tanto, el cliente mantiene dos campos long independientes:
- h: numerador/valor actual que outer +45 modifica;
- i: denominador/base que outer -84 modifica.

El constructor b0/u.<init>(IZZZIIJJSSBB) también inicializa h e i con dos argumentos long independientes leídos en la construcción del objeto de escena. Además, otras rutas de estado pueden reiniciar ambos a partir de un solo long (ver handlers cercanos al final del dispatcher); no deben confundirse con la actualización específica -84.

La ruta -84 no recalcula inmediatamente f0/h0 mediante E() en el código observado. No asumir que la interfaz cambia en el mismo instante: el recálculo puede depender de una actualización posterior.

### 216.3. Límites

- El índice es posición actual en G1, no ID estable del objeto.
- El long modifica i sin validar cero ni rango en este handler.
- Si i queda en cero, una llamada posterior a E() puede lanzar ArithmeticException.
- No se ha identificado el significado de dominio (tiempo, cantidad, energía, salud, progreso de fabricación, etc.) de h/i.
- El handler solo demuestra la escritura del denominador y su separación respecto del numerador; no demuestra la lógica del servidor que genera los valores.

**Fuentes:** smali/a0/a.smali (:pswitch_21, packed-switch base -0x58); smali/b0/u.smali (constructor, campos h/i, E()); smali/b0/l.smali (vector G1). El hash SHA-256 del APK original registrado por REA #37 y #38 coincide: 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448. Los árboles Smali inspeccionados son derivados optimizados; esta comparación todavía no es inspección directa del APK original. Sin tráfico real capturado.


## 217. Outer -95 (0xA1), subcomandos 0–1: creación y asociación de objetos G1 a entidades (REA #37/#38)

**Objetivo:** seguir el ciclo de vida de los objetos `b0/u` que forman el vector `b0/l.G1`, y relacionarlo con las actualizaciones de sus campos `h/i` descritas en las secciones 215–216.

### 217.1. Identificación del paquete

El packed-switch de `a0/a.n(Y/a)` usa base `-0x63`; la entrada `-0x5f` conduce a `:pswitch_2b`, correspondiente a outer **-95 (0xA1)**. El handler comienza leyendo un signed byte de subcomando.

### 217.2. Subcomando 0: alta o recuperación de una entrada G1

Prefijo leído:
1. signed byte subcomando = 0;
2. signed int32, usado como clave de entidad/propietario;
3. signed short, pasado al constructor como parámetro de definición/tipo;
4. signed int64, pasado al constructor como uno de los valores iniciales del objeto.

Ramas observadas:

- **Clave igual al ID de la entidad local:** crea un `b0/u` usando las coordenadas de la entidad local. La coordenada X se desplaza +40 o -40 según `b0/e.x`; Y conserva la coordenada local. El objeto se asigna a `b0/e.F0`, recibe `J=true`, genera un `m/e` local con ID `0x12` en su posición, establece `b0/e.G0=30` y se añade a `G1`.
- **Entidad remota encontrada por ID:** crea `b0/u` en las coordenadas `p/q` de esa entidad, asigna `J=true`, lo guarda en `entity.F0` y lo añade a `G1`.
- **Entidad remota no encontrada:** busca en `G1` mediante `b0/l.I(int)`. Si no hay coincidencia, crea una entrada con coordenadas iniciales `-100/-100`, marca `J=true` y la añade a `G1`. Es compatible con una entrada diferida/placeholder, pero su finalidad exacta no está demostrada.

El constructor `b0/u.<init>(IZZZIIJJSSBB)` inicializa, entre otros campos, `w`, `h`, `i`, `j/k` y estado de movimiento. La llamada de constructor no permite asignar significado de dominio a los longs iniciales.

### 217.3. Clave de búsqueda y asociación

`b0/l.I(int)` recorre `G1` y devuelve la primera entrada cuyo campo `b0/u.w` coincide con el argumento. En las creaciones anteriores, `w` recibe el int32 leído en el subcomando 0. Por tanto, esta búsqueda usa esa clave almacenada en el objeto; no usa el índice de posición del vector que emplean los paquetes +45 y -84.

El subcomando 1 de outer -95 lee:
1. signed int32 de entidad;
2. signed byte de clave de búsqueda.

Si la entidad corresponde al jugador local, obtiene el objeto mediante `b0/l.I(byte)` y llama `b0/e.F0.h(objeto)`. Si corresponde a una entidad remota existente, llama de forma equivalente sobre `entity.F0`. El método `b0/u.h(b0/u)` guarda la referencia recibida en `m0`, activa `Y`, limpia `D`, reinicia `o/p/S`, establece `n=3` y ajusta dirección/posición relativa según la distancia entre ambos objetos. Esto confirma una relación/seguimiento entre objetos, pero no identifica por sí solo su nombre de gameplay.

### 217.4. Relación con el ciclo G1 y con h/i

- `b0/l.G1` contiene objetos `b0/u`; el ciclo de actualización llama `D()` sobre cada entrada y el ciclo de dibujo llama `v(La0/b)`.
- Outer +45 actualiza `h` y llama `E()`; outer -84 actualiza `i` sin llamar directamente a `E()` (secciones 215–216).
- La creación del objeto inicializa `h/i` mediante el constructor y llama `E()`. Por tanto, +45/-84 modifican estado de objetos que ya forman parte del sistema G1; no son paquetes de entidad con ID int32 ni deben parsearse como si el índice fuera una clave estable.
- El vector G1 es independiente del registro de entidades `D1` y de las instancias de fondo `h0/a`, aunque sus objetos pueden estar asociados a una entidad a través de `F0`.

### 217.5. Límites

- Solo quedan caracterizados aquí los subcomandos 0 y 1 de outer -95; los demás subcomandos requieren análisis individual.
- No se asigna nombre como “NPC”, “misión”, “construcción”, “barra de vida” ni “progreso” a `b0/u`. Los campos `h/i` producen una presentación porcentual, pero su dominio sigue desconocido.
- El int32 del subcomando 0 se usa como clave `w`; no se ha probado que sea un entityId de red global en todos los contextos.
- El signed byte del subcomando 1 se pasa a la misma búsqueda `I(int)`; preservar su signedness y no asumir que es un índice de vector.
- La rama de placeholder demuestra coordenadas iniciales -100/-100, no que el servidor necesariamente vaya a completar después esa entrada.
- Evidencia estática de cliente; no demuestra la implementación server-side ni sustituye una captura de tráfico autorizada.

**Fuentes:** `smali/a0/a.smali` (packed-switch base `-0x63`, `:pswitch_2b`); `smali/b0/l.smali` (`G1`, `I(int)`, ciclo `D()/v()`); `smali/b0/u.smali` (constructor, `h(b0/u)`, `D()`, `E()`); `smali/b0/e.smali` (campos `F0/G0/x/p/q`). REA #37 y #38: `a0/a.smali`, `b0/u.smali`, `b0/l.smali` y `b0/e.smali` coinciden byte a byte en ambos árboles optimizados. El hash del APK original de entrada en ambos artefactos es `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`, igual al APK adjunto en esta conversación. Los hashes `ba8e035a...` (#37) y `02945b5e...` (#38) corresponden a los APK optimizados de salida, no al APK original. Sin tráfico real capturado.


## 218. Outer -95 (0xA1), subcomandos 6–7: terminación y eliminación de objetos G1 (REA #37/#38)

**Continuación de la sección 217.** Se inspeccionaron las ramas posteriores del mismo `:pswitch_2b`.

### 218.1. Subcomando 6: transición del objeto asociado

Payload:
1. signed byte subcomando = 6;
2. signed int32 clave `w`/entidad.

El cliente compara la clave con el ID de la entidad local. Si coincide, invoca `C()` sobre `b0/e.F0`. Si no coincide, busca la entidad remota con `b0/l.D(int)` y, si existe, invoca `C()` sobre su `F0`.

`b0/u.C()`:
- establece `l0=true`;
- pone `h=0`;
- establece `n=1`;
- establece `o=-3`;
- establece `p=-l`;
- establece `q=0`.

No elimina la entrada de `G1` ni pone directamente `F0=null`. Es una transición/terminación de estado del objeto, distinta de la eliminación del subcomando 7.

### 218.2. Subcomando 7: desvinculación y eliminación de G1

Payload:
1. signed byte subcomando = 7;
2. signed int32 clave.

Para la entidad local, el cliente primero asigna `F0=null` y luego recorre `G1`, eliminando las entradas cuyo campo `w` coincide con la clave. Para una entidad remota, busca la entidad por ID, recorre igualmente `G1` y elimina las coincidencias; si la entidad existe, también pone su `F0=null`.

El recorrido elimina todas las coincidencias encontradas, no solo la primera que devolvería `b0/l.I(int)`. La clave usada en la eliminación es el campo `w` del objeto, que en la ruta de creación del subcomando 0 recibe el int32 inicial.

### 218.3. Ciclo de vida demostrado hasta ahora

Con las secciones 217–218, outer -95 permite documentar al menos estos pasos:
- subcmd0: crear/recuperar y registrar en G1; asociar a F0 de la entidad cuando está disponible;
- subcmd1: pasar otra entrada G1 a `F0.h()`, que establece `m0` y cambia el estado/seguimiento;
- subcmd6: invocar `F0.C()`, que reinicia `h` y cambia flags/estado sin eliminar la entrada;
- subcmd7: limpiar `F0` y retirar de G1 todas las entradas cuya clave `w` coincide.

Los subcomandos 2–5 quedan pendientes de documentación individual. No se asigna significado de dominio a la clave ni al objeto.

**Fuentes:** `smali/a0/a.smali` (outer -95, `:pswitch_2b`, ramas subcmd6/7); `smali/b0/u.smali` (`C()`); `smali/b0/l.smali` (`G1`, `D(int)`). REA #37/#38 optimizados; las clases inspeccionadas coinciden byte a byte entre ambos árboles. APK original de entrada coincide con el adjunto por SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`. Sin tráfico real capturado.



## 219. Outer -95 (0xA1), subcomandos 2–3: transición entre entidades y actualización de objeto G1 (REA #37/#38)

**Alcance:** continuación del handler `a0/a.n(Y/a)`, rama `:pswitch_2b`. Se mantiene la distinción entre clave `b0/u.w` y posición de índice dentro de `G1`.

### 219.1. Subcomando 2: operación temporal entre dos entidades

Payload leído en orden:
1. signed int32 `actorId`;
2. signed int32 `otherEntityId`;
3. signed int64 `durationValue`;
4. signed int64 adicional, consumido pero no conservado en la rama inspeccionada.

Resolución:
- `actorId` se compara con el ID del singleton local; si coincide, el actor es la entidad local.
- En otro caso, se busca la entidad remota con `b0/l.D(actorId)`.
- `otherEntityId` se resuelve también mediante `b0/l.D(otherEntityId)` en la rama donde el actor es local; para actor remoto se usa la entidad resuelta por el primer ID y se consulta el segundo ID según la rama correspondiente.

Efecto cuando ambas entidades necesarias existen:
- Si el objeto G1 asociado al actor tiene `Y=true`, se llama `b0/e.z(durationValue,0,true,false)`.
- En caso contrario, se guarda `durationValue` en `b0/u.E` y se llama `b0/u.z(otherEntity)`.
- En el camino inverso, cuando el objeto G1 de la entidad objetivo tiene `Y=true`, se aplica la misma operación temporal a la entidad; si no, se guarda el long en `E` y se enlaza el objeto mediante `z(entity)`.

El método `b0/e.z(JJZZ)` resta sus dos argumentos long de los contadores `L/K`, activa flags de actualización globales y aplica límites inferiores de cero a esos contadores. El handler pasa el long recibido como primer argumento y cero como segundo; los dos booleanos son `true,false`. El significado de dominio de `durationValue` y del segundo long descartado no está demostrado.

### 219.2. Subcomando 3: actualizar h de una entrada G1 y mostrar texto flotante

Payload:
1. signed int32 actorId;
2. signed int32 clave de objeto G1;
3. signed int64 nuevo valor;
4. signed int64 valor auxiliar.

El cliente resuelve el actor local o remoto. Si no encuentra la entidad, no realiza la actualización. Si la encuentra:
- obtiene el objeto mediante `b0/l.I(clave)` (búsqueda por `b0/u.w`);
- si el objeto existe, lo asocia al actor mediante `actor.F0.h(objeto)`;
- escribe el primer long en `b0/u.h`;
- llama `b0/u.E()`, que recalcula la relación porcentual `h/i`;
- si el long auxiliar es cero, coloca el texto localizado `Z/Y.v2` (documentado como “Meleset” en sección 215); si no es cero, construye un texto decimal con ese valor y lo muestra en la posición derivada del objeto.

La rama no lee el long auxiliar como índice ni lo asigna a `h/i`; su uso observado es seleccionar el texto flotante. El texto exacto concatenado depende de la conversión decimal del long.

### 219.3. Límites

- Ambos subcomandos usan IDs de entidad int32 y clave G1 int32, pero los roles no son intercambiables.
- El subcomando 2 consume dos longs; solo el primero llega a las operaciones de tiempo/estado descritas. No atribuir significado al segundo.
- El subcomando 3 actualiza `h`, no `i`; `i` sigue siendo el denominador de sección 216.
- No se asigna un nombre de gameplay al objeto ni a la transición.
- Evidencia estática de cliente; no demuestra la implementación del servidor.

**Fuentes:** `smali/a0/a.smali` (outer -95, `:pswitch_2b`, bloques subcmd2/3); `smali/b0/e.smali` (`z(JJZZ)`); `smali/b0/u.smali` (`h(b0/u)`, `z(b0/e)`, `E()`); `smali/b0/l.smali` (`D(int)`, `I(int)`, `J0(...)`). REA #37/#38 optimizados; las clases inspeccionadas coinciden byte a byte entre ambos árboles. APK original adjunto coincide por SHA-256 con la entrada REA: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`. Aún no es contraste directo Smali original-vs-optimizado. Sin tráfico real capturado.


## 220. Outer -95 (0xA1), subcomandos 4–5: asociación activa, descriptor visual y progreso G1 (REA #37/#38)

### 220.1. Subcomando 4: asociar un objeto G1 como E0 de una entidad

Payload leído:
1. signed int32 actorId;
2. signed int32 clave de objeto G1;
3. signed int64 valor de progreso;
4. signed int64 valor auxiliar.

El cliente resuelve `actorId` como entidad local o remota. Si no encuentra la entidad, no aplica la operación. Si la encuentra:
- obtiene el objeto con `b0/l.I(clave)`;
- lee el bitfield de celda de la entidad mediante `b0/J.q(entity.p,entity.q)` y comprueba el bit `0x02`;
- selecciona un elemento de `b0/l.u1` usando el signed byte asociado al objeto, y llama `entity.G0(descriptor,0)` cuando el bit está presente o `entity.G0(descriptor,1)` cuando no lo está;
- compara la coordenada X de la entidad con `object.j` y establece `entity.x` con el valor de rama correspondiente;
- asigna el objeto a `entity.E0`;
- asigna el primer long a `object.h` y llama `object.E()`;
- el segundo long selecciona el texto flotante: cero usa `Z/Y.v2`; distinto de cero genera texto decimal.

La rutina `G0(Z/M,int)` altera el estado de animación/acción de la entidad a partir del descriptor y del modo recibido. En el código inspeccionado también tiene guards de estado; por ello, la llamada no garantiza que todas las entidades ejecuten un cambio visible en cualquier momento.

### 220.2. Subcomando 5: variante de asociación con descriptor explícito

Payload leído:
1. signed int32 actorId;
2. signed byte descriptorIndex;
3. signed int32 clave de objeto G1;
4. signed int64 valor de progreso;
5. signed int64 valor auxiliar;
6. signed int64 valor de texto.

El actor se resuelve local/remoto. Si no existe, el handler termina esa rama. Si existe:
- consulta el bit `0x02` del mapa en las coordenadas del actor;
- obtiene `b0/l.u1[descriptorIndex]` y llama `entity.G0(descriptor,0)` si el bit está presente, o `entity.G0(descriptor,1)` si no;
- obtiene el objeto G1 mediante `b0/l.I(clave)`;
- si el objeto existe, lo asigna a `entity.E0`, escribe el primer long en `object.h` y llama `object.E()`;
- compara el segundo long con cero: cero coloca el texto localizado `Z/Y.v2`; distinto de cero crea texto decimal a partir de ese segundo long. El tercer long también se consume; en esta rama se usa para formar el texto decimal en la ruta no-cero.

**Diferencia estructural respecto del subcomando 4:** el subcomando 5 trae explícitamente un signed byte para indexar `u1`; el subcomando 4 obtiene el byte descriptor desde el estado del objeto G1. No normalizar ambos formatos a un único payload.

### 220.3. Precauciones de parser y significado

- Los subcomandos 4 y 5 usan signed int32 para actor/clave G1, pero el descriptor del subcmd5 es signed byte. Preservar el signedness.
- La indexación `u1[descriptorIndex]` puede fallar si el valor está fuera del rango; el handler está bajo su guard de excepción general. No añadir una validación inventada al protocolo.
- El bit `0x02` es un test del bitfield de celda; su significado semántico no se identifica aquí.
- `E0` es un campo de entidad distinto de `F0`; no confundir esta asociación con las operaciones subcmd0/1/6/7.
- Los longs actualizan `h` y/o texto flotante; el dominio real del valor sigue sin conocerse.
- Evidencia estática del cliente, no lógica server-side.

**Fuentes:** `smali/a0/a.smali` (outer -95, `:pswitch_2b`, bloques subcmd4/5); `smali/b0/e.smali` (`G0(Z/M,int)`, campos `E0/x/p/q`); `smali/b0/u.smali` (campos `h/j`, `E()`); `smali/b0/J.smali` (`q(pixelX,pixelY)`); `smali/b0/l.smali` (`u1`, `I(int)`, `J0(...)`). REA #37/#38 optimizados; clases inspeccionadas coinciden byte a byte. APK original adjunto coincide con entrada REA por SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`. Pendiente comparación directa del Smali del APK original. Sin tráfico real capturado.


## 221. Separación de los dos recursos de entidad: valor primario L y valor secundario K (REA #37/#38 optimizados)

**Objetivo:** precisar qué hace la rutina común `b0/e.z(longA,longB,flagA,flagB)`, ya vista como destino de trayectorias y eventos. Este apartado describe el comportamiento del cliente; no atribuye al cliente la fórmula autoritativa del servidor.

### 221.1. Aplicación de deltas

En `b0/e.z(JJZZ)`:
- resta el primer long recibido de `b0/e.L`;
- resta el segundo long recibido de `b0/e.K`;
- guarda los dos booleanos en `V/U`;
- limita ambos acumuladores a cero si la resta los deja negativos;
- reinicia varios temporizadores/flags de la interfaz global de recursos;
- si el primer delta es positivo, cambia el byte de estado `F2` a 6;
- en la rama normal crea texto flotante negativo a partir del primer delta junto a la entidad. Si el primer delta no es positivo, usa texto localizado `Z/Y.v2`.

Por tanto, el orden del payload/delta no es intercambiable: **primer long → L; segundo long → K**. El texto flotante se construye a partir del primer long, no del segundo.

### 221.2. Identificación del recurso primario

La rutina de dibujo `b0/e.k0(x,y,renderer)` calcula el porcentaje `L/M * 100`, lo cuantiza a diez segmentos (0–9) y dibuja el indicador de barra sobre la entidad. Esto confirma que `L` es un recurso principal con máximo `M`, compatible con una barra de vitalidad/vida. En el ciclo de actualización, cuando `L<=0` y la entidad no está protegida por las guardas de clase/estado (`f0`, tipo `Y!=-100`, estados `w!=14/5)), el cliente invoca `J0(p,q)`, una transición local asociada a la posición actual. No se renombra ese método como resurrección/respawn sin seguir su implementación completa.

### 221.3. Recurso secundario y regeneración

La actualización periódica usa los campos `I/J` como incrementos para `L/K` en la rama correspondiente, y limita los resultados a sus máximos `M/N`. El cliente permite esta regeneración solo cuando la guarda global `f0/a.Q` está activa y la entidad cumple las condiciones de la rama. El recurso `K` tiene máximo `N`, pero en este análisis no se ha demostrado su etiqueta visible ni su equivalencia con energía, maná o resistencia; se conserva como **recurso secundario**.

### 221.4. Qué significa para proyectiles/impactos

La terminación de `m/n` que llama `target.z(longA,longB,false,true)` aplica el mismo par de deltas a cualquier entidad destino válida. Así, esa ruta puede reducir el recurso primario y el secundario en una misma llamada. Los sentinels `-100` y `-1` ya descritos en la sección 187 evitan esta aplicación en ramas específicas; no son valores de daño.

**Límite importante:** el cliente aplica los deltas recibidos/calculados y representa el cambio; no contiene aquí una fórmula demostrada de daño base, defensa, crítico, multiplicadores, nivel, buffs ni mitigación. Esos cálculos siguen sin poder reconstruirse sin seguir el protocolo de combate completo y, para la fórmula autoritativa, lógica del servidor.

**Fuentes:** `smali/b0/e.smali` (`z(JJZZ)`, ciclo de actualización de recursos, `k0(IILa0/b)`); `smali/m/n.smali` (llamada terminal a `b0/e.z`). REA #37/#38 optimizados. Los nombres semánticos se limitan a lo que demuestra el renderer y el flujo de estado.


## 222. Transición local cuando L llega a cero: estado de entidad 5 y limpieza de acciones (REA #37/#38 optimizados)

Se siguió la llamada `b0/e.J0(x,y)` que el ciclo de actualización invoca cuando `L<=0`, bajo las guardas ya descritas en 221.

Comportamiento comprobado de `J0`:
1. limpia el byte `v3` y el flag `x3`;
2. para una entidad que representa al jugador local (`f0=true)) y que además tiene `W=true`, retorna antes de cambiar el estado;
3. en la rama restante, si es jugador local, activa `G1`, recorre el registro de entidades `b0/l.D1` y coloca `P0=-10000` en cada una; además elimina referencias `s0` de dos controladores UI si existían;
4. asigna `w=5`, copia los shorts recibidos a `u/v`, pone `t=0`, fuerza `L=0`, y coloca `O0/P0=-10000`;
5. si es jugador local y su descriptor `p0.a.a` no es 14, llama a `L0()`;
6. termina poniendo `B0=0`.

`L0()` limpia flags de acción/ataque (`H2/I2/G2/A2`), ajusta `G1` según estado local y reinicia `b0/l.P`. No se observa en estos dos métodos una construcción de paquete de red: la transición descrita es local en el cliente.

**Interpretación acotada:** el cliente trata `L=0` como una transición de estado especial (estado 5), con limpieza de acciones y marcadores de entidades. Esto respalda que `L` es el recurso de vida/vitalidad primario, pero no identifica por sí solo el nombre visible de ese estado ni la lógica server-side de muerte, resurrección o reaparición. El caso `W=true` del jugador local es una excepción temprana que debe conservarse en cualquier reproducción.

**Fuentes:** `smali/b0/e.smali` (`J0(SS)`, `L0()`, ciclo de actualización que invoca `J0`). REA #37/#38 optimizados.


## 223. Entidad especial de tipo -100: secuencia coordinada multiobjetivo y protocolo outer +127 (REA #37 optimizado)

**Alcance:** clase `b0/s`, parser de gameplay `M/a.V` y alta de entidades en `a0/a`. Se describe una subclase concreta del actor de mundo; no se le asigna el nombre “jefe/boss” porque el código no aporta una etiqueta semántica verificable.

### 223.1. Alta y estructura de la subclase

El alta de entidad outer -5 usa el campo int32 de tipo/clase: cuando vale **-100**, instancia `b0/s` en lugar de la clase base `b0/e`. La subclase conserva la estructura común de entidad y añade:
- estado de secuencia `v5` (signed byte, sentinel inicial -1);
- contador/fase de animación `k5` y selector de frame `w5`;
- punto de destino `p5/q5`;
- lista de entidades objetivo `r5` y valores long asociados `s5`;
- entidad/actor de referencia `o5` y efecto visual `n5`;
- tablas de frames `u5` con cuatro secuencias de índices.

El constructor carga dos definiciones effectdata locales, IDs 102 y 103, desde `/x{clientType}/effectdata/{id}/data` y sus atlas `img.png`. La subclase tiene renderer y ciclo `O0()` propios, por lo que no es solo una entidad base con un flag adicional.

### 223.2. Outer +127 (0x7F): payload de secuencia multiobjetivo

En `M/a.V`, el branch para outer **+127 (0x7F)** consume, en este orden:
1. signed int32: ID de la entidad especial; se resuelve en `b0/l.D(id)` y se trata como `b0/s`.
2. signed byte: selector de fase `v5`.
3. signed short: destino X `p5`.
4. signed short: destino Y `q5`.
5. signed byte: cantidad N de objetivos.
6. N registros, cada uno con signed int32 entity ID y signed int64 valor asociado.

Cada entity ID se resuelve al singleton local si coincide con su ID, o a la entidad remota registrada; el resultado (incluidos posibles null) se guarda en `r5[i]`. El long correspondiente se guarda en `s5[i]`. Finalmente llama `b0/s.l1(phase,x,y,targets,values)`.

`l1` guarda la fase y el destino, conserva la dirección anterior en `l5`, orienta el actor hacia X y retiene los dos arreglos paralelos. No hay un opcode interno adicional por objetivo: todos llegan dentro del mismo outer +127.

### 223.3. Comportamiento observable de las fases

- **Fase 0:** `r(u5[0])` avanza una secuencia local de frames. Al llegar al índice 11, activa `m5` y crea efecto local ID 19. Cuando alcanza el final de la tabla, pasa a fase 2.
- Durante la fase 0, si `m5` está activo, `O0()` desplaza gradualmente un punto/posición auxiliar hacia `p5`, crea instancias de efecto ID 103 en la trayectoria y, al alcanzar la condición de llegada, restaura la orientación/posición de referencia y aplica a cada entidad de `r5` la llamada `z(s5[i],0,false,false)`. Esta ruta aplica el primer long al recurso `L` de cada entidad resuelta; no se deduce fórmula de daño.
- **Fase 1:** `r(u5[1])` avanza su tabla y, al llegar al último índice, cambia a fase 3 y ajusta la coordenada vertical del actor en -15.
- **Fase 3:** sigue secuencialmente las entidades de `r5`. El actor se desplaza hacia la posición de cada objetivo con paso de 3 unidades por actualización; cada cinco ticks globales crea efecto ID 19. Cuando la distancia horizontal y vertical es <=20, aplica `z(s5[index],0,false,false)` a ese objetivo y avanza al siguiente. Al terminar todos los objetivos, vuelve al sentinel de fase -1.
- **Fase 2:** `r()` puede asignarla al finalizar la secuencia de fase 0; el método `O0()` inspeccionado no contiene una rama específica para fase 2. No asignar una acción adicional a esa fase.

El renderer `c0()` usa el atlas 102 para fases 0/1 y el atlas 103 para las otras fases activas; selecciona frames desde `u5[phase]` y los dibuja con offset vertical `X1`. Cuando `v5==-1`, vuelve al renderer de la clase base.

### 223.4. Interpretación y límites

La estructura demuestra una **secuencia de movimiento/animación coordinada que puede aplicar valores distintos a varias entidades objetivo**. Esto es compatible con una acción de área o una mecánica especial de actor, pero no prueba por sí sola que el actor sea un jefe, que todos los objetivos sean jugadores ni que el valor long sea daño calculado localmente.

El cliente solo aplica cada long como delta sobre `L` mediante `b0/e.z`; no revela fórmula de defensa, mitigación, crítico ni selección autoritativa de objetivos. Tampoco se ha establecido qué respuesta server-side sigue a este paquete.

**Fuentes:** `smali/a0/a.smali` (alta outer -5 y tipo -100); `smali/M/a.smali` (dispatcher outer +127); `smali/b0/s.smali` (constructor, `O0`, `c0`, `k1`, `l1`, `r`); `smali/b0/e.smali` (`z(JJZZ)`). Evidencia REA #37 optimizado. Pendiente contraste directo de esta subclase y del parser outer +127 en REA #38 y en el APK original.


### 223.5. Contraste REA #37/#38 completado

Se recuperó el Smali decodificado del artefacto #38 y se compararon byte a byte las tres clases que sostienen esta sección:
- `b0/s.smali`: SHA-256 `0c23235a4149fda7792aacfe9df361ab2b6f1850f58b7fb26b5d509400e3a146` en ambos artefactos.
- `M/a.smali`: SHA-256 `280426a2773b7207132bfbf32ed8cf19d05395480c2a7c99e89ef2d31a711a64` en ambos.
- `a0/a.smali`: SHA-256 `ca9b9816f90d964d914a7b834871005f51cda2cc0f39a34d254f9acea9ad970a` en ambos.

Los tres archivos son idénticos byte a byte entre REA #37 y #38. Por tanto, la construcción de la subclase, la rama de alta tipo -100 y el parser outer +127 descritos aquí quedan contrastados en los dos artefactos optimizados. Esto no sustituye la comparación con el APK original ni demuestra la lógica del servidor.


## 224. Outer -45 (0xD3): notificaciones de estado durante la activación de habilidades

**Objetivo:** enlazar los envíos compactos outer -45/byte con el flujo de activación de una habilidad en la entidad local. Este apartado describe el cliente; no asigna nombres de dominio a los códigos internos ni infiere la lógica del servidor.

### 224.1. Serializador

En `a0/b.C0(byte)` el cliente construye outer **-45 (0xD3)** y escribe exactamente un único signed byte antes de encolarlo mediante `g0/b.j(...)`. No escribe ID de entidad, coordenadas, longitudes ni datos adicionales en esta variante.

Este formato debe mantenerse separado del emisor directo documentado en la sección 212, que usa el mismo outer -45 pero un payload de 11 bytes con subcomando 20 y datos de posición/estado/objetivo. La coexistencia de ambas formas demuestra que el primer byte funciona como selector de subcomando o variante, no que todos los outer -45 tengan el mismo esquema.

### 224.2. Relación con la activación local de habilidad

La rutina `b0/e.G0(Z/M, int)` procesa una definición `Z/M` asociada a la selección actual `Z/K`. Para la entidad local (`f0=true`), y después de varias guardas de estado, objetivo, cooldown y disponibilidad, puede invocar `a0/b.C0(byte)`.

En esa ruta se observaron estas asociaciones entre el campo byte `Z/N.a` de la habilidad seleccionada y el byte enviado:

| `Z/N.a` | Byte outer -45 | Observación de flujo |
|---:|---:|---|
| 6 | 0 | Se envía en la rama de activación correspondiente; también activa un flag local de `b0/l`. |
| 8 | 1 o 3 | Alterna según el flag local `Y0`: primera rama envía 1 y marca el estado; la siguiente envía 3 y limpia ese flag. |
| 10 | 4 | Envío asociado al procesamiento de esta clase de habilidad. |
| 11 | 4 | Comparte el mismo byte de salida que el tipo 10. |
| 12 | 5 | Se envía en la rama de transición que también limpia estado de la UI de habilidad. |
| 13 | 6 | Se envía después de las guardas locales; ciertas condiciones retornan antes de emitirlo. |
| 14 | 8 | Se envía junto con la transición local `h1(true)`. |
| 19 | 9 | Se envía en la rama correspondiente a este tipo. |
| 21 | 10 | Se envía en la rama correspondiente a este tipo. |

Los números de la primera columna son valores del byte de tipo de `Z/N`; los de la segunda son bytes literales escritos por `C0`. No se ha demostrado que esos valores sean IDs de habilidad ni nombres de acción del servidor.

### 224.3. Guardas y efectos locales relevantes

Antes de emitir, `G0` puede abortar por estado de la entidad/objetivo, cooldown, estados especiales, restricciones de mapa o flags de acción. También actualiza estado local de selección/animación y, en rutas concretas, el recurso secundario `K`. Por ello, no debe modelarse cada llamada a `G0` como un paquete garantizado: el envío depende de la rama y de sus guardas.

La secuencia tipo 8 es especialmente importante: no es un solo código fijo. El flag `Y0` gobierna el par 1 → 3 en llamadas sucesivas. El parser o una implementación compatible no debe fusionar esas dos notificaciones.

### 224.4. Límites de la conclusión

- Se confirma el formato outbound outer -45 con un byte y su uso desde la rutina local de activación de habilidades.
- Se confirma la relación entre los tipos `Z/N.a` 6, 8, 10, 11, 12, 13, 14, 19 y 21 y los bytes emitidos en las ramas inspeccionadas.
- No se asigna significado semántico a los bytes 0–10; para ello falta identificar con certeza sus ramas receptoras del servidor y contrastarlas con tráfico autorizado.
- La rama inbound outer -45/subcmd20 ya documentada en la sección 212 es un formato distinto. No se ha probado que sea la respuesta directa de ninguno de estos subcomandos de un byte.
- No se deriva fórmula de daño, consumo autoritativo ni validación server-side a partir de este código.

**Fuentes:** REA #37 y #38, Smali decodificado idéntico byte a byte: `smali/a0/b.smali` (`C0(B)`); `smali/b0/e.smali` (`G0(Z/M,int)` y callsites); `smali/Z/K.smali`, `Z/N.smali`, `Z/M.smali` (estructura de selección/definición). SHA-256 `a0/b.smali`: `10e58bb269a7464dcbe18c8e111091a98fde87cab9b1f6ebf1558d164c9d16e4`; SHA-256 `b0/e.smali`: `be0f5bcca409ffe9272a9542ac22e08662e86fa8e1c437808db5a397a8e8aba5`. Los dos archivos coinciden byte a byte entre REA #37 y #38. No es evidencia de lógica server-side ni contraste directo con el APK original.


## 225. Outer -45 (0xD3): parser inbound, eventos de habilidad y actualizaciones de estado

**Objetivo:** completar la inspección estática del receptor outer -45 y separar sus variantes inbound de los formatos outbound. El significado de varios estados sigue siendo desconocido; se conservan los nombres de métodos/campos del cliente.

### 225.1. Prefijo común y resolución de entidad

El handler `a0/a.n(Y/a)`, branch `:pswitch_15`, lee siempre este prefijo:

1. signed byte: subcomando `s`;
2. signed int32: ID de entidad;
3. signed short: índice/clave de habilidad `k`.

La entidad se resuelve como singleton local si el ID coincide con `b0/e.a0().y`; de lo contrario, se busca en el registro remoto `b0/l.D(id)`. Las variantes 20 y 21 procesan payloads extendidos antes de las ramas 0–8.

### 225.2. Subcomando 0: evento de habilidad y listas asociadas

Después del prefijo, el subcomando 0 puede activar en una entidad remota la definición `b0/l.u1[k]` mediante `b0/e.G0(...)`. El modo enviado a `G0` depende del bit `0x02` de la celda donde está la entidad. Si el bit está presente, usa modo 0; si no, modo 1 y coloca `O1=20`. Esto es una decisión local del cliente, no una confirmación de daño.

A continuación lee dos bloques con conteo signed-byte:

- **Bloque A:** count N; N pares de signed bytes. Si `k` está entre `0x2A` y `0x30`, el primer byte indexa `b0/l.G1`; la entrada se marca `d=true`, guarda el segundo byte en `e` y actualiza su timestamp `f`.
- **Bloque B:** count M; M pares (signed int32 entity ID, signed byte value). Para `k` entre `0x2A` y `0x30`, el cliente actualiza flags/temporizadores en la entidad local o en la entidad remota encontrada: `R/X0/a1/c1/G1` para la entidad local bajo sus guardas, o `X0/Z0/a1/c1` para la remota.

Los dos bloques no son intercambiables: A usa índices de G1 + byte; B usa ID de entidad + byte. No se asigna significado de gameplay al byte de valor ni a esos flags.

### 225.3. Subcomandos 1–8: transiciones por entidad

Todos usan el mismo prefijo (subcomando, entity ID, skill index), pero sus datos adicionales dependen de la rama:

| Subcmd | Comportamiento confirmado |
|---:|---|
| 1 | En entidad no local establece `Y0=true`. |
| 2 | Limpia `Y0` en la entidad resuelta; para la local también reinicia parte del estado de UI asociado. |
| 3 | Para la entidad local lee un signed short, guarda `Z0 = valor - 1000` y actualiza `b1` con el reloj actual. La rama remota no consume ese short en este handler. |
| 4 | Lee un signed short para el temporizador `Z0`; actualiza estado mediante `h1(boolean)` según entidad, estado y rangos de `k`. Si `k` está entre `0x46` y `0x4C`, activa `G2=true` en la rama remota. |
| 5 | Invoca `L0()` en la entidad local o remota, limpiando flags de acción/ataque ya descritos en sección 222. |
| 6 | Invoca `v0(b0/l.u1[k],0)` en la entidad local o remota; la rama remota además cierra/actualiza un elemento de UI. |
| 7 | Lee un signed short y actualiza `Z0/b1`; en la entidad remota llama antes a `h1(true)`. |
| 8 | En entidad remota invoca `v0(b0/l.u1[2],0)`; la entidad local no ejecuta acción adicional en esta rama. |

El handler no demuestra que esos subcomandos sean ACKs directos de los bytes 0–10 enviados por `C0`. La numeración inbound y los valores outbound deben mantenerse en tablas separadas hasta disponer de una correspondencia probada.

### 225.4. Subcomando 20: variante de estado/posición extendida

Tras el prefijo lee, en orden: signed byte A, signed byte B, signed short C, signed byte D convertido a booleano (`D != 0`), signed byte E y un byte adicional intentado bajo guard de excepción y descartado. Llama a `entity.h(k, boolean, A, B, E, C)`.

El byte adicional descartado no forma parte de los argumentos de `h`; conservar la lectura tolerante como está implementada.

### 225.5. Subcomando 21: variante con descriptor y lista tipada

Tras el prefijo crea un `Z/F` y lee:
1. signed short → `Z/F.b`;
2. signed short → `Z/F.c`;
3. signed short auxiliar A;
4. signed short auxiliar B;
5. resuelve la entidad;
6. intenta leer signed byte C; si falla, usa 0;
7. intenta leer signed-byte count N y N registros: cada registro contiene signed byte type; si type=0, signed byte value; si type!=0, signed int32 value;
8. intenta leer signed byte final; si falla, usa -1.

Finalmente llama a `entity.i(true,k,Z/F,A,B,C,array,finalByte)`. El array es heterogéneo por el ancho del campo value; un parser debe conservar el discriminador type y no asumir que todos los valores son int32.

### 225.6. Límites y compatibilidad

- El outer -45 es bidireccional y tiene varias formas: outbound one-byte `C0(byte)`, outbound 11-byte subcmd20 (sección 212), inbound subcmds 0–8, 20 y 21. No unificarlo en un único esquema.
- El subcmd0 incluye dos listas de formatos distintos y una posible activación local de habilidad en entidades remotas.
- El subcmd20 y el subcmd21 tienen payloads propios; no son extensiones del bloque de listas del subcmd0.
- No se infiere que los subcomandos 0–8 correspondan uno a uno con los bytes outbound 0–10.
- Los nombres “habilidad”, “acción” y “estado” describen el contexto de la ruta cliente/definiciones; no revelan validación, costes o resultados autoritativos del servidor.

**Fuentes:** REA #37/#38, `smali/a0/a.smali` (`n(Y/a)`, `:pswitch_15`); `smali/b0/e.smali` (`G0`, `h`, `i`, `h1`, `L0`, `v0`); `smali/b0/l.smali` (`D(id)`, `G1`, `u1`). `a0/a.smali` coincide byte a byte entre REA #37 y #38 (SHA-256 `ca9b9816f90d964d914a7b834871005f51cda2cc0f39a34d254f9acea9ad970a`); `b0/e.smali` también coincide (SHA-256 `be0f5bcca409ffe9272a9542ac22e08662e86fa8e1c437808db5a397a8e8aba5`). Evidencia del cliente optimizado; no prueba lógica server-side ni reemplaza la comparación directa con el APK original.


## 226. Catálogo de habilidades y tabla NR_skill: dos capas de datos separadas

**Evidencia:** Smali optimizado de REA #37 y #38. Se compararon byte a byte las clases `a0/a.smali`, `b0/l.smali`, `b0/e.smali`, `b0/y.smali` y `Z/K,L,M,N,O.smali`; todas coinciden entre los dos artefactos.

### 226.1. Actualización del catálogo de habilidades

El dispatcher central `a0/a.n(LY/a;)` enruta outer **-30 (0xE2)** a `a0/a.k(LY/a;)`. Ese handler lee un signed byte de subtipo. En la rama de subtipo **7**, llama a `a0/a.c(DataInputStream)`, guarda el contenido recibido y actualiza la versión local `NRskillVersion`. Es el mismo outer -30 que usa subcmd0 para la inicialización de sesión local documentada en sección 37; por tanto, debe parsearse por subcomando, no como un único payload fijo. El parser empieza guardando un byte de versión en `b0/l.b2`.

`a0/a.c` construye la estructura `b0/l.J1`, que es una matriz de grupos y entradas `Z/N`:

1. Lee un byte con la cantidad de registros `LE/h`; cada registro consume un UTF que no se conserva en ese objeto.
2. Lee un byte con la cantidad de grupos `LG/y`.
3. Por cada grupo:
   - guarda su índice en `LG/y.b`;
   - consume un UTF de grupo que no se conserva en ese campo;
   - lee un byte con la cantidad de entradas `Z/N`.
4. Por cada `Z/N`, lee y asigna, en orden:
   - signed byte `a`;
   - modified UTF `b`;
   - signed bytes `c`, `d`, `e`;
   - signed short `f`;
   - modified UTF `i`;
   - otro modified UTF que se procesa con `h0/j.f(...)` y se almacena como array de cadenas `g`;
   - signed-byte count y un array de variantes `Z/K`.

No se deben confundir los UTF consumidos y descartados con los campos que sí se guardan. El cliente conserva explícitamente `Z/N.b`, `Z/N.i` y el resultado localizado `Z/N.g[]`.

### 226.2. Estructura de cada variante Z/K

Cada entrada `Z/K` de `Z/N.h[]` se construye con este orden de lectura:

| Orden | Lectura | Campo destino |
|---:|---|---|
| 1 | signed short | `b` |
| 2 | referencia al `Z/N` padre | `a` |
| 3 | signed byte | `c` |
| 4 | signed int64 | `d` |
| 5 | signed short | `i` |
| 6 | signed int32 | `e` |
| 7 | signed short | `g` |
| 8 | signed short | `h` |
| 9 | signed byte consumido | descartado |
| 10 | signed short | `k` |
| 11 | signed short consumido | descartado |
| 12 | modified UTF | `l` |

El objeto también tiene campos runtime que este parser no rellena directamente: `f` (long), `j` (boolean) y `m` (short). No inventar valores para ellos ni incorporarlos al payload de catálogo.

Al finalizar cada variante, el cliente inserta el objeto en `Z/O.a`, un diccionario `Short → Z/K`, usando `Z/K.b` como clave. La búsqueda `Z/O.a(short)` recupera una variante por esa clave. Esto explica por qué el parser de `NR_skill` dimensiona después su array auxiliar según el tamaño de ese diccionario.

### 226.3. Tabla auxiliar local NR_skill

La rutina `b0/l.z0()` abre el archivo privado `NR_skill` mediante `LM/a.C("NR_skill")` y construye `b0/l.u1`, un array de `Z/M`.

Formato confirmado:

1. signed short: cantidad total de registros R.
2. Para cada registro:
   - signed short ID;
   - si el ID es `0x0457`, se sustituye por `R - 1` antes de indexar;
   - signed short asignado a `Z/M.b`; si es menor o igual a cero, se reemplaza por 80;
   - un signed byte se consume y descarta;
   - signed-byte count A;
   - A registros `Z/L`, cada uno con un signed byte `a` y doce signed shorts `b..m`;
   - signed-byte count B;
   - B registros `Z/L` con el mismo formato (signed byte + doce signed shorts).

El índice final se guarda en `Z/M.a`; los dos arrays se guardan en `Z/M.c` y `Z/M.d`. Los 13 valores de cada `Z/L` se conservan como enteros, pero sus significados semánticos individuales todavía no están demostrados.

Esta tabla no es el catálogo `J1`: `J1` contiene grupos y variantes seleccionables `Z/N/Z/K`; `u1` contiene registros auxiliares `Z/M/Z/L` indexados por ID. El handler inbound outer -45/subcmd0 usa `b0/l.u1[k]`, mientras que la selección UI usa `J1` y `Z/K`.

### 226.4. Barrera de versiones antes de cargar recursos

`b0/l.y0()` solo ejecuta la carga local de los cuatro bloques cuando coinciden simultáneamente:

- `d2 == Z1`: datos generales;
- `e2 == a2`: mapa;
- `f2 == b2`: habilidades;
- `g2 == c2`: objetos.

Cuando coinciden, ejecuta `w0()`, `x0()`, `v0()` y finalmente `z0()`, que carga `NR_skill`. Por tanto, tener recibido el catálogo de habilidades no basta por sí solo para afirmar que toda la tabla auxiliar está lista: el cliente sincroniza cuatro versiones antes de ejecutar la carga conjunta.

### 226.5. Conclusiones y límites

- Confirmado: subtipo 7 del handler de recursos procesa el catálogo de habilidades y persiste `NRskillVersion`.
- Confirmado: `J1` y `u1` son estructuras diferentes con funciones diferentes.
- Confirmado: cada variante `Z/K` se indexa en `Z/O.a` por su short `b`.
- Confirmado: `NR_skill` contiene dos arrays de registros `Z/L` por cada `Z/M`.
- Pendiente: significado de los 12 shorts de cada `Z/L`, del byte `Z/L.a` y de los campos no identificados de `Z/N/Z/K`.
- No se asigna significado de gameplay a los UTF descartados ni a campos solo por su posición.

**Fuentes:** `a0/a.smali` (`k(LY/a;)`, `c(DataInputStream)`); `b0/l.smali` (`y0()`, `z0()`); `Z/K.smali`, `Z/L.smali`, `Z/M.smali`, `Z/N.smali`, `Z/O.smali`. Comparación REA #37/#38: todos esos archivos, además de `b0/e.smali` y `b0/y.smali`, coinciden byte a byte. Evidencia del cliente optimizado; no demuestra implementación server-side ni reemplaza contraste con el APK original.


## 227. Ejecución local de habilidades: cooldown, consumo y guardas

**Método principal:** `b0/e.G0(Z/M,int)`. Esta sección separa lo que el cliente aplica localmente de lo que tendría que confirmar el servidor.

### 227.1. Guardas anteriores al uso

La rutina comienza limpiando `L2` y retorna inmediatamente si `O3` está activo. También hay una guarda para la entidad local cuando el tipo de la variante seleccionada es 9: si `L <= M/10`, la rutina no continúa.

En la ruta local, el método revisa relaciones con objetos/entidades vinculados (`E0`, `I0`), estados `w`, flags `N3/L3` y, para el tipo 23, estados adicionales de los objetivos y del propio actor. Estas comprobaciones ocurren antes de la parte de cooldown/consumo; por ello una llamada a `G0` no implica necesariamente un paquete de red.

### 227.2. Cooldown medido con reloj local

Para la entidad local, toma la variante seleccionada `p0:Z/K` y compara:

`System.currentTimeMillis() - K.f` contra `K.e`.

- Si el tiempo transcurrido es menor que `K.e`, marca `K.j = true` y retorna.
- Si ya transcurrió el intervalo, actualiza `K.f` con el reloj actual y continúa.

Esto confirma que `K.e` se utiliza como intervalo de reutilización en milisegundos y `K.f` como marca temporal local. No demuestra que el servidor use exactamente el mismo reloj ni que acepte la activación.

### 227.3. Consumo local del recurso secundario

Después de superar el cooldown, la rutina consulta `K.a.d`, es decir, el campo `d` de la categoría `Z/N` asociada a la variante:

| `Z/N.d` | Operación local sobre `b0/e.K` |
|---:|---|
| 2 | establece el recurso en 1 |
| distinto de 1 y 2 | resta `Z/K.i` |
| 1 | resta `Z/K.i × b0/e.N / 100` |

Después, si el resultado queda por debajo de cero, lo limita a cero.

La operación está demostrada por instrucciones aritméticas del cliente. El nombre semántico exacto del modo `Z/N.d` no está probado; tampoco debe asumirse que el servidor no pueda rechazar, corregir o recalcular el consumo.

### 227.4. Contadores y sincronización local

En la misma ruta se decrementa `U0` de la entidad local, se activa `b0/l.v0`, se pone `b0/l.u0` a cero y se mantienen límites para el recurso secundario. Son efectos locales adicionales asociados a la ejecución, no campos que podamos añadir al paquete de red sin evidencia.

### 227.5. Relación con outer -45

Tras las guardas y actualizaciones locales, la rutina consulta `Z/N.a` y puede llamar a `a0/b.C0(byte)`. Las ramas y bytes ya quedaron enumerados en sección 224. Esto enlaza la definición/categoría local con las notificaciones outbound, pero no demuestra que cada byte sea un comando de activación completo ni que sea el ACK del receptor inbound.

### 227.6. Lo que todavía no podemos afirmar

- No tenemos fórmula de daño autoritativa.
- No tenemos demostración de que `Z/K.i` sea siempre el coste final aprobado por el servidor.
- No conocemos la unidad/semántica de `Z/K.d`, aunque la UI la formatea para mostrarla.
- No se puede equiparar `Z/N.d` con un tipo de energía concreto sin más usos/correlación.
- El cooldown y el consumo observados son comportamiento cliente-side; la autoridad server-side sigue pendiente.

**Fuentes:** `b0/e.smali` método `G0(LZ/M;I)`; `Z/K.smali`; `Z/N.smali`; `b0/l.smali`. REA #37/#38: archivos comparados byte a byte e idénticos. Sin inferencia server-side.


## 228. Selección de registros NR_skill según el ID de habilidad

**Método:** `b0/e.v0(Z/M,int)`. Este método conecta el catálogo/ID de habilidad con la tabla auxiliar `b0/l.u1` documentada en sección 226.

### 228.1. Comportamiento general

- Guarda el registro recibido `Z/M` en `b0/e.B2`.
- Lee su ID `Z/M.a`.
- Para ciertos intervalos de IDs, no conserva directamente el mismo registro auxiliar: selecciona un elemento de `b0/l.u1` y lo guarda en `b0/e.C2`.
- Después guarda el segundo argumento en `E2` y reinicia a cero una serie de contadores/índices de ejecución (`l2`, `u2`, `t2`, `s2`, `r2`, `q2`, `p2`, `o2`, `n2`, `m2`, `s`), además de limpiar referencias auxiliares `v2/w2/x2`.

### 228.2. Intervalos con selección aleatoria

La función `b0/C.j(min,max)` usa `Random.nextInt(max-min)`; el límite superior es exclusivo. El resultado se resta en uno, se limita al intervalo 0..6 y se suma a la base del bloque.

| ID `Z/M.a` | Base en `u1` | Límite superior pasado a Random | Regla especial |
|---:|---:|---:|---|
| 0–6 | 0 | ID + 4 | índice = base + clamp(random(0, ID+4)-1, 0, 6) |
| 14–20 | 14 | ID - 10 | índice = base + clamp(random(0, ID-10)-1, 0, 6) |
| 28–34 | 28 | ID - 24 | si `v3==1`, fuerza directamente índice 105 |
| 63–69 | 63 | ID - 59 | índice = base + clamp(random(0, ID-59)-1, 0, 6) |
| 107–109 | 107 | ID - 103 | índice = base + clamp(random(0, ID-103)-1, 0, 6) |

La fila 28–34 usa la base 28 en modo normal. Si `b0/e.v3 == 1`, el método cambia la base interna a 105 y fuerza el desplazamiento a cero, por lo que siempre elige `u1[105]` en esa rama. No se asigna significado semántico al flag `v3`.

### 228.3. IDs fuera de esos intervalos

Para cualquier ID que no caiga en los intervalos anteriores, `C2` recibe directamente el objeto `Z/M` original. No hay selección aleatoria de `u1` en esa rama.

### 228.4. Importancia para la reconstrucción

- La tabla `NR_skill` no es un simple diccionario de una fila por habilidad: el cliente puede elegir entre varios registros auxiliares para determinados intervalos.
- La selección es aleatoria local y acotada; un emulador no debe reemplazarla por una asociación fija sin comprobar primero el efecto visual/funcional y la rama `v3`.
- El mapeo conecta con `B2/C2`, pero el significado de cada uno de los doce shorts de `Z/L` todavía no está demostrado.
- La selección de un registro auxiliar no equivale a calcular daño ni a confirmar que el servidor aceptó la habilidad.

**Fuentes:** `b0/e.smali` método `v0(LZ/M;I)`; `b0/C.smali` método `j(II)`; `b0/l.smali` método `z0()`; clases `Z/M` y `Z/L`. REA #37/#38: archivos relevantes coinciden byte a byte. Evidencia cliente-side.


## 229. Outer -113 (0x8F): sincronización de dos listas de diez posiciones de habilidades

**Evidencia:** REA #37/#38, clases `b0/y`, `Z/c`, `b0/l`, `a0/b` y `M/a`, comparadas byte a byte entre ambos artefactos.

### 229.1. Estructuras locales

El cliente mantiene dos arrays estáticos de diez elementos cada uno:

- `b0/l.V2: Z/K[10]`
- `b0/l.W2: Z/K[10]`

Cada posición contiene una referencia a una variante `Z/K` disponible o `null`. No se ha demostrado el nombre visible de cada lista; se documentan como dos conjuntos de diez posiciones.

### 229.2. Selección de una variante en una posición

La UI construye callbacks:
- `0x2B71`: recibe `[Z/K, índiceComoString]`, modifica `V2` y llama a `b0/l.D0()`.
- `0x2B70`: recibe `[Z/K, índiceComoString]`, modifica `W2` y llama a `b0/l.E0()`.

Ambos handlers:
1. recuperan el objeto `Z/K` y convierten el índice de texto a int;
2. recorren su array de destino y quitan la misma referencia si ya estaba asignada a otra posición;
3. asignan el objeto a la posición elegida;
4. serializan/sincronizan el array.

Esto evita que la misma referencia `Z/K` ocupe dos posiciones dentro del mismo array. No demuestra que una misma variante no pueda aparecer en ambos arrays.

### 229.3. Payload outbound exacto

`b0/l.D0()` y `b0/l.E0()` convierten sus diez posiciones a diez bytes:

- si la posición está vacía: `-1`;
- si contiene `Z/K`: el byte `Z/K.a.a`, es decir, `Z/N.a` de la categoría asociada.

Después llaman a `a0/b.h(byte[])`. Este método construye outer **-113 (0x8F)** y escribe exactamente diez signed bytes, sin count ni campos adicionales.

El helper `a0/b.h` itera la longitud de `W2`, que es diez. Los arrays `V2` y `W2` tienen ambos longitud diez; por eso las dos rutas producen un payload de diez bytes.

### 229.4. Respuesta inbound outer -113

El dispatcher de gameplay `M/a.V(Y/a)` reconoce outer **-113** y lee exactamente diez signed bytes en un array.

Luego llama, en orden, a:
1. `b0/l.a0(byte[])`: reconstruye `V2[10]`;
2. `b0/l.b0(byte[])`: reconstruye `W2[10]`;
3. `b0/l.Z(byte[])`: actualiza la selección activa de habilidad.

Para cada una de las dos listas, el reconstruidor:
- crea un array nuevo de diez referencias;
- para cada byte recibido, recorre `b0/e.n0`, la lista local de variantes disponibles;
- compara el byte recibido con `Z/K.a.a` (`Z/N.a`);
- si encuentra coincidencia, guarda esa referencia `Z/K` en la posición correspondiente;
- si no encuentra coincidencia, la posición queda `null`.

No hay un count porque la longitud está fijada en diez. El byte `-1` no coincide con los tipos de categoría y por tanto deja la posición vacía.

### 229.5. Selección activa y mensaje adicional

Después de reconstruir las dos listas, `b0/l.Z(byte[])` usa el primer byte recibido para buscar una variante en `b0/e.n0` comparando con `Z/N.a`.

- Si el array es no nulo y tiene datos, busca coincidencia con el primer byte. Si la encuentra, asigna esa variante a `b0/e.p0`; si no la encuentra, conserva la selección activa que ya tuviera (no fuerza la primera).
- Si el array es nulo o está vacío, y existe al menos una variante disponible, usa la primera de `n0`.
- Si después de esa lógica `p0` no es null, llama a `a0/b.r0(int)` con el tipo de la selección que quedó activa.

`a0/b.r0` construye un mensaje outer **+34 (0x22)** con un único signed short: el valor `Z/N.a` de la variante activa. Por tanto, la recepción de outer -113 puede ir seguida de una notificación outbound independiente outer +34.

### 229.6. Límites y reglas para un parser compatible

- Outer -113 tiene payload fijo de diez signed bytes; no añadir un byte de longitud.
- Los bytes representan el tipo `Z/N.a`, no el índice `Z/K.b` del diccionario.
- `-1` representa una posición vacía.
- El servidor devuelve el mismo esquema de diez bytes que el cliente usa para reconstruir ambos arrays.
- El primer byte también participa en la selección activa; la actualización no se limita a guardar dos listas.
- Outer +34 es un mensaje aparte, con un signed short, y no debe fusionarse con el payload -113.
- No se asigna un nombre funcional (barra rápida, preset, página, etc.) a `V2/W2` hasta confirmar la UI exacta.

**Fuentes:** `b0/y.smali` callbacks 0x2B70/0x2B71; `Z/c.smali` método `d()`; `b0/l.smali` métodos `D0()`, `E0()`, `a0([B)`, `b0([B)`, `Z([B)`; `a0/b.smali` métodos `h([B)`, `r0(I)`; `M/a.smali` método `V(Y/a)`. Comparación REA #37/#38: todos los archivos relevantes coinciden byte a byte. Evidencia del cliente; no demuestra la implementación server-side.


## 230. Lista de habilidades del personaje: conjunto completo, conjunto elegible y selección activa

**Método central:** `a0/a.B(Z/K)`. Esta rutina explica cómo una variante resuelta desde `Z/O` se integra en las listas de la entidad local.

### 230.1. Dos colecciones con distinto alcance

Cada `Z/K` procesado se añade siempre a `b0/e.m0`. Esta colección es la lista general de variantes registradas para el personaje y es la que consulta `b0/e.F(Z/N)` para localizar una variante existente por `Z/N.a`.

La misma variante solo se añade a `b0/e.n0` si pasa las guardas de elegibilidad:

1. `Z/N.e` debe ser uno de los valores 1, 2, 3 o 4.
2. Si `Z/N.c == 0`, supera esa parte de la guarda.
3. Si `Z/N.c > 0`, además exige `Z/K.c > 0`.

La colección `n0` es la fuente usada por el reconstruidor de las dos listas de diez posiciones de sección 229. Por eso no todas las variantes presentes en `m0` necesariamente pueden ocupar una posición en `V2/W2`.

No se asigna significado semántico exacto a `N.e` ni a `N.c`; se documentan sus condiciones de inclusión.

### 230.2. Selección activa al registrar variantes

Si `b0/e.p0` todavía es null, la primera variante registrada se convierte en selección activa. Si ya hay una selección y la categoría `Z/N` de la nueva variante es igual a la categoría de la selección actual, la nueva referencia sustituye a `p0`.

Además, si la variante pasa la guarda de elegibilidad, su tipo `Z/N.a` se compara con `b0/e.D0`. Si coincide, el cliente llama a `a0/b.r0(D0)`, que envía outer **+34 (0x22)** con un signed short que contiene ese tipo.

### 230.3. Integración con los paquetes de lista

El dispatcher central `a0/a.n(LY/a)` enruta outer **-30 (0xE2)** a `a0/a.k(LY/a)`. Dentro de ese handler:
- **Subcmd 1:** lee un signed byte que indexa `b0/l.J1` y lo asigna a `b0/e.k0`; después lee un signed int64 en `b0/e.R`, limpia `m0` y `n0` y pone `p0` a null. No se asigna semántica al long `R`.
- **Subcmd 2:** bajo las guardas de estado de entidad existentes, limpia `m0` y `n0`, lee un signed-byte count N y luego N signed shorts. Cada short se resuelve mediante `Z/O.a(short)` y se pasa a `a0/a.B(Z/K)`. Al terminar llama a `b0/l.I0()`.
- **Subcmd 7:** procesa el catálogo de habilidades mediante `a0/a.c(DataInputStream)` y actualiza `NRskillVersion` (sección 226).

Así, outer -30 agrupa varios subcomandos de inicialización/estado/recursos; no debe modelarse como un mensaje de forma única.

### 230.4. Consecuencia para el modelo de datos

- `m0`: variantes recibidas/registradas para el personaje; se usa para resolver la selección actual por tipo.
- `n0`: subconjunto que supera las guardas y se usa para reconstruir las dos listas de diez posiciones.
- `V2/W2`: referencias a elementos de `n0`, serializadas como bytes `Z/N.a` o `-1`.
- `p0`: variante activa actual.
- `D0`: byte/int de tipo que se compara con `Z/N.a`; al coincidir, se notifica con outer +34 y un short.

Esta separación evita el error de modelar todas las variantes recibidas como asignables a las listas rápidas.

**Fuentes:** `a0/a.smali` (`B(Z/K)` y parser `n(LY/a)`); `b0/e.smali` (`F(Z/N)` y campos `m0/n0/p0/D0`); `b0/l.smali` (`a0/b0/Z)); `a0/b.smali` (`r0(I)`). Comparación REA #37/#38: archivos relevantes coinciden byte a byte. El significado de los códigos de categoría sigue pendiente.


## 231. NR_skill: secuencias visuales por etapa, tres capas de sprites y efectos orientados a objetivo (REA #37/#38)

**Objetivo:** seguir los registros `Z/L` de `NR_skill` más allá de su lectura binaria y determinar qué consume realmente el motor de entidad. Se inspeccionaron `b0/e.e1()`, `b0/e.f0(La0/b;)`, `b0/e.H0()`, `b0/l.x0()`, `Z/L`, `Z/b` y `Z/E`.

### 231.1. Qué representa una entrada Z/L dentro de la ejecución

Cada `Z/M` seleccionado contiene dos arrays alternativos de `Z/L` (`c` y `d`). `b0/e.H0()` devuelve uno u otro según `E2 == 0`. La rutina `b0/e.e1()` usa `l2` como índice de etapa actual; cuando el índice está dentro del array, lee el registro actual y prepara recursos/efectos para esa etapa. Al terminar el ciclo de dibujo `b0/e.f0()`, incrementa `l2` en uno.

Esto confirma que los registros `Z/L` no son solo estadísticas: el cliente los consume como una secuencia ordenada de instrucciones visuales/temporales asociadas a la ejecución de una definición `Z/M`. No demuestra que cada registro equivalga a un golpe, ni que cada etapa cause daño.

### 231.2. Recursos de animación: NR_effect y las tres capas

La rutina `b0/l.x0()` carga el archivo local `NR_effect` y crea `b0/l.y1: La0/b[]`.

Formato observado:
1. signed short: cantidad de definiciones.
2. Por definición:
   - signed short consumido y no retenido en el objeto `La0/b`;
   - signed byte: cantidad de frames/entradas `Z/e`;
   - por cada entrada: signed short `Z/e.c` (ID de recurso) y dos signed bytes `Z/e.a` / `Z/e.b` (offsets X/Y).

En cada etapa `Z/L`, el cliente puede seleccionar hasta tres definiciones de `NR_effect`:
- `Z/L.b` selecciona `y1[b-1]` y usa `Z/L.c,d` como offsets X/Y.
- `Z/L.e` selecciona `y1[e-1]` y usa `Z/L.f,g`.
- `Z/L.h` selecciona `y1[h-1]` y usa `Z/L.i,j`.

Los índices cero significan que esa capa no se activa. Las tres capas tienen cursores independientes (`m2`, `n2`, `o2`) y se dibujan mediante `h0/h.b(...)`; al agotar los frames de una capa, el cliente la limpia y reinicia sus offsets/índice. El render invierte el desplazamiento horizontal según la dirección de la entidad.

Por tanto, el descriptor `Z/L` puede coordinar tres secuencias de sprites distintas en una misma etapa. No asignamos nombres como aura, arma o impacto a cada capa porque el código solo prueba su papel como capas de imagen independientes.

### 231.3. Campo k: efecto local o secuencia orientada a un objetivo

Cuando `Z/L.k` es distinto de cero, `b0/e.e1()` toma dos rutas:

- **1–99:** selecciona `b0/l.v1[k-1]`, crea un objeto `Z/b` y lo posiciona inicialmente en `(entidad.p + Z/L.l, entidad.q + Z/L.m)`. `Z/b.b()` actualiza su posición siguiendo la posición del objetivo vinculado (`E0` o `I0`) o del actor, con interpolación y límites de proximidad; al finalizar limpia la referencia `y2` de la entidad. Es una entidad visual móvil asociada al evento, pero no se etiqueta como proyectil de daño sin correlación adicional.
- **100 o superior:** si existe objetivo vinculado, crea `Z/E`. El índice de definición es `k - 100` dentro de `b0/l.w1`, la tabla `Z/d` cargada desde `NR_dart`; el objeto conserva la definición `Z/M`, la entidad emisora y el punto inicial. Calcula dirección/distancia respecto al objetivo y `Z/E.b()` actualiza la trayectoria y la secuencia temporal. Si no hay objetivo y no se cumplen las guardas auxiliares, no se crea ese objeto.

En la ruta `Z/E`, la posición inicial usa `Z/L.l` y `Z/L.m` con ajuste horizontal por escala/dirección. El objeto mantiene estado y una colección de eventos/efectos auxiliares, y puede finalizar limpiando la ejecución de la habilidad. Esto demuestra una ruta visual orientada a objetivo, no una fórmula de daño ni un paquete de impacto específico.

### 231.4. Campo a y límites de interpretación

`Z/L.a` se copia al estado local `b0/e.g0` al comenzar el dibujo de la etapa. El código consulta ese valor en varias guardas de actualización y render, pero todavía no tenemos una tabla semántica que permita traducir cada valor a un nombre de animación/acción.

Los doce shorts de `Z/L` quedan así parcialmente caracterizados por uso directo:
- `a`: valor de estado/modo copiado a `g0`; semántica nominal pendiente.
- `b,c,d`: selector y offsets de la primera capa.
- `e,f,g`: selector y offsets de la segunda capa.
- `h,i,j`: selector y offsets de la tercera capa.
- `k`: selector de ruta de efecto móvil; 1–99 usa `v1`, 100+ usa la ruta `Z/E`.
- `l,m`: offsets de posición inicial del efecto móvil.

### 231.5. Consecuencias para una implementación compatible

- Cargar `NR_skill` y `NR_effect` como tablas diferentes; no mezclar sus índices.
- Preservar el orden de las etapas `Z/L` y la selección del array `Z/M.c` o `Z/M.d`.
- Los índices de `Z/L.b/e/h` son referencias 1-based a `NR_effect`; cero desactiva la capa.
- Cada frame `Z/e` conserva un ID de recurso y offsets X/Y con signedness de byte.
- Las tres capas visuales avanzan de forma independiente.
- Mantener separada la ruta móvil `Z/b` (k=1..99) de la ruta orientada a objetivo `Z/E` (k>=100).
- No convertir una etapa visual en un impacto, daño o consumo de recurso sin evidencia de la ruta server-side.

**Fuentes:** REA #37/#38, archivos `b0/e.smali` (métodos `e1()`, `f0(La0/b;)`, `H0()`), `b0/l.smali` (método `x0()`), `Z/L.smali`, `Z/b.smali`, `Z/E.smali`, `Z/e.smali`, `Z/d.smali`. SHA-256 comparados entre #37 y #38: `b0/e.smali` = `be0f5bcca409ffe9272a9542ac22e08662e86fa8e1c437808db5a397a8e8aba5`; `b0/l.smali` = `aa6840500ca34b1874ea14fcc4c2c4ab277917871030b32f0326a0fe5a48d01d`; `Z/L.smali` = `df5cfe13cc60613c38aad6d2dcc98fabc1bc9236d2a7510f9190decffe5d979b`. Los tres coinciden byte a byte entre ambos artefactos. Evidencia del cliente optimizado; no prueba la lógica server-side ni la semántica de cada ID.


## 232. NR_dart y NR_arrow: descriptores de trayectorias y datos auxiliares de movimiento

**Objetivo:** seguir las tablas que alimentan las rutas móviles de la sección 231 y separar el descriptor de trayectoria de los sprites de efecto.

### 232.1. NR_dart → b0/l.w1 → Z/d

`b0/l.w0()` carga `NR_dart` en `b0/l.w1: Z/d[]`. El parser procesa un signed short con el número de definiciones. Por cada definición lee, en orden:

1. signed short consumido y no retenido;
2. signed short → `Z/d.h`;
3. signed short multiplicado por 256 → `Z/d.i`;
4. signed short → `Z/d.g`;
5. signed short count + ese número de signed shorts → `Z/d.c[]`;
6. signed short count + shorts → `Z/d.d[]`;
7. signed short count + shorts → `Z/d.e[]`;
8. signed short count + shorts → `Z/d.f[]`;
9. signed short count de filas; cada fila contiene signed short count + ese número de shorts → `Z/d.a[][]`;
10. signed short count de filas; cada fila contiene signed short count + ese número de shorts → `Z/d.b[][]`.

Se conserva cada array y su longitud. No se asigna significado nominal a los vectores `d/e/f` ni a las matrices `a/b` sin localizar un consumidor que lo pruebe.

### 232.2. Consumidor confirmado: Z/E

La ruta `Z/L.k >= 100` selecciona `b0/l.w1[k-100]` y crea `Z/E`. En el ciclo `Z/E.b()`:

- `Z/d.h` controla el número de iteraciones de la secuencia;
- la longitud de `Z/d.c[]` se comprueba durante cada iteración;
- el objeto calcula su posición respecto del objetivo vinculado, mantiene un ángulo y actualiza componentes de movimiento con una escala fija de punto fraccional (desplazamientos acumulados y desplazados a la derecha 10 bits);
- si el objetivo deja de existir o el actor/objetivo se aproxima lo suficiente, la ruta termina y limpia la ejecución visual asociada;
- el descriptor se mantiene junto con la definición `Z/M` y la entidad emisora.

Esto confirma que `NR_dart` aporta configuración a una secuencia móvil orientada a objetivo. No prueba que cada iteración corresponda a un impacto ni que el servidor derive daño de estos valores.

### 232.3. NR_arrow → b0/l.v1

`b0/l.v0()` carga `NR_arrow` en `b0/l.v1: La0/b[]`. Formato observado:
1. signed short: cantidad de registros;
2. por registro, un signed short consumido y no retenido;
3. tres signed shorts guardados en un array de tres enteros.

La ruta `Z/L.k` entre 1 y 99 crea un `Z/b` y le pasa `b0/l.v1[k-1]`. En los dos métodos de `Z/b` inspeccionados, el objeto mantiene una posición que se aproxima a la entidad objetivo/actor y se limpia al alcanzar su condición de finalización; el array de tres enteros recibido se conserva como referencia, pero no se encontraron lecturas de sus elementos en esos métodos. Por ello, su papel exacto queda pendiente y no se interpreta como velocidad, daño o animación concreta.

### 232.4. Separación de recursos

| Archivo local | Estructura | Uso confirmado |
|---|---|---|
| `NR_effect` | `b0/l.y1: La0/b[]`, frames `Z/e` | Capas de sprites de las etapas `Z/L` |
| `NR_arrow` | `b0/l.v1: La0/b[]`, tres shorts por registro | Referencia entregada a `Z/b`; semántica interna de los tres shorts pendiente |
| `NR_dart` | `b0/l.w1: Z/d[]`, vectores y matrices | Configuración de la ruta móvil `Z/E` |

Son tres catálogos locales distintos. No intercambiar sus índices ni asumir que el número de un registro en un archivo identifica el mismo registro en otro.

**Fuentes:** REA #37/#38, `b0/l.smali` (`v0()`, `w0()`, `x0()`), `b0/e.smali` (`e1()`), `Z/E.smali`, `Z/b.smali`, `Z/d.smali`. `b0/l.smali` y `b0/e.smali` coinciden byte a byte entre ambos artefactos (SHA-256 registrados en sección 231 para esos archivos). Evidencia cliente-side; no demuestra la semántica server-side ni la interpretación de cada valor de catálogo.


## 233. Outer -60 (0xC4): activación de habilidad dirigida y lista de objetivos (REA #37/#38 optimizados)

**Evidencia:** dispatcher inbound `a0/a.n(Y/a)`, packed-switch con base `-0x46`; índice 10 → `:pswitch_45` → outer signed byte `-60` (`0xC4`). Confirmado en Smali optimizado #37/#38; comparación contra original en curso.

### 233.1. Parser y orden de campos

1. **Actor:** signed int32 entity ID. Si coincide con `b0/e.a0().y`, usa la entidad local; en caso contrario resuelve por `b0/l.D(id)`. Si el ID remoto no existe, cierra el mensaje y retorna.
2. **Posición guardada opcional:** si la entidad tiene `N1:Z/y`, copia su posición actual `p/q` a `g/h`, establece `i=10` y coloca `p/q` en `N1.a/b`.
3. **Índice de habilidad:** unsigned byte, usado directamente como índice en `b0/l.u1:Z/M[]` (catálogo construido desde `NR_skill`).
4. **Modo de activación:** consulta flags de la celda del actor mediante `b0/J.q(p,q)`; si `flags & 0x02 == 0x02`, llama `actor.G0(u1[index],0)`; de lo contrario, llama `actor.G0(u1[index],1)`. El significado nominal de los modos 0/1 no está demostrado; conservar la bifurcación.
5. **Cantidad de objetivos:** signed byte.
   - Si es positiva: lee N signed int32 entity IDs. Cada ID se resuelve al singleton local si coincide con su ID, o a través de `b0/l.D(id)`; guarda las referencias en un array. Si hay al menos una, lo asigna a `actor.M0`, limpia `actor.E0`, pone el primer objetivo en `actor.I0` y ajusta `actor.x` según la posición horizontal del actor respecto del primer objetivo.
   - Si es cero o negativo: no crea ese array; consume dos signed bytes y un signed int32 adicional. El int32 queda como ID de referencia para el bloque opcional siguiente.
6. **Bloque de actualización opcional:** lee un signed byte; solo si vale 1 continúa. Lee otro signed byte (`applyMode`), resuelve el ID de referencia (último ID leído de la lista positiva, o el int32 del caso sin objetivos), y si la entidad existe lee un int64 y dos booleanos. Guarda el int64 en `entity.T`, el primer booleano en `W`, el segundo en `V`, y fuerza `U=false`. Si `applyMode==0`, llama inmediatamente `entity.z(T,0,V,false)`; otros valores dejan la aplicación pendiente o bajo otra ruta no demostrada en este branch.

### 233.2. Efecto de la activación

`G0(Z/M,int)` es el mismo punto de entrada local de ejecución de habilidades ya estudiado en secciones 224–228: aplica sus guardas de estado, objetivo y cooldown; cuando corresponde al jugador local, modifica el recurso secundario según `Z/K`; finalmente prepara la variante seleccionada mediante `v0(Z/M,int)`. Por tanto, outer -60 no es un simple aviso visual: el cliente usa el índice recibido para entrar en el flujo de ejecución de una habilidad sobre la entidad indicada y asocia una lista de objetivos.

No se deduce que el byte índice sea el ID estable de habilidad: en este branch es un índice de array `u1`. Tampoco se atribuye semántica a los modos 0/1 más allá de la llamada exacta.

### 233.3. Particularidad de objetivo local y sincronización

Cuando uno de los IDs de objetivo corresponde al jugador local, existe una rama adicional gobernada por flags globales `c3/a3/b3`: puede emitir `La0/b.i0(-1)` y cambiar `c3`. Esto se registra como efecto de protocolo asociado a esa condición; el significado de `-1` en ese canal no está establecido aquí.

**Límite importante:** con N objetivos, el array `M0` conserva la lista, `I0` apunta al primero, pero la referencia temporal usada por el bloque opcional queda en el último ID leído. No asumir que una actualización `T` posterior corresponde siempre al primer objetivo cuando N>1. Mantener el comportamiento exacto del parser.

**Conclusión:** outer -60 es una notificación server→cliente que activa una habilidad sobre una entidad, aporta índice de definición y selección de objetivos, y opcionalmente transporta una actualización de recurso/estado para una entidad. No es por sí solo una fórmula de daño.

---

## 234. Z/E: seguimiento dinámico del objetivo, animación de trayectoria y condición de llegada (REA #37/#38 optimizados)

### 234.1. Selección y preparación

Cuando una etapa `Z/L` tiene `k >= 100`, `b0/e.e1()` selecciona `b0/l.w1[k-100]` (descriptor `Z/d` de `NR_dart`) y crea `Z/E`. El objeto guarda:
- entidad emisora (`a`);
- descriptor `Z/d` (`b`);
- vector de partículas/trail `Lh0/g` (`c`);
- ángulo actual `d), residuos de punto fijo `i/j), velocidad `f);
- posición actual `g/h);
- referencia a la definición `Z/M` (`l`);
- flag de ejecución `k).

La posición inicial se calcula desde la posición del actor y offsets `Z/L.l/m`, con ajuste horizontal por dirección/escala. El ángulo inicial se calcula hacia el objetivo elegido (`E0`, si existe; si no, `I0`).

### 234.2. Actualización por tick

`Z/E.b()`:
1. Retorna si `k=false`.
2. Elige objetivo `E0` o, en su defecto, `I0`. Si no hay ninguno, llama a `Z/E.a()` para finalizar.
3. Ejecuta hasta `Z/d.h` subpasos por actualización.
4. En cada subpaso, calcula el delta hacia el objetivo usando su posición horizontal y una referencia vertical basada en `g() - f()/2`. El desplazamiento horizontal de destino incorpora un margen de ±10 según la posición del actor respecto al objetivo.
5. Si ambos deltas quedan dentro de 20 unidades, considera alcanzada la proximidad. Si `I0` existe y su flag `f0` está activo, llama a `I0.z(I0.T,0,I0.V,I0.U)`; luego finaliza.
6. Si no llegó, recalcula el ángulo con `b0/C.b(dx,dy)`, gira en pasos de 15 grados (o ajusta directamente cuando la diferencia es menor), aumenta `f` en `0x400` hasta un máximo de `0x2000`, y usa seno/coseno con escala fija de 10 bits. Los residuos se guardan en `i/j`, evitando perder las fracciones entre ticks.

Esto es un efecto visual móvil con dirección recalculada hacia un objetivo que puede moverse; no una interpolación recta a un destino fijo.

### 234.3. Estela y render

Cuando `Z/d.c[]` tiene elementos, cada subpaso crea un `m/p` con edad y posición actual. La edad avanza y cada partícula se elimina al superar la longitud de la secuencia `Z/d.c[]`.

El renderer de entidad (`b0/e.c0(La0/b)`) dibuja `Z/E` usando el descriptor:
- `Z/d.d[]` y `Z/d.c[]`: secuencias de sprites asociadas a las partículas de la estela;
- `Z/d.b[][]` y `Z/d.a[][]`: frames base seleccionados por el contador global de animación;
- `Z/d.e[]` y `Z/d.f[]`: sprites adicionales elegidos alternadamente y sujetos al umbral `Z/d.g`;
- `Z/E.d` (ángulo): selecciona parámetros de orientación en tablas estáticas de `m/n`.

Así, `NR_dart` contiene tanto parámetros que gobiernan la trayectoria como referencias de frames/efectos visuales; no debe reducirse a una tabla de coordenadas.

### 234.4. Finalización y recurso

`Z/E.a()` limpia `actor.z2`, `A2`, `B2`, `C2` y llama `L0()`; según flags/estado puede registrar la posición final en el gestor de mapa `b0/l.j(g,h)`. También contiene condiciones especiales para el estado de actor `z==2` y el rango de ID de habilidad 77–83.

El punto de llegada puede aplicar `I0.T` mediante `I0.z(T,0,V,U)`. La rutina `b0/e.z(long,long,boolean,boolean)` resta sus dos deltas de los recursos `L` y `K), limita ambos a cero y actualiza flags/UI. En el caso de `Z/E`, el segundo delta se pasa como cero. El paquete -60 puede, en su bloque opcional, establecer `T` y los flags; cuando `applyMode==0`, lo aplica inmediatamente. Para otros modos, la ruta de llegada puede aplicar el valor que quede asociado a `I0`. Por la diferencia entre último ID leído y `I0) (primero de la lista), no se presupone que ambos coincidan en listas de varios objetivos.

**Resultado:** se confirma el enlace entre activación de habilidad, selección de objetivo, efecto móvil que sigue al objetivo y una posible aplicación de recurso en la llegada. El cliente no permite concluir que todos los efectos visuales sean daño ni que `T` sea la fórmula de daño; es un delta de recurso recibido del servidor.

**Fuentes:** REA #37/#38 optimizados, `a0/a.smali` método `n(LY/a;)` outer -60, `b0/e.smali` métodos `G0`, `e1`, `c0`, `z`, `Z/E.smali`, `Z/d.smali`, `m/p.smali`. La comparación con el APK original se está ejecutando en GitHub Actions; no declarar aún estos hallazgos como validados en el binario original.


## 235. Integridad de los artefactos REA #37 y #38: el código y los recursos son idénticos

Se compararon directamente los APK contenidos en los dos artefactos descargados y los dos árboles Smali completos extraídos de `decoded-project-optimized.zip`.

### Resultados verificables

- SHA-256 del APK original descargado en ambos workflows: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.
- SHA-256 del APK optimizado #37: `ba8e035a9b95c9efd66c39f0f8f491ed124eb6a0b4eadc4b53587d2071a7206d`.
- SHA-256 del APK optimizado #38: `02945b5e8041903f56e960bdc73ccc2a374d91780dedb4f726d0725cae4db71d`.
- Ambos APK optimizados contienen 3.015 entradas de archivo; se compararon los SHA-256 de cada entrada.
- **3.014 de las 3.015 entradas son idénticas.** La única entrada distinta es `META-INF/ANDROIDD.RSA`, la firma RSA.
- Los dos proyectos decodificados tienen exactamente 580 archivos Smali cada uno; no hay archivos añadidos/eliminados y **los 580 son idénticos byte a byte**.

### Interpretación

La diferencia de SHA-256 del contenedor APK no representa una diferencia del código Smali ni de los recursos empaquetados: en estos dos artefactos se limita al bloque de firma RSA. Por ello, #37 y #38 no deben tratarse como dos revisiones de código independientes. Son dos builds con el mismo contenido de programa/recursos y firmas distintas.

El hash del APK original es idéntico en ambos informes, lo que confirma que los dos workflows partieron de la misma descarga original. Esto no sustituye la comparación de contenido original vs optimizado; esa comparación directa ya se añadió al workflow y está en ejecución.

**Método:** descarga de los dos artefactos, extracción del APK interno y de ambos `decoded-project-optimized.zip`, comparación de entradas ZIP por SHA-256 y comparación recursiva de todos los archivos `.smali`. Evidencia reproducible en el entorno de análisis de esta sesión.


## 236. NR_arrow → Z/b: sprite direccional de tres recursos y movimiento con seguimiento (REA #37/#38 optimizados)

Esta sección corrige y amplía la interpretación provisional de `NR_arrow` en la sección 232. Aunque los métodos de actualización `Z/b.a/b()` no leen los tres enteros de su descriptor, el renderer de entidad sí los consume.

### 236.1. Formato y referencia

`b0/l.v0()` carga `NR_arrow`:
1. signed short: cantidad de registros.
2. Por registro: signed short consumido y no retenido, seguido de tres signed shorts guardados en `La0/b.a` como `int[3]`.
3. Cada registro queda en `b0/l.v1:La0/b[]`.

Cuando `Z/L.k` está entre 1 y 99, `b0/e.e1()` selecciona `v1[k-1]`, crea `Z/b`, guarda la entidad emisora y el wrapper de sprites, asigna `actor.y2` y establece la posición inicial con `actor.p + Z/L.l` y `actor.q + Z/L.m`. El contador `Z/b.a` recibe el valor de duración/vida que calcula la etapa; no renombrarlo como número de impactos.

### 236.2. Consumo de los tres IDs en el renderer

En `b0/e.c0(La0/b)`, el cliente:
- calcula el ángulo desde la posición actual del efecto hacia el objetivo;
- busca el sector angular entre 17 límites de `Z/b.k` (16 sectores);
- usa el índice de sector para consultar `Z/b.j`, que mapea los sectores a los tres slots de sprite con el patrón cíclico 0,1,2,1;
- obtiene el ID elegido desde `Z/b.i.a[int[3]]`;
- usa el valor correspondiente de `Z/b.l` como parámetro adicional de dibujo y llama a `h0/h.b(resourceId,x,y,drawParam,3,renderer)`.

La rutina `h0/h.b` usa el primer entero como clave de recurso gráfico, por lo que queda confirmado que los tres shorts de `NR_arrow` son tres IDs de sprite utilizados por el renderer. No asignamos nombres como punta, cola o fotograma de impacto; el código solo confirma selección direccional de tres recursos.

### 236.3. Movimiento y finalización de Z/b

`Z/b.b()` sigue a `E0` si existe; si no, a `I0`. Para `E0` usa su caja/centro derivado de `j/k/t/u`; para `I0` usa `p/q) y su altura `b0). Si no hay objetivo, limpia `actor.y2`.

El movimiento ajusta `b/c` hacia `d/e`, mantiene residuos `f/g` y aplica pasos por eje según la distancia relativa. Decrementa `a` en cada actualización y limpia el objeto cuando el contador llega a cero o cuando la posición entra en la caja objetivo. Esta ruta no invoca `z()` ni modifica por sí misma `L/K`: es un efecto móvil/visual.

### 236.4. Diferencia entre las dos rutas móviles de Z/L.k

| Selector de `Z/L.k` | Objeto | Catálogo | Comportamiento probado |
|---|---|---|---|
| 1–99 | `Z/b` (`actor.y2`) | `NR_arrow` → `b0/l.v1` | Seguimiento suavizado del objetivo; sprite direccional seleccionado entre tres recursos |
| 100+ | `Z/E` (`actor.z2`) | `NR_dart` → `b0/l.w1` | Trayectoria guiada con ángulo, aceleración fixed-point, estela `m/p` y varias capas de sprites |

Ambas rutas se actualizan desde el ciclo de entidad `b0/e.O0()` y se dibujan desde `b0/e.c0()`, pero mantienen objetos, catálogos y mecánicas separados. No mezclar sus índices.

**Fuentes:** REA #37/#38 optimizados, `b0/l.smali` (`v0()`, `y0()`), `b0/e.smali` (`e1()`, `O0()`, `c0()`), `Z/b.smali`, `Z/E.smali`, `Z/d.smali`, `h0/h.smali`. Los 580 Smali coinciden entre #37/#38 (sección 235). Comparación del original contra optimizado generada por el workflow, todavía pendiente de recuperar el informe completo. 


## 237. Outer -100 (0x9C): respuesta paginada de registros basados en definiciones de objeto (REA #440, APK original)

### 237.1. Enrutamiento y alcance

El dispatcher de gameplay M/a.V(Y/a) contiene el rango packed-switch que comienza en -0x67. Dentro de ese rango, outer -100 (0x9C) llega a :pswitch_8. El método lee el cuerpo como una actualización de datos de lista/colección y escribe en b0/e.x0[][], indexado por un byte recibido. Esta rama existe en el Smali del APK original; no depende de una modificación del optimizado.

### 237.2. Cabecera y selección del slot

Orden exacto de lectura:
1. Llama a b0/H.a() antes de leer el cuerpo.
2. Lee un signed byte slot. Si es negativo, abandona esta rama sin procesar registros.
3. Lee un signed byte y lo guarda en b0/y.N[slot].
4. Lee otro signed byte y lo guarda en b0/y.O[slot].
5. Asigna Z/Y.i4 a b0/y.N2 como cadena de presentación.
6. Lee un unsigned byte recordCount y reemplaza b0/e.x0[slot] por un array de esa longitud.

Los bytes N[slot] y O[slot] se conservan como metadatos separados del conjunto de registros. El código también obtiene ambos valores para uso local; no se les asigna aquí semántica de página actual, página máxima, precio ni estado sin evidencia adicional.

### 237.3. Formato de cada registro

Para cada elemento i de recordCount:
1. Lee un signed short definitionId.
2. Si definitionId == -1, deja el slot correspondiente sin objeto y continúa con el siguiente registro; no consume el resto de campos de ese registro.
3. En otro caso crea Z/l, resuelve definitionId mediante Z/r.a(short) y lo guarda en Z/l.b.
4. Lee, en orden: signed short → Z/l.d; int32 → Z/l.j; int32 → Z/l.k; signed byte → Z/l.o; int32 → Z/l.g; signed byte → Z/l.s.
5. Lee signed byte partCount. Si es exactamente -1, no crea el array de partes. Para cualquier otro valor, crea Z/l.a de ese tamaño y procesa cada elemento mediante a0/a.u(Y/a), que devuelve un Z/o o null.
6. Lee un signed byte extraFlag. Solo si vale exactamente 1 consume cuatro signed shorts y los asigna, en orden, a Z/l.u, v, w y x.
7. Lee un modified UTF y lo guarda en Z/l.y.

El registro referencia definiciones locales Z/q mediante Z/r, igual que otros formatos de objetos ya documentados. Por eso se describe como una colección de registros respaldados por definiciones; no se etiqueta automáticamente como tienda, mercado, inventario o subasta.

### 237.4. Cierre y refresco de interfaz

Después de procesar el array:
- Si el flag local calculado al comienzo de la rama está activo, llama b0/y.I0() sobre Lf0/a.d0.
- Siempre llama b0/y.M0() sobre Lf0/a.c0.
- Reinicia b0/y.h e b0/y.i a cero.

El flag mencionado se calcula a partir de estado local de pantalla (f0/a.T y b0/y.L2), no es un campo del paquete. No debe incorporarse al formato de red.

### 237.5. Límites del parser

- slot y los contadores iniciales son bytes con signedness diferente: slot se lee signed; recordCount se lee unsigned.
- El sentinel definitionId == -1 omite el resto del registro.
- El sentinel partCount == -1 es distinto del sentinel de definición.
- Los cuatro shorts opcionales solo existen cuando extraFlag == 1.
- No reinterpretar los int32/shorts como cantidad, precio, nivel o coordenadas sin rastrear sus consumidores.

**Evidencia:** REA #440, Smali del APK original M/a.smali, método V(LY/a;), rama :pswitch_8; resolución local Z/r.a(S) y estructuras Z/l/Z/q. SHA-256 del APK original: 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448.

## 238. Outer -100: solicitudes salientes y acciones de la interfaz de listas

### 238.1. Serializador común

a0/b.U(byte,int,byte,int,int) crea un mensaje outer -100 (0x9C). El primer campo del payload es siempre un signed byte subcommand. El resto depende de ese byte:

| Subcommand | Campos posteriores, en orden |
|---:|---|
| 0 | signed short (p2), signed byte (p3), int32 (p4), int32 (p5) |
| 1 | signed short (p2) |
| 2 | signed short (p2) |
| 3 | signed short (p2), signed byte (p3), int32 (p4) |
| 4 | signed byte (p3), signed byte (p4) |
| 5 | signed short (p2) |
| otros | solo el byte de subcomando |

La serialización es condicional y no rellena los campos ausentes. Un parser debe conservar exactamente esta estructura; no puede leer siempre los cinco argumentos.

### 238.2. Llamadas confirmadas desde b0/y

- El manejador b0/y.b(String,String) contiene llamadas al subcomando 0 después de convertir texto a entero. La primera ruta observada transmite p2=0, p3=0, el entero convertido como p4 y p5=1. La segunda ruta usa también subcomando 0; sus argumentos deben mantenerse según el bloque de Smali, sin asignarles un significado de negocio aún.
- El callback b0/y.e(int,Object) emite subcomandos 1, 2, 3 y 5 tomando el identificador/campo Z/l.d del registro seleccionado. Para subcomando 3 también aporta un byte e int32 adicionales según la rama.
- Los métodos b0/y.o1() y b0/y.t1() emiten subcomando 4 para cambiar el valor de selección dentro de los arrays N[] y O[]. Los valores enviados se derivan de esos arrays y del índice activo E; el serializador transmite dos bytes.

Esto enlaza el paquete de respuesta de la sección 237 con acciones de una interfaz que mantiene colecciones Z/l y navegación por slots. La función comercial exacta de cada subcomando sigue abierta: el código del cliente permite describir las operaciones y sus argumentos, pero no demuestra cómo las valida o ejecuta el servidor.

### 238.3. Dirección y compatibilidad

El mismo identificador exterior se utiliza en ambos sentidos, pero los cuerpos no comparten una cabecera universal: el cliente antepone un subcomando en sus mensajes salientes; la rama entrante comienza con un slot signed y después sus metadatos/contador. No reutilizar el parser de salida para respuestas ni asumir que el primer byte entrante es un subcomando.

**Comparación original/optimizado en REA #440:** los métodos a0/b.U, M/a.V y b0/y.e son idénticos byte a byte entre ambos proyectos decodificados. La comparación de archivos completos muestra que algunas otras clases sí difieren por las optimizaciones, por lo que esta afirmación se limita a esos métodos concretos.

**Pendiente:** rastrear todos los consumidores de b0/e.x0[][] y Z/l para determinar qué pantalla/servicio representan; rastrear respuestas posteriores a subcomandos 0–5 y el significado de cada campo.


## 239. Outer -100: el conjunto recibido alimenta un menú contextual condicionado por los campos del registro

### 239.1. Selección de la entrada activa

El método b0/y.A() obtiene la entrada activa desde b0/e.x0[ E ][ x0 ] y la conserva en b0/y.T. Si el índice activo es negativo, no construye acciones. La entrada seleccionada es un objeto Z/l, no un ID de entidad del mundo.

El método prepara una colección temporal de acciones Z/c. Las acciones se condicionan por los campos del propio Z/l, por el modo local n0 y por el estado de la interfaz. Esto demuestra que los registros recibidos por outer -100 no son solo filas de presentación: alimentan un menú de operaciones asociado al registro seleccionado.

### 239.2. Ramas observadas en la construcción del menú

- Si Z/l.p es true, la rama exige además Z/l.l > 0 y construye una acción cuyo texto combina la cadena localizada Z/Y.m4 con el valor Z/l.l formateado mediante b0/C.g(long). La acción recibe el objeto Z/l seleccionado.
- Si no se cumple esa rama y el modo local n0 == 4, construye tres acciones separadas con textos Z/Y.e2, Z/Y.d1 y Z/Y.f2.
- En la rama general, si Z/l.j == 0 y Z/l.k == 0, consulta Z/l.i. Cuando i != 0, genera una acción con texto compuesto por Z/Y.l4, el valor i formateado y Z/Y.Y4. Cuando i == 0, genera otra acción con las cadenas Z/Y.e2 y Z/Y.e4.
- En otra rama, cuando el campo de tipo/estado Z/l.j == 8, las opciones dependen de si Z/l.j y Z/l.k son positivos; los valores se presentan con Z/Y.m4 y cadenas localizadas distintas (Z/Y.u1 y Z/Y.v1).
- Las ramas restantes también usan j/k y el estado n0 para decidir qué acciones agregar. No se asigna significado de dominio a esos campos únicamente por su uso en las condiciones.

Los identificadores de callback de estas acciones son constantes locales de la interfaz. No se deben confundir con identificadores de paquete. El mapeo completo de cada callback a su handler y, desde allí, a los subcomandos salientes de outer -100 requiere una correlación adicional; no se presume que todos los callbacks construidos por A() terminen en el mismo método de envío.

### 239.3. Implicaciones para el modelo de datos

La respuesta outer -100 tiene tres niveles distintos:
1. Slot de colección y metadatos N/O.
2. Registro Z/l con referencia a una definición Z/q y campos numéricos/flags propios.
3. Menú contextual calculado localmente a partir de la entrada activa y del modo de interfaz.

Por tanto, el servidor entrega datos que condicionan las operaciones disponibles, pero el cliente construye localmente la presentación y las acciones. Un servidor compatible tendrá que preservar los campos que el cliente consulta, aunque su semántica comercial exacta siga sin estar establecida.

**Evidencia:** REA #440, APK original, b0/y.smali método A()V y M/a.smali método V(LY/a;)V. El método A()V de b0/y es idéntico byte a byte entre original y optimizado. No se infiere que la pantalla sea tienda, mercado, inventario ni sistema de intercambio.

**Pendiente:** correlacionar cada callback Z/c con su handler efectivo; resolver las cadenas localizadas Z/Y y los consumidores de Z/l.j/k/i/l/p; determinar cuáles de las acciones generan outer -100 y qué respuestas reciben.


## 240. Outer +6 (0x06): acciones indexadas del menú contextual y actualización de tres contadores

### 240.1. Serializador de solicitud

El método a0/b.g(byte,int) construye outer +6 (0x06) con exactamente:
1. signed byte actionCode
2. signed short selectedValue

No hay un segundo campo de longitud variable en este serializador. La conversión de int a short ocurre en DataOutputStream.writeShort, por lo que deben conservarse sus 16 bits bajos.

### 240.2. Tres acciones de menú correlacionadas

En b0/y.A(), cuando el modo local n0 == 4, se construyen tres acciones con las cadenas localizadas Z/Y.e2, Z/Y.d1 y Z/Y.f2. b0/y.e(int,Object) correlaciona sus callbacks:
- callback 0x7531 → a0/b.g(0, b0/y.x0)
- callback 0x7532 → a0/b.g(1, b0/y.x0)
- callback 0x7533 → a0/b.g(2, b0/y.x0)

Por tanto, el valor enviado como short es el índice seleccionado x0 de la colección visible, no el ID de entidad del mundo ni el ID de definición Z/q. El código demuestra tres acciones distintas sobre el elemento seleccionado, pero no resuelve el significado textual/comercial de las opciones.

Otra ruta de b0/y.e() usa callback 0xBB8 y envía a0/b.g(0, Z/q.a), donde el segundo campo sí es el ID de definición del objeto. No mezclar ese caso con las tres acciones indexadas por x0.

### 240.3. Respuesta entrante con el mismo outer ID

El dispatcher a0/a.n(Y/a), después de delegar el paquete al dispatcher M/a.V, reconoce outer +6 y ejecuta la rama :cond_16e. El cuerpo entrante es distinto del saliente y se lee así:
1. signed int64 → b0/e.h0
2. signed int32 → b0/e.i0
3. signed int32 → b0/e.j0

Después genera tres representaciones de texto:
- b0/e.a desde h0 mediante b0/C.f(long)
- b0/e.b desde i0 convertido a long y pasado a M/a.G(long)
- b0/e.c desde j0 convertido a long y pasado a M/a.G(long)

Finalmente llama f0/a.j() para refrescar la interfaz.

No hay byte de subcomando en esta respuesta. No reutilizar el parser de solicitud. Los nombres de campos no establecen por sí solos si son monedas, puntos, experiencia, saldo o estadísticas; se documentan como tres contadores/valores de perfil mostrados en UI hasta rastrear sus consumidores y etiquetas.

### 240.4. Dirección y compatibilidad

Outer +6 es bidireccional, con formatos independientes:
- cliente → servidor: byte de acción + short de selección/definición;
- servidor → cliente: long + int + int, que actualizan tres campos locales y refrescan UI.

**Evidencia:** REA #440, APK original, a0/b.smali método g(BI)V; b0/y.smali métodos A()V y e(ILjava/lang/Object;)V; a0/a.smali método n(LY/a;)V rama :cond_16e. Los métodos g(BI), b0/y.A() y b0/y.e() se compararon byte a byte entre ambos árboles. La rama de lectura de a0/a.n se inspeccionó en el APK original; como el método completo contiene diferencias en el proyecto optimizado, no se afirma aquí identidad byte a byte de ese bloque.

**Pendiente:** resolver las etiquetas localizadas e2/d1/f2 y a/b/c; rastrear todos los consumidores de h0/i0/j0; correlacionar el resto de callbacks del mismo menú con sus paquetes.


## 241. Menú contextual: callbacks adicionales y separación de las familias outer +6, +7, -50 y -51

### 241.1. Acciones sobre una definición Z/q

El callback 0xBB8 recibe un Z/l y envía a0/b.g(0, Z/q.a): outer +6 con actionCode 0 y el short de la definición local.
El callback 0xBB9 también toma Z/q.a y envía outer +6 con actionCode 1. Antes de enviarlo configura una confirmación visual usando la cadena localizada Z/Y.v0 y fija un vencimiento local de 5.000 ms en b0/w.h. El temporizador pertenece a la interfaz; no se transmite como campo del paquete.
Los callbacks 0xBBC y 0xBBD también terminan en a0/b.g(byte, definitionId), pero el valor concreto del byte procede de un registro local reutilizado en el método; no se le asigna semántica sin reconstruir todas las ramas previas.

### 241.2. Outer +7 (0x07): operación con dos bytes y un short

El serializador a0/b.o0(byte,byte,short) construye outer +7 con exactamente tres campos: signed byte, signed byte, signed short.

Callbacks confirmados:
- 0xBBA: usa el estado calculado por b0/y.i(x0,z0,inventory) y los helpers g/h para determinar un índice. Envía primer byte 0, segundo byte igual a 1 XOR el booleano de disponibilidad y el índice como short. La operación se calcula contra b0/e.v0, por lo que el índice es de esa colección local, no un ID de entidad.
- 0xBBB: recibe un Z/n y envía primer byte 1, segundo byte Z/n.c convertido a byte y short Z/n.a.

La respuesta entrante outer +7 no queda emparejada aquí con un parser de datos equivalente: la rama inicial del dispatcher a0/a.n salta al flujo común sin un cuerpo de lectura sustantivo en el punto inspeccionado. Esto es evidencia limitada al dispatcher y no prueba que el servidor no envíe otra notificación relacionada por otro outer ID.

### 241.3. Otras acciones del mismo manejador de UI

- Callback 0xFA0 recibe La/a y llama a0/b.m(2, La/a.a, ""). El serializador genera outer -51 (0xCD) con byte 2, modified UTF vacío e int32 con el campo a.
- Callback 0xFA1 recibe La/a, actualiza el estado de interfaz y construye outer -50 (0xCE) manualmente con un único int32 La/a.a.

Estas dos rutas no usan el serializador outer -100 ni deben fusionarse con +6/+7. La semántica de La/a y de los valores enviados requiere rastrear sus definiciones y el origen de los objetos.

### 241.4. Mapa de callbacks confirmado

| Callback UI | Objeto de entrada | Mensaje saliente |
|---|---|---|
| 0xBB8 | Z/l → Z/q.a | +6: byte 0 + short definitionId |
| 0xBB9 | Z/l → Z/q.a | +6: byte 1 + short definitionId, con confirmación local de 5 s |
| 0xBBA | estado/índice en b0/e.v0 | +7: byte 0 + byte derivado de disponibilidad + short índice |
| 0xBBB | Z/n | +7: byte 1 + byte Z/n.c + short Z/n.a |
| 0xBBC / 0xBBD | Z/l → Z/q.a | +6: byte tomado de variable local + short definitionId |
| 0xFA0 | La/a.a | -51: byte 2 + UTF vacío + int32 |
| 0xFA1 | La/a.a | -50: int32 |

La tabla documenta el enlace de cliente entre callback y serializer, no la operación server-side ni su resultado.

**Evidencia:** REA #440, APK original, b0/y.smali método e(ILjava/lang/Object;)V; a0/b.smali métodos g(BI)V, o0(BBS)V y m(IILjava/lang/String;)V. Los serializers g/o0/m y el manejador b0/y.e se compararon con el proyecto optimizado; no se atribuye semántica a los códigos de callback por su valor numérico.

**Pendiente:** seguir los handlers de respuesta de +6, +7, -50 y -51; identificar La/a y Z/n; resolver los callbacks 0xBBC/0xBBD y las cadenas Z/Y.v0.


## 242. Outer -50 (0xCE): colección de registros La/e con reemplazo, eliminación y actualización

### 242.1. Enrutamiento y modo

El dispatcher a0/a.n(Y/a) mapea outer -50 al bloque :pswitch_18. El cuerpo comienza con un signed byte mode:
- mode 0: reemplaza la colección visible b0/y.Y por una lista completa.
- mode 1: elimina una entrada por índice.
- mode 2: actualiza/reemplaza una entrada existente por su ID.

No se lee una longitud común fuera de cada modo.

### 242.2. Registro La/e

En mode 0 y mode 2 se crea La/e y se leen, en orden:
1. int32 → a
2. signed short → b
3. signed short → c
4. signed short → d
5. signed short → e
6. modified UTF → f
7. signed byte → g
8. modified UTF → h
9. int32 → i
10. int32 → j
11. int32 → l
12. int32 → se transforma con LM/a.o(int) a String y se guarda en m

Los campos son datos opacos del registro hasta completar el rastreo de sus consumidores. No traducirlos a nivel, precio, tiempo, clase o estado por su tipo numérico.

### 242.3. Mode 0: reemplazo completo

1. Lee signed byte count.
2. Crea un array/lista nueva b0/y.Y.
3. Lee count registros La/e con el formato anterior.
4. Activa D0=true, B0=false y C0=false.
5. Ajusta R a tamaño de la lista + 2.
6. Llama b0/y.Q() para reconstruir/refrescar la pantalla.

El contador es signed byte, no unsigned byte.

### 242.4. Mode 1: eliminación por índice

Lee un signed byte index, elimina ese elemento de b0/y.Z y decrementa b0/y.R. Después llama b0/y.Q(). Esta rama opera sobre Z, no sobre Y; mantener separadas ambas colecciones.

### 242.5. Mode 2: actualización por ID

Lee un registro La/e completo. Busca en b0/y.Z otro registro cuyo campo a coincida con el nuevo a:
- Si lo encuentra, elimina el anterior e inserta el nuevo en la misma posición.
- Si el ID coincide con el ID de la entidad local, copia el nuevo campo g a b0/e.a0.
- Si no encuentra coincidencia, esta rama no lo añade a la colección; termina sin insertar.

El comportamiento de mode 2 es una actualización in-place por ID, no una operación de append.

### 242.6. Relación con solicitudes salientes

El callback 0xFA1 de b0/y.e envía outer -50 con un solo int32 La/a.a. El parser entrante -50, sin embargo, empieza por mode byte y puede transportar una lista o mutación. Son formatos direccionales distintos. No asumir que el int32 solicitado es el único dato de respuesta.

**Evidencia:** REA #440, APK original, a0/a.smali método n(LY/a;)V rama :pswitch_18; b0/y.smali callback e(ILjava/lang/Object;)V; modelo La/e. El dispatcher completo a0/a.n contiene diferencias respecto al optimizado, por lo que este formato se registra como observado en el APK original y no como bloque byte-idéntico entre builds.

## 243. Outer -51 (0xCD): evento tipado La/c y cola local limitada

### 243.1. Enrutamiento

Outer -51 llega a :pswitch_19 dentro de a0/a.n(Y/a). El handler llama La/a.q(message,0), que crea un objeto La/c. Después, si la pantalla activa y sus flags coinciden con determinadas condiciones, refresca b0/y.Q().

### 243.2. Prefijo común de La/c

La rutina a0/a.q lee:
1. signed byte type → La/c.b
2. int32 → La/c.a (ID)
3. int32 → La/c.c
4. modified UTF → La/c.d
5. signed byte → La/c.h
6. int32 → se le suma 1.000.000.000, se convierte a long y se guarda en La/c.e

El int32 del paso 6 no se conserva como valor bruto: el cliente suma exactamente 0x3B9ACA00 antes de guardarlo.

### 243.3. Variantes por type

- type 0: lee un modified UTF adicional, lo transforma en array de líneas según el alto disponible de la UI y lo guarda en La/c.f; luego lee signed byte → La/c.g. Activa el flag global b0/l.Z2.
- type 1: lee dos signed bytes → La/c.j y La/c.k; luego lee un byte de flag. Si vale exactamente 1, activa b0/l.Z2. Si el ID c coincide con el ID local, compara j/k y puede adjuntar una cadena localizada Z/Y.w2. Si existe el panel s0, llama b0/y.u1(j,k).
- type 2: si el campo b0/e.a0 del jugador local vale cero, activa Z2 y asigna a La/c.l dos cadenas localizadas Z/Y.o1 y Z/Y.x2.
- otros valores: no se documenta una rama específica de campos adicionales.

### 243.4. Cola, deduplicación y límite

La/c.a(La/c,int,boolean) administra la colección estática La/c.m:
- busca registros con el mismo ID a;
- si encuentra el mismo ID, elimina el anterior y coloca el nuevo en la posición previa o al principio, según el booleano;
- durante el recorrido elimina entradas cuyo k no es cero y cuyo j == k;
- si no hay coincidencia, agrega al final cuando el argumento de posición vale -1 o inserta al principio en otro caso;
- limita la colección a 20 elementos, eliminando el último cuando se supera el máximo.

Esto confirma una cola/lista local de eventos o avisos tipados con deduplicación por ID y expiración/terminación basada en j/k. No asigna por sí solo un nombre de producto a la pantalla.

### 243.5. Relación con el mensaje saliente

El callback 0xFA0 envía outer -51 mediante a0/b.m(2, La/a.a, ""): byte 2, modified UTF vacío e int32 ID. La respuesta -51 tiene un formato tipado mucho más amplio; no es un eco de esa solicitud. La asociación funcional exacta entre La/a y La/c permanece abierta.

**Evidencia:** REA #440, APK original, a0/a.smali método n(LY/a;)V ramas :pswitch_19 y :pswitch_18; a0/a.q(LY/a;I)V; a/c.smali métodos a(La/c;IZ)V y render/interaction; b0/y callback e(ILjava/lang/Object;)V.

**Pendiente:** rastrear el origen de La/a, las cadenas localizadas por type, el renderer La/c.b(La0/b) y la pantalla b0/y.Q(); determinar si la cola La/c y la colección La/e pertenecen al mismo servicio o a subsistemas distintos.


## 244. b0/y.Q: separación de las tres colecciones UI y confirmación de la vista de avisos

### 244.1. Selección de la fuente por flags

El método b0/y.Q() recalcula la pantalla a partir de flags independientes. No trata X, Y, Z y La/c.m como una única colección:
- Si B0=true, el número de filas se calcula como 2 + X.length cuando X existe y el título V0 usa Z/Y.g3.
- Si D0=true, limpia W0, selecciona Y cuando está disponible y, en caso contrario, Z. R se calcula como tamaño de esa colección + 2. El título V0 combina Z/Y.V2 con el nombre de la entidad guardado en U.c o, si U es null, el nombre de la entidad local b0/e.Z.c.
- Si C0=true, R se calcula como La/c.m.size + 2, el título V0 se toma de Z/Y.Z y W0 se limpia.

Después calcula el área desplazable con R × e - r0, restaura el scroll desde l[E], y limita h/i al rango válido.

### 244.2. Correlación con los paquetes anteriores

- Outer -50/mode0 pone D0=true, reemplaza Y y llama Q(): la vista selecciona el conjunto de registros La/e recién recibido.
- Outer -50/mode1/mode2 modifican Z; Q() solo selecciona Z cuando Y no está disponible en esa rama.
- Outer -51 actualiza La/c.m. Cuando C0=true, Q() presenta esa cola bajo el título localizado Z/Y.Z.

Esto demuestra que la lista La/c es una vista distinta de la colección La/e, aunque ambas se administren desde el mismo controlador b0/y. La asociación de La/c con avisos/eventos se refuerza porque usa una cola limitada, deduplicada por ID, con tipos y textos; no se asigna un nombre de producto más específico.

### 244.3. Otros datos aún separados

La ruta B0/X usa un array de La/a y un título diferente. No se debe mezclar con La/e ni con La/c. La configuración U0 de pestañas/acciones también depende del estado local de la entidad y del tamaño de Z, por lo que la interfaz no se puede reconstruir únicamente a partir de la lista entrante.

**Evidencia:** REA #440, APK original, b0/y.smali método Q()V; a0/a.smali ramas outer -50/-51. El método Q()V es lógica local de presentación y no constituye un paquete de red.

**Pendiente:** identificar el propósito de La/e y La/a, localizar los callbacks de navegación entre B0/D0/C0, y rastrear las cadenas Z/Y.g3, V2 y Z.


## 245. La/e: consumidor de detalle y campos visibles en la ficha local

### 245.1. Apertura de detalle

b0/y.k(La/e) construye una ficha de detalle local para un registro La/e. No envía directamente un paquete en este método: prepara texto, un objeto m/b de presentación y un array auxiliar u0.

### 245.2. Campos consumidos

El método consume los campos del registro de esta forma:
- f y h se incorporan como texto de la ficha.
- l se presenta junto a la etiqueta localizada Z/Y.I2.
- k se presenta junto a Z/Y.J2.
- i se presenta junto a Z/Y.L2 y Z/Y.O2.
- j se presenta junto a Z/Y.M2 y Z/Y.O2.
- m se presenta junto a Z/Y.R2.
- b, d y e se copian, en ese orden, a un array int[] guardado en b0/y.u0.

El método usa además g para seleccionar ramas de formato y prefijos. No se asigna significado de negocio a los campos por las etiquetas internas: las cadenas Z/Y requieren recuperar el catálogo de idioma para traducirlas con seguridad.

### 245.3. Resultado para el modelo de protocolo

La respuesta outer -50 entrega registros que el cliente usa para construir una ficha con al menos dos textos libres, cuatro valores etiquetados, un valor textual final y un triple de shorts conservado por separado. El array b0/y.u0 es derivado local, no un bloque adicional de red.

**Evidencia:** REA #440, APK original, b0/y.smali métodos k(La/e;)V y X(La0/b;)V; el método k consume los campos descritos y X dibuja el panel/listado. No se infiere que los valores sean precios, estadísticas, monedas o niveles.

**Pendiente:** recuperar las cadenas localizadas Z/Y.I2/J2/L2/M2/O2/R2 y rastrear b0/y.u0 para interpretar el triple b/d/e.


## 246. La/c: renderer de eventos y tres presentaciones tipadas

### 246.1. Estilo visual y posición

La/c.b(x,y,renderer) selecciona el estilo tipográfico según el byte h:
- h==0 → Lh0/j.l
- h==1 → Lh0/j.s
- h==2 → Lh0/j.r
- otros → estilo por defecto Lh0/j.q

La selección de estilo es independiente del type b del evento.

### 246.2. type 0: texto con cuerpo multilínea y valor auxiliar

- Dibuja d como texto principal.
- Dibuja la primera línea de f; si f tiene más de una línea, añade “...” en la vista compacta.
- Dibuja i convertido por LM/a.u(int), seguido de la cadena localizada Z/Y.z3.
- El layout usa posiciones relativas al panel y a la altura de la pantalla.

### 246.3. type 1: contador j/k

- Dibuja d como texto principal.
- Dibuja j/k en formato “j/k”.
- Añade Z/Y.N2, el valor i formateado mediante LM/a.u(int) y Z/Y.z3.

El renderer presenta explícitamente un par de progreso/contador; no se asigna significado de misión, descarga, experiencia o grupo sin localizar las etiquetas.

### 246.4. type 2: texto y etiqueta

- Dibuja d.
- Añade la cadena localizada Z/Y.q3 en una segunda posición.

No se leen campos adicionales en este renderer para type 2.

### 246.5. Consecuencia

La cola La/c no es una colección homogénea de cadenas. Tiene un type que selecciona plantillas de render, un estilo separado h y campos auxiliares que se consumen de forma condicional. Un cliente compatible debe preservar type, h y el orden exacto del parser, aunque las cadenas localizadas no estén traducidas.

**Evidencia:** REA #440, APK original, a/c.smali método b(IILa0/b;)V y a0/a.q(LY/a;I)V. Es una interpretación de la presentación cliente, no una afirmación sobre el nombre del servicio server-side.


## 247. Valores recibidos por outer +6: comprobaciones locales de suficiencia frente a requisitos de registros

### 247.1. Uso de h0

El renderer b0/y.p0(La0/b) compara b0/e.h0 (long recibido por outer +6) con el campo Z/l.j del registro que se está mostrando. La comparación cambia la presentación/estado de la opción cuando h0 es menor que j. Esto confirma que h0 funciona como un valor disponible que el cliente contrasta con un requisito numérico del registro.

### 247.2. Uso de i0 y j0

El mismo renderer compara b0/e.i0 con Z/l.k y cambia el estilo según la comparación. Además, b0/y.C() suma i0 + j0 y compara el resultado con un umbral local; si no alcanza, muestra la cadena localizada Z/Y.q4.

Por tanto, los tres campos actualizados por outer +6 no son solo valores de perfil mostrados pasivamente: al menos h0 e i0 intervienen en verificaciones locales de suficiencia, mientras i0+j0 interviene en otra condición. Esto es compatible con recursos/saldos/contadores de requisitos, pero no permite nombrar la moneda ni el tipo de recurso sin resolver Z/Y y el contexto de la pantalla.

### 247.3. Implicación para un servidor compatible

Al responder outer +6, el servidor debe enviar los tres valores en el orden long,int,int y mantenerlos coherentes con los requisitos j/k que entrega en registros Z/l. Si se envían valores incompatibles, el cliente puede mostrar acciones como no disponibles o cambiar su presentación aun cuando la lista de registros sea correcta.

**Evidencia:** REA #440, APK original, b0/y.smali métodos p0(La0/b;)V y C()V; respuesta outer +6 en a0/a.smali :cond_16e. La interpretación se limita a comparaciones numéricas de disponibilidad y no identifica moneda/XP/estadística concreta.


## 248. Outer -43 (0xD5): solicitud condicional de acción y diálogo de confirmación entrante

### 248.1. Serializador cliente → servidor

a0/b.K0(byte,byte,byte,short) crea outer -43 (0xD5). Su cuerpo exacto:
1. signed byte p1
2. signed byte p2
3. signed byte p3
4. solo si p3 == -1, signed short p4

El serializador no escribe el short cuando p3 tiene cualquier otro valor. Además, si la entidad local tiene w == 14, retorna sin enviar nada.

### 248.2. Llamadas locales observadas

- b0/l.Q0() envía variantes de tres bytes cuando selecciona o restablece determinados slots de la interfaz. En las ramas observadas pasa (0,0,0) o (0,1,slotIndex); como el tercer byte no es -1, no se escribe el short.
- b0/l.z() recorre b0/e.t0, busca la primera entrada cuyo Z/q.b == 6 y, si supera los guards locales, envía (0,1,-1,definitionId) incluyendo el short final. Los guards incluyen O3=false, L3=false, z3<=0 y un intervalo local de 10 segundos desde el último envío. Después invoca dos rutinas locales m/o.d(11,player,5) y m/o.d(104,player,4), y actualiza la marca de tiempo.
- Estos caminos demuestran dos formas del mismo protocolo: selección por índice sin short y acción asociada a una definición con short. No se asigna todavía significado funcional a los códigos ni a la categoría Z/q.b==6.

### 248.3. Respuesta servidor → cliente

a0/a.n(Y/a) mapea outer -43 al bloque :pswitch_13. Lee exactamente:
1. signed byte actionType
2. signed byte valueB
3. signed byte valueA
4. modified UTF message

Llama b0/y.S(actionType,message,valueB,valueA). Ese método crea Z/n con c=actionType, b=valueB y a=valueA, y abre un diálogo con dos acciones localizadas:
- Z/Y.g1 → callback 0x7D4
- Z/Y.h1 → callback 0xFA5

El callback 0x7D4 transforma Z/n en otra solicitud outer -43:
- primer byte = 3 si Z/n.c == 0; en otro caso 1;
- segundo byte = Z/n.b;
- tercer byte = Z/n.a;
- no escribe short final porque el tercer byte no es -1.

El callback 0xFA5 solo refresca la UI mediante f0/a.j(); no envía un paquete.

### 248.4. Dirección y compatibilidad

Outer -43 es bidireccional, pero los cuerpos no son simétricos:
- cliente → servidor: tres signed bytes y un short condicional según el tercer byte;
- servidor → cliente: tres signed bytes y modified UTF; provoca un diálogo que puede generar una segunda solicitud de tres bytes.

El texto del servidor se presenta en el diálogo, por lo que un servidor compatible debe preservar el modified UTF y los bytes de control aunque el cliente no exponga sus etiquetas semánticas.

**Evidencia:** REA #440, APK original, a0/b.K0(BBBS)V; b0/l.Q0()V y z()V; a0/a.n(LY/a;)V :pswitch_13; b0/y.S(BLjava/lang/String;BB)V y b0/y.e(ILjava/lang/Object;)V callbacks 0x7D4/0xFA5. El parser entrante se registra como observado en el APK original.

**Pendiente:** identificar la traducción de Z/Y.g1/h1, el significado de Z/q.b==6 y las consecuencias de actionType 0/1/3 en el servidor.


## 249. Outer -44 (0xD4): catálogo/lista por modo con registros Z/l de formato variable

### 249.1. Enrutamiento y cabecera

a0/a.n(Y/a) mapea outer -44 al bloque :pswitch_14. Antes de leer el payload calcula un flag de presentación a partir de f0/a.T y b0/y.L2; ese flag no viene del servidor.

Orden de lectura:
1. signed byte mode
2. unsigned byte slotCount
3. reemplaza b0/e.x0 por una matriz [slotCount][]
4. crea b0/y.M con dos columnas y slotCount más un slot local opcional
5. si mode==2, crea arrays N[] y O[] de longitud slotCount

Por slot:
- lee modified UTF y lo separa por saltos de línea en uno o dos textos;
- si mode==2, lee además un unsigned byte y lo guarda en N[slot];
- lee unsigned byte itemCount y crea b0/e.x0[slot] de ese tamaño.

El texto se conserva en b0/y.M; si el split produce una sola línea, la segunda columna se inicializa a cadena vacía. Cuando el flag local requiere una pestaña adicional, el cliente la añade con Z/Y.V1.

### 249.2. Registro Z/l y campos dependientes de mode

Para cada registro:
1. lee signed short definitionId;
2. si es -1, omite el resto del registro y sigue con el siguiente;
3. si no, crea Z/l y resuelve Z/q mediante Z/r.a(definitionId);
4. lee campos adicionales según mode:

| mode | Campos adicionales leídos |
|---:|---|
| 0 | int32 → Z/l.j; int32 → Z/l.k |
| 1 | int64 → Z/l.i |
| 2 | signed short → Z/l.d; int32 → Z/l.j; int32 → Z/l.k; signed byte → Z/l.o; int32 → Z/l.g; signed byte → Z/l.s |
| 3 | marca Z/l.p=true; signed short → Z/l.n; int32 → Z/l.l |
| 4 | modified UTF → Z/l.q |
| 8 | int32 → Z/l.j; int32 → Z/l.k; int32 → Z/l.g |
| otros | no se observa bloque adicional específico antes de los campos comunes |

Después de esos campos, para todos los modos:
- lee unsigned byte partCount; si es >0, crea Z/l.a y lee cada Z/o mediante a0/a.u(Y/a);
- lee signed byte y asigna Z/l.t = (value != 0);
- lee signed byte extraFlag; si vale exactamente 1, lee cuatro signed shorts y los asigna a Z/l.u/v/w/x;
- si mode==2, lee además modified UTF y lo asigna a Z/l.y.

El sentinel definitionId -1 omite también todos estos campos comunes. No reinterpretar los modos como categorías comerciales hasta localizar las etiquetas y sus consumidores.

### 249.3. Construcción de interfaz

Al terminar:
- si el flag local de presentación está activo, el cliente puede crear una segunda instancia b0/y para la vista secundaria; el camino depende de mode==2;
- copia b0/y.M a la estructura de pestañas P[1], con una selección distinta de filas cuando mode==2;
- llama b0/y.k1(mode) y b0/y.n1() para configurar/refrescar la vista.

El paquete -44 es una carga de datos para la interfaz de listas: entrega títulos/filas y registros Z/l tipados por mode. No se ha identificado todavía el mensaje saliente que lo solicita ni si es una respuesta directa a outer -100.

### 249.4. Diferencia frente a outer -100

Outer -44 y outer -100 comparten el destino b0/e.x0 y el modelo Z/l, pero sus estructuras son distintas:
- -44 comienza con mode + slotCount y usa un esquema variable por modo, además de textos de pestaña.
- -100 comienza con slot + dos bytes de metadatos + recordCount y tiene un formato de registro fijo con campos opcionales.

No reutilizar el parser de -100 para -44 ni asumir que ambos mensajes describen la misma pantalla.

**Evidencia:** REA #440, APK original, a0/a.smali método n(LY/a;)V rama :pswitch_14; Z/r.a(S), a0/a.u(Y/a), b0/y.k1(I) y b0/y.n1(). La rama se registra como observada en el APK original.

**Pendiente:** identificar el emisor/request que dispara -44; traducir las cadenas de pestañas por mode; rastrear los campos q/n/l/i y el uso de N/O en las vistas posteriores.


## 250. Outer -45 (0xD3): actualización tipada de estado por entidad

### 250.1. Enrutamiento y prefijo común

a0/a.n(Y/a) mapea outer -45 al bloque :pswitch_15. El prefijo común es:
1. signed byte subtype
2. int32 entityId
3. signed short baseValue

Resuelve entityId contra el singleton local b0/e.a0() o el registro de entidades b0/l.D(entityId), según corresponda. Los subtipos especiales 20 y 21 consumen extensiones propias antes de continuar con el resto del flujo.

### 250.2. subtype 20: llamada a b0/e.h

Después del prefijo lee, en orden:
1. signed byte rawA
2. signed byte rawB
3. signed short rawC
4. signed byte booleanRaw, convertido a boolean (cero=false, distinto de cero=true)
5. signed byte rawD
6. intenta leer un signed byte adicional dentro de un try/catch local; el valor se consume pero no se pasa al método.

Llama entity.h(baseValue, booleanRaw!=0, rawA, rawD, rawB, rawC), es decir, el orden de argumentos del método no coincide exactamente con el orden de lectura de todos los bytes. La llamada se realiza sobre la entidad local si el ID coincide o sobre la entidad encontrada por D(id).

### 250.3. subtype 21: estructura Z/F y lista de estructuras secundarias

Lee:
1. signed short → Z/F.b
2. signed short → Z/F.c
3. signed short extra1
4. signed short extra2
5. signed byte headerByte (si falla la lectura, se usa 0)
6. signed byte count

Si count > 0, crea Z/F[count]. Para cada elemento:
- signed byte → Z/F.a
- si a==0, lee signed byte → Z/F.l
- si a!=0, lee int32 → Z/F.l

Después intenta leer un signed byte final; si falla, usa -1. Llama entity.i(true, baseValue, Z/F principal, extra1, extra2, headerByte, Z/F[], trailingByte). La lista secundaria puede ser null si count no es positivo o si la lectura falla en el bloque protegido.

### 250.4. subtype 0: dos listas de cambios para entidades/objetos de escena

Después del prefijo, subtype 0 ejecuta una ruta adicional:
- Resuelve la entidad destino. Si es remota, consulta sus coordenadas p/q y el grid de flags de mapa para actualizar el estado de presentación asociado.
- Lee signed byte countA. Cada registro contiene dos signed bytes (index,value). Cuando baseValue está entre 0x2A y 0x30 inclusive, usa index para acceder a b0/l.G1 y marca el objeto b0/u correspondiente con d=true, e=value y f=System.currentTimeMillis().
- Lee signed byte countB. Cada registro contiene int32 targetEntityId + signed byte stateValue. Para tipos baseValue 0x2A–0x30, si targetEntityId coincide con la entidad local o con una entidad remota existente, actualiza flags/timestamps de esa entidad (incluyendo X0, a1 y c1); en la ruta local también activa flags del controlador b0/l y G1.

Los contadores de ambos bloques son signed byte y los registros se leen secuencialmente. Los índices/IDs no se normalizan ni se convierten en unsigned.

### 250.5. Subtipos 1–8: transiciones adicionales

Después de los bloques especiales, el handler evalúa subtype:
- 1: activa Y0 en la entidad remota encontrada; la ruta del jugador local no realiza esa misma asignación.
- 2: desactiva Y0; para el jugador local llama además h0/c.k().
- 3: para el jugador local lee un short adicional, guarda Z0 = short - 1000 y registra timestamp b1.
- 4: actualiza D0 y Z0 de la entidad, aplica h1 según clase/estado y rango de mapa, y registra timestamp.
- 5: llama entity.L0() para la entidad local o remota.
- 6: llama entity.v0(b0/l.u1[baseValue],0) para la entidad local o remota.
- 7: actualiza Z0 y timestamp; en la ruta remota también puede activar h1.
- 8: en la ruta remota aplica entity.v0(b0/l.u1[baseValue],0).

Para los subtipos que leen un short adicional, ese campo no forma parte del prefijo común: se consume únicamente en la rama indicada. Los flags Y0/D0/h1 y los métodos L0/v0 son estado interno de entidad; no se asigna significado de gameplay (stun, invisibilidad, cooldown, etc.) sin rastrear sus consumidores.

### 250.6. Clasificación y límites

Outer -45 es una familia de actualizaciones de estado asociadas a una entidad concreta, con subtipos que:
- actualizan una estructura de estado compleja (20/21);
- aplican cambios de estado a objetos de escena y entidades (0);
- activan/desactivan flags o rutinas de entidad (1–8).

No es un paquete de movimiento ni el spawn inicial ya documentado. El paquete tiene un ID de entidad y varios caminos de mutación; conservar subtype, signedness, extensiones y lectura tolerante de bytes opcionales.

**Evidencia:** REA #440, APK original, a0/a.smali método n(LY/a;)V rama :pswitch_15; b0/e.h(SZBBBS), b0/e.i(ISLZ/F;SSB[LZ/F;B), b0/e.L0(), b0/e.v0(LZ/M;I), b0/l.D(I), b0/l.G1.

**Pendiente:** identificar los consumidores de Y0/D0/h1/X0/a1, traducir los estados de entidad, y rastrear qué eventos del servidor generan subtype 0/20/21.


## 251. Outer -46 (0xD2): manifiesto de recursos y generación automática de solicitudes -62

### 251.1. Enrutamiento y modos

a0/a.n(Y/a) mapea outer -46 al bloque :pswitch_16. El handler llama primero b0/H.a() y lee un signed byte mode.

Se reconocen:
- mode 1 y mode 3: manifiesto/lista de recursos.
- mode 4: actualización de dos campos de la estructura La/a asociada a la entidad local.
- otros modos: salen sin leer un bloque adicional en esta rama.

### 251.2. mode 1/3: lista de recursos

1. Refresca la interfaz con f0/a.j().
2. Limpia completamente La/b.f.
3. Lee signed short count.
4. Por cada registro lee:
   - signed short → La/b.a (resourceId)
   - modified UTF → La/b.b
   - int32 → La/b.d
   - int32 → La/b.e

Después comprueba si el resourceId ya existe en La/b.f:
- Si no existe, llama La/b.a(record).
- Si ya existe, recupera el registro con La/b.b(short) y actualiza sus campos b, d y e.

Como la colección se limpia antes del loop, los duplicados dentro del mismo manifiesto son el caso que provoca la actualización del registro ya agregado.

### 251.3. Solicitud automática outer -62

La/b.a(record) construye outer -62 (0xC2), escribe un único byte: el ID del recurso reducido a byte, envía el mensaje y añade el objeto La/b a la colección estática La/b.f.

La/b.c(id) y La/b.b(id) consultan esa misma colección:
- c(id) solo indica si el ID ya está pendiente.
- b(short) devuelve el objeto pendiente o null.
No son una caché de recursos descargados ni un índice de contenido completado.

Así, outer -46 mode1/3 actúa como manifiesto de metadatos que dispara solicitudes individuales -62 para cada ID no repetido. Los metadatos b/d/e se conservan junto a cada solicitud pendiente.

Al terminar, si b0/e.Z (La/a) existe, llama b0/y.q() para refrescar el panel asociado.

### 251.4. mode 4: actualización de La/a

Lee:
1. signed short → b0/e.Z.b
2. modified UTF → b0/e.Z.d

No lee contador ni lista en esta rama. El texto se almacena directamente en la estructura La/a de la entidad local.

### 251.5. Consecuencias para la capa de recursos

La secuencia comprobada es:
1. servidor envía outer -46 mode1/3 con un conjunto de IDs y metadatos;
2. cliente vacía la lista de pendientes;
3. cliente envía outer -62 con un byte de ID por cada recurso no duplicado;
4. cliente guarda La/b con los metadatos recibidos en la lista pendiente;
5. la respuesta/entrega del contenido solicitado todavía debe rastrearse por su handler específico.

No confundir esta lista de solicitudes pendientes con La/b.g o con la caché de sprites de otras clases: la clase concreta La/b y sus métodos a/b/c operan sobre La/b.f.

**Evidencia:** REA #440, APK original, a0/a.smali :pswitch_16; a/b.smali métodos a(La/b;)V, b(S)La/b;, c(I)Z; modelo La/b. Outer -62 request constructor se verifica en a/b.a.

**Pendiente:** localizar el handler de respuesta outer -62 o el canal que completa cada recurso; resolver los significados de La/b.b/d/e; determinar qué hace La/a tras mode4.


## 252. Outer -47 (0xD1): colección de objetos La/a usada por la vista B0

### 252.1. Parser de lista

a0/a.n(Y/a) mapea outer -47 al bloque :pswitch_17. Después de llamar b0/H.a(), lee un signed byte count:
- Si count==0, asigna b0/y.W0 = Z/Y.y3 y limpia b0/y.X (null).
- Si count!=0, crea b0/y.X como La/a[count] y lee cada registro con este orden:
  1. int32 → La/a.a
  2. modified UTF → La/a.c
  3. modified UTF → La/a.d
  4. signed short → La/a.b
  5. modified UTF → La/a.f
  6. modified UTF → La/a.i
  7. unsigned byte → La/a.g
  8. unsigned byte → La/a.h
  9. int32 → La/a.e

Después activa B0=true, D0=false, C0=false y llama b0/y.Q() para mostrar la colección La/a en la vista correspondiente.

### 252.2. Correlación con callbacks de la sección 241

Los callbacks 0xFA0 y 0xFA1 de b0/y.e reciben objetos La/a y usan su campo a como identificador:
- 0xFA0 envía outer -51 con byte 2, UTF vacío e int32 La/a.a.
- 0xFA1 envía outer -50 con int32 La/a.a.

Esto confirma que los mensajes -50/-51 documentados antes son acciones sobre entradas del mismo tipo La/a que carga outer -47, aunque el parser de respuesta -50 produzca objetos La/e y el parser -51 produzca La/c. No asumir que La/a, La/e y La/c son la misma entidad: son tres modelos distintos conectados por la UI.

### 252.3. Límites

El contador count es signed byte. Los dos bytes g/h se leen unsigned; b se lee signed short. No se lee un sentinel por registro: todos los count elementos consumen el formato completo. No se conoce el significado semántico de los strings c/d/f/i ni de los enteros a/e.

**Evidencia:** REA #440, APK original, a0/a.smali :pswitch_17; b0/y.Q()V y b0/y.e(ILjava/lang/Object;)V. La ruta de presentación B0 selecciona La/a[] y no la lista La/e ni la cola La/c.

**Pendiente:** rastrear el origen server-side de La/a, los consumidores de b/c/d/e/f/g/h/i, y las mutaciones posteriores a los callbacks -50/-51.


## 253. Outer -52 (0xCC): mutaciones incrementales de la colección Z de registros La/e

### 253.1. Modo 0: insertar

Lee un signed byte mode. Para mode==0 lee un registro La/e completo:
- int32 a
- signed shorts b,c,d,e
- modified UTF f
- signed byte g
- modified UTF h
- int32 i,j,l
- int32 transformado por LM/a.o(int) a String m

Si b0/y.Z es null, las ramas previas de la pantalla pueden haberlo creado; este handler añade el nuevo objeto al vector Z y llama b0/y.Q().

### 253.2. Modo 1: eliminar por índice

Lee un signed byte index, elimina Z[index], decrementa R y llama Q(). No hay ID de registro en esta variante.

### 253.3. Modo 2: reemplazar por ID

Lee un registro La/e completo con el mismo formato de campos que mode0. Busca en Z por igualdad de La/e.a:
- si encuentra coincidencia, reemplaza el registro en la misma posición;
- si el ID coincide con el ID local, copia La/e.g a b0/e.a0;
- si no encuentra coincidencia, no inserta el nuevo objeto.

La rama de mode2 termina después de la sustitución; no llama a un append alternativo.

### 253.4. Diferencia frente a outer -50

Outer -52/mode0 agrega a Z; outer -50/mode0 reemplaza la colección Y completa. Ambos usan La/e y comparten los modos de eliminación/reemplazo por índice/ID, pero no comparten el mismo destino ni el mismo comportamiento de mode0.

**Evidencia:** REA #440, APK original, a0/a.smali método n(LY/a;)V rama :pswitch_1a. La colección destino es b0/y.Z; modelo La/e y refresco b0/y.Q().

## 254. Outer -53 (0xCB): paquete compuesto de perfil La/a, registros La/e y eventos La/c

### 254.1. Sentinela de limpieza

El payload comienza con int32 profileId.
- Si profileId == -1, limpia b0/e.Z (La/a), la cola La/c.m y los vectores b0/y.Y y b0/y.Z.
- Si la pantalla activa es la escena b0/l.J(), llama b0/y.D0() para reconstruir/cerrar el panel.

El sentinel es int32 -1, no short ni byte.

### 254.2. Cabecera La/a

Si profileId != -1:
1. Limpia el helper local b0/y.t.
2. Crea b0/e.Z como La/a si aún no existe.
3. Lee y asigna:
   - int32 inicial → La/a.a (profileId)
   - modified UTF → La/a.c
   - modified UTF → La/a.d
   - signed short → La/a.b
   - modified UTF → La/a.f
   - modified UTF → La/a.i
   - unsigned byte → La/a.g
   - unsigned byte → La/a.h
   - signed byte → b0/e.a0
   - int32 → La/a.k
   - signed byte → La/a.j

### 254.3. Lista La/e asociada

Reemplaza b0/y.Z por un vector nuevo. Lee exactamente La/a.g registros La/e. Cada registro consume:
- int32 a
- signed shorts b,c,d,e
- modified UTF f
- signed byte g
- modified UTF h
- int32 i,j,l,k
- int32 transformado por LM/a.o(int) a String m

A diferencia de las variantes anteriores, aquí también se conserva La/e.k como int32, además de i/j/l.

### 254.4. Cola La/c adjunta

Después de los registros La/e lee un unsigned byte eventCount. Para cada evento llama a0/a.q(message,-1), que usa el mismo parser La/c descrito en la sección 243. Por tanto, este paquete compone en una sola entrega:
- un objeto de cabecera La/a;
- una lista de registros La/e;
- cero o más eventos tipados La/c.

Si cualquiera de los flags B0/D0/C0 indica que el panel está visible, llama b0/y.D0() para reconstruir la interfaz.

### 254.5. Interpretación y límites

Outer -53 es un mensaje compuesto de sincronización/actualización de un panel local, no una simple lista. Su sentinel limpia simultáneamente tres estructuras diferentes; la ruta positiva actualiza perfil, colección y eventos. No se asigna un nombre funcional (perfil, buzón, clan, mercado, etc.) sin recuperar las etiquetas localizadas y el flujo de navegación que lo abre.

**Evidencia:** REA #440, APK original, a0/a.smali método n(LY/a;)V rama :pswitch_1b; a0/a.q(LY/a;I)V; modelos La/a, La/e y La/c; b0/y.D0().

**Pendiente:** rastrear el origen de outer -53 y quién solicita este paquete; interpretar La/a.k/j y La/e.k; identificar los flags de visibilidad que provocan D0().


## 255. Outer -62 (0xC2): respuesta del manifiesto de recursos y lista de miniaturas por grupo

**Evidencia primaria:** árbol decoded-original del artefacto del workflow #440, APK original, a0/a.smali (n(LY/a;)V, :pswitch_47), a/b.smali (modelo La/b) y b0/I.smali.

### 255.1. Enrutamiento exacto

En a0/a.n(LY/a;)V, la tabla :pswitch_data_0 comienza en -0x46 (-70). El índice correspondiente a outer -62 (0xC2) cae en :pswitch_47. No es el handler :pswitch_48, que corresponde a outer -63 y al protocolo de apariencia ya descrito.

### 255.2. Cuerpo entrante

Outer -62 lee:
1. readUnsignedByte() → identificador de grupo/recurso groupId, rango 0–255.
2. readByte() → count, signed byte.
3. Si count > 0, convierte groupId a short y busca el objeto pendiente con La/b.b(short).
4. Si encuentra el objeto pendiente, crea short[count] en La/b.c y lee exactamente count valores mediante readShort().

Para cada short leído que sea mayor que cero, agrega su representación decimal como String a h0/h.d. Los valores cero o negativos se conservan en el array La/b.c, pero no se agregan a ese vector auxiliar.

Si no hay objeto pendiente para ese ID, el handler no crea un La/b nuevo ni asigna array; salta al final de esta rama. No existe en esta rama una recuperación automática del registro ausente.

### 255.3. Relación con la solicitud anterior

La/b.a(La/b) es el emisor cliente de outer -62:
- crea outer -62;
- convierte La/b.a a byte y lo escribe con writeByte;
- envía el paquete por el wrapper de recursos;
- añade el objeto a La/b.f, la lista de solicitudes pendientes.

La respuesta usa readUnsignedByte, por lo que el identificador de grupo se reconstruye como 0–255. El ID de origen procede de un short en el manifiesto outer -46, pero se reduce a byte al solicitarlo. Por tanto, el protocolo de solicitud/respuesta de este grupo tiene un límite efectivo de 8 bits en el cable; si el ID original excediera 255, la entrada pendiente conservaría el valor completo y podría no coincidir con el byte devuelto. No se afirma que existan IDs fuera del rango.

El handler -62 no elimina el objeto de La/b.f: actualiza su array c y deja el objeto pendiente en el vector. El manifiesto siguiente outer -46 mode 1/3 sí ejecuta removeAllElements() sobre esa lista antes de cargar nuevos registros.

### 255.4. Uso visual del resultado

b0/I.a(La0/b) toma el La/b seleccionado desde La/b.f. Si c existe, usa su primer short para llamar a h0/h.b(...), que resuelve y dibuja la miniatura correspondiente. El mismo panel muestra:
- La/b.b como texto/nombre del grupo;
- La/b.d si es positivo, junto a la etiqueta localizada Z/Y.u1;
- en caso contrario, La/b.e si es positivo, junto a Z/Y.v1.

Las etiquetas exactas aún no se traducen; d y e se documentan como dos contadores/metadatos numéricos distintos.

### 255.5. Circuito de petición y respuesta reconstruido

La ruta de UI b0/I.e() puede solicitar outer -46 mediante La0/b.G(byte,int,String):
- modo 2: byte 2 + short de ID + modified UTF de texto;
- modo 4: byte 4 + short de ID + modified UTF vacío.

El manifiesto entrante outer -46 mode 1/3 contiene la lista de grupos; por cada ID no pendiente se genera outer -62. El outer -62 entrante aporta la lista de IDs de miniaturas para ese grupo. El contenido binario de cada miniatura usa una solicitud separada outer -67, descrita en la sección 256.

**Flujo confirmado:** acción de UI → solicitud -46 → manifiesto -46 mode 1/3 → solicitudes individuales -62 → respuesta -62 con short[] de miniaturas → resolución/visualización mediante h0/h.

**Pendiente:** significado de las etiquetas u1/v1, semántica exacta de La/b.d/e, y política del servidor cuando recibe un ID truncado o que no está pendiente.

## 256. Outer -67 (0xBD): solicitud de miniatura y entrega de bytes de imagen

**Evidencia primaria:** árbol decoded-original del artefacto del workflow #440, a0/b.smali (j0(int)), a0/a.smali (:pswitch_4c), M/a.smali (O(LY/a;) y Y(String,[B)), h0/h.smali.

### 256.1. Solicitud cliente → servidor

La0/b.j0(int) construye outer -67 (0xBD) con un único campo:
1. int32 imageId.

El método selecciona el wrapper de conexión de recursos, enviando por g0/b.u si esa conexión está disponible y no está marcada con el flag de estado correspondiente; en caso contrario usa g0/b.t. Después restaura el wrapper principal g0/b.t en el singleton.

La solicitud se origina en h0/h.a(imageId) cuando no se encuentra la miniatura en caché local y la pantalla activa es Lf0/a.m1. Si la pantalla es otra, la ruta crea/añade un placeholder en vez de pedir la imagen inmediatamente.

### 256.2. Resolución local previa

Antes de solicitar la red, h0/h.a(int) intenta:
- escala La0/b.h == 1: abrir /SmallImage/Small{imageId}.png mediante LM/a.z;
- otra escala: leer el archivo privado cuya clave es {scale}Small{imageId} mediante LM/a.C.

Si se encuentra una imagen válida, crea LZ/P y la almacena en h0/h.c[imageId]. Si no se encuentra, instala un placeholder y, solo en la pantalla m1, envía outer -67.

### 256.3. Respuesta servidor → cliente

Outer -67 se enruta a :pswitch_4c. El handler lee:
1. int32 → imageId;
2. llama LM/a.O(message) para leer el bloque binario;
3. si existe h0/h.c[], usa imageId como índice y trata de decodificar los bytes con Ld0/a.a(byte[]);
4. crea/actualiza el objeto LZ/P correspondiente con el bitmap decodificado.

Si falla la decodificación, la rama de excepción sustituye la imagen por un bitmap placeholder de 1×1 con valor de color 0x88000000 (representado en Smali como -0x78000000).

### 256.4. Formato y persistencia del bloque binario

LM/a.O(LY/a;) consume:
1. int32 length;
2. si length > 1, asigna byte[length];
3. ejecuta una única llamada DataInputStream.read(byte[]);
4. devuelve el array sin comprobar el número de bytes realmente leídos.

No usa readFully() y no valida que read() haya llenado el array. En consecuencia, el parser original puede devolver un buffer parcialmente inicializado si la lectura devuelve menos bytes que el tamaño solicitado. Si length <= 1 o se produce excepción, devuelve null.

Cuando La0/b.h > 1 y los bytes son válidos, el handler también persiste el bloque sin decodificar mediante LM/a.Y("{scale}Small{imageId}", bytes). LM/a.Y escribe en almacenamiento privado de la aplicación bajo el nombre {scale}Small{imageId}2.5.0; LM/a.C lee esa misma clave en ejecuciones posteriores.

### 256.5. Diferencia entre -62 y -67

- -62: identifica un grupo con un byte y devuelve una lista de shorts que identifican miniaturas.
- -67: identifica una miniatura individual con int32 y devuelve el bloque binario de imagen.

No son dos variantes del mismo paquete: -62 es catálogo/índice; -67 transporta el contenido de una imagen. El uso de h0/h.c[] y el almacenamiento privado por clave Small{id} conectan ambos niveles.

**Pendiente:** límites máximos de length, política de reintento cuando el bloque -67 llega incompleto, y si existe un paquete explícito de error/ausencia de miniatura.


## 257. Outer -66 (0xBE): descarga de definiciones de efectos animados y su atlas gráfico

**Evidencia primaria:** árbol decoded-original del artefacto del workflow #440, a0/b.smali (H(short)), a0/a.smali (:pswitch_4b), m/e.smali y m/f.smali.

### 257.1. Solicitud y disparador local

La0/b.H(short) construye outer -66 con un único signed short effectId.

La solicitud se origina en el constructor m/e(ILb0/e;IIIB) cuando necesita crear una instancia de efecto y no encuentra en la caché m/e.z un objeto m/f para ese ID. El constructor crea m/f, conserva el ID original en m/f.f y comprueba el archivo local:

/x{scale}/effectdata/{pathId}/data

La ruta local aplica una equivalencia especial: IDs 42–46 usan pathId 106 para buscar los datos, aunque la clave de caché m/f.f sigue siendo el ID original. Si los datos existen:
- para IDs 101–199 utiliza el parser alternativo m/f.d(path);
- para los demás utiliza m/f.c(path), que llama a m/f.b(DataInputStream).
Después intenta cargar la imagen local /x{scale}/effectdata/{pathId}/img.png.

Si el archivo data no existe, envía outer -66 con el ID original reducido a short y agrega el objeto m/f recién creado a m/e.z. La lista m/e.z funciona como caché de definiciones por ID y también deja un destino para la respuesta pendiente.

### 257.2. Respuesta entrante

La tabla packed-switch de a0/a.n asigna outer -66 a :pswitch_4b. El handler lee:
1. signed short effectId;
2. bloque binario data mediante LM/a.O;
3. signed byte dataMode;
4. segundo bloque binario image mediante LM/a.O.

Busca la definición ya creada mediante m/e.b(effectId). Si dataMode == 0, envuelve el primer bloque en ByteArrayInputStream/DataInputStream y llama m/f.b(stream). Si dataMode != 0, llama m/f.e(dataMode, bytes), que usa un esquema alternativo de anchuras para parte de los campos.

Después decodifica el segundo bloque con Ld0/a.a(bytes) y lo guarda en m/f.a como imagen/atlas del efecto. Finalmente actualiza la marca temporal de recursos mediante LM/a.i().

La respuesta no crea por sí sola una definición nueva si m/e.b(effectId) no encuentra un objeto; el camino depende del objeto m/f pendiente creado al intentar cargar el efecto.

### 257.3. Estructura interna del primer bloque

El parser m/f.b consume, en orden:
1. signed byte cantidad de entradas Lm/k;
2. por cada entrada: signed byte tipo y cuatro unsigned bytes almacenados en Lm/k.a–e;
3. signed short cantidad de grupos LH/b;
4. por cada grupo: signed byte cantidad de elementos; cada elemento contiene signed short, signed short y signed byte. El parser calcula dimensiones/extensiones usando el primer grupo y los metadatos Lm/k;
5. signed short cantidad de índices/secuencias, seguido de signed shorts.

Para IDs m/f.f >= 201, el último bloque se reorganiza en hasta 16 listas internas m/f.e[][] según el valor del índice y su transformación con el desplazamiento 500. Para IDs inferiores, los shorts quedan en m/f.d. El parser alternativo m/f.e(mode,bytes) conserva la misma estructura general, pero cambia el ancho/lectura de dos campos según mode.

No se asignan nombres como frames, hitboxes o partículas a cada subcampo sin rastrear todos sus consumidores. Sí queda confirmado que m/f reúne tablas de composición, secuencias de shorts y una imagen que el renderer usa para dibujar instancias m/e.

### 257.4. Relación con el sistema de efectos ya documentado

- La entidad contiene instancias m/e en su vector V3.
- Cada m/e referencia una definición m/f mediante su ID.
- La definición m/f puede cargarse desde assets locales o solicitarse por outer -66.
- La respuesta -66 completa la definición con tablas binarias y un bitmap.
- El renderer m/e.d(La0/b) usa m/f.a y las tablas para dibujar el efecto.

Esto cierra la ruta de descarga de la familia de efectos animados; no es la misma familia de miniaturas Small{id} de outer -67 ni la de sprites de apariencia outer -63.

**Pendiente:** significado de dataMode distinto de cero, validación de tamaños de los dos bloques y semántica exacta de las 16 listas internas.

## 258. Outer -64 (0xC0): cambio del identificador de efecto asociado a una entidad

### 258.1. Payload y resolución de entidad

El handler :pswitch_49 lee:
1. int32 entityId;
2. signed short effectKey.

Resuelve el ID contra la entidad local (b0/e.a0()) o la tabla activa b0/l.D(entityId). Si no existe la entidad, cierra el mensaje y retorna sin aplicar el cambio.

### 258.2. Actualización

Si encuentra la entidad:
1. asigna effectKey a entity.h2;
2. llama m/e.a(entity).

m/e.a(entity) limpia primero los slots de efecto asociados a IDs 201–1999 llamando entity.p0(0, id) para cada ID de ese intervalo. Después:
- si h2 está entre 201 inclusive y 2000 exclusivo, crea una instancia m/e con parámetros (h2, entity, 2, -1, 10, 1);
- fija el modo local b=5 en esa instancia;
- vuelve a limpiar el slot del ID seleccionado mediante entity.p0(0,h2);
- agrega la instancia al vector entity.V3.

Si h2 == 30 y entity.f0 es true, también activa el flag global b0/l.x4.

### 258.3. Conexión con outer -66

La nueva instancia m/e creada por m/e.a(entity) pasa por el constructor que busca la definición m/f. Si no está disponible en el almacenamiento local ni en la caché, se genera la solicitud outer -66 descrita en la sección 257.

Por tanto, outer -64 cambia el ID de efecto de una entidad y puede provocar, como consecuencia, una descarga -66 de la definición requerida. El paquete -64 no transporta el contenido del efecto: solo el ID y la entidad destino.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_49; m/e.smali métodos a(Lb0/e;), b(I), constructor <init>(ILb0/e;IIIB); b0/e.smali modelo de entidad.

**Pendiente:** resolver el significado especial del ID 30 y el rol del flag b0/l.x4; distinguir qué IDs 201–1999 corresponden a cada efecto visual concreto.

## 259. Outer -65 (0xBF): transición animada asociada a una entidad existente

### 259.1. Payload

El handler :pswitch_4a lee:
1. int32 entityId;
2. signed byte transitionType.

Si transitionType == 0, termina sin mutación.

### 259.2. Entidad local

Si entityId coincide con el ID del jugador local:
- activa La0/a.d;
- establece b0/l.z1 = 500;
- limpia el control visual Lh0/k.b de la escena actual;
- para transitionType 1 o 3, crea un objeto Z/V usando las coordenadas y campos de orientación actuales del jugador y lo agrega a Z/V.u;
- para transitionType 2, establece b0/l.z1 = 50 y llama b0/e.I() sobre el jugador.

En la variante transitionType 1, el último argumento de Z/V procede del campo entity.z; para transitionType 3 se usa el valor 3.

### 259.3. Entidad remota

Si el ID no corresponde al jugador local, busca la entidad en b0/l.D(entityId):
- para transitionType 1 o 3, si existe, activa entity.f, crea Z/V a partir de sus coordenadas/campos actuales, guarda entityId en Z/V.g y añade el objeto a Z/V.u;
- para transitionType 2, llama entity.I().

No se leen coordenadas nuevas en el paquete. Z/V se construye a partir del estado espacial ya presente en el cliente.

### 259.4. Ciclo de vida de Z/V

Z/V no es un simple flag:
- Z/V.u es una colección global de objetos transitorios;
- el update loop de b0/l invoca Z/V.b();
- el renderer de escena invoca Z/V.a(La0/b);
- el objeto mantiene posición, orientación, tipo y flags de transición, avanza su estado por ticks y se elimina de la colección cuando termina.

El renderer selecciona sprites de Z/V.v y dibuja el objeto sobre el mundo; el update puede modificar la posición de la entidad asociada y activar rutinas auxiliares m/o.g(...). Esto confirma una secuencia visual/mecánica de transición de entidad, no un movimiento normal del paquete outer -3.

### 259.5. Límites semánticos

El cliente demuestra tres transitionType no nulos con rutas distintas (1, 2 y 3), pero no permite nombrarlos de forma segura como muerte, resurrección, teleport, cambio de mapa o transformación. El mensaje no contiene posición de destino ni duración; esos datos se derivan de la entidad y de la lógica local Z/V.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_4a; Z/V.smali métodos a(La0/b;) y b(); b0/l.smali update/render loops; b0/e.smali método I()V.

**Pendiente:** resolver las etiquetas/recursos de Z/V.v y el efecto de entity.I(); determinar si transitionType 1/2/3 se usa en más de un contexto de gameplay.


## 260. Outer -70 (0xBA): diálogo del servidor con botones y acción externa opcional

### 260.1. Payload entrante

La rama :pswitch_4f de a0/a.n procesa outer -70 y lee:
1. signed short dialogId → b0/e.C0;
2. modified UTF bodyText;
3. signed byte buttonMode.

Crea un objeto Z/z con los valores iniciales usados por el constructor y pasa bodyText + Z/z a m/b.c(...). Ese método crea el diálogo global m/b.I, marca b0/e.b5=true y prepara su panel de texto.

### 260.2. buttonMode 0: un botón

Si buttonMode == 0, crea un botón con la etiqueta localizada Z/Y.c1 y callback 0x3E9 (1001). El callback limpia el diálogo global y restablece los flags de la interfaz.

### 260.3. buttonMode 1: acción URI y botón de cierre

Si buttonMode == 1, lee dos modified UTF adicionales:
1. actionUri;
2. actionLabel.

Crea un botón con actionLabel y callback 0x3E8 (1000), guardando actionUri como dato del callback. Añade además el botón estándar Z/Y.c1 con callback 0x3E9 (1001).

El callback 0x3E8 llama LH/g.d(actionUri), que construye un Intent ACTION_VIEW, parsea el URI y ejecuta startActivity; después finaliza MainActivity y refresca la interfaz. Por tanto, este mensaje puede abrir un URI externo desde un diálogo del juego. El callback 0x3E9 solo cierra/restablece el diálogo.

Para otros valores de buttonMode no se observa una rama que cree esos botones adicionales.

### 260.4. Consecuencia de seguridad/protocolo

Outer -70 no es solo texto: el servidor controla el texto visible y, en mode 1, el destino URI asociado al botón de acción. Un servidor compatible debe preservar el orden exacto de ambos UTF y el byte de modo. El cliente no valida aquí que actionUri pertenezca a un dominio concreto antes de pasarlo a Android ACTION_VIEW.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_4f; m/b.c(String,Z/z), m/b.e(int,Object); H/g.d(String).

**Pendiente:** localizar los contextos que originan buttonMode 0/1 y las etiquetas localizadas; no asumir que el URI es siempre una página web, porque el cliente usa Uri.parse + ACTION_VIEW genéricos.

## 261. Outer -68/-69 (0xBC/0xBB): actualización de los dos valores de una barra de progreso

### 261.1. Parsers

La tabla packed-switch de a0/a.n asigna:
- outer -68 (0xBC) → :pswitch_4d: lee un signed short y lo asigna a b0/e.U0 (campo int);
- outer -69 (0xBB) → :pswitch_4e: lee un signed short y lo asigna a b0/e.t3 (campo short).

Cada paquete contiene un único short. No comparten un encabezado ni un subcomando.

### 261.2. Uso en la interfaz

El renderer de b0/y comprueba t3:
- si t3 <= 0, no dibuja esta barra;
- si t3 > 0, dibuja el texto localizado Z/Y.R4, un recurso gráfico M2 y una barra cuyo ancho se calcula como width(J2) × U0 / t3.

Por tanto, el cliente usa U0 como valor actual/numerador y t3 como total/denominador de un indicador de progreso. La etiqueta R4 no se traduce aquí y no se atribuye el indicador a experiencia, energía, carga, habilidad o cualquier recurso específico.

### 261.3. Actualizaciones locales y límites

U0 también se modifica mediante operaciones locales de resta en b0/e, por lo que el valor visible no es necesariamente una copia inmutable del último short recibido. t3 se usa como divisor y como condición de visibilidad; un valor cero evita la división en el renderer.

**Evidencia:** REA workflow #440, APK original, a0/a.smali ramas :pswitch_4d/:pswitch_4e; b0/y.smali renderers que consumen b0/e.U0 y b0/e.t3; b0/e.smali operaciones locales sobre U0.

**Pendiente:** recuperar la traducción de Z/Y.R4 y rastrear el origen de los valores para identificar a qué barra/acción corresponde.


## 262. Outer +112 (0x70): actualización de pestaña/lista dinámica del panel de juego

### 262.1. Enrutamiento y subcomandos

El sparse-switch de a0/a.n asigna outer +112 a :sswitch_0. El primer campo es signed byte subcommand.

### 262.2. subcommand 0: encabezado o selección de página

Lee:
1. signed short → b0/y.f2;
2. modified UTF → b0/y.e2.

Ambos campos se guardan en el controlador de la interfaz. Esta rama no lee contador ni registros adicionales y termina después de actualizar esos valores.

### 262.3. subcommand 1: carga de filas agrupadas

Lee signed byte groupCount y crea:
- b0/e.y0: matriz de String[] por grupo;
- b0/e.z0: matriz de short[] por grupo;
- b0/y.W1: matriz String[2] por grupo para encabezados/columnas.

Para cada grupo:
1. crea String[2] en W1;
2. lee modified UTF headingText;
3. divide headingText mediante b0/C.n(0,headingText,...) para obtener una o dos columnas. Si obtiene una línea, la segunda columna queda vacía; si obtiene dos, conserva ambas;
4. lee signed byte itemCount;
5. crea y0[group][itemCount] y z0[group][itemCount];
6. por cada fila lee signed short rowKey y modified UTF rowText.

Al terminar, asigna W1 a b0/y.P[25] y llama b0/y.l1() y b0/y.n1() para reconstruir/refrescar la vista.

Los dos contadores son signed byte; los textos son modified UTF; rowKey es signed short. No normalizar los contadores como unsigned ni confundir rowKey con ID de entidad.

### 262.4. Clasificación y límites

Outer +112 entrega datos de presentación agrupados para una página concreta del panel (índice local 25). No se ha identificado todavía el emisor/request que la solicita ni el significado de cada fila. No se asigna a tienda, misión, ranking o inventario sin rastrear navegación y etiquetas.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :sswitch_0; b0/y.smali métodos l1() y n1(); b0/C.n(...).

**Pendiente:** identificar el callback que solicita subcommand 1, traducir encabezados y textos, y rastrear usos posteriores de e.y0/e.z0.

## 263. Outer +94 (0x5E): línea de texto del servidor al feed visible del mundo

### 263.1. Payload y destino

El sparse-switch de a0/a.n asigna outer +94 a :sswitch_1. El cuerpo contiene un único modified UTF String.

El handler llama b0/l.E2.a(0,text), que decodifica el texto mediante b0/C.c y lo añade al feed administrado por b0/q.

### 263.2. Política local del feed

b0/q.a(type,text):
- evita agregar el texto si coincide exactamente con el último mensaje del feed;
- si la colección tiene más de 10 elementos, elimina los primeros 5 antes de agregar;
- crea un registro Lb0/p mediante LZ/j.a(text,type,null,false);
- si es el primer registro, calcula la posición inicial respecto de las coordenadas del jugador local;
- actualiza el flag local de visualización.

La llamada del paquete usa type=0 y no adjunta entidad. Por tanto, es una línea de texto general del servidor en el feed del mundo, no un mensaje atribuido a una entidad concreta por este handler.

### 263.3. Diferencia frente a otros mensajes de texto

No es el diálogo modal outer -70: no contiene dialogId, buttonMode ni URI. Tampoco es un paquete de chat de jugador con ID de emisor; el handler agrega una línea general al feed con tipo local 0.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :sswitch_1; b0/q.smali método a(int,String); Z/j.a(String,int,Lb0/e,boolean).

**Pendiente:** rastrear qué eventos del servidor emiten este mensaje y si otros outer IDs llaman b0/q.a con tipos distintos.


## 264. Outer +92 (0x5C): mensaje de feed con emisor opcional y metadatos visuales de entidad

**Evidencia primaria:** APK original decodificado del artefacto GitHub Actions workflow #440; `a0/a.smali` método `n(LY/a;)V`, rama `:sswitch_2`; `b0/q.smali` métodos `a(ILjava/lang/String;)` y `b(Ljava/lang/String;Lb0/e;Z)`; `Z/j.smali` método `a(Ljava/lang/String;ILb0/e;Z)`; `b0/p.smali`.

### 264.1. Prefijo común y rama sin emisor

El sparse-switch de `a0/a.n` asigna outer +92 (0x5C) a `:sswitch_2`. El handler primero refresca la interfaz si la escena actual es `b0/l.W0`, y luego lee dos modified UTF:
1. `senderName`;
2. `messageText`, que pasa por `b0/C.c` antes de presentarse.

Si `senderName` coincide con la cadena vacía, el handler no consume bloque de entidad. Envía el texto decodificado a `b0/l.E2.a(0,text)` y termina. Este es el mismo objeto `Lb0/q` usado por outer +94 (sección 263), por lo que ambos paquetes convergen en el mismo feed general E2. Se mantienen la deduplicación del último texto idéntico y el recorte de la lista documentados en la sección 263.

### 264.2. Rama con emisor: estructura de entidad adjunta

Si `senderName` no está vacío, el parser crea un `b0/e` auxiliar y lee:
1. int32 → `entity.y` (ID del emisor);
2. signed short → `entity.e2`;
3. signed short → `entity.d2`;
4. signed short → `entity.g2`;
5. signed short → `entity.h2`;
6. signed short → `entity.f2`;
7. signed byte → `relationFlag`.

Asigna `senderName` a `entity.X`. No llama al registro de entidades activas `b0/l.D1`, no inserta este objeto mediante el parser de spawn outer -5 y no le asigna coordenadas nuevas. En esta ruta `b0/e` funciona como metadato adjunto del mensaje, no como prueba de que el emisor haya sido creado/actualizado en el mundo.

Convierte `relationFlag` a boolean con la regla exacta: cero → true; distinto de cero → false. El byte no se conserva como campo del modelo de entidad.

### 264.3. Destino F2 y presentación de mensaje con emisor

Antes de agregar el mensaje, el handler llama `b0/H.a()` y luego `b0/l.F2.b(messageText, entity, boolean)`.

`b0/q.b` copia `entity.y` a su campo local `o`, agrega un registro de tipo 3 mediante `Z/j.a(text,3,entity,boolean)` y limpia su flag local `l`.

`Z/j.a` crea un `b0/p` de tipo 3, fija su marca temporal, calcula una anchura derivada de la longitud del texto (limitada entre 15 y 100 caracteres para ese layout), conserva la entidad emisora y el booleano, y puede insertar el registro en la colección de mensajes flotantes `Lf0/a.c0.a0`. Esa colección se limita a 20 entradas. También agrega el mensaje a la lista visible de `F2` según los flags de la UI y puede preparar una acción contextual cuando el panel de chat está abierto.

El renderer de `b0/q` dibuja el panel `F2` con `Z/j.c`; cuando el registro tiene entidad adjunta, utiliza los datos de esa entidad para el componente visual asociado al mensaje. Si el panel correspondiente está abierto y su estado local es 8, el handler llama `b0/y.P()` para refrescarlo.

### 264.4. Relación con outer +94 y límites semánticos

Quedan confirmadas tres rutas:
- outer +94: un modified UTF, agregado a E2 con tipo local 0;
- outer +92 con `senderName` vacío: dos UTF, pero el segundo también termina en E2;
- outer +92 con `senderName` no vacío: dos UTF más el bloque de emisor, agregado a F2 como registro tipo 3 y con entidad adjunta.

No se nombra el canal F2 como mensaje privado/whisper porque el cliente solo demuestra una lista separada y una presentación con emisor; la semántica social exacta depende de navegación y acciones que aún no se han rastreado.

**Pendiente:** localizar los emisores cliente de mensajes salientes; recuperar los callbacks/contextos que abren F2; determinar el significado del booleano final; rastrear si la entidad adjunta se usa para avatar, ficha o acción de respuesta en todos los modos.


## 265. Outer +90 (0x5A): reemplazo de atributos Z/o en un registro local Z/l

**Evidencia primaria:** APK original decodificado del artefacto GitHub Actions workflow #440; `a0/a.smali` método `n(LY/a;)V`, rama `:sswitch_3`; `a0/a.smali` métodos `A(LY/a;)` y `u(LY/a;)`; `Z/l.smali` métodos `a()` y `b()`.

### 265.1. Enrutamiento y selección de entrada

El sparse-switch de `a0/a.n` asigna outer +90 (0x5A) a `:sswitch_3`, que delega en `a0/a.A(message)`.

El parser lee un unsigned byte `slotIndex` y lo usa para seleccionar `b0/l.O1.v0[slotIndex]`, un registro `Z/l` de la colección local del jugador. `b0/l.O1` es el alias de la entidad local controlada y `v0` es su array de registros `Z/l` documentado en la inicialización de sesión. El paquete modifica el registro de esa posición; no recibe un entityId global ni un definitionId independiente.

Después consume:
1. int32, sin asignación a campo visible;
2. signed byte, también sin asignación a campo visible.

Si falla la selección por índice/estado, la rutina termina por su ruta de excepción.

### 265.2. Reemplazo de la lista de atributos

Crea un vector nuevo y lo asigna a `Z/l.c`, reemplazando el vector anterior. A continuación llama repetidamente a `a0/a.u(message)` y agrega cada `Z/o` no nulo al nuevo vector.

`a0/a.u` lee cada elemento como signed short `type` + int32 `value`. Si `type == -1`, consume el int32 correspondiente y devuelve null; el bucle termina. No hay contador explícito: el sentinel lógico es ese short -1 o el fin/error de lectura. Para `type == 22` y `type == 23`, multiplica el valor por 1000 y remapea el tipo a 6 y 7 respectivamente. Conserva además la resolución local de `Z/p` desde la tabla `b0/l.k`.

### 265.3. Persistencia local y alcance

`Z/l.a()` clona el registro y, cuando `c` existe, crea otro vector y copia cada `Z/o` (referencia `Z/p` y valor entero). Por tanto, `Z/l.c` es parte del estado copiable del registro, no una variable temporal del parser.

Outer +90 actualiza los atributos `Z/o` asociados al registro `Z/l` seleccionado. No reemplaza la definición `Z/q`, no crea una entidad nueva y no modifica directamente el array `Z/l.a` de partes. No se observa una llamada explícita a refrescar la UI al terminar.

En el árbol Smali inspeccionado, las lecturas directas de `Z/l.c` se concentran en el propio modelo `Z/l` y en este handler; no se ha encontrado aún un renderer o consumidor de gameplay externo que permita nombrar estos subregistros como encantamientos, atributos, sockets, modificadores o mejoras. Tampoco se ha identificado un emisor cliente para outer +90.

### 265.4. Límites y pendientes

- `slotIndex` es unsigned byte.
- Los dos campos de cabecera posteriores se consumen pero no se conservan en este método.
- La lista termina por short sentinel -1 o por excepción, no por count.
- Cada entrada ordinaria de `Z/o` consume signed short + int32; tipos 22/23 multiplican el valor por 1000 y se remapean a 6/7.
- No se ha identificado el propósito de los dos campos descartados ni el evento que selecciona el índice de `v0`.

**Evidencia:** REA workflow #440, APK original, `a0/a.smali :sswitch_3`, `a0/a.A(LY/a;)`, `a0/a.u(LY/a;)`, `Z/l.a()`.


## 266. Outer +54 (0x36): selección de acción de entidad y asociación de hasta diez objetos de escena

### 266.1. Payload y destino

El sparse-switch de a0/a.n asigna outer +54 a :sswitch_4. El handler lee:
1. int32 entityId;
2. unsigned byte actionIndex.

Resuelve entityId mediante b0/l.D(entityId). Si no existe, cierra el mensaje y retorna.

### 266.2. Acción indexada

Obtiene el objeto Z/M en b0/l.u1[actionIndex]. Consulta el bit 0x02 del valor de mapa asociado a las coordenadas actuales de la entidad:
- si el bit está presente, llama entity.G0(Z/M,0);
- si no, llama entity.G0(Z/M,1).

G0 es una ruta local de ejecución de acción sobre la entidad. Entre sus efectos internos se encuentran validaciones de estado, temporización y cambios de valores locales; no se asigna un nombre como ataque, habilidad o interacción a actionIndex sin resolver la tabla Z/M.

### 266.3. Asociación de objetos b0/u

Después prepara un array temporal de diez referencias. En un bucle fijo de hasta diez iteraciones:
- lee un signed byte;
- usa ese valor como índice en b0/l.G1;
- obtiene el objeto b0/u correspondiente y lo guarda.

En la primera referencia, compara entity.p con b0/u.j y fija entity.x en 1 o -1 según el resultado. Si se consiguió leer al menos una referencia, crea entity.L0 con el tamaño realmente leído, copia las referencias y limpia entity.I0.

No existe un contador de longitud explícito para esta lista en el cuerpo inspeccionado: el límite es diez entradas y el handler conserva solo las que pudo leer antes de la ruta de excepción. Los índices se leen como signed byte, no unsigned.

### 266.4. Consecuencia

Outer +54 combina una acción Z/M aplicada a una entidad existente con una asociación de objetos b0/u tomados de la colección de escena G1. No contiene nuevas coordenadas ni crea esos objetos; enlaza referencias que ya están cargadas en el cliente.

La acción G0 puede consumir el valor U0 descrito en la sección 261, por lo que este paquete conecta el selector Z/M con el indicador de progreso/recurso. El nombre del recurso y el significado de cada Z/M siguen sin resolverse.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :sswitch_4; b0/e.G0(LZ/M;I); b0/l.D(I), b0/l.G1, b0/l.u1; modelo b0/u.

**Pendiente:** decodificar la tabla Z/M, explicar el propósito de entity.L0 y b0/u.j, y rastrear el origen de actionIndex.



## 267. Outer +50 (0x32): bandeja de notificaciones con estado local de lectura

### 267.1. Payload

El sparse-switch de a0/a.n asigna outer +50 a :sswitch_5. El handler:
1. lee signed byte count;
2. limpia b0/y.P2;
3. por cada entrada crea b0/k y lee:
   - signed short → b0/k.c;
   - modified UTF → b0/k.a;
   - modified UTF → b0/k.b;
4. agrega el objeto a P2.

Después forma la clave local como String(c) (el parser concatena el short con una cadena vacía; no agrega sufijo de versión) y llama LM/a.D(clave). LM/a.D lee el primer byte del archivo local y devuelve -1 si no existe. Si devuelve -1, marca b0/k.d=false; cualquier otro byte marca d=true. Esto es un marcador local de estado, no una descarga ni un asset de imagen.

### 267.2. Presentación

b0/y.b1() configura el número de filas/scroll y usa separación vertical 24. La lista se representa en la rama D=23 del renderer. El encabezado localizado Z/Y.J1 es “Pemberitahuan” (“Notificaciones” en el catálogo indonesio del APK). El renderer dibuja:
- b0/k.a como texto principal;
- b0/k.b como texto secundario;
- b0/k.c como ID/valor numérico;
- b0/k.d como estado local de lectura: d=false conserva el indicador/estilo de atención de entrada nueva; d=true representa la entrada ya marcada localmente.

El parser reemplaza la colección completa en cada mensaje; no es una actualización incremental por ID.

### 267.3. Alcance

Outer +50 entrega una lista de notificaciones con ID, título y cuerpo. La clave local es el ID decimal sin sufijo. Al seleccionar una fila, b0/y.o1() marca d=true y llama LM/a.Z(1,String(c)), que guarda un byte 1 bajo esa clave; después divide el cuerpo b en líneas y lo presenta en el panel de detalle. Esta acción es local: no envía un paquete de lectura al servidor en la rama inspeccionada. La interfaz confirma el rol de notificaciones, aunque el origen y semántica del contenido siguen dependiendo del servidor.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :sswitch_5; b0/k.smali; b0/y.smali métodos b1() y renderer de P2; LM/a.D(String).

**Pendiente:** localizar el evento que provoca la carga de la lista +50; identificar qué servicio produce cada notificación y si el servidor recibe alguna confirmación de lectura por otra familia de paquetes.


## 268. Outer +27 (0x1B): menú de opciones proporcionado por el servidor y selección de un short

### 268.1. Payload entrante

El sparse-switch de `a0/a.n` asigna outer +27 a `:sswitch_8`. El handler crea un vector de opciones, lee un modified UTF inicial consumido pero no conservado, lee signed byte `optionCount` y por cada opción lee modified UTF `label` + signed short `optionValue`. Crea `Z/c` con label, callback `0x15AF3` y optionValue encapsulado como `Short`, y entrega el vector a `b0/t.e(...)` para mostrar el menú.

El contador es signed byte. Cada opción conserva el short firmado; no es un índice de lista implícito.

### 268.2. Selección cliente → servidor

El callback `0x15AF3` está en `f0/a.e(int,Object)`. Recibe el `Short`, crea outer +27 y escribe únicamente ese signed short. No vuelve a enviar el título ni el texto de la opción.

Por tanto, el protocolo es servidor → cliente: UTF inicial + byte count + pares (UTF label, signed short optionValue); cliente → servidor: signed short optionValue. El servidor define las etiquetas y valores disponibles; el cliente devuelve el valor de la opción elegida.

### 268.3. Límites

El callback confirma que el valor enviado no es el índice visual del menú, sino el short almacenado como objeto de cada opción. No se asigna significado de negocio a `optionValue` sin rastrear las respuestas posteriores y las etiquetas localizadas.

**Evidencia:** REA workflow #440, APK original, `a0/a.smali :sswitch_8`; `b0/t.e(Lh0/g;)`; `f0/a.smali` callback `e(ILjava/lang/Object;)V` rama `:sswitch_1d`.

**Pendiente:** identificar el significado del UTF inicial, el destino de `optionValue` en el servidor y la respuesta que sigue a la selección.


## 269. Outer +20 (0x14): máquina de estados de una interacción LZ/k y creación de panel Z/h

### 269.1. Enrutamiento y primer byte

El sparse-switch de `a0/a.n` asigna outer +20 a `:sswitch_a`, que llama `a0/a.o(message)`. El método lee signed byte `mode`; solo `mode == 0` continúa y delega en `a0/a.w(message,0)`. Otros valores terminan sin procesar más campos en esta ruta.

`a0/a.w` lee un segundo signed byte `subtype`:

### 269.2. subtype 0: creación de contexto LZ/k

Lee signed short → `LZ/k.b`; modified UTF → `j`; modified UTF → `k`; int32 → `e`; signed short → `f`; signed byte → `g`. Crea `LZ/k` con `a=0`, `h=0`, `i=0`, lo guarda en `b0/l.i4`. Los campos mutables `c,d,m` y timestamp `n` se completan en actualizaciones posteriores.

### 269.3. subtype 1: actualización de dos int32

Lee dos int32 y, si `b0/l.i4` existe, los asigna a `c` y `d`. Si no hay contexto previo, los valores se consumen sin crear uno.

### 269.4. subtype 2: cierre y creación de panel Z/h

Lee signed byte `status`: 1 → mode interno 1; 2 → mode interno 2; cualquier otro valor → mode interno 0. Después limpia `b0/l.i4` y llama `b0/l.l(...)` para crear `Z/h`: inicializa colección de opciones, crea dos arrays de bytes de longitud 10, copia parámetros numéricos, conserva un short y un array opcional `Z/F[]`, ejecuta `Z/h.c()`, `Z/h.a()` y lo registra mediante `b0/l.k(Z/h)`.

Esta ruta reemplaza el contexto `LZ/k` por un panel/objeto de interacción `Z/h`; no se puede asumir que sea compra o intercambio sin resolver etiquetas y origen.

### 269.5. subtype 4 y 5: actualización parcial

- subtype 4: lee dos signed bytes y, si `LZ/k` existe, actualiza `h` e `i`.
- subtype 5: lee signed short y, si `LZ/k` existe, actualiza `m` y guarda timestamp local actual en `n`.
- subtype 3 y otros valores: no tienen una rama de lectura adicional identificada aquí.

### 269.6. Límites

El paquete es una máquina de estados dirigida por dos bytes de modo/subtipo. Los campos UTF, int32, shorts y bytes tienen anchuras distintas y deben preservarse exactamente. No se identificó todavía el paquete saliente que inicia la interacción ni el nombre funcional de `LZ/k`/`Z/h`.

**Evidencia:** REA workflow #440, APK original, `a0/a.smali :sswitch_a`; `a0/a.o(LY/a;)`, `a0/a.w(LY/a;,I)`; `b0/l.l(IIIIIIIS[LZ/F;)`; `Z/k.smali`; `Z/h.smali`.

**Pendiente:** localizar callbacks que crean el modo 0, traducir `j/k` y los textos de `Z/h`, y seguir subtype 2 hasta el siguiente estado de servidor.


## 270. Outer +29 (0x1D): reemplazo de tabla de filas con campos opcionales

### 270.1. Enrutamiento

El sparse-switch de `a0/a.n` asigna outer +29 a `:sswitch_7`, que delega en `b0/l.c0(message)`. El handler llama primero `b0/H.a()` y luego lee signed byte `count`.

### 270.2. Estructura por registro

Crea arrays de longitud `count`: `n:[I`, `o:[I`, `p:[I`, `q:[I`, `r:[I`, `s:[I`, `t:[String]` y `u:[String]`. Por cada registro lee cuatro signed bytes y los guarda en `n/o/p/q`. Después lee signed byte `hasExtra`:
- si `hasExtra == 1`, lee modified UTF → `t`; int32 → `r`; modified UTF → `u`; int32 → `s`;
- cualquier otro valor no consume esos cuatro campos y deja los valores por defecto.

Los arrays se reemplazan por completo en cada paquete. No hay ID por registro ni merge.

### 270.3. Efecto en la interfaz

Después de parsear, establece `b0/y.D=3`, llama `S0(0)` y `Q0()`, reinicia índices locales `m/n`, y llama `n1()` para configurar/refrescar la vista. La pantalla consume la tabla, pero el parser no asigna nombres de dominio a `n–u`.

### 270.4. Compatibilidad

`count`, `hasExtra` y los cuatro campos base son signed byte. Los dos textos son modified UTF y los dos valores asociados son int32. El bloque extra solo existe cuando `hasExtra == 1`.

**Evidencia:** REA workflow #440, APK original, `a0/a.smali :sswitch_7`; `b0/l.c0(LY/a;)`; `b0/y.S0(I)`, `Q0()`, `n1()`.

**Pendiente:** identificar la pantalla D=3, las etiquetas de sus ocho arrays y el evento que solicita esta tabla.


## 271. Outer +43 (0x2B): actualización de contador Z/T y dos parámetros espaciales del jugador local

### 271.1. Payload y destino

El sparse-switch de a0/a.n asigna outer +43 a :sswitch_6. La rama:
1. establece f0/a.N = 50;
2. lee signed short → b0/e.a0().q0.h;
3. si b0/e.a0().H0 no es null, llama Z/z.k1(), que recorre b0/l.H1 y limpia en cada Z/z los campos k2 y j2;
4. intenta leer dos signed shorts → b0/e.a0().A1 y B1.

La lectura de A1/B1 está dentro de un try/catch local; si falla, la rama conserva los campos que hayan podido actualizarse.

### 271.2. Uso confirmado de q0.h

El renderer b0/y muestra q0.h en la interfaz cuando el tipo q0.a coincide con 10. En ese caso forma el texto como q0.h / q0.b[10], y lo dibuja junto a otros elementos del panel. Esto confirma que h es el valor actual de una pareja contador/total en ese modo específico.

### 271.3. Uso de A1/B1

El renderer de entidad b0/e.c0(La0/b) consulta A1 y B1 cuando ambos son distintos de cero y w != 14. Los compara directamente con p/q de la entidad, calcula diferencias horizontal/vertical y elige una de dos presentaciones: un indicador direccional de borde cuando la separación supera aproximadamente 150 unidades, o un marcador cercano cuando la diferencia horizontal cae por debajo del umbral local (16). Usa los sprites b0/l.q3 y b0/y.c2, con fase animada ligada a f0/a.M. Por tanto A1/B1 son un par de referencia espacial consumido por el renderer; no modifican p/q ni ejecutan movimiento.

### 271.4. Límites

El paquete contiene tres signed shorts, pero sus campos no tienen la misma función: q0.h se presenta como contador en un modo concreto; A1/B1 afectan a una rutina espacial local. El mensaje no incluye ID de entidad porque modifica directamente el singleton local. f0/a.N=50 es un contador global decrementado por el loop de actualización de f0/a, no una duración en milisegundos.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :sswitch_6; b0/y.smali renderer de q0.h; b0/e.smali update loop; Z/z.k1().

**Pendiente:** identificar la etiqueta q0 asociada al modo 10 y el propósito espacial de A1/B1; averiguar qué evento del servidor envía outer +43.


## 272. Outer -74 (0xB6): negociación de versión y transferencia de archivos de recursos

**Evidencia primaria:** árbol decoded-original del artefacto workflow #440, a0/a.smali :sswitch_e, a0/b.smali O(byte), b0/E.smali callback e(ILjava/lang/Object;), M/a.smali E/C/Y/a0.

### 272.1. Solicitud inicial cliente → servidor

a0/b.O(byte) construye outer -74 con un único signed byte mode. Envía por la conexión de recursos g0/b.u cuando está disponible y no tiene el flag de estado de bloqueo; en caso contrario usa g0/b.t.

El callback de UI b0/E.e con callback ID 2 inicia el flujo y llama O(1). El cliente, por tanto, puede solicitar el proceso enviando outer -74 / mode 1.

### 272.2. mode 0 entrante: comparar ResVersion

El handler rechaza el mensaje si b0/E.w está activo. Si no:
1. lee signed byte mode;
2. para mode 0, lee int32 serverVersion;
3. lee el archivo privado ResVersion mediante LM/a.E("ResVersion"), que devuelve su contenido UTF-8 como String;
4. intenta parsear el texto local como int; si no existe o no es numérico usa -1;
5. compara el entero local con serverVersion.

Si coinciden, el cliente considera que el conjunto local está actualizado, limpia/reinicializa la caché de miniaturas y ajusta el estado de la UI. Si no coinciden, inicia el flujo de descarga/actualización mediante b0/E.r().

ResVersion es un marcador numérico de versión almacenado como texto, no el tamaño del archivo ni el número de bytes transferidos.

### 272.3. mode 2 entrante: un archivo por mensaje

Lee:
1. modified UTF path;
2. int32 length;
3. byte[length] y una única llamada DataInputStream.read(bytes,0,length).

El cliente divide path por "/" y conserva solo el último segmento. Construye la clave privada como escala + basename, donde escala procede de La0/b.h. Después llama LM/a.Y(key,bytes), que guarda el bloque en almacenamiento privado con el sufijo de versión del cliente.

Actualiza el progreso:
- incrementa b0/E.F en uno;
- calcula b0/E.D = (F × 100) / E.

No hay contador de chunks en este cuerpo: cada paquete mode2 representa una entrega de archivo con su path y bloque de bytes.

**Detalle de lectura:** igual que otros bloques binarios del cliente original, esta ruta usa read() una sola vez y no comprueba el número de bytes retornados ni usa readFully(). Puede guardar un buffer parcialmente inicializado si el stream entrega menos bytes que length.

Si LM/a.m es 3 o 5, después de escribir el archivo duerme length/100 milisegundos. Es una pausa artificial de la versión original, no parte del protocolo.

### 272.4. mode 3 entrante: confirmar versión y finalizar

Lee int32 newVersion, lo convierte a String y guarda el valor bajo la clave ResVersion mediante LM/a.a0("ResVersion", value).

Después:
- envía outer -74 / mode 3 como confirmación cliente → servidor;
- refresca la interfaz;
- limpia caches temporales de recursos/miniaturas;
- ejecuta System.gc();
- actualiza flags de finalización y llama a las rutinas de cierre/refresco de la pantalla de descarga.

### 272.5. Máquina de estados comprobada

| Dirección | Outer -74 | Cuerpo | Efecto |
|---|---|---|---|
| cliente → servidor | mode 1 | byte | iniciar comprobación/descarga |
| servidor → cliente | mode 0 | byte + int32 version | comparar con ResVersion |
| servidor → cliente | mode 2 | byte + UTF path + int32 length + bytes | guardar un archivo y avanzar progreso |
| servidor → cliente | mode 3 | byte + int32 newVersion | guardar versión y finalizar |
| cliente → servidor | mode 3 | byte | confirmar finalización |

La rama entrante no implementa un caso específico para mode 1 en el bloque inspeccionado.

### 272.6. Límites y compatibilidad

- Los directorios de path se descartan para construir la clave local; se conserva el basename junto a la escala.
- No se observa validación del length antes de asignar el array.
- No se valida que read() complete el array.
- La versión se persiste solo en mode 3, después de las entregas mode2.
- La pausa length/100 depende del modo local LM/a.m y no debe reproducirse como retraso de red en un servidor.

**Pendiente:** identificar cómo se determina E (total de archivos), el límite de length, la política ante nombres repetidos y el mensaje de error/reintento si un archivo llega incompleto.

## 273. Outer -57 (0xC7): diálogo de dos opciones asociado a coordenadas

### 273.1. Payload

El sparse-switch de a0/a.n asigna outer -57 a :sswitch_d. El handler lee:
1. modified UTF messageText;
2. int32 x;
3. int32 y.

Llama b0/l.u(x,y,messageText).

### 273.2. Presentación

b0/l.u crea un objeto La/d y conserva x/y en sus campos a/b. Después construye un diálogo con:
- texto messageText;
- botón localizado Z/Y.g1 con callback 0x2EE2;
- botón localizado Z/Y.h1 con callback 0x2EE3;
- el mismo objeto La/d como dato asociado a ambos botones.

El diálogo se presenta mediante b0/l.L0(...). No se lee un ID de entidad ni se comprueba que x/y correspondan a una entidad activa.

### 273.3. Límites

El paquete es una invitación/confirmación de dos opciones anclada a dos valores int32. Los callbacks se crean con el objeto de coordenadas, pero no se identificó en el árbol inspeccionado el handler que consume 0x2EE2/0x2EE3; no se atribuye efecto de aceptación/rechazo, compra o movimiento sin esa prueba.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :sswitch_d; b0/l.u(IILjava/lang/String;); b0/l.L0(String,Z/c,Z/c).

**Pendiente:** localizar el dispatcher real de callbacks 0x2EE2/0x2EE3 y determinar qué representan x/y.

## 274. Outer -14 (0xF2): creación de un marcador animado ligado a una entidad

### 274.1. Payload

El sparse-switch de a0/a.n asigna outer -14 a :sswitch_c. Lee:
1. int32 entityId;
2. resuelve la entidad con b0/l.D(entityId); si no existe, cierra el mensaje y retorna;
3. cuatro signed shorts.

### 274.2. Construcción de Z/m

Crea Z/m con los campos:
- primer short → posición inicial x;
- segundo short → posición inicial y;
- entity.p y entity.q → posición objetivo actual de la entidad;
- tercer y cuarto short → parámetros adicionales de movimiento/animación.

Agrega el objeto a b0/l.E1.

### 274.3. Ciclo de vida y render

Z/m no se registra en b0/l.D1 y no modifica directamente entity.p/q. Es un objeto visual transitorio:
- el update loop llama Z/m.i(), que mueve sus coordenadas hacia el objetivo y avanza su estado/animación;
- el renderer llama Z/m.h(La0/b), que dibuja los recursos asociados a su definición Z/q;
- cuando llega a su condición terminal, se elimina de E1.

La animación puede usar la definición Z/q del recurso y miniaturas/efectos locales; no es el movimiento normal outer -3 ni el evento de transición Z/V de outer -65.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :sswitch_c; Z/m.smali constructores <init>(SSIIII), métodos i() y h(La0/b;); b0/l.E1 update/render loops.

**Pendiente:** significado de los dos shorts finales y de los recursos Z/q que seleccionan el aspecto del marcador.

## 275. Outer -112 (0x90): cambio de estado de un objeto b0/u por índice de escena

### 275.1. Payload

El sparse-switch de a0/a.n asigna outer -112 a :sswitch_10. Lee signed byte mode.

- mode 0: lee signed byte objectIndex, resuelve b0/u mediante b0/l.H(index) y llama j().
- mode 1: lee signed byte objectIndex, resuelve b0/u, lee signed short value y llama A(value).
- otros valores: no tienen una rama de lectura específica en este handler.

### 275.2. Mutación del objeto

En b0/u:
- j() asigna a=false;
- A(short) asigna a=true y guarda el short en b.

El paquete no contiene un ID de entidad ni un ID de definición; el byte identifica una posición en la colección local de objetos b0/u que ya se cargó en la escena.

### 275.3. Alcance

Outer -112 cambia un flag y, opcionalmente, un short de un objeto de escena existente. No crea ni elimina el objeto. El significado de a/b depende del renderer y del subtype de b0/u; no se etiqueta como puerta, interruptor, cofre o mecanismo sin más evidencia.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :sswitch_10; b0/l.H(byte); b0/u.j() y b0/u.A(short).

**Pendiente:** rastrear el uso de b0/u.a/b por subtype y los eventos de interacción que provocan mode0/mode1.


## 276. Outer -94 (0xA2): sincronización del tiempo restante de una habilidad/acción local

### 276.1. Payload opcional

El packed-switch de a0/a.n asigna outer -94 a :pswitch_2a. Si DataInputStream.available() no es mayor que cero, la rama termina sin cambios. Si hay datos, lee:
1. signed short skillKey;
2. int32 remainingTime.

### 276.2. Búsqueda y actualización

Busca en b0/e.a0().m0 los objetos Z/K cuyo campo b coincide con skillKey. Para cada coincidencia:
- lee Z/K.e como duración total configurada;
- si remainingTime < duración total, fija Z/K.f = currentTimeMillis() - (duraciónTotal - remainingTime).

No cambia la duración total e ni agrega una habilidad nueva. Ajusta el timestamp de inicio local para que el renderer calcule el tiempo restante indicado por el servidor.

La colección m0 contiene los objetos Z/K usados por los slots de acción/habilidad de la entidad local. El par (skillKey, remainingTime) sincroniza el temporizador de una entrada existente.

### 276.3. Efectos auxiliares y límites

Antes de buscar la entrada, la rama invoca LM/a.L(17,0.5f) e incrementa h0/c.a. Es una operación auxiliar local; no forma parte del payload.

No hay contador de registros ni ID de entidad en el paquete. Solo puede actualizar el estado de la entidad local y de una entrada Z/K ya cargada.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_2a; b0/e.a0().m0; Z/K fields b/e/f; renderer de slots Z/K.

**Pendiente:** traducir skillKey a la definición Z/N y comprobar si remainingTime usa milisegundos en todos los tipos de acción.

## 277. Outer -99 (0x9D): reemplazo de lista de entradas asociadas a entidades

### 277.1. Modo y cabecera

El packed-switch de a0/a.n asigna outer -99 a :pswitch_2f. Lee signed byte mode:
- solo mode == 0 continúa;
- otros valores terminan sin reemplazar la lista.

En mode 0 limpia b0/y.g0 y lee unsigned byte count.

### 277.2. Registro por entrada

Para cada entrada:
1. crea un b0/e auxiliar;
2. int32 → entityId / b0/e.y;
3. cinco signed shorts → e2, d2, g2, f2, h2;
4. modified UTF → nombre b0/e.X;
5. modified UTF → texto de la entrada;
6. DataInputStream.readBoolean() → flag.

Crea un b0/p con el texto, adjunta el b0/e auxiliar en b0/p.c y guarda el booleano en b0/p.e. Agrega el b0/p a b0/y.g0.

Después llama b0/y.Y0() y n1() para reconstruir/refrescar la vista.

### 277.3. Interpretación

La lista contiene una referencia de entidad y metadatos de apariencia/nombre más un texto y un booleano por entrada. El objeto b0/e es auxiliar y se adjunta al registro de UI; este handler no inserta las entidades en b0/l.D1.

Por eso se clasifica como lista de entradas asociadas a entidades para una pantalla, no como paquete de spawn ni como una lista confirmada de amigos/miembros de grupo.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_2f; b0/y.g0, Y0(), n1(); b0/p.smali.

**Pendiente:** identificar la etiqueta de pantalla, el significado del booleano y si las entradas son participantes, mensajes, contactos u otra colección.

## 278. Outer -98 (0x9E): diálogo de dos botones con texto y dato de acción

### 278.1. Payload

El packed-switch de a0/a.n asigna outer -98 a :pswitch_2e. Lee signed byte mode y pone b0/t.a=false.

Si mode == 0, lee:
1. modified UTF bodyText;
2. modified UTF actionData.

Crea dos botones:
- Z/Y.g1 con callback 0xD8E4D y actionData como dato;
- Z/Y.h1 con callback 0xD8E4C y dato null.

Pasa ambos botones y bodyText a f0/a.D(...) para mostrar el diálogo.

Para otros valores de mode no se observa lectura adicional ni creación de botones en esta rama.

### 278.2. Diferencia frente a otros diálogos

No es outer -70: no contiene dialogId ni un segundo modo de botón con URI explícito. Tampoco es outer -57, que adjunta dos coordenadas int32 y callbacks 0x2EE2/0x2EE3. Aquí hay solo texto + dato opaco + dos acciones localizadas.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_2e; f0/a.D(String,Z/c,Z/c).

**Pendiente:** localizar el dispatcher de callbacks 0xD8E4D/0xD8E4C y determinar si actionData es URI, código de invitación, identificador u otro dato.

## 279. Outer -97 (0x9F): actualización de un valor numérico largo del perfil

### 279.1. Payload

El packed-switch de a0/a.n asigna outer -97 a :pswitch_2d. Lee un único int32 y lo convierte a long, guardándolo en b0/e.S.

El campo no se recibe como int64; la conversión a long ocurre dentro del cliente.

### 279.2. Presentación

El renderer de b0/y construye un texto con la etiqueta localizada Z/Y.D1 y el valor b0/e.S formateado por LM/a.r(long). Ese formatter inserta separadores de miles con puntos y no convierte el valor a fecha/hora.

Por tanto, el paquete actualiza un contador/valor numérico de perfil presentado en pantalla. No se asigna moneda, experiencia, reputación o puntuación sin recuperar la etiqueta D1 y el contexto de la vista.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_2d; b0/y.smali renderer; M/a.r(long).

**Pendiente:** recuperar Z/Y.D1 y rastrear otros escritores/consumidores de b0/e.S.

## 280. Outer -96 (0xA0): carga completa de una lista tipada Z/W

### 280.1. Cabecera y reemplazo

El packed-switch de a0/a.n asigna outer -96 a :pswitch_2c. Lee:
1. signed byte mode;
2. limpia b0/y.f0;
3. modified UTF title;
4. signed byte count.

Crea una lista nueva y lee count registros Z/W.

### 280.2. Formato de cada Z/W

Cada registro consume, en orden:
1. int32 → h;
2. int32 → g;
3. signed short → a;
4. signed short → b;
5. signed short → c;
6. signed short → d;
7. modified UTF → e;
8. modified UTF → f;
9. modified UTF → i.

Agrega cada Z/W a b0/y.f0.

### 280.3. Presentación

Al terminar:
- guarda title en b0/y.A;
- llama b0/y.m1(mode) para configurar la vista según el modo recibido;
- llama b0/y.n1() para refrescarla.

El count es signed byte. No existe un ID por fila ni un mecanismo de merge: el vector f0 se limpia y reemplaza en cada mensaje.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_2c; Z/W.smali; b0/y.m1(B) y n1().

**Pendiente:** identificar los títulos y el significado de los campos Z/W a–i mediante sus consumidores y etiquetas localizadas.


## 281. Outer -95 (0xA1): máquina de estados de asociación entre entidades y objetos b0/u

### 281.1. Cabecera y modos observados

El packed-switch de a0/a.n asigna outer -95 a :pswitch_2b. Lee signed byte mode. Se observan ramas para 0, 1, 2, 3, 5, 6 y 7; no se encontró una rama de lectura para mode 4.

Esta familia manipula el objeto b0/u asociado al campo F0 de una entidad y la colección global b0/l.G1. No crea una entidad nueva.

### 281.2. mode 0: crear y asociar objeto

Lee:
1. int32 entityId;
2. signed short objectType/config;
3. int64 timeValue.

Si entityId corresponde al jugador local:
- crea b0/u en una posición lateral calculada desde la coordenada p del jugador (±40 según entity.x) y q actual;
- marca el objeto J=true;
- lo asigna a player.F0 y lo agrega a b0/l.G1;
- crea un efecto m/e con ID 18 en la posición del objeto;
- asigna player.G0=30.

Si entityId corresponde a una entidad remota existente, crea el objeto en las coordenadas p/q de esa entidad, lo marca J=true, lo asigna a entity.F0 y lo agrega a G1.

Si no hay entidad activa, intenta recuperar un b0/u existente por ID; si no existe, crea un objeto placeholder con coordenadas (-100,-100), lo marca J=true y lo agrega a G1.

El constructor conserva objectType/config y timeValue en los campos internos de b0/u. La llamada también incrementa un contador local h0/c y aplica LM/a.L(17,0.5f).

### 281.3. mode 1: enlazar un objeto existente

Lee:
1. int32 entityId;
2. signed byte objectIndex.

Resuelve la entidad local o remota y el objeto mediante b0/l.I(objectIndex). Si ambos existen y la entidad tiene F0, llama F0.h(object) para enlazar el objeto existente. No crea una nueva instancia b0/u.

### 281.4. mode 2: asociar objeto y actualizar tiempo/estado

Lee:
1. int32 entityId;
2. int32 objectIndex;
3. int64 timeA;
4. int64 timeB.

Resuelve entidad y objeto. Si existen:
- enlaza el objeto a F0 mediante h(object);
- guarda timeA en b0/u.h;
- llama b0/u.E();
- si timeB == 0, restablece j/k desde r/s y muestra el texto localizado Z/Y.v2 mediante b0/l.J0;
- si timeB != 0, construye el texto "-"+timeB y lo presenta con el mismo helper.

Los dos long se mantienen separados; no se presupone que ambos sean duración absoluta ni timestamp Unix.

### 281.5. mode 3: acción Z/M y reasignación de objeto

Lee:
1. int32 entityId;
2. signed byte actionIndex;
3. int32 objectIndex;
4. int64 timeA;
5. int64 timeB.

Resuelve la entidad. Consulta el bit 0x02 del mapa en sus coordenadas y llama entity.G0(b0/l.u1[actionIndex], 0/1) según ese bit.

Después resuelve el objeto b0/u por objectIndex, actualiza entity.x según la posición horizontal relativa al objeto, lo asigna a entity.E0, guarda timeB en b0/u.h y llama b0/u.E(). Si timeA==0, restablece j/k desde r/s y muestra Z/Y.v2; en otro caso presenta "-"+timeA.

### 281.6. mode 5 y 6: terminar/limpiar estado de objeto

- mode 5: lee int32 entityId; si corresponde a entidad local o remota existente y tiene F0, llama F0.C().
- mode 6: lee int32 entityId; la ruta limpia la asociación y elimina de G1 los objetos cuyo campo w coincide con entityId. Para la entidad local pone F0=null; para entidad remota hace lo mismo sobre la entidad encontrada.

### 281.7. mode 7: desvinculación completa

Lee int32 entityId. Si corresponde al jugador local, pone F0=null y recorre G1 eliminando objetos cuyo w coincide con entityId. Si es remoto, recorre la misma colección para quitar coincidencias y limpia F0 de la entidad encontrada.

Mode 6 y mode 7 comparten efectos de limpieza, pero siguen siendo ramas separadas en el parser; conservar ambas.

### 281.8. Clasificación y límites

Outer -95 controla un ciclo de vida de objetos b0/u asociados a entidades: creación, enlace, actualización de tiempos/estado, acción Z/M, finalización y eliminación. El cliente muestra texto localizado y crea un efecto m/e en la ruta local. No se asigna un nombre como montura, vehículo, mascota, carga o transporte sin recuperar etiquetas y consumidores del objeto.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_2b; b0/u constructors/methods E(), h(), C(); b0/e fields F0/E0/G0; b0/l.G1, I(int), D(int), u1; m/e constructor.

**Pendiente:** resolver b0/u fields J/Y/E/h/w y Z/Y.v2; verificar si mode6 y mode7 representan dos etapas distintas de desmontaje o si uno es compatibilidad histórica.


## 282. Outer -93 (0xA3): tabla de validación ligera para caché de recursos indexados

### 282.1. Payload

El packed-switch de a0/a.n asigna outer -93 a :pswitch_29. Lee:
1. signed short count;
2. crea h0/a.r:[B] de longitud count;
3. lee count signed bytes y los guarda en la tabla.

No hay ID por registro: el índice de la tabla es el ID corto del recurso que después consulta h0/a.

### 282.2. Consumidor y algoritmo

En h0/a.d(La0/b), al abrir un recurso con ID h0/a.c:
1. lee los bytes del archivo privado asociado a ese recurso;
2. si h0/a.r existe, toma expected = r[resourceId];
3. calcula actual = cachedBytes.length % 127;
4. compara actual con expected.

Si coincide, decodifica los bytes y los guarda en la caché gráfica local. Si falta el archivo o el residuo no coincide, intenta resolver una alternativa mediante LM/a.A(resourceKey). Si tampoco existe, crea un placeholder y llama La0/b.F(resourceId).

La tabla no contiene hashes ni sumas criptográficas: es una comprobación de longitud módulo 127. No garantiza integridad del contenido, solo detecta algunas diferencias de tamaño.

### 282.3. Relación con solicitudes

La0/b.F(short) construye outer -32 (0xE0) con un único signed short resourceId, usando el canal de recursos cuando está disponible. Este es el fallback de solicitud para el recurso h0/a que falta o no pasa la comprobación.

No se ha emparejado esta solicitud con un paquete de respuesta de bytes: el parser entrante outer -32 observado en el dispatcher principal tiene otro cuerpo (un long para el estado local), descrito en la sección 286. No asumir que ese parser sea la respuesta del recurso.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_29; h0/a.d(La0/b;); a0/b.F(short); LM/a.C/A.

**Pendiente:** identificar el mensaje de entrega de bytes que completa la solicitud -32 y establecer si el residuo módulo 127 se recalcula al guardar cada archivo.

## 283. Outer -92 (0xA4): cambio remoto de clienttype y limpieza selectiva de recursos locales

### 283.1. Payload

El packed-switch de a0/a.n asigna outer -92 a :pswitch_28. Lee un único signed byte newClientType y lo asigna a LM/a.m.

### 283.2. Persistencia y limpieza

Comprueba la existencia de la clave local ResVersion:
- si existe, llama LM/a.e();
- si no existe, no ejecuta esa limpieza y muestra el mensaje localizado Z/Y.C2.

LM/a.e() enumera los archivos del directorio privado de la aplicación y elimina los que no estén en esta lista de excepciones:
- archivo de versión del cliente 2.5.0;
- svselect;
- acc;
- pass;
- check.

Los valores de preferencias preservados no se registran ni se reproducen aquí. Después de la limpieza, el handler persiste:
- newClientType bajo la clave clienttype;
- el zoom actual La0/b.h bajo lastZoomlevel.

La limpieza elimina también los recursos descargados/versionados que no estén en las excepciones, incluida la clave ResVersion. No es una simple modificación visual del byte de cliente.

### 283.3. Consecuencia

Outer -92 es una orden remota de cambio de clienttype que puede invalidar la caché privada y forzar una futura actualización/descarga de recursos. El byte debe conservarse como signed byte en el parser; la escritura de preferencias se realiza mediante LM/a.Z.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_28; M/a.e(), M/a.Z(int,String), M/a.E(String).

**Pendiente:** determinar qué valores de clienttype existen y qué conjuntos de recursos selecciona cada uno.

## 284. Outer -91 (0xA5): reemplazo de dos columnas de etiquetas de pestañas

### 284.1. Payload

El packed-switch de a0/a.n asigna outer -91 a :pswitch_27. Lee:
1. signed byte count;
2. por cada índice, modified UTF firstLabel y modified UTF secondLabel.

Crea dos arrays String[count] y los asigna a b0/y.K y b0/y.L.

### 284.2. Presentación

Después llama b0/y.g1() y n1() para reconstruir/refrescar la vista. Las dos cadenas de cada índice son etiquetas paralelas para la misma posición de pestaña/fila; el parser no lee IDs, flags ni datos de contenido.

El count es signed byte. No se mezcla con la lista de filas outer +112 ni con los encabezados de outer -96: son arrays distintos y tienen rutas de presentación diferentes.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_27; b0/y.g1() y n1().

**Pendiente:** identificar la pantalla que consume K/L y si las dos columnas representan nombre/subtítulo, dos idiomas o dos estados.

## 285. Outer -90 (0xA6): actualización de estado y apariencia parcial de una entidad

### 285.1. Prefijo y sentinel

El packed-switch de a0/a.n asigna outer -90 a :pswitch_26. Lee:
1. signed byte mode;
2. int32 entityId.

Resuelve la entidad local o remota. El valor mode solo actúa como sentinel:
- mode == -1: no lee los campos siguientes;
- cualquier otro valor: lee tres signed shorts y un signed byte.

### 285.2. mode distinto de -1

Lee:
1. signed short → entity.e2;
2. signed short → entity.g2;
3. signed short → entity.f2;
4. signed byte → entity.v3.

Si la entidad existe, activa entity.d=true. Para la entidad local, cuando v3 != 0, además limpia x3 y G1. Cada short se asigna solo si su valor es distinto de -1; el sentinel -1 conserva el campo previo.

### 285.3. mode == -1

Si la entidad existe, limpia:
- entity.d=false;
- entity.v3=0.

No lee shorts ni byte de estado en esta rama.

### 285.4. Reconciliación de efectos y flags globales

Si la entidad existe, el handler llama m/e.a(entity), que reconstruye/limpia su estado de efectos como en outer -64. Si h2==30 y f0 es true, activa b0/l.x4.

Si entity.f0 es true, reinicia los flags globales A4/B4 y recorre los slots t0 del jugador local. Para definiciones Z/q con ID 17 o 193, si el campo de cantidad g es positivo, actualiza A4 o B4 respectivamente.

### 285.5. Diferencia frente a outer -64

Outer -64 solo lee entityId + effectKey y llama m/e.a(entity). Outer -90 añade un modo sentinel y puede actualizar d, v3, e2, g2 y f2 antes de reconciliar los efectos. No son dos serializaciones intercambiables.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_26; b0/e fields d/v3/e2/g2/f2/f0/h2/t0; m/e.a(Lb0/e;); b0/l flags x4/A4/B4.

**Pendiente:** significado de d/v3 y de los IDs de definición 17/193; determinar si el paquete se usa para estados temporales, montura, transformación u otra condición.

## 286. Outer -32 (0xE0): actualización entrante de un contador largo, distinta de la solicitud saliente de recurso

### 286.1. Cuerpo entrante

En el dispatcher principal a0/a.n, outer -32 cae en :pswitch_c. El cuerpo entrante contiene un único int64 newValue, asignado a b0/e.K.

El handler conserva oldValue, compara ambos:
- si newValue > oldValue, crea un texto con la diferencia newValue-oldValue y la etiqueta localizada Z/Y.O4;
- muestra el texto mediante b0/l.J0 en una posición calculada respecto al jugador local;
- actualiza el contador visual/sonoro local mediante h0/c y LM/a.L(17,0.5f).

Si newValue no supera oldValue, no muestra esa notificación positiva.

### 286.2. Cuerpo saliente observado

El método a0/b.F(short) construye el mismo outer -32 con un único signed short resourceId. Se usa desde:
- la carga de ciertos recursos de fondo/escena cuando falta una imagen local;
- el fallback de h0/a.d cuando el archivo de recurso no existe o no supera la comprobación módulo 127 (sección 282).

Por tanto, el ID outer -32 es bidireccional pero los cuerpos observados no son simétricos:
- cliente → servidor: signed short resourceId;
- servidor → cliente: signed int64 newValue.

### 286.3. Límite de correlación

No se ha demostrado que la respuesta long sea la contestación a la solicitud de recurso short. De hecho, el parser entrante actualiza b0/e.K y presenta una diferencia numérica, mientras que las llamadas salientes F(short) provienen de cargadores de recursos. Se mantienen como dos usos direccionales independientes hasta encontrar un correlador explícito o una captura autorizada que los vincule.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_c; a0/b.F(short); b0/l.J0(...); b0/e.K; h0/a.d(La0/b;).

**Pendiente:** encontrar el mensaje que devuelve los bytes de recurso solicitados por -32 y recuperar la etiqueta Z/Y.O4 para interpretar el contador K.

## 287. Outer -87 (0xA9): paquete compuesto de datos base NR_ y versión de esos recursos

### 287.1. Enrutamiento y lectura protegida

El packed-switch de a0/a.n asigna outer -87 a :pswitch_24. El handler:
1. consulta available() del DataInputStream;
2. marca el stream con límite 500.000 bytes;
3. llama a0/a.a(DataInputStream);
4. restaura el stream con reset();
5. lee el número de bytes disponibles en un buffer usando readFully(); ese buffer se descarta;
6. guarda un byte con b0/l.Z1 bajo la clave privada NRdataVersion.

El mark/reset permite que a0/a.a procese el contenido y después el handler vuelva al inicio para consumir el mensaje completo.

### 287.2. Contenido de a0/a.a

El parser lee:
1. signed byte → b0/l.Z1;
2. bloque NR_dart;
3. bloque NR_arrow;
4. bloque NR_effect;
5. bloque NR_image;
6. bloque NR_part;
7. bloque NR_skill.

Cada bloque usa LM/a.P(DataInputStream):
- int32 length;
- byte[length];
- una sola llamada DataInputStream.read(byte[]), sin comprobar el número de bytes leídos ni usar readFully.

Cada array se guarda mediante LM/a.Y bajo su clave correspondiente, con el sufijo local de versión 2.5.0. Al final intenta borrar el archivo relativo NRdata.

### 287.3. Papel de NRdataVersion

NRdataVersion contiene exactamente un byte: el valor recibido como Z1. No contiene el paquete completo ni un hash de los seis recursos. Los seis bloques quedan guardados en claves separadas; el byte actúa como marcador de versión del conjunto.

### 287.4. Diferencia frente a otras descargas

Esta familia es distinta de:
- outer -74: archivos individuales con path, longitud y versión ResVersion;
- outer -66: definición de efecto + imagen;
- outer -67: miniatura individual;
- outer -62: lista de IDs de miniaturas.

Outer -87 entrega un conjunto fijo de seis tablas/bloques NR_ en una sola respuesta.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_24 y a0/a.a(DataInputStream); M/a.P(DataInputStream), Y(String,[B); b0/l.Z1.

**Pendiente:** identificar el emisor/request de -87 y los lectores concretos de NR_dart/arrow/effect/image/part/skill después de guardarlos.

## 288. Outer -88 (0xA8): refresco de la pantalla de recursos

Outer -88 cae en :pswitch_25 y no lee campos del payload. Ejecuta:
1. f0/a.j();
2. b0/E.f().

La llamada actualiza la pantalla/controlador de recursos y su estado visual. No contiene versión, contador, ID de archivo ni confirmación de descarga. Aunque puede aparecer cerca de actualizaciones de recursos, no se afirma que sea la respuesta obligatoria de outer -87 sin un flujo que los correlacione.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_25; f0/a.j(); b0/E.f().

## 289. Outer -84 (0xAC): actualización del total de una barra de progreso de objeto b0/u

### 289.1. Payload

El packed-switch de a0/a.n asigna outer -84 a :pswitch_21. Lee:
1. unsigned byte objectIndex;
2. resuelve b0/u en b0/l.G1[objectIndex];
3. si el objeto existe, lee int64 totalValue y lo guarda en b0/u.i.

Si el índice no resuelve un objeto, el handler termina esa ruta sin asignación.

### 289.2. Uso de i

El renderer de b0/u calcula el porcentaje a partir de sus campos h e i: h × 100 / i. Por tanto, este paquete actualiza el total/denominador de la barra de progreso del objeto; el numerador h se actualiza por otras rutas.

No hay ID de entidad ni ID de definición en el payload: el byte es un índice de la colección G1 ya cargada.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_21; b0/u renderer que usa h/i; b0/l.G1.

**Pendiente:** identificar qué subtipos b0/u muestran esta barra y qué evento actualiza su numerador h.

## 290. Outer -82 (0xAE): reglas de aplicación de flags de mapa según el valor de cada tile

### 290.1. Payload

El packed-switch de a0/a.n asigna outer -82 a :pswitch_1f. Lee:
1. signed byte groupCount;
2. crea b0/J.F:[[[I y b0/J.E:[[I;
3. por cada grupo:
   - signed byte ruleCount;
   - por cada regla:
     - int32 flagMask → E[group][rule];
     - signed byte tileCount;
     - tileCount signed bytes → F[group][rule][tileIndex].

Los contadores son signed byte y los tile values también se leen como signed byte.

### 290.2. Aplicación sobre el mapa

El consumidor recorre cada celda de b0/J.g:
- obtiene el valor de tile de esa celda;
- compara ese valor contra los bytes de cada regla F[group][rule];
- cuando coincide, toma el int32 flagMask de E[group][rule] y ejecuta h[cell] |= flagMask.

Por tanto, el paquete no reemplaza el grid de tiles ni envía una matriz de flags por celda. Envía reglas compactas que derivan flags de h a partir del valor de tile g.

### 290.3. Relación con el sistema de flags

Las flags derivadas se incorporan a b0/J.h, el mismo array de bitfields documentado en las secciones 39–40. Los bits se usan después por el renderer, colisiones y lógica de movimiento. El significado de cada bit sigue siendo independiente de este paquete y no se asignan nombres semánticos a flagMask.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_1f y consumidor de E/F que recorre b0/J.g y OR-ea b0/J.h; b0/J.smali.

**Pendiente:** identificar qué mapa/versión solicita esta tabla, si reemplaza siempre reglas anteriores y el significado de cada máscara de flags.

## 291. Outer -81 (0xAF): estados de pestaña y selección de objetos del inventario local

### 291.1. Cabecera y mode 0: dos textos de pestaña

El packed-switch de a0/a.n asigna outer -81 a :pswitch_1e. Lee signed byte mode.

En mode 0:
1. lee modified UTF labelA;
2. lee modified UTF labelB;
3. llama b0/y.X0() para reiniciar la vista;
4. localiza labelA mediante h0/j.m y labelB mediante h0/j.v, usando el índice local b0/y.L2;
5. guarda los arrays resultantes en b0/y.c1 y d1;
6. llama n1().

### 291.2. mode 1: seleccionar filas del inventario

- limpia b0/y.u;
- lee signed byte count;
- por cada entrada lee signed byte slotKey;
- recorre el array local del jugador t0;
- si un Z/l tiene f == slotKey, marca Z/l.e=true y agrega ese objeto a b0/y.u.

Si el panel está visible, llama E0() para refrescarlo. El paquete selecciona objetos existentes del inventario local; no transmite definiciones ni cantidades.

### 291.3. modes 2–5: navegación/selección de panel

- mode 2: establece b0/y.v1=0 y llama z0(0);
- mode 3: establece v1=1 y llama z0(0);
- mode 4: lee signed short → U1, establece v1=0 y llama z0(1);
- mode 5: lee signed short → U1, establece v1=0 y llama z0(2).

Otros valores no tienen una rama adicional identificada.

### 291.4. Clasificación

Outer -81 combina configuración de dos etiquetas, selección de objetos del inventario por slot y cambios de modo/selección de panel. No es el mismo protocolo de pestañas outer -91 (arrays K/L) ni la lista agrupada outer +112.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_1e; b0/y.X0(), g1(), n1(), z0(), E0(); h0/j.f(); b0/e.t0.

**Pendiente:** traducir labelA/labelB y resolver los modos 2–5 con los callbacks de navegación de la pantalla.


## 292. Outer -80 (0xB0): lista de entradas asociadas a entidades con actualización y eliminación incremental

### 292.1. mode 0: reemplazo completo

El packed-switch de a0/a.n asigna outer -80 a :pswitch_1d. Lee signed byte mode y llama b0/H.a().

Si mode == 0:
1. limpia b0/y.c0;
2. lee unsigned byte count;
3. por cada entrada crea b0/e auxiliar y lee:
   - int32 → entityId/y;
   - cinco signed shorts → e2,d2,g2,f2,h2;
   - modified UTF → nombre X;
   - boolean → flag;
   - modified UTF → texto de la entrada.
4. construye b0/p con el texto prefijado por Z/Y.Q2 + ": ";
5. guarda b0/e en b0/p.c y boolean en b0/p.e;
6. agrega b0/p a c0.

Al terminar llama b0/y.a1() y n1().

### 292.2. mode 3: actualizar flag por entityId

Lee int32 entityId, busca en c0 el b0/p cuyo objeto c tenga el mismo entityId y, si lo encuentra, lee un boolean y actualiza p.e.

No reemplaza el registro completo ni vuelve a leer sus textos/shorts.

### 292.3. mode 2: eliminar por entityId

Lee int32 entityId, busca el primer b0/p cuyo objeto c tenga ese ID y lo elimina de c0. Si la vista está visible, llama F0() para refrescarla.

### 292.4. Diferencia frente a outer -99

Outer -99 también reemplaza una colección de entradas b0/p asociadas a entidades, pero usa b0/y.g0 y otro orden de campos. Outer -80 usa c0 y añade operaciones incrementales mode3 (flag) y mode2 (eliminación). Mantener ambas colecciones y parsers separados.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_1d; b0/y.c0, a1(), F0(), n1(); b0/p.smali.

**Pendiente:** traducir Z/Y.Q2, identificar la pantalla c0 y resolver el significado del booleano p.e.

## 293. Outer -79 (0xB1): actualización del valor largo y texto de la entidad seleccionada en el panel

### 293.1. Payload

El packed-switch de a0/a.n asigna outer -79 a :pswitch_1c. Lee:
1. int32 consumido pero no almacenado;
2. toma la entidad actualmente seleccionada en b0/y.l0;
3. si no existe, cierra el mensaje y retorna;
4. lee int64 → entity.m;
5. lee modified UTF → entity.W0.

### 293.2. Alcance

La actualización no busca entidad por ID: usa la referencia l0 ya seleccionada en el panel. El int32 inicial se consume pero no se conserva en esta rama.

Los campos m y W0 son parte de la entidad/panel seleccionado; no se debe confundir este mensaje con el outer -97 que actualiza el contador largo global b0/e.S.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_1c; b0/y.l0; b0/e.m y W0.

**Pendiente:** rastrear quién asigna b0/y.l0 y dónde se dibujan m/W0 para identificar el contexto funcional.

## 294. Outer -86 (0xAA): acción contextual o apertura de ficha para una entidad

### 294.1. Payload y mode 0

El packed-switch de a0/a.n asigna outer -86 a :pswitch_23. Lee signed byte mode.

En mode 0:
1. lee int32 entityId;
2. llama b0/l.O(entityId).

b0/l.O busca la entidad activa. Si existe, abre un diálogo cuyo texto combina entity.X + Z/Y.s4 y crea dos botones:
- Z/Y.g1 → callback 0x2B6A;
- Z/Y.h1 → callback 0x07D9.

Ambos callbacks reciben el objeto b0/e como dato.

### 294.2. mode 1: abrir ficha de entidad

Lee int32 entityId, busca la entidad mediante b0/l.D(entityId) y, si existe, llama b0/y.c1(entity).

c1() configura la vista D=13, limpia colecciones de detalle, conserva la entidad en b0/y.l0 y puede crear una vista secundaria si el espacio de UI lo permite. Por tanto, mode1 abre la ficha de una entidad existente, no crea ni mueve esa entidad.

### 294.3. Límites

Los modos 0 y 1 son instrucciones de UI distintas: diálogo contextual con dos acciones frente a apertura de ficha. Los efectos de los callbacks 0x2B6A/0x07D9 y el significado de Z/Y.s4 permanecen sin resolver.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_23; b0/l.O(I); b0/y.c1(Lb0/e;).

**Pendiente:** rastrear los dos callbacks y las cadenas s4/g1/h1; identificar el evento que selecciona la entidad para el panel D=13.

## 295. Outer -85 (0xAB): actualización de panel con imagen y texto, más flags de estado

### 295.1. mode 0: imagen y texto

El packed-switch de a0/a.n asigna outer -85 a :pswitch_22. Lee signed byte mode.

En mode 0:
1. unsigned short imageLength;
2. byte[imageLength], usando una sola llamada DataInputStream.read(bytes,0,length);
3. decodifica el bloque como imagen y lo guarda en b0/l.j3;
4. asigna la cadena literal "-----" a b0/l.r0;
5. lee modified UTF y lo guarda en b0/l.l0;
6. crea b0/l.q0 como int[] con longitud igual al número de caracteres de l0;
7. crea un b0/u nuevo y lo guarda en b0/l.v;
8. limpia h0/k.c.

El bloque de imagen usa unsigned short para la longitud y read() una sola vez; no usa readFully ni verifica el número de bytes realmente recibidos.

### 295.2. mode 1 y 2: flags de estado

- mode 1: establece Z/w.m=true.
- mode 2: establece Z/w.h=true y copia b0/l.j en h0/k.c.

Otros modos no tienen una rama adicional identificada.

### 295.3. Clasificación

Outer -85 actualiza una estructura visual con imagen + texto y dos flags independientes. El parser no lee ID de entidad ni nombre de producto/objeto; no se asigna a un perfil, evento, tienda o anuncio hasta rastrear la pantalla que dibuja j3/r0/l0 y el consumidor de Z/w.m/h.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_22; b0/l.j3/r0/l0/q0/v; Z/w.m/h; h0/k.c.

**Pendiente:** localizar el renderer de j3/l0 y el origen de la imagen; determinar si mode1/2 son fases del mismo panel o flags de subsistemas distintos.


## 296. Outer -83 (0xAD): handshake de transición de región/mapa y efecto local

### 296.1. mode 0: preparar transición

El packed-switch de a0/a.n asigna outer -83 a :pswitch_20. Lee signed byte mode.

En mode 0 consume, en orden:
1. signed short → targetRegionX;
2. signed short → campo consumido pero no conservado en esta rama;
3. unsigned byte → targetRegionY;
4. int32 → targetEntityId;
5. modified UTF → texto consumido pero no guardado;
6. signed short → b0/l.d0;
7. signed short → b0/l.e0;
8. signed byte → b0/l.U = (value == 1).

Guarda targetRegionX/targetRegionY en b0/l.f0/g0.

### 296.2. Efecto según entidad y región actual

Compara targetEntityId con el ID del jugador local:
- si coincide, llama b0/y.N() para cerrar/resetear el panel y b0/l.i(true);
- i(true) activa flags de transición y crea un efecto m/e ID 20 cerca de las coordenadas del jugador local;
- si no coincide con el jugador local, compara targetRegionX/Y con b0/J.q/s;
- si la región coincide, llama b0/l.i(false), que activa los flags de transición sin crear ese efecto local;
- si no coincide y la escala local es mayor que 1, llama b0/l.C() para actualizar el estado visual/color.

Después conserva targetRegionX/Y en f0/g0.

### 296.3. mode 1: comprobar finalización

No lee campos adicionales. Compara b0/J.q/s con los valores guardados f0/g0:
- si coinciden, llama b0/l.P(), que limpia flags temporales de transición;
- si no coinciden, limpia T y, si U estaba activo, también lo desactiva.

Por tanto, mode1 es una señal de control que comprueba si la región actual alcanzó el par de valores guardado por mode0.

### 296.4. Clasificación y límites

Outer -83 es un handshake de transición regional con estado local persistente entre mensajes. El paquete lleva un par región X/Y, un ID de entidad y parámetros auxiliares; no contiene un nuevo mapa ni una posición de spawn. El efecto m/e ID20 solo se crea en la rama del jugador local.

No se asigna significado de teletransporte, portal, cambio de canal o cambio de zona hasta resolver el contexto que origina mode0 y el texto UTF descartado.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_20; b0/l.i(Z), P(), C(); b0/y.N(); m/e constructor; b0/J.q/s.

**Pendiente:** identificar el emisor de mode0/mode1, el significado del UTF descartado y los dos shorts d0/e0.

## 297. Outer -37 (0xDB): reemplazo de la lista v0 de equipo/apariencia del jugador local

### 297.1. mode 0 y preparación

El packed-switch de a0/a.n asigna outer -37 a :pswitch_10. Lee signed byte mode; solo mode 0 continúa.

Lee signed short y lo asigna a player.e2. Si player.z == 0, reinicia player.i2=0. Después llama player.x0() y y0() para recalcular/actualizar el estado de apariencia.

Lee unsigned byte count y reemplaza player.v0 por Z/l[count].

### 297.2. Registro por slot

Por cada slot:
1. signed short definitionId;
2. si definitionId == -1, deja el slot null y sigue;
3. resuelve Z/q mediante Z/r.a(definitionId);
4. lee int32 quantity → Z/l.g;
5. lee dos modified UTF que se consumen pero no se almacenan en este parser;
6. lee unsigned byte partCount;
7. si partCount > 0, crea Z/l.a y lee cada Z/o mediante a0/a.u;
8. asigna el índice de slot a Z/l.f.

Después usa la categoría Z/q.b:
- categoría 0 → copia Z/q.g a player.g2;
- categoría 2 → copia Z/q.g a player.f2.

### 297.3. Alcance

La lista v0 es distinta de t0 (inventario principal), u0 (otra colección de registros del jugador) y los objetos de escena G1. Su carga invoca las rutinas x0/y0 de actualización de apariencia y puede modificar g2/f2 a partir de las definiciones equipadas.

Se clasifica como lista de slots de equipo/apariencia por su conexión directa con el refresco visual, sin asignar nombres a cada categoría Z/q.b.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_10; b0/e.x0(), y0(); Z/r.a(short); a0/a.u(Y/a;); b0/e.v0.

**Pendiente:** traducir las categorías 0/2 y los dos UTF consumidos; localizar todos los renderers de v0.

## 298. Outer -36 (0xDC): sincronización completa e incremental del inventario t0

### 298.1. mode 0: reemplazo completo

El packed-switch de a0/a.n asigna outer -36 a :pswitch_f. Lee signed byte mode y reinicia los flags globales b0/l.A4/B4=false.

Si mode == 0:
1. lee unsigned byte count;
2. reemplaza player.t0 por Z/l[count];
3. reinicia b0/l.t1=0;
4. por cada slot:
   - signed short definitionId;
   - si == -1, slot null;
   - resuelve Z/q;
   - int32 quantity → Z/l.g;
   - dos modified UTF consumidos pero no guardados;
   - asigna índice de slot a Z/l.f;
   - unsigned byte attributeCount;
   - si >0, crea Z/l.a y lee Z/o con a0/a.u;
   - calcula Z/l.r mediante b0/y.F(Z/l).

El parser deriva flags agregados:
- si la categoría Z/q.b coincide con la categoría local especial, suma quantity a b0/l.t1;
- si la definición Z/q.a == 17, establece A4 según quantity > 0;
- si la definición Z/q.a == 193 y A4 aún es false, establece B4 según quantity > 0.

Los IDs 17/193 son identificadores de definición observados; no se les asigna nombre de objeto.

### 298.2. mode 2: cambio de cantidad en un slot

Lee:
1. signed byte slotIndex;
2. int32 newQuantity.

Actualiza Z/l.g del slot t0[slotIndex]. Si la cantidad disminuye y el objeto pertenece a la categoría que alimenta t1, resta la diferencia al agregado.

Si newQuantity == 0, pone el slot a null. Después actualiza A4 o B4 si la definición del objeto es 17 o 193, respectivamente, según newQuantity > 0.

### 298.3. Otros modos y límites

No se identifica una rama de lectura para mode 1 en este handler. El modo 0 usa unsigned byte para count y el modo 2 usa signed byte para slotIndex. El sentinel definitionId=-1 solo aplica al reemplazo completo; mode2 asume que el slot existe.

### 298.4. Relación con otros paquetes

- Outer -36 es la carga completa de t0 y la actualización incremental de cantidad.
- Outer -90 consulta t0 para reconstruir flags A4/B4 después de un cambio de estado de entidad.
- Outer -81 mode1 selecciona slots de t0 para una vista.
- Outer -37 actualiza v0, la colección de equipo/apariencia, no t0.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_f; b0/e.t0; Z/l/Z/q; a0/a.u; b0/y.F; b0/l.t1/A4/B4.

**Pendiente:** resolver la categoría que alimenta t1, identificar los nombres de las definiciones 17/193 y determinar si hay una operación incremental de inserción/eliminación distinta de mode2.

## 299. Outer -35 (0xDD): snapshot de cinco valores numéricos del jugador y sus representaciones de UI

### 299.1. Orden exacto

El packed-switch de a0/a.n asigna outer -35 a :pswitch_e. Lee y asigna:
1. int64 → player.h0;
2. int32 → player.i0;
3. int64 → player.L;
4. int64 → player.K;
5. int32 → player.j0.

No hay contador de registros ni subcomando dentro de este bloque.

### 299.2. Valores derivados

Después calcula y almacena:
- player.a = b0/C.g(player.h0);
- player.b = LM/a.G((long)player.i0);
- player.c = LM/a.G((long)player.j0).

Los dos formatter generan representaciones textuales; el parser no convierte estos valores en etiquetas semánticas.

### 299.3. Conexión con actualizaciones escalares

- Outer -34 actualiza player.L y muestra una notificación de diferencia positiva con etiqueta Z/Y.N4.
- Outer -32 actualiza player.K y muestra una notificación de diferencia positiva con etiqueta Z/Y.O4.

Por tanto, el snapshot -35 contiene ambos contadores largos que tienen actualizaciones incrementales separadas. h0/i0/j0 son otros tres valores de perfil, con representaciones derivadas.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_e; b0/e.h0/i0/L/K/j0/a/b/c; b0/C.g(long); M/a.G(long).

**Pendiente:** recuperar las etiquetas localizadas para h0/i0/j0/L/K y confirmar si h0 representa duración, puntos u otro valor.

## 300. Outer -34 (0xDE): actualización incremental del contador largo L

### 300.1. Payload

El packed-switch de a0/a.n asigna outer -34 a :pswitch_d. Lee un único int64 newL:
- conserva oldL = player.L;
- asigna newL a player.L.

### 300.2. Notificación de incremento

Si newL > oldL y player.B0 != 6:
1. calcula delta = newL - oldL;
2. construye texto con delta y la etiqueta localizada Z/Y.N4;
3. muestra el texto mediante b0/l.J0 en una posición calculada desde las coordenadas del jugador local;
4. actualiza el estado temporal de notificación.

Si newL <= oldL, o B0 == 6, no muestra esa notificación positiva.

### 300.3. Relación con outer -32 y -35

- -35 entrega el snapshot completo que contiene L y K.
- -34 actualiza solo L y muestra delta + N4.
- -32 actualiza solo K y muestra delta + O4.

Los dos contadores se mantienen separados; no se infiere que sean monedas, experiencia, puntos o tiempo hasta traducir N4/O4 y rastrear los renderers de L/K.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_d; b0/e.L/B0; b0/l.J0(...); Z/Y.N4.

**Pendiente:** resolver la etiqueta N4 y las unidades del delta; rastrear si L también se usa en condiciones de combate/progresión.


## 301. Outer -31 (0xE1): reemplazo del cuerpo completo de una entidad ya registrada

### 301.1. Payload y búsqueda

El packed-switch de a0/a.n asigna outer -31 a :pswitch_b. Lee:
1. int32 entityId;
2. busca la entidad mediante b0/l.D(entityId).

Si no existe en el registro activo, la rama termina sin crear una entidad nueva ni procesar el resto del payload.

### 301.2. Actualización del cuerpo

Si la entidad existe:
1. lee int32 entityClass y lo asigna a entity.Y;
2. si entityClass == -100, activa entity.w3=true;
3. llama La0/a.p(entity,message), el mismo parser de cuerpo compartido documentado para el registro inicial outer -5;
4. intenta leer el triple final:
   - signed short → entity.d4;
   - signed byte → entity.h4 (ampliado a short);
   - signed short → entity.p4;
5. llama m/e.a(entity) para reconstruir/limpiar el estado de efectos asociado.

El parser compartido actualiza los campos de identidad/estado, apariencia, tiempos y coordenadas del cuerpo de entidad. Este paquete no incluye un ID de entidad nuevo: identifica un objeto que ya debe existir en D1.

### 301.3. Diferencia frente a outer -5

- Outer -5 crea/instancia la entidad y la agrega al registro activo si el parseo tiene éxito.
- Outer -31 busca primero una entidad existente; si no está, abandona la rama. Si está, reemplaza su class/type y vuelve a parsear el cuerpo completo sobre el objeto existente.

No es un paquete de movimiento incremental como outer -3, ni un simple cambio de efecto como outer -64.

**Evidencia:** REA workflow #440, APK original, a0/a.smali :pswitch_b; b0/l.D(int); a0/a.p(Lb0/e;LY/a;); m/e.a(Lb0/e;); entity fields d4/h4/p4.

**Pendiente:** identificar qué eventos generan un refresh completo en lugar de la secuencia de movimiento/estado incremental y si el servidor garantiza que el ID ya está registrado.


## 302. Outer -100 (0x9C): solicitudes de acción y navegación de la lista Z/l

### 302.1. Serializador general

a0/b.U(byte,int,byte,int,int) construye outer -100. El primer signed byte mode controla qué campos se escriben:

| mode | Cuerpo escrito después del byte |
|---:|---|
| 0 | signed short p2 + signed byte p3 + int32 p4 + int32 p5 |
| 1 | signed short p2 |
| 2 | signed short p2 |
| 3 | signed short p2 + signed byte p3 + int32 p4 |
| 4 | signed byte p3 + signed byte p4 |
| 5 | signed short p2 |
| otros | solo el byte mode |

Los parámetros que no aparecen en una fila se ignoran por completo en esa variante.

### 302.2. Acciones sobre el registro seleccionado

En b0/y.e(int,Object), los callbacks asociados al Z/l seleccionado T envían:

- callback 0x271E → mode 1 + short Z/l.d;
- callback 0x271F → mode 2 + short Z/l.d;
- callback 0x2720 → mode 3 + short Z/l.d + byte 0 + int32 Z/l.j;
- callback 0x2721 → mode 3 + short Z/l.d + byte 1 + int32 Z/l.k;
- callback 0x2722 → mode 5 + short Z/l.d.

Los callbacks 0x2AF8 y 0x2AF9 usan mode 0:
- ambos envían short Z/l.d + byte 1 + int32 Z/l.m;
- 0x2AF8 añade int32 1;
- 0x2AF9 añade int32 Z/l.h.

Los IDs de callback son identificadores de UI, no subcomandos de red. Las etiquetas visibles de estas opciones no se asignan todavía.

### 302.3. mode 4: navegación de la lista

b0/y.o1() y los métodos de navegación de la vista usan mode 4. El serializador escribe dos signed bytes (p3,p4), que proceden de los índices/posiciones locales de la lista. No escribe un ID de definición ni un ID de entidad en esta variante.

### 302.4. Dirección y relación con la respuesta

El mismo outer -100 se usa para:
- cliente → servidor: acciones sobre un Z/l o navegación de la lista;
- servidor → cliente: carga/lista de registros mediante el parser inbound -100 documentado anteriormente.

Los cuerpos son direccionales y no simétricos. El servidor no debe interpretar el primer short de todas las variantes como el mismo tipo de índice: en modes 0/1/2/3/5 corresponde al campo Z/l.d, mientras mode4 transporta dos índices de UI.

**Evidencia:** REA workflow #440, APK original, a0/b.U(BIBII)V; b0/y.e(ILjava/lang/Object;)V; b0/y.o1()V; callbacks 0x271E–0x2722 y 0x2AF8/0x2AF9.

**Pendiente:** traducir las etiquetas de los callbacks, identificar las acciones server-side para modes 0/1/2/3/5 y confirmar si mode4 es scroll, paginación o selección de fila en todas las pantallas.

## 303. Z/h y Z/f: ciclo de vida, capas de dibujo y actualización de efectos compuestos

**Evidencia primaria:** APK original decodificado del artefacto GitHub Actions workflow #440; `Z/h.smali`; `Z/f.smali`; `b0/l.smali` métodos `k(Z/h)`, `d(La0/b)`, `g()`; constructores `b0/l.l(...)` y `b0/l.m(...)`.

### 283.1. Cuatro registros estáticos por capa

`Z/f` contiene cuatro vectores estáticos independientes: `a`, `b`, `c` y `d`. `b0/l.k(Z/h)` registra cada objeto según su campo `r`:
- `r == 0` → `Z/f.d`;
- `r == 1` → `Z/f.b`;
- `r == 2` → `Z/f.c`;
- cualquier otro valor → `Z/f.a`.

El campo `r` decide el bucket/capa de composición; no es el tipo de animación. El campo `f` selecciona la familia de comportamiento interno y `g` funciona como variante adicional en varias ramas.

### 283.2. Integración en el render y update del mundo

El renderer de escena `b0/l.d(La0/b)` dibuja los buckets en pasadas separadas:
1. `Z/f.a.d(renderer)` en una pasada temprana;
2. `Z/f.c.d(renderer)` y `Z/f.b.d(renderer)` en una pasada posterior;
3. `Z/f.d.d(renderer)` en una pasada tardía.

El update `b0/l.g()` avanza los cuatro buckets mediante `Z/f.f()` (orden observado: d, b, c, a). Por tanto, estos objetos participan del ciclo normal de escena y se renderizan en capas distintas; no son una lista exclusiva de la interacción outer +20.

### 283.3. Estado y terminación

`Z/f.f()` recorre cada vector desde el último elemento hacia el primero. Para cada `Z/h`:
- incrementa `s` (contador de ticks);
- selecciona la rutina de update según `f` (por ejemplo `r/s/t/v/w/x/y` y ramas auxiliares);
- actualiza subestructuras `Z/F` cuando corresponde;
- puede marcar `G=true` por duración temporal, fin de frames, contador `s >= i` o excepción local;
- elimina el objeto del vector cuando `G` queda true.

En uno de los caminos temporizados, si `E > 0`, compara `Lf0/a.s - F` con `E` y marca finalizado al alcanzar el umbral. Otros modos calculan el final a partir de la longitud de los arrays de frames y del multiplicador `k`. La duración no es uniforme entre todos los valores de `f`.

`Z/f.e()` realiza limpieza completa del bucket: marca `G=true` en los objetos y elimina todas las entradas. Esto es distinto de la finalización natural objeto por objeto.

### 283.4. Estructura interna Z/h

Campos relevantes observados:
- `f/g`: modo y variante;
- `r`: bucket/capa;
- `s`: contador de ticks;
- `E/F`: parámetro de duración y timestamp de creación en rutas temporizadas;
- `G`: finalizado;
- `H`: flag interno adicional;
- `I`: entidad adjunta opcional;
- `J/K`: estructuras `Z/F` asociadas;
- `a`: vector de segmentos `Z/t`;
- `c/d`: arrays de bytes de estado/frame;
- `Y`: array de recursos `g0/a` usados por los renderers.

`Z/h.c()` prepara recursos y arrays de dibujo según `f/g`; `Z/h.a()` inicializa el estado de cada modo. `Z/h.d(renderer)` dibuja los elementos `Z/t` del vector `a`: sus cuatro coordenadas se dividen por 1000 antes de pasarse al renderer y, si el flag `Z/t.g` está activo, dibuja además una segunda línea desplazada.

El método `Z/h.b(III)` también puede regenerar el vector geométrico y su array auxiliar `U`, usando la tabla estática `Z/h.a0` y el generador `Lb0/C.d`. Es generación local de geometría, no lectura de un bloque de red.

### 283.5. Dos rutas de creación confirmadas

- `b0/l.l(...)`: crea un `Z/h` sin entidad adjunta obligatoria; inicializa arrays `c/d` de longitud 10, copia parámetros `f/g/e/l/m/r/p`, guarda `E` y timestamp `F`, copia `Z/F[]` si se proporciona, ejecuta `c()` y `a()`, y registra por `k()`. Esta es la ruta usada por outer +20/subtype 2 (sección 269).
- `b0/l.m(...,entity,Z/F,...)`: crea un `Z/h` con `I` apuntando a una copia/clon de entidad. Conserva su posición y orientación, y puede ajustar la coordenada x del clon antes de inicializar y registrar el objeto. Esta ruta es usada desde `b0/e.h` y otros caminos de animación.

**Conclusión:** `Z/h` es un contenedor de efectos/animaciones compuestas con varias estrategias de update/draw, y `Z/f` es su scheduler y compositor por capas. No se debe interpretar cada instancia como un menú, una entidad del mundo o un paquete independiente.

**Pendiente:** mapear todos los valores admitidos de `f` y `g` a sus recursos; documentar la estructura completa de `Z/F` y `Z/t`; rastrear la ruta de limpieza por transición de escena y por desconexión.


## 304. Outer -45 subtype 20 → b0/e.h → pares de efectos Z/h para estados 24–26

**Evidencia primaria:** APK original decodificado del artefacto GitHub Actions workflow #440; `a0/a.smali` handler outer -45 sección 250; `b0/e.smali` método `h(SZBBBS)`; `b0/l.smali` método `m(IIILb0/e;LZ/F;ISS)`; `Z/h.smali`; `Z/f.smali`.

### 284.1. Entrada desde el paquete

La sección 250 documenta que outer -45 subtype 20 lee entityId/baseValue y campos adicionales, resuelve la entidad y llama:

`entity.h(baseValue, booleanRaw != 0, rawA, rawD, rawB, rawC)`

Esta sección sigue esa llamada hasta el generador de efectos. En `b0/e.h`:
- activa `q4=true`;
- fija `s4 = currentTimeMillis + 10000`;
- guarda `baseValue` en `u4`;
- guarda el booleano en `r4`;
- guarda `rawA` en `t4`;
- guarda `rawB` en `x`;
- reinicia `y4/z4` a cero.

Si la entidad cumple el flag local `f0`, también actualiza el estado energético local: ajusta `K`, decrementa `U0) del singleton jugador, activa `b0/l.v0` y reinicia `b0/l.u0`; el valor `K` se limita para no quedar negativo.

### 284.2. Tres pares de modos Z/h

Cuando `baseValue` es uno de estos valores, crea dos objetos Z/h mediante `b0/l.m`:

| baseValue | Primer modo `f` | Segundo modo `f` | Buckets `r` |
|---:|---:|---:|---:|
| 24 (0x18) | 18 | 21 | 3 y 1 |
| 25 (0x19) | 19 | 22 | 3 y 1 |
| 26 (0x1A) | 20 | 23 | 3 y 1 |

Ambas instancias reciben el mismo clon de entidad como referencia de origen y los parámetros derivados de `rawD` y `rawC`. El valor `rawD` se copia al parámetro `e` del Z/h; `rawC` se copia a `E`. La capa de cada instancia es diferente, lo que explica por qué se dibujan en pasadas separadas aunque provengan del mismo evento.

### 284.3. Ajuste de posición del clon y referencia a definición 0x4F1

`b0/l.m` clona la entidad recibida y recorre su array `v0`. Si encuentra una entrada cuyo `Z/q.a == 0x4F1`, ajusta la coordenada x del clon según su orientación y el modo:
- modos `f=18,19,20`: suma `-15 * entity.x`;
- modos `f=21,22,23`: suma `+15 * entity.x`.

Después guarda en el objeto Z/h:
- `I`: entidad clonada;
- `l/m`: coordenadas p/q resultantes;
- `p`: orientación x;
- `K`: estructura Z/F si se entregó;
- `r/E`: bucket y duración/parámetro.

El chequeo de definición 0x4F1 demuestra que la composición visual puede variar por un elemento presente en la colección local del actor. No se asigna significado funcional a esa definición más allá de que controla este desplazamiento.

### 284.4. Arrays de estado para ramas t4

Después de crear los pares, `b0/e.h` prepara arrays byte `v4/w4/x4` cuando `t4` vale 1, 2 o 4. La forma y los valores cambian según `r4` sea true o false. Esos arrays son consumidos por las rutinas posteriores de render/update de la entidad; no forman parte del payload entrante ni se envían como respuesta en este método.

### 284.5. Límites

- El paquete -45/20 no transporta directamente los sprites ni las coordenadas finales del efecto; activa una transición local que genera dos instancias Z/h.
- Los modos 18–23 de Z/h no son subcomandos del protocolo: son tipos internos del motor de efectos.
- La referencia 0x4F1 solo se ha demostrado como condición para ajustar la posición del clon.
- El timeout de 10.000 ms pertenece a `b0/e.h`; no debe confundirse con `Z/h.E`, que es otro parámetro de duración por instancia.

**Conclusión:** outer -45 subtype20 no solo actualiza flags de entidad: para baseValue 24–26 también dispara una pareja de efectos compuestos, colocados en capas distintas y ligados a una copia de la entidad. La cadena de evidencia conecta el parser de estado de entidad (sección 250) con el scheduler/render de Z/h (sección 283).

**Pendiente:** identificar qué eventos del juego producen baseValue 24/25/26; mapear las rutinas que consumen `v4/w4/x4`; comprobar si los clones Z/h se eliminan por timeout, por `G` o por transición de escena en cada modo.


## 305. b0/e.O0 → b0/e.j: ejecución por ticks de las secuencias v4/w4/x4

**Evidencia primaria:** APK original decodificado del artefacto GitHub Actions workflow #440; `b0/e.smali` métodos `O0()` y `j()`; campos `q4/s4/u4/r4/t4/x/y4/z4/v4/w4/x4`; método generador `h(SZBBBS)` de la sección 284.

### 285.1. Gate de ejecución en O0

El ciclo de actualización de entidad llama `b0/e.O0()`. Cuando `q4 == true`:
1. compara el reloj global `Lf0/a.s` con el deadline `s4`;
2. si el deadline venció, o si el estado de entidad `w` es 3 o 5, pone `s4=0` y `q4=false`;
3. llama `b0/e.j()` para avanzar un paso de la secuencia;
4. si `S0` está activo, también llama `d1()`;
5. retorna de esa ruta de update, evitando continuar el resto de la actualización normal de la entidad en esa iteración.

El deadline de 10 segundos inicializado por `b0/e.h` (sección 284) es una condición de ejecución de esta máquina de estados. No es el mismo valor que el parámetro `Z/h.E` de cada efecto.

### 285.2. Fase z4=0: secuencia primaria v4

- Lee `v4:[B`.
- Si el array tiene longitud 1, reutiliza siempre su único byte.
- Si tiene varios elementos, usa `v4[y4]`; cuando `y4` supera el último índice, conserva el último byte del array.
- El byte elegido se asigna a `g0`, que participa en el estado de animación de la entidad.
- Si `r4 == true` y `y4 < 20`, asigna `s=-3` y resta 3 a `q` en cada paso.

### 285.3. Fase z4=1: secuencia cíclica w4 y movimiento condicionado

- Selecciona `w4[y4 % w4.length]` y lo asigna a `g0`.
- Compara `currentTimeMillis - B4`; si es positivo, llama `i(2,0,null,0,0,0,null,0)` para activar la rama secundaria de entidad.
- Cada cinco ticks (`y4 % 5 == 0`) asigna 5 a `b0/l.m3`.
- Si `t4 == 1` y `y4 < 10`, calcula un punto de prueba horizontal `p - 12*x`, conserva `q` y llama `b0/J.p(x,y,mask)`. El mask elegido es 8 cuando `x==1`, en otro caso 4. Si la comprobación no bloquea el paso, ajusta `p) en `-x`.

Por tanto, esta fase no es solo un cambio de sprite: puede modificar la posición horizontal de la entidad, pero únicamente después de una comprobación contra el mapa.

### 285.4. Fase z4=2: secuencia terminal x4

- Lee `x4:[B` y usa el mismo patrón que v4: array de longitud 1 constante o índice `y4` limitado al último elemento.
- Asigna el byte seleccionado a `g0`.
- Si `r4 == true`, reinicia `s=0`, `r=0` y `w=4`.
- Desactiva `q4` al completar esta fase.

Al final de cada llamada, incrementa `y4` en uno. El método no lee red; consume exclusivamente los arrays creados previamente por `b0/e.h`.

### 285.5. Relación con el paquete -45/20

La cadena completa confirmada queda así:
1. outer -45 subtype20 entrega baseValue y parámetros;
2. `b0/e.h` guarda estado de entidad y, para baseValue 24/25/26, crea pares de efectos Z/h (sección 284);
3. si `t4` es 1, 2 o 4, `b0/e.h` construye arrays `v4/w4/x4` según el booleano `r4`;
4. el update normal entra en `O0()` mientras `q4` esté activo y llama `j()` para consumir esos arrays;
5. las fases pueden cambiar `g0`, mover q/p bajo condiciones, llamar `i()` y terminar por fase o deadline.

Los arrays son un pequeño guion local de estados/animación generado por el cliente a partir de campos del paquete; no son arrays recibidos directamente del servidor.

**Pendiente:** mapear los bytes concretos de cada `v4/w4/x4` branch a sprites/poses; determinar qué representa `B4` y qué hace exactamente la llamada `i(2,...)`; revisar cómo se sincronizan los cambios locales p/q con el servidor y si hay un paquete de corrección posterior.

**Evidencia:** REA workflow #440, APK original, `b0/e.O0()`, `b0/e.j()`, `b0/e.h(SZBBBS)`, `b0/J.p(III)`.


## 306. Outer +24 (0x18): subcomandos de banner de entidad, imagen de mapa, anuncios y estado de panel temporizado

**Evidencia primaria:** APK original decodificado del artefacto GitHub Actions workflow #440; `a0/a.smali` método `n(LY/a;)V`, rama `:sswitch_9`; `La0/a.y(LY/a;)`; `m/l.smali`; `b0/e.smali`; `b0/J.smali`; `f0/a.smali`; `b0/l.smali`.

### 272.1. Enrutamiento y estructura general

El sparse-switch asigna outer +24 (0x18) a `:sswitch_9`, que delega en `La0/a.y(message)`. El primer campo del payload es un signed byte `subcommand`. Las ramas implementadas de forma directa son 0, 2, 3, 4 y 5; los demás valores pasan a `La0/a.r(subcommand,message)`, cuyo fallback de esta ruta solo reconoce el valor 0x7F documentado en el flujo de lista de servidores.

No hay un único formato común después del subcommand: cada rama tiene su propio payload y muta subsistemas diferentes.

### 272.2. Subcommand 0: actualización de un short del jugador y refresco de overlay

Lee un signed short y lo asigna a `b0/e.a0().p4` (campo del singleton local). Después llama `h0/c.e()` y `h0/c.g()` para actualizar el subsistema de overlay correspondiente. No consume más campos en esta rama.

### 272.3. Subcommand 2: banner/efecto temporal adjunto a una entidad

Lee:
1. int32 → `entityId`;
2. signed byte → `lifetimeSeconds`;
3. signed short → `bannerId`.

Construye la clave visual `banner_{bannerId}` y consulta/carga `h0/e` mediante `m/l.b(key,m/l.a)`. La caché `m/l.a` está indexada por nombre; al no existir una entrada en memoria, `m/l.b` intenta recuperar bytes locales con la clave `{scale}ImgByName_Erree{key}`, lee el primer byte como parámetro del recurso y decodifica el resto como `Ld0/a`. Si no hay bytes utilizables, conserva un objeto vacío/placeholder; este método no crea una solicitud de red.

Después guarda en `Lf0/a.q0` una entrada:
- clave: `String(entityId)`;
- valor: `bannerId + "," + lifetimeSeconds`.

El renderer de entidad `b0/e` consulta esa tabla cuando `C3` está activo. Si encuentra la entrada y todavía no existe `Q1`, parsea ambos shorts, crea `Lm/e` con el recurso `bannerId` en la posición del actor (x = `p`, y = `c3 + 73`), y fija vencimiento `now + lifetimeSeconds * 1000`. En cada render actualiza la posición del efecto; al expirar, limpia `Q1` y elimina la clave de `Lf0/a.q0`.

Esto confirma un banner/efecto gráfico temporal ligado a un entityId, no una modificación del sprite base de la entidad. El byte se usa como duración en segundos en el cálculo de expiración.

### 272.4. Subcommand 3: selección de una miniatura para el renderer del mapa

Lee un signed short `imageId`, llama `h0/h.a(imageId)` y guarda el mismo valor en `m/a.O`.

El renderer de mapa `b0/J` consulta `m/a.O`; si es distinto de cero y `m/a.P` aún es null, toma `h0/h.c[imageId].a` y lo guarda en `m/a.P` para el dibujo del mapa. Por tanto esta rama conecta outer +24 con el subsistema de miniaturas de las secciones 256–257: si la imagen no está en caché, `h0/h.a` puede iniciar la solicitud outer -67. El paquete +24 no contiene bytes de imagen, solo selecciona el ID.

### 272.5. Subcommand 4: cola de anuncios de texto

Lee un modified UTF y lo agrega a `Lf0/a.r0`. El loop de `f0/a` toma el primer texto cuando no hay uno activo, lo copia a `Lf0/a.c1`, inicializa `d1` desde el contador global `T - 60` y reinicia `y0`. El renderer `g0/e` consume `c1` y `d1` para dibujar el texto superpuesto; la cola se procesa de a una entrada. No es el feed E2 de chat ni el diálogo modal outer -70.

### 272.6. Subcommand 5: estado temporizado, lista de registros y respuesta de cierre

Después del subcommand 5, lee un signed byte `mode`:

- **mode 0:** lee un modified UTF que se consume sin guardarse y un signed byte `value`; asigna `b0/l.q4 = value`, `b0/l.p4 = value`, `b0/l.s4 = value * 2` y `b0/l.t4 = false`.
- **mode 1:** lee int32 `seconds` y signed byte `u4`; fija `b0/l.r4 = currentTimeMillis + seconds * 1000` y `b0/l.t4 = true`.
- **mode 2:** lee signed bytes `q4` y `p4`, limpia `b0/l.v4`, lee signed-byte `count` y por cada entrada consume signed byte, modified UTF, signed short e int32. Cada entrada se serializa localmente como cadena `byte|utf|short|int32` y se agrega a `v4`.
- **mode 3:** construye y envía outer +24 con payload de dos bytes `[5,3]`; después reinicia `u4=0`, `r4=0` y `t4=false`.
- **mode 4:** lee dos signed bytes y los asigna a `b0/l.y4` y `b0/l.z4`.
- otros modos: no se observa lectura adicional específica.

El renderer de `b0/l` consume `p4/q4/s4` para calcular proporciones y segmentos gráficos, `r4/t4/u4` para el estado temporizado, y `v4/y4/z4` para contenido/variantes de la vista. No se asigna un nombre funcional (ruleta, evento, carrera, tienda, etc.) porque las etiquetas y el origen de la pantalla no están todavía correlacionados.

### 272.7. Separación de los subprotocolos y pendientes

Aunque comparten outer +24, los subcommands no forman una sola estructura:
- subcommand 2: efecto visual temporal indexado por entityId y bannerId;
- subcommand 3: ID de miniatura usado por el renderer del mapa;
- subcommand 4: anuncio textual de una cola global;
- subcommand 5: estado temporizado y datos de un panel de progreso/lista;
- subcommand 0: short local más refresco de overlay.

**Pendiente:** localizar quién guarda/descarga los bytes `ImgByName_Erreebanner_*`; identificar la fuente y significado de los anuncios; rastrear la pantalla y callbacks del subcommand 5; resolver el significado de `p4/q4/s4` y de los cuatro campos serializados en `v4`; identificar el evento que asigna `m/a.O` y la política para limpiar `m/a.P`.

**Evidencia:** REA workflow #440, APK original, `a0/a.smali :sswitch_9`; `La0/a.y(LY/a;)`; `m/l.b`; `b0/e.c0`; `b0/J` renderer; `f0/a` update loop; `g0/e` overlay renderer; `b0/l` renderer.






## 307. Outer -30 subcommand 0x3E: actualización, precarga y reemplazo de habilidades Z/K

**Evidencia primaria:** APK original decodificado del artefacto GitHub Actions workflow #440; `a0/a.smali` método `k(LY/a;)` (outer -30), rama subcommand `0x3E`; `a0/a.x(LY/a;)`; `Z/K.smali`; `Z/O.smali`; `b0/e.F(LZ/N;)`; `b0/l.W2/V2`; cadenas `Z/Y.t4/u4`.

### 307.1. Enrutamiento

Outer -30 (0xE2) delega en `a0/a.k(message)`. Ese handler lee un signed byte de subcommand. El valor `0x3E` llega a `:pswitch_1` de su packed-switch y llama `a0/a.x(message)`.

### 307.2. Prefijo común

`a0/a.x` lee:
1. signed short `skillKey`;
2. signed byte `mode` (si la lectura falla, el valor de modo queda en -1 y no se ejecuta una rama conocida).

El método busca/actualiza objetos `Z/K` en la colección runtime `b0/e.m0` y usa dos identificadores diferentes:
- `Z/K.b`: short `skillKey`, usado por los modos 0 y 1;
- `Z/K.a.a`: byte de definición `Z/N.a`, usado para sincronizar/reemplazar la misma habilidad en varias colecciones.

No intercambiar ambos IDs: son campos de anchura y función distintas.

### 307.3. mode 0: actualizar el short m

Lee un signed short adicional `newM`. Recorre `b0/e.m0` y compara `Z/K.b == skillKey`. En la primera coincidencia asigna `Z/K.m = newM` y termina. Si no encuentra la habilidad, no inserta una nueva.

### 307.4. mode 1: precarga de veinte recursos nombrados

Lee un signed byte `assetLevel`. Busca en `b0/e.m0` el `Z/K` cuyo `b` coincide con `skillKey`. Si lo encuentra, obtiene `definitionId = Z/K.a.a` y ejecuta exactamente veinte llamadas a `m/l.b` con nombres:

`Skills_{definitionId}_{assetLevel}_{i}`, para `i = 0..19`.

Usa `m/l.a` como caché de imágenes por nombre. Esta rama no escribe un nivel en `Z/K.c` ni envía una petición de red por cada frame: precarga/resuelve recursos locales nombrados.

### 307.5. mode 2: reemplazo de habilidad y notificación de mejora

Obtiene un nuevo `Z/K` mediante `Z/O.a(skillKey)`, que consulta la tabla estática de plantillas por short. Si la plantilla existe:
- reemplaza en `b0/e.m0` la entrada cuya `Z/N.a` coincide con la nueva;
- reemplaza también la coincidencia en `b0/e.n0`;
- recorre y reemplaza las coincidencias en `b0/l.W2` y `b0/l.V2`;
- si `b0/e.p0` corresponde a esa misma definición, reemplaza también el skill activo `p0`.

Después agrega un mensaje al feed general `b0/l.E2` con el formato localizado:

`Z/Y.t4 + skillName + Z/Y.u4 + skillLevel`

En el catálogo indonesio del APK, `t4` es “Kamu baru saja mengupgrade” y `u4` es “ke”, es decir, “Acabas de mejorar [habilidad] a [nivel]”. Esto confirma que mode 2 representa una actualización/mejora de habilidad desde la perspectiva del cliente.

### 307.6. Límites

- El paquete es server → client; no se identificó un serializador saliente para esta rama.
- mode 0 solo cambia `m`; mode 1 precarga recursos; mode 2 reemplaza objetos runtime y notifica.
- No afirmar que mode 1 sea la operación de mejora: el texto de mejora se genera en mode 2.
- La plantilla `Z/K` debe existir en `Z/O`; si no se encuentra, la rama no puede realizar el reemplazo descrito.

**Pendiente:** traducir el significado funcional de `Z/K.m`; identificar qué UI o evento genera mode 0/1/2; rastrear si la notificación E2 también se acompaña de una actualización separada de puntos/recursos.


## 308. Outer -28 subcommand 7: catálogo versionado de habilidades Z/N y caché NRskill

**Evidencia primaria:** APK original decodificado del artefacto GitHub Actions workflow #440; `a0/a.smali` método `j(LY/a;)` (outer -28), rama `:pswitch_5`; parser `a0/a.c(DataInputStream)`; modelos `Z/N`, `Z/K`, `LG/y`; caché `Z/O.a`; persistencia `LM/a.Y/C`.

### 308.1. Enrutamiento y persistencia de la carga

Outer -28 (0xE4) entra en `a0/a.j(message)`, que lee un signed byte subcommand. El valor 7 corresponde a `:pswitch_5`.

La rama:
1. marca el stream para poder volver al inicio;
2. llama `a0/a.c(stream)` para parsear el catálogo;
3. resetea el stream;
4. copia todos los bytes restantes a un array y los guarda en almacenamiento privado con clave `NRskill`;
5. guarda el byte `b0/l.b2` como archivo/clave `NRskillVersion`;
6. pone `h0/d.G=false` y llama `b0/l.y0()` para continuar la inicialización/recarga local.

En una carga posterior, si `b0/l.V0` indica que el catálogo no está cargado, el cliente lee `NRskill` con `LM/a.C` y vuelve a ejecutar `a0/a.c`.

### 308.2. Cabecera y grupos

`a0/a.c` lee:
1. signed byte → `b0/l.b2` (versión del catálogo de habilidades);
2. signed byte → cantidad de entradas `LE/h`; por cada una lee un modified UTF que no se conserva en los campos inspeccionados;
3. signed byte → cantidad de categorías `b0/l.J1:LG/y[]`.

Por cada categoría:
- crea `LG/y` con índice local `b`;
- lee un modified UTF de nombre/título que no se conserva en el objeto en esta rutina;
- lee signed byte `skillCount`;
- crea `LG/y.c = Z/N[skillCount]`.

Los nombres de categoría se consumen, pero no se asignan a un campo visible de `LG/y` en este parser. No inventar las etiquetas a partir del orden.

### 308.3. Definición Z/N

Por cada habilidad se lee:
1. signed byte → `Z/N.a` (definitionId);
2. modified UTF → `Z/N.b` (nombre);
3. signed byte → `Z/N.c` (límite/número de niveles usado por la UI);
4. signed byte → `Z/N.d` (tipo, usado en formato condicional);
5. signed byte → `Z/N.e`;
6. signed short → `Z/N.f`;
7. modified UTF → `Z/N.i` (plantilla de texto/valores);
8. modified UTF → se divide por `h0/j.f(height,text)` en `Z/N.g:[String]`; height vale 100 o 130 según las dimensiones de pantalla.

Después lee signed byte `levelCount` y crea `Z/N.h:Z/K[levelCount]`.

### 308.4. Registro Z/K por nivel y tabla Z/O

Cada nivel crea un `Z/K` y lee:
- signed short → `Z/K.b` (skillKey);
- back-reference → `Z/K.a = Z/N` padre;
- signed byte → `Z/K.c` (nivel);
- int64 → `Z/K.d`;
- signed short → `Z/K.i`;
- int32 → `Z/K.e` (duración usada por el formatter de cooldown);
- signed short → `Z/K.g`;
- signed short → `Z/K.h`;
- signed byte consumido sin asignación;
- signed short → `Z/K.k`;
- signed short consumido sin asignación;
- modified UTF → `Z/K.l`.

El parser inserta cada `Z/K` en `Z/O.a`, Hashtable indexada por `Short(Z/K.b)`. Esta es la tabla consultada por `Z/O.a(skillKey)` en outer -30 subcommand 0x3E mode 2 (sección 307).

### 308.5. Versionado y distinción de cachés

La versión de catálogo se conserva en `b0/l.b2` y en `NRskillVersion`. El bloque de versión de outer -28 subcommand 4 compara el byte de versión de skill recibido con `b0/l.b2`; si difiere, invalida el estado local `b0/l.V0` y llama al request `La0/b.J0()` para solicitar el recurso correspondiente.

No confundir:
- `NRskill`: catálogo de habilidades Z/N/Z/K entregado por outer -28/subcommand7;
- `NRskillVersion`: byte de versión de ese catálogo;
- `NR_skill` (con guion bajo): otro recurso local cargado por `b0/l.z0()`, que construye modelos `Z/M`/otras definiciones de habilidad y no es este mismo archivo.

**Conclusión:** el cliente recibe un catálogo versionado de categorías, habilidades y niveles; crea un índice global por skillKey; lo persiste como NRskill y lo reutiliza. Outer -30/0x3E consume esa tabla para actualizar objetos runtime y mostrar mejoras.

**Pendiente:** identificar el significado de los nombres de categoría descartados; mapear los campos opacos de Z/K (d/g/h/i/k/l); rastrear el origen del byte de versión del subcommand 4 y el contenido exacto del request J0; aclarar la relación entre NRskill y NR_skill.


## 309. Z/K: duración de enfriamiento, timestamp runtime y presentación de la ficha de habilidad

**Evidencia primaria:** APK original decodificado del artefacto GitHub Actions workflow #440; `Z/K.smali`; `Z/N.smali`; `b0/e.smali` métodos `F(Z/N;)` y lógica de activación de habilidad; `b0/y.smali` constructor de ficha; outer -94 sección 276; outer -30/0x3E sección 307.

### 309.1. Campos runtime que se pueden nombrar por sus consumidores

La pareja temporal de `Z/K` queda confirmada por tres consumidores independientes:
- `e:I`: duración total en milisegundos. `Z/K.a()` divide entre 1000 y formatea segundos, conservando una cifra decimal cuando hace falta.
- `f:J`: timestamp local de inicio/última activación. Se compara contra `System.currentTimeMillis()`.
- `j:Z`: flag de estado usado por la lógica de activación; el gate de cooldown lo pone en false cuando el tiempo transcurrido es menor que `e`.

Otros campos visibles en la ficha:
- `a:Z/N`: definición padre;
- `b:S`: skillKey usado por outer -94 y por los modos 0/1/2 de outer -30/0x3E;
- `c:I`: nivel runtime;
- `d:J`: valor largo mostrado como requisito mediante `b0/C.f(long)`;
- `i:I`: valor mostrado junto a la etiqueta localizada `Z/Y.U4` (en el catálogo indonesio, “Pemakaian KI:”);
- `k:S`: valor que sustituye el marcador `#` dentro de `Z/N.i`;
- `l:String`: texto adicional de la variante sin definición padre;
- `m:S`: short que actualiza outer -30/0x3E mode0.

No se asignan significados adicionales a `g/h` sin rastrear sus consumidores.

### 309.2. Gate local de cooldown

La lógica de activación consulta el objeto `p0:Z/K` activo del jugador:
1. calcula `elapsed = currentTimeMillis - p0.f`;
2. convierte `p0.e` a long;
3. si `elapsed < p0.e`, pone `p0.j=false` y retorna sin ejecutar la parte posterior de la activación;
4. cuando el tiempo ya alcanzó `e`, actualiza `p0.f=currentTimeMillis` y continúa con el procesamiento de coste/efecto de la habilidad.

Esto demuestra que `e` no es solo un texto de interfaz: participa directamente en la condición local que bloquea la activación hasta que transcurre el tiempo configurado.

### 309.3. Sincronización de remainingTime por outer -94

La sección 276 documenta que outer -94 trae `skillKey` (signed short) y `remainingTime` (int32). Busca `Z/K` en `b0/e.m0` por `b`; si `remainingTime < e`, reconstruye:

`f = currentTimeMillis - (e - remainingTime)`

Con ello, el gate local calcula:

`currentTimeMillis - f = e - remainingTime`

Por tanto el cliente representa el remainingTime recibido sin almacenar un contador decreciente: desplaza el timestamp de inicio para que la diferencia local produzca el tiempo restante deseado. El payload no modifica la duración total `e`.

### 309.4. Presentación en la ficha de habilidad

El panel de detalle de `b0/y` combina definición `Z/N` y runtime `Z/K`:
- muestra nombre `Z/N.b` y líneas descriptivas `Z/N.g[]`;
- muestra nivel `Z/K.c` frente al máximo `Z/N.c`, bajo la etiqueta `Z/Y.T4`;
- inserta `Z/K.k` en la plantilla `Z/N.i` reemplazando `#`;
- muestra `Z/K.i` junto a `Z/Y.U4` (uso/coste de KI);
- muestra `Z/K.a()` seguido de “s” junto a `Z/Y.V4`;
- si el nivel runtime alcanza `Z/N.c`, muestra `Z/Y.W4` (“Level maksimum tercapai” en el catálogo indonesio);
- si no alcanzó el máximo, usa `Z/Y.X4` y `Z/K.d` formateado con `b0/C.f` para mostrar el requisito siguiente;
- si no existe un runtime `Z/K`, muestra `Z/Y.Z4` (“Belum dipelajari”) y prepara la opción `Z/Y.b5` (“Belajar”).

La ficha se construye con un texto estructurado con marcadores `|0|`, `|1|`, `|2|`, `|4|`, `|5|`; el renderer los convierte en estilos/filas. Es formato local de UI, no delimitadores del protocolo.

### 309.5. Correlación de las tres familias

La cadena de habilidades ya documentada queda conectada:
1. outer -28/subcommand7 entrega definiciones `Z/N` y plantillas de nivel `Z/K`, guardadas en `NRskill` y en `Z/O` (sección 308);
2. outer -30/subcommand0x3E reemplaza/actualiza runtime `Z/K` y puede notificar una mejora (sección 307);
3. outer -94 ajusta el timestamp `f` a partir del tiempo restante recibido (sección 276);
4. el gate de activación usa `e/f` para impedir el uso prematuro, mientras la ficha muestra `e` en segundos.

Esto separa catálogo estático, estado runtime de cada habilidad y sincronización temporal.

**Pendiente:** mapear el significado exacto de `Z/K.d/g/h/i/k/m` por tipo de habilidad; identificar los serializadores de uso/activación y las respuestas que actualizan `f/j`; comprobar si todos los modos de `Z/N.d` usan `e` como cooldown o si hay excepciones.
