# Account login request and response flow

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 APK, package `com.bluedragonss.boysss`, version 2.5.0 / versionCode 292, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

Primary code:
- `b0/E.smali` — selected-server and saved-account decision flow.
- `a0/b.smali` — outbound login builder.
- `a0/a.smali` — inbound opcode 1 login result branch.
- `h0/d.smali` — login/account UI state.
- `LM/a.smali` — versioned app-private key/value file helpers.

## 1. Selected-server login entry

The server-selection screen stores the selected index under `svselect`. The chosen server is applied to host, port, region/type and display-name fields before `f0/a.f()` starts the TCP connection.

After selection, `b0/E.j()`:
- ensures the login UI object `h0/d` exists and invokes its setup path;
- reads the per-server key `userAo{selectedIndex}`;
- reads global `acc` and `pass` values from app-private files;
- checks whether either a global account or per-server account marker exists;
- if neither exists, it uses outbound builder `La0/b.W()` (opcode `-0x65`, payload UTF empty string + byte 1) as the no-saved-account path;
- otherwise it moves to the login UI flow, where a login request can be sent with `La0/b.V(account,password,clientType)`.

The selected server index is persisted again after this decision. The code has multiple login entry points (server-selection auto-login, login-form submission and account UI callbacks); the full UI action-to-request callsite matrix remains to be mapped.

## 2. Outbound login request

`La0/b.V(String account, String password, byte clientType)` creates outer opcode `-29` (`0xE3`) and writes:

| Order | Type | Value |
|---:|---|---|
| 1 | subcommand byte | `0` |
| 2 | modified UTF-8 string | account |
| 3 | modified UTF-8 string | password |
| 4 | modified UTF-8 string | literal client version `2.5.0` |
| 5 | byte | client type |

The client queues this packet through the normal TCP writer. The login request is sent only after the transport handshake has enabled normal traffic on the selected connection.

The password is passed directly to `DataOutputStream.writeUTF` in the observed builder. No client-side hashing or encryption specific to the password is performed in this method; it is protected only by the transport's post-handshake byte transform. This does not establish whether the server applies additional authentication checks or transformations.

## 3. Inbound login result: outer opcode 1

The main inbound dispatcher `a0/a.n(LY/a;)` has a direct branch for outer opcode `0x01`.

The payload begins with one boolean:

### Failure response

If the boolean is false:
1. the client reads one modified UTF-8 string;
2. passes it to `f0/a.A(message)`;
3. `f0/a.A` presents the message through the global message/dialog UI.

The client-side code therefore expects a human-readable error string after a false status flag. It does not expose a structured error code in this branch.

### Success response

If the boolean is true:
1. it clears the login-form state flag `h0/d.y`;
2. writes an empty string to the per-server file `userAo{selectedIndex}`;
3. calls `f0/a.j()` to clear the global transient dialog/message state;
4. calls `h0/d.j()` to refresh/transition the login/account UI.

The branch does not parse a character ID, session token, account profile or world-entry payload after the boolean. That means opcode 1 is a login-status/UI transition message in the observed code, not by itself a complete character-selection or world-state payload.

## 4. Credential storage boundary

The login flow reads these keys through `LM/a.E(key)`:
- `acc`: global saved account;
- `pass`: global saved password;
- `userAo{serverIndex}`: per-server account marker/record;
- `svselect`: selected server index.

The key/value helper stores data in app-private versioned files; it is not Android SharedPreferences. The exact semantics of `userAo{index}` are not fully established. The success branch writes it as an empty string, while the selection flow tests whether it is present/non-empty. It should therefore be described as a per-server login marker/state value rather than definitively as a username.

## 5. Boundaries

**Confirmed from the client**
- outbound login outer opcode `-29`, subcommand 0;
- payload field order and primitive types;
- inbound outer opcode 1 starts with a boolean;
- false status is followed by a UTF error string;
- true status clears the per-server login marker and triggers local UI state transitions.

**Not established by the client-only evidence**
- server-side credential validation or password storage;
- whether the password is hashed or transformed server-side;
- session-token issuance, expiry, refresh or anti-replay rules;
- whether login success implicitly selects a default character or simply unlocks the next client screen;
- the server-side meaning of the separate empty-string / byte-1 request emitted by `La0/b.W()`;
- the full subsequent character-list, character-create, character-select and world-entry packet sequence.

The private server specification must not invent these server-side details. The next investigation should trace the login UI callbacks, all callsites of `La0/b.V()`, and the first inbound packets following opcode 1 in the client state machine.
