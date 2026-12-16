# Original client inventory — APK container, manifest, code and assets

## Scope and evidence

This is a first-pass structural inventory of the **original** Chú Bé Rồng Online APK, not a description of the optimized/rebuilt APK.

- Package: `com.bluedragonss.boysss`
- Version: `2.5.0`, versionCode `292`
- Original APK SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`
- Source artifact: GitHub Actions artifact `chube-rong-2.5.0-optimized-test`, run `49443539419`, artifact ID `16835765677`
- Decoded tree: `decoded-project-original.zip` → `decoded-original/`
- Tool metadata: Apktool `3.0.3`; minSdk `24`; targetSdk `35`

The SHA above is the original input APK hash recorded in the artifact. The optimized APK in the same artifact has a different hash and is not used as the primary source in this inventory.

## APK container

Direct inspection of `input/game-original.apk`:

| Property | Observation |
|---|---|
| ZIP entries | 3,012 |
| DEX files | One: `classes.dex` |
| Native library entries | None under `lib/` |
| DEX class definitions (`class_defs_size`) | 580 |
| DEX method IDs (`method_ids_size`) | 4,083 |
| DEX field IDs (`field_ids_size`) | 4,053 |
| Decoded Smali files / class declarations | 580 |
| Decoded Smali method declarations | 2,895 |
| Decoded Smali field declarations | 3,970 |
| Decoded assets | 2,842 files |
| Raw APK ZIP entries under `res/` | 124 files |
| Decoded Android resources | 218 files |

**Interpretation:** the inspected APK contains a single Dalvik bytecode file and no packaged ABI-specific native libraries. A full Smali scan found no `.method native` declarations, no `System.loadLibrary` / `Runtime.loadLibrary` calls, and no `DexClassLoader`, `PathClassLoader`, `InMemoryDexClassLoader` or `BaseDexClassLoader` use. The only `ClassLoader.loadClass()` call checks for `com.google.android.instantapps.supervisor.InstantAppsRuntime` and catches `ClassNotFoundException`; it is not evidence of downloading/loading game code. This remains a static scan and does not rule out native code supplied by the Android platform.

## Android manifest

Source: `decoded-original/AndroidManifest.xml`.

### Application entry point

- Launcher activity: `com.blue.dragonball.MainActivity`
- MAIN / LAUNCHER intent filter.
- `exported=true`.
- `screenOrientation=sensorLandscape`: the activity requests landscape orientation while allowing the landscape sensor orientation to determine direction.
- No custom `Application` subclass is declared in the manifest.
- Application label and icon resolve through `@string/app_name` and `@drawable/icon`.
- Theme: `@style/AppTheme`.
- `allowBackup=true`.
- `extractNativeLibs=false`.

### Declared permissions

| Permission | What the manifest establishes |
|---|---|
| `INTERNET` | App requests network access. |
| `ACCESS_NETWORK_STATE` | Used by the packaged DataTransport/CCT telemetry backend to read active network metadata. |
| `READ_PHONE_STATE` | Used by the DataTransport/CCT metadata path to read `TelephonyManager.getSimOperator()` (`mcc_mnc`). No IMEI/subscriber ID/phone-number calls were found in this Smali tree by the searched API names. |
| `DISABLE_KEYGUARD` | Used by `MainActivity.onCreate()` through `KeyguardManager.newKeyguardLock().disableKeyguard()`. |
| `com.android.vending.BILLING` | Billing permission is declared. |
| App-defined `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` | Signature-protected permission declared for the app's non-exported dynamic-receiver integration. |

The manifest also declares a billing-service query for `com.android.vending.billing.InAppBillingService.BIND`.

### Platform API footprint (static Smali scan)

Confirmed direct API use:
- `MainActivity` reads the default display through `WindowManager` and uses `KeyguardManager.newKeyguardLock().disableKeyguard()`.
- `g0/e` and `g0/g` consume touch `MotionEvent` data for the game surface and native text-input widget.
- `z/k` and `z/g` use `ConnectivityManager.getActiveNetworkInfo()` for DataTransport/CCT metadata/scheduling.
- `z/k` uses `TelephonyManager.getSimOperator()` for CCT `mcc_mnc` metadata.
- `E/e` uses `NotificationManager` for Google Play Services availability notifications (strings include `GoogleApiAvailability` and `GooglePlayServicesErrorDialog`), not evidence of a first-party game push-notification feature.

No direct references were found in the full decoded Smali search for `Camera`, `BluetoothAdapter`, `LocationManager`, `SensorManager`, `Vibrator`, `ClipboardManager`, `WebView`, `DownloadManager` or `PowerManager.WakeLock`. This is a static reference scan, not proof that Android or a dynamically supplied component never uses those capabilities.

### Other declared Android components

- `com.android.billingclient.api.ProxyBillingActivity` and `ProxyBillingActivityV2` (not exported; translucent theme).
- `com.google.android.gms.common.api.GoogleApiActivity` (not exported; translucent theme).
- `com.google.android.datatransport.runtime.backends.TransportBackendDiscovery` service, with CCT backend metadata.
- `com.google.android.datatransport.runtime.scheduling.jobscheduling.JobInfoSchedulerService` (not exported; requires `BIND_JOB_SERVICE`).
- `com.google.android.datatransport.runtime.scheduling.jobscheduling.AlarmManagerSchedulerBroadcastReceiver` (not exported).

The manifest declares Google Play Billing Client version `7.0.0` and Google Play Services version metadata. These declarations show integrations/dependencies, not that every associated feature is used during normal gameplay.

## Smali package inventory

The original `classes.dex` header reports `class_defs_size=580`, `method_ids_size=4,083` and `field_ids_size=4,053`. This matches the 580 decoded `.smali` files in the one `smali/` tree; the 2,895 `.method` declarations and 3,970 `.field` declarations are defined-method/field declarations in decoded Smali and are not the same metric as DEX method/field ID table sizes. The REA/JADX package report in the same artifact reports `class_count=562` and `raw_class_count=562`, an 18-class undercount relative to the DEX header and Apktool output. For the DEX class-definition count, the header and decoded files agree at 580; the reason REA/JADX reports 562 remains an engine/reporting discrepancy to investigate. The top-level directory names are heavily abbreviated/obfuscated; they must not be treated as semantic package names without call-graph evidence.

The raw APK ZIP contains 2,842 files under `assets/`, 124 files under `res/`, one DEX and 45 other non-directory entries (including manifest/resource-table/metadata). Apktool expands/decodes the 124 raw `res/` entries into 218 files under decoded `res/`, so those counts use different scopes. The REA package report's `resource_count=3012` matches the total APK ZIP entry count, not the number of decoded Android resources.

| Top-level directory | Classes | Method declarations | Field declarations |
|---|---:|---:|---:|
| `A` | 16 | 58 | 42 |
| `B` | 3 | 1 | 0 |
| `C` | 1 | 1 | 0 |
| `D` | 2 | 15 | 2 |
| `E` | 15 | 60 | 32 |
| `F` | 9 | 23 | 3 |
| `G` | 26 | 105 | 71 |
| `H` | 29 | 85 | 108 |
| `I` | 2 | 2 | 0 |
| `J` | 4 | 13 | 12 |
| `K` | 2 | 6 | 2 |
| `M` | 3 | 73 | 20 |
| `N` | 1 | 1 | 1 |
| `O` | 5 | 8 | 5 |
| `P` | 1 | 3 | 1 |
| `R` | 3 | 5 | 1 |
| `T` | 6 | 9 | 13 |
| `U` | 7 | 10 | 2 |
| `V` | 1 | 0 | 0 |
| `W` | 5 | 17 | 17 |
| `X` | 7 | 25 | 18 |
| `Y` | 1 | 4 | 4 |
| `Z` | 50 | 152 | 861 |
| `a` | 5 | 11 | 46 |
| `a0` | 2 | 121 | 14 |
| `android` | 3 | 7 | 0 |
| `androidx` | 57 | 140 | 102 |
| `b0` | 37 | 670 | 1,423 |
| `c0` | 1 | 1 | 0 |
| `com` | 100 | 595 | 255 |
| `d` | 2 | 2 | 3 |
| `d0` | 1 | 5 | 1 |
| `e` | 6 | 24 | 15 |
| `f` | 9 | 109 | 37 |
| `f0` | 2 | 33 | 126 |
| `g` | 16 | 58 | 23 |
| `g0` | 7 | 43 | 45 |
| `h` | 4 | 10 | 0 |
| `h0` | 11 | 74 | 153 |
| `i` | 3 | 9 | 0 |
| `j` | 5 | 12 | 5 |
| `l` | 3 | 15 | 11 |
| `m` | 16 | 64 | 213 |
| `n` | 3 | 4 | 4 |
| `o` | 9 | 42 | 34 |
| `p` | 2 | 4 | 3 |
| `q` | 2 | 7 | 5 |
| `r` | 5 | 10 | 18 |
| `s` | 24 | 54 | 82 |
| `t` | 15 | 36 | 47 |
| `u` | 6 | 10 | 12 |
| `v` | 2 | 3 | 3 |
| `w` | 8 | 13 | 28 |
| `y` | 2 | 3 | 5 |
| `z` | 13 | 30 | 42 |

The `androidx/` subtree is also not a pure library boundary: `androidx/activity/a` is a dual-use Runnable with one AndroidX ActivityResult constructor and another constructor used by `g0/b` to create the game's TCP socket connection. Its network-mode method opens the game socket and starts the `G/m` writer and `G/i` reader threads. See [embedded Android integrations](embedded-android-integrations.md#10-mixed-use-class-inside-the-androidx-namespace-game-tcp-connect-thread). This is why package names alone are not sufficient for first-party/dependency classification.

The `G/` subtree is also mixed-use: `G/m` (Runnable mode 2) is the game outbound-message queue worker and `G/i` (Runnable mode 4) is the game inbound socket-frame reader/dispatcher, even though other `G/*` classes are Google Play Services support code. See [embedded Android integrations](embedded-android-integrations.md#10-mixed-use-class-inside-the-androidx-namespace-game-tcp-connect-thread) and its mixed-use `G/` note. Package-prefix counts are not dependency boundaries.

The `com/` subtree's 100 classes break down as follows:
- `com/google/android/`: 86 classes.
- `com/android/vending/`: 11 classes.
- `com/android/billingclient/`: 2 classes.
- `com/blue/dragonball/`: 1 class (`MainActivity`).

Thus the `com` top-level total is overwhelmingly embedded Google/Android billing code; it must not be interpreted as 100 first-party game classes.

A package-prefix count is only an inventory. It does not imply that each directory is a separate subsystem or that all classes in it belong to the game rather than embedded dependencies.

### Already identified application-specific anchors

These are starting points for the full class-by-class mapping, not a complete semantic classification:

- `com/blue/dragonball/MainActivity`: manifest launcher.
- `a0/a`, `a0/b`: network message/parser and message-building paths already referenced in ongoing protocol research.
- `b0/E`: server selection and login transition.
- `b0/e`, `b0/l`, `b0/u`: world/entity/actor paths already under investigation by parallel researchers.
- `f0/a`, `g0/e`, `g0/d`, `g0/g`: game surface, render-thread and native text-input bridge; UI research is already in progress elsewhere.
- `g0/b`: socket transport state/connection wrapper.
- `h0/d`, `h0/i`: login form and text-field model.
- `G/i`: outer frame reader.
- `M/a`: resource/image cache and resource access paths.
- `Z/*`: rendering, effects and related data structures; detailed effect/actor cross-references are already being studied in parallel.

Do not infer meanings for one-letter classes solely from their directory or class name. Continue tracing callers, callees, fields and packet handlers.

## Asset inventory

The decoded `assets/` tree contains 2,842 files. Extension totals:

| Extension | Files |
|---|---:|
| `.png` | 2,718 |
| `.wav` | 26 |
| `.mp3` | 7 |
| `.ttf` | 3 |
| `.txt` | 1 |
| no extension | 87 |

Top-level asset groups:

| Directory | Files | Initial observation |
|---|---:|---|
| `x1` | 407 | Resolution/scale-specific game image and data tree. |
| `x2` | 313 | Resolution/scale-specific game image and data tree. |
| `x3` | 1,467 | Largest scale tree; includes `mapBackGround`, `t`, `effectdata`, `mainImage`, `bg`, `radar`, `e` and other groups. |
| `x4` | 608 | Resolution/scale-specific game image and data tree. |
| `sound` | 30 | Audio assets. |
| `music` | 3 | Music assets. |
| `myfont` | 7 | Font assets. |
| `mymap` | 6 | Map-related files; formats/records still need decoding. |
| `info.txt` | 1 | 130-byte RAR v4 archive despite its `.txt` extension; archive metadata identifies one password-protected member `info_4.txt` (32 uncompressed bytes, 48 compressed bytes). No direct Smali reference found; contents were not extracted or password-tested. |

The scale trees are not identical: for example, `x3` contains 265 files in `mapBackGround` and 856 in `t`; `x4` contains 265 `mapBackGround` files but no `t` directory in this artifact. Do not assume these folders map one-to-one to server opcodes until the loader and file formats are traced.

The 87 extensionless files were checked by their leading bytes; none matches common PNG, RIFF, ZIP, ELF, XML or JSON signatures. Separately, the root-level `assets/info.txt` is a 130-byte RAR v4 archive (signature `Rar!\x1A\x07\x00`) containing one password-protected member `info_4.txt` (32 uncompressed bytes, 48 compressed bytes). The member was not extracted or password-tested, and no direct Smali reference to either name was found. Their paths partition exactly as follows:

- 77 files named `data` under `x1/effectdata`, `x2/effectdata`, `x3/effectdata` and `x4/effectdata` (19, 19, 20 and 19 respectively).
- Six files under `mymap/`: three map records (`39`, `40`, `41`) of 706 bytes each and three `mapTable*` records of 50–80 bytes.
- Four binary font descriptors under `myfont/`: `number` (106 bytes), `tahoma_7`, `tahoma_7b` and `tahoma_8b` (1,794 bytes each).

The effectdata `data` files for IDs 100, 101 and 102 have identical SHA-256 values across x1–x4, while x3 additionally contains ID 206. This is a confirmed byte-level observation; it does not yet explain the record schema or loader semantics. These files remain classified as custom/unknown binary formats pending parser tracing.

## Android resource inventory

The decoded `res/` tree contains 218 files: 134 XML, 82 PNG, one extensionless file and one `.binarypb`. Many are standard AndroidX / Google Play / Billing resources; the game-specific subset must be separated by reference analysis rather than by appearance alone.

## What this inventory does and does not establish

### Confirmed from the APK and decoded tree

1. The reference package/version/hash above.
2. One `classes.dex`, 580 decoded Smali classes, 2,895 methods and 3,970 fields in the extracted Smali tree.
3. No `lib/*` native library entries in the APK ZIP.
4. The manifest components, permissions, launcher activity and landscape-sensor orientation.
5. The asset/resource counts, extension distribution and first-pass classification of the 87 extensionless asset files.
6. No native methods, native library loader calls or dynamic DEX class-loader use were found in the decoded Smali scan.
6. The REA/JADX class-count discrepancy (562) and Apktool Smali-file count (580) are both recorded, not conflated.

### Not yet established

- A complete semantic map for all 580 Apktool Smali files / 562 REA-JADX classes and their method-count discrepancy.
- The full call graph from launcher through every screen and game subsystem.
- Whether every declared permission and embedded Google component is exercised.
- Meaning and binary schema of all extensionless asset files.
- Whether any code is downloaded or dynamically loaded after startup.
- Server-side semantics for any client packet or field without server evidence.

## Next inventory passes

1. Build a class index containing descriptor, superclass, interfaces, fields, method signatures and outgoing/incoming references for every Smali file.
2. Separate first-party game classes from AndroidX, Google Play Billing, Google Play Services and other embedded libraries.
3. Trace launcher startup and app lifecycle, while avoiding duplicate work on the already-reserved UI framework.
4. Identify every socket/stream, thread, timer, preference store, file/cache path and external intent.
5. Decode extensionless assets and map their loaders to the corresponding game data models.
6. Cross-link each functional screen/system to its outbound messages, inbound parser branch and state mutation.
7. Mark each item confirmed/probable/unknown and record exact original Smali path/method evidence.

This document is intentionally a structural baseline. It does not claim that the client has been fully understood; that remains the overall project objective.


### First-party Android component boundary

A Smali inheritance scan found no first-party subclass of `android.app.Service`, `IntentService` or `BroadcastReceiver`. The only manifest-declared Service/Receiver components belong to Google DataTransport scheduling/backend discovery. The game itself is launched through `com.blue.dragonball.MainActivity`; the other manifest-declared activities are Play Billing proxy activities and Google Play Services' `GoogleApiActivity`. This is a static class/manifest observation and does not rule out runtime-created threads or dynamically registered receivers.
