# Section 10 — Outer -91 paired-string list and indexed row action

Status: end-to-end static Smali reconstruction of the client-side state-14 list flow. This document supersedes the earlier open questions in sections 412 and 455 of server-selection-control-plane.md. It deliberately does not assign a business name to the list because the original client evidence does not establish one.

Source APK: Chú Bé Rồng Online 2.5.0, package com.bluedragonss.boysss, versionCode 292, SHA-256 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448. No runtime execution, server inspection, live packet capture or APK modification was performed.

## 1. Scope and boundaries

This section covers only:
- inbound outer message -91 (0xA5) and its paired-string parser;
- the b0/y K/L arrays and screen state D=14;
- state-14 initialization, rendering, scroll/selection and row-touch path;
- the delayed selected-row action and the only outbound -91 sender;
- refresh, guards, error handling and limits of interpretation.

It does not re-document:
- generic b0/y rendering/input framework or generic widgets;
- server selection, login or character roster;
- friend/enemy state-11/state-16 screens, which use different parser branches and different local collections;
- inventory, world updates, avatar renderer or resource/cache internals.

The shared b0/y controller is a dependency. Only the state-14-specific branch and its packet path are described.

## 2. Inbound outer -91: paired-string replacement

The central dispatcher is a0/a.n(LY/a;)V. Its packed-switch mapping routes signed outer ID -91 to :pswitch_27.

The handler reads:
1. one signed byte N;
2. allocates a new String[N] and assigns it to b0/y.K;
3. allocates another new String[N] and assigns it to b0/y.L;
4. for i from 0 to N-1, reads two modified UTF strings in order:
   - first string -> K[i];
   - second string -> L[i].

After the loop it calls b0/y.g1() and b0/y.n1().

This is a full replacement, not an append/update-by-ID operation. There is no record ID, numeric selector, boolean, entity reference or item reference in this branch. The two arrays are parallel by index.

### 2.1 Count and malformed payload behavior

The count uses DataInputStream.readByte(), not readUnsignedByte(). It is therefore signed. A negative count reaches new-array allocation and can throw; there is no local range check before allocation.

A zero count creates two empty arrays and still proceeds through g1()/n1(), producing an empty state-14 list.

The parser is inside the existing a0/a.n message try/catch/finally path. Exceptions are printed/caught by that dispatcher and the LY/a message wrapper is closed. No list-specific retry or fallback is implemented.

## 3. State-14 initialization

b0/y.g1() is called by the -91 parser and sets:
- D = 14;
- the common row-height/spacing field e = 24;
- row count R = K.length;
- scroll extent k = K.length * 24 - r0;
- scroll and animation positions h, i, m and n to zero;
- initial selected row x0 to -1 when Lf0/a.u is true, otherwise 0.

The initializer does not derive a title or a semantic list category from the row strings.

It then calls b0/y.n1(). That helper positions the common control element according to the active layout, clears its selected/visible flag, clears the shared m/b.H reference and invokes b0/H.a(). Those are UI refresh dependencies, not list data mutations.

## 4. State-14 rendering

The state-14 branch in b0/y.T(La0/b;)V:
- clips drawing to the list viewport defined by o0, p0, q0 and r0;
- applies the current scroll offset i;
- iterates K.length rows using row spacing e (24);
- draws K[i] in the first column and L[i] in the second column;
- highlights the selected row x0 with a different fill from unselected rows;
- uses separate common text styles/positions for the first and second strings.

The renderer reads K/L but does not mutate them or send them back. No state-14-specific title string is drawn by this branch. The semantic meaning of either column remains unknown.

## 5. Row selection and delayed action

### 5.1 Touch routing

The common b0/y.q1() input dispatcher switches on D. Its state-14 entry routes to b0/y.t1(). The shared pointer/scroll code computes a row index from the touch position, list origin and row spacing, writes the selected index to x0, clamps it against R, and starts a short selection timer by writing J0.

The list uses the shared scroll state and selection animation fields; those generic mechanics are not re-described here.

### 5.2 Frame/update handoff

The game UI update loop in f0/a invokes b0/y.o1(). That method decrements J0. When the timer reaches zero it stores the selected index in the per-screen selection cache S[E] and dispatches by the current D state.

For D=14, the branch requires x0 not to be the -1 sentinel. It sets the pending-action flag r1 and calls b0/y.M().

On a subsequent o1() update, the r1 branch:
1. clears r1 before checking the remaining guards;
2. reads the current player entity;
3. requires player field L to be positive and player field w not to equal 14;
4. if those guards pass and the UI controller remains in D=14, calls b0/H.c() and constructs outer message -91;
5. writes exactly one byte: the selected row index x0;
6. sends the message through the current g0/b connection wrapper and closes the LY/a message object.

