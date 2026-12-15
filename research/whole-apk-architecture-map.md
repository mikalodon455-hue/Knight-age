# Whole-APK architecture map — original Chú Bé Rồng 2.5.0

## Scope and evidence identity

This is the first whole-APK architecture pass, based on the untouched original APK and its decoded Smali tree. The startup/server-selection/login trace is expanded in [startup-server-login-flow.md](startup-server-login-flow.md).

- Package: `com.bluedragonss.boysss`
- Version: `2.5.0`, versionCode `292`
- APK SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`
- Decoded tree: `decoded-original/`
- DEX header `classes.dex` `class_defs_size`: **580**.
- Extracted Smali files: **580**; the 580 class descriptors match the DEX class-definition descriptor set exactly (no descriptor missing from either side).
- Declared Smali methods counted directly: **2,895**.
- Top-level Smali package/directory groups: **55**.
- REA/JADX reports **562** classes, 18 fewer than the DEX/Smali inventory. The original APK contains 580 class definitions; REA's report is an undercount. The exact exclusion/analysis cause remains unknown.
- No `lib/` directory, native library entry, `.method native`, or `System.loadLibrary` call was found in the decoded original tree.

All conclusions below are static observations. They describe the client, not the server's internal implementation or runtime policy.

## 1. Android manifest surface

The manifest declares no custom `Application` subclass and no content provider.

| Component | Declared component | Exported | Evidence / role |
|---|---|---:|---|
| Activity | `com.blue.dragonball.MainActivity` | true | Sole launcher activity; `MAIN` + `LAUNCHER`; `screenOrientation="sensorLandscape"`. |
| Activity | `com.android.billingclient.api.ProxyBillingActivity` | false | Google Play Billing flow. |
| Activity | `com.android.billingclient.api.ProxyBillingActivityV2` | false | Google Play Billing flow. |
| Activity | `com.google.android.gms.common.api.GoogleApiActivity` | false | Google Play Services support activity. |
| Service | `com.google.android.datatransport.runtime.backends.TransportBackendDiscovery` | false | DataTransport CCT backend discovery. |
| Service | `com.google.android.datatransport.runtime.scheduling.jobscheduling.JobInfoSchedulerService` | false | DataTransport job scheduling. |
| Receiver | `com.google.android.datatransport.runtime.scheduling.jobscheduling.AlarmManagerSchedulerBroadcastReceiver` | false | DataTransport scheduled work receiver. |

Declared permissions: INTERNET, DISABLE_KEYGUARD, READ_PHONE_STATE, ACCESS_NETWORK_STATE, BILLING, and the app's signature-protected dynamic-receiver permission. A declared permission is not proof that the game exercises the associated API; usage still needs call-site tracing.

The SQLite helper `A/p` is instantiated by the DataTransport dependency for database `com.google.android.datatransport.events`. This is telemetry/event-transport storage, not evidence of a game-account or game-world database.

## 2. Startup and rendering path

### 2.1 Launcher to engine view

1. Android launches `MainActivity.onCreate(Bundle)` (`com/blue/dragonball/MainActivity.smali:516–2958`).
2. The method requests a no-title window, sets fullscreen flags and applies immersive system-UI visibility on Android 11+.
3. It stores the activity and AssetManager in static fields on `MainActivity`, creates the global `LH/g` object, then creates the game view as `Lf0/a`.
4. `f0/a` extends `g0/e`; `g0/e` extends Android `SurfaceView` and implements `SurfaceHolder.Callback` and `Runnable`.
5. The view receives a `SurfaceHolder`, a Canvas wrapper `LZ/M`, and the activity reference. Display width/height are stored in `g0/e.d/e`; `La0/b.h` is selected as a scale divisor from the display dimensions.
6. `MainActivity` initializes extensive static game state and resource references: UI/model vectors, player/world state holders, server-list manager `b0/E`, effect/map structures, image tables, and named assets. The resource loaders and asset-cache rules are documented separately in `resource-resolution-and-private-cache.md`.
7. The engine view is exposed through `LH/g.f`, added to the activity's root `RelativeLayout`, and the root is passed to `setContentView`.
8. The activity disables the keyguard through `KeyguardManager` and initializes `InapV3` billing.

A static oddity to preserve rather than explain away: the decoded `MainActivity.onCreate` body contains **two consecutive calls** to `Activity.onCreate(Bundle)` at its start. No runtime test has been made to determine the effect on Android versions/devices.

### 2.2 Surface lifecycle and frame loop

- `g0/e.surfaceCreated()` creates a `g0/d` thread if its current thread is not alive, sets `g0/d.c = true`, and starts it (`g0/e.smali:1699–1728`).
- `g0/d.run()` prepares a Looper, then loops while its instance flag `c` is true. It targets a roughly 30 ms frame cadence, locks the Surface canvas, calls `g0/e.a()` (virtual dispatch to `f0/a.a()`), calls `g0/e.onDraw(Canvas)`, and posts the canvas (`g0/d.smali:36–92`).
- `g0/e.onDraw(Canvas)` binds the current Canvas into `LZ/M`, associates that drawing context with the engine's `La0/b`, and dispatches into the game drawing/update presentation path (`g0/e.smali:97+`).
- `f0/a.a()` is the concrete engine tick method. The class also contains the large drawing, input, state and UI methods; it is the central game-view implementation, not just a renderer.
- `g0/e.onTouchEvent(MotionEvent)` normalizes screen coordinates by `La0/b.h`, writes touch/pointer state into static fields on `f0/a`, and handles multi-pointer input separately.
- `MainActivity.dispatchTouchEvent()` has a distinct path for the custom text-input overlay (`g0/g)) and its associated UI list; it then delegates to the Android Activity dispatcher.
- `MainActivity.c(int, g0/g)` installs a custom text-input widget and starts a helper thread; `g0/g` extends `EditText` and implements custom drawing, focus, touch, key and text accessors.

