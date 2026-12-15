# Section 11 — Friend list, player relation records and actions (outer -80 / state 11)

Status: complementary end-to-end reconstruction of the partially described outer -80 flow in section 292 of server-selection-control-plane.md. This report closes the client-side screen, record model, update modes and direct row actions without claiming server-side acceptance or semantics that the APK cannot prove.

Source APK: Chú Bé Rồng Online 2.5.0, package com.bluedragonss.boysss, versionCode 292, SHA-256 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448. No runtime execution, server inspection, live packet capture or APK modification was performed.

## 1. Scope and boundaries

This section covers:
- inbound outer -80 (0xB0) modes 0, 2 and 3;
- the friend record wrapper b0/p and referenced player entity b0/e;
- the c0 collection and D=11 Friend screen;
- row rendering, selected-player context menu and its actions;
- Make friend, Clear, Chat player and Go to client paths;
- refresh, guards, missing modes, and persistence/error limits.

It does not re-document:
- generic b0/y input/rendering and menu framework;
- the separate outer -99 revenge/enemy list (state D=16 and collection g0), except where its context menu exposes Make friend;
- private chat serialization, already covered by Section 08;
- world entity interaction internals, inventory, avatar renderer or login/roster.

The friend list uses b0/e only as a player/appearance record. It does not mutate the player's inventory or world entity collection.

## 2. Inbound outer -80 parser

The central dispatcher a0/a.n(LY/a;)V maps signed outer ID -80 to :pswitch_1d. The handler first reads a signed byte mode and invokes b0/H.a() before processing it.

Only modes 0, 3 and 2 have explicit branches in this handler. Other values, including 1, 4 and 5, fall through without a mode-specific operation.

### 2.1 Mode 0 — replace the friend list

Mode 0:
1. Clears the current b0/y.c0 Vector.
2. Reads an unsigned-byte record count.
3. For each record creates a new b0/e player record and reads:
   - int player/entity ID -> b0/e.y;
   - five signed shorts -> b0/e.e2, d2, g2, f2, h2;
   - UTF player name -> b0/e.X;
   - boolean -> b0/p.e;
   - UTF power text, prefixed with localized Z/Y.Q2 + ": ", -> b0/p.a.
4. Creates b0/p, stores the b0/e reference in b0/p.c and adds the wrapper to b0/y.c0.
5. Calls b0/y.a1() and b0/y.n1().

The English localization table resolves Z/Y.Q2 to “Power”. The second UTF value is retained as display text; it is not parsed as a number by this handler.

The five appearance shorts are stored on b0/e and consumed by the existing player portrait renderer. This report does not rename their individual meanings or re-document the shared avatar/resource pipeline.

### 2.2 Mode 3 — update one record's boolean

Mode 3 reads an int player/entity ID, scans b0/y.c0, and compares it with b0/p.c.y. On the first match it reads a boolean and assigns it to b0/p.e.

The boolean is a server-supplied display/status flag: the state-11 renderer chooses different text styles based on it. The client source inspected here does not label it “online”, “accepted”, “blocked” or any other specific business state. Those interpretations remain unproven.

A parser quirk: the readBoolean() occurs only inside the matching-record branch. If no matching ID exists, the handler does not consume that trailing boolean before leaving the branch and closing the message wrapper.

### 2.3 Mode 2 — remove one record

Mode 2 reads an int player/entity ID, scans c0 and removes the first b0/p whose b0/p.c.y matches. If the friend-list UI's active flag b0/y.a is true, it calls b0/y.F0() to recompute row count and scroll bounds.

No local removal occurs when the server-directed Clear action is first tapped. The client waits for this inbound mode-2 update to remove the record.

### 2.4 Unhandled modes

There is no inbound mode-1 branch corresponding to the outbound Make friend request. Modes 4 and 5 are also not handled in this parser. Do not invent acknowledgement, acceptance, rejection or other mode meanings from the gaps.

## 3. Record model and state-11 screen

### 3.1 b0/p wrapper

The friend list stores b0/p wrappers in b0/y.c0:
- a: display string “Power: ” + server-supplied UTF value;
- c: reference to the player entity record b0/e;
- e: server-supplied boolean used by the renderer's style branch.

Other b0/p fields exist, but the state-11 paths traced here do not establish additional friend-list semantics for them.

The referenced b0/e record contains the entity ID in y, player name in X, and five appearance shorts. The list renderer uses that record to draw the player's portrait and name.

