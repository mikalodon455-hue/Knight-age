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

### Conclusion

The APK contains an in-app purchase / subscription integration and an asynchronous restore path. The exact product IDs, purchase UI entry points, purchase verification semantics and whether the feature is reachable in the current game build still require tracing. This integration is not evidence of the game's own TCP protocol.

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

### Conclusion

This is a local event/telemetry transport queue associated with Android DataTransport/CCT integration. It is not the game's world-state database and should not be mistaken for an inventory, account or character persistence store. Whether the app actually schedules/sends events in a normal play session requires runtime or full caller tracing.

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
| `Lo/d;` | `AsyncTask` | Billing restore task (listed above; one class, one role). |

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
