# Section 09 — Player inventory, equipment, storage and item operations

Status: end-to-end static Smali reconstruction of the player-owned item subsystem. Source: original Chú Bé Rồng Online 2.5.0 APK, package com.bluedragonss.boysss, versionCode 292, SHA-256 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448. No APK modification, runtime execution, live packet capture or server-side inspection was performed.

## 1. Scope and boundary

This section covers the three player-owned item collections, their initial and incremental packet paths, item/option models, inventory UI, transfer/use/sale actions, player trade offers and the client-side consignment interface.

It does not re-document:
- generic UI framework internals (h0/g, Z/c, generic dialog/input widgets), reserved in Section 02;
- map drops, world entities, pickups or the world update loop (b0/l.g()), reserved in Section 07;
- item resource/cache loading internals. Only the item-template lookup contract is described;
- chat, login, character roster or account deletion.

The inventory arrays live on the player entity model b0/e, which is also used by world/gameplay code. That shared class is a boundary, not permission to rework the world update implementation. Section 07K independently documents one consumer of the bag: b0/l.g() checks b0/e.t0[] for category-6 items and can invoke b0/l.z() to send a separate item action. This report only records that dependency.

## 2. Authoritative client-side model

### 2.1 Three collections on b0/e

The fields are declared in b0/e.smali:

