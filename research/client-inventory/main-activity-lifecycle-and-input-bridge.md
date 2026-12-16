# MainActivity lifecycle, root view and Android input bridge

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 APK, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

This report covers the Android Activity boundary only. It complements:
- [Original APK structural inventory](original-apk-structural-inventory.md) — manifest, launcher, orientation and permission baseline.
- [Embedded Android integrations](embedded-android-integrations.md) — Google Play Billing lifecycle and purchase handoff.
- [Game-surface frame tick](game-surface-frame-tick-f0-a.md) — game frame thread and per-frame update orchestration.
- [Audio subsystem](audio-subsystem.md) and [internal file store](internal-file-store.md) — shared services used by the game.

Primary source: `smali/com/blue/dragonball/MainActivity.smali`.

## 1. Activity startup and root view

`MainActivity.onCreate(Bundle)` performs the following visible setup:

1. Calls `Activity.onCreate(Bundle)` twice in succession in the decoded Smali. This is the literal instruction sequence in the original decoded file; it is recorded as an unusual/possibly defective call pattern, not silently normalized.
2. Requests a titleless window and applies the fullscreen window flag `0x400`.
3. On Android API 30+, obtains the decor view and sets system UI visibility to `0x1706`; the compatibility branch calls the corresponding window helper. The manifest independently declares `sensorLandscape`; fullscreen UI and requested orientation are separate mechanisms.
4. Stores the Activity and AssetManager in static fields used by game classes.
5. Constructs the concrete game SurfaceView `f0/a`, initializes its Paint-backed `Z/M` helper, obtains its SurfaceHolder, stores the Activity reference and constructs the frame thread `g0/d`.
6. Reads physical display width and height and derives the game's internal scale/layout values, including `a0/b.h`. The branch uses several width/height thresholds and integer divisors; this is a logical-resolution adaptation, not a change to the Android activity orientation.
7. Constructs shared controller objects, including `b0/y`, server-selection `b0/E`, world-map panel `b0/D`, and login UI `h0/d` during the later setup sequence.
8. Builds the root Android view hierarchy using `RelativeLayout` and `ScrollView`, installs it with `setContentView`, and marks the relevant containers focusable and focusable-in-touch-mode.
9. Publishes the Activity/AssetManager references to the game surface and file/resource helper.
10. Acquires the KeyguardManager lock through `newKeyguardLock(...).disableKeyguard()`.
11. Initializes the embedded `InapV3` billing helper with the Activity.

The exact child insertion order and all layout dimensions are in the long `onCreate` body; this report records the subsystem handoffs rather than reproducing every Android layout instruction.

## 2. Activity-level billing callbacks

Two static methods are billing bridges and are documented in detail in the embedded Android integrations report:

- `MainActivity.a()` calls `InapV3.instance().handleAllPurchases()` inside a broad `Exception` catch.
- `MainActivity.b(LY/a)` reads a UTF purchase token/string, consumes two following bytes, and calls `InapV3.consumePurchase(value)`, also under a broad `Exception` catch.

These are not ordinary gameplay UI callbacks. They bridge the game packet layer to the embedded billing component. No purchase verification or server-side receipt validation is established by these two methods.

## 3. Native text-input bridge

`MainActivity.c(int, g0/g)` stores a numeric input mode and the active custom EditText reference in static fields, then starts a new `p/a` thread with constructor mode 0. The `p/a.run()` implementation prepares a Looper and sends an empty message to the Activity's `p/b` Handler; its constructor mode does not select the UI operation. The Handler reads the shared `MainActivity.i` value:
- 1: adds the custom `g0/g` EditText to the overlay `RelativeLayout`, resets the mode, requests focus, enables focus-in-touch-mode and asks `InputMethodManager.showSoftInput(...)` to display the keyboard;
- 2: removes the active EditText from the overlay, resets the mode and clears the active EditText reference;
- 0 or another value: performs no overlay operation.

This resolves the helper boundary: `p/a` is a message-posting Thread wrapper; `p/b` performs the actual view/IME operation on the Handler's Looper. The Activity-side entry into the keyboard/input bridge is therefore asynchronous and mode-driven.

