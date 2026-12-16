# b0/y interface and screen-controller reconnaissance

## Evidence baseline

Original Chú Bé Rồng Online 2.5.0 APK, package `com.bluedragonss.boysss`, versionCode `292`, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

This document extends the class-level call-graph note that marked `b0/y` as a high-connectivity class whose role was unresolved. It does not duplicate the network opcode definitions in the TCP inventory.

Primary source: `smali/b0/y.smali`.

## 1. Class boundary and size

`b0/y`:
- extends `java.lang.Object`;
- implements `LZ/i`, whose single callback is `e(int,Object)`;
- implements `b0/m`, whose methods are `a()` and `b(String,String)`;
- declares 202 fields and 127 methods in the decoded Smali file.

It is not a single-purpose model class. Its fields include numerous static string/array tables and instance state for controls, vectors, panels, text inputs, selected entities, flags and screen-specific values. The constructor initializes a shared vector `u`, a reusable `Z/c` control, and many nested string-array structures. This is consistent with a large game UI/screen coordinator, but each screen's exact product label still needs method-by-method tracing.

## 2. Interface contracts

### `LZ/i.e(int,Object)`: event callback

The method `b0/y.e(int,Object)` is a large event dispatcher. It receives integer event IDs and an optional typed object, then routes the event into state changes, local UI updates and outbound packet builders.

Examples confirmed near the beginning of the method:
- event ID `0x270F` expects a `Z/W` object and sends its integer field through `La0/b.w0(int)`;
- event ID `0x29997` invokes a local file/state operation using key `levelScreenKN`, then calls the `LH/g` helper;
- event IDs `0x1770` and `0x1771` operate on `Z/l` entries in the instance vector `u`, remove/update entries and may display a duplicate-entry message.

These IDs are UI callback identifiers, not TCP opcodes. The packet number is determined by the `La0/b` method ultimately called.

### `b0/m.a()` and `b0/m.b(String,String)`

The two interface methods are implemented by both `b0/y` and `b0/l`. In `b0/y`, `a()` and `b(String,String)` are substantial screen/control paths. The latter constructs and updates UI objects and invokes several outbound message builders. The interface itself does not define the semantic screen category.

## 3. Rendering-method family

Methods such as `T(La0/b;)`, `U(La0/b;)`, `V(La0/b;)`, `W(La0/b;Lb0/e;)`, `X(La0/b;)`, `Y(La0/b;)`, `Z(La0/b;)`, `a0(La0/b;)`, `b0(La0/b;)`, `c0(La0/b;)`, `d0(La0/b;Z)`, `e0(La0/b;)`, `f0(La0/b;)`, `g0(La0/b;)`, `h0(La0/b;)`, `m0(La0/b;)`, `n0(La0/b;)`, `o0(La0/b;)`, `p0(La0/b;)`, `q0(La0/b;)`, `r0(La0/b;)`, `t0(La0/b;)`, `u0(La0/b;)`, `v0(La0/b;)` and `w0(La0/b;)` receive the `La0/b` drawing facade.

For example, `T(La0/b;)`:
- reads the drawing facade's current offsets through `P()` and `Q()`;
- changes/restores draw offsets through `D0(int,int)`;
- branches on the current UI state and selected local-player fields;
- calls `b0/l.f0(La0/b;)` to draw world-manager content in one of its branches;
- uses the facade's image/text/primitive drawing methods extensively.

In this context `La0/b` is used as a graphics/drawing context, not necessarily as a network writer. The same obfuscated class is also the outbound packet builder in the separate `a0/b` class; keep the two descriptors distinct:
- `La0/b`: drawing/UI facade;
- `La0/b` is not the packet class; the packet builder is `a0/b` (descriptor `La0/b;`), while drawing methods here accept the separate object descriptor `La0/b;`? 
The actual type descriptor in these method signatures is `La0/b;`; inspect the declaration and method bodies before classifying individual calls. In this Smali namespace, `La0/b` is the network facade used by the rest of the client; its methods `P/Q/D0` and drawing methods are overloaded responsibilities. Therefore do not infer that every call to it inside a render method queues a packet.

The method-family split is established by its method bodies: render callbacks invoke coordinate, image, text and primitive routines; packet builders queue a `LY/a` object through `g0/b.j()`. A complete descriptor-level split of every facade method remains part of the callsite audit.

## 4. Direct outbound packet-builder callsites

A static scan of `b0/y` found these instance methods directly invoking outbound builder methods on `a0/b`:

| UI/controller method | Outbound builder methods observed |
|---|---|
| `C()` | `d0()`, `I(byte,byte)`, `c0(int)` |
| `D0()` | `q0(String)` |
| `E()` | `d(int,int)` |
| `M()` | `R(byte,int,byte,int)`, `w0(int)` |
| `N()` | `R(byte,int,byte,int)` |
| `b(String,String)` | `G(byte,int,String)`, `R(byte,int,byte,int)`, `U(byte,int,byte,int,int)`, `j(int,String)`, `m(int,int,String)`, `q0(String)` |
| `v()` | `G(byte,int,String)`, `m(int,int,String)`, `k(int)`, `T(byte,int)`, `q0(String)` |
| `o1()` | `C(byte,int)`, `E(int)`, `R(byte,int,byte,int)`, `U(byte,int,byte,int,int)`, `e0(byte)`, `i0(int)`, `w(byte,int)` |
| `t1()` | `U(byte,int,byte,int,int)` |
| `e(int,Object)` | `C(byte,int)`, `E(int)`, `I(byte,byte)`, `K0(byte,byte,byte,short)`, `L(byte,byte)`, `R(byte,int,byte,int)`, `U(byte,int,byte,int,int)`, `g(byte,int)`, `k(int)`, `m(int,int,String)`, `n(byte,int)`, `o0(byte,byte,short)`, `w0(int)` |

The exact outer opcodes and primitive payload shapes for these builder methods are already listed in [the TCP transport/opcode inventory](tcp-transport-framing-and-opcode-index.md). The table here records which UI methods can reach those builders; it does not assign a feature label to a packet solely from its obfuscated method name.

Several methods that accept `La0/b` are drawing/rendering methods and use its drawing APIs. They should not be mistaken for network sends merely because the same facade class contains packet-writing methods.

## 5. Relationship to the rest of the client

- `f0/a.c0` holds a `b0/y` instance, used by other classes as the current UI/controller object.
- `g0/e`, `g0/f`, `g0/g` and `Z/v` access its flags and drawing state.
- `b0/l` also implements `b0/m`, indicating that the interface is a shared callback/control contract rather than a unique screen type.
- The class is heavily connected to the world manager, player/entity state and the outbound packet facade.

This confirms `b0/y` is a major first-party UI/controller hub. It should be decomposed by callback ID and render method rather than assigned one guessed label.

## 6. Confirmed vs unresolved

**Confirmed statically**
- 202 field declarations and 127 method declarations.
- Implements `LZ/i` and `b0/m`.
- `e(int,Object)` is an integer-ID callback dispatcher.
- It contains many drawing/rendering callbacks taking the shared facade.
- Multiple controller methods directly invoke outbound packet builders.
- The class is referenced from the game surface, input/render helpers and world/entity paths.

**Unresolved**
- Exact names/categories of each UI panel or screen.
- Complete callback-ID → state mutation → packet → response mapping.
- Exact distinction between UI drawing and packet operations for every overloaded facade method.
- Full meaning of the static string/array tables and most instance fields.
- Which methods are active in normal play versus special screens or alternate game modes.

No APK or game code was modified.
