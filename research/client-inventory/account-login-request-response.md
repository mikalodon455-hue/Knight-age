# Account bootstrap, login request and response flow

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 APK, package `com.bluedragonss.boysss`, version 2.5.0 / versionCode 292, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

Primary code:
- `b0/E.smali` — selected-server and saved-account decision flow.
- `a0/b.smali` — outbound login and bootstrap builders.
- `a0/a.smali` — inbound opcode 1 and login/account UI dispatch.
- `h0/d.smali` — login/account UI state and credential submission.
- `LM/a.smali` — versioned app-private key/value file helpers.

## 1. Selected-server entry and bootstrap

The server-selection screen stores the selected index under `svselect`. The chosen server is applied to host, port, region/type and display-name fields before `f0/a.f()` starts the TCP connection.

After selection, `b0/E.j()`:
- ensures the login UI object `h0/d` exists and invokes its setup path;
- reads the per-server key `userAo{selectedIndex}`;
- reads global `acc` and `pass` values from app-private files;
- checks whether either a global account or per-server account marker exists;
- if neither exists, it sends `La0/b.W()`;
- if account state exists, it moves to the login UI path, where `h0/d.j()` can submit credentials through `La0/b.V(account,password,clientType)`.

The `W()` request is outer opcode `-0x65` (`0x9B`) with payload:
1. modified UTF-8 empty string;
2. byte value 1.

The exact server-side meaning of this packet is not established. Its observed client role is a no-saved-account/bootstrap path: the corresponding inbound opcode 1 branch either displays a server-provided message or transitions into the login/account UI. Do not label it as a credential login request.

## 2. Outbound credential login request

`La0/b.V(String account, String password, byte clientType)` creates outer opcode `-29` (`0xE3`) and writes:

| Order | Type | Value |
|---:|---|---|
| 1 | subcommand byte | `0` |
| 2 | modified UTF-8 string | account |
| 3 | modified UTF-8 string | password |
| 4 | modified UTF-8 string | literal client version `2.5.0` |
| 5 | byte | client type |

The client queues this packet through the normal TCP writer. It is sent only after the transport handshake has enabled normal traffic on the selected connection.

The password is passed directly to `DataOutputStream.writeUTF` in the observed builder. No client-side hashing or password-specific encryption is performed in this method; it is protected only by the transport's post-handshake byte transform. This does not establish whether the server applies additional authentication checks or transformations.

The login UI method `h0/d.j()` reads `acc` and `pass`, checks for empty values, and either toggles the UI to request missing information or sends `V(account,password,flag)`. The flag passed by this path is the UI state `h0/d.y`; other callsites may use a different byte value.

## 3. Inbound outer opcode 1: bootstrap/account UI transition

The main inbound dispatcher `a0/a.n(LY/a;)` has a direct branch for outer opcode `0x01`. This branch must not yet be treated as the definitive response to the credential packet `0xE3`: the no-saved-account path sends the distinct `0x9B` bootstrap request and then enters the same UI transition.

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

The true branch does not parse a character ID, session token, account profile or world-entry payload after the boolean. The subsequent `h0/d.j()` method checks local account/password fields and can submit `0xE3` if credentials are available. This strongly supports interpreting opcode 1 as a bootstrap/account-login UI transition rather than proof that a character has already authenticated and entered the world.

## 4. Credential storage boundary

The login flow reads these keys through `LM/a.E(key)`:
- `acc`: global saved account;
- `pass`: global saved password;
- `userAo{serverIndex}`: per-server account marker/record;
- `svselect`: selected server index.

The key/value helper stores data in app-private versioned files; it is not Android SharedPreferences. The exact semantics of `userAo{index}` are not fully established. The opcode-1 true branch writes it as an empty string, while the selection flow tests whether it is present/non-empty. Describe it as a per-server login marker/state value, not definitively as a username.

## 5. Confirmed and unresolved

**Confirmed from the client**
- outbound credential request outer opcode `-29`, subcommand 0, with account, password, version and client-type fields;
- separate bootstrap request outer opcode `-101` (`0x9B`) with empty UTF string and byte 1;
- inbound outer opcode 1 begins with a boolean;
- false status is followed by a UTF message;
- true status clears the per-server marker and triggers the local account/login UI transition;
- the login UI can send the `0xE3` credential request after this transition.

**Not established**
- whether opcode 1 is only the response to `0x9B`, or can also be emitted in response to another preceding state;
- server-side credential validation or password storage;
- whether the password is hashed or transformed server-side;
- session-token issuance, expiry, refresh or anti-replay rules;
- the full response to the `0xE3` credential request;
- character-list, character-create, character-select and world-entry packet sequence.

The private server specification must not invent these server-side details. Next, trace every `La0/b.V()` callsite and correlate its timing with inbound opcodes and the subsequent character/world state machine.