### 3.2 State 11 initialization

After a mode-0 list replacement, a0/a calls b0/y.a1(). It sets D=11, resets the scroll origin through S0(0), sets row spacing e=24, sets x0 to -1 when Lf0/a.u is true or 0 otherwise, and calls F0().

F0() sets R to c0.size(), computes the scroll extent from R * e - r0, restores the saved scroll position for the current page and clamps it to the valid range.

The D=11 heading uses localized Z/Y.E1, which resolves to “Friend”. When the list renderer has no rows, b0/y.c0(La0/b;)V draws localized Z/Y.G1, “No friend”. These two strings, together with the c0 data source and the outer -80 parser, establish the friend-list identity of this screen.

### 3.3 Row rendering

The D=11 branch of b0/y.T(La0/b;)V dispatches to b0/y.c0(La0/b;)V.

For each c0 row, the renderer:
- highlights the selected row x0;
- reads the b0/e portrait/appearance fields and calls the existing portrait drawing helper;
- draws b0/e.X as the player name;
- draws b0/p.a as the “Power: …” display string;
- chooses one of two text-style combinations according to b0/p.e.

The renderer reads c0 and p.e but does not mutate the friend list or send network messages.

## 4. Friend-row context menu and direct actions

### 4.1 Menu from the friend list

The state-11 selected-row menu builder reads the selected b0/p from c0 and creates these actions:

| Event ID | UI label | Client callback |
|---:|---|---|
| 0x1f41 | Chat | opens the text-entry helper for the selected player |
| 0x1f42 | Clear | sends outer -80 mode 0 + selected player ID |
| 0x1f44 | Go to | sends outer 0x12 + selected player ID |

The callback b0/y.e(int,Object) resolves the selected player ID from the associated b0/p.c.y.

### 4.2 Clear

Event 0x1f42 is a listener-bound callback created by the D=11 row menu. It calls a0/b.C(2, playerId), so the serializer writes outer -80, mode byte 2 and the int player ID.

This is a server-directed Clear request. The client does not immediately remove the b0/p from c0. The inbound mode-2 parser is the observed path that actually removes a matching record.

The UI label and client request are proven; the server's authorization, acceptance and any user-facing confirmation are not.

### 4.3 Make friend

Event 0x1f43 is labelled “Make friend” and calls a0/b.C(1, playerId), producing outer -80, mode byte 1 and the int player ID.

This action is exposed by a separate context menu built from b0/y.a0 while the controller is in state D=8. That menu builder is an entry point into the friend subsystem; the a0 list's population semantics are outside this section. It is not the separate g0 / outer -99 revenge-list collection.

The client has no inbound mode-1 handler in the outer -80 parser. It does not locally add a friend on send. Any later addition would have to arrive through a server update such as mode 0, but that response sequence is not proven.

### 4.4 Chat player

Event 0x1f41 opens the h0/b text-input helper with the selected player's name in the prompt. Submitting the text follows the existing private-message path documented in Section 08. This section does not repeat the private-chat packet schema.

### 4.5 Go to

Event 0x1f44 creates outer message 0x12 and writes the selected player ID as an int. The UI label is “Go to”; the precise server-side movement/teleport/follow behavior is not visible in the client source and is not asserted here.

## 5. Serializer and shared call-site caveats

a0/b.C(BI) is the serializer used by the friend actions:
- creates outer message -80;
- writes the supplied mode as a byte;
- writes the supplied int only when the ID is not -1;
- sends through the current g0/b connection wrapper and closes the LY/a message.

The state-11 row-menu Clear action uses mode 2 with an explicit player ID. The separate D=8 “Make friend” action uses mode 1. Mode 0 is the full-list replacement/update path in the inbound parser, not the D=11 Clear request.

The serializer also has call sites outside the friend list:
- b0/y.o1() contains a separate mode-0 / integer-0 call in the D=20 “Auto reborn” option flow. It is not evidence of a friend-list fetch or a per-player Clear operation.
- Z/c.d() has a generic callback path that can call C(BI) with caller-supplied values; it is not the state-11 friend menu callback.
These shared uses mean not every outer -80 send in the APK should be interpreted as a friend action without its caller context.

No separate client request dedicated to initially fetching the state-11 friend list was identified. The observed outer -80 inbound mode-0 packet populates it; the upstream event that causes the server to send that packet is not established here.

