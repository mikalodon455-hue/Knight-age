# Embedded server-list and endpoint inventory

## Scope and evidence

This is a static inventory of server endpoints embedded in the original Chú Bé Rồng Online 2.5.0 APK. It does **not** test reachability, current ownership, availability or whether a server still runs. These are client literals and parser behavior from `b0/E` and `M/a`.

## 1. Default list variants

The `b0/E` constructor selects one of two hardcoded server-list strings based on `LM/a.m == 1`:

- If `LM/a.m == 1`, it uses the numeric-IP list.
- Otherwise, it uses the DNS-name list.

`LM/a.m` is the client-type value: `MainActivity` reads the persisted `clienttype` key into this field, and a server-message branch in `a0/a.n()` can update it. If the key is absent, `LM/a.m` retains its static default of 0, selecting the DNS-name variant. It is not safe to relabel this as a locale or geographic region selector.

### Numeric-IP variant

| Display name | Host | Port | Fourth field |
|---|---|---:|---:|
| Vũ trụ 1 | `112.213.94.23` | 14445 | 0 |
| Vũ trụ 2 | `210.211.109.199` | 14445 | 0 |
| Vũ trụ 3 | `112.213.85.88` | 14445 | 0 |
| Vũ trụ 4 | `27.0.12.164` | 14445 | 0 |
| Vũ trụ 5 | `27.0.12.16` | 14445 | 0 |
| Vũ trụ 6 | `27.0.12.173` | 14445 | 0 |
| Vũ trụ 7 | `112.213.94.223` | 14445 | 0 |
| Vũ trụ 8 | `27.0.14.66` | 14446 | 0 |
| Vũ trụ 9 | `27.0.14.66` | 14447 | 0 |
| Vũ trụ 10 | `27.0.14.66` | 14445 | 0 |
| Vũ trụ 11 | `112.213.85.35` | 14445 | 0 |
| Võ đài liên vũ trụ | `27.0.12.173` | 20000 | 0 |
| Universe 1 | `52.74.230.22` | 14445 | 1 |
| Naga | `52.74.230.22` | 14446 | 2 |

### DNS-name variant

| Display name | Host | Port | Fourth field |
|---|---|---:|---:|
| Vũ trụ 1 | `dragon1.teamobi.com` | 14445 | 0 |
| Vũ trụ 2 | `dragon2.teamobi.com` | 14445 | 0 |
| Vũ trụ 3 | `dragon3.teamobi.com` | 14445 | 0 |
| Vũ trụ 4 | `dragon4.teamobi.com` | 14445 | 0 |
| Vũ trụ 5 | `dragon5.teamobi.com` | 14445 | 0 |
| Vũ trụ 6 | `dragon6.teamobi.com` | 14445 | 0 |
| Vũ trụ 7 | `dragon7.teamobi.com` | 14445 | 0 |
| Vũ trụ 8 | `dragon10.teamobi.com` | 14446 | 0 |
| Vũ trụ 9 | `dragon10.teamobi.com` | 14447 | 0 |
| Vũ trụ 10 | `dragon10.teamobi.com` | 14445 | 0 |
| Vũ trụ 11 | `dragon11.teamobi.com` | 14445 | 0 |
| Võ đài liên vũ trụ | `dragonwar.teamobi.com` | 20000 | 0 |
| Universe 1 | `dragon.indonaga.com` | 14445 | 1 |
| Naga | `dragon.indonaga.com` | 14446 | 2 |

### Two additional entries prepended by `LM/a.b()`

The helper prepends these entries to the selected default string:

| Display name | Host | Port | Fourth field |
|---|---|---:|---:|
| `38` | `192.168.216.38` | 20000 | 0 |
| `127` | `127.0.0.1` | 20000 | 0 |

These are private-network and loopback addresses respectively. Their intended use (development, diagnostics, fallback or another purpose) is not established; do not assume they are production servers.

## 2. Server-list parser: `b0/E.m(String)`

The parser:
1. Trims the input string and splits it on commas.
2. Treats the final two comma-separated tokens as trailing metadata; the second-to-last is parsed as a byte and passed to `Z/Y.a(byte)`, while the last is stored in `b0/E.m`.
3. Splits each server entry on colons.
4. Reads fields into parallel arrays:
   - field 0 → display name (`b0/E.k[]`);
   - field 1 → host (`b0/E.l[]`);
   - field 2 → port as a signed short (`b0/E.n[]`);
   - field 3 → region/type byte (`b0/E.p[]`);
   - field 4 → optional byte flag (`b0/E.t[]`, defaults to 0 on parse failure);
   - field 5 → optional byte flag (`b0/E.u[]`, defaults to 0 on parse failure).
5. Serializes the parsed list into a local byte cache under `NRlink3`. The observed serialization begins with `Z/Y.r5` and server count, then writes each server's UTF name, UTF host, short port, region/type byte and optional flag bytes.
6. A separate path serializes extra server metadata under `NRlink_extra`: one byte count, then one byte per server from `q[]`; when that byte is greater than -1 and the corresponding `r[]` entry exists, it appends four shorts (`e2`, `g2`, `f2`, `h2`) and one UTF string (`X`). The semantics of those per-server fields are not named in the inspected code.

