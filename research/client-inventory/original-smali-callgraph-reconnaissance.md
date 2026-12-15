# Original Smali call-graph reconnaissance

## Source and method

Source is the original decoded tree for Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

A static pass scanned every `.smali` file and counted invocation instructions matching an in-APK class descriptor and method reference. This is a syntactic call-reference graph, not a fully resolved runtime call graph: reflection, virtual dispatch, callbacks, dynamic class loading and data-dependent paths may not be represented accurately.

## Graph size

- 580 declared Smali classes.
- 28,421 invocation references across the tree (including platform and library targets).
- 3,913 distinct source-class → target-class pairs across all targets.
- 15,861 invocation references whose source and target are both declared in the APK tree.
- 1,771 distinct in-APK source-class → target-class pairs.

Counts are instruction occurrences, not counts of unique methods or executed calls.

## Highest in-degree in the in-APK graph

These classes receive the most direct invocation references from other classes:

| Target descriptor | Call references | Initial interpretation |
|---|---:|---|
| `Lb0/e;` | 2,580 | Major game-state/entity hub; exact field semantics require per-flow tracing. |
| `La0/b;` | 2,035 | Message-building / transport-facing facade referenced by game systems. |
| `LY/a;` | 1,413 | Shared message/packet container and stream wrapper. |
| `LM/a;` | 809 | Resource/cache utility family referenced by game code; some methods also resemble platform parcel helpers, so classify by method rather than class name alone. |
| `Lb0/l;` | 725 | Major world/entity manager. |
| `Lh0/j;` | 547 | Frequently used UI/model component; detailed role remains to be mapped. |
| `Lf0/a;` | 526 | Main game surface/controller class. |
| `Lb0/y;` | 501 | High-connectivity game class; semantic role remains open in this pass. |
| `Lh0/g;` | 403 | Shared collection/model helper used by UI/game code. |
| `LZ/c;` | 343 | Reusable game control component; its event dispatch has already been traced in server selection research. |

## Highest out-degree in the in-APK graph

These classes contain the most direct invocation references to other in-APK classes:

| Source descriptor | Call references | Initial interpretation |
|---|---:|---|
| `La0/a;` | 2,634 | Large inbound packet parser/dispatcher; many feature handlers converge here. |
| `Lb0/y;` | 2,610 | Very high-connectivity class; requires decomposition by method before assigning one subsystem. |
| `Lb0/l;` | 1,868 | World/entity manager with broad update, draw and state interactions. |
| `Lb0/e;` | 964 | Major game-state/entity class. |
| `Lcom/google/android/gms/internal/play_billing/Q;` | 643 | Embedded Play Billing implementation; not first-party game logic. |
| `LM/a;` | 600 | Shared resource/utility path; method-level attribution required. |
| `Lf0/a;` | 445 | Game surface/controller. |
| `La0/b;` | 331 | Outbound message-building facade. |
| `Lb0/E;` | 176 | Server-selection/login screen class. |
| `LZ/c;` | 158 | Reusable UI control. |

## Architecture implications

1. **Parser-to-state convergence:** `a0/a` has the highest outgoing invocation count and calls into a broad set of game systems. A full client map should enumerate each outer opcode, delegated handler, fields written and downstream consumer rather than treating `a0/a` as one feature.
2. **State hub concentration:** `b0/e`, `b0/l` and `b0/y` are high-connectivity classes. Their methods need to be split into functional clusters (entity lifecycle, update loop, world state, rendering, UI callbacks, etc.) before their fields can be given semantic names.
3. **Transport boundary:** `LY/a` and `a0/b` are heavily referenced shared abstractions. Keep the packet container, outbound serialization facade, socket transport and server-side behavior as distinct layers.
4. **Dependency contamination:** the raw graph includes Play Billing, Google Play Services and DataTransport classes. Do not treat all high-degree classes or all one-letter packages as game logic.
5. **Method-level evidence is mandatory:** a single class may mix unrelated helper methods or library code after obfuscation/merging. Use exact method descriptors and callsites for each conclusion.

## Next graph passes

- Build a method-to-method graph for the first-party classes, not only a class-to-class graph.
- Annotate outer packet opcode → parser branch → handler method → state fields → UI/world consumer.
- Partition `b0/y`, `b0/e`, `b0/l` by method call clusters and data ownership.
- Exclude confirmed AndroidX, Google Play Services, DataTransport and Billing code before computing first-party-only centrality.
- Compare the graph against runtime traces only when a controlled original-client session is available.

This is reconnaissance for navigation and coverage. It is not a claim that the call graph or the whole client is fully understood.


## Mixed-use class and namespace exceptions

The package graph contains several classes whose code paths cross first-party/dependency boundaries:

- `androidx/activity/a`: one constructor/mode is an AndroidX ActivityResult callback; another is the game's TCP connect Runnable used by `g0/b.f()`.
- `G/i` and `G/m`: multi-mode Runnable classes with Google Play Services branches and game transport modes (reader mode 4 and writer mode 2).
- `M/a`: first-party file-store/audio methods plus `M/a.F()`, which is called by the CCT backend initializer to interleave obfuscated telemetry endpoint strings.
- `com/`: 100 classes, but only one is the game's `com/blue/dragonball/MainActivity`; the rest are Google/Android Billing classes in the inspected tree.

These exceptions mean a package-prefix filter can incorrectly remove game transport code or incorrectly include library code. Any first-party-only graph should exclude or include by class/method mode and callsite, not directory name alone. Supporting details are in [embedded Android integrations](embedded-android-integrations.md).


### `M/a` method-family breakdown

`M/a` is a high-connectivity utility class with unrelated responsibilities; treat it as a method-family container rather than a single subsystem:

| Method family | Observed responsibility |
|---|---|
| `C/D/E` | Read app-private version-suffixed files as bytes, one-byte values or UTF-8 strings. |
| `Y/Z/a0/e` | Write app-private files and perform the global cleanup/preservation pass. |
| `b` | Prepends the two private/loopback server entries to the default server-list string. |
| `F(String,String)` | Interleaves obfuscated strings; called by the CCT telemetry initializer to assemble its endpoint. |
| `K(index,boolean)` | Starts/stops the indexed MediaPlayer. |
| `L(sampleId)` | Plays a SoundPool sample subject to the temporary effect throttle. |
| `V(packet)` | Handles selected server responses, including per-server username storage and saved-credential auto-login branches. |

This class explains why a class-level call graph alone can be misleading: a single hub contains persistence, server selection, audio, telemetry-string decoding and login orchestration. Use the subsystem documents for the detailed behavior of each method family.


### `b0/E` server-selection method family

`b0/E` is another central first-party class:
- Constructor selects the client-type-dependent default IP/DNS list and appends the two local/private entries through `M/a.b()`.
- `m(String)` parses and serializes a comma-separated server list into `NRlink3` / `NRlink_extra`.
- `i()` applies the selected name/host/port/type fields and hands off to `f0/a.f()` for connection startup.
- `k(index, persist)` changes the selected index and optionally persists `svselect`.
- `j()` handles selected-server account state and the login-form/auto-login decision.
- `n()` builds the server-selection UI and checks the per-server `userAo{index}` value.

See [embedded server endpoints](server-endpoint-inventory.md) for the actual default literals and parser layout.
