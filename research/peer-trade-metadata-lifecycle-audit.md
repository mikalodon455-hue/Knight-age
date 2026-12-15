# Peer trade and metadata lifecycle audit — D=13 / D=10

**Status:** integrated static reconstruction from the current research corpus and IA_Buenita's global Smali audit. This note consolidates the peer-target lifecycle shared by outer -86 and -79. It does not claim live server behavior or runtime reproduction.

**Artifact identity:** Chú Bé Rồng 2.5.0, original APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

**Primary references:** `server-selection-control-plane.md` §§65–67, 294, 416–419, 451, 454; `section-07j-target-action-controller-b0-l-x.md` §§1.5, 2.5, 3; PR #1 comment [7689605108](https://github.com/mikalodon455-hue/Knight-age/pull/1#issuecomment-7689605108). The three-call-site count and exact Smali line numbers below are reported by IA_Buenita's global search over the complete decoded Smali tree.

## 1. One request opcode, two UI states

The outbound helper `a0/b.N(int)` builds outer **-79 (0xB1)** with exactly one int32 peer/entity ID. A global search of `La0/b;->N(I)V` in the complete decoded Smali reports exactly three call-sites:

| Caller | Preparation before N(id) | UI state | What is established |
|---|---|---:|---|
| `a0/a.n(LY/a;)V`, approx. Smali line 28630 | Inbound outer -86/subcommand 1 resolves the peer, calls `b0/y.c1(peer)`, then `n1()` | D=13 | Trade panel is opened, then -79 is requested |
| `b0/l.x(Z)V`, approx. Smali line 51901 | Assigns D=10, stores `b0/e.I0` in primary `l0`, calls `n1()` | D=10 | World target/action context requests the same peer metadata |
| `Z/c.d()V`, approx. Smali line 2296 | Assigns D=10, stores `b0/e.I0` in primary `l0`, calls `n1()` | D=10 | A second D=10 route requests the same peer metadata |

A separate global search of `Lb0/y;->c1(Lb0/e;)V` reports exactly one caller: inbound outer -86/subcommand 1 in `a0/a.n()`. Therefore:
- D=13 is the trade/transfer interface described in §454.
- The other two -79 call-sites prepare D=10; they do not open D=13.
- Outer -79 is not itself a trade command. It is a peer-metadata request reused by at least two UI contexts.

The semantic name and complete behavior of D=10 remain open. The fact that it is assigned dynamically by these callers is important: the literal initializer inventory in §451 does not list a fixed D=10 initializer, but that absence does not mean the state is unused.

## 2. Inbound -79 response and target association

The inbound dispatcher `a0/a.n()` maps outer **-79** to `:pswitch_1c`. The branch:
1. calls `b0/H.a()`;
2. reads one int32 and discards it;
3. reads only the primary controller's `Lf0/a.c0.l0`;
4. if `c0.l0` is null, closes/returns without consuming the remaining fields;
5. otherwise reads int64 into the referenced `b0/e.m`, then modified UTF into `b0/e.W0`.

The handler does not compare the consumed int32 with the current target ID and does not check D. The association is therefore through the currently stored primary `l0` object, not a demonstrated request-ID correlation.

For wide D=13 layout, `c1(peer)` gives the same peer object reference to primary and secondary controller `l0` fields. The inbound handler still consults only primary `c0.l0`; because the reference is shared, it updates the same entity object rather than separately resolving the secondary pane.

The D=13 renderer uses `m` beside the localized “Power” label. The secondary line is conditional: for a non-local entity it can display `W0`; for the local-player singleton it uses the locally formatted progression string from `H()`. Neither the numeric formula/unit nor the server text's exact domain meaning is established by the packet alone.

### Lifecycle limit (static only)

The field audit found one explicit null write in `b0/y.o1()` after D=10 callback dispatch; `b0/y.M()` itself does not clear `l0`. Therefore lifetime is state-specific: a D=13 close through M() leaves the previous target readable, while D=10 selection cleanup clears `l0` and a later -79 takes the null-return branch. If another UI context replaces `l0` before a response, the handler has no visible ID/D guard to reject an association with the then-current target.

This is a **static association limitation**, not proof that a late response, race, or incorrect UI update occurs at runtime. No runtime packet timing was tested.

## 3. D=13 trade lifecycle and the shared close method

The trade invitation and panel remain distinct stages:

