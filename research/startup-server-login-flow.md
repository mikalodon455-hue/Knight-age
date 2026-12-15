# Startup, server selection and login flow — original Chú Bé Rồng 2.5.0

## Evidence identity

- Original APK SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`
- Package: `com.bluedragonss.boysss`, version `2.5.0`, versionCode `292`
- Evidence: untouched `decoded-original/smali/` tree.
- This document traces client-side behavior. It does not claim that a server accepts a request merely because the client sends it.

## 1. Boot sequence and initial server selection

### 1.1 Startup logo and delayed initialization

`b0/G` is the game-logo/startup screen (static initializer loads `/gamelogo.png`). Its `g()` update method increments a frame counter and performs the following at frame 30:

1. Loads local `serverchat` and `isPlaySound` preferences.
2. Initializes audio/resource helpers.
3. Reads private cache `NRlink3`.
4. If `NRlink3` is absent, parses the built-in server-list string `b0/E.v` using `b0/E.m(String)`.
5. If present, parses the cached binary server-list representation (format below).
6. Calls `b0/G.i()`, which restores the selected server index from `svselect` (or chooses the default index) and calls `b0/E.i()`.

At frame 150 or later, `b0/G.g()` checks `g0/b.t.i()`:
- If the primary connection is ready, it sets `b0/E.J = true` and activates `b0/E.f()`.
- Otherwise it calls `LM/a.I(true)`, ensures the server-list screen object exists, and activates `b0/E.f()`.

This is a frame-count gate, not a measured wall-clock timeout. The actual elapsed time depends on frame scheduling.

Sources: `b0/G.smali:19–42, 237–796`.

### 1.2 Region/type selector

`b0/F` is a separate region/server-type selection screen. Its constructor defines:
- Regions: `VIỆT NAM`, `GLOBAL`.
- Server classes: `Máy chủ tiêu chuẩn` and `Máy chủ Super`.
- The Super description says gold trading is unavailable and lists x3 strength, potential, gold and other items.
- It persists the selection in private file `area_select`.

Therefore `b0/F` is not a character picker. The server-list UI is `b0/E`; the login form is `h0/d`.

Sources: `b0/F.smali:116+`, including its constructor string constants and event handler.

## 2. Server-list data model and persistence

### 2.1 Parsed server entry

`b0/E.m(String)` trims a comma-separated string. The last two tokens are global bytes:
- penultimate token: parsed as a byte and passed to `LZ/Y.a(byte)`;
- final token: stored as `b0/E.m`.

Every earlier token is a server entry split by `:`:

| Position | Parse | Stored field | Meaning confirmed by consumer |
|---:|---|---|---|
| 0 | string | `b0/E.k[i]` | Display name; copied to `h0/d.I`. |
| 1 | string | `b0/E.l[i]` | Host; copied to `H/g.b`. |
| 2 | signed short | `b0/E.n[i]` | Port; copied to `H/g.c`. |
| 3 | byte | `b0/E.p[i]` | Passed to `LZ/Y.a(byte)` as server/client configuration. |
| 4 | optional byte, default 0 | `b0/E.t[i]` | Preserved in cached list; exact runtime consumer still needs tracing. |
| 5 | optional byte, default 0 | `b0/E.u[i]` | Preserved in cached list; exact runtime consumer still needs tracing. |

The parsed list is serialized to `NRlink3` as:
1. `LZ/Y.r5` byte;
2. server count byte;
3. for each server: UTF name, UTF host, short port, byte field 3, byte field 4, byte field 5;
4. trailing `b0/E.m` byte.

On cache load, `b0/G.g()` reads the same sequence and restores the arrays. The optional fourth/fifth per-server extension bytes are guarded by exception handling and default to zero when absent, preserving compatibility with shorter historical entries.

Sources: `b0/E.smali:777–1375`, `b0/G.smali:518–779`.

### 2.2 Selection commit

`b0/E.k(index, persist)` stores `b0/E.B = index`; when `persist` is true it writes `svselect`.

`b0/G.i()` reads `svselect`. If it is `-1`, it chooses the default index held in `b0/E.m` and persists it. It then calls `b0/E.i()`.

`b0/E.i()` commits the selected server:
- `H/g.b = b0/E.l[B]` (host);
- `H/g.c = b0/E.n[B]` (port);
- `LZ/Y.a(b0/E.p[B])` applies the server configuration byte;
- `h0/d.I = b0/E.k[B]` stores the selected display name;
- calls `f0/a.f()` to start the primary connection.

The default `H/g.b/c` values are therefore only fallback defaults; normal selection overwrites them from the selected server entry.

Sources: `b0/E.smali:276–346, 415–560, 748–776`; `b0/G.smali:42–72`.

### 2.3 Server-list response from server

Incoming outer packet `-29` is dispatched to `a0/a.i(LY/a;)`. That handler reads a subcommand byte. For subcommand `2`, it:
1. reads one UTF string;
2. stores it as `b0/E.v`;
3. reparses it via `b0/E.m(String)`;
4. attempts to read one trailing byte (the read is guarded);
5. sets the parser update flag.

Thus the server can replace the server-list string after startup. Note that outer `-29` subcommand `2` also appears in client-to-server traffic as client metadata; direction and payload shape matter. Do not treat the same opcode/subcommand as one bidirectional schema.

Sources: `a0/a.smali:8539–8604`, `a0/a.smali:19239+`, `b0/E.smali:777–1375`.

## 3. Two TCP channels and connection negotiation

### 3.1 Channel objects

The client creates two `g0/b` instances:
- `g0/b.t`: primary channel; constructor default `r = true`.
- `g0/b.u`: secondary channel; MainActivity explicitly sets `u.r = false`.

Both receive the same singleton parser object from `a0/a.d()`; this is not two independent parser instances. The primary channel is used by the shared packet builder `a0/b.D()` by default.

Sources: `g0/b.smali:55–134`; `MainActivity.smali:1018–1036`; `a0/a.smali:2177–2208`; `a0/b.smali:130–168`.

### 3.2 Primary connect

`f0/a.f()` checks `g0/b.t.i()`. If the primary channel is not connected, it calls `g0/b.t.f(H/g.c, H/g.b)`.

`g0/b.f(port, host)`:
- refuses duplicate connection starts while its state flags say connecting/connected;
- applies a 50 ms retry gate;
- closes/reset previous channel state;
- creates a new thread with `androidx/activity/a` Runnable and starts it.

The Runnable opens the Java TCP socket, installs input/output streams and calls the shared parser manager's `a0/a.l(channel.r)`.

Sources: `f0/a.smali:~790–820`; `g0/b.smali:841–970`; `androidx/activity/a.smali:374+`.

### 3.3 Client metadata on connection

`a0/a.l(boolean)` runs after socket setup.

For the primary channel (`r=true`), it sets `b0/E.I = 2`, then calls `a0/b.y0()` and `a0/b.e()`.

For the secondary channel (`r=false`), it builds/sends the same client-info message through `g0/b.u`, then sends the same optional `0x7e` message to the connected channel.

Client-info packet built by `a0/b.y0()`:
- outer type `-29`;
- subcommand byte `2`;
- client type byte `LM/a.m`;
- scale byte `a0/b.h`;
- boolean false;
- screen width int;
- screen height int;
- boolean false;
- boolean `f0/a.u`;
- UTF platform name + literal `|2.5.0`;
- code has an additional branch attempting to read class resource `res\\info`; its non-null behavior is not established here.

The companion packet built by `a0/b.e()`:
- outer type `0x7e` (126);
- UTF `LM/a.l`;
- only sent when `LM/a.l` is non-null.

Sources: `a0/a.smali:18630–18880`; `a0/b.smali:5463–5500, 10676+`.

### 3.4 Server-supplied secondary endpoint

The primary channel's key-negotiation response is handled in `G/i.a(LY/a;)`. After the key bytes, the handler reads:
- UTF host into `H/g.d`;
- int port into `H/g.e`.

If the receiving channel has `r=true` (primary) and `g0/b.u.i()` is false, it starts the secondary channel with `g0/b.u.f(H/g.e, H/g.d)`.

This proves the second channel's endpoint is supplied by the primary server's negotiation response; it is not simply a second copy of the selected server-list host/port. The secondary channel then performs its own socket setup and client metadata exchange. The exact server-side service/function served by this second channel is **not yet proven**; do not label it as a resource channel or chat channel without further call-chain evidence.

Sources: `G/i.smali:46–130`; `g0/b.smali:841–970`; `androidx/activity/a.smali:374+`.

## 4. Login UI and credential paths

### 4.1 Login form

`h0/d` is the login form. It owns two `h0/i` input objects:
- `h0/d.h`: account/username field;
- `h0/d.i`: password field.

`h0/d.j()` restores local `acc`, `pass` and server-specific `userAo{B}` values and prepares the login UI. `h0/d.k()` applies the remember-credentials choice, writing normalized account/password values or clearing them.

`b0/E.e(0x2774, ...)` creates `h0/d` if necessary, activates its `f()` UI, calls `f0/a.f()`, clears/updates login state and sets the selected server name. The server-selection screen also has event paths that create/activate the login form.

Sources: `h0/d.smali:78–165, 4543–4800, 5056+`; `b0/E.smali:2581–3795`.

### 4.2 Manual login request

When the login form callback receives event `4000` (`0x0fa0`), `h0/d.e(ILjava/lang/Object;)` validates the entered values and builds a packet using `a0/b.Z(1)`.

`a0/b.Z(byte)` constructs outer type `-29` and writes the supplied subcommand byte. The manual login payload is therefore:

| Order | Type | Value |
|---:|---|---|
| 1 | byte | subcommand `1` |
| 2 | UTF | account/username from `h0/d.h.g` |
| 3 | UTF | password from `h0/d.i.g` |
| 4 | UTF, optional | saved server-specific `userAo{B}` token, if nonempty |
| 5 | UTF, optional | literal `"a"`, paired with the optional token |

It is queued through `g0/b.j(packet)` on the default `a0/b.D()` helper, whose channel is `g0/b.t` (primary). The account/password are also saved to private files `acc` and `pass`.

This is a client request layout; acceptance and the server's response are separate protocol facts.

Sources: `h0/d.smali:1645–3174`; `a0/b.smali:130–168, 223–250`.

### 4.3 Token acquisition and automatic login

There is a separate token flow:

1. If no saved account and no server-specific `userAo{B}` token are present, `b0/E.j()` sends `a0/b.W()`.
2. `a0/b.W()` builds outer type `-101` and writes UTF empty string, then byte `1`.
3. Incoming packets are passed through `LM/a.V(LY/a;)` before normal opcode dispatch (`a0/a.n`).
4. For outer type `-101`, `LM/a.V` reads one UTF token, stores it as private file `userAo{B}`, calls `a0/b.y0()`, then calls `a0/b.V(token, "", 1)`.
5. `a0/b.V(token, "", 1)` sends outer type `-29`, subcommand `0`, followed by UTF token, UTF empty string, UTF literal `"2.5.0"`, and byte `1`.

Thus `-101` is used both for a client token request (UTF empty + byte 1) and a server token response (UTF token); the response triggers a second-stage automatic login packet `-29/0`.

If a token is already saved, `b0/E.j()` can skip the empty-token request and directly send `-29/0`. The client also has a manual-login path `-29/1`; these are distinct request modes.

Sources: `a0/b.smali:4455–4490, 4368–4410`; `M/a.smali:4435–6035`; `a0/a.smali:19239–19300`; `b0/E.smali:415–560`.



### 4.4 Server-triggered credential reauthentication

`LM/a.V(LY/a;)` also handles incoming outer type `-102` (the `:pswitch_a` branch). It reads one byte:
- byte `0`: returns without sending a login packet;
- byte `1`: clears `h0/d.y`, reads locally saved `acc` and `pass`, then calls `a0/b.V(acc, pass, 0)`.

That call sends outer `-29`, subcommand `0`, with UTF account, UTF password, UTF literal `"2.5.0"`, and byte `0`. Thus outer `-29/0` is not token-only: the client uses the same subcommand for at least two modes, distinguished by payload and final byte:
- token path: UTF token, UTF empty, UTF `"2.5.0"`, byte `1`;
- server-triggered credential reauthentication: UTF account, UTF password, UTF `"2.5.0"`, byte `0`.

The client behavior proves that outer `-102`/byte 1 requests a credential-based retry. It does not reveal why the server requests it (expired token, session reset, or another policy); that server-side reason remains unknown.

Source: `M/a.smali:6050–6101`; `a0/b.smali:4368–4410`.



### 4.5 Login status and character-creation screen

The main receive dispatcher `a0/a.n(LY/a;)` handles two important outer packet types before its larger opcode table:

- Outer type `1`: reads a boolean. If false, reads a UTF message and displays it through `f0/a.A(message)`. If true, clears the server-specific `userAo{B}` token, calls `f0/a.j()`, and calls `h0/d.j()` to restore the login form. This is an observed state transition; the exact server-side meaning of boolean true is not proven and should not be called a successful login.
- Outer type `2`: resets `b0/e.c5`, conditionally resets the world manager, calls `f0/a.j()`, sets `b0/j.o = true`, and activates `b0/j.j().f()`.

`b0/j` is the character-creation screen: its text field uses localized `Z/Y.p0` ("Character name"), and its validation messages are `Z/Y.m0` (empty), `n0` (too short) and `o0` (over 15 characters). The create button callback is event `0x1f40`; it accepts names of **5–15 characters inclusive**.

The create request is built as follows:

| Order | Type | Value |
|---:|---|---|
| 1 | outer byte | `-28` (`0xE4`) |
| 2 | byte | subcommand `2` |
| 3 | UTF | character name |
| 4 | byte | selection row `b0/j.q` (0–2) |
| 5 | byte | mapped selection code `b0/j.t[q][r]` |

The static mapping matrix is `[[64,30,31],[9,29,32],[6,27,28]]`. The UI maintains a second selection index `r` (0–2), but the request sends the mapped value, not `r` itself. The exact user-facing meanings of the row/column (race/body/class) are not assigned here without further evidence.

The request is queued through the default `a0/b.D()` helper on the primary channel. This establishes a character-creation request; the response that confirms creation and whether the client next receives outer `-28/10` directly still needs a full response trace/runtime capture.

Sources: `a0/a.smali:19239–19300, 38548–38648`; `b0/j.smali:70–160, 3600–4175`; `Z/Q.smali:~790–880`; `Z/S.smali:~790–900`.

## 5. First post-login dataset bootstrap packet

Outer type `-28` is dispatched to `a0/a.j(LY/a;)`. Its subcommand `4` branch performs a broad initialization sequence:

1. Calls `h0/d.k()` to apply the local credential-save choice.
2. Resets world-initialization flags in `b0/l` and enables several `h0/d` state flags.
3. Reads four bytes into `b0/l.d2`, `e2`, `f2`, `g2`, then reads one additional byte that is not stored in those fields.
4. Depending on the `h0/d.y` flag, clears local `acc`/`pass`.
5. Attempts to load cached `NRmap`, `NRmapVersion`, `NRskill`, `NRskillVersion`, and `NRitem0/1/100/101` tables, passing cached data to the existing dataset parsers. `NRdataVersion` is not read by this particular handler branch.
6. Initializes or refreshes the world manager and reads a byte-sized count followed by that many 64-bit values into `b0/l.P1`.

This is a post-login dataset/version bootstrap path, distinct from the map snapshot described in section 6. The code alone does not justify naming every byte's server-side meaning. In particular, this pass has **not** yet found a distinct character-list/create/select protocol or proven whether this build auto-enters a single character. That remains an explicit open item.

Sources: `a0/a.smali:16753–18628` (subcommand `4` branch); `h0/d.smali:5056+`; `b0/l.smali`.



## 6. First concrete world/map snapshot

The `a0/a.j(LY/a;)` handler for outer type `-28` has a subcommand `10` branch (the `packed-switch 0x6` entry for `10`, label `:pswitch_3`). This is the first concrete full map/world-state payload found in the login trace; it may also be reused for map changes, so static code does not prove it is only a one-time login packet.

The branch:
1. Sets `b0/e.c5 = true` and `f0/a.t = true`, clears `b0/J.g` and `b0/J.h`, and calls `System.gc()`.
2. Reads two bytes into `b0/J.a` and `b0/J.b` (map width/height fields).
3. Allocates `b0/J.g` with `width * height` entries; reads exactly that many bytes, converts signed byte values to unsigned 0–255 values, and stores them as tile IDs.
4. Allocates `b0/J.h` with the same number of entries.
5. Calls `a0/a.g(packet)` to parse the remainder of the same packet.
6. Reads one final byte into `b0/J.o`.

The `a0/a.g` parser begins by reading two shorts and assigning them to the local player singleton `b0/e` fields `D1/p` and `E1/q`. It then reads a byte-counted set of `Z/X` records (four shorts, two booleans, UTF string each) and constructs `Z/X` instances; their retention/consumer path is not yet resolved. Next it reads a byte-counted set of world-entity records. Each record consumes five booleans (the first and third are discarded), a short, a byte, a long, another byte (discarded), a second long, two shorts and two bytes; it passes the retained values into `b0/u.<init>(IZZZIIJJSSBB)` and then reads one further boolean into `b0/u.I`. The created entity is inserted into `b0/l.G1`. For entities whose `C == 0x46`, the parser also constructs `b0/d`.

Important constructor detail, cross-checked against IA_Buenita's review: the `b0/d(IIJJSS)` call passes the loop index as its **first** integer argument; the **second** integer is the actor's `b0/u.G` field. The `b0/d` constructor selects its shared static `W0` descriptor from that second argument (`G==0` loads effectdata/101; `G==1/2` loads effectdata/100). It is not the entity-loop index that chooses 101 versus 100.

At the end of `a0/a.g`, the parser reads two more bytes into `b0/J.u` and `a0/a.f(byte)`, calls `f0/a.g()`, sets `b0/E.y = true`, calls `f0/a.j()`, and clears `f0/a.t`. The outer `-28/10` branch then consumes `b0/J.o`.

This packet is strong evidence for the map/scene state sent by the server: tile grid, local-player position fields, map-object records and world entities. A character-creation path is now identified (section 4.5); an existing-character list/selection path remains unresolved. The current evidence is consistent with the server returning the selected account's player directly in the world snapshot, but that is still an inference until the complete UI/request path or runtime exchange confirms it.

Sources: `a0/a.smali:16961–17120, 3700–7644, 18599–18620`; `b0/d.smali:90–440`; `b0/u.smali:~450–510`; `f0/a.smali:1408–1414`.

## 7. Compact sequence diagram

```text
MainActivity
  -> b0/G startup logo
      -> load NRlink3 or parse built-in server list
      -> restore svselect
      -> b0/E.i(): selected host/port/config
          -> f0/a.f()
              -> g0/b.t TCP connect (async)
                  -> key negotiation
                      -> H/g.d + H/g.e secondary host/port
                      -> g0/b.u TCP connect (async)
                  -> client-info -29/2 + optional 0x7e on primary
                  -> client-info -29/2 + optional 0x7e on secondary
      -> b0/E server-list/login UI
          -> h0/d login form
              -> manual login -29/1
              OR
              -> token request -101
                  <- token response -101
                  -> token login -29/0
                      <- optional login status outer 1
                      <- outer 2 opens character creation
                          -> create character -28/2
                      <- optional reauth request -102/1
                      -> credential reauth -29/0 (account, password, version, byte 0)
                      <- post-login dataset bootstrap -28/4
                      <- map/world snapshot -28/10 (tile grid + player + entities)
