# Embedded Android integrations and dependency boundaries

## Source baseline

All observations below come from the original decoded tree for Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, APK SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

This note separates Android/Google support libraries from the game's own client/server protocol. A class being present in the APK does not prove that the corresponding feature is exercised in every session.

## 1. Google Play Billing integration

### Evidence

- Manifest declares `com.android.vending.BILLING`.
- Manifest contains a package query for `com.android.vending.billing.InAppBillingService.BIND`.
- Manifest declares Billing Client version `7.0.0`.
- `Lo/e` holds an `IInAppBillingService` binder, a service connection `Lo/c`, product-detail state and two `Lo/b` product collections.
- `Lo/c.onServiceConnected()` converts the binder through `IInAppBillingService$Stub.asInterface`, stores the service interface and starts `Lo/d` as an `AsyncTask`.
- `Lo/d.doInBackground()` checks a preference named `<package>_preferences.products.restored.v2_6`. If not already set, it calls `Lo/e.e("inapp", ...)` and then `Lo/e.e("subs", ...)` through the billing service flow. `onPostExecute()` persists the restore-completed flag.

### Game-side purchase handoff and packet contract

The integration is not isolated to Play Billing; it is connected to the game's TCP message layer:

- `MainActivity.onCreate()` calls `InapV3.instance().init(activity)`.
- `MainActivity` declares two static arrays, `g` and `h`, both initialized to the same five product IDs: `nr_nap_25`, `nr_nap_150`, `nr_nap_350`, `nr_nap_800`, `nr_nap_2500`.
- `InapV3.handleAllPurchases()` iterates both arrays and calls `consumePurchase()` for each entry. Since both arrays are identical, the Smali issues ten consume attempts across five distinct IDs (subject to purchase cache/service checks).
- On a successful Play purchase, `InapV3.onProductPurchased()` resolves the cached purchase record and calls `La0/b.x0(productId, purchaseToken, "")`.
- `La0/b.x0()` constructs game message opcode `0x72` and writes three UTF strings in order: product ID, purchase token, empty string. It then queues the message through `Lg0/b.j(LY/a;)`.
- The inbound dispatcher `LM/a.V(LY/a;)` has an explicit outer opcode `0x72` branch that calls `MainActivity.b(LY/a;)`.
- `MainActivity.b()` reads one UTF string, consumes two following bytes without storing them, then calls `InapV3.consumePurchase(productId)`.
- `consumePurchase(productId)` finds the cached Play purchase, extracts its purchase token, calls Play Billing `consumePurchase(3, packageName, token)`, and removes the product from the local cache only when the Play service returns response code 0.

A separate call path exists in `a0/a.k(LY/a;)`: when reached from the outer dispatcher `a0/a.n()` at opcode `-0x1e`, one branch invokes `MainActivity.a()`, which calls `handleAllPurchases()`. This ties bulk consumption to a server-driven client path; it does not prove that the server grants currency/items or that any particular purchase is accepted.

### Purchase-entry uncertainty

`InapV3.Purchase(String)` builds a Play Billing `getBuyIntent` request for the supplied product ID, stores a generated developer-payload UUID under `.purchase.last.v2_6`, and starts the Play purchase UI with request code `0x7ecb`. However, a full-tree search found no direct Smali callsite to this method in the original APK. Likewise, the separate `AndroidInappBilling` helper has no first-party callsite outside its own implementation/nested classes in this static tree. Treat these as present code paths whose reachability is not established, not as confirmed live purchase-entry UI.

The APK therefore proves the client-side packet shape and the Play Billing consumption path, but it does not establish server-side verification, entitlement granting, purchase accounting or anti-replay behavior.

## 2. Google DataTransport local event store

### Evidence

- Manifest declares the DataTransport discovery service with backend metadata `cct`, a scheduling JobService and a scheduling AlarmManager receiver.
- `LA/e` constructs `LA/p` with database name `com.google.android.datatransport.events`.
- `LA/p` extends `SQLiteOpenHelper`, uses schema version 5, and creates tables including:
  - `events` (transport context, transport name, timestamps, uptime, payload blob, code, attempts);
  - `event_metadata`;
  - `transport_contexts`;
  - `event_payloads`;
  - `log_event_dropped`;
  - `global_log_event_state`.
- The database schema includes foreign keys and an index on `events(context_id)`.

### Device/network metadata and permission cross-check

The CCT backend path in `z/k` constructs event metadata using the following keys/values:

