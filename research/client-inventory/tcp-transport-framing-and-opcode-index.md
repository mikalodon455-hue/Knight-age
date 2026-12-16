# TCP transport, framing, handshake and opcode inventory

## Evidence baseline

Original decoded Chú Bé Rồng Online 2.5.0 APK, package `com.bluedragonss.boysss`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

Primary source files:
- `smali/Y/a.smali` — packet object/container.
- `smali/g0/b.smali` — socket state, output framing, queue and cipher helpers.
- `smali/G/i.smali` — inbound frame reader, key-negotiation handler and dispatch loop.
- `smali/G/m.smali` — outbound FIFO worker.
- `smali/androidx/activity/a.smali` — mixed-use class; mode 0 performs the game's TCP connection setup.
- `smali/a0/a.smali` — inbound outer-opcode dispatcher and delegated parsers.
- `smali/a0/b.smali` — outbound packet builders.

All findings are static Smali evidence. No live server exchange or packet capture was available in this pass.

## 1. Socket lifecycle and worker topology

The selected-server handoff previously traced through `f0/a.f()` calls `g0/b.f(port, host)`. The connect method refuses to start if either the connected flag `e` or the connect-in-progress flag `f` is set, and applies a 50 ms retry gate using `s`. Before starting a new attempt it resets cipher mode and calls cleanup.

The connection Runnable is `androidx/activity/a.a(port, host)` (this is a mixed-use class, not purely AndroidX):
1. Constructs `java.net.Socket(host, port)`.
2. Enables TCP keep-alive.
3. Creates `DataOutputStream` and `DataInputStream` from the socket.
4. Starts the outbound queue worker (`LG/m`, stored as `g0/b.j`).
5. Starts the inbound reader worker (`LG/i`, stored as `g0/b.i`).
6. Records the connection-start timestamp in `g0/b.q`.
7. Sends an initial empty packet with opcode `-0x1b` (decimal -27).
8. Marks the connect-in-progress flag false after setup; the connected flag is set by the outer connection-start Runnable.

The outbound worker consumes `LY/a` objects from a synchronized FIFO `Vector`, sending each through `g0/b.a(g0/b, LY/a)`. It sleeps 10 ms between polling passes. Queueing is therefore distinct from serialization and socket writes.

The reader worker repeatedly calls `LG/i.b()` to read one frame, then dispatches the resulting `LY/a` to `La0/a.n()`. An inbound opcode `-27` is intercepted before normal dispatch and sent to `LG/i.a()` as the key-negotiation response.

## 2. Packet object and ordinary frame format

`LY/a` stores:
- `a`: signed-byte outer opcode.
- `b`: `ByteArrayOutputStream` for outbound payloads.
- `c`: `DataOutputStream` wrapping that payload buffer.
- `d`: `DataInputStream` wrapping inbound payload bytes.

The ordinary unencrypted outbound frame written by `g0/b.a(...)` is:

| Field | Width | Meaning |
|---|---:|---|
| opcode | 1 byte | `LY/a.a` |
| payload length | 2 bytes | `ByteArrayOutputStream.size()`, written by `DataOutputStream.writeShort` (big-endian) |
| payload | N bytes | The builder's serialized payload |

The method flushes after writing. Its traffic counters add payload length + 5, which is consistent with the frame overhead used by this implementation's accounting, although the actual ordinary fields written above total 3 bytes before payload; the counter's +5 should be treated as an internal accounting convention, not a second header format.

The inbound ordinary reader reads opcode, then an unsigned 16-bit payload length, reads exactly that many bytes (looping across partial stream reads), and constructs `LY/a(opcode, payload)`. The payload parser therefore receives a bounded per-message byte stream.

## 3. Key negotiation and XOR transform

The client begins with empty opcode `-27`. The reader recognizes the server's opcode `-27` as a special handshake response rather than passing it to the ordinary game dispatcher.

