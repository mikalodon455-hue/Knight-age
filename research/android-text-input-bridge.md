# Android text-input bridge — Chú Bé Rồng 2.5.0

**Status:** corrected and expanded static Smali trace of the original APK. The activation path is now resolved: h0/i.c() calls MainActivity.c(1, view), which reaches the Handler add/focus/IME path. No runtime execution was performed.  
**Artifact:** package `com.bluedragonss.boysss`, version 2.5.0 / versionCode 292.  
**Original APK SHA-256:** `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
**Evidence:** original decoded project from Actions artifact `chube-rong-2.5.0-optimized-test`, run `49079229427`, commit `13af558afd5a691b02c5b122c2d936c41b23c2f5`. This trace was performed directly against the original Smali; it does not claim a new REA execution in this session.

## 1. Scope

This note covers the native Android text-entry bridge used by the game: the logical text-field model, the Android `EditText` subclass, keyboard/editor callbacks, and synchronization back into the game's own UI model.

It excludes the generic `SurfaceView` rendering/input framework (reserved separately), server-selection controls, login flow semantics, and network protocol.

## 2. Main classes and responsibilities

| Class | Confirmed responsibility |
|---|---|
| `h0/i` | Game-side text-field model; implements `Z/i`. Stores field geometry/configuration, current text and an associated native `g0/g` view. |
| `g0/g` | Native Android `EditText` subclass. Handles text changes, focus loss, keyboard actions, and forwards the text to the matching `h0/i`. |
| `g0/f` | `TextView.OnEditorActionListener` attached to `g0/g`; handles IME action IDs 4, 5 and 6. |
| `p/b` | Android `Handler` used by `MainActivity` to add or remove the native input view from the root `RelativeLayout`, and show/focus the soft keyboard on the add path. |
| `p/a` | Small worker thread that prepares a Looper and sends an empty message to `p/b`; the action is selected through its integer discriminator. |
| `MainActivity` | Owns the root layout, current native input reference, and handler dispatch method `c(int, g0/g)`. |

## 3. Creation and configuration

The game-side `h0/i.c()` constructs the native input view:

1. Clears the model's current text via `h0/i.b()` and marks its input-session flag `e=true`.
2. Creates `new g0/g(MainActivity.f)`.
3. Sets focusable and focusable-in-touch-mode.
4. Sets IME options to hexadecimal `0x10000006`.
5. Installs a `g0/f` editor-action listener.
6. Creates `RelativeLayout.LayoutParams` with width = `h0/i.c * La0/b.h` and height = `30 * La0/b.h`.
7. Sets left margin = `h0/i.a * La0/b.h` and top margin = `h0/i.b * La0/b.h`.
8. Uses a transparent background, text color literal `0xFFFFFF00`, bold default typeface, single-line mode, and text size 14 or 16 depending on `f0/a.U < 400`.
9. Applies the initial model text, input mode `q`, and max length `l`.
10. Sets the view visible and enabled, stores it in `h0/i.t`, assigns the logical field ID `s` to `g0/g.a`, and calls `MainActivity.c(1, view)`. This is the activation request; it is not a state-0 registration-only call.

The input-mode mapping in `g0/g.setmyInputType(int)` is:

| Model value | Android configuration |
|---|---|
| 0 | `setInputType(1)` |
| 1 | `setInputType(2)` |
| 2 | `setInputType(1)` plus `PasswordTransformationMethod` |
| 3 | `setInputType(1)` |

Other values leave the existing input type unchanged. `setMaxTextInput(int)` installs a single `InputFilter.LengthFilter`; `h0/i.f(int)` sets the model's input mode and a default maximum length of 500.

## 4. Text synchronization

There are two representations of the same text:

- Native editable text: `g0/g.getString()` returns `getText().toString()`.
- Game-side text: `h0/i.g` (with related cached/selection fields `h`, `i`, and `j`).

The bridge has several synchronization points:

- `g0/g.onDraw(Canvas)` compares the current native string with its cached string `g0/g.c`. When different, it updates the cache, searches `MainActivity.k` for the `h0/i` whose ID `s` equals `g0/g.a`, and calls `h0/i.i(String)`.
- `h0/i.i(String)` updates the model text fields, calls `h0/i.h()`, updates the caret/selection index `j` to the new string length, then calls `h0/i.g()`.
- `g0/g.onFocusChanged(false,...)`, `g0/g.onKeyDown` for Enter/Back, and `g0/f.onEditorAction` also copy `getString()` into the matching `h0/i` before closing the input view.
- `g0/g.setText(String)` writes both the Android text widget and its local cache `c`.

Important nuance: the observed `g0/g.onDraw` override does not invoke `EditText.onDraw`/super. Its visible purpose in this code is text-change detection and model synchronization; do not assume it is responsible for painting the native text.

## 5. Editor actions and close paths

`g0/f.onEditorAction(TextView, int, KeyEvent)` treats IME action IDs 4, 5 and 6 as completion actions. For a matching logical field ID it:

1. Hides the soft keyboard through `g0/g.a()`.
2. Copies native text to `h0/i.i(String)`.
3. Clears the model's active-input flag `h0/i.e`.
4. Requests `MainActivity.c(2, view)`, which is the remove-view state.
5. Performs additional cleanup for active chat/input helper objects when their flags/references are present.

`g0/g.onKeyDown` has a corresponding path for Android key codes 66 (Enter) and 4 (Back): hide IME, sync text, request state 2, and run related input cleanup.

When focus is lost, `g0/g.onFocusChanged(false,...)` hides the keyboard, syncs the matching model text, requests state 2, and calls `setVisible(false)`.

`g0/g.a()` obtains `InputMethodManager` from `MainActivity` and calls `hideSoftInputFromWindow(getWindowToken(), 0)`.

## 6. MainActivity view/keyboard handler

`MainActivity.c(int, g0/g)` stores the integer state in `MainActivity.i`, stores the current view in `MainActivity.j`, and starts a `p/a` worker.

`p/b.handleMessage()` reads that state:

- State 1: adds `MainActivity.j` to the root `RelativeLayout`, resets state to 0, requests focus, enables focus/focus-in-touch-mode, and calls `InputMethodManager.showSoftInput(view, 0)`.
- State 2: removes the current view from the root layout, resets state to 0, and clears `MainActivity.j`.
- State 0: no add/remove branch is executed.

`h0/i.c()` itself sends state 1. Therefore the activation path is established: `h0/i.c()` → `MainActivity.c(1, view)` → `p/a.run()` → `p/b.handleMessage()` state 1 → add view, focus it and request the soft keyboard. The view is first configured visible/enabled in `h0/i.c()`, then attached by the Handler. Close paths use state 2.

## 7. Additional touch routing while the input overlay is active

`MainActivity.dispatchTouchEvent(MotionEvent)` checks the global `g0/g.f` flag. If true, it scans game-side fields in `MainActivity.k` for the field whose ID matches the current native input view. It tests whether the touch Y coordinate lies above a threshold derived from `g0/g.d - g0/g.e`; on a match it clears the active flag and starts a `p/a` worker, then clears associated input helper flags where applicable. Finally it delegates to `Activity.dispatchTouchEvent`.

This is a separate Activity-level touch interception path; it is not the same as the game canvas's `SurfaceView.onTouchEvent`.

## 8. Confirmed facts vs unresolved details

### Confirmed

- The game uses a native Android `EditText` subclass as a bridge for its custom game-side text field model.
- The model/view association is by integer field ID (`h0/i.s` ↔ `g0/g.a`), not by matching text or coordinates.
- Input mode, max length, position, dimensions, and initial text are configured from the game-side model.
- Text is copied back to the model on change detection and on multiple completion/focus-loss paths.
- The Handler has explicit add/focus/show-keyboard and remove/clear states.
- The input overlay has its own Activity-level touch interception.

### Unresolved / next targets

1. Runtime behavior of `g0/g.onDraw()` remains unverified: the override omits a superclass call, so this static trace does not conclude how the native text is ultimately painted.
2. Android IME action IDs 4/5/6 are treated identically as completion/close events; their user-facing semantic labels are not established by the client code.
3. The global active-view/state slots can be overwritten by a second request before a queued Handler message is processed. This is a structural concurrency risk visible in the shared fields, not a demonstrated runtime race.
4. The Handler's exact thread affinity follows the Looper captured by its implicit constructor; no explicit Looper is supplied. No runtime thread trace was performed.

## 9. Source paths inspected

- `smali/h0/i.smali`: model constructor, `b()`, `c()`, `f(int)`, `i(String)`, and associated model callbacks.
- `smali/g0/g.smali`: native EditText subclass, text synchronization, focus, touch, key and input configuration.
- `smali/g0/f.smali`: IME editor-action listener.
- `smali/p/a.smali`: worker thread dispatch.
- `smali/p/b.smali`: Handler add/remove/keyboard behavior.
- `smali/com/blue/dragonball/MainActivity.smali`: `c(int,g0/g)`, `dispatchTouchEvent`, and root Activity state.
- `smali/h0/b.smali`, `smali/b0/y.smali`, and other direct call sites: callers of `h0/i.c()` observed during cross-reference search.

No game code was modified. No credentials or entered text values were collected or copied into this report.


## 10. Model registration, identity and lifecycle

### 10.1 Registration

MainActivity static initialization creates MainActivity.k as an La0/b wrapper around a java.util.Vector and initializes the monotonically incremented counter MainActivity.l to zero.

Every h0/i constructor:
1. Initializes its text and cursor/configuration defaults.
2. Creates its game-side callback object Z/c with event ID 0x3e8, targeting the model.
3. Adds itself to the Vector held by MainActivity.k.
4. Increments MainActivity.l and stores that value as its immutable model ID h0/i.s.

The native view stores the same ID in g0/g.a. The bridge therefore resolves model/view pairs by integer identity, not by text or position.

### 10.2 Removal and Activity teardown

The only global-list removal found in the scanned source is MainActivity.onDestroy(): it calls removeAllElements() on the Vector, then invokes Process.killProcess(myPid()), followed by the superclass destroy call and billing cleanup. No per-field unregister/remove operation was found in the inspected h0/i paths. Do not infer that individual screen transitions remove models from the registry.

The active native view is tracked separately in static MainActivity.j; its state is tracked in static MainActivity.i. These are single global slots, not a per-model map.

### 10.3 Direct integration points

The original Smali contains direct new-instance h0/i sites in b0/B, b0/g, b0/j, b0/v, h0/b and h0/d. Those callers belong to other screen/helper domains; this report records them only as bridge clients and does not repeat their business logic. Direct h0/i.c() activation calls occur in h0/b, multiple b0/y paths, and the model's own update path h0/i.j(). The b0/y inventory callers are covered by Section 09; login and character-form semantics remain with their respective sections.

h0/i.j() can reopen the native view by calling c() when the shared touch/update flags are active and the model rectangle passes Lf0/a.p(a,b,c,d). This establishes a second activation route through the game-side component update, without requiring the screen-specific caller to create a new model.

## 11. Corrected activation and dispatch sequence

The complete source-level open path is:

1. A screen/helper or the model's own update path calls h0/i.c().
2. h0/i.c() clears the current model text with b(), sets h0/i.e=true, sets the global g0/g.f=true, constructs/configures the native g0/g view, marks it visible and enabled, and assigns the model ID to g0/g.a.
3. It calls MainActivity.c(1, view). MainActivity.c writes static MainActivity.i=1 and MainActivity.j=view, then starts p/a.
4. Both p/a discriminator branches call Looper.prepare() and send an empty message to the Activity's p/b Handler. The worker does not call Looper.loop(); it posts to the already-created Handler.
5. p/b.handleMessage() reads the shared state. For state 1 it adds MainActivity.j to root MainActivity.d, resets i=0, requests focus, sets focusable/focusable-in-touch-mode, and calls InputMethodManager.showSoftInput(view,0).
6. For state 2 it removes the current view from MainActivity.d, resets i=0 and clears MainActivity.j. State 0 performs no add/remove action; other values fall through without a state-specific operation.

Because the Handler reads shared static i/j when its message is handled, not immutable values carried by the message, overlapping open/close requests share one mutable dispatch slot. This is a code-structure observation only; whether it produces a race on a particular device requires runtime testing.

## 12. Additional close and cleanup paths

- g0/f.onEditorAction() closes for IME action IDs 4, 5 or 6. It hides the IME, finds the model by g0/g.a, copies the native text through h0/i.i(), clears h0/i.e, and requests state 2. It also clears the active h0/b helper and applicable b0/y helper input state.
- g0/g.onKeyDown() applies the same synchronization/close path to key codes 66 (Enter) and 4 (Back). Key code 0xB0 is consumed by a dedicated return-true branch; other keys delegate to the superclass.
- g0/g.onFocusChanged(false,...) hides the keyboard, syncs the matching model, requests state 2 and sets the view invisible. On focus gain, it requests the soft keyboard unless Lf0/a.g0 is non-null.
- MainActivity.dispatchTouchEvent() checks global g0/g.f. It matches the active view ID against MainActivity.k, compares event Y with g0/g.d - g0/g.e, and on the qualifying side of that threshold clears the global flag and schedules state 2. It also clears active flags on h0/b and current b0/y input helpers before delegating to Activity.dispatchTouchEvent().
- g0/g.onTouchEvent() scans the registered models and checks a rectangular region associated with the matching field. When the hit test succeeds, it clears the model via h0/i.b() and sets the native EditText text to the empty string. This is a field-local clear path, not a general close.
- M/a.m() is another explicit cleanup path: if a current native view exists, it hides the IME, finds the matching model, copies an empty string into it, clears its active flag, and requests state 2. It then schedules the handler cleanup when a current view remains.
- h0/i.e(0x3e8, ...) invokes h0/i.a(), which deletes the character immediately before the model caret and recalculates the display/cursor state. This is the model callback associated with the constructor-created Z/c object.

## 13. Corrected findings and remaining limits

### Confirmed from original Smali

- h0/i.c() does call MainActivity.c(1, view). The earlier statement in this file that it passed state 0 was incorrect and is superseded by the corrected sequence above.
- The complete client-side add/focus/show-keyboard path is identified through MainActivity.c, p/a and p/b.
- Each h0/i model registers in a global Vector and receives an incrementing ID; the native g0/g view carries the same ID.
- The model registry is cleared in MainActivity.onDestroy(); no per-model removal was found in the inspected paths.
- Several independent paths synchronize text and request state-2 removal.
- The bridge has a global active view and a global state integer, so it supports one active native EditText slot at a time in this implementation.

### Not established

- Actual native text painting behavior, because g0/g.onDraw() omits a superclass call and no runtime inspection was performed.
- Whether every IME action ID corresponds to a distinct user-visible action; the code treats 4, 5 and 6 alike.
- Whether overlapping activation/close calls cause a visible race on device.
- Whether the model Vector grows substantially during a long session; the code shows registration and Activity teardown clearing, but no runtime lifecycle measurements.
- Any behavior of the remote server: this bridge is a local Android/UI integration and the text's eventual business meaning belongs to the calling screen.

## 14. Source paths and evidence scope

In addition to the paths listed above, the corrected cross-reference includes:
- smali/h0/i.smali: constructor registration, native view creation/activation, model callbacks, update-triggered reopen and display/cursor synchronization.
- smali/com/blue/dragonball/MainActivity.smali: static registry, c(int,g0/g), Activity touch dispatch and onDestroy.
- smali/p/a.smali and smali/p/b.smali: worker-to-Handler dispatch and state 0/1/2 behavior.
- smali/g0/g.smali and smali/g0/f.smali: native view text synchronization, focus, touch, key and IME callbacks.
- smali/M/a.smali: explicit native-input cleanup path.
- smali/h0/b.smali, smali/b0/y.smali, smali/b0/B.smali, smali/b0/g.smali, smali/b0/j.smali, smali/b0/v.smali and smali/h0/d.smali: direct model creation/activation integration points; their screen-specific semantics are outside this section.

Evidence remains static Smali from the original APK with SHA-256 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448. No runtime execution, live input testing, packet capture or APK modification was performed.