- `sdk-version`: Android SDK integer.
- `model`, `hardware`, `device`, `product`, `os-uild`, `manufacturer`, `fingerprint`: Android build/device fields.
- `tz-offset`: timezone offset.
- `net-type` and `mobile-subtype`: active `NetworkInfo` transport details from `ConnectivityManager.getActiveNetworkInfo()`.
- `country` and `locale`: default locale country/language.
- `mcc_mnc`: `TelephonyManager.getSimOperator()`.
- `application_build`: package version/build metadata.

This gives a direct code-level explanation for the manifest's `ACCESS_NETWORK_STATE` and `READ_PHONE_STATE` declarations: the CCT telemetry metadata builder queries active network information and the SIM operator. A full runtime test is still needed to establish whether a telemetry event is actually emitted/uploaded on a normal game session.

### Conclusion

This is a local event/telemetry transport queue associated with Android DataTransport/CCT integration. It is not the game's world-state database and should not be mistaken for an inventory, account or character persistence store. The backend class is explicitly named `CctTransportBackend`. Its URL is constructed by interleaving two obfuscated strings in `r/a.<clinit>`; the resulting endpoint stored in `r/a.c` is:

`https://firebaselogging.googleapis.com/v0cc/log/batch?format=json_proto3`

The request path in `r/b.b(Object)`:
- opens `HttpURLConnection` to the URL;
- uses a 30,000 ms connect timeout and a configured read timeout;
- sets `doOutput=true`, disables automatic redirects and uses HTTP `POST`;
- sets User-Agent `datatransport/3.1.8 android/`;
- sets `Content-Encoding: gzip`, `Content-Type: application/json` and `Accept-Encoding: gzip`;
- conditionally sets `X-Goog-Api-Key` from request configuration;
- writes a gzip-compressed JSON body through the DataTransport encoder.

A second obfuscated URL string (`https://firebaselogging-pa.googleapis.com/v1/firelog/legacy/batchlog`) is computed in the same static initializer but its result is not stored or referenced by the inspected class; no active use of that second endpoint is established.

Whether the app actually schedules/sends events in a normal play session requires runtime or full caller tracing.

## 3. Protobuf/encoder helper evidence

- `LX/b` is an `OutputStream` implementation whose write overloads only increment a byte counter.
- `LX/e.e(...)` temporarily swaps its output stream to an `LX/b` counter, serializes an object through a `LU/a` encoder, reads the counted byte length, then uses that size in its encoding path.

This is consistent with a serialization helper used to calculate encoded field size. It is not the game's socket writer: no socket reference or game message opcode is established in this class pair. The full owner/dependency package mapping is still pending.

## 4. Android component / framework inheritance anchors

The original Smali tree contains these app or dependency classes that directly extend platform primitives:

| Class | Direct superclass / interface | Evidence-based classification |
|---|---|---|
| `Lcom/blue/dragonball/MainActivity;` | `Activity`, `Runnable` | Game launcher activity. |
| `Lg0/e;` | `SurfaceView`, `SurfaceHolder.Callback`, `Runnable` | Game rendering surface; UI framework research is being handled separately. |
| `Lg0/g;` | `EditText` | Native text-input bridge; documented separately by the UI agent. |
| `Lp/b;` | `Handler` | MainActivity-associated handler; observed in the text-input view add/remove and IME show path. |
| `Lg0/d;` | `Thread` | Render thread; documented separately by UI research. |
| `Lg0/b;` | `Object` | Socket/connection wrapper; protocol research is separate. |
| `LA/p;` | `SQLiteOpenHelper` | Google DataTransport local event database. |
| `Lo/d;` | `AsyncTask` | Billing restore task. |
| `Lo/c;` | `ServiceConnection` | Billing service binder connection. |
| `LO/e;` | `Handler` | Handler used by Google API-related classes; exact responsibilities still need call-chain classification. |
| `LE/b;` | `DialogFragment` | Android support/dependency dialog fragment; app-specific reachability not yet established. |
| `LG/p;` | `BroadcastReceiver` | Receiver class; exact registration and purpose require caller/manifest cross-check. |
| `LG/z;` | `Fragment` | Fragment class with lifecycle callback interface; exact feature path pending. |

The remaining platform-derived classes in the 580-class inventory include AndroidX, Billing, Google Play Services and transport runtime implementation classes. Their names and references should be retained in the class index rather than counted as game features.

## 5. Important separation rules

1. Do not classify all classes in short top-level directories such as `A`, `G`, `O`, `X` as game code. Some are embedded Android/Google libraries.
2. Do not interpret the DataTransport database as game persistence.
3. Do not interpret Billing service calls as game account authentication.
4. Do not interpret generic protobuf encoder byte counting as game packet framing.
5. For each dependency, continue to trace the exact first-party caller before claiming that it is active in normal play.