`LG/i.a(LY/a)` reads:
1. One signed byte giving key length.
2. That many key bytes into `g0/b.n`.
3. A cumulative XOR transform over the key array: for each index i from 0 to length-2, `key[i+1] = key[i+1] XOR key[i]`, using the already transformed preceding byte.
4. Sets cipher-enabled flag `g0/b.m = true`.
5. Reads a UTF host string into `LH/g.d`.
6. Reads an integer port into `LH/g.e`.

When the connection object is in its primary-server mode (`g0/b.r == true`), and the secondary connection singleton `g0/b.u` is not active, it starts that secondary connection to the negotiated host/port. The code therefore contains a server-provided endpoint handoff after the initial socket handshake; the exact role/meaning of the secondary endpoint should be validated in a runtime trace before naming it beyond “secondary connection target”.

The transform helper `g0/b.b(g0/b, byte)` XORs each byte with the current key-array byte, advances its own cursor `o`, and wraps at key length. The outbound helper `g0/b.k(byte)` performs the same XOR operation using a separate cursor `p`. The two cursors are independent, so inbound and outbound byte streams advance their key positions separately.

After negotiation, encrypted ordinary frames use:
- opcode XOR transform;
- two payload-length bytes individually XOR-transformed (high byte then low byte);
- every payload byte XOR-transformed.

The inbound reader reverses the same operation in the same order. The key is not reset at each frame in the inspected methods; cursor state persists and wraps around the key array.

### Special long-payload inbound opcodes

The inbound reader has a special length encoding for opcodes:
`-0x20` (-32), `-0x42` (-66), `0x0B` (11), `-0x43` (-67), `-0x4A` (-74), `-0x57` (-87), `0x42` (66), and `0x0C` (12).

For these, it reads three transformed bytes and computes a 24-bit length as:
`((b2 + 128) * 256 + (b1 + 128)) * 256 + (b0 + 128)`.
It then reads that many payload bytes and applies the rolling XOR transform if cipher mode is active. The signed-byte additions and multiplication order are directly visible in Smali. The ordinary 16-bit length path is used for other opcodes.

## 4. Outbound outer-opcode builder index

The following opcode values are directly established from `new LY/a(opcode)` in `a0/b`. Method signatures are kept because semantic names are not established for every obfuscated method. The payload column is a first-pass list of primitive write calls; where a builder has conditional branches, the table is not a single fixed sequence. The movement builder `i()` is now separately traced in [local-player-movement-packet.md](local-player-movement-packet.md).

