# Section 15 — Outer -96 ranking list, state-15 row actions and player challenge handoff

Status: complementary end-to-end reconstruction of the outer -96 ranking screen. Baseline section 127.3 already records the inbound record layout; this section closes the UI state, rendering, mode-dependent row action, selected-record detail/menu path, outbound requests and cleanup. It does not re-document the separate outer -99 / state-16 Active-point player list.

Source APK: Chú Bé Rồng Online 2.5.0, package com.bluedragonss.boysss, versionCode 292, SHA-256 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448. Static Smali only; no runtime, live server, packet capture or APK modification.

## 1. Scope and existing coverage

The existing baseline section 127.3 identifies outer -96 as a server-fed ranking record list using Z/W and b0/y.f0. This section adds:
- complete inbound dispatch/collection replacement and mode handoff;
- b0/y.m1(B) state-15 initialization and the meaning of its mode flag;
- state-15 renderer b0/y.u0(La0/b;)V and its record-field consumers;
- the state-15 timed selection branch in b0/y.o1()V;
- the 0x270f context-menu callback in b0/y.e(ILjava/lang/Object;)V;
- outer -96 and outer -118 outbound schemas, their call sites and close behavior;
- empty-list, selection, scroll and evidence limits.

Explicit exclusions:
- outer -99 / D=16 Active-point player list (b0/y.g0, Y0(), v0(); baseline 127.1 and section 450);
- generic b0/y menu/input framework beyond the branches demonstrably gated by D=15;
- unrelated b0/l.m0() world overlays reserved to IA_Buenita in 07L-N;
- server ranking algorithms, challenge acceptance or remote player-state behavior.

## 2. Inbound outer -96: replacement of ranking rows

In a0/a.n(LY/a;)V, the packed-switch maps signed outer opcode -96 (0xA0) to :pswitch_2c.

The branch reads, in order:
1. signed byte mode;
2. modified UTF title, assigned to b0/y.A;
3. signed byte count;
4. for each row, a new Z/W record with:
   - int32 -> Z/W.h;
   - int32 -> Z/W.g;
   - signed short -> Z/W.a;
   - signed short -> Z/W.b;
   - signed short -> Z/W.c;
   - signed short -> Z/W.d;
   - modified UTF -> Z/W.e;
   - modified UTF -> Z/W.f;
   - modified UTF -> Z/W.i.

Each record is appended to the primary UI controller's f0 vector. The parser first clears the previous f0 contents, so this is a full replacement, not an incremental row update. After the loop it calls b0/y.m1(mode) and n1().

count is read with readByte(), not readUnsignedByte(). There is no positive-count guard in this branch. A zero or negative count therefore produces an empty vector and still proceeds to initialize state 15. A malformed negative count does not itself allocate a negative-sized array because the destination is a vector and the loop simply does not execute.

The three strings and six numeric fields are stored as supplied. The parser does not resolve g to a world entity at ingestion time and does not normalize or sort the list.

## 3. Record model and field ownership

Z/W is a plain record class with these fields:

| Field | Wire type | Confirmed client use |
|---|---|---|
| a | signed short | Used as an index into the icon/atlas resource selection path; also copied into the detail-overlay metadata tuple |
| b | signed short | If not -1, passed to h0/h.b() as the direct sprite/image selector; -1 takes the alternate atlas-backed draw path |
| c | signed short | Copied into the detail-overlay metadata tuple |
| d | signed short | Copied into the detail-overlay metadata tuple |
| e | UTF | Main row text; also included in the selected-row detail string |
| f | UTF | Secondary row text; also included in the selected-row detail string |
| g | int32 | Compared with local player/entity ID for row styling; passed as the target ID by the 0x270f action |
| h | int32 | Rendered after localized Z/Y.C1 (“Peringkat” / Ranking) |
| i | UTF | Included in the selected-row detail string |

The constructor initializes b=-1; all other fields are populated by the inbound parser. The client source does not establish business names for the two shorts c/d or for the two integer values beyond the concrete uses above. In particular, do not call h a score, level or rank ordinal unless another source proves that interpretation; the renderer simply displays it after the localized Ranking label.

## 4. State-15 initialization and mode flag

b0/y.m1(B):
1. sets D=15;
2. resets the selected/scroll position through S0(0);
3. sets row height e=24;
4. initializes x0 to -1 when Lf0/a.u is true, otherwise to 0;
5. sets visible row count R from f0.size();
6. computes scroll extent k=max(0, 24*R-r0);
7. restores the saved scroll offset from l[E] into h/i, clamps it to the legal extent and clamps x0 to R-1;
8. resets m/n;
9. sets m0 = (mode != 0).

The mode byte is therefore not retained verbatim: only its zero/nonzero distinction survives in the controller. No additional mode validation is performed here.

The inbound title A is displayed in the state-15 header by the common controller renderer. The row list is rendered by u0().

## 5. State-15 rendering

The central b0/y.T(La0/b;)V state switch maps D=15 to u0(La0/b;)V.