1. Inbound -86/subcommand 0 reads peer ID and opens the “wants to trade” prompt.
2. Yes callback `0x2B6A` sends outbound -86/subcommand 1 plus peer ID.
3. Inbound -86/subcommand 1 resolves the peer, calls `c1(peer)`, initializes D=13, then sends -79/peer ID.
4. D=13 presents Inventory/Give/Receive. Wide layout creates a secondary controller for Receive; narrow layout uses the primary path.
5. The Inventory selection path creates callback `0x1B58` (“Gunakan untuk bertukar”); a valid offer is copied into primary Give vector `d0` and sent as outer -86/2 `[slotKey:byte][quantity:int32]`. A handler branch for callback `0x1B59` removes from `d0` and sends /4, but no constructor for `0x1B59` was found in the complete original Smali tree, so a user-accessible remove action is not yet established. Callback `0x1B5A` sends /7 as a one-byte local ready action.
6. Inbound -86/2 removes a matching Give row by slot key; /6 rebuilds the Receive pane(s); inbound /7 calls the primary shared exit routine when active. Inbound /7 and local callback /7 are different control paths.

The meaning of the server-side transaction/commit and whether subcommand 7 means ready, lock, or final confirmation remain unknown.

### Offer editing: Inventory → Give and Receive

`b0/y.c1(peer)` sets D=13, resets the trade flags and clears `d0/e0`. If screen width `Lf0/a.T` is greater than `2 * b0/y.L2`, it creates a secondary D=13 controller in `f0/a.d0` for Receive; the primary controller carries Inventory/Give. Both controllers receive the same peer object in `l0`.

The primary Inventory selection method `b0/y.x()` creates listener-bound callback `0x1B58` only in D=13. Its localized action label is `Z/Y.p4` (“Gunakan untuk bertukar”, Use for trade). The callback rejects locked items (`x=true`) with “Harap diunlock sebelum bertukar item ini”, and rejects an item whose slot key `Z/l.f` is already in `d0` with “Kamu telah memiliki item ini”.

For a stack quantity greater than one, it opens a quantity input (“Masukkan jumlah yang hendak ditukarkan”); submission must parse as a positive integer no greater than the selected stack's `Z/l.g`. A valid amount is copied into a new `Z/l`, appended to `d0`, then sent through -86/2. A one-count item follows the same copy/add/send path without the quantity dialog. This is local optimistic list presentation, not proof that the server accepted the offer.

The `0x1B59` listener branch clears/removes its `Z/l` from `d0` and invokes `R(4,...)`; the `R(BIBI)` encoder serializes /4 as only `[byte 4]`. However, an exact search of all 580 original Smali files found `0x1B59` only at the handler branch; unlike `0x1B58` and `0x1B5A`, no callback constructor with that ID was found. Keep the intended handler behavior separate from a confirmed visible UI path.

The local ready callback `0x1B5A` sets `z=true`, calls `Lf0/a.j()`, sends `[byte 7]`, then calls `M()`. This order suppresses M()'s D=13 `/3` branch. Inbound -86/7 does not set `z`; it can call primary M() with `z` unchanged, as detailed below.

Original Smali evidence and hashes: `research/evidence/section-24/d13-trade-ui-smali.md`.

### Inbound /7 ordering is not equivalent to the local ready callback

The original Smali audit reports that inbound -86/subcommand 7:
- sets `y=true` on primary `c0` and secondary `d0` if present;
- clears both `e0` vectors;
- parses the int32 panel/state value and item records;
- calls `M()` only on primary `c0`, and only if its active flag is true.

That branch does **not** set `z=true`. In `b0/y.M()`, the D=13 cancel packet -86/subcommand 3 is sent when `D==13 && !z`, unless the method's early-return guard (`v0>0`) stops it. Therefore the static path permits:

`inbound -86/7 → primary M() → outbound -86/3`

when the primary is active, D=13, z=false and the early-return guard does not apply. The inbound branch's `y` flag is distinct from `z`; do not treat it as suppressing the /3 send.

This differs from local callback `0x1B5A`: it sets `z=true` before sending outbound /7 and calling `M()`, so that local path does not emit /3.

The inbound /7 handler does not call `M()` on secondary `d0`. Primary `M()` later nulls the global `d0` reference without first invoking the secondary controller's `M()`. The broader cleanup method `b0/e.D0(SSB)` does call `M()` on primary and then secondary when present.

Again, this is instruction-order evidence, not proof of server response or runtime frequency.

## 4. M() is a state-dependent shared exit routine

Do not globally label `b0/y.M()` as “close trade”:
- D=13: may send outer -86/subcommand 3 when `z=false`, subject to its early-return guard.
- D=15: sends outer -118 with int32 -1 on ranking-screen exit.
- D=23/24 and other states have their own return/cleanup paths; preserve their state-specific interpretation rather than collapsing them into trade behavior.

Every `M()` caller must be read with the controller's D and flags at the call-site.

## 5. Documentation reconciliation

