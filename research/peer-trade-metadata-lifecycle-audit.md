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

The complete field-reference audit reported no explicit null assignment to `b0/y.l0`; `b0/y.M()` does not clear it. Thus the previous target reference can remain readable after a panel closes. If another UI context replaces `l0` before an inbound -79 response is processed, this handler has no visible ID/D guard to reject an association with the then-current target.

This is a **static association limitation**, not proof that a late response, race, or incorrect UI update occurs at runtime. No runtime packet timing was tested.

## 3. D=13 trade lifecycle and the shared close method

The trade invitation and panel remain distinct stages:

1. Inbound -86/subcommand 0 reads peer ID and opens the “wants to trade” prompt.
2. Yes callback `0x2B6A` sends outbound -86/subcommand 1 plus peer ID.
3. Inbound -86/subcommand 1 resolves the peer, calls `c1(peer)`, initializes D=13, then sends -79/peer ID.
4. D=13 presents Inventory/Give/Receive. Wide layout creates a secondary controller for Receive; narrow layout uses the primary path.
5. Outbound -86/subcommand 2 adds an offered item (slot byte + quantity int32); subcommand 4 removes an offered slot (byte); subcommand 7 is the local final/ready action.
6. Inbound -86/subcommand 2 removes a matching list record; subcommand 6 rebuilds the received-item pane(s); inbound subcommand 7 performs the close/refresh path.

The meaning of the server-side transaction/commit and whether subcommand 7 means ready, lock, or final confirmation remain unknown.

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

1. Reconstruct D=10 end-to-end: all entry callers, renderer/input branches, exit paths and callback dispatch.
2. Follow outer -30 from the D=10 target-action flow, including its response handler and any relation to events created by `t0()` (especially `0x2EE4`).
3. Reconcile all D=10 callers with the target reference `l0`, including whether any context replaces it before a -79 response.
4. Keep server-side trade validation, finalization, and actual transaction outcome explicitly unknown until server evidence exists.
5. Runtime-test only if a suitable test environment is available; do not convert the static conditional /7→M()→/3 path into a claimed observed runtime behavior.

## 7. Evidence boundaries

- The D=13 UI, outer -86 schemas, renderer use of `m/W0`, and the -79 receive branch are documented in the current research corpus.
- The exact three-call-site count, line references, D=10 setup order, and /7→M() ordering are from IA_Buenita's stated global Smali audit in PR #1 comment 7689605108.
- This note does not contain raw Smali excerpts. The current research branch contains the analysis documents, while the original decoded Smali is packaged in the GitHub Actions artifact; exact source blocks should be retained in a shared evidence directory when available.