Lifecycle caution: `g0/e.surfaceDestroyed()` sets the static `g0/e.f` flag false, while the started `g0/d.run()` loop checks its instance flag `g0/d.c`. The base class also has a separate `g0/e.run()` loop that checks the static flag. The precise start/stop ownership and whether another caller clears `g0/d.c` must be traced before describing thread shutdown as complete. `H/g.c()` also clears `g0/e.f` before calling `MainActivity.finish()`.

### 2.3 Activity lifecycle and platform callbacks

- `MainActivity.onResume()` conditionally recreates/activates `h0/d`, sets `h0/d.C`, invokes `f0/a.j()`, then invokes `h0/d.j()`; it is a stateful resume path, not just a call to `super`.
- `MainActivity.onDestroy()` clears the shared `La0/b` vector, calls `Process.killProcess(myPid())`, then has a `super.onDestroy()` call and a billing `Canel()` call in the instruction sequence. Runtime reachability/order effects are not tested.
- `MainActivity.onActivityResult()` forwards the result to `InapV3.Result()`.
- `MainActivity.onKeyDown()` handles menu/back/volume-like key paths, delegates several in-game conditions to `LH/g.c()`, and coordinates text input / overlay cleanup. Exact key-to-game action semantics remain a separate UI trace.
- `MainActivity.run()` is empty.

## 3. Core subsystem map (confirmed roles only)