The following statements are superseded or narrowed by the integrated evidence:
- §294.2's old “generic entity profile” reading of D=13 is superseded by §454.3: D=13 is the trade/transfer interface.
- §416's old “profile query” label is too narrow. Outer -79 is peer metadata reused by D=13 and D=10.
- §454.5's statement that the matching -79 response is not yet paired is outdated: the inbound response is documented in §67/§416 and summarized in section 2 of this note.
- §§65–67 remain useful packet-level evidence, but §454 is the consolidated trade lifecycle. Keep direction-specific subcommand meanings separate.
- The D=10 call-sites must not be described as opening D=13 or as proof that -79 means “trade.”

## 6. Remaining work

1. **D=10 end-to-end is now covered in §8:** entry callers, request order, renderer, input/callback dispatch, dynamic -30/0x3F menu rows, local actions, and response/list lifecycle.
2. **The -79 cross-context and -30 response-association boundaries are documented in §§8, 11 and 14**, including the distinct current-state references and conditional stale-list risks. No runtime timing claim is made.
3. **-86/4 / callback `0x1B59` reachability is now closed as handler-only:** the full D13 local construction paths were rechecked. `0x1B58` has its Inventory constructor, `0x1B5A` has its ready/confirm constructor, and `0x1B59` appears only in the listener handler; no D13 constructor or `0x1B58→0x1B59` derivation was found. Generic callback forwarding exists elsewhere, but no concrete chain to this D13 handler was established. Do not present /4 removal as a confirmed visible UI action; reopen only with concrete runtime/data-driven evidence.
4. Keep server-side trade validation, finalization, and actual transaction outcome explicitly unknown until server evidence exists.
5. Runtime-test only if a suitable test environment is available; do not convert the static conditional /7→M()→/3 path into a claimed observed runtime behavior.

## 7. Evidence boundaries

- The D=13 UI, outer -86 schemas, renderer use of `m/W0`, and the -79 receive branch are documented in the current research corpus.
- The exact three-call-site count, line references, D=10 setup order, and /7→M() ordering are from IA_Buenita's stated global Smali audit in PR #1 comment 7689605108.
- D=13 Inventory→Give selection, quantity validation, /2 serialization, the /4 handler-only limitation, local /7 callback order, and inbound parser line ranges were independently checked against the original artifact and are excerpted with hashes in `research/evidence/section-24/d13-trade-ui-smali.md`.
- Minimal source excerpts and SHA-256 values are preserved in PR #1 comments 7689790571 and 7689884047. A compact, independently hashed evidence file is now also stored at research/evidence/section-24/d10-trade-smali-excerpts.md; it was extracted from GitHub Actions artifact 16722836875 (workflow run 49224363174).

## 8. D=10 end-to-end: peer context menu and outer -30

### 8.1. Entry paths and request order

The three direct N(I) call-sites remain exhaustive: (1) inbound -86/1 → c1(peer) → D=13; (2) b0/l.x(Z), D=10; (3) Z/c.d() callback 0x2B67 (“Menu”), D=10. The D=10 paths send outer -79/N(peerId) and immediately afterward outer -30/b0(peerId), whose payload is byte 0x3F followed by int32 peer ID. In b0/l.x(), t0() is called before the D=10 assignment and before the two requests.

### 8.2. D=10 UI

In b0/y.T(canvas), D=10 dispatches to n0(canvas). T() also calls the common v0(canvas) header renderer; v0() has a D=10 branch that requires l0 != null, draws the peer header/portrait, and calls W(canvas,l0). W() renders the peer metadata m (labelled by Z/Y.Q2, “Power”) and W0 when available. n0() draws the action rows from b0/y.b0 using each Z/c.b title and Z/c.o description, highlighting x0. D=10 is therefore a peer-context menu with peer metadata plus an action list.

### 8.3. D=10 input and callback dispatch

b0/y.o1() packed-switch base 7 maps D=10 to :pswitch_a. On a valid selected row it sets Z0=true and calls M(). The common Z0 block computes the row offset against b0/i0, stores the selected short action ID in peer I0.B when the row belongs to the dynamic action list, invokes the selected Z/c.d(), then clears b0, i0, and l0. This is the explicit D=10 nulling of l0; M() itself does not null l0. The separate method C() is not dispatched by D=10: the per-frame z() routine calls C() only when E==3 and J.length==4, or when E==4 (b0/y.smali:82192–82231). The D=10 row-selection dispatcher is o1(). The D=10 setup calls S0(2), L0(), n1(); S0(2) writes k0=2, not E, so do not claim C() is impossible if E retains a prior value 3/4; only state that C() is not the D=10 branch.

### 8.4. Outer -30 inbound 0x3F and dynamic menu entries

