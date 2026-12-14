# Section 13 — Achievement quest screen entry and initial-list trigger audit

Status: complementary call-graph audit of section 370. The packet parser and reward-claim operation remain documented in section 370; this note closes the remaining question about how the D=9 screen is entered and whether the client explicitly requests its initial data.

Source APK: Chú Bé Rồng Online 2.5.0, package com.bluedragonss.boysss, versionCode 292, SHA-256 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448. Static Smali only; no runtime execution or server inspection.

## 1. Only initializer call is the inbound -76 mode-0 parser

A whole-tree search for b0/y.U0() found exactly one call site: a0/a.n(LY/a;)V, inside the inbound outer -76 parser after it has successfully parsed a positive number of quest records.

U0() sets b0/y.D=9, configures the list and scroll geometry, and calls the common screen refresh path. No button callback, navigation helper, HUD click handler or other class calls U0() directly.

A whole-tree search for writes to b0/y.D found exactly one assignment of value 9: the assignment inside b0/y.U0(). No other class writes D=9.

Therefore the state-9 Achievement quest panel is entered only when the client receives and parses an inbound outer -76 mode-0 packet with a positive record count. The client does not locally navigate into D=9 through a separate screen button in the inspected Smali.

## 2. The client has no separate quest-list fetch sender

The only serializer for outbound outer -76 is a0/b.E(int), which writes one selected quest index byte.

The only two call sites are both in b0/y.o1()'s D=9 reward-claim branch:
- non-touch input path: send the selected index directly;
- touch input path: first require the pointer X coordinate to be inside the Receive-button area, then send the same selected index.

Both are reward-claim actions gated by the selected Z/a record's d=true and e=false state. Neither is an initial-list request.

No other outbound -76 constructor or client-side request specifically tied to Achievement quest initialization was found. The upstream event that causes the server to send the first mode-0 list remains unidentified. It may be server-pushed during a broader login/world/session event or in response to a different packet; the inspected client does not expose a direct request/response trigger for it.

## 3. Zero/negative record count does not initialize an empty screen

The mode-0 parser reads the record count with readByte(), so it is signed. It checks count > 0 before allocating b0/e.s0.

For count <= 0, the parser closes the LY/a message wrapper and returns immediately. It does not:
- allocate a zero-length s0 array;
- clear an existing s0 array;
- call U0();
- set D=9;
- call the state-9 refresh path.

Consequences visible from the client code:
- a zero-count packet does not open the Achievement quest panel;
- if a previous s0 list exists, this branch does not clear it, so the prior client list can remain in memory;
- the localized “You don't have quest” renderer string is present, but this zero-count packet path does not enter D=9 or make that empty state visible.

The empty-state branch may be reachable through another unobserved initialization path, but no such writer/caller was found in the decoded Smali. Do not describe a zero-count -76 packet as a confirmed empty-list refresh.

## 4. Mode 1 is an in-place claim-state update, not a screen-entry trigger

Inbound -76 mode 1 reads an unsigned-byte index and, if the existing s0[index] record exists, sets its e flag to true. It does not call U0(), change D, replace the list, or request a new list.

This is consistent with the server notifying the client that a previously claimable reward has been received. It does not provide a path to open the panel if D=9 has not already been entered.

## 5. Confirmed lifecycle and remaining unknown

Confirmed client sequence:
1. Server sends outer -76 mode 0 with N>0 records.
2. a0/a parses and replaces b0/e.s0.
3. a0/a calls b0/y.U0(), the only D=9 writer, and then n1().
4. D=9 renderer displays the Achievement quest list.
5. A completed/unclaimed row can send outer -76 + selected index to claim.
6. A later inbound -76 mode 1 can set that row's received flag.

Not established:
- which login/world/session event causes the server's first mode-0 packet;
- whether a different client opcode indirectly asks the server to send the quest list;
- whether the server pushes the list automatically on entering the world;
- whether the empty-state string is reachable through any other code path.

The correct conclusion is **server-delivered entry, client-side claim**. There is no evidence for a dedicated client fetch request or a local button that directly opens D=9.

## 6. Source paths and evidence scope

- smali/a0/a.smali: outer -76 mode-0 and mode-1 parser; the only U0() call.
- smali/b0/y.smali: U0() D=9 initializer, D=9 renderer/input/claim branch, and the two a0/b.E(int) claim call sites.
- smali/a0/b.smali: E(int) one-byte outer -76 claim serializer.
- smali/b0/e.smali: s0 quest array field.
- smali/Z/a.smali: quest record fields d/e and display data.

This is a call-graph and static state-flow result, not a runtime observation of server timing or session behavior.