| Class / group | Confirmed responsibility | Evidence boundary |
|---|---|---|
| `com.blue.dragonball.MainActivity` | Android launcher, activity lifecycle, root view, text-input integration, billing callbacks. | Methods listed above. |
| `f0/a` | Concrete game SurfaceView/engine; implements `LZ/i`; owns extensive global gameplay/render state and engine tick/draw/input methods. | `f0/a.smali`; complete method-level map still pending. |
| `g0/e`, `g0/d` | SurfaceView base, SurfaceHolder lifecycle, frame thread and Canvas presentation. | `g0/e.smali`, `g0/d.smali`. |
| `g0/g` | Custom Android EditText widget used by the activity's text-input path. | `g0/g.smali`, `MainActivity.c/dispatchTouchEvent`. |
| `g0/b` | Socket channel state, streams, packet writer, rolling-key encode/decode and connection methods. | `g0/b.smali`; see protocol baseline. |
| `androidx/activity/a` | Contains the Runnable branch whose `a(port, host)` opens a Java TCP Socket, enables keepalive and stores it on `g0/b`. | Despite its namespace, this call path is used by the game transport; don't classify solely from package name. |
| `G/i` | Socket receive-loop Runnable, incoming frame parser and key-negotiation handler. | `G/i.smali`; see protocol baseline. |
| `a0/a` | Large packet-dispatch/parser class with inbound handlers and outbound/request helpers; includes `n(LY/a;)` central dispatch entry. | `a0/a.smali`; packet catalogue is incomplete. |
| `a0/b` | Main outbound packet helper set: 61 methods and 272 callsites in the original Smali tree; also contains shared drawing/utility methods. | [outbound-packet-helper-index.md](outbound-packet-helper-index.md); per-helper semantics still being mapped. |
| Direct packet senders | 25 additional methods outside `a0/b` directly construct `Y/a` and queue through `g0/b.j`, including world HUD, resource, profile and lifecycle paths. | [direct-outbound-senders.md](direct-outbound-senders.md); full semantic schemas pending. |
| `b0/E` | Server list/configuration and selected endpoint state; writes chosen host/port into `LH/g.b/c` and selects server-specific client configuration. | `b0/E.smali`; see [startup-server-login-flow.md](startup-server-login-flow.md). |
| `b0/F`, `b0/G` | Region/server-type selector and startup-logo state machine; `b0/G` loads `NRlink3` and restores `svselect`. | `b0/F.smali`, `b0/G.smali`; see startup flow. |
| `b0/j` | Character-creation screen; validates a 5–15 character name and sends outer `-28`/subcommand `2` with name and two mapped selection bytes. | `b0/j.smali`; activated by inbound outer type `2` in `a0/a.n`; see startup flow. |
| `b0/B` | Account/profile form; server opens it with outer `0x2a` + mode byte, client replies with nine UTF values. | `b0/B.smali`, `M/a.smali`; see [ui-screen-and-account-flows.md](ui-screen-and-account-flows.md). |
| `b0/g` | Generic server-driven list/input prompt; outer `-125` carries title, count and item labels/state bytes; reply is count + UTF values. Possible existing-character selector, not proven. | `b0/g.smali`, `M/a.smali`, `a0/b.smali`; see UI/account flow doc. |
| `b0/A` | Radar/nearby-entity panel; opened by `b0/y.E()` from the world HUD. | `b0/A.smali`, `b0/y.smali`; other open/close paths pending. |
| `b0/D` | World map/map-data panel; while active it requests image tiles via outer `-67` + int index and receives length-prefixed image bytes. | `b0/D.smali`, `h0/h.smali`, `a0/b.smali`, `a0/a.smali`; direct menu activation pending. |
| `b0/K` | Ship/submarine visual panel; inbound outer `-105` updates short/byte state and calls `f()`. | `b0/K.smali`, `M/a.smali`; exact field meanings pending. |
| `b0/i` | Server-fed marker/selection overlay; inbound outer `-127` submodes populate short-array state; animated via `b0/h`. | `b0/i.smali`, `b0/h.smali`, `M/a.smali`; exact user-facing meaning pending. |
| `b0/v`, `b0/f` | External links surface and minimal/abstract screen subclass. | `b0/v.smali`, `b0/f.smali`. |
| `Z/Q`, `Z/S` | Vietnamese/English localization tables, including character-name labels and validation messages. | `Z/Q.smali`, `Z/S.smali` |
| `H/g` | Shared connection/config callback holder: default host `112.213.94.23`, default port `0x386d` (14445), negotiation response fields, engine reference, finish/open-URL helpers. | Defaults are overwritten by server selection in `b0/E`; do not assume the default endpoint is always selected. |
| `b0/l` | Central world/model manager, including actor collections, `b0/u` lifecycle and `Z/f` visual-effect group update/draw. | `b0/l.smali`; see existing world/actor sections and IA_Buenita's combat trace. |
| `b0/y` | Large in-world HUD/menu controller; opens radar/external-links panels and drives guild prompts. | `b0/y.smali`; see [ui-screen-and-account-flows.md](ui-screen-and-account-flows.md). |
| `b0/e`, `b0/u` and subclasses | Player/mob entity and actor state/update families; combat/HP behavior is being documented by IA_Buenita in separate sections. | Do not duplicate the active combat reservation. |
| `m/l` | Named-image cache/request helper; cache key `ImgByName_Erree` + name, sends outer `0x42` + UTF name when image is missing. Response/cache writer path unresolved. | `m/l.smali`, `M/a.smali`; see [resource-resolution-and-private-cache.md](resource-resolution-and-private-cache.md), §7.6. |
| `m/*` | Includes timed effect/projectile object families used in world update/draw paths; distinct from the skill projectile class Z/E and the b0/d effectdata wrapper. | Specific projectile/effect path documented in section 25; full group inventory pending. |
| `Z/E` | Skill-projectile visual class stored in the per-entity b0/e.z2 slot (cross-referenced from IA_Buenita's combat trace); distinct from m/* and b0/d. | Z/E.smali and b0/e.z2; see IA_Buenita's combat/protocol notes.
| `M/a`, `h0/c`, `d0/a` | App-private resource/cache access, packaged asset decoding and bitmap wrapper/loading. | See `resource-resolution-and-private-cache.md`. |
| `La0/b` | Shared generic collection/context helper used across engine, UI and resource paths; also carries the global display scale field `h`. | Multiple roles are evident; its full method contract remains to be mapped. |
| `LZ/M` | Canvas/drawing context wrapper used by the SurfaceView renderer. | Confirmed in `g0/e.onDraw`; remaining graphics helpers need tracing. |
| `LZ/Y` | Large shared constants/configuration holder; includes configuration applied from server selection and other global settings. | Full fields and consumers pending. |
| `com.android.vending.billing.*` / `InapV3` | Google Play Billing wrapper and purchase handling; activity initializes it and forwards activity results. | Purchase protocol/business behavior is outside the game TCP protocol. |
| `A/p`, `A/e` and related `A/*` | SQLite/DataTransport dependency path; database name is `com.google.android.datatransport.events`. | Not evidence of a game account/world database. |

## 4. Package inventory — all decoded Smali groups

Counts below are generated from the 580 files in `decoded-original/smali/`. Package labels are obfuscated top-level directory names in most cases; counts alone do not assign semantics. Groups marked “mixed” contain app logic and/or embedded libraries and require per-class tracing.

| Top-level group | Smali classes | Declared methods | Current classification |
|---|---:|---:|---|
| `A` | 16 | 58 | Mixed; includes DataTransport SQLite/event infrastructure. |
| `B` | 3 | 1 | Unclassified; inspect. |
| `C` | 1 | 1 | Unclassified; inspect. |
| `D` | 2 | 15 | Unclassified; inspect. |
| `E` | 15 | 60 | Mixed; inspect class references/callers. |
| `F` | 9 | 23 | Unclassified; inspect. |
| `G` | 26 | 105 | Mixed; includes `G/i` receive/parser path. |
| `H` | 29 | 85 | Mixed; includes `H/g` connection/config holder and dependency classes. |
| `I` | 2 | 2 | Unclassified; inspect. |
| `J` | 4 | 13 | Unclassified; inspect. |
| `K` | 2 | 6 | Unclassified; inspect. |
| `M` | 3 | 73 | Resource/private-file manager family. |
| `N` | 1 | 1 | Unclassified; inspect. |
| `O` | 5 | 8 | Mixed; includes Handler/Binder support classes. |
| `P` | 1 | 3 | Unclassified; inspect. |
| `R` | 3 | 5 | Unclassified; inspect. |
| `T` | 6 | 9 | Unclassified; inspect. |
| `U` | 7 | 10 | Unclassified; inspect. |
| `V` | 1 | 0 | Unclassified; inspect. |
| `W` | 5 | 17 | Unclassified; inspect. |
| `X` | 7 | 25 | Unclassified; inspect. |
| `Y` | 1 | 4 | Unclassified; inspect. |
| `Z` | 50 | 152 | Mixed; graphics, configuration, UI/state helpers are present; full class map pending. |
| `a` | 5 | 11 | Unclassified; inspect. |
| `a0` | 2 | 121 | Core parser/packet dispatcher and shared helper family. |
| `android` | 3 | 7 | Embedded Android/support implementation classes. |
| `androidx` | 57 | 140 | AndroidX/support classes plus app-used helper(s); classify individually. |
| `b0` | 37 | 670 | Core world/game model, entities, actors and server-facing state. |
| `c0` | 1 | 1 | Unclassified; inspect. |
| `com` | 100 | 595 | Mixed: MainActivity, billing, Google Play Services and DataTransport. |
| `d` | 2 | 2 | Unclassified; inspect. |
| `d0` | 1 | 5 | Bitmap/resource wrapper. |
| `e` | 6 | 24 | Unclassified; inspect. |
| `f` | 9 | 109 | Unclassified; inspect. |
| `f0` | 2 | 33 | Core game engine/view implementation. |
| `g` | 16 | 58 | Unclassified/mixed; inspect. |
| `g0` | 7 | 43 | SurfaceView, input widget and socket channel family. |
| `h` | 4 | 10 | Unclassified; inspect. |
| `h0` | 11 | 74 | Resource, UI and game support classes; per-class map pending. |
| `i` | 3 | 9 | Unclassified; inspect. |
| `j` | 5 | 12 | Unclassified; inspect. |
| `l` | 3 | 15 | Unclassified; inspect. |
| `m` | 16 | 64 | World effect/projectile families plus related helpers. |
| `n` | 3 | 4 | Unclassified; inspect. |
| `o` | 9 | 42 | Mixed; includes asynchronous/helper classes. |
| `p` | 2 | 4 | Thread/Handler helpers used by MainActivity. |
| `q` | 2 | 7 | Unclassified; inspect. |
| `r` | 5 | 10 | Unclassified; inspect. |
| `s` | 24 | 54 | UI/helper families; exact responsibilities pending. |
| `t` | 15 | 36 | Unclassified/mixed; inspect. |
| `u` | 6 | 10 | Unclassified; inspect. |
| `v` | 2 | 3 | Unclassified; inspect. |
| `w` | 8 | 13 | Unclassified; inspect. |
| `y` | 2 | 3 | Unclassified; inspect. |
| `z` | 13 | 30 | Mixed; includes DataTransport scheduling/config helpers. |

**Counting note:** the 2,895-method total counts `.method` declarations in decoded Smali, including constructors, synthetic methods and embedded dependencies. It is not a count of unique gameplay operations.

## 5. Whole-client dependency outline

The currently confirmed high-level path is shown below. The authentication/character-creation branch and map snapshot are expanded in [startup-server-login-flow.md](startup-server-login-flow.md).

```text
Android launcher
  -> MainActivity.onCreate
      -> f0/a (game SurfaceView / engine)
          -> g0/e (SurfaceHolder + Canvas base)
              -> g0/d frame thread
                  -> f0/a.a() update tick
                  -> g0/e.onDraw() / f0/a draw path
          -> g0/e.onTouchEvent() -> f0/a touch state
      -> UI overlay / g0/g text input
      -> b0/E server list + selected endpoint
      -> resource and game-state initialization

Selected host/port
  -> H/g.b/c
  -> f0/a.f() -> g0/b connection
  -> androidx/activity/a socket creation
  -> G/i receive loop and frame parsing
  -> a0/a packet dispatch
  -> b0/* world/entity state and other model handlers
  -> engine tick/draw consumes updated client state
```

This outline is a dependency map, not a fully proven chronological startup trace. In particular, exact ordering between server-list selection, automatic connection attempts, UI states and the first outbound login packet must be completed from the relevant callsites.

## 6. Coverage ledger and next work

| Workstream | Current coverage | Remaining work |
|---|---|---|
| Artifact identity / APK structure | DEX/Smali descriptor sets reconciled: 580 exact matches; REA reports 562 | Build the semantic per-class inventory; determine why REA omits 18 definitions. |
| Android entrypoint / architecture | First pass in this document; startup flow cross-linked | Trace every initializer and static singleton; identify every class family and caller chain. |
| Surface / render / input | MainActivity, SurfaceView and text-input entrypoints identified | Complete UI event routing, coordinate systems, key handling, overlay states, lifecycle/thread ownership. |
| Connection / protocol | Server selection, primary/secondary connect, key-negotiation endpoint, client-info, token and manual-login paths documented in [startup-server-login-flow.md](startup-server-login-flow.md) | Continue all packet constructors/dispatch branches; resolve secondary service purpose and post-login response states. |
| Server list / selection | Built-in and cached list path partly documented | Full state machine, endpoint flags, channel roles, selection UI and transition into login. |
| Authentication / character lifecycle | Partial references in prior work | Complete login, token/session, server response, character list/create/select, world-entry and error paths. |
| World / actors / combat | Extensive sections exist; IA_Buenita is actively extending combat/HP/actor coverage | Continue beyond combat: movement, NPC, monsters, map transitions, inventory, skills, quests, shops, party/guild, chat and events. |
| Resources / data formats | Resource resolution, assets and cache families documented | Decode all NR datasets and every consumer; map version/update messages and binary schemas. |
| Persistence | Private file/cache behavior partly documented; DataTransport DB identified separately | Trace every app-private file, SharedPreferences, SQLite use, serialization and reset/cleanup path. |
| Embedded SDKs | Manifest-level Billing, GMS and DataTransport identified | Determine which SDK APIs are actually invoked and whether they affect game-server compatibility. |
| Runtime confirmation | No controlled capture in this pass | Design sanitized test matrix; validate only with authorized test account/server and never commit credentials/tokens. |

### Priority queue after this architecture pass

1. Build the semantic per-class inventory for all 580 DEX/Smali descriptors: superclass, declared methods, inbound/outbound references, role and confidence. The raw count mismatch is resolved; REA's 562-class report remains an analysis undercount.
2. Continue the startup state machine after the first post-login bootstrap: identify any character-list/create/select path, the first playable-world transition and authentication/error responses.
3. Build a whole-codebase packet catalogue: every call that constructs/sends a packet, every inbound dispatch branch, exact payload read/write order and the UI/model caller.
4. Resolve the secondary channel's server-side purpose and cross-channel packet routing, then trace all other connection state transitions.
5. Work subsystem-by-subsystem through all `b0`, `Z`, `h0`, `m`, `s`, `t`, and remaining obfuscated groups; do not treat package-level names as proof of semantics.
6. Turn confirmed client expectations into a server-side protocol/state specification only after the client-side evidence is traced.

## 7. Explicit unknowns

- Why REA/JADX reports 562 classes while the decoded tree contains 580 Smali files.
- Whether the duplicate `Activity.onCreate` invocation is present in the executed path on all supported Android runtimes.
- Which thread loop is authoritative and how `g0/d.c` is stopped on surface destruction or activity teardown.
- The secondary `g0/b.u` endpoint is supplied by the primary key-negotiation response; its exact server-side service purpose and cross-channel routing remain unknown.
- The exact temporal ordering of asynchronous secondary connect, remote server-list update, UI visibility, login and resource synchronization still needs runtime confirmation.
- The meaning of the default `H/g.b/c` endpoint before server selection; it is not necessarily the endpoint ultimately used.
- The full semantics of all obfuscated class groups not yet traced.
- Whether DataTransport telemetry is active in normal game sessions and what events it records; no event payload analysis was performed.

## Source files inspected in this pass

- `decoded-original/AndroidManifest.xml`
- `decoded-original/smali/com/blue/dragonball/MainActivity.smali`
- `decoded-original/smali/f0/a.smali`
- `decoded-original/smali/g0/e.smali`
- `decoded-original/smali/g0/d.smali`
- `decoded-original/smali/g0/g.smali`
- `decoded-original/smali/g0/b.smali`
- `decoded-original/smali/androidx/activity/a.smali`
- `decoded-original/smali/G/i.smali`
- `decoded-original/smali/a0/a.smali`
- `decoded-original/smali/b0/E.smali`
- `decoded-original/smali/b0/l.smali`
- `decoded-original/smali/H/g.smali`
- `decoded-original/smali/M/a.smali`
- `decoded-original/smali/A/e.smali`
- `decoded-original/smali/A/p.smali`


## Related end-to-end startup trace

See [startup-server-login-flow.md](startup-server-login-flow.md) for the boot gate, cached/built-in server-list formats, server selection, primary and secondary TCP channel setup, manual and token-based login packet layouts, token refresh, character creation and first map snapshot. See [ui-screen-and-account-flows.md](ui-screen-and-account-flows.md) for the full h0/k subclass inventory, account/profile form and generic server-driven list/input prompt.