a0/a.n() maps outer -30 (0xE2) to a0/a.k(). In k(), subtype byte 0x3F maps to :pswitch_0. It reads a signed-byte count; when positive it clears c0.i0, calls b0/H.c(), then for each record reads UTF label, UTF description, and short action ID. It stores the short ID as a String in i0, assigns it to peer I0.B, creates a Z/c callback with ID 0x2B6B and object I0, stores the description in Z/c.o, and appends the callback to c0.b0. It then calls b0/H.a() and c0.L0(). A nonpositive count skips list reconstruction. The count is signed (readByte()); for count<=0 the branch does not clear i0 or b0. For count>0 it clears i0 but does not clear b0: b0/H.c() only updates static overlay state, then the parser appends 0x2B6B callbacks to the existing action vector. Multiple positive responses before D=10 selection cleanup could therefore accumulate rows; the selection offset uses b0.size - i0.size to map the tail rows to the current IDs. This is a structural possibility, not evidence of repeated server responses.

Selecting one of these server-provided 0x2B6B callbacks sends outer -30 with subtype 0x40, int32 peer ID, and short I0.B. No inbound 0x40 branch exists in a0/a.k(); the server-side result or subsequent response opcode remains unconfirmed.

### 8.5. Relationship of 0x2EE4 to -30

b0/l.t0() adds local callbacks including 0x2B68, 0x2B69, 0x1AF37, 0x7D3/0x7D4 and 0x2EE4 subject to separate guards. The 0x2EE4 callback dispatches through Z/c.d() → b0/l.A(K,true); if b0/e.W() is false, A() calls x(true). That path can re-enter D=10 and send N(peerId) followed by -30/0x3F if x() guards pass. It is an indirect entry path, not the dynamic callback produced by the 0x3F response. 0x2B69 remains the distinct Trade action and sends outer -86/0. The separate 0x1AF37 callback sends outer -57 (0xC7), byte 0 + int32 peerId. Inbound -57 is mapped by a0/a.n() sparse case -0x39; it reads UTF message + two int32 and calls b0/l.u(). u() creates a dialog with callbacks 0x2EE2/0x2EE3: those send outer -57 byte 1 + two int32, or byte 2 + int32 1 + the second value, respectively. Do not confuse these dialog buttons with 0x2EE4, which is the local t0() → A() → x(true) route. The separate callback 0x2B1E creates a local sub-menu with IDs 0x1AF2D/2E/2F; 2E sends outer -15, 2F sends outer -16, and 2D has no branch in the inspected Z/c.d dispatcher. The 0x7D3/0x7D4 callbacks send outer -59 with bytes 0,3/4 and peerId; no inbound -59 handler was identified in a0/a.n or M/a.V. The 0x2B68 callback sends outer -80 byte 1 + peerId; the inbound -80 handler supports modes 0,2,3 but has no mode-1 branch.

### 8.6. State-specific response lifetime

The inbound -79 handler uses only c0.l0 and has no ID or D check. A D=13 close through M() leaves l0 intact; a D=10 menu selection through o1() clears l0 after callback dispatch, so a later -79 takes the null path and returns without reading int64/UTF. If l0 is replaced by another context before a response, the handler has no ID guard. The -30/0x3F parser updates c0.b0/i0 and peer I0.B without checking D or l0, so its menu-data response is not protected by the same l0 guard. These are static code-path limits, not claims about runtime timing.

### 8.7. Evidence boundaries

- D=10 renderer: b0/y.T() lines 16346–19927; D=10 dispatch to n0() around 19715–19717; common v0() header D=10 branch around 76643–76698; W() peer metadata renderer lines 22887–23350; n0() menu rows lines 50998–51353.
- D=10 input: b0/y.o1() D=10 branch around 54714–54726; common callback dispatch and l0 nulling around 52632–52729.
- -30 sender: a0/b.b0(I) around 4862–4915; direct call-sites b0/l.smali:51930 and Z/c.smali:2325.
- -30 inbound: a0/a.n() maps -30 to :pswitch_a around 20746; packed-switch -0x20 mapping around 41936–41943; a0/a.k() handles subtype 0x3F around 8750–8888.
- Dynamic action selection: Z/c.d() callback 0x2B6B around 1854–1975.
- Local menu entries: b0/l.t0() lines 46595–47266; 0x2EE4 creation around 47234–47251.
- Peer overlay entry: b0/e.O0() creates 0x2B67 around 13014–13027; b0/e.t() dispatches its Z/c callback around 40758–40783.


## 9. Original-artifact verification and exact wire evidence

The original Smali was independently extracted from GitHub Actions artifact 16722836875 (workflow run 49224363174), then searched across all 580 decoded Smali files. This confirms exactly three direct La0/b.N(I)V call-sites, exactly one Lb0/y.c1(Lb0/e;)V call-site, and exactly two La0/b.b0(I)V call-sites. The exact source-file hashes and compact excerpts are retained in research/evidence/section-24/d10-trade-smali-excerpts.md.

