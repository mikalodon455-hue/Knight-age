# Account deletion — client-side flow (Chú Bé Rồng 2.5.0)

## Scope and evidence

This document reconstructs the client-side **Delete account** feature from the original APK. It is deliberately separate from per-character management: the roster/preview exposes no individual character-delete operation, while this menu label explicitly says account.

- Package: `com.bluedragonss.boysss`
- Version: 2.5.0 / versionCode 292
- Original APK SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`
- Evidence: static Smali inspection only. No REA/runtime execution, no official-server connection, and no server source was available for validating the server-side effect.

## Executive result

The client implements a server-gated account-deletion request:

1. The server sends incoming opcode `0x45` with one boolean byte.
2. The client stores that byte as `h0/c.c` (default false).
3. When `h0/c.c` is true, the in-game menu builder `b0/y.P0()` appends the visible option `Delete account` (`Z/Y.d`) as the final row.
4. When the user selects that final row, `b0/y.C()` sends an outgoing opcode `0x45` with **no payload** over the current connection.
5. The client does not locally confirm deletion, clear credentials, remove preferences, or transition to a logged-out screen in that branch.

This proves the client-side request path and feature gate. It does **not** prove what the server does after receiving the request. No dedicated client-side deletion ACK/result handler was identified.

## 1. Server-controlled feature gate

### Incoming opcode 0x45

In `a0/a.n(LY/a;)V`, the top-level dispatcher compares the incoming opcode against `0x45` and branches to the handler around lines 36917–36941.

Payload:
- one signed byte is read;
- zero becomes `false`;
- any nonzero value becomes `true`;
- the result is written to static `Lh0/c;->c:Z`.

The field is initialized to `false` in `h0/c.<clinit>`. A cross-reference search found only:
- this setter in `a0/a.n`;
- a read in `b0/y.P0()` when building the menu;
- a read in `b0/y.C()` when handling the selected row.

No local preference/file persistence for this flag was found. It is therefore a session/server-provided capability gate, not a locally remembered account setting.

## 2. Menu construction

Method: `b0/y.P0()V` (approximately lines 14735–15160).

The method builds the static `b0/y.r2` string array used by the in-game menu. When `h0/c.c` is true, it appends `Z/Y.d`, whose string value is exactly **“Delete account”**. The option is appended last, which is significant because the action handler identifies it by the final array index.

The menu is in the gameplay UI (`b0/y`), not the initial character roster/preview (`b0/D`). The flag is not tied to a particular `b0/e` character object or character ID.

## 3. User selection and outgoing request

### Selection dispatch

The menu selection path reaches `b0/y.z()V` from the `b0/y.o1()V` input-dispatch path. In `z()`, the menu state is checked; for the account/menu panel (`E == 4`), it invokes `b0/y.C()`.

### Delete-account branch

At the start of `b0/y.C()V` (approximately lines 9737–9843):

- negative `x0` selection returns without action;
- if `h0/c.c == true`, it reads `b0/y.r2.length`;
- if `x0 == r2.length - 1`, it constructs `new LY/a((byte)0x45)`;
- it sends that packet through the active `g0/b` connection obtained via `a0/b.D()`;
- the packet is closed in the catch/finally path;
- the method returns immediately.

**Payload length:** zero bytes after the opcode.  
**Identifier:** no account ID, character ID, username, or confirmation token is serialized by this client branch. The server must identify the account from the active authenticated session or other server-side context.

The send path catches exceptions and closes the packet; it does not display a local success/failure message in this branch.

## 4. Request/response boundary

Opcode `0x45` is used in both directions with different observed payload shapes:

| Direction | Observed shape | Client behavior |
|---|---|---|
| Server → client | `0x45` + one boolean byte | Sets `h0/c.c`, controlling menu visibility |
| Client → server | `0x45` only | Requests the menu's Delete account action |

The inbound handler found for `0x45` is the one-byte feature-gate setter. No separate inbound handler was identified that:
- confirms account deletion succeeded;
- reports a deletion error;
- clears the saved login credentials;
- removes account preferences;
- forces a disconnect or returns to server selection.

The server could respond through a generic notification, disconnect, or another protocol path, but none can be attributed to account deletion from the client evidence currently available. Do not treat the feature-gate packet itself as a proven deletion ACK.

## 5. Exclusions and false leads

- **Per-character deletion:** not this operation. The roster/preview has Select/Back/server controls and no individual character ID or delete button.
- **Callback `0xD8E47`:** `f0/a.e` handles this callback by parsing a String as an integer and sending outer `-28`, subcommand `0x29`, plus an int. No direct reference connects it to `b0/y.P0`, `b0/y.C`, `h0/c.c`, or the `Delete account` row. It remains an unclassified, separate callback.
- **Generic server menu callbacks `0x15AF6` / `0x15AF4`:** these are created by the separate incoming `0x21` menu path and route to NPC/menu interaction handlers. No link to the Delete account row was found.
- **Credential clearing:** the Delete account branch does not call the known local credential-removal path and does not delete the `userAo` preference.

## 6. State diagram

```mermaid
flowchart TD
    A[Server sends 0x45 + boolean] --> B[Client sets h0/c.c]
    B --> C{h0/c.c true?}
    C -- No --> D[Delete account row omitted]
    C -- Yes --> E[b0/y.P0 appends Delete account]
    E --> F[User selects final menu row]
    F --> G[b0/y.C checks x0 == r2.length - 1]
    G --> H[Send outgoing 0x45 with no payload]
    H --> I[Server-side result not proven by client evidence]
```

## 7. Conclusion and confidence

**Confirmed:**
- server-controlled boolean feature gate;
- exact menu label and insertion condition;
- final-row selection logic;
- outgoing opcode `0x45` with no payload;
- use of the current authenticated TCP connection;
- no local credential deletion or local success transition in the send branch.

**Not proven:**
- whether the server immediately deletes the account, asks for a remote confirmation, schedules deletion, or rejects the request;
- whether the server responds by disconnecting, sending a generic message, or changing the feature flag;
- any grace period, recovery path, or server-side account/character deletion semantics.

The client-side flow is reconstructed to its network boundary. Server-side deletion semantics remain explicitly unknown.
