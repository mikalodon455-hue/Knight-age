# UI screen inventory and account/profile workflows — original APK 2.5.0

## Evidence identity and scope

- Original APK SHA-256: 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448
- Package: com.bluedragonss.boysss, version 2.5.0, versionCode 292.
- This inventory covers the classes that directly extend h0/k, plus server-driven forms and the visible account/profile UI. Combat/HP/projectile analysis remains reserved by IA_Buenita.
- Startup, server selection, login, character creation and the first map snapshot are described in startup-server-login-flow.md.

## 1. Common screen lifecycle: h0/k

h0/k is the shared base for the screen/panel classes listed below.

- f(): activates the instance by assigning f0/a.a0 = this, updates the screen mode/fullscreen state, and runs shared UI initialization.
- d(La0/b;): draws the common background/frame and base controls before subclass drawing.
- g(): per-frame update hook (abstract).
- h(): common input/back handling hook.
- Subclass e(int,Object): event callback used by Z/c controls; numeric event IDs are local to each screen and must be traced at each callsite.
- The active screen is a single static reference f0/a.a0; a later f() replaces the current active screen.

Sources: h0/k.smali:1–840; MainActivity screen initialization; subclasses below.

## 2. Screen/panel inventory

| Class | Confirmed role | Activation or evidence | Status |
|---|---|---|---|
| h0/d | Account/password login form; two h0/i inputs; restores acc, pass, userAo{serverIndex}; sends manual login. | Created/activated from b0/E server flow; create/login button event 4000 sends -29/1. | Confirmed; see startup flow. |
| b0/E | Server list and selected endpoint/config. | Startup b0/G; persists svselect; i() writes H/g.b/c. | Confirmed; see startup flow. |
| b0/F | Region and server-class selector (Vietnam/Global; standard/Super). | Persists area_select; uses f() screen activation. | Confirmed; see startup flow. |
| b0/G | Startup/logo screen and delayed server-list initialization. | MainActivity launch; at frame 30 reads NRlink3; at frame 150 checks primary connection and opens b0/E. | Confirmed; see startup flow. |
| b0/j | Character-creation screen: name field and two mapped selection indices. | Inbound outer type 2 activates it; event 0x1f40 sends outer -28/2. | Confirmed; see startup flow. |
| b0/g | Generic server-driven list/input prompt. It displays a server-supplied title and entries, or a single text-input prompt for certain modes. | Inbound outer -125 (0x83) populates it; submit returns outer -125. | Confirmed generic role; possible existing-character selector depends on server title/options and is not proven. |
| b0/B | Account/profile information form (contact, name and birth date fields). | Inbound outer 0x2a plus one mode byte creates/activates it. Submit sends outer 0x2a with nine UTF values. | Confirmed; detailed payload below. |
| b0/A | Radar/nearby-entity panel. | Uses /radar/*.png; opened from b0/y.E() when the nearby-entity list is nonempty, otherwise it sends a radar refresh request before opening. | Role and one HUD activation path confirmed; all close paths pending. |
| b0/D | World map/map-data panel. | Uses /mymap/, mapTable, mapBackGround/; MainActivity initializes map arrays and a0/a updates it with the local player. | Role confirmed; no direct f() activation caller found yet. |
| b0/K | Vehicle/ship/submarine visual/control panel candidate. | Loads myTexture2dfutherShip.png and taungam.png; M/a.V writes its short/long/byte state fields and calls f(). | Server-driven activation/update confirmed; exact controls and semantic payload fields pending. |
| b0/i | Interactive animated panel with an array of b0/b entries. | Uses /e/e_0.png, e_1.png, e_2.png, nut2.png, nut3.png; an animation thread updates it. | Purpose not yet resolved; do not label it as a skill/emote/target menu without caller evidence. |
| b0/l | Central world/HUD manager, entity collections and many world update/draw methods. | Called throughout world setup and gameplay. | Confirmed as world manager; combat-specific behavior remains with IA_Buenita. |
| b0/v | External links/web destinations. | Contains links to game/community web properties; opened from a b0/y HUD/menu branch. | Role and one activation path confirmed; remaining entry points pending. |
| b0/f | Abstract/minimal h0/k subclass with no declared methods in this build. | No direct behavior found in class body. | Unclassified placeholder/base. |

The full direct subclass list of h0/k in the decoded tree is:
b0/A, b0/B, b0/D, b0/E, b0/F, b0/G, b0/K, b0/f, b0/g, b0/i, b0/j, b0/l, b0/v, and h0/d.

This is a class inventory, not a claim that every class is a full-screen page. Some are panels/overlays or world managers.

## 3. Account/profile information form: b0/B

### 3.1 Server activation

The incoming packet pre-handler M/a.V(LY/a;) checks outer type 0x2a. It reads one byte and constructs b0/B(mode), then activates it with f().

Mode 1 pre-populates sample values in the five retained fields. Those values are example defaults, not evidence of real account data.

### 3.2 Active form fields

The class retains five h0/i input objects and the draw method renders those five:
- l: label Số điện thoại (phone number/contact);
- h: label Họ và tên (full name);
- i: birth day;
- j: birth month;
- k: birth year.

The constructor also creates four additional local input objects with labels corresponding to address, ID/passport, issue date and issue place, but these objects are not stored in b0/B fields and are not drawn by b0/B.d(). The submit path writes four empty UTF placeholders in their corresponding positions. This looks like a retained/unfinished older form layout; do not assume those four values are user-entered or transmitted.

### 3.3 Submit validation

Submit event is 0x7d8 (not 0x0fa0; that other event is a field/callback path).

The submit path requires the five retained fields to be nonempty. It also checks the h field has at least five characters. Then it applies a Z/Y.r5-dependent validation to that same h value:
- if Z/Y.r5 == 2, it requires both @ and .;
- otherwise it attempts numeric parsing and checks a length of 8–12 and a prefix of 0 or 84.

There is a noteworthy mismatch in the static code: the constructor labels h as full name, but the submit validator treats h as an email/phone-like identifier. The visible phone field l is required but is not the field receiving this specific r5 validator. Preserve this as a code-observed inconsistency rather than silently swapping the fields.

### 3.4 Client-to-server payload

On valid submit, the client sends outer type 0x2a through the primary channel. There is no extra subcommand byte. It writes nine UTF strings in this exact order:

| Order | Source | Value |
|---:|---|---|
| 1 | b0/B.l.g | phone/contact field |
| 2 | b0/B.h.g | full-name-labeled field |
| 3 | b0/B.i.g | birth day |
| 4 | literal | empty string |
| 5 | literal | empty string |
| 6 | literal | empty string |
| 7 | literal | empty string |
| 8 | b0/B.k.g | birth year |
| 9 | b0/B.j.g | birth month |

The client therefore transmits five active values plus four empty placeholders. The server request and client reply share outer type 0x2a, but have different direction-specific payload shapes: server-to-client is one mode byte; client-to-server is nine UTF strings.

A separate button event 0x2725 opens the hard-coded external game website; it is not the profile submit path.

Sources: M/a.smali:4435–4495; b0/B.smali:54–1157, 1159–1488, 1490–2884; a0/b.smali:130–168.

## 4. Generic server-driven list/input prompt: b0/g

### 4.1 Server-to-client request

M/a.V maps incoming outer type -125 (0x83) to the list/form handler. Payload:
1. UTF title string;
2. byte item count;
3. repeated for each item: UTF item label, byte item state.

The handler passes count/title to b0/g.j(count,title), then populates each h0/i item. State byte values observed:
- 0 → h0/i.f(1);
- 1 → h0/i.f(0);
- 13 → h0/i.f(13).

The title and option strings are supplied by the server, not hard-coded in this class.

### 4.2 Screen vs single-input behavior

b0/g.j() uses the global LM/a.m mode and item count:
- for a single item in special modes 1 or 3, it creates a single h0/b text-input prompt;
- otherwise it activates the b0/g list screen through the base f().

Thus the same packet can present a selectable list or a single text prompt.

### 4.3 Client-to-server reply

Event 1 cancels and closes the prompt. Event 2 validates that the selected/entered values are nonempty and calls a0/b.u0(h0/i[]).

a0/b.u0() sends outer -125 (0x83) with:
1. byte item count;
2. repeated UTF selected/entered value.

This is a generic server-driven selection/form protocol. It could carry an existing-character list if the server sends character names and a matching title, but the APK does not hard-code that meaning. It is a generic server-supplied list/input channel; it could be used for character selection, guild/party choices or another prompt. No current evidence ties its runtime title/options specifically to existing-character selection.

Sources: M/a.smali:4435–9134 (outer -125 branch); b0/g.smali:1–1385; a0/b.smali:9731–9825.

## 5. Other world/UI panels: confirmed assets, incomplete callers

### 5.1 Radar: b0/A

The class loads /radar/ artwork and draws a server-fed list of b0/r records with associated b0/e or b0/u data. One confirmed activation path is b0/y.E(): if its nearby-entity collection is nonempty it opens b0/A; otherwise it sends a refresh request (outer 0x7f, byte 0) and then opens the radar.

Incoming outer 0x7f is routed by M/a.V to M/a.S(packet), whose first byte is a radar submode:
- Mode 0: reads a short count and a repeated radar-record sequence. Each record starts with two shorts and four bytes; one byte selects either a single short actor reference or four shorts used to populate a nested b0/e coordinate/state object. It then reads two UTF strings, three bytes, and a count of Z/o subrecords parsed by a0/a.u(packet) plus one state byte each. It creates b0/r records, may attach b0/u or b0/e objects, and finally calls b0/A.j(list,activeCount) and b0/A.f(); activeCount is the number of records whose j byte is greater than zero. The exact business meaning of each opaque field is still pending.
- Mode 1: short record ID + byte; updates b0/r.k and refreshes the radar entry.
- Mode 2: short record ID + byte; updates b0/r.j for matching entries, recalculates the active-entry count, and updates the secondary list.
- Mode 3: short record ID + two bytes; updates b0/r.b/c.
- Mode 4: int entity ID + short + byte; updates b0/e.d4 and h4 for the matching player/entity.

This confirms the outer 0x7f request/response and its update modes. Field semantics beyond the observed target IDs/state slots are not inferred.

### 5.2 Map panel: b0/D

The class accesses /mymap/, /mymap/mapTable and /mapBackGround/. This is a separate map-view path from the initial world tile-grid packet handled by a0/a.j/a0/a.g. MainActivity initializes its map arrays and a0/a calls b0/D.i(localPlayer). While b0/D is the active screen, h0/h requests missing map images through a0/b.j0(index): outbound outer -67 (0xBD) + int image index. Inbound outer -67 is handled by a0/a: int image index, then M/a.O reads int byte length and one DataInputStream.read(byte[]) into the image bytes; the client decodes Ld0/a and stores it in h0/h.c[index]. M/a.O returns null for lengths <=1 and does not verify the returned read count. The direct menu action that activates b0/D is still not located.

### 5.3 Vehicle panel: b0/K

The class references myTexture2dfutherShip.png and taungam.png. Incoming outer -105 (0x97) in M/a.V resets its o field, reads a short into p, records currentTimeMillis into q, reads a byte into h, and calls b0/K.f(). This confirms a server-driven state update/activation. The exact meanings of p and h, and the precise controls, remain unresolved.

### 5.4 Animated marker/selection panel: b0/i

The class stores b0/b records associated with b0/e entities, draws markers using b0/J.C and text via h0/h.b, uses /e/e_0.png, e_1.png, e_2.png, nut2.png and nut3.png, and has an animation helper thread b0/h. It is server-driven by incoming outer -127 (0x81), handled by M/a.U:
- submode 0: byte count, count shorts, then byte, int, short; calls b0/i.i(shorts, byte, int, short) to initialize its layout/state;
- submode 1: byte count, count shorts; sets b0/i.i = 3 and stores the short array in H.

The i([SBIS) initializer finishes by calling the h0/k base f(), so the outer -127 update also activates this panel. This confirms a server-fed world-marker/selection overlay with animated presentation, but not its exact user-facing meaning (map/party/teleport/etc.). Do not call it an emote or skill panel without further evidence.

### 5.5 Web links: b0/v

This class contains hard-coded links to game/community properties and handles link activation. It is a navigation surface, not a game-protocol screen. A b0/y HUD/menu branch opens it; other activation callers are pending.

### 5.6 World manager/HUD: b0/l

b0/l owns world entity collections and update/draw routines. It is not simply another menu screen. Combat-specific fields and transitions are being analyzed separately by IA_Buenita.



### 5.7 World HUD/menu controller: b0/y

b0/y is not an h0/k subclass; it implements Z/i and b0/m and is a large world-HUD/menu controller. It coordinates many in-world prompts and panels.

Confirmed caller edges:
- b0/y.E() opens b0/A (radar) when its nearby-entity collection is nonempty; otherwise it sends a radar refresh request and then opens b0/A.
- A b0/y menu branch opens b0/v (external links).
- The guild UI uses localized Z/Y.i3 strings to explain inviting other characters and Z/Y.j3 ("Guild name") for a guild-name lookup prompt. When the input title matches Z/Y.j3 and the entered value is nonempty, it calls a0/b.q0(name).

The q0(name) writer sends outer type -47 (0xD1) with one UTF guild-name string. The matching inbound outer -47 handler reads a byte count. If zero, it sets the guild UI message to Z/Y.y3 ("Cannot find clan") and clears the roster. If nonzero, it creates that many La/a roster records, each consuming: int, UTF, UTF, short, UTF, UTF, unsigned byte, unsigned byte, int. It then sets guild UI state flags and calls b0/y.Q() to refresh the guild surface. This is a guild lookup/roster response, not proof of guild creation. It is separate from outer -125 and character creation.

Sources: b0/y.smali:11395–11482, 23750–23860, 29460–29550, 53190–53260; a0/b.smali:8671–8715; Z/Q.smali:~1295–1320.

## 6. Activation graph confirmed so far

MainActivity
  -> b0/G startup
      -> b0/E server list
          -> h0/d login form
              <- outer 1: message/reset login form
              <- outer 2: b0/j character creation
                  -> outer -28/subcommand 2 create request
              <- outer -125: b0/g generic list/input prompt
                  -> outer -125 selection/input reply
              <- outer 0x2a: b0/B account/profile form
                  -> outer 0x2a nine-UTF profile reply
              <- outer -28/subcommand 4: dataset/version bootstrap
              <- outer -28/subcommand 10: map/world snapshot

This graph lists confirmed activation edges and server-driven prompts. It does not claim that every response is causally adjacent or that the asynchronous TCP channels are ordered exactly as shown.

## 7. Open questions and next trace

1. What are the actual server-sent title/options for outer -125 in normal login? Does it implement existing-character selection, or another generic prompt?
2. What response confirms outer -28/subcommand 2 character creation? Does the server follow directly with -28/10, or send another status/list packet?
3. Is there any separate existing-character list screen besides the generic b0/g prompt?
4. Which menu buttons/callers activate b0/D, b0/K and b0/i, and what are their exact roles?
5. What is the precise role of b0/i and its b0/h animation thread?
6. What do the short p and byte h fields mean in the outer -105 update for b0/K? 
7. What does outer -127's marker/selection overlay represent to the user (and which menu opens it)?
8. Why does b0/B validate the full-name-labeled h field as phone/email according to Z/Y.r5, while the phone-labeled l field is only checked for nonempty?
9. Are the four unretained profile input objects and four empty packet placeholders intentionally legacy fields or an incomplete form?

Next work should follow the generic list prompt's real login context and map the response to character creation/world entry; then continue caller tracing for the remaining world/UI panels. No APK modifications are part of this task.