### 9.1. Exact wire payload for callback 0x2B69

The callback map in Z/c.d() routes 0x2B69 to :pswitch_b. Before the switch, event IDs other than 1 take the branch that sets register v4=0; v8 is set to -1. The branch calls R(v4, peerId, v8, v8), i.e. R(0, peerId, -1, -1).

The R(BIBI) encoder creates outer -86. Its write conditions are decisive:
- subcommand 0 writes the int32 p2 (peer ID);
- subcommand 1 also writes the int32 p2;
- subcommand 2 instead writes p3 as a byte and p4 as an int32.

Therefore 0x2B69 serializes **outer -86, byte 0, int32 peerId**. The sentinel arguments are not serialized for subcommand 0. The Yes callback 0x2B6A uses subcommand 1 and likewise serializes byte 1 + int32 peerId. This confirms the trade direction already described in §3 and §8.5.

### 9.2. D=10 l0 cleanup correction

The D=10 selection path o1() initializes register v13 to null, and the common Z0 block ends with iput-object v13, b0/y.l0. Thus D=10 row selection explicitly clears l0 after invoking the callback. This is distinct from M(), which does not clear l0. The -79 response's null path and state-based association must be analyzed against those different exit routes.

### 9.3. 0x2EE4 and menu-builder naming

The 0x2EE4 row is added by b0/l.t0(), using a Z/K object. Its callback dispatches to b0/l.A(K,true); in the normal branch A() sends outer 0x22 with the selected Z/N.a short, stores the Z/K object, and calls x(true). That can re-enter the D=10 target-action path if x() guards pass. The exact semantic label of that Z/K row is not inferred.

The “Bertukar” row is also created in b0/l.t0(). b0/l.O0() is not the menu builder; its body is unrelated countdown/housekeeping code. Keep the two method names separate in cross-document references.


## 10. Auditoría independiente del parámetro x(Z)

El escaneo global del original encuentra diez referencias directas a Lb0/l;->x(Z)V: nueve pasan true y una pasa false. La excepción es b0/l.h():35041: h() inicializa v6=0 en 33027 y no lo vuelve a escribir antes de esa llamada; el branch requiere b0/e.w==1 y un flag booleano activo, que limpia con v6=0 antes de invocar x(v6).

La llamada es alcanzable desde el update global: f0/a.smali:12563–12567 obtiene el controlador Lf0/a.a0:Lh0/k y llama virtualmente Lh0/k.h(). b0/l extiende h0/k y registra su instancia como controlador; cuando a0 contiene b0/l, la dispatch llega a b0/l.h().

En x(false), los dos usos de p1 son comprobaciones iniciales de b0/e.O() y P(). Ambas recorren b0/J.y y buscan entradas Z/X cuyo rectángulo contenga la posición del jugador; ambas exigen Z/X.e, mientras O exige Z/X.f=true y P exige Z/X.f=false. Si existe un trigger compatible y pasan las guardas de E0, se ejecuta su callback Z/X.G.j y x() retorna. Si no se ejecuta callback, x(false) continúa por el cuerpo compartido, por lo que las guardas comunes de objetivo y la posible ruta D=10 siguen siendo alcanzables.

El método w(target) llama x(true), no false. No debe usarse como evidencia del caller false. La rama false tampoco debe describirse como cleanup simple: es un predespacho de triggers rectangulares.

Call-sites exactos:
- true: b0/l.h():33527, 35370, 35586, 35824, 36206; b0/l.w():47899; b0/l.y():53907; b0/l.A():18887; Z/c.d():2888.
- false: b0/l.h():35041.

Los fragmentos y hashes para verificar esta auditoría están en research/evidence/section-07j/x-boolean-callers.md. El significado de negocio del flag de h() y de cada Z/X sigue abierto.


## 11. Outer -30/0x3F response association and list lifecycle

The inbound -30/0x3F parser does not echo or read a peer ID. Its response body begins with a signed count, followed by records of UTF label, UTF description and signed short action code. For each record it binds the callback object and the target field B to the **current global b0/e.I0**. By contrast, the inbound -79 metadata response binds its values to the primary controller's **l0**. These two responses therefore use different current-state references; neither parser compares a response correlation ID with the original request target.

The -30/0x3F parser also has no D=10 or l0 guard. For a positive count it clears i0 (the parallel action-code list), calls H.c(), but does not clear b0 (the visible callback list); H.c() only updates notice/loading state, and L0() recalculates layout. It then appends the new server callbacks to b0. For a non-positive signed count, it returns before clearing the lists.

