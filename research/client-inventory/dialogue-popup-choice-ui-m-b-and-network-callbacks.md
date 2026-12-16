# Dialogue message, popup and choice UI: m/b lifecycle and network callbacks

Date: 2026-12-16  
Source APK: original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
Evidence: direct static inspection of the original decoded Smali.

## Prior-document reconciliation

This report consolidates and deepens existing findings:
- `protocol-baseline.md` section 164 already identifies outer 0x26 dialogue text and the `Z/z` owner; this report follows its three different `m/b` presentation modes.
- `protocol-baseline.md` sections 99 and 160 cover the separate skill-target messages 0x36/-60; they are not the dialogue choice protocol described here.
- `external-web-navigation.md` already identifies `m/b.e(1000,Object)` as an external URL callback, but leaves its string producer unresolved. This report traces that string to outer -70's second-stage payload.
- `entity-model-and-spawn-packet.md` identifies `Z/z` as a direct `b0/e` subclass without assigning a user-facing identity. This report retains that caution.
- `audio-subsystem.md` covers the sound IDs used by the message/choice UI.

## 1. m/b is a dialogue/popup object, not an ordinary world particle

`m/b` extends the shared `m/d` manager base and implements the callback interface `Z/i`. It is stored in the manager's vector `m/d.b`, and its `b()` update is driven by the normal update pass. The world renderer explicitly excludes `m/b` from its generic `m/d.b` sprite pass; it is drawn through separate UI/overlay routes:
- `b0/y.Z(canvas)` calls `m/b.a(canvas)`;
- `g0/e.onDraw(canvas)` also calls `m/b.a(canvas)`;
- `b0/A.d(canvas)` draws its text-only `m/b.g(canvas,offset)` path within another overlay.

The main frame/update/input path calls `m/b.b()` and `m/b.h()`; `b0/t.g()` also delegates input to `m/b.h()` while the choice list is active.

Static state:
- `H`: multi-page text/dialogue instance;
- `I`: single-message popup instance;
- `G4`: current entity-associated `m/b` object;
- `J/K`: queued next text and its `Z/z` owner while another page flow is active;
- `L`: optional `Z/J` scrollbar;
- `M`: special owner-state flag;
- `N`: short post-creation delay/counter;
- `O`: scroll offset;
- `G`: last timer tick.

These are raw code fields; the report does not assign a canonical game feature name to each mode.

## 2. Three network-driven presentation modes

### Outer 0x26 (38): multi-page dialogue text

The inbound dispatcher branch reads a signed short dialogue/entity key and a UTF text string. It sanitizes the text through `b0/C.c()`, then searches `b0/l.H1` for an existing `Z/z` whose template key matches.

- If found, it calls `m/b.f(text, existingZz)`.
- If not found, it creates a `Z/z` with the received key and the observed default state, reads an optional short into `Z/z.C0`, then calls `m/b.f(text,newZz)`.

`m/b.f()` splits the supplied text on newline boundaries, creates the multi-page `H` instance and associates the `Z/z` owner. It creates a `Z/c` timer/button callback with event ID 8000, positioned near the bottom of the display. The displayed button label comes from the localized `Z/Y` string table. The popup also triggers the existing message sound path (sound ID 13).

The event callback `m/b.e(8000,null)` advances the current page index. If more lines remain, it creates the next `m/b` page. When the sequence ends, it clears `H/G4`; if `J/K` contains a queued next message/owner, it starts that flow, otherwise it restores the surrounding UI state.

### Outer -70 (0xBA): single popup and optional external action

The inbound branch:
1. resets the current transient UI state;
2. reads a signed short identifier and UTF message text;
3. creates a temporary `Z/z` owner with the received short stored in `C0`;
4. calls `m/b.c(text,owner)` to create the single-message `I` popup;
5. reads a mode byte.

Mode 0 creates a single close callback (event ID 1001) with the localized close label.

