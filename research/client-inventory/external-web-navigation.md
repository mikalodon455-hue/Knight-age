# External web navigation and URL literals

## Scope

This note inventories external web navigation found in the original decoded Smali tree. It distinguishes browser intents from the game's socket protocol and from DataTransport's HTTP telemetry backend.

## Shared browser-launch helper

`LH/g.d(String)` creates an `Intent(ACTION_VIEW)`, parses the supplied string as a `Uri`, sets it as the intent data, and calls `MainActivity.startActivity()`. It catches exceptions. Therefore callsites using this helper hand navigation to Android's default URL handler/browser; they are not themselves an in-app HTTP client.

## Static URL references

| URL / pattern | Smali callsite | Observed use |
|---|---|---|
| `http://ngocrongonline.com` | `h0/d.d(La0/b;)`, `h0/d.e(ILjava/lang/Object;)`, `b0/B.e(ILjava/lang/Object;)`, `b0/E.e(ILjava/lang/Object;)` | Login/account/menu callbacks or link dialogs open a game website URL. |
| `http://ngocrongonline.com/` | `h0/d.e(...)`, `b0/E.e(...)`, `b0/v.f()` | Same site with trailing slash; `b0/v` selects a destination based on `LZ/Y.r5`. |
| `http://dragonball.indonaga.com/` | `b0/v.f()` | Region/variant-selected external site when `LZ/Y.r5 == 2`. |
| `http://world.teamobi.com/games-page-0.html` | `b0/v.f()` | Region/variant-selected game listing when `LZ/Y.r5 == 1`. |
| `http://dragonball.indonaga.com/coda/?username=` + login username | `b0/y.o1()` | Builds a URL with a `coda` path and appends the username from `h0/d.h`, then opens it through `LH/g.d()` when the region/variant byte is 4. The path's server-side purpose is not established. |
| `http://ngocrongonline.com/matkhau` | Text in `Z/Y.a(B)`, `Z/S.b()`, `Z/Q.b()` | Password-recovery instructions shown as text. These occurrences are not themselves calls to the browser helper. |
| `http://dragonball.indonaga.com` | `Z/Y.a(B)` | Static link string in a regional/menu routine; the method's exact action branch needs a closer event-level trace. |
| `http://world.teamobi.com` | `Z/Y.a(B)` | Static link string in the same routine. |
| `http://ngocrongonline.com` | `Z/Y.a(B)` | Static link string in the same routine. |

## Important observations

1. These literal URLs use the `http://` scheme in the APK. The client launches the URI; whether the remote site redirects to HTTPS is not established by static Smali and has not been tested.
2. The `coda/?username=` path appends the currently stored login username to the URL query. No password or purchase token is appended at this callsite. The resulting URL is passed to the browser intent, not to the game socket.
3. `b0/v.f()` selects among three external sites using the byte `LZ/Y.r5` (0, 1 or 2). The meaning of the region byte values is not inferred here.
4. `Z/Y.a(B)`, `Z/S.b()` and `Z/Q.b()` include password-recovery URLs in displayed strings. Do not claim these are clickable until the UI event/click handling is confirmed.
5. The shared helper also has variable-URL callsites:
- `m/b.e(eventId, value)` opens the supplied string when `eventId == 1000`.
- `b0/B.e(eventId, value)` opens the supplied string when `eventId == 1000` (direct equality branch at `b0/B.smali:1498`).
- `h0/d.e(eventId, value)` opens the supplied string when `eventId == 1000` (first entry of its packed switch at `h0/d.smali:3140`).
- `f0/a.e(eventId, value)` opens the supplied string when `eventId == 0x22B1` (sparse-switch entry at `f0/a.smali:15307`).
Both classes implement the shared `Z/i` callback interface; `Z/c` dispatches that interface. The origin of the `m/b` URL is now traced: inbound outer `-70` (`0xBA`) mode 1 reads two UTF strings; the first is passed as the event-1000 value and the second is the visible button label. The `f0/a` callback 8881 (`0x22B1`) origin remains unresolved. This literal-only inventory is not a complete inventory of all browser destinations.

## Separation from network transport

- `g0/b` / `G/i` are the game's socket/framing path.
- `LH/g.d()` is an Android `ACTION_VIEW` browser-navigation helper.
- `z/k` / `r/*` are the Google DataTransport/CCT telemetry uploader and HTTP backend.

These three paths must not be conflated when documenting server communication or when determining which host/port the game connects to.

## Remaining checks

- Trace the source of the variable URL passed from `f0/a` callback 8881 (`0x22B1`).
- Verify which account/login UI event opens the recovery/help link and whether it is actually clickable.
- Determine whether the external sites redirect to HTTPS in current production, without treating that as a property of the APK.
- Confirm whether the coda endpoint is still active; static code alone does not establish server availability or redemption semantics.


## Dynamic URL event routes

| Callback | Event ID | Value type | Confirmed action | Open question |
|---|---:|---|---|---|
| `m/b.e(int,Object)` | 1000 (`0x3E8`) | Casts `Object` to `String` | Opens the supplied URL through `LH/g.d()`, then finishes the Activity and resets the UI. | Resolved: outer -70 mode 1 supplies first UTF as URL value and second UTF as button label. |
| `b0/B.e(int,Object)` | 1000 (`0x3E8`) | Casts `Object` to `String` | Opens the supplied URL through `LH/g.d()`. | Which account/settings UI producer supplies the string? |
| `h0/d.e(int,Object)` | 1000 (`0x3E8`) | Casts `Object` to `String` | Opens the supplied URL through `LH/g.d()`, then returns to the login form flow. | Which login UI producer supplies the string? |
| `f0/a.e(int,Object)` | 8881 (`0x22B1`) | Casts `Object` to `String` | Opens the supplied URL through `LH/g.d()`, then clears a controller reference. | Which UI/packet producer supplies the string, and can it be server-controlled? |

The event IDs are local callback dispatch values, not outer TCP opcodes. Do not list them as server packet IDs without tracing the callback producer.