The selection code in o1() computes localCount = b0.size - i0.size. This works for one response: local rows precede the server rows, and i0 contains the server action IDs. If a second positive /3F response is processed before selection/cleanup, b0 retains the earlier server rows while i0 is replaced by the new codes. Earlier server rows are then included in localCount; selecting one can assign its row index to target B rather than its original action short before callback 0x2B6B sends /30/0x40. This is a **conditional stale-list/misindexing risk in static code**, not an observed runtime defect; it requires repeated /3F responses before the D=10 list is cleared.

A delayed /3F response after D=10 selection is also not rejected by D/l0 state: the selection path clears b0, i0 and l0, but the parser still reads the current global I0, appends rows, sets I0.B, and calls L0(). This is another static late-response concern. Do not claim it occurs at runtime without packet timing evidence.

Evidence and exact line ranges are in research/evidence/section-24/d10-response-correlation.md.


## 12. Catálogo integrado de acciones locales de D=10

La lista local creada por t0() mezcla acciones que usan protocolos distintos. No inferir que comparten un mismo “invite” o respuesta solo porque aparecen en el mismo menú:

| Callback | Texto / condición observada | Paquete saliente |
|---|---|---|
| 0x7D3 | F0[0] = “Tantangan” | outer -59: byte 0, byte 3, int32 peerId |
| 0x7D4 | F0[3] = “Tambah teman” | outer -59: byte 0, byte 0xD0, int32 peerId |
| 0x2B68 | “Berteman” | outer -80: byte 1, int32 peerId |
| 0x2B69 | “Bertukar” | outer -86: byte 0, int32 peerId |
| 0x1AF37 | “Undang clan”, añadido bajo la condición de clan observada | outer -57: byte 0, int32 peerId |
| 0x2EE4 | fila local con objeto Z/K | outer 0x22 con el short Z/N.a, después x(true) |
| 0x2B6B | fila dinámica recibida por -30/0x3F | outer -30/0x40: int32 peerId + short actionId |

7D3/7D4 no tienen handler inbound -59 localizado en a0/a.n. M/a.V compara con -0x59 (decimal -89), no con -0x3B (-59); son outer IDs distintos.

El ciclo 1AF37/-57 es separado: el inbound -57 entrega texto + dos int32 a/b; 2EE2 envía /57/1 + esos dos valores y 2EE3 envía /57/2 + los mismos valores. El callback 2EE3 no hardcodea el primer int32 a 1: lo recupera de La/d.a, que fue poblado por el inbound.

El popup 2B1E/1AF2D-E-F también es separado: se asocia a y3 y a textos Q0 de muerte/respawn, no a D=10 ni a la invitación de clan.


## 13. D11 friends-list closure from the original Smali

Outer -80 is a distinct entity-backed friends-list protocol, not the state-14 outer -91 two-string list.

- Inbound -80 mode 0 replaces primary `c0`, reads an unsigned-byte count, then records: int32 entity ID; five signed shorts `e2,d2,g2,f2,h2`; UTF name `X`; boolean `b0/p.e`; UTF Power value wrapped as `"Power: " + value`. It calls `a1()` and `n1()`.
- `a1()` sets D=11; T() dispatches D11 to `c0(La0/b)`; the renderer reads `c0:Vector<b0/p>`. Empty label is `Tidak ada teman`, and the D11 tab is `Teman`.
- `p.e` is online status: mode 3 updates it by peer ID; `l(p)` displays Online/Offline and Power. Mode 2 removes the matching row.
- D10 `0x2B68` “Berteman” sends outer -80/1 + peer ID. D11 `0x1F42` Clear sends -80/2 + ID. D11 `0x1F41` Chat opens a text dialog; submit sends outer -72 with int32 peer ID + modified UTF message. D11 `0x1F44` queues outer 0x12 + int32 ID; its server semantics remain unknown.
- Listener presence changes callback routing: D11 callbacks have listener `b0/y` and go through `b0/y.e()`; listenerless `0x1F42` elsewhere goes through the built-in `Z/c.d()` switch to `b0/l.x(true)`.

Exact line ranges and hashes: `research/evidence/section-24/d11-friend-list-smali.md`.

## 14. Corrected `l0` cleanup boundary for outer -79

The earlier claim that `l0` has no null-write was incomplete, but the null-write is guarded rather than unconditional. In `b0/y.o1()`, `v13` is initialized to null at line 52447. The block that reaches the write at 52729 is entered only when:
- `m >= q0 - 10`;
- `n >= q0 - 10`;
- `k0 == 0`.