## 6. State ownership, refresh and persistence

- Mode 0 is authoritative full replacement of c0.
- Mode 3 updates only the matched wrapper's boolean e.
- Mode 2 removes only the first matching player ID and refreshes row count/scroll state when the list UI is active.
- Clear and Make friend requests do not optimistically add/remove entries.
- Chat and Go to use separate protocol/UI paths.
- No local file, database or SharedPreferences persistence for c0 or b0/p records was found in the traced paths. The list is held in the b0/y controller and populated by server messages.

There is no client-side ACK/retry/delivery state for Clear or Make friend in the traced callback/serializer path.

## 7. Relationship to the separate enemy/revenge list

The nearby D=16 screen uses localized Z/Y.F1 (“Enemy”) and a different b0/y.g0 collection with a separate incoming outer -99 parser. It is not the state-11 friend list and is not merged into c0.

The D=16 / outer -99 screen remains separate and is not the source of the Make friend menu documented above. Make friend is exposed from the D=8 a0 list; this report records only that action's request into the friend subsystem.

## 8. Confirmed facts vs unresolved semantics

### Confirmed from client Smali

1. Outer -80 mode 0 fully replaces the state-11 friend list.
2. Each row wraps a b0/e player record and b0/p display metadata.
3. The server supplies a boolean p.e and a UTF power value; the UI displays the latter with the localized “Power:” prefix.
4. State D=11 is titled “Friend”; an empty list displays “No friend”.
5. Mode 3 updates p.e for a matching player ID; mode 2 removes a matching player ID.
6. The state-11 row menu offers Chat player, Clear and Go to.
7. Clear sends -80 mode 2 + player ID; Make friend sends -80 mode 1 + player ID from a separate D=8 entity-list context.
8. Chat uses the Section 08 private-message flow; Go to uses outer 0x12 + player ID.

### Unresolved / not claimed

1. The business meaning of p.e (for example online, accepted, blocked or another status).
2. Server acceptance/rejection and any confirmation for Make friend or Clear.
3. Whether a mode-0 full-list packet is always the response to a successful Make friend.
4. The upstream trigger for the initial friend-list push.
5. Server-side effect of outer 0x12 “Go to”.
6. Whether additional outer -80 modes are supported by the server but simply unused/unhandled by this client.
7. Why the mode-3 parser conditionally reads the boolean only when an ID matches; runtime/protocol consequences are not tested.

## 9. Consolidated call and packet graph

Inbound:
  outer -80 mode 0
    -> a0/a.n()
       -> clear b0/y.c0
       -> parse count and player records
       -> b0/p wrappers (entity + Power text + boolean)
       -> b0/y.a1() (D=11)
       -> b0/y.n1()

  outer -80 mode 3
    -> read player ID
    -> find b0/p.c.y
    -> read boolean only on match
    -> update b0/p.e

  outer -80 mode 2
    -> read player ID
    -> remove first matching b0/p
    -> b0/y.F0() when list UI is active

UI/actions:
  D=11 renderer -> b0/y.c0() -> c0 Vector rows
  friend row menu -> Chat player / Clear / Go to
    Chat player -> h0/b input -> Section 08 private message
    Clear       -> a0/b.C(2, playerId) -> outer -80
    Go to       -> outer 0x12 + playerId

  separate D=8 a0 entity-list menu -> Make friend
    -> a0/b.C(1, playerId) -> outer -80

## 10. Source paths and evidence scope

- smali/a0/a.smali: inbound outer -80 parser and modes 0/2/3.
- smali/a0/b.smali: C(BI) outer -80 serializer.
- smali/b0/p.smali: friend-row wrapper.
- smali/b0/y.smali: c0 collection, a1/F0/n1 state setup, D=11 rendering, friend-row context menu and callbacks.
- smali/b0/e.smali: referenced player record fields used by the list.
- smali/Z/S.smali and smali/Z/Q.smali: English localization values including Friend, No friends, Power, Clear, Make friend, Chat player and Go to.
- smali/h0/b.smali and smali/h0/i.smali: text-entry integration for Chat player; private-message packet path is covered by Section 08.
- smali/b0/y.smali D=16 / outer -99 paths: referenced only as the separate list context that offers Make friend; not re-documented.

Evidence remains static Smali from the original APK. No runtime execution, live server traffic, APK modification or server-side implementation inspection was performed.
