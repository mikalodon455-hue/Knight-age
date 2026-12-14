# Section 22 — Outer -99 revenge/enemy list (state D=16)

## Status and evidence boundary

**Status: COMPLETED for the client-side static scope below.** Source: original Chú Bé Rồng Online 2.5.0 APK, package `com.bluedragonss.boysss`, versionCode 292, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

This report follows the inbound outer -99 list through its record wrapper, collection, state initialization, renderer, selected-row detail, context actions and outbound serializers. It is static Smali analysis only. No runtime execution, live packet capture, server-side source inspection or APK modification was performed.

### Non-overlap boundaries

- Section 11 owns outer -80 / D=11 Friends. It mentions D=16 only to distinguish the separate `g0` collection.
- Section 15 owns outer -96 / D=15 ranking and explicitly excludes outer -99 / D=16.
- Section 17 owns D=20 and the local Enemies-menu handoff (outer -99 + subcommand byte 0), but excludes the D=16 list internals.
- Section 02 owns shared UI framework internals; Section 07 owns world-render/avatar internals. This report records only their direct contracts where needed.

## 1. Inbound outer -99 (0x9D), mode 0

In `a0/a.n(LY/a;)V`, the packed-switch table based at signed value `-0x63` maps its first entry to `:pswitch_2f`; therefore the branch is outer signed opcode **-99 (0x9D)**.

The branch:
1. Calls `b0/H.a()` before processing the mode.
2. Reads a signed byte mode.
3. Implements a list replacement only when mode == 0. Other mode values do not enter this mode-0 parser branch.
4. Clears `b0/y.g0` with `removeAllElements()`.
5. Reads an **unsigned byte** record count.
6. For each record, creates a new `b0/e` and reads, in order:
   - int32 player/entity ID → `b0/e.y`;
   - five signed shorts → `e2, d2, g2, f2, h2`;
   - modified UTF player name → `b0/e.X`;
   - modified UTF display text → `b0/p.a`;
   - boolean → `b0/p.e`.
7. Creates a `b0/p` wrapper, stores the `b0/e` reference in `b0/p.c`, stores the boolean in `b0/p.e`, and appends the wrapper to `g0`.
8. Calls `b0/y.Y0()` and then `b0/y.n1()`.

The list is therefore a **full replacement**, not a per-record append/update protocol. The count is unsigned here, unlike signed-byte counts found in other handlers.

No semantic names are assigned to the five appearance shorts in this section. The renderer consumes them through the shared portrait/resource path; the meaning of each short remains outside this scope.

## 2. Record model and ownership

### `b0/e` player/appearance record

Fields directly established by this flow:
- `y`: int32 player/entity ID, used by the action callbacks.
- `X`: player name, shown in the row and detail text.
- `e2, d2, g2, f2, h2`: five server-provided signed shorts. The D=16 renderer directly uses `d2` as a sprite selector when it is not -1; otherwise it follows the existing atlas path using `e2`. Other appearance handling is delegated to the shared avatar/resource pipeline and is not redefined here.

### `b0/p` list wrapper

- `c`: reference to the associated `b0/e`.
- `a`: server-provided UTF display string. It is not parsed as a number.
- `e`: server-provided boolean. The D=16 row renderer uses it to select text styling; the detail builder maps true to localized “Online” and false to localized “Offline”.
- Other wrapper fields are not given additional D=16 semantics by the traced paths.

The parser does not resolve a new world entity or add anything to the world entity collection. It creates a lightweight player/appearance record and a list wrapper.

## 3. State D=16 initialization and rendering

### Initializer `b0/y.Y0()`

The only direct call to `Y0()` found is the mode-0 outer -99 parser branch. It:
- sets `D=16`;
- resets shared panel geometry via `S0(0)`;
- sets row height `e=24`;
- initializes selected row `x0=-1` when `Lf0/a.u` is true, otherwise 0;
- sets row count `R=g0.size()`;
- computes scroll maximum `k=max(0, 24*R-r0)`;
- restores the saved scroll offset from `l[E]`, copies it to `h/i`, and clamps it to the legal range;
- clamps `x0` to at most `R-1` and resets `m/n`.

The parser then calls `n1()`, which positions/configures the shared list control. The generic controller mechanics are not re-documented here.

### Renderer `b0/y.T(La0/b;)V` → `a0(La0/b;)V`

The packed-switch in `T()` uses D as its state index; index 16 dispatches to `a0()`.

The D=16 renderer:
- clips to the list viewport and applies the current scroll offset;
- if `R==0`, draws localized `Z/Y.u5` (“No enemy”) and returns after restoring the canvas;
- iterates the visible rows in `g0`, treating each as `b0/p`;
- draws selected/unselected row backgrounds;
- draws the player portrait using the `b0/e` appearance fields through `h0/h.b()` or the existing atlas path;
- draws `b0/e.X` as the player name and `b0/p.a` as the supplied display text;
- selects the text style based on `b0/p.e`;
- restores clipping and invokes the shared scrollbar renderer.

The list renderer does not mutate `g0` or send a packet.

### Selected-row detail `b0/y.l(b0/p;)`

When a row is selected, the detail builder creates a local `m/b` text panel. It composes:
- the associated player name `p.c.X`;
- localized “Online” when `p.e==true`, otherwise localized “Offline”;
- localized “Power: ” followed by the raw `p.a` display string.

It stores the associated `b0/e` reference in `b0/y.q1` and clears the unrelated `T` reference. This is local display preparation; it does not resolve or fetch additional player data.

## 4. D=16 context menu and actions