u0():
- clips drawing to the controller's list viewport and applies the current scroll offset;
- returns after restoring the canvas if R==0, so an empty response produces a blank list body rather than a dedicated localized empty-state message;
- computes the visible row interval from i, r0 and the 24-pixel row spacing;
- draws selected and unselected row backgrounds with different colors;
- retrieves each visible vector element as Z/W;
- draws the icon using b when b != -1; when b == -1, it follows the alternate atlas/Z/D resource path selected using a;
- draws e as the primary row text, using a different text style when g equals the local player's b0/e.y;
- draws f as the secondary text;
- draws localized Z/Y.C1 followed by h;
- restores the clipped canvas and invokes the shared scrollbar renderer.

i/r0 control the visible window; R is the row count derived at initialization. The renderer does not mutate f0, send packets or calculate ranking order.

## 6. Row selection and mode-dependent action

The UI controller's periodic o1() path is called from f0/a while the primary controller is active. Its selection/timer processing includes a D=15 branch. Once that branch's selection-delay condition is met, it uses the currently selected x0 and the mode-derived m0 flag:

### 6.1 Nonzero inbound mode (m0 == true)

The branch constructs outer -96 again and writes:
1. b0/y.A as modified UTF;
2. selected row index x0 as one byte.

This is the only outbound outer -96 constructor found in the decoded Smali. It is not the same schema as the inbound list: inbound -96 carries the full row collection; outbound -96 carries only the title and selected row index.

No client-side mutation of f0 or Z/W is performed by this action. The server-side meaning of the title/index request is not established by the client code.

### 6.2 Zero inbound mode (m0 == false)

The branch builds a local context menu with one item using Z/Y.F0[0]. In the inspected Indonesian localization this entry is Tantangan (“Challenge”). The menu item is created with callback ID 0x270f and carries the selected Z/W record.

The same branch also prepares a local detail/preview payload:
- text assembled from W.e, literal Top plus W.h, W.f and W.i;
- an integer metadata tuple [W.a, W.d, W.c];
- clears the unrelated T and q1 object references for that detail state.

The client uses these fields to construct the selected-row popup/preview. This local display does not itself establish a successful challenge or any server-side result.

## 7. Callback 0x270f and outer -118

b0/y.e(ILjava/lang/Object;)V handles callback 0x270f:
1. casts the payload to Z/W;
2. reads W.g;
3. calls a0/b.w0(W.g).

a0/b.w0(int) constructs outer opcode -118 (0x8A) and writes exactly one int32 entity/player ID. The callback therefore sends the selected row's g value, not its visible row index, title or text fields.

This is the only w0(int) call from the ranking row callback. A whole-tree search found no inbound -118 parser or matching response handler in the decoded client. Do not infer the remote action's completion, acceptance or effect from the localized menu label alone.

## 8. Close/cleanup behavior

The shared controller close method b0/y.M() has a state-15-specific branch: when D==15, it calls a0/b.w0(-1). This sends the same outer -118 + int32 schema with -1 as a sentinel. The source establishes the sentinel value and call site, but not its server-side interpretation.

The common close path then continues its general UI cleanup (modal/selection state, rendering flags and controller state). No explicit local deletion of the f0 ranking records is performed by the state-15-specific w0(-1) call itself.

The selected-row callback and close sentinel are distinct:
- callback 0x270f: -118 + selected W.g;
- close while D=15: -118 + (-1).

## 9. Request/response and lifecycle conclusions

Confirmed client sequence:
1. Server sends outer -96 with mode, title, signed count and row records.
2. Parser clears/replaces f0, stores title A, builds Z/W rows.
3. m1(mode) initializes D=15 and sets m0 from whether mode is nonzero.
4. n1() configures the controller.
5. T() delegates D=15 drawing to u0().
6. The periodic controller path processes selected-row action according to m0:
   - nonzero mode -> outbound -96 with title + selected index;
   - zero mode -> local Tantangan menu/detail; callback 0x270f -> outbound -118 + W.g.
7. Closing D=15 invokes outbound -118 with -1.

No dedicated client request for the initial ranking list was found in the inspected sender call sites. The initial list is therefore server-delivered from the client evidence available here. This does not prove whether the server pushes it automatically or sends it in response to some broader session/menu event.

## 10. Limits and unresolved semantics

Not established:
- the server-side ranking formula, sort order or meaning of W.h;
- business meanings of W.a/c/d beyond the client-side rendering/detail uses described above;
- the exact semantics of outer -96's nonzero-mode title/index request;
- the server-side effect and response to outer -118;
- whether -118 + (-1) cancels a pending challenge, clears a selection or serves another protocol purpose;
- whether an empty state is intentionally blank or is expected to be avoided by the server;
- whether malformed row data is rejected before the parser or may cause downstream rendering/index errors.

No server acceptance, challenge, ranking update, network timing, runtime gameplay or account state is claimed.

## 11. Source paths and evidence scope

- smali/a0/a.smali: inbound outer -96 dispatch and full row parser (:pswitch_2c).
- smali/Z/W.smali: ranking record fields and default b=-1.
- smali/b0/y.smali: m1(B) state-15 initializer; T(La0/b;)V state dispatch/header; u0(La0/b;)V row renderer; o1()V state-15 timed selection branch; e(ILjava/lang/Object;)V callback 0x270f; M() close sentinel.
- smali/a0/b.smali: w0(int) outer -118 serializer.
- smali/f0/a.smali: active-controller update loop calling o1().

All findings are static Smali observations from the original APK. No runtime or server behavior was tested.