The parser is called from multiple first-party classes: `a0/a.i(LY/a;)`, `a0/a.r(byte,LY/a;)`, `b0/B.e(...)`, `b0/E.e(...)`, `b0/G.g()` and `h0/d.e(...)`. Thus the list can be supplied or refreshed through inbound packet handlers and UI/account callbacks; the hardcoded defaults are not necessarily the only list used at runtime.

## 3. Selected-server application

- `b0/E.k(index, persist)` updates the selected index `b0/E.B`; when `persist=true`, it writes the index under `svselect`.
- `b0/E.i()` applies the selected array entry:
  - host → `LH/g.b`;
  - port → `LH/g.c`;
  - fourth field/region-type byte → `Z/Y.a(byte)`;
  - display name → `h0/d.I`.
- `f0/a.f()` is the immediate connection handoff: if `g0/b.i()` reports no active/pending connection, it calls `g0/b.f(LH/g.c, LH/g.b)` (port, host), which starts the TCP connection path documented in [embedded Android integrations](embedded-android-integrations.md).

## 4. Local server-selection state

- The selected index is stored through `LM/a.Z(index, "svselect")`, producing internal file `svselect2.5.0`.
- The server-selection screen also reads `userAo{index}` and the global `acc` / `pass` keys to determine whether account information is available for that selected server.
- `b0/E.j()` uses the selected server and saved account state to decide whether to call the login packet builder `La0/b.V()` or return to the login form.
- `ResVersion` is read by `b0/E` and parsed as an integer in resource/update handling; it is separate from the server-list host/port fields.
- The client-type value is also read by `a0/b` when constructing a client/server negotiation message.

## 5. Boundaries and open questions

- These endpoints are static APK contents, not a live server-status check.
- The DNS and numeric-IP variants may be old or environment-specific; no current resolution/availability is claimed.
- The semantics of the fourth, fifth and sixth per-server fields are not fully named; only their storage and use as byte flags are confirmed.
- The client-type value is one-byte state loaded from the app-private `clienttype2.5.0` file and can be changed by server-message handling.
- The two extra local/private entries are present in the concatenated list but their purpose is unknown.
- The exact dynamic source and validation of strings passed to `b0/E.m(String)` remain to be mapped.
- The `NRlink3` / `NRlink_extra` binary cache formats need a full decoder and version/consumer trace.



### Server-driven client-type update

In the `a0/a.n(LY/a;)` dispatcher, inbound outer opcode `-0x5c` (decimal -92) reads one byte and stores it in `LM/a.m`, then persists it under `clienttype`. The same branch persists the current zoom value under `lastZoomlevel`. If the `NRdataVersion` file is present, it calls the broad `LM/a.e()` cleanup routine before rewriting those values.

This confirms that the IP-vs-DNS default-list choice is driven by a persisted client-type byte that can be changed by a server message. The endpoint list itself may be refreshed through separate calls to `b0/E.m(String)`; do not conflate client-type selection with server-list replacement.


## 6. Server-driven list refresh packet paths

Two first-party parser methods update the server list from packet data:

### `a0/a.i(LY/a;)`

- Reads one byte from the packet.
- If the byte equals 2, reads a UTF server-list string.
- Stores it in `b0/E.v`, appends the two local/private entries through `M/a.b()`, and parses/caches it through `b0/E.m(String)`.
- Reads one additional byte and sets `a0/a.e=true`.
- This method is called from `a0/a.n()` when the inbound outer opcode is `-0x1d` (decimal -29). In this direction, subcommand byte 2 means server-list refresh; this is distinct from the client-to-server login message using the same outer opcode with subcommand byte 0.

### `a0/a.r(byte, LY/a;)` from outer opcode `0x18`, subcommand `0x7F`

- The outer opcode `0x18` dispatches to `a0/a.y()`, which reads the subcommand byte; value `0x7F` calls `a0/a.r(0x7F, packet)`.
- Calls `f0/a.j()` before parsing.
- Reads a UTF server-list string, stores it in `b0/E.v`, appends the local/private entries and parses it through `b0/E.m(String)`.
- Reads a signed-byte metadata count and allocates parallel `b0/E.q[]` and `b0/E.r[]` arrays.
- For each entry, reads one signed-byte flag. If the flag is greater than -1, creates a `b0/e` record and reads four shorts (`e2`, `g2`, `f2`, `h2`) plus one UTF string (`X`).
- Calls `b0/E.p()` to serialize the extra metadata into `NRlink_extra`.

This confirms that the dynamic list is not merely a string replacement: the client also receives per-server metadata records used by the server-selection UI. The semantics of the four shorts, flag and UTF string remain unresolved.


### Other subcommands of outer opcode `0x18`

The same `a0/a.y()` dispatcher has other branches in addition to the server-list subcommand:
- Subcommand `0`: reads a short into `b0/e.p4` and calls `h0/c.g()` to refresh a UI toggle label. The field's exact meaning is unresolved.
- Subcommand `2`: reads an integer, byte and short; requests/caches a `banner_{short}` resource through `m/l.b()` and stores a small `int → "short,byte"` metadata mapping in `f0/a.q0`. This is a banner-related update path.

This confirms outer opcode `0x18` is a multiplexed UI/config message, not exclusively a server-list packet.
