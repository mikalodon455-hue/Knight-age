# Chú Bé Rồng 2.5.0 — client protocol baseline

Status: preliminary static inspection of the V13 decoded APK project. This is **not yet an REA-generated report**; REA's Android provider must be connected and its findings must be checked against this baseline.

## Base artifact

- Package: `com.bluedragonss.boysss`
- Version: 2.5.0 / versionCode 292
- Analysis base: decoded project bundled with the V13 optimized build.
- The build workflow currently downloads the original 2.5.0 APK and reapplies the tracked patches, including V13. It does not use a separately stored V13 APK as its build input; this reproduces the optimized client from the original plus patches.

## Confirmed client networking structure

### TCP transport

- `decoded/smali/g0/b.smali` owns the connection state and input/output streams.
- `decoded/smali/androidx/activity/a.smali` creates a `java.net.Socket(host, port)`, enables TCP keepalive, and wraps the socket streams in `DataOutputStream` and `DataInputStream`.
- The selected host and port are passed into the connection worker; the server list/configuration is in `decoded/smali/b0/E.smali`.
- `decoded/smali/g0/b.smali` has two singleton connection objects, suggesting separate logical channels. Their exact roles still need to be traced.

### Packet framing

- Outgoing packet writer: `g0/b.smali`, static method `a(Lg0/b;LY/a;)V`.
- Incoming packet parser: `G/i.smali`, method `b()LY/a;`.
- A normal frame is written as a one-byte message type, a two-byte payload length, then payload bytes.
- After negotiation, the parser/writer uses a rolling byte-key XOR transform for the message type, length bytes and payload. This is an application-level obfuscation layer, not evidence of TLS or modern authenticated encryption.
- Several special message types use a three-byte length representation instead of the normal two-byte length. Their complete semantics and boundaries still need to be documented.

### Initial negotiation

- Immediately after the TCP streams are established, the client sends message type `-27` with an empty payload.
- The receive loop treats incoming message type `-27` as the key-negotiation response.
- `G/i.smali`, method `a(LY/a;)V`, reads a key length, reads that many key bytes, applies a cumulative XOR transform to the key array, then reads a UTF string and an integer into `LH/g` state. The code then enables the XOR framing mode.
- Exact meanings of the UTF string and integer, key lifetime/reset rules, and the two channel roles remain unknown.

### Resource update protocol

- Resource packet handling is in `a0/a.smali`; the V13 patch set modifies this class only to remove the artificial local delay between completed resource packets.
- Earlier inspection established packet type 2 carries a resource name and byte length followed by the exact file bytes; packet type 3 carries the resource version/completion signal.
- The current client does not expose a per-file acknowledgement in the inspected handler. Do not infer server-side timeout policy from the local removed sleep.

## Next analysis tasks

1. Use REA's Android package/class/method/reference tools on the exact V13 APK and retain artifact digests and evidence.
2. Trace the server-list parser from `b0/E.smali` through the socket constructor to both logical channels.
3. Map every packet type dispatched by `a0/a.smali` and identify which messages are login, character selection, world state, movement, combat, inventory, chat and resource delivery.
4. Trace all outgoing packet constructors and their call sites to recover request schemas.
5. Inspect assets/resource metadata and correlate resource IDs with packet handlers.
6. If authorized runtime traffic is available, compare a sanitized capture with the static framing/negotiation model. Do not collect or store passwords, session tokens or other account secrets.

## Evidence limitations

- These findings are static observations from the decoded client; they do not reveal server implementation or prove server-side behavior.
- The rolling XOR transform and packet framing are partially reconstructed, but not yet independently tested against a capture.
- No live connection was intercepted, no server was contacted for probing, and no private server code or database has been obtained.
- This note must be updated after REA runs; preserve disagreements as unresolved findings rather than silently replacing evidence.