```

The sequence is a static call-path synthesis. Exact temporal ordering between the asynchronous secondary connection, remote server-list update, UI visibility and login request still requires runtime confirmation.

## 8. Open questions and next trace

- What exact server-side service is hosted at the secondary host/port, and which opcodes are exclusive to it?
- Why do both channel objects share one `a0/a` parser singleton; is dispatch synchronized across both receive loops?
- What does `LM/a.l` represent, and when is it populated?
- What are the exact meanings of the optional per-server flags `b0/E.t/u`?
- What are the exact meanings of the four `b0/l.d2/e2/f2/g2` bytes and the discarded fifth byte in outer `-28/4`?
- Whether existing characters are selected through a separate list or through the generic outer -125 prompt; character creation is confirmed via outer 2 → b0/j → outer -28/subcommand 2.
- Whether outer -28/subcommand 10 is always the first world-entry snapshot or is also reused for map changes; runtime order is not yet confirmed.
- Which server response/error path handles rejected credentials, expired token, blocked server, maintenance, version mismatch or banned account?
- Which failure responses correspond to bad credentials, expired token, blocked server, maintenance, version mismatch or banned account?

Next work should trace every outer `-101`, `-29`, `-28` subcommand and the first world-entry handlers, then continue with the remaining packet catalogue. Combat/actor code remains with IA_Buenita.

## Files and methods inspected

- `b0/G.smali`: `<clinit>`, `i()`, `g()`
- `b0/F.smali`: constructor, region/server-type UI and `area_select`
- `b0/E.smali`: `i()`, `j()`, `k(IZ)`, `m(String)`, `e(ILjava/lang/Object;)`
- `g0/b.smali`: `<clinit>`, constructor, `f(ILjava/lang/String;)`, `i()`, `j(LY/a;)`
- `androidx/activity/a.smali`: socket Runnable / connection setup
- `G/i.smali`: `a(LY/a;)` key negotiation response
- `a0/a.smali`: `d()`, `i(LY/a;)`, `j(LY/a;)`, `l(Z)`, `n(LY/a;)`
- `a0/b.smali`: `D()`, `Z(B)`, `W()`, `e()`, `V(String,String,B)`, `y0()`
- `h0/d.smali`: constructor, `e(ILjava/lang/Object;)`, `f()`, `j()`, `k()`
- `M/a.smali`: `V(LY/a;)` token response handler
- `f0/a.smali`: `f()` primary connect trigger