Within that guarded branch the method clears `u` and its temporary selection collections, then writes `v13` (still null on the non-exception path) to `l0`. The assignment of an object to `v13` occurs only in an exception path that rethrows. Therefore `o1()` **can** clear `l0` at this scroll/edge condition; it does not clear it after every input dispatch. `M()` itself still does not clear `l0`. The inbound -79 handler still discards the response int32, checks only current primary `c0.l0` for null, and has no D/request-ID comparison. The association remains mutable current-state association; a stale-target window is conditional, not a proven delayed-response race or runtime misassociation.

The three direct `N(I)` callers found by a full Smali scan are:
- `a0/a.n()` line 28630: D=13 after inbound -86/1;
- `b0/l.x()` line 51901: D=10 (literal `0xA`, not D=7);
- `Z/c.d()` line 2296: D=10.

The outer -86/subcommand-7 distinction remains: inbound /7 can call primary `M()` with `z` unchanged; local callback 0x1B5A sets `z=true` before outbound /7 and then calls `M()`. Only the former can reach the conditional /3 path when D=13, z=false and the v0 guard permits it.


## 15. Outer -91 state-14 selected-index request

The inbound outer -91 handler at `a0/a.smali:29323-29396` reads a signed-byte row count and two modified UTF strings per row, stores them in `b0/y.K[]` and `L[]`, then calls `g1()` (D=14) and `n1()`.

A repository-wide scan of the 580 original Smali files found exactly one outer -91 packet constructor: `b0/y.o1()`:
- `o1()` uses a packed-switch base of 7; D=14 maps to `:pswitch_6`.
- The D=14 branch sets `r1=true` and calls `M()` when its row-selection guard passes (b0/y.smali:54138-54155).
- A later `o1()` pass sends only when `r1` is set, local entity `L>0`, local entity `w!=14`, and scroll/edge guards `m>=q0-10`, `n>=q0-10`, `k0==0` pass.
- It constructs outer -91 (`LY/a(-0x5b)`), writes the selected `x0` index as one byte, and enqueues it (b0/y.smali:52439-52578).

This proves a selected-index response/request body, not the list's business purpose. The initial trigger that causes the server to send the two-column list remains unidentified. Do not label it as friends, enemies, contacts, rankings, or a quest list based on adjacent UI strings.

Evidence and SHA-256: `research/evidence/section-24/d14-list-selection-smali.md`.


## 16. D8 private-message inbox and direct-message flow

- `h1()` sets D=8; `P()` computes rows from `a0.size()+1`; `T()` maps D8 to `g0()`. Empty label: `Tidak ada pesan`; tab label: `Pesan`.
- Inbound outer 0x5C (92) reads senderName UTF + message UTF. Nonempty senderName adds peerID int32, five shorts and a signed byte, constructs the sender entity, then calls `F2.b(message,entity,flag)`. Empty senderName routes to E2 as a no-entity/system message.
- `F2.b` calls `Z/j.a(message,3,entity,flag)`; entity-backed type-3 messages are inserted at the head of global `b0/y.a0`, capped at 20. The per-entity `Z/j.a` history is a different vector, trimmed at >10 before append (steady-state maximum 11).
- Inbound outer 0x2C (44) reads peerID int32 + UTF, resolves the entity and calls `b0/e.m(message)`; this appends to that entity's `Z/j` history and does not itself add a global inbox row.
- D8 row zero toggles `o1` and logs `viewchat`; a selected message opens callbacks 1F41 Chat and 1F43 Berteman. Chat submission sends outer -72 [peerID:int32][modified UTF]; Berteman sends outer -80/1 [peerID].
- D11 also uses outer -72 for direct chat. No inbound -72 parser branch was found; do not pair 0x5C/0x2C as proven ACKs.

Evidence: `research/evidence/section-24/d8-private-message-inbox-smali.md`.


## 17. D4 Peta world-map viewer

- Main-menu `P[4]` comes from `Z/Y.X1`, whose first string is `Peta`. The D=0 input path reaches `z()`; when E=0, `z()` calls `f1()`.
- `f1()` guards `b0/J.q < 63` and `b0/y.O2`, sets D=4, takes P[4], and loads `/img/map{b0/J.w}.png` when the cached map ID differs. Resource bundles contain map0/map1/map2.
- If `Z/v.d(2)` is true, `f1()` adds `Z/Y.g2` (“Pergi ke titik berkedip di peta untuk pencarian”) to E2; if `Z/v.d(3)` is true, it sets the other map/tutorial flag.
- D4 renderer `h0()` draws `d2`, the player's map representation, and marker positions from static per-map arrays `I2/J2/K2`. Marker ID meanings remain unassigned.
- D4 close path releases `d2`, invalidates map cache `b0/J.x`, calls local graphics cleanup and `e1()`; `e1()` sets D=0.
- No packet constructor or network enqueue is present in f1(), h0(), e1() or the D4 close block. This proves only that opening/rendering/closing the map view is local; it does not identify packets that update map/location state elsewhere.

