# Section 14 — Skill catalog actions, shortcut-slot management and V2/W2 lifecycle

Status: end-to-end client-side reconstruction of the skill detail menu, Learn/Upgrade/shortcut actions, the two ten-entry slot arrays, their packet serialization, inbound refresh paths and the slot-bar renderer/layout dependency. This complements rather than repeats the skill catalog/versioning and cooldown documentation already present in sections 307–309, 385, 409/434 and 431–449.

Source APK: Chú Bé Rồng Online 2.5.0, package com.bluedragonss.boysss, versionCode 292, SHA-256 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448. Static Smali only. No runtime execution, server inspection, live packet capture or APK modification was performed.

## 1. Scope and boundaries

This section covers:
- the skill-detail action menu built by b0/y.B();
- event IDs 0x232a, 0x232b and 0x232c and their callbacks;
- the slot picker and its 0x2b70 / 0x2b71 callbacks;
- b0/l.V2 and b0/l.W2, their population and layout;
- D0/E0 and the outer -113 serializer / inbound parser;
- the skill-record insertion helper a0/a.B(LZ/K;)V;
- the V2/W2 portion of b0/l.m0() that renders the shortcut bar, plus F0() layout calculations.

Explicit exclusions:
- NRskill / Z/N / Z/K catalog parsing and versioning already covered in section 308;
- the detailed skill replacement/update parser and cooldown/ficha semantics already covered in sections 307 and 309;
- combat activation, hotkey dispatch, world update and cooldown/animation internals covered by section 07 and the related 431–449 reports;
- the remainder of b0/l.m0() (unrelated world overlays and panels), which remains in IA_Buenita's 07L-N scope; in particular, the separate m2/n2/t1 HUD stripe is inventory-derived (b0/e.t0 and item-category/ID fields), not V2/W2 skill-slot management;
- generic menu/touch framework internals.

## 2. Skill-detail menu and action availability

The menu path is:
  b0/y.z() when E == 2
    -> b0/y.B()
       -> selected catalog row in b0/e.k0.c
       -> b0/e.F(N) lookup in learned-record collection m0
       -> create Z/c action items
       -> b0/t displays the menu

b0/y.B() returns when x0 < 0. For the skill-catalog portion, x0 is translated to catalog index x0 - 6 and used to read a Z/N definition from b0/e.k0.c. The selected definition N is then matched against the learned records by b0/e.F(N), which scans b0/e.m0 and compares the parent definition ID N.a.

The action menu depends on that lookup and the current level:

| State | Menu item(s) created | Event |
|---|---|---:|
| No learned Z/K record found | Learn, using N.h[0] | 0x232c |
| Learned record exists and K.c != N.c | Upgrade, using N.h[K.c]; Add Shortcut, using N | 0x232a / 0x232b |
| Learned record exists and K.c == N.c | Add Shortcut; Close | 0x232b / generic close |

Thus the shortcut action is only offered for a skill that already has a learned record. An unlearned skill receives the Learn information action, not a slot assignment menu.

A guard also blocks this detail action path when the player entity's w field equals 14; the method displays the existing localized message and returns. The catalog data and level definitions themselves remain the responsibility of section 308.

## 3. Learn and Upgrade callbacks are information-only

The b0/y.e(int,Object) callback handles 0x232a and 0x232c.

### 3.1 Upgrade — 0x232a

The callback receives a Z/K level record and checks its parent Z/N through N.a(). N.a() is a narrow predicate: it returns true only when N.e == 4.

- If N.a() is true, the callback displays localized Z/Y.b, whose text directs the player to Whis (Beerus Planet) to upgrade the skill after reaching maximum proficiency.
- Otherwise it builds and displays an informational string from Z/Y.I4, the selected K.d value, Z/Y.J4, K.l and Z/Y.K4. The text describes free upgrading with potential points and buying a recipe from Uron to learn more quickly.

The branch calls the local message/toast helper. It does not create a LY/a packet, call a0/b, mutate m0/n0, alter V2/W2, or invoke a skill-purchase method.

### 3.2 Learn — 0x232c

The callback likewise receives a Z/K record and checks its parent N.a().

- If true, it displays localized Z/Y.a, directing the player to Whis (Beerus Planet) to learn the skill.
- Otherwise it displays the potential-points / Uron-recipe information assembled from the same localized strings and fields.

