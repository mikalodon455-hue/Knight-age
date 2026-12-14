# Android text-input bridge — Chú Bé Rồng 2.5.0

**Status:** static Smali trace of the original APK; initial scope completed, with one activation-path question still open.  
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
10. Initially sets the view invisible and disabled, stores it in `h0/i.t`, assigns the logical field ID `s` to `g0/g.a`, and calls `MainActivity.c(0, view)`.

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

The currently observed direct call from `h0/i.c()` is `MainActivity.c(0, view)`, which stores the reference but does not itself add the view or show the keyboard. Close paths call state 2. The complete caller that transitions this handler to state 1 has not yet been identified in this bounded trace; do not claim that the view is always added at the point of construction.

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

1. Identify all call sites that set `MainActivity.i=1` or call `MainActivity.c(1, view)`; the initial creation path observed here passes state 0.
2. Trace how `h0/i` instances are registered in `MainActivity.k` and how each screen decides to call `h0/i.c()`.
3. Inspect `g0/g.onDraw` behavior under Android lifecycle to understand why it omits `super.onDraw` and whether text is drawn by the platform or another overlay path.
4. Confirm the semantics of each IME action code and the additional cleanup branches without assuming every input field uses the same policy.
5. Trace the `p/a` discriminator and `p/b` state transitions end-to-end to distinguish UI-thread requirements from the worker-thread wrapper.

## 9. Source paths inspected

- `smali/h0/i.smali`: model constructor, `b()`, `c()`, `f(int)`, `i(String)`, and associated model callbacks.
- `smali/g0/g.smali`: native EditText subclass, text synchronization, focus, touch, key and input configuration.
- `smali/g0/f.smali`: IME editor-action listener.
- `smali/p/a.smali`: worker thread dispatch.
- `smali/p/b.smali`: Handler add/remove/keyboard behavior.
- `smali/com/blue/dragonball/MainActivity.smali`: `c(int,g0/g)`, `dispatchTouchEvent`, and root Activity state.
- `smali/h0/b.smali`, `smali/b0/y.smali`, and other direct call sites: callers of `h0/i.c()` observed during cross-reference search.

No game code was modified. No credentials or entered text values were collected or copied into this report.
