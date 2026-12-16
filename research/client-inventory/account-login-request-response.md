# Account bootstrap, login request and response flow

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 APK, package `com.bluedragonss.boysss`, version 2.5.0 / versionCode 292, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

Primary code:
- `b0/E.smali` — selected-server and saved-account decision flow.
- `a0/b.smali` — outbound login and bootstrap builders.
- `a0/a.smali` — inbound outer-opcode dispatch.
- `M/a.smali` — early inbound handlers for several account and UI opcodes.
- `h0/d.smali` — login/account UI state and credential submission.
- `LM/a.smali` — versioned app-private key/value file helpers.

## 1. Selected-server entry and bootstrap request

The server-selection screen stores the selected index under `svselect`. The chosen server is applied to host, port, region/type and display-name fields before `f0/a.f()` starts the TCP connection.

After selection, `b0/E.j()`:
- ensures the login UI object `h0/d` exists and invokes its setup path;
- reads the per-server key `userAo{selectedIndex}`;
- reads global `acc` and `pass` values from app-private files;
- checks whether either a global account or per-server account marker exists;
- if neither exists, it sends `La0/b.W()`;
- if account state exists, it moves to the login UI path, where `h0/d.j()` can submit credentials through `La0/b.V(account,password,clientType)`.

The `W()` request is outer opcode `-0x65` (`-101`, `0x9B`) with payload:
1. modified UTF-8 empty string;
2. byte value 1.

## 2. Server response to opcode -101 and automatic per-server login

The early inbound handler `M/a.V(LY/a;)` handles outer opcode `-101` in its `:pswitch_9` branch. It:
1. reads one modified UTF-8 string;
2. writes that string to app-private key `userAo{selectedIndex}`;
3. invokes `La0/b.y0()` (connection/session helper);
4. sends `La0/b.V(receivedString, emptyString, 1)`.

This is a distinct, server-directed auto-login path: the server supplies a per-server account string, which the client stores and then uses as the account field with an empty password and client-type/flow byte 1. The exact server-side meaning of the supplied string (account alias, token-like identifier or another credential) is not established by the client code.

The response opcode is the same signed opcode `-101` as the request, but the client request payload (empty UTF + byte 1) and the response payload (one UTF string) are different directional schemas.

## 3. Server-triggered global credential auto-login: opcode -102

The same `M/a.V(LY/a;)` dispatcher handles outer opcode `-102` (`0x9A`) in its `:pswitch_a` branch. It reads one byte:
- 0: no further action in this branch;
- 1: clears the login UI flag `h0/d.y`, reads global `acc` and `pass` from local storage, and sends `La0/b.V(acc, pass, 0)`.

This is a separate server-triggered auto-login path using globally saved credentials and client-type/flow byte 0. It is not the same as the per-server `-101` path.

## 4. Outbound credential login request

`La0/b.V(String account, String password, byte clientType)` creates outer opcode `-29` (`0xE3`) and writes:

| Order | Type | Value |
|---:|---|---|
| 1 | subcommand byte | `0` |
| 2 | modified UTF-8 string | account |
| 3 | modified UTF-8 string | password |
| 4 | modified UTF-8 string | literal client version `2.5.0` |
| 5 | byte | clientType |

The client queues this packet through the normal TCP writer. It is sent only after the transport handshake has enabled normal traffic on the selected connection.

The password is passed directly to `DataOutputStream.writeUTF` in the observed builder. No client-side hashing or password-specific encryption is performed in this method; it is protected only by the transport's post-handshake byte transform. This does not establish whether the server applies additional authentication checks or transformations.

The login UI method `h0/d.j()` reads `acc` and `pass`, checks for empty values, and either toggles the UI to request missing information or sends `V(account,password,flag)`. The flag passed by this path is the UI state `h0/d.y`; other callsites may use a different byte value.

## 5. Inbound outer opcode 1: status/UI transition

The main inbound dispatcher `a0/a.n(LY/a;)` has a direct branch for outer opcode `0x01`. This is separate from the `-101` and `-102` account handlers above.

The payload begins with one boolean.

### False status

If the boolean is false:
1. the client reads one modified UTF-8 string;
2. passes it to `f0/a.A(message)`;
3. `f0/a.A` presents the message through the global message/dialog UI.

The client expects a human-readable message after the false status flag. It does not expose a structured error code in this branch.

### True status

If the boolean is true:
1. it clears the login-form state flag `h0/d.y`;
2. writes an empty string to the per-server file `userAo{selectedIndex}`;
3. calls `f0/a.j()` to clear the global transient dialog/message state;
4. calls `h0/d.j()` to refresh/transition the login/account UI.

The true branch does not parse a character ID, session token, account profile or world-entry payload after the boolean. The subsequent `h0/d.j()` method checks local account/password fields and can submit `0xE3` if credentials are available. The exact preceding request/state that elicits opcode 1 has not yet been conclusively linked.

## 6. Credential storage boundary

The login flow reads these keys through `LM/a.E(key)`:
- `acc`: global saved account;
- `pass`: global saved password;
- `userAo{serverIndex}`: per-server account marker/record supplied/updated in the `-101` path;
- `svselect`: selected server index.

The key/value helper stores data in app-private versioned files; it is not Android SharedPreferences. The exact semantics of `userAo{index}` are not fully established. The `-101` handler stores a server-provided string there and immediately uses it as the account field with empty password; opcode 1 later writes it as an empty string. Describe it as a per-server login credential/marker, not definitively as a username.

## 7. Confirmed and unresolved

**Confirmed from the client**
- outbound credential request outer opcode `-29`, subcommand 0, with account, password, version and client-type fields;
- outbound bootstrap request outer opcode `-101`, with empty UTF string and byte 1;
- inbound opcode `-101` reads one UTF string, stores it under `userAo{index}`, then sends credential request `-29` with that string, empty password and type byte 1;
- inbound opcode `-102` reads a byte and, when it is 1, sends `-29` with locally stored `acc/pass` and type byte 0;
- inbound opcode 1 begins with a boolean; false is followed by a UTF message, true clears the per-server marker and triggers the local account/login UI transition.

**Not established**
- semantic meaning of the per-server string returned by opcode `-101`;
- exact preceding request/state for inbound opcode 1;
- server-side credential validation or password storage;
- whether the password is hashed or transformed server-side;
- session-token issuance, expiry, refresh or anti-replay rules;
- the full response to the `0xE3` credential request;
- character-list, character-create, character-select and world-entry packet sequence.

The private server specification must not invent these server-side details. Next, correlate every `La0/b.V()` callsite with its inbound trigger and trace the first character/world packets after credential submission.