| Field | Role established from parser + UI |
|---|---|
| v0:[LZ/l; | Equipped items / equipment slots |
| t0:[LZ/l; | Player bag / carried inventory |
| u0:[LZ/l; | Chest/storage collection |

The distinction is supported by the inventory screen and its menu labels: an item selected from the chest can expose “Move to Equipment”; bag/equipment entries expose “Move to chest”. The UI also renders the equipment and bag together in one view while keeping the chest on a separate view.

The arrays are in-memory fields of the current player entity returned by b0/e.a0(); they are not independent persistent repositories.

### 2.2 Item instance and template

An item instance is Z/l:
- b points to its base template Z/q;
- a is an array of item option instances Z/o;
- f is used as the bag slot/index;
- g is the quantity/stack count;
- r is a derived value computed by b0/y.F(LZ/l;)I;
- e is a mutable boolean used by UI/trade code. Its complete semantic meaning is not proven, so it is not renamed as “locked” or “reserved” here.

Other fields on `Z/l` are used by market/listing and UI flows; their full semantics are not inferred from names alone. Two cross-context fields now have a narrower, evidence-backed map:

- `i:J` is a 64-bit auxiliary value. In the 580-file original Smali tree, the only writer found is the outer -44/mode-6 parser (`a0/a.smali:23450`), which reads a long. The shared `b0/y.A()` builder reads it when `j==0` and `k==0` to format a localized “Belajar dengan … potential” option. The outer -44/mode-2 D17 path does not populate it; see `research/secondary-state17-paginated-item-panel.md`. Its domain meaning remains unknown.
- `y:String` is an auxiliary UTF field. Outer -44/mode 2 populates it (`a0/a.smali:23898`), and the D17 renderer draws it as text (`b0/y.p0()`). The nearby comparison with the local player's name discards the `equals()` result, so no owner/highlight behavior is established. A separate pre-dispatch branch in `M/a.V()` for outer signed -100 also writes `Z/l.y` (`:pswitch_8`, packed-switch base -0x67). This second producer does not establish a semantic label such as seller, owner or player name.

The template Z/q contains:
- a:S: template/item ID;
- b:B: item category/type used by client guards;
- c:B: secondary type;
- d/e:String: template text fields;
- f/g:S: numeric template properties; g is used in equipment-derived stat calculations;
- h:Z: stackability flag;
- i:I: additional template integer.

Z/r.a(short) looks up a template in the static Hashtable Z/r.a. The item catalog is populated by the existing resource path; its loading/cache implementation is outside this section.

An option instance Z/o stores an integer value in a and a definition pointer in c:Z/p. The option parser a0/a.u(LY/a;)LZ/o; reads a signed short option ID followed by an int value, then resolves the definition from b0/l.k[]. Option IDs 0x16 and 0x17 are normalized to definition indices 6 and 7 and their values are multiplied by 1000. Z/p holds the option definition metadata, including its display string.

The item predicate Z/l.b() is a category guard, not a generic “usable” flag. It returns true for negative categories, categories at or above 6, and the explicit categories 0x20, 0x23, 0x0B and 0x17. The inventory UI uses this predicate to choose between two different “Use” action paths.

## 3. Initial population: outer message -30

The central inbound dispatcher is a0/a.n(LY/a;)V. Its packed-switch branch for outer message -30 calls a0/a.k(LY/a;)V. The first payload byte in k() is an inner subcommand.

The item-related subcommands are:

| Outer message | Inner subcommand | Destination |
|---|---:|---|
| -30 | 0 | b0/e.v0[] equipment |
| -30 | 2 | b0/e.t0[] bag |
| -30 | 19 | b0/e.u0[] chest |

For each collection, the parser reads an unsigned-byte entry count and creates a new Z/l[]. Empty entries are represented by item ID -1. A non-empty record resolves the item template through Z/r.a(short), reads the quantity as an int, consumes two UTF strings, and reads the option count followed by option records through a0/a.u(). The bag record additionally carries a byte slot/index stored in Z/l.f.

### 3.1 Equipment initialization (subcommand 0)

Before filling v0[], the parser resets equipment-derived baseline values through b0/e.x0() and b0/e.y0(). It then creates the equipment array and resolves each item. For qualifying template categories, template q.g contributes to the derived player values held in b0/e.g2 and b0/e.f2.

### 3.2 Bag initialization (subcommand 2)

The parser fills t0[], stores the server-provided slot index in Z/l.f, and computes Z/l.r through b0/y.F(item). It also maintains the derived counter b0/l.t1 for category-6 entries and sets special flags for template IDs 0xC2 and 0xC1. These counters/flags are client-side derivatives; the item array remains the primary item state.

### 3.3 Chest initialization (subcommand 19)

The parser fills u0[] and updates the UI-side non-empty chest count b0/y.Q. After parsing, it calls b0/e.p().

#### Chest normalization helper: b0/e.p()V

This helper walks u0[]. For entries whose template has q.h == true, it searches for another entry with the same template, adds the quantities, and clears the duplicate slot. It then compacts remaining non-null entries toward the front of the array and updates their Z/l.f indices. It is a client-side stack merge/slot compaction pass.

The observed call site is the initial chest parse. No other direct call to b0/e.p() was found in the scanned Smali, so do not assume every later incremental chest update runs the same normalization pass.

## 4. Incremental item updates

The same dispatcher a0/a.n() has separate outer-message branches for each collection:

| Outer message | Handler branch | Collection |
|---|---|---|
| -37 | :pswitch_10 | v0[] equipment |
| -36 | :pswitch_f | t0[] bag |
| -35 | :pswitch_e | u0[] chest |
| -34 | :pswitch_d | Market/listing records, not one of the three player arrays |

### 4.1 Equipment update (-37)

The handler reads a mode byte. Mode 0 reads an equipment-derived short, resets the appropriate baseline values, reads a count, and replaces v0[] with a newly parsed array of item instances/options. The parser recalculates the equipment-derived fields while walking the new entries. No partial-slot update mode was identified in this branch.

### 4.2 Bag update (-36)

Mode 0 replaces t0[] from a full list. The record includes template ID, quantity, two consumed UTF fields, slot/index byte, and options. The handler resets and rebuilds the category-6 counter and the special 0xC2/0xC1 flags while reading the new list.

Mode 2 reads a slot/index byte and an int quantity, then updates the matching bag entry. If the new quantity is zero, the slot is cleared. The handler adjusts the category-6 counter when the affected item belongs to that category and updates the special-item flags where applicable.

### 4.3 Chest update (-35)

Mode 0 replaces u0[] from a full item list and resets/rebuilds b0/y.Q.

Mode 1 reads a byte-backed state value into the chest-open/availability flag b0/e.w0 and refreshes the chest UI through b0/y.W0() and b0/y.n1().

Mode 2 reads a slot/index byte and an int quantity. It updates that chest entry and clears it when quantity becomes zero. This branch is separate from the full-list stack merge helper described above.

### 4.4 Adjacent message -34

The -34 branch operates on market/listing data (including Z/u records and market UI state), not on v0[], t0[] or u0[]. It is documented here only to prevent the common opcode-boundary mistake of treating every item-shaped packet as a personal inventory update. The market feed and consignment actions are summarized separately below.

## 5. Equipment-derived state and cleanup helpers

- b0/e.x0() and b0/e.y0() set baseline values for g2 and f2 according to the player type/class field z. They are called around equipment replacement; they do not themselves parse items.
- b0/e.B0() scans v0[] for equipped templates in categories 0x18 and 0x17. It updates several derived boolean/short flags and, where applicable, related player movement/animation state. It is an equipment consumer, not an inventory parser.
- b0/e.C0(IIII) updates four player stat/display fields when supplied non-negative values; the inventory UI calls it while refreshing selected item/stat presentation.

### 5.1 Item-to-avatar appearance handoff (Section 07L-A cross-reference)

A later cross-check with the entity renderer found a concrete visual dependency that belongs at the boundary of this item model:

- The selected item reference b0/y.T is read by three b0/y paths (around Smali lines 6280–6311, 70900–70930 and 81220–81250). Each path passes the item's Z/l.u, Z/l.v, Z/l.w and Z/l.x fields, in that order, to the current player entity's b0/e.C0(IIII).
- b0/e.C0 copies non-sentinel values (anything other than -1) into b0/e.e2, g2, f2 and h2, respectively. A -1 input leaves the corresponding current field unchanged.
- The item parser paths in a0/a.n(LY/a;)V and M/a.V(LY/a;)V populate Z/l.u/v/w/x from four consecutive signed-short values when the preceding marker byte equals 1. Z/l initializes all four fields to -1. The four values are retained as neutral appearance/configuration indices; this report does not assign individual semantic names to them.
- Section 07L-A documents the downstream consumer: b0/e.e0() uses e2/f2/g2 to select body/atlas layers and uses h2 for an optional extra part, requesting it with opcode -63 if its descriptor is not yet available. See [Section 07L-A — entity renderer](section-07l-a-entity-renderer-b0-e-c0.md).

This is a cross-system handoff, not a second inventory implementation: Section 09 owns the item record and the values carried by Z/l; Section 07L-A owns how the player renderer consumes the four mapped fields.
- b0/e.v() is a cleanup helper: it clears a related temporary reference, removes category-8 items from t0[], and calls Z/z.k1(). Its call is in a separate inbound/resource-related path; it is not a general “discard item” operation.
- b0/e.w() creates/copies an entity representation and copies the equipment array. Its callers are in entity/preview paths; it is a cross-boundary consumer, not a second player inventory store.

## 6. Inventory UI and selection

The principal inventory UI controller is b0/y.

- b0/y.u() builds the inventory/chest context menus. It uses u0[] for the chest view and combines the equipment and bag collections for the player view. It creates actions such as “Move to Equipment”, “Move to chest”, “Use” and “Remove”.
- b0/y.x() builds context actions for the currently selected item and distinguishes bag/equipment contexts. It can expose “Use for disciple” when the relevant player-state flag is enabled.
- b0/y.o1() handles another item-selection/context-menu path and creates the item action menu for the selected slot.
- b0/y.m(LZ/l;)V renders item detail text from the template/options and selected instance.
- b0/y.F(LZ/l;)I derives the numeric item value used for the instance's r field.
- b0/y.g(x,y,array), h(x,y) and i(x,y,array) translate screen coordinates into collection indices and determine whether a selected cell maps to a non-null entry. These helpers are used by the click/action handlers; they do not mutate inventory contents.

The generic rendering/layout classes are intentionally treated as dependencies.

## 7. Player item actions and outgoing payloads

The callback is b0/y.e(int,Object). The serializers are methods on a0/b; they construct client packets and pass them to the selected connection wrapper g0/b.j(message).

### 7.1 Transfers between equipment, bag and chest

The inventory UI creates these menu actions:

| UI action ID | Visible action | Serializer | Payload after outer ID |
|---:|---|---|---|
| 0x3e8 | Move to Equipment (from chest view) | a0/b.L(BB) | byte subcommand 0, byte slot/index |
| 0x3e9 | Move to chest (bag context) | a0/b.L(BB) | byte subcommand 1, byte slot/index |
| 0x3ea | Move to chest (equipment context) | a0/b.L(BB) | byte subcommand 3, byte slot/index |

a0/b.L sends outer message -40. The menu/callback proves the UI intention and the exact client payload; it does not prove how the server validates or commits the transfer.

### 7.2 Use and other context-dependent item actions

The same UI callback uses additional command paths:
- Action ID 0x7d0 (“Use” for items whose Z/l.b() predicate is true) sends outer -40 with subcommand 4 and a selected index.
- Action ID 0x7d1 (“Use” for the other predicate branch) sends outer -43 through a0/b.K0(BBBS), with subcommand 0, a category-dependent flag, the selected index and a trailing byte value.
- Action ID 0x7d2 is a context-specific “Move to Equipment” action and uses outer -40 subcommand 5.
- Action ID 0x7d3 is a context-specific “Remove” action and uses outer -43.
- Action ID 0x7d4 passes a structured Z/n selection through outer -43; its full business meaning is not established.
- Action ID 0x7d5 is the “Use for disciple” path and uses outer -40 subcommand 6.
- Action ID 0x7d6 is another context-specific “Remove” path and uses outer -40 subcommand 7.
- Chest context actions 0x7da (“Use”) and 0x7db (“Remove”) use outer -43 with different subcommand/slot arguments.

a0/b.K0(BBBS) serializes three bytes and writes a short only when its third byte is -1. It suppresses the send entirely when the player state b0/e.w == 14. This is a client guard; it does not establish server acceptance.

The UI label “Remove” is not enough to conclude that an item is permanently discarded. No dedicated, unambiguous discard opcode or local permanent-delete implementation was established. Treat these as server-directed remove actions with unresolved server semantics.

### 7.3 Sale to a shop/NPC

The UI has a visible “Sale” action (event 0xbba). The callback computes whether the selected item belongs to the equipment collection or the other player-item collection, resolves its slot/index, and calls a0/b.o0(BBS).

o0 sends outer message 7 with three fields: byte subcommand, byte source/context flag, and short item slot/index. The 0xbba path uses subcommand 0. A related 0xbbb callback uses subcommand 1 with values from a Z/n dialog result. These are client sale requests; there is no server source or runtime response here to prove the sale price, item removal timing, or whether the server accepts the transaction.

### 7.4 Market purchase and consignment

The market UI is a distinct item-listing subsystem, not the same as the player's u0[] chest:
- b0/y.A() builds “Buy with” options and consignment actions.
- The visible consignment labels include “Consign by gold”, “Consign by gem”, “Cancel consign”, “Get money” and “Up top”.
- The visible buy actions distinguish gold and gem price fields on the market item.
- The secondary outer -44/mode-2 D17 catalog reuses `b0/y.A()` with `n0=2`: callbacks `0x2720/0x2721` call the same outer -100/subcommand-3 serializer with `Z/l.d` plus currency selector 0/1 and `j/k` amount; its conditional “Receive Free” callback `0x0BB8` sends outer +6/mode 0 with the template ID. The D17 parser does not populate `Z/l.i`, so the separate “Learn with potential” callback `0x0BBC` is not reachable from fresh D17 records. Full D17 parser and reachability trace: `research/secondary-state17-paginated-item-panel.md`.
- Outgoing market commands use a0/b.U(BIBII), outer message -100. The serializer supports subcommands 0–5 with different field layouts: subcommand 0 writes a short item ID, byte currency/type, int price and int quantity; subcommands 1, 2 and 5 write a short item ID; subcommand 3 writes short item ID, byte currency/type and int price; subcommand 4 writes two bytes.
- The incoming outer message -34 branch parses market/listing records. It is separate from the -35/-36/-37 personal collection updates.
- The pre-dispatch helper `M/a.V()` also handles signed outer -100 (`:pswitch_8`, packed-switch base -0x67): it replaces a category in the shared `b0/e.x0` `Z/l` arrays, sets the heading “What do you want to buy?”, and refreshes the primary/secondary catalog controllers. This is a catalog refresh path, not proven to be an ACK for any particular -100/subcommand-3 request; see `research/secondary-state17-paginated-item-panel.md` for the full parser/action boundary.

The menu labels let us describe the client-side intent, but not remote escrow, fee, payment, refund or settlement rules. Those remain server-side unknowns.

## 8. Player-to-player trade integration

Trade uses a temporary offer model in b0/y, not the three main player arrays:
- d0 holds the local side's offered item instances;
- e0 holds the other side's received item instances;
- w is a displayed trade amount/state field.

When a quantity dialog is submitted for an item offer, b0/y.b(String,String) parses the number, requires it to be positive and no greater than the selected item's g quantity, marks the original item instance's boolean e, creates a separate Z/l offer object carrying the template, selected quantity, slot/index and option array, adds it to d0, then calls a0/b.R(2, ..., slot, quantity).

a0/b.R(BIBI) sends outer message -86:
- subcommands 0 and 1 write an int;
- subcommand 2 writes a byte item slot/index and an int quantity;
- subcommand 4 writes a byte;
- other subcommands do not write those optional fields in this serializer.

The incoming outer -86 handler has relevant modes:
- mode 0 reads an int and delegates to b0/l.O(int);
- mode 1 reads a player/entity ID, resolves it, opens the trade UI for that entity, and sends a0/b.N(id) (outer -79 with an int);
- mode 2 reads an item index and removes the corresponding local offer from d0;
- mode 6 clears/rebuilds the remote offer list e0, reading the other side's ID and item records (template ID, quantity and option list), then updates the displayed amount/state.

This proves the client-side offer preparation, request payload and remote-offer display path. It does not prove the final server-side transfer, acceptance rules, atomicity, rollback or persistence. The temporary d0/e0 lists must not be mistaken for the authoritative bag/equipment/chest arrays.

## 9. State, refresh, validation and persistence

### 9.1 State update model

The normal authoritative client state path is server-driven:
1. full initial arrays arrive through -30 inner subcommands 0/2/19;
2. later server messages replace or incrementally update arrays through -37/-36/-35;
3. the UI reads the current arrays and builds the corresponding screen;
4. item actions send requests; the client generally waits for server-directed state updates rather than committing a permanent inventory mutation locally.

Trade is the exception in that it creates temporary local offer objects for display while awaiting the remote trade flow.

### 9.2 Validation and error handling

- Quantity-entry paths parse user input and reject invalid/non-positive values; the trade-offer path also rejects values above the selected stack quantity.
- Item-use action selection depends on Z/l.b(), so different template categories take different packet paths even though the UI label can be the same.
- K0() blocks sending when player state w == 14.
- Packet parsers use DataInputStream reads inside try/catch/finally-style message handling and close the LY/a wrapper. Exceptions are printed/caught in the client; this is not evidence of packet retry or recovery.
- No client-side ACK/retry/delivery guarantee was identified for item actions.

### 9.3 Persistence

No SharedPreferences/file/database persistence for the personal v0[], t0[] or u0[] collections was found in the traced item paths. They are populated from server packets and held in the in-memory player entity. Item template resources may be cached by the separate resource subsystem, but that is not persistence of the player's owned quantities or slots.

## 10. Consolidated call and packet graph

Incoming -30
  -> a0/a.n()
     -> a0/a.k()
        -> inner 0  -> b0/e.v0[] equipment
        -> inner 2  -> b0/e.t0[] bag
        -> inner 19 -> b0/e.u0[] chest -> b0/e.p() stack merge/compact

Incoming -37 -> b0/e.v0[] full equipment replacement
Incoming -36 -> b0/e.t0[] full bag / slot quantity update
Incoming -35 -> b0/e.u0[] full chest / state / quantity update
Incoming -34 -> market/listing records (separate subsystem)

b0/y UI
  -> u()/x()/o1()/m() -> inventory views, selection and item detail
  -> e() -> action callback
     -> -40 -> transfers / use / context item actions
     -> -43 -> category-specific use/remove/structured item action
     -> 7   -> sale request
  -> A() + b() -> market menu and consignment dialogs
     -> -100 -> market/consignment request
  -> b() trade quantity dialog
     -> -86 -> local offer request
        -> incoming -86 -> local removal / remote offer list
           -> -79 -> trade follow-up request

Section 07K boundary:
b0/l.g() reads b0/e.t0[] for category-6 item availability;
b0/l.z() sends its own -43 request. This is a consumer of the bag,
not a second inventory implementation.

## 11. Confirmed facts vs unresolved semantics

### Confirmed from client Smali
1. The player entity owns three distinct item arrays: equipment v0[], bag t0[], chest u0[].
2. The initial -30 message uses inner subcommands 0, 2 and 19 for those arrays.
3. Later outer messages -37, -36 and -35 update equipment, bag and chest respectively; -34 is a separate market/listing path.
4. Item records resolve a Z/q template and can carry quantity, slot index and option instances.
5. The initial chest parse merges stackable duplicates and compacts slots.
6. The UI offers equipment/chest transfers, item use, remove and sale actions.
7. The client has a separate player-trade offer list and a market/consignment interface.
8. The personal item arrays are held in memory; no local persistence path was found in the scanned subsystem.

### Unresolved / not claimed
1. Server-side validation, authorization and transaction atomicity for transfers, use, sale, consignment and trade.
2. Exact business semantics for every numeric subcommand of -40, -43, -86 and -100.
3. Whether a UI “Remove” action discards an item, removes it from a temporary context, or performs another server-side operation.
4. Sale price calculation, currency debit/credit, listing fees, escrow, refunds and settlement.
5. Final player-trade commit/rollback behavior and the authoritative server response that applies ownership changes.
6. Meaning of every auxiliary field on Z/l and Z/q; fields not directly supported by the traced reads/writes remain unnamed.
7. Behavior when a packet references an unknown/missing item template, malformed option record or out-of-range slot. Static code shows exception handling but no complete protocol recovery contract.

Evidence is the shipped client Smali only. Packet layouts above are the bytes constructed/read by this client; they are not a server implementation specification.