This branch also ends in the local message helper. It does not send a learning request or modify the learned-skill collections.

### 3.3 Network conclusion for Learn/Upgrade

No direct client request for learning or upgrading is emitted by either menu callback. The menu labels are real, but these callbacks are guidance/information actions, not purchase or learn transactions.

The related outer -30 subcommand 0x3e parser is inbound skill-state handling and is already documented in section 307. No direct outbound serializer for outer -30 / subcommand 0x3e was found in the decoded Smali. The actual recipe purchase/use flow referenced by the Uron text may be implemented in a separate NPC/item path; that separate flow is not established by this skill-detail menu and is not re-documented here.

Do not infer that the client cannot learn or upgrade skills by any means. The proven statement is narrower: **the Learn and Upgrade items in this particular catalog menu do not themselves send a learn/upgrade request.**

### 3.4 Distinction from the secondary state-17 item panel

The separate secondary panel created by outer -44/mode 2 is documented in `research/secondary-state17-paginated-item-panel.md` and baseline §453.7. The shared `b0/y.A()` builder contains a “Belajar dengan [value] potential” callback branch (`0x0BBC`) that can send outer +6/mode 3 when its guard is met. The D17 mode-2 parser does not populate the required `Z/l.i` long, so fresh D17 records leave it zero and do not satisfy that guard. The only writer found is outer -44/mode 6, which populates the primary D=1 path; a nonzero server-supplied value there is the statically supported candidate context for the option. The callback's existence must not be described as a visible D17 action. This remains a different callback path from the information-only Learn/Upgrade callbacks `0x232C` and `0x232A` covered here; neither menu's semantics should be generalized to the other.

## 4. Add Shortcut — slot-picker construction

Event 0x232b receives a Z/N definition. The callback resolves its current learned Z/K through b0/e.F(N), then builds a second menu containing slot destinations.

The branch checks Lf0/a.u:
- If true, it reads b0/l.W2, creates ten destinations, labels them with the localized “in slot” text plus positions 1–10, and assigns event ID 0x2b70.
- If false, it reads b0/l.V2, creates five visible destinations, uses the first five entries of the shortcut-label array, and assigns event ID 0x2b71.

MainActivity.onCreate assigns Lf0/a.u = true. A whole-tree search found no other write to that field. Therefore the normal initialized path in this APK uses W2 and exposes ten slot destinations. The V2/five-visible-position branch is retained as an alternate code path but is not selected by the observed MainActivity initialization.

When a slot is already occupied, the menu item receives Z/c.a = true. b0/t uses that flag to draw the item in a different text style. The 0x2b70/0x2b71 dispatch does not test that flag as an eligibility guard; the occupied destination can still be selected and overwritten.

## 5. Slot assignment callbacks and duplicate handling

The slot-picker items use Z/c's internal default dispatch (their constructor has no Z/i listener). Z/c.d() handles the two event IDs:

### 5.1 Event 0x2b70 — W2

The payload is an Object[] containing:
1. the selected learned Z/K object;
2. the slot index encoded as a decimal String.

The callback parses the String with Integer.parseInt(), scans all b0/l.W2 positions, clears every entry that is the same Z/K object by reference, writes the selected object into the requested index, and calls b0/l.E0().

### 5.2 Event 0x2b71 — V2

The callback performs the same operation against b0/l.V2 and calls b0/l.D0().

### 5.3 Assignment semantics and limits

- The selected skill is first removed from every slot in the target array, then placed at the chosen index. This prevents the same object from occupying multiple positions within that one array.
- The other array is not scanned or cleared. This code does not enforce uniqueness across V2 and W2.
- The destination's previous object is overwritten. The callback does not perform an additional sweep for that displaced object.
- The slot index is generated by the menu loop; the callback itself uses parseInt() and array access without an explicit bounds check.
- The local array is mutated before the network serializer is called. There is no local rollback path if sending fails.

## 6. V2/W2 population and skill-record ownership

Both b0/l.V2 and b0/l.W2 are initialized as ten-element Z/K arrays.

### 6.1 Outer -30 / subcommand 0x3d resource parser