## 6. Remaining work

- Trace the billing manager's construction and UI/product entry points, then record product IDs and purchase callback handling if reachable.
- Trace DataTransport initialization and determine which event sources feed the CCT backend.
- Attribute the `X/*`, `U/*`, and related encoder/decoder classes to their dependency/library and separate them from game serialization.
- Finish class-by-class first-party versus embedded-library classification.
- Keep the server-protocol catalog limited to first-party message builders and socket/parser paths, not platform telemetry or Play Billing.


## 7. Manifest permission use: current static cross-check

| Manifest permission | Smali evidence found | Status |
|---|---|---|
| `INTERNET` | Game socket transport exists in `g0/b` / `G/i`; DataTransport CCT backend also has an HTTP upload path. | Used by app code paths; exact runtime invocation frequency unknown. |
| `ACCESS_NETWORK_STATE` | `z/k` and `z/g` call `ConnectivityManager.getActiveNetworkInfo()`; CCT metadata records `net-type` and `mobile-subtype`. | Direct callsites found. |
| `READ_PHONE_STATE` | `z/k` calls `TelephonyManager.getSimOperator()` and stores it as `mcc_mnc` in CCT metadata. No IMEI/device ID/subscriber ID/phone-number calls were found in this Smali tree. | Direct SIM-operator callsite found; no device-unique telephony identifier callsite found by searched API names. |
| `DISABLE_KEYGUARD` | `MainActivity.onCreate()` obtains `KeyguardManager.newKeyguardLock()` and calls `disableKeyguard()`. | Direct callsite found. |
| `com.android.vending.BILLING` | `InapV3` binds to `com.android.vending.billing.InAppBillingService.BIND`. | Direct callsite found. |
| App-defined dynamic-receiver permission | Manifest declaration only; no matching game-specific dynamic receiver registration was established in this pass. | Registration/use still needs tracing. |


## 8. High-confidence third-party class-family attribution

The following top-level Smali families contain direct library identifiers and should be excluded from the first-party game feature count unless a first-party callsite is demonstrated:

| Smali family | Evidence | Classification |
|---|---|---|
| `A/*` | `com.google.android.datatransport.events`, EventStoreConfig, PersistedEvent, SQLiteEventStore tables | Google DataTransport event store and dependency injection/runtime. |
| `r/*` | `CctTransportBackend`, HTTP `POST`, backend URL/config strings, transport-context SQL | Google CCT (Clearcut/Cloud logging transport) backend. |
| `z/*` | `Uploader`, JobInfoScheduler, ConnectivityManager, device metadata and retry SQL | DataTransport upload/scheduling implementation. |
| `s/*`, `t/*` | `ClientMetrics`, `LogEvent`, `LogRequest`, `NetworkConnectionInfo`, `EventInternal`, `EncodedPayload`, `TransportContext` and dropped-event model fields | DataTransport CCT schemas, event models and generated encoder classes. |
| `w/*` | `REASON_UNKNOWN`, `MESSAGE_TOO_OLD`, `CACHE_FULL`, `PAYLOAD_TOO_BIG`, `MAX_RETRIES_REACHED` | DataTransport dropped-event reason enum. |
| `X/*`, `U/*`, `q/*` | `com.google.firebase.encoders.proto.Protobuf`, field descriptors, encoding strategies and `Encoding` | Protobuf/Firebase encoder support. |
| `B/*`, `C/*`, `D/*`, `E/*`, `F/*`, `H/*`, `I/*`, `J/*`, `K/*`, `N/*`, `O/*`, `P/*`, `R/*`, `T/*` | `GoogleCertificates`, `GoogleApiAvailability`, `GmsClient`, `IClientTelemetryService`, `ConnectionTracker`, Binder/IInterface, Parcelable and Task/Executor types | Google Play Services API client, certificate, Binder/Parcel and task support families. |
| `androidx/*`, `g/*` | AndroidX activity, lifecycle, core, saved-state, parcelization and Activity compatibility helpers | Mostly AndroidX support code; exception `androidx/activity/a` is a dual-use Runnable that also contains the game's TCP socket-connect routine (see §10). |
| `com/android/vending/billing/*` | `IInAppBillingService`, `InapV3`, `AndroidInappBilling` | Play Billing AIDL/wrapper integration. |

This attribution is based on class strings, type references and method behavior, not merely on the top-level folder name. Some obfuscated classes can be shared utility code; the table identifies the evidenced library family, not a complete dependency graph.

