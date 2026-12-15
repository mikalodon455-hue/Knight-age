# Candidate: reject truncated packet frames before dispatch

## Why this is needed

The current optimized APK changes the inner resource-file read in `a0/a.n()` to `DataInputStream.readFully`, but the outer socket-frame reader in `G/i.b()` remains byte-identical to the original.

For the special packet set that includes outer **-74 / 0xB6**, `G/i.b()` reads a three-byte length, allocates a buffer of that declared size, and accumulates actual socket bytes in register `v7`. When `read()` returns EOF, the loop exits. The original code then decrypts/forwards the entire allocated buffer without checking `v7 == v2`. Any unread tail remains zero-filled.

`LY/a(B,[B)` wraps that full array in a `ByteArrayInputStream`, so the inner `readFully` can see the zero-filled tail as available data. It therefore cannot reliably detect a socket-level truncation that was already padded by the frame reader.

## Protocol boundary preserved

Outer -74 subcommands remain unchanged:
- subcommand 1: receive file count and send `a0/b.O(2)`;
- subcommand 2: receive UTF path + int32 file length + payload;
- subcommand 3: receive ResVersion, save it, and send `a0/b.O(3)`.

The patch does not change `O(2)`, `O(3)`, file parsing, progress updates, or server acknowledgements.

## Candidate change

In `G/i.b()`, immediately after the body-read loop and before decryption/dispatch, require actual bytes read (`v7`) to equal declared frame length (`v2`). If they differ, throw `EOFException`. The existing `G/i.run()` catch path already handles exceptions thrown by `b()`; the malformed packet is no longer delivered to `a0/a.n()`.

This guard applies to all frame types, not only resource packets, because every frame must match its declared length. It also covers the special three-byte length path used by -74.

## Verification status

- Original APK and decoded-original tree are preserved untouched.
- The exact current Actions artifact is run **49393138274**, artifact **16812042801**.
- Original and optimized `G/i.smali` SHA-256 are both `09d78d6ab6432af13fe93ba86d703d6f52eaf9d1ca84d286c8fcd87822b365ec`.
- Original and optimized `g0/b.smali` SHA-256 are both `1cd620e49a755c9cd6772a4cc1d5a7c7499114ce70c10e80854bc2ca8e30527e`.
- The local patch-script assertions pass and the diff is limited to the frame-length guard.
- The workflow build and APK verification are pending on this candidate branch.
- No device/runtime test has been performed. A successful build alone will not prove resource download completion or playability.


## Transfer-state limitation discovered during review

The original parser sets `La0/a.c=true` on resource subcommand 2 and clears it only on subcommand 3. The connection-error callback `La0/a.m(Z)` does not clear this flag, and a full-tree search found no other reset. If a frame is rejected mid-transfer, the guard prevents corrupt payload dispatch but does not itself reset the active-transfer flag. Do not add an unconditional reset without confirming whether the server resumes/retries; validate disconnect/reconnect behavior on-device. The inspected subcommand-3 branch also does not locally check `F == E` before storing `ResVersion` and sending O(3).