The numeric meanings of player fields L and w are not inferred here. The code only establishes them as guards.

If either player guard fails, r1 has already been cleared. This code path does not retain a retry flag or retry the same action automatically.

### 5.3 Outbound -91 schema

The only construction of outer -91 found across the original Smali is the state-14 action branch above. Its client-side payload is:

| Field | Encoding | Meaning established by client |
|---|---|---|
| outer ID | signed byte -91 (0xA5) | same message family as inbound list |
| selected row | one byte | zero-based selected index x0 |

No row strings, second-column values, record IDs or additional flags are sent. The client therefore addresses the selected entry by its current row index only.

The incoming and outgoing uses of -91 have different payload layouts: inbound is count + UTF pairs; outbound is one selected-index byte. This is a client-observed request/refresh pattern, not a server protocol specification.

## 6. Refresh and state ownership

The only writes to b0/y.K and b0/y.L found in the scanned original Smali are the inbound -91 parser assignments. The renderer and touch/update path read those arrays and selection state; the outbound action does not locally delete or edit a row.

Consequently, the visible list is server-fed. A later inbound -91 replaces the complete K/L arrays and re-enters state 14. The client source does not prove that every outbound selection receives a corresponding response, nor does it show a local optimistic mutation.

No SharedPreferences, file or database persistence path for K/L was found in the traced subsystem. They are controller memory, not a durable local contacts database.

## 7. Correcting the earlier semantic inference

The earlier baseline note associated state 14 with the localization strings:
- Z/Y.E1 = "Teman" (Friends);
- Z/Y.F1 = "Musuh" (Enemies);
- Z/Y.G1 = "Tidak ada teman" (No friends).

A cross-check of actual uses shows that this inference was not supported for state 14:
- b0/y.a1() sets D=11, and the D=11 renderer branch uses Z/Y.E1;
- b0/y.Y0() sets D=16, and the D=16 renderer branch uses Z/Y.F1;
- the state-14 D=14 renderer instead reads only K/L and does not use E1, F1 or G1.

Those localization strings belong to other UI states. They are not evidence that the D=14 paired-string list is a friend/enemy list.

The correct neutral description is therefore: **server-fed two-column string list with an index-based row action**. Its business purpose cannot be established from the original client code inspected here.

## 8. Request trigger and unresolved server semantics

A whole-tree search found only one client construction of outer -91: the selected-row action described in section 5. No separate outbound -91 request that fetches the initial K/L list was found.

The initial inbound -91 therefore appears as a server-pushed list or as the result of some other server-side event/request using a different opcode. The exact upstream trigger is not identified in this section.

Not established:
1. what the two columns represent;
2. what server operation the selected row index invokes;
3. whether the server accepts, rejects or transforms the selected row action;
4. whether the server responds with a replacement -91 list after every action;
5. whether row indices remain stable across updates;
6. any server-side authorization, persistence or transaction semantics.

No ACK, retry, delivery state or local rollback path is implemented in the inspected sender.

## 9. Consolidated call and packet graph

Inbound:
  outer -91
    -> a0/a.n()
       -> :pswitch_27
          -> read signed byte N
          -> allocate/replace b0/y.K[N] and b0/y.L[N]
          -> read N pairs of UTF strings
          -> b0/y.g1() (D=14, row/scroll initialization)
          -> b0/y.n1() (shared UI refresh)

Presentation and selection:
  b0/y.T(La0/b) -> draw K/L two-column rows, highlight x0
  b0/y.q1()     -> D=14 touch route -> b0/y.t1()
  b0/y.t1()     -> compute x0, start J0 selection timer
  f0/a update   -> b0/y.o1()
                    -> J0 reaches zero
                    -> D=14, valid x0 -> r1
                    -> next update consumes r1
                    -> player guards
                    -> construct -91 + byte x0
                    -> g0/b.j(message)

## 10. Evidence files and boundaries

- smali/a0/a.smali: inbound dispatcher and -91 parser.
- smali/b0/y.smali: K/L storage, g1 state initializer, T renderer, q1/t1 input path, o1 delayed action sender, n1 refresh helper.
- smali/f0/a.smali: game UI update loop that calls b0/y.o1().
- smali/g0/b.smali: existing connection wrapper used to send the constructed LY/a message.
- smali/Z/Y.smali and smali/Z/Q.smali: localization definitions; their actual use sites show E1/F1 belong to D=11/D=16, not D=14.

The generic list renderer, pointer framework and connection implementation are dependencies only. This report does not re-document their internals.

All findings are static observations from the shipped client Smali. No runtime execution, real server traffic, APK modification or server-side implementation inspection was performed.
