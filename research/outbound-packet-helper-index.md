# Outbound packet helper index — original APK 2.5.0

## Scope and method

This index covers the methods in a0/b.smali that construct a Y/a packet and queue it through g0/b.j. It is a structural inventory of the main outbound helper class, not yet a semantic specification of every server command.

- Original APK SHA-256: 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448
- 61 packet-sending methods in a0/b; 272 callsites across the decoded Smali tree.
- The signed packet values below are Java byte constants; the wire-byte column shows their unsigned byte representation.
- Body write types are listed in order as seen in the method body. Conditional branches, repeated loops and variable byte-array tails are not fully expressed by this shorthand.
- The first byte written by the packet factory is shown separately for the -29 and -28 families: a0/b.Z(sub) creates outer -29 and writes the subcommand; a0/b.a0(sub) creates outer -28 and writes the subcommand.
- All rows below queue through g0/b.j. The exact selected connection object is held by the a0/b instance and must be traced at the callsite; do not infer primary vs secondary channel from the outer packet number alone.
- Direct packet constructors/senders outside a0/b are not included yet.

## 1. Complete helper index

| Helper | Outer packet | Body write types (in order) | Call sites | Representative callers |
|---|---|---|---:|---|
| B()V | -0x26 (signed -38, wire 0xDA) | empty | 2 | h0/d, b0/E |
| C(BI)V | -0x50 (signed -80, wire 0xB0) | byte, int | 4 | b0/y, Z/c |
| C0(B)V | -0x2d (signed -45, wire 0xD3) | byte | 19 | b0/e |
| E(I)V | -0x4c (signed -76, wire 0xB4) | byte | 2 | b0/y |
| E0(II)V | -0x1e (signed -30, wire 0xE2) | byte, byte, short | 3 | b0/y |
| F(S)V | -0x20 (signed -32, wire 0xE0) | short | 6 | b0/D, b0/j, a0/a |
| F0(B)V | -0x29 (signed -41, wire 0xD7) | byte | 1 | a0/a |
| G(BILjava/lang/String;)V | -0x2e (signed -46, wire 0xD2) | byte, short, UTF | 7 | b0/y, b0/I, Z/c |
| G0()V | -0x57 (signed -87, wire 0xA9) | empty | 3 | a0/a |
| H(S)V | -0x42 (signed -66, wire 0xBE) | short | 2 | m/e |
| H0()V | outer -28, subcommand 8 (0x08) | empty after subcommand | 2 | a0/a |
| I(BB)V | -0x67 (signed -103, wire 0x99) | byte, byte | 7 | b0/y, b0/l, f0/a |
| I0()V | outer -28, subcommand 6 (0x06) | empty after subcommand | 2 | a0/a |
| J0()V | outer -28, subcommand 7 (0x07) | empty after subcommand | 2 | a0/a |
| K0(BBBS)V | -0x2b (signed -43, wire 0xD5) | byte, byte, byte, short | 9 | b0/y, b0/l |
| L(BB)V | -0x28 (signed -40, wire 0xD8) | byte, byte | 7 | b0/y |
| M()V | -0x21 (signed -33, wire 0xDF) | empty | 3 | b0/e, Z/X |
| N(I)V | -0x4f (signed -79, wire 0xB1) | int | 3 | b0/l, Z/c, a0/a |
| O(B)V | -0x4a (signed -74, wire 0xB6) | byte | 3 | b0/E, a0/a |
| R(BIBI)V | -0x56 (signed -86, wire 0xAA) | byte, int, byte, int, byte | 11 | b0/y, Z/c |
| S(Lh0/g;)V | -0x6f (signed -111, wire 0x91) | short, UTF | 2 | b0/o |
| T(BI)V | -0x31 (signed -49, wire 0xCF) | int, byte | 2 | b0/y |
| U(BIBII)V | -0x64 (signed -100, wire 0x9C) | byte, short, byte, int, int, short, short, byte, int, byte, byte, short | 17 | b0/y |
| V(String,String,B) | outer -29, subcommand 0 (0x00) | UTF, UTF, UTF, byte | 6 | h0/d, b0/E, M/a |
| W()V | -0x65 (signed -101, wire 0x9B) | UTF, byte | 4 | h0/d, b0/E |
| X(B)V | -0x22 (signed -34, wire 0xDE) | byte | 2 | Z/u, a0/a |
| Y(III)V | 0x16 (wire 0x16) | byte, byte, byte | 5 | f0/a |
| b0(I)V | -0x1e (signed -30, wire 0xE2) | byte, int | 2 | b0/l, Z/c |
| c(BB)V | -0x7f (signed -127, wire 0x81) | byte, byte | 3 | b0/i |
| c0(I)V | 0x21 (wire 0x21) | short | 3 | b0/y, b0/l |
| d(II)V | 0x7f (wire 0x7F) | byte, short | 2 | b0/y, b0/A |
| d0()V | 0x1d (wire 0x1D) | empty | 3 | b0/y, f0/a |
| e()V | 0x7e (wire 0x7E) | UTF | 2 | a0/a |
| e0(B)V | -0x6c (signed -108, wire 0x94) | byte | 2 | b0/y, Z/c |
| f0(I)V | -0x14 (signed -20, wire 0xEC) | short | 2 | b0/l, Z/c |
| g(BI)V | 0x06 (wire 0x06) | byte, short | 7 | b0/y |
| g0(BBI)V | -0x3b (signed -59, wire 0xC5) | byte, byte, int | 7 | Z/c |
| h([B)V | -0x71 (signed -113, wire 0x8F) | repeated byte values, count = b0/l.W2.length (reads p1[i] for each index; no explicit count prefix) | 2 | b0/l |
| h0()V | -0x17 (signed -23, wire 0xE9) | empty | 3 | b0/e, Z/X |
| i()V | -0x07 (signed -7, wire 0xF9) | byte, byte, short, short | 31 | b0/e, b0/l, Z/c, Z/X |
| i0(I)V | 0x15 (wire 0x15) | byte | 3 | b0/y, Z/c, a0/a |
| j(ILjava/lang/String;)V | -0x48 (signed -72, wire 0xB8) | int, UTF | 2 | b0/y, b0/l |
| j0(I)V | -0x43 (signed -67, wire 0xBD) | int | 4 | h0/h, f0/a |
| k(I)V | -0x36 (signed -54, wire 0xCA) | int | 2 | b0/y |
| k0(I)V | outer -28, subcommand 10 (0x0A) | byte after subcommand | 1 | a0/a |
| l(BIII)V | -0x39 (signed -57, wire 0xC7) | byte, int, int, int | 3 | Z/c |
| l0(I)V | 0x0B (wire 0x0B) | short | 7 | b0/e, b0/d, b0/u, b0/c |
| m(IILjava/lang/String;)V | -0x33 (signed -51, wire 0xCD) | byte, UTF, int | 3 | b0/y |
| n(BI)V | -0x38 (signed -56, wire 0xC8) | int, byte | 4 | b0/y |
| o()V | outer -28, subcommand 13 (0x0D) | empty after subcommand | 2 | b0/l, a0/a |
| o0(BBS)V | 0x07 (wire 0x07) | byte, byte, short | 2 | b0/y |
| q0(String)V | -0x2f (signed -47, wire 0xD1) | UTF | 4 | b0/y |
| r0(I)V | 0x22 (wire 0x22) | short | 6 | b0/l, a0/a |
| s0()V | -0x78 (signed -120, wire 0x88) | empty | 3 | b0/l, M/a, f0/a |
| t0()V | -0x79 (signed -121, wire 0x87) | empty | 3 | b0/l, M/a, f0/a |
| u0([Lh0/i;)V | -0x7d (signed -125, wire 0x83) | byte count, repeated UTF | 2 | b0/g |
| v0(I,[B)V | -0x6e (signed -110, wire 0x92) | byte, int, short, variable binary data | 2 | M/a |
| w(BI)V | -0x63 (signed -99, wire 0x9D) | byte, int | 3 | b0/y |
| w0(I)V | -0x76 (signed -118, wire 0x8A) | int | 2 | b0/y |
| x0(String,String,String)V | 0x72 (wire 0x72) | UTF, UTF, UTF | 3 | Google Play billing classes |
| y0()V | outer -29, subcommand 2 (0x02) | byte, byte, boolean, int, int, boolean, boolean, UTF; optional resource-info branch unresolved | 6 | h0/d, b0/E, M/a, f0/a |

## 2. Known high-confidence helper semantics

These are already tied to concrete UI/resource workflows elsewhere in the research notes:

- V(String,String,B): outer -29/subcommand 0. Used for token-based login and server-triggered credential reauthentication; payload mode depends on the strings and final byte.
- W(): outer -101. Token request; UTF account identifier + byte.
- y0(): outer -29/subcommand 2. Client-info/compatibility packet; writes clienttype, screen/device flags, dimensions, platform name plus version. The optional res/info stream path needs separate verification.
- q0(String): outer -47. Guild-name lookup request; one UTF string. Inbound -47 returns a guild roster or “Cannot find clan”.
- u0(h0/i[]): outer -125. Reply to the generic server-driven list/input prompt; byte count plus repeated UTF values.
- d(II): outer 0x7f. Radar refresh request; b0/y.E() sends d(0,-1), yielding byte 0 with no optional short.
- j0(int): outer -67. Map image/tile request; int image index. Inbound -67 returns index + length-prefixed image bytes.
- a0(B) factory family: outer -28; used for resource/world subcommands including character creation -28/2 and world data updates.
- Z(B) factory family: outer -29; used for client-info -29/2 and login -29/0.

## 3. What this index does not claim

- The write-type sequence is not a full field schema. For each helper, the next pass must map register sources to field meaning, conditional writes, loops, byte-array tails and state preconditions.
- Similar outer packet numbers do not guarantee the same direction or semantics. The same outer code can have a server-to-client and client-to-server shape.
- The helper list does not prove that no other class constructs packets directly. A separate tree-wide scan of all Y/a constructors and g0/b.j calls is still required.
- The selected g0/b connection (primary or secondary) must be established from the a0/b instance state and the caller; do not assume all packets use one socket.

## 4. Next pass

1. Trace each helper's exact payload fields and callsite context, prioritizing the 61 methods with highest caller counts.
2. Scan all Smali for direct Y/a construction and g0/b.j calls outside a0/b.
3. Link inbound handlers to each outbound helper by opcode and state transition.
4. Identify which helpers are startup/auth, resources, world state, guild/social, combat, billing, map, or UI.
5. Keep the original APK immutable; this is server-protocol research only.