The D=16 branch of the controller's periodic selection handler `b0/y.o1()` is reached after the common selection-confirmation timer expires. If the selected index is invalid or `g0` is empty, it does nothing.

For a valid selected row it:
1. stores the selected index in `p1`;
2. creates a two-item context menu using the selected `b0/p` wrapper as callback payload;
3. adds localized `Z/Y.k1` (“Revenge”) with callback ID **0x2710**;
4. adds localized `Z/Y.d1` (“Clear”) with callback ID **0x2711**;
5. displays the menu and prepares the selected-row detail through `l(p)`.

### Callback 0x2710 — Revenge

`b0/y.e(ILjava/lang/Object;)V`:
- casts the payload to `b0/p`;
- reads the associated `b0/e.y` ID;
- calls `a0/b.w((byte)1, playerId)`;
- then calls `b0/y.N()` for local UI/controller cleanup.

### Callback 0x2711 — Clear

The same callback bridge:
- casts the payload to `b0/p`;
- reads `b0/e.y`;
- calls `a0/b.w((byte)2, playerId)`;
- then calls `b0/H.c()` for the local menu/controller handoff.

Neither callback directly removes the wrapper from `g0`, changes `p.e`, or updates the player record. No optimistic local Revenge/Clear result is implemented in these callback branches.

## 5. Outbound outer -99 schemas

Serializer: `a0/b.w(BI)`.

It creates `LY/a` with signed message type **-99 (0x9D)**, writes the supplied subcommand as one byte, and writes the int32 player ID only when the subcommand is 1 or 2. It sends through the current `g0/b` connection wrapper and closes the message wrapper.

| Origin | Subcommand | Payload after outer type | Confirmed client meaning |
|---|---:|---|---|
| Section 17 D=20 → Enemies | 0 | byte 0 only | Open/request the Enemies list |
| D=16 callback 0x2710 | 1 | byte 1 + int32 selected player ID | UI action labelled Revenge |
| D=16 callback 0x2711 | 2 | byte 2 + int32 selected player ID | UI action labelled Clear |

The subcommand 0 request is documented at its D=20 menu origin in Section 17; it is included here only to show how the D=16 list is entered. The two D=16 actions use the selected entity ID, not the row index or display text.

## 6. Refresh, close and response limits

- The inbound mode-0 packet clears and repopulates `g0`, then reinitializes D=16. This is the only mode-specific inbound outer -99 list population path found in the central parser.
- The parser has no corresponding mode-1 or mode-2 branch that mutates/removes a selected row. No separate inbound response handler for those subcommands was identified in the inspected client.
- Revenge callback cleanup (`N()`) and Clear callback handoff (`b0/H.c()`) are local UI operations. They do not prove that the server accepted the request or that the list was refreshed.
- Closing D=16 through `b0/y.M()` returns to the local D=20 menu by calling `T0()`; this is the already-documented Section 17 navigation edge.
- No local file/SharedPreferences persistence for `g0` or these `b0/p` rows was found in the traced paths.

Do not infer that Revenge challenges, teleports, blocks or otherwise changes a player; do not infer that Clear removes a record remotely. The labels and outbound bytes are proven, but server authorization, acceptance, rejection, side effects and response timing are not visible in this APK.

## 7. Call graph

```text
inbound outer -99 / mode 0
  -> a0/a.n()
     -> clear b0/y.g0
     -> read unsigned count and player records
     -> b0/p wrappers (entity + display text + boolean)
     -> b0/y.Y0() [D=16, scroll/selection]
     -> b0/y.n1()

render:
  b0/y.T() [D=16] -> b0/y.a0()
     -> g0 rows / portrait / name / display text / boolean style
  selected row -> b0/y.l(p)
     -> local detail text: name + Online/Offline + Power

actions:
  b0/y.o1() [D=16] -> menu
     Revenge -> callback 0x2710 -> a0/b.w(1, playerId) -> b0/y.N()
     Clear   -> callback 0x2711 -> a0/b.w(2, playerId) -> b0/H.c()

close D=16:
  b0/y.M() -> b0/y.T0() [return to D=20]
```

## 8. Source evidence

| APK Smali path | Method / range (1-based lines) | Use |
|---|---:|---|
| `a0/a.smali` | `n(LY/a;)V`, 19239–41980 | Outer -99 dispatch, mode-0 parser and record creation |
| `b0/p.smali` | constructor, 27–45 | Wrapper fields and default initialization |
| `b0/y.smali` | `Y0()V`, 27602–27776 | D=16 initializer and scroll bounds |
| `b0/y.smali` | `T(La0/b;)V`, 16346–19927 | D=16 state dispatch |
| `b0/y.smali` | `a0(La0/b;)V`, 28777–29396 | D=16 row renderer and empty state |
| `b0/y.smali` | `l(Lb0/p;)V`, 47256–47470 | Selected-row detail text |
| `b0/y.smali` | `e(ILjava/lang/Object;)V`, 35423–40161 | Callbacks 0x2710/0x2711 |
| `b0/y.smali` | `o1()V`, 51892–55123 | D=16 selection/menu branch |
| `b0/y.smali` | `M()V`, 13022 onward | D=16 close/return routing |
| `a0/b.smali` | `w(BI)V`, 10091 onward | Outer -99 outbound serializer |
| `Z/S.smali`, `Z/Q.smali` | localization assignments | English labels Enemy, No enemy, Revenge, Clear, Online, Offline, Power |

**Result:** Section 22 closes the D=16 / outer -99 client UI and action path. All claims remain limited to the shipped client code; server-side outcomes are unresolved.