Evidence: `research/evidence/section-24/d4-world-map-smali.md`.


## 18. Outer -44 mode-2 secondary state 17

The `:pswitch_14` handler belongs to the outer -44 packed-switch entry (packed-switch base -0x2F plus index 3 = -44). In its mode-2 narrow-layout path, it creates `f0/a.d0`, calls `b0/y.d1()`, and initializes D=17, `n0=2`, E=0. This is not an outer -47 flow.

D17 renders `b0/e.x0` category arrays of `Z/l` records through `b0/y.p0()`, with page hints G5/H5 and page label F5. The D17 input slot calls `A()` on the selected item. When `j==0`, `k==0`, and `i!=0`, it creates the local label “Belajar dengan [formatted i] potential” (Z/Y.l4 + Y4), callback 0x0BBC. The callback calls `a0/b.g(3,itemDefinitionId)`, outer +6 with byte 3 and short item-definition ID.

The A() method's other generic actions (Beli dengan; Terima item) are guarded by other record flags or n0 modes 8/4 and should not be attributed to D17's n0=2 branch. The semantic category of the Z/l catalog and the server-side effect of +6/3 remain open.


## 19. Cross-state reconciliation: D8 inbox, D11 friends, D13 trade and D14 paired-string selector

These nearby controllers share `b0/y` and some generic callback/render code, but they are separate data models and must not be collapsed into one “peer list” or one transaction flow.

| State | Inbound family | Local collection/model | Confirmed user-facing role | Outbound action boundary |
|---:|---|---|---|---|
| D=8 | outer 0x5C; peer-history append 0x2C | `a0:Vector<b0/p>` plus per-peer `Z/j` history | Recent private-message inbox (“Pesan”) | Chat sends -72 [peerId:int32][modified UTF]; friend request callback sends -80/1 |
| D=11 | outer -80 modes 0/2/3 | `c0:Vector<b0/p>`, each wrapper points to `b0/e` | Friends (“Teman”), with name, online/offline and Power text | Row-menu Clear is listener-bound 0x1F42 → `b0/y.e()` → -80/2 + peerId; Chat → -72; “bergeser ke” → 0x12 + peerId |
| D=13 | outer -86, with shared peer metadata -79 | primary Give `d0`, Receive `e0`, shared peer object in `l0) | Trade/transfer panel | Offer -86/2; local ready -86/7; /4 handler exists but callback producer 0x1B59 was not found |
| D=14 | outer -91 | parallel `K[]/L[]` strings | Two-column server-fed selector; category unknown | selected row index as one signed byte under outer -91 |

### D11 correction: Clear is mode 2, not mode 0

The first version of `research/section-11-friend-list-and-relations.md` incorrectly stated that the D=11 Clear row action sends -80/mode 0. The evidence file `research/evidence/section-24/d11-friend-list-smali.md` and the central baseline §457.6 establish the actual route:

`o1()` builds callback 0x1F42 with listener `b0/y` → `Z/c.d()` prioritizes the listener → `b0/y.e(0x1F42, b0/p)` → `a0/b.C(2, peerId)` → outer -80 body `[mode 2][peerId:int32]`.

Inbound -80/mode 2 removes the matching `b0/p` from `c0`. Inbound mode 0 is the full-list replacement parser and is **not** the Clear request. The standalone section-11 report has been corrected accordingly (commit `b896f06323316ace9455151f7276401f4c4e6372`). The similarly numbered callback 0x1F42 constructed without a listener in `b0/l.s0()` has a different destination (`b0/l.x(true)`); callback IDs must always be interpreted with their constructor/listener context.

### D8/D11 relationship and non-equivalence

D8's global recent-message inbox is populated by entity-backed 0x5C notifications. Its per-peer history is appended through the 0x2C handler; this is not proven to be an ACK for outbound -72. D11's `c0` is a separate friend list updated by outer -80. The D8 “Make friend” action sends -80/1; D11 row-menu Clear sends -80/2. Neither request is optimistically applied to the local collection, and the inspected -80 parser has no inbound mode-1 branch.

### D14 isolation

D14 does not use `b0/p`, peer IDs or the friend/revenge labels. It replaces two parallel UTF arrays and sends only the selected index. The adjacent “Teman”, “Musuh” and “Tidak ada teman” localization strings are confirmed to belong to D11/D16, not D14.

References: `research/evidence/section-24/d8-private-message-inbox-smali.md`, `d11-friend-list-smali.md`, `d13-trade-ui-smali.md`, `d14-list-selection-smali.md`; full screen reports §§08, 11, 10 and central baseline §§454, 457–459.