Mode 1 reads two UTF strings:
- first UTF: value stored in the event callback object;
- second UTF: visible button label.

It creates an event-ID-1000 button using the second UTF as its label and the first UTF as its callback value, plus a separate event-ID-1001 close button.

The callback `m/b.e(1000,value)` casts the value to String, calls `LH/g.d(value)` (Android `ACTION_VIEW` URL launch), finishes `MainActivity` and resets the UI. Therefore the variable URL previously noted in `external-web-navigation.md` is supplied by the outer -70 packet's first UTF field when mode 1 is selected. It is not a fixed URL literal. The close button uses event ID 1001 and clears the popup without opening the URL.

`m/b.c()` stores the instance in `I`, builds its optional scrollbar `L`, positions the popup and plays sound ID 13.

### Outer 0x20 (32): dialogue text plus selectable options

The inbound branch reads a signed short dialogue key, then:
- if a matching current `Z/z` exists, reads UTF text, a signed-byte option count and that many UTF option strings;
- otherwise creates a new `Z/z` with the received key/default state, then reads UTF text, option count, option strings and the optional short owner field.

It calls `b0/l.v(options,owner)` to build the choice list, then `m/b.d(text,100000,owner)` to create the associated text popup. The owner is the `Z/z` object; the message lifetime parameter passed to `d()` is 100000.

`b0/l.v()` creates one `Z/c` callback object per option, each with callback ID `0x2b31` and the `Z/z` owner, then passes the vector to `b0/t.c()`.

The choice controller `b0/t`:
- wraps option strings with the bitmap font at its configured width;
- stores the callback vector and selected index;
- draws the option list and its scroll state;
- processes touch/keyboard selection and invokes the selected `Z/c.d()` callback;
- clears its active state and related dialogue references when a choice is confirmed/cancelled.

For callback ID `0x2b31`, `Z/c.d()` clears the transient `m/d.b` and `m/d.d` dialogue lists. If the owner `Z/z.r5 == 0`, it sends outer 0x20 with the owner's template key `Z/z.k5.a` (short) and the selected option index (byte). If `r5` is nonzero, the code follows a separate local `La0/b.f0(r5)` branch when the selected index is zero. The server-side interpretation of `r5) is not established.

The option-selection response is distinct from the outer 0x36/-60 skill-target messages described elsewhere in the baseline.

## 3. Local dialogue producers

Not every `m/b` instance originates from one of the three packet branches:
- `b0/e.M0()` reads the current entity's `Z/T` conversation/script state. When the selected line requires a popup, it creates or reuses a `Z/z` owner and calls `m/b.f()`; it also stores a pending next string/owner in `m/b.J/K` when a page flow is already active. Other lines go through the separate `b0/q` message panel instead.
- `f0/a.e(eventId,value)` has four UI callback branches that call `m/b.d(value,limit,currentEntity.H0)` before sending their own separate action through `La0/b`. These are local response/feedback bubbles associated with the current entity, not inbound text packets.
- `b0/e.M0()` and `f0/a.e()` are not the same as the server-driven outer 0x20/0x26/-70 modes; they are local producers of the shared popup object.

## 4. Text wrapping and markup renderer

`m/b.d(text,lifetime,owner)`:
- constructs a new `m/b` instance;
- wraps the string into line arrays using `h0/j` font-width helpers and the current display/layout width;
- computes the text block dimensions and initial position;
- stores the `Z/z` owner and lifetime;
- appends the object to `m/d.b`;
- publishes the active instance through `b0/e.G4`;
- sets the shared short post-creation counter `N=10`.

`m/b.g(canvas,offset)` is the line renderer. It supports several inline line conventions:
- lines beginning `--` draw a horizontal divider;
- lines beginning `|` split into pipe-delimited fields. The first field selects a font/style variant; a four-field form also parses a size value; the final field is the text to draw;
- lines beginning `<` parse a numeric countdown prefix and a text body. The numeric value is decremented on the timer cadence and is rendered alongside the text;
- ordinary lines use the default bitmap font.

