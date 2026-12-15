# Resource transfer framing audit — Chú Bé Rồng Online 2.5.0

## Scope and artifact identity

- Target: Chú Bé Rồng Online, package `com.bluedragonss.boysss`, version 2.5.0 / versionCode 292.
- Current successful baseline Actions run: **49393138274**; artifact: **16812042801**.
- Original APK SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448` (matches the handoff).
- Baseline optimized APK SHA-256: `1a52fba00927e70596ba5236a556cf5854202e8b60088402182653eb69d40b8f`.
- Baseline artifact comparison: 580 original / 580 optimized Smali files; 571 unchanged, 9 changed, none added/removed.

The untouched original APK and `decoded-original` tree remain unmodified.

## 1. Outer frame reader: the truncation gap

The network receive path is `G/i.b()` → `LY/a(B,[B)` → `G/i.run()` → `La0/a.n(LY/a)` for normal server packets.

In `G/i.b()`:

1. It reads the outer opcode byte from the socket stream.
2. The special-opcode set includes signed **-74 / 0xB6**. These special frames use a three-byte length instead of the ordinary unsigned-short length. Each length byte is transformed when the cipher flag is active, then offset by 0x80; the assembled length is little-endian 24-bit:
   `((third + 0x80) << 16) | ((second + 0x80) << 8) | (first + 0x80)`.
3. It allocates a byte array of the declared length in `v2`.
4. It reads from the socket in a loop and accumulates the actual received count in `v7`.
5. The loop exits either when `v7 >= v2` or when `read()` returns -1. On EOF, it exits without checking `v7 == v2`.
6. It then optionally decrypts the entire allocated array and constructs `LY/a(opcode, buffer)`, even if the buffer was only partly filled. The unread tail remains zero-filled.

The constructor `LY/a(B,[B)` wraps the entire array in `ByteArrayInputStream`. Thus the downstream parser sees the zero-filled tail as available bytes. The inner `readFully` patch cannot detect a socket-level truncation that was already padded by the outer frame reader.

The existing `G/i.run()` loop dispatches the resulting `LY/a` to `La0/a.n()` (except the separate -27 handshake path). Exceptions thrown while reading a frame are caught by the existing connection-state path; parser exceptions are handled separately.

**Static conclusion:** the baseline frame reader can forward a short socket read as a full-length, zero-padded packet. This is a concrete client-side integrity gap, not proof that it caused the reported device failure.

## 2. Outer -74 resource-transfer protocol

The inbound parser's sparse-switch maps outer `-0x4A` (-74 / 0xB6) to its resource-transfer branch. That branch reads one subcommand byte:

| Subcommand | Client-side parsing/action | Client response |
|---|---|---|
| 0 | Read server resource version; compare against local `ResVersion`; choose the existing-resource or update-screen path. | No `O()` response in this branch. |
| 1 | Read a signed short into expected file count `b0/E.E`. | `a0/b.O(2)`. |
| 2 | Mark resource transfer active; read UTF path, keep its final path segment, read int32 file length, allocate payload, read bytes, write/cache file, increment `F`, compute `D = F * 100 / E`. | No per-file `O()` response. |
| 3 | Clear the active-transfer flag; read int32 resource version, store `ResVersion`, reset/reload UI/resource state. | `a0/b.O(3)`. |

`a0/b.O(B)` creates an outbound packet with outer -74 and exactly one subcommand byte. The O(2) and O(3) messages are part of the observed client protocol and must not be removed or silently altered.

The inspected subcommand-3 completion branch stores `ResVersion` without an explicit `F == E` check. This is a static observation; whether the server guarantees the sequence/count is a separate, unverified server-side question.

## 3. What the existing download patches do — and do not do

- `fix_partial_resource_reads.py` changes the inner resource payload read from `read(byte[],off,len)` to `readFully(byte[],off,len)`. This prevents silently accepting a short read **within the packet buffer**.
- It does not close the outer frame-reader gap above: `G/i.b()` can pass a zero-padded array whose allocated length matches the header even though fewer bytes arrived from the socket.
- `reuse_identical_downloaded_resources.py` compares the complete incoming file bytes against the existing private file before deciding whether to rewrite it.
- `remove_resource_download_delay.py` removes the artificial per-file `Thread.sleep(J)` call from the resource branch. The completion O(3) and count O(2) responses remain in the parser.
- `fix_resource_download_screen_state.py` resets/re-derives the `J/C` resource-presence flags on the update entry paths; the existing renderer uses those flags to choose the download/update screen.

## 4. Dedicated candidate fix

Branch: `fix/resource-frame-length-guard-20261214`  
Draft PR: https://github.com/mikalodon455-hue/Knight-age/pull/3

The candidate patch adds one check in `G/i.b()`, immediately after the body-read loop and before decryption/dispatch:

- require actual bytes read `v7` to equal declared frame length `v2`;
- otherwise throw `EOFException`;
- let the existing `G/i.run()` exception/connection path handle the incomplete frame.

The guard applies to all frame types because every frame must satisfy its declared length. It does not modify the -74 subcommands, file payload parser, progress counters, or O(2)/O(3) responses.

The patch script's local assertions pass. The original and baseline optimized versions of `G/i.smali` are byte-identical (SHA-256 `09d78d6ab6432af13fe93ba86d703d6f52eaf9d1ca84d286c8fcd87822b365ec`); `g0/b.smali` is also byte-identical (SHA-256 `1cd620e49a755c9cd6772a4cc1d5a7c7499114ce70c10e80854bc2ca8e30527e`). Therefore this gap is not already addressed by the current optimized artifact.

## 5. Remaining verification

1. Confirm the dedicated branch's workflow actually runs with the new patch step.
2. Inspect the new artifact's Smali comparison: `G/i.smali` should be the additional changed file, and the new REA original/optimized method reports for `G.i.b` should be present.
3. Verify Apktool assembly, zipalign, signature, and APK verification.
4. Test on-device with a complete resource transfer and, if safely reproducible, a deliberately truncated frame. Confirm the existing connection recovery path is appropriate and that a valid transfer still sends O(2)/O(3) in the original order.
5. Do not treat a successful build as proof of a playable game or a successful resource download.

No runtime test has been performed yet.


## 6. Transfer-active flag on disconnect and completion guard

The static search of the original 580-file Smali tree finds only two writes to `La0/a.c`:

- subcommand 2 sets it `true` before parsing the file path/length/payload;
- subcommand 3 sets it `false` before reading/storing the final resource version and sending O(3).

Other references in `M/a` read this flag and show the localized “download in progress” error rather than proceeding with the guarded operation. The existing connection-error callback `La0/a.m(Z)` does not write `La0/a.c`; the global search found no separate local reset. Therefore, if the connection fails after at least one subcommand-2 packet but before subcommand 3, the active-transfer flag can remain true until a later completion packet or process reset. The proposed frame guard prevents dispatching the truncated frame, but by itself does not clear this flag.

The subcommand-3 branch also stores `ResVersion` and sends O(3) without an explicit comparison of `F` against expected file count `E`. A truncated packet rejected by the new frame guard will not increment `F`; however, if a later subcommand-3 packet is still delivered, the inspected branch does not locally reject completion on that basis. Whether the server can send such a sequence is unknown.

**Do not add an unconditional reset to the frame guard yet.** The server may resume/retry a transfer, and clearing the flag on every connection transition could allow unrelated actions during an active transfer. This state needs a controlled disconnect/reconnect test or a confirmed terminal-failure transition before changing it.


## 7. Separate connection watchdog, resource pacing, and socket-read behavior

There is a distinct 20-second connection-setup watchdog:

- The connection-start path in `androidx/activity/a.run()` starts `LG/i` with run-mode 5, then marks `Lg0/b.f=true` and `e=true` while it creates the socket.
- `LG/i.run()` mode 5 sleeps `0x4e20` ms (20,000 ms), then checks `Lg0/b.f`. If it is still true, it closes/resets the connection flags and calls `La0/a.m(Z)`.
- The socket-connect method `androidx/activity/a.a()` creates the socket, sends the initial outer -27 packet, and sets `Lg0/b.f=false` after that send is queued. Thus this watchdog covers connection setup/initial packet queuing; it is not shown to wait for the server's resource-completion O(3) response and should not be described as a download timeout.

The resource parser has a separate, conditional per-file pacing delay in outer -74 subcommand 2: when static mode field `LM/a.m` equals 3 or 5, it sleeps for `fileLength / 100` milliseconds after writing/caching the file. For a 2 MiB file this is roughly 20.97 seconds. The existing `remove_resource_download_delay.py` removes this sleep call for all modes. This can delay the single network-reader thread from processing subsequent frames, but a server-side timeout is not proven from client code alone.

A full-tree search found no `Socket.setSoTimeout` call. Therefore the receive thread has no explicit Java socket read timeout in the inspected code. If a peer leaves the connection open but stops sending midway through a frame, `G/i.b()` can remain blocked in `DataInputStream.read()`; the new EOF length guard only handles an actual EOF/closed connection, not a still-open stalled stream. Any read-timeout/watchdog change should be a separate candidate after measuring the real stall behavior, not bundled into the frame-length guard.

**Interpretation:** the observed client has three distinct mechanisms, not one shared timeout: (1) a 20-second connection-setup watchdog, (2) a conditional per-file sleep in resource processing, and (3) a blocking socket read with no explicit `SO_TIMEOUT`. Which one matches the user's device symptom still requires runtime timestamps/logs.


## 8. EOF guard exception path and socket cleanup

A final control-flow check confirms the proposed `EOFException` is handled by the existing receive-thread lifecycle rather than escaping as an uncaught thread failure:

- In `G/i.run()` (reader mode), the call to `G/i.b()` is inside the outer `try` region whose `catch_5` handles `Exception`. The inner `catch_4` is narrower and only wraps packet-specific processing after a `LY/a` object has been returned; an exception thrown by `b()` goes directly to `catch_5`.
- `catch_5` proceeds to the existing connection teardown path. When the connection object remains present, it eventually calls `Lg0/b.c()`.
- `Lg0/b.c()` clears the connection flags `e` and `f`, closes the underlying socket, nulls the socket wrapper, and closes the data streams in its existing cleanup path.

Therefore, on actual EOF before the declared frame length, the candidate guard rejects the packet, enters the normal reader-thread connection-failure cleanup, and does not dispatch the malformed `LY/a` to `a0/a.n()`.

This does **not** solve the separate live-stall case: if the peer keeps the socket open and never supplies more bytes, `read()` can remain blocked and no EOFException is produced. It also does not reset resource-transfer flag `La0/a.c`; that state question remains separately documented in §6 and requires reconnect/runtime validation.


## 9. Candidate build verification (PR #3 HEAD)

- HEAD: `8b1683668b6f8072c447e0776b8e514e882ed5d4`.
- GitHub Actions run: `49443539419`, conclusion `success`.
- Artifact: `16835765677` (`chube-rong-2.5.0-optimized-test`).
- APK SHA-256: `aee9566fe3dda69513bcc04ffdd8d9a10e53b0ebe8869146b48628ded13d0b99`.
- Manifest package: `com.bluedragonss.boysss`; versionName `2.5.0`; versionCode `292`.
- REA/Smali comparison: 580 original / 580 optimized; 570 unchanged, 10 changed, 0 added, 0 removed. `smali/G/i.smali` is one of the ten changed files; its method diff contains only the new equality check and EOFException branch at the post-read/pre-decrypt boundary.
- The workflow's rebuild, zipalign, apksigner verification, original/optimized REA analysis, packaging, and upload steps all completed successfully. The downloaded APK ZIP integrity test also passed.

This confirms the candidate is buildable and structurally contains the intended guard. It does **not** confirm device behavior, a complete server resource transfer, reconnect semantics, or playability. PR #3 remains a draft pending runtime testing.