`MainActivity.dispatchTouchEvent(MotionEvent)` has a special path only while `g0/g.f` indicates that the custom text input is active:
- iterates the registered `h0/i` input-field objects in the global `La0/b` collection;
- matches the field's ID to the active `g0/g.a` ID;
- compares the touch Y coordinate with the custom input widget's screen position derived from `g0/g.d - g0/g.e`;
- when the touch is above that boundary, clears the active-input flag and starts the Activity's `p/a` helper thread with mode 1;
- clears active flags on the shared keyboard/input helper objects attached to the main and secondary `b0/y` controllers;
- then delegates to `Activity.dispatchTouchEvent`.

This is an overlay/soft-keyboard focus handoff. It is separate from the game's raw SurfaceView touch gesture state machine documented in the protocol research.

## 4. Key handling and resume behavior

`MainActivity.onKeyDown(keyCode,event)` contains three relevant paths:

- Menu, Back and key code `0xB0` enter a common branch. If a floating dialog/controller overlay is active, the event is consumed. If the custom text input is active, it clears the active flag, sets input mode 2, starts a `p/a` helper thread and calls `MainActivity.c(2, activeEditText)`; it then clears the active flags on the keyboard helper objects attached to the primary and secondary UI controllers. The method returns true for this branch.
- Key code 3 (Home) conditionally invokes `LH/g.c()` unless the active UI/world transition guards suppress it. The exact user-visible behavior of that helper is not assigned here.
- Other keys delegate to `Activity.onKeyDown`.

`MainActivity.onResume()` checks the static restoration flag `f0/a.i1`. When set, it ensures the login UI object `h0/d` exists, clears the restoration flag, sets `h0/d.C=true`, clears the global transient message/dialog state with `f0/a.j()`, calls `h0/d.j()` to refresh the login/account UI, then delegates to `Activity.onResume()`.

This confirms an Activity-resume path that can reconstruct/refresh the login UI. It does not prove that every resume returns to login; the path is guarded by `f0/a.i1`.

## 5. Destruction order and lifecycle caveat

`MainActivity.onDestroy()` performs this instruction sequence:
1. clears the global packet/message vector `MainActivity.k`;
2. calls `Process.myPid()` and `Process.killProcess(pid)`;
3. calls `Activity.onDestroy()`;
4. obtains the billing singleton and calls `InapV3.Canel()`.

The explicit process-kill call occurs before the superclass and billing cleanup calls. Those later instructions are present in Smali, but normal process termination may prevent them from completing. This should be treated as a lifecycle/cleanup hazard, not as proof that the billing service is always cleanly disconnected.

The Activity's own `run()` method is empty; it is not the game frame loop. The frame loop is `g0/d.run()`, attached to the SurfaceView.

## 6. Confirmed vs unresolved

**Confirmed statically**
- The manifest launcher is `MainActivity`; the Activity creates and hosts the game SurfaceView.
- Startup applies fullscreen/system UI flags, obtains display dimensions, initializes game controllers and builds the Android root view.
- The Activity publishes shared Activity/AssetManager references and initializes the billing integration.
- Text-input focus/overlay handling is mediated by `g0/g`, the registered `h0/i` fields and a `p/a` helper thread.
- Activity resume can restore the login UI under a static guard.
- Destruction calls `killProcess` before the later superclass and billing-cancel calls.
- `MainActivity.run()` is empty; the game frame thread is elsewhere.

**Unresolved**
- Exact semantics of every display-scale threshold and all root-view child dimensions.
- Whether the unusual helper Thread/Looper construction is required on all supported Android versions; its visible Handler operations are now mapped.
- Whether the duplicate `super.onCreate` invocation is present in the original source or is a build/bytecode artifact; the APK Smali itself contains two calls.
- Whether process-kill ordering causes a reproducible billing cleanup leak on target Android versions.
- Full Activity pause/stop/configuration-change behavior: no custom `onPause`, `onStop` or `onConfigurationChanged` override is declared in this class.

No APK, Smali, workflow or runtime behavior was modified or tested.