| Outer opcode (signed / hex) | Builder method | Payload write types |
|---|---|---|
| -127 / 0x81 | `c(byte,byte)` | byte, byte |
| -125 / 0x83 | `u0(h0/i[])` | byte, UTF |
| -121 / 0x87 | `t0()` | no explicit payload writes |
| -120 / 0x88 | `s0()` | no explicit payload writes |
| -118 / 0x8A | `w0(int)` | int |
| -113 / 0x8F | `h(byte[])` | byte |
| -111 / 0x91 | `S(h0/g)` | short, UTF (repeated collection records) |
| -110 / 0x92 | `v0(int,byte[])` | byte, int, short |
| -108 / 0x94 | `e0(byte)` | byte |
| -103 / 0x99 | `I(byte,byte)` | byte, byte |
| -101 / 0x9B | `W()` | UTF, byte |
| -100 / 0x9C | `U(byte,int,byte,int,int)` | byte, short, byte, int, int, short, short, byte, int, byte, byte, short |
| -99 / 0x9D | `w(byte,int)` | byte, int |
| -87 / 0xA9 | `G0()` | no explicit payload writes |
| -86 / 0xAA | `R(byte,int,byte,int)` | byte, int, byte, int, byte |
| -80 / 0xB0 | `C(byte,int)` | byte, int |
| -79 / 0xB1 | `N(int)` | int |
| -76 / 0xB4 | `E(int)` | byte |
| -74 / 0xB6 | `O(byte)` | byte |
| -72 / 0xB8 | `j(int,String)` | int, UTF |
| -67 / 0xBD | `j0(int)` | int |
| -66 / 0xBE | `H(short)` | short |
| -59 / 0xC5 | `g0(byte,byte,int)` | byte, byte, int |
| -57 / 0xC7 | `l(byte,int,int,int)` | byte, int, int, int |
| -56 / 0xC8 | `n(byte,int)` | int, byte |
| -54 / 0xCA | `k(int)` | int |
| -51 / 0xCD | `m(int,int,String)` | byte, UTF, int |
| -49 / 0xCF | `T(byte,int)` | int, byte |
| -47 / 0xD1 | `q0(String)` | UTF |
| -46 / 0xD2 | `G(byte,int,String)` | byte, short, UTF |
| -45 / 0xD3 | `C0(byte)` | byte |
| -43 / 0xD5 | `K0(byte,byte,byte,short)` | byte, byte, byte, short |
| -41 / 0xD7 | `F0(byte)` | byte |
| -40 / 0xD8 | `L(byte,byte)` | byte, byte |
| -38 / 0xDA | `B()` | no explicit payload writes |
| -34 / 0xDE | `X(byte)` | byte |
| -33 / 0xDF | `M()` | no explicit payload writes |
| -32 / 0xE0 | `F(short)` | short |
| -30 / 0xE2 | `E0(int,int)`, `b0(int)` | byte, byte, short / byte, int |
| -29 / 0xE3 | `Z(byte)` | byte |
| -28 / 0xE4 | `a0(byte)` | byte |
| -23 / 0xE9 | `h0()` | no explicit payload writes |
| -20 / 0xEC | `f0(int)` | short |
| -7 / 0xF9 | `i()` | byte flag, short x, optional short y |
| 6 / 0x06 | `g(byte,int)` | byte, short |
| 7 / 0x07 | `o0(byte,byte,short)` | byte, byte, short |
| 11 / 0x0B | `l0(int)` | short |
| 21 / 0x15 | `i0(int)` | byte |
| 22 / 0x16 | `Y(int,int,int)` | byte, byte, byte |
| 29 / 0x1D | `d0()` | no explicit payload writes |
| 33 / 0x21 | `c0(int)` | short |
| 34 / 0x22 | `r0(int)` | short |
| 114 / 0x72 | `x0(String,String,String)` | UTF, UTF, UTF |
| 126 / 0x7E | `e()` | UTF |
| 127 / 0x7F | `d(int,int)` | byte, short |

This is a method/opcode inventory, not yet a complete semantic protocol specification. Some methods may be overloaded or used in multiple gameplay contexts; callers must be traced before assigning feature labels.

## 5. Confirmed login builder

`a0/b.V(String account, String password, byte clientType)` creates outer opcode `-29` (`0xE3`) with subcommand byte 0, then writes:
1. account as modified UTF-8 via `DataOutputStream.writeUTF`;
2. password as modified UTF-8;
3. literal client version `2.5.0` as modified UTF-8;
4. client-type byte.

This is the client-side login request shape. It does not establish server-side password validation, credential hashing, account storage or session issuance.

## 6. Important distinctions and open questions

- TCP framing, payload serialization, XOR transformation, and gameplay opcode handling are separate layers. A compatible server must reproduce all four contracts.
- The initial empty `-27` request and `-27` key response are a transport negotiation, not a normal login exchange.
- The login opcode `-29` uses subcommand 0 client-to-server; inbound `-29` subcommand 2 is a server-list refresh in `a0/a.i()`. Direction and subcommand must be retained in any opcode table.
- The primary/secondary socket roles and the meaning of the negotiated host/port remain probable, not fully validated.
- The 24-bit length exceptions are confirmed reader code, but no live capture has yet shown a real message using each special opcode.
- Outbound builders with no explicit writes may still have payload written through helper calls or may be genuinely empty; inspect each method body/callers before finalizing its schema.
- The opcode list above is derived from the first packet constructor in each builder method. Any method containing multiple packet constructors needs a separate per-branch audit before its entry is treated as exhaustive.
- No claim is made that every listed outbound opcode is exercised in a normal gameplay session.