## 9. Remaining dependency audit

- Finish the complete package-by-package attribution for the remaining short top-level directories.
- Establish which Google Play Services APIs are actually invoked by the game rather than merely packaged.
- Trace CCT event producers and verify whether app-specific game data is ever attached to telemetry events.
- Keep DataTransport telemetry, Play Billing and the game's own socket protocol as three distinct systems in all future documentation.


### Runtime permission request caveat

A full Smali search found only the generic AndroidX permission helper `g/b.b(Activity, String[], int)`, called by `androidx/activity/result/b`. There is no literal `READ_PHONE_STATE` permission string or app-specific permission request call in the decoded Smali tree; the permission name appears only in the manifest. This is a static observation, not proof that the OS never grants the permission or that the telemetry path is always reached. The behavior of `getSimOperator()` when permission is absent has not been runtime-tested here, so no crash or data-collection claim is made from this alone.


### Telemetry endpoint separation

The CCT endpoint above is a Google telemetry/logging backend. It is not the selected game server host, not the secondary game socket host and not a login endpoint. The game socket flow is separately implemented in `g0/b` / `G/i`; the external website links are separately opened through `LH/g.d()`.


### Producer/activation boundary

A full Smali text search found no first-party game-class call to `TransportRuntime`, `TransportFactory` or a DataTransport `send()` API. References to `CctBackendFactory` are within the DataTransport runtime/backend implementation and manifest metadata. Google Play Services also packages a `ClientTelemetry.API` identifier, but the path from that API to an actual emitted CCT event has not been traced.

Therefore the APK demonstrably packages a CCT backend and its HTTP uploader, but static evidence in this pass does **not** establish that the game's own code enqueues an event or that a normal gameplay session uploads anything to that endpoint. Keep this as a packaged dependency/capability until an event producer and scheduling caller are identified.


### SQLite coverage check

A full Smali search found one class extending `SQLiteOpenHelper`: `A/p`, the Google DataTransport event database described above. Other `SQLiteDatabase` references are within the same `A/*` / `z/*` DataTransport implementation. No separate first-party game SQLite helper/schema was found in the decoded tree. This does not rule out file-based persistence or platform-managed storage; it means no game-owned SQLite schema was identified in this static pass.


## 10. Mixed-use class inside the AndroidX namespace: game TCP connect thread

The top-level `androidx/` folder must not be classified wholesale as third-party code. `androidx/activity/a` contains two constructor modes and a switch in `run()`:

- Constructor `(Landroidx/activity/b; int; IntentSender$SendIntentException)` is an AndroidX ActivityResult callback path.
- Constructor `(Lg0/b; String; int)` stores the game's `g0/b` transport object, host string and port.
- The second constructor is called directly from `g0/b.f(port, host)`. That method first checks connection/pending flags and a 50 ms retry gate, clears/closes the prior connection, then starts a new Thread around this Runnable.
- In the network mode, `androidx/activity/a.run()` calls its `a(port, host)` method. That method creates `new Socket(host, port)`, enables TCP keepalive, wraps the socket streams in `DataOutputStream` and `DataInputStream`, and stores them on `g0/b`.
- After stream setup it starts two threads: `G/m` (mode 2), which drains the outgoing `Vector` of `LY/a` messages and writes them through `g0/b.a(...)`; and `G/i` (mode 4), which handles the incoming socket stream/frame path. Both are multi-mode Runnable classes with other synthetic constructor/mode branches, so only the specified mode is attributed to the game transport.

This is the game's TCP transport connection path, not an AndroidX networking feature and not the CCT HTTP telemetry path. The class's AndroidX package path does not make all of its methods AndroidX support code. The reason both code paths share this class descriptor is not established from Smali; its methods must be classified individually.

Static connection details:
- The socket constructor receives host and port as arguments from `g0/b.f()`.
- `Socket.setKeepAlive(true)` is called after creation.
- No explicit connect timeout is set at the `new Socket(host, port)` callsite.
- Socket/stream construction failures are caught as `IOException` and printed; runtime behavior after a failed stream setup depends on later `g0/b` state checks.

This section only identifies the connection-thread entry point and its worker roles. It does not duplicate the separate packet framing/encryption/opcode analysis.


### Mixed-use classes in the `G/` namespace