The font variants are selected from the existing `h0/j` bitmap-font helpers. This is a client-side display markup convention, not a network framing syntax.

`m/b.a(canvas)` draws the popup/dialog panel, owner-associated visual information where available, text and its button/scrollbar controls. It uses the shared `b0/y` UI image assets and `h0/j` font rendering. The text-only `g()` variant is used when the containing `b0/A` overlay already supplies the surrounding panel.

## 5. Update, scrolling and input

### Update: m/b.b()

The update method:
- recalculates the popup's position according to the active screen, text-input and panel state;
- updates the optional `Z/J` scrollbar;
- advances the global short delay `N` and instance timing state;
- updates any active timer/button callbacks;
- removes the instance from `m/d.b` and `m/d.d` when its owning dialogue flow is complete or its lifetime/visibility conditions require cleanup.

The manager's generic world update calls `m/b.b()`; the world renderer's generic sprite pass deliberately skips `m/b` because its drawing is routed through the overlay paths above.

### Input: m/b.h()

The input handler integrates:
- scrollbar dragging through `Z/J`;
- scroll-up/down input flags from `f0/a` (including the directional flag slots used for ±12-pixel offset changes);
- touch coordinates and drag state from the surface controller;
- the optional `r/s/t` `Z/c` controls.

When a button/timer control is activated, `m/b.h()` invokes its `Z/c.d()` callback. This is how the outer -70 close/open buttons and the 0x26 page-advance control reach `m/b.e()`.

The choice list itself is managed by `b0/t`, which delegates to `m/b.h()` while the message popup is active so that text scrolling and option selection coexist.

## 6. Callback map

| Callback ID | Producer | Effect |
|---:|---|---|
| 8000 | `m/b.f()` multi-page timer/button | Advance page; on final page clear current flow and show queued `J/K` if present |
| 1001 | Outer -70 close button | Clear the single-message popup and restore UI state |
| 1000 | Outer -70 external-action button | Open supplied UTF string through `LH/g.d()`, finish Activity and reset UI |
| 0x2b31 | Each outer 0x20 choice option created by `b0/l.v()` | Clear dialogue lists; send outer 0x20 with template key + selected index when `r5==0`, otherwise follow local `r5` branch |

These are callback IDs, not TCP opcodes. The outer opcode is the separate packet ID listed in the sections above.

## 7. Confirmed vs unresolved

**Confirmed in the original APK**
- `m/b` is a dialogue/popup object with separate update, input and rendering paths; it is not drawn by the generic world-sprite pass.
- Outer 0x26, -70 and 0x20 enter three distinct presentation modes: multi-page text, single popup with optional external action, and text plus selectable options.
- Outer -70 mode 1 supplies the URL callback value and visible button label as two UTF strings; callback 1000 launches the supplied URL through `LH/g.d()`.
- Outer 0x20 options become `Z/c` callback objects with ID 0x2b31; selection can send the outer 0x20 response containing the template key and selected index.
- `m/b.g()) supports divider, pipe-field and countdown line conventions in addition to ordinary text.
- `m/b.h()) routes scrolling and button callbacks; `m/b.b()) updates popup state and lifetime.
- Local producers in `b0/e.M0()) and `f0/a.e()) also use the same object.

**Unresolved**
- Official user-facing names for each of the three popup modes.
- The full semantic meaning of `Z/z.r5` and the alternate local `La0/b.f0(r5)` branch.
- Full meaning of the optional short `Z/z.C0` for each packet mode.
- Exact source of all four local `f0/a.e()` text strings and their action payloads.
- Whether every markup convention is server-authored or also generated locally.
- Runtime verification of page timing, text layout and touch/scroll behavior on the original device.

No APK, Smali or workflow code was changed. This closes the original-APK `m/b` popup/choice UI path through its inbound messages, callback dispatch, external URL handoff, update, draw and input consumers; it does not assign server-side names to the dialogue/choice actions.
