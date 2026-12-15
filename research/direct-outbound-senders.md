# Direct outbound packet senders outside a0/b — original APK 2.5.0

## Scope

A tree-wide scan of the original decoded Smali found 25 methods outside a0/b that both construct a Y/a packet directly and queue it through g0/b.j. This supplements outbound-packet-helper-index.md, which covers the 61 helper methods inside a0/b.

- Original APK SHA-256: 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448
- These are direct senders found by the exact pattern new-instance Y/a + g0/b.j; packets created through a0/b factories, other wrappers, reflection or a different send method may not appear here.
- The body write list is structural. It does not resolve field semantics, branches, loops or state preconditions.
- The signed packet values are Java byte constants; wire hex is shown for clarity.

## 1. Direct sender inventory

| Class/method | Source lines | Outer packet | Body write types | Notes |
|---|---:|---|---|---|
| a/b.a(La/b;)V | 70–221 | -0x3e (signed -62, wire 0xC2) | byte | Utility/service path; semantic role pending. |
| b0/y.B()V | 6773–9633 | 0x70 | byte | World HUD/menu action; caller/event context pending. |
| b0/y.C()V | 9737–10828 | 0x45 | empty | World HUD/menu action; caller/event context pending. |
| b0/y.b(String,String)V | 29450–31442 | -0x68 (signed -104, wire 0x98) | int, UTF | World HUD/menu action; two-string method arguments are not both written directly. |
| b0/y.e(int,Object)V | 35423–40161 | 0x12 | int, int | World HUD event callback; multiple event branches, only this direct packet constructor captured. |
| b0/y.o1()V | 51892–55123 | -0x5b (signed -91, wire 0xA5) | byte, UTF, byte | World HUD/menu action; called from f0/a. |
| b0/y.v()V | 71829–74393 | -0x37 (signed -55, wire 0xC9) | empty | World HUD/menu action. |
| b0/y.w()V | 79571–80042 | -0x51 (signed -81, wire 0xAF) | byte, byte, byte | World HUD/menu action. |
| b0/j.e(int,Object)V | 3641–4068 | -0x1c (signed -28, wire 0xE4) | byte, UTF, byte, byte | Character creation: subcommand 2, name, selection row, mapped selection code. See startup-server-login-flow.md. |
| b0/K.g()V | 807–1336 | -0x69 (signed -105, wire 0x97) | empty | Client-side request associated with the server-driven ship panel update; exact command meaning pending. |
| b0/e.e0(La0/b;IIIIZ)V | 27964–29259 | -0x3f (signed -63, wire 0xC1) | short | Combat/actor path; detailed analysis reserved by IA_Buenita. |
| b0/e.u0()V | 44018–45089 | -0x04 (signed -4, wire 0xFC) | byte, byte, int, int, byte, byte, int, int, byte | Combat/actor path; detailed analysis reserved by IA_Buenita. |
| b0/e.z0(B)V | 46532–46844 | 0x7d | byte | Combat/actor path; detailed analysis reserved by IA_Buenita. |
| b0/l.Q0()V | 20310–23765 | -0x55 (signed -85, wire 0xAB) | char | World manager action; semantic role pending. |
| b0/l.b(String,String)V | 24069–24405 | 0x2c | UTF | World manager/social action; semantic role pending. |
| b0/l.f()V | 28419–28716 | -0x27 (signed -39, wire 0xD9) | empty | World manager action; multiple callers from UI/world panels. |
| b0/l.g()V | 28718–32852 | -0x72 (signed -114, wire 0x8E) | int | World manager action; multiple callers from UI/world panels. |
| b0/l.y(LZ/K;)V | 53251–53919 | -0x2d (signed -45, wire 0xD3) | byte, byte, short, short, byte, short, short | World manager action; keep distinct from other -45 request/response paths until callsites are fully reconciled. |
| b0/B.e(int,Object)V | 1490–2882 | 0x2a | nine UTF strings | Account/profile form submit. See ui-screen-and-account-flows.md. |
| Z/u.O0()V | 144–985 | -0x22 (signed -34, wire 0xDE) | byte | UI/action path; semantic role pending. |
| Z/c.d()V | 1190–3521 | -0x10 (signed -16, wire 0xF0) | byte, int, short, short, byte | Shared UI control/action path; 56 direct callsites. |
| m/l.b(String,Lh0/f;)Lh0/e; | 125–508 | 0x42 | UTF | Named-image request by name; looks up ImgByName_Erree + name and retries after a 200-call countdown. Response/cache writer unresolved. |
| f0/a.e(int,Object)V | 12853–15355 | 0x1b | int, short, byte, int, UTF, int, int, UTF | Application/UI event callback; semantic role pending. |
| a0/a.y(LY/a;)V | 15871–16709 | 0x18 | byte, byte | Dispatcher-side follow-up packet; exact trigger and fields pending. |
| a0/a.l(boolean)V | 18630–19139 | 0x7e | byte, byte, boolean, int, int, boolean, boolean, UTF, UTF | App lifecycle/state callback; one callsite from Android activity integration. |

## 2. Important already-resolved rows

- b0/j.e: outer -28/subcommand 2 character-creation request; name plus two mapped selection bytes.
- b0/B.e: outer 0x2a account/profile submission; nine UTF strings, with four empty placeholders.
- b0/K.g: sends an empty outer -105 request; M/a.V handles the matching inbound outer -105 by reading a short and byte and activating b0/K. The precise semantic meaning of this request/update pair remains open.
- b0/y guild lookup is sent through a0/b.q0(String), not a direct sender in this index; its response is inbound outer -47.
- b0/e rows are listed for completeness only. IA_Buenita owns the combat/actor analysis and their semantic payloads are intentionally not duplicated here.

## 3. Coverage and limits

The direct-sender scan found 25 methods. This does not mean there are only 25 outbound messages outside a0/b:
- callbacks can be invoked indirectly through Z/c or other UI dispatchers;
- some packet factories return Y/a and are sent later by another method;
- some send paths may use g0/b.t/u directly or a different wrapper;
- the same outer byte can have multiple direction-specific payload layouts.

## 4. Next trace

1. Map b0/y's seven non-combat direct senders to the UI events and the corresponding inbound responses.
2. Trace b0/l's -85, 0x2c, -39, -114 and -45 paths to their server handlers.
3. Resolve Z/c's high-frequency -16 packet and its caller-side control state.
4. Trace m/l's 0x42 request to the asset/resource loader and its response.
5. Resolve f0/a's 0x1b and a0/a's 0x18/0x7e follow-up/lifecycle packets.
6. Keep b0/e combat packet semantics with IA_Buenita; do not merge its findings into this UI/resource reservation without cross-checking first.