The `G/` directory is also mixed-use. In addition to Google Play Services classes:
- `G/m` has a constructor taking `g0/b` that sets Runnable mode 2, allocates a `Vector` and runs the outgoing game-message queue while `g0/b.e` is true and the connection is in its send-enabled state.
- `G/i` has a constructor taking mode 4 and `g0/b`; that mode loops while the socket wrapper reports active, reads a frame into `LY/a`, handles the special opcode `-0x1b` through its key/handshake method, and sends other messages to `La0/a.n()` for game packet dispatch.
- Both classes have additional mode-specific branches. Do not label the whole class or package as game code solely because one mode is used by the game, and do not label it pure GMS solely because other modes reference Google APIs.

This is another reason to classify the DEX by exact constructor, mode and method path rather than package prefix alone.


### Handshake ordering and stored-credential login

The connection worker and packet parser establish this static sequence:

1. `G/i` reads an inbound frame. If its outer opcode is `-0x1b` (decimal -27), it consumes it as the special handshake rather than passing it to `La0/a.n()`.
2. `G/i.a(LY/a;)` reads a key length, reads that many key bytes into `g0/b.n`, cumulatively XORs each subsequent byte with the preceding byte, and sets `g0/b.m=true`. It then reads a UTF host string and integer port into `LH/g.d` / `LH/g.e`; if the reconnect flag is set and the current connection is inactive, it calls `g0/b.f(port, host)`.
3. After the handshake, ordinary inbound packets reach `La0/a.n()`, which calls `M/a.V(packet)`. Two server-directed login branches are visible there:
   - Outer opcode `-0x80` (decimal -128) reads a UTF username, stores it under `userAo{selectedServerIndex}`, then calls `La0/b.V(username, "", 1)` (empty password, trailing mode byte 1).
   - Outer opcode `-0x66` (decimal -102) reads a subcommand byte; when it equals 1, the client reads stored global `acc` and `pass` and calls `La0/b.V(acc, pass, 0)`.
4. `La0/b.V()` constructs outer message opcode `-0x1d` (decimal -29), writes subcommand byte 0, then UTF account, UTF password, UTF version `2.5.0`, and trailing byte 0. It queues the message through `g0/b.j()`.
5. The outgoing writer `g0/b.a(LY/a;)` checks `g0/b.m`. When true, it transforms both frame-length bytes and every payload byte using the key array via `g0/b.k(byte)` before writing. The inbound reader applies the corresponding inverse transform.

The game connection is created with `java.net.Socket(host, port)`; no `SSLSocket` or TLS wrapper was found in the game transport path. The post-handshake transform is a custom cyclic XOR stream transform, not TLS and not evidence of modern cryptographic protection. Thus the login packet is not written as raw plaintext after the handshake, but its protection is this custom XOR mechanism; do not describe it as secure encryption.

This sequence establishes two **server-directed auto-login** paths after the handshake: per-server username with empty password after opcode `-0x80`, and global saved credentials after opcode `-0x66` / subcommand 1. It is not the only login entry path: direct UI/account callbacks in `h0/d.e()`, `h0/d.j()`, `b0/E.j()` and `b0/E.e()` also call the same `La0/b.V()` message builder. Their exact ordering relative to the handshake depends on the surrounding connection/UI state and is not generalized here.


### Additional mixed-use helper: `M/a`

`M/a` is not a single-purpose game class or a clean third-party package. Its methods include the first-party app-private file store/audio controls documented elsewhere, but `r/a.<clinit>` also calls `M/a.F(String,String)` to interleave obfuscated strings into the CCT telemetry endpoint constants. Therefore classify `M/a` method-by-method: file persistence/audio methods are first-party game support; the string-interleave method is reused by the embedded CCT backend. The class name/package alone does not establish ownership for every method.


The Google Play Services attribution above is based on explicit type/string references such as `GoogleCertificates`, `GoogleApiAvailability`, `IClientTelemetryService`, `ConnectionTracker`, `IInterface`, `Parcelable` and Task/Executor APIs. It does not imply that every packaged API is invoked by the game during a normal session.


### Server-list packet multiplexing

The outer opcode `-0x1d` is used in both directions with different subcommands:
- Client → server login: subcommand byte `0`, followed by UTF account, UTF password, UTF version `2.5.0`, trailing mode byte.
- Server → client list refresh: `a0/a.n()` dispatches inbound opcode `-0x1d` to `a0/a.i()`; subcommand byte `2` is followed by a UTF server-list string and one additional byte.

A second server-list/metadata refresh path uses inbound outer opcode `0x18`, subcommand byte `0x7F`, then a UTF server-list string and per-server metadata records. See [embedded server endpoints](server-endpoint-inventory.md) for the layouts and cache serialization.