a0/a.n() routes outer -30 to a0/a.k(). Its subcommand 0x3d branch reads:
1. a UTF resource key;
2. an int byte-array length;
3. that many bytes into a newly allocated array.

A zero length is converted to null. The resource key selects the destination:
- KSkill -> b0/l.a0([B), replacing V2;
- OSkill -> b0/l.b0([B), replacing W2;
- CSkill -> b0/l.Z([B), setting the current selected skill p0.

For non-null KSkill/OSkill data, a0/b0 scans the learned collection b0/e.n0 for each byte and matches it against Z/K.a.N.a (the skill-definition byte ID). A matching record is placed at that slot; an unmatched byte leaves the new slot null. The methods do not parse a separate numeric level from these slot bytes.

If the resource data is null, a0/b0 fills the first available positions from b0/e.n0, up to ten entries, then immediately calls D0/E0 to send the default layout back through outer -113.

The parser uses DataInputStream.read(byte[]) once and discards its returned byte count; it does not loop with readFully(). It also does not validate the supplied length against the ten-slot destination size before mapping. Truncated or oversized resource payloads are therefore not robustly handled in this client path.

### 6.2 CSkill and active selection

b0/l.Z([B) is separate from slot assignment:
- for a non-empty array, it searches n0 for the skill whose N.a equals the first byte and assigns that Z/K to b0/e.p0 when found;
- for null/empty data, it chooses the first n0 record if one exists;
- if p0 is non-null, it sends the selected parent ID through a0/b.r0(int).

a0/b.r0(int) creates outer opcode 0x22 and writes the supplied ID as a short. This is active-skill selection synchronization, not the Learn/Upgrade action and not the ten-byte slot layout packet.

### 6.3 Skill record insertion: a0/a.B(Z/K)

The shared insertion helper a0/a.B(Z/K) establishes the collections used by the menu and slot defaults:
- if p0 is null, it sets p0 to the incoming K; if p0 already exists with the same parent N definition, it replaces p0 with the incoming K;
- it always adds the K record to b0/e.m0;
- it adds the record to b0/e.n0 only when N.e is one of 1, 2, 3 or 4 and the N.c / K.c conditions in the method pass;
- if the parent definition ID matches b0/e.D0, it sends opcode 0x22 through a0/b.r0(int);
- b0/l.I0() sorts n0 by the parent skill-definition byte ID.

The important collection distinction is that the catalog-detail lookup uses m0, while the default slot population and CSkill lookup use n0. n0 is a filtered subset, not a synonym for the full m0 collection.

## 7. D0/E0 and the outer -113 wire format

D0() serializes V2; E0() serializes W2.

For each of the ten positions:
- null -> byte -1;
- non-null -> the parent skill definition byte N.a.

Both helpers pass the resulting ten-byte array to a0/b.h([B).

a0/b.h([B):
1. creates a message with signed outer opcode -113 (0x8F);
2. writes exactly W2.length bytes (ten in this APK);
3. sends through the current g0/b connection wrapper;
4. closes the message wrapper.

There is no count byte, mode byte, or explicit V2/W2 discriminator in this payload. D0 and E0 therefore use the same outer -113 + ten-byte wire shape.

The serializer catches exceptions, prints the stack trace and closes the message. No retry, delivery acknowledgement, server acceptance state or local rollback is implemented in this path.

## 8. Inbound outer -113 refresh

a0/a.n() invokes M/a.V(LY/a;)V before its ordinary opcode dispatch. M/a.V checks the outer message ID; for -113 it reads exactly ten signed bytes and then passes the same byte array to:
- b0/l.a0([B) -> V2;
- b0/l.b0([B) -> W2;
- b0/l.Z([B) -> current p0.

This is the observed inbound refresh path for the slot arrays. Because Z([B) also sends a0/b.r0(int) when it has a current skill, processing an inbound -113 can be followed by the separate opcode-0x22 active-skill synchronization.

The inbound parser does not expose a transaction ID or a success/failure acknowledgement tied to a preceding D0/E0 send. The source establishes the shared packet shape and the state update, but not the server's acceptance policy or exact response timing.

## 9. Slot-bar layout and rendering boundary

The slot arrays are consumed by a dedicated branch inside b0/l.m0(La0/b;)V (the V2/W2 region at smali/b0/l.smali:43670–44715). This section covers only that slot-bar branch; other m0 overlays remain in 07L-N.

- The branch is gated by b0/l.N1.
- It selects W2 when Lf0/a.u is true and V2 otherwise.
- It uses b0/l.A3 and B3 as per-slot coordinates.
- In the u=false path, the renderer also draws the keyboard labels 7, 8, 9, 1 and 3. Since MainActivity initializes u=true in this APK, the normal path selects W2 and does not enter that five-label branch.
- The renderer uses the b0/l.i0 field as its loop bound when u is true; the writer belongs to the separately reserved b0/l.g() root cycle (Section 07K), so its update semantics are not re-documented here. It reads b0/e.p0 to highlight the current selected skill and consumes the Z/K icon/timer fields for the slot visuals. The detailed activation/cooldown behavior remains in the existing combat/render documentation.

b0/l.F0() is the layout producer for A3/B3. It chooses the active array according to u, creates coordinate arrays with matching length, and calculates slot spacing and positions from screen dimensions. Arrays longer than five are laid out in two rows. It also adjusts the coordinates using the analog-control preference T2 and the S2 control-layout flags. F0() is called from the initial layout helper b0/l.W(II) and from the analog-control toggle in b0/y.o1(); the world-update caller in b0/l.g() remains part of the separately reserved Section 07K and is not re-documented here.

## 10. Confirmed facts vs unresolved semantics

### Confirmed from client Smali

1. The catalog detail menu checks m0 to decide whether a skill is learned and whether its level is at N.c.
2. Learn (0x232c) and Upgrade (0x232a) display guidance; neither callback sends a learn/upgrade request.
3. Add Shortcut (0x232b) opens a slot picker only for a learned skill.
4. The normal MainActivity initialization sets u=true, so the picker uses W2 and presents ten destinations.
5. The 0x2b70/0x2b71 callbacks mutate one target array, remove duplicate references within that array and send via E0/D0.
6. D0/E0 serialize ten bytes using -1 for empty slots and N.a for occupied slots.
7. The outer -113 sender and inbound ten-byte refresh path exist; the inbound parser applies the bytes to V2, W2 and p0.
8. Opcode 0x22 is a separate active-skill selection sync.
9. m0 and n0 have different ownership/use: the menu searches m0; slot defaults and CSkill use n0.

### Unresolved / not claimed

1. Whether the server accepts every outer -113 slot update or normalizes it before returning state.
2. Whether the inbound -113 packet is always the direct response to the most recent slot update.
3. Why the client keeps both KSkill/V2 and OSkill/W2 resource arrays when u is initialized true in this build.
4. The complete server-side semantics of Learn/Upgrade and the recipe/Whis paths.
5. Whether malformed resource lengths are rejected upstream; the client-side read/mapping code has no explicit ten-byte length validation.
6. Whether the separate Uron recipe/item workflow emits a skill-learning request through another subsystem.

## 11. Source paths and evidence scope

- smali/b0/y.smali: z() -> B(), skill-detail menu construction; e(ILjava/lang/Object;)V callbacks 0x232a/0x232b/0x232c and the V2/W2 slot-picker menu.
- smali/Z/c.smali: d() internal dispatch for 0x2b70 / 0x2b71; a flag and payload handling.
- smali/b0/t.smali: menu rendering style for Z/c.a.
- smali/b0/e.smali: F(N) lookup in m0; m0/n0 collection fields.
- smali/a0/a.smali: B(Z/K) skill-record insertion; n() inbound pre-dispatch; k() outer -30 subcommand parser; x() skill-update parser.
- smali/b0/l.smali: V2/W2 arrays; a0([B), b0([B), Z([B), D0(), E0(), F0(), and only the V2/W2 branch of m0().
- smali/a0/b.smali: h([B) outer -113 serializer and r0(int) outer-0x22 active-skill serializer.
- smali/M/a.smali: V(LY/a;)V inbound outer -113 ten-byte refresh.
- smali/com/blue/dragonball/MainActivity.smali: onCreate assignment of Lf0/a.u = true.
- smali/Z/N.smali and smali/Z/K.smali: skill-definition and learned-record fields used by the menu and slot mapping.

All conclusions are based on static Smali from the original APK. No runtime purchase, skill-learning attempt, server acceptance, packet capture or gameplay behavior was tested.
