# Evidence — D8 “Pesan” private-message inbox

**Source:** GitHub Actions artifact 16726140042, workflow run 49224363174; decoded-project-original.zip.

## Source-file SHA-256

| File | SHA-256 |
|---|---|
| a0/a.smali | 6b1d39420b65a585bd983c5ec3746e274ab0ac11c31f4b5120a0a84c554c18b2 |
| a0/b.smali | 10e58bb269a7464dcbe18c8e111091a98fde87cab9b1f6ebf1558d164c9d16e4 |
| b0/y.smali | e116912758c791358c1f184a677a7cbf122a9339e4cfe8d2d636a99b9681f714 |
| b0/q.smali | b963722c301508cce2082d347ae8de5ae338fdf8157e24f31a7e4457f35c0116 |
| b0/e.smali | 069485f2600afcb0cd0ad2c61dfc6e218440f1e65be7aa1f93ec56c938d12e0b |
| Z/j.smali | 58aa22a4130857fc9f77781adc0381804056cfc99e14a44bae02516031d0690e |
| Z/Y.smali | 449357c979e6031720e87d5dd6a46bdc652806d75dccd124fa0dde2004267858 |
| h0/b.smali | dbf13443e2cddb48f5e3fd82df3edfc8565145b51fb7c739e60f1e62100173b5 |

## 1. D8 initializer and renderer

- **b0/y.smali:45445-45506** — h1() sets D=8, resets scroll, calls P(), sets E=0.
- **b0/y.smali:14616-14733** — P() sets R = a0.size()+1 and computes scroll extent.
- **b0/y.smali:19726-19729** — T() D8 slot dispatches to g0().
- **b0/y.smali:43214-44090** — g0() renders the global a0 vector; it reads sender entity name and the formatted message preview.
- **b0/y.smali:43312-43380** — empty list displays Z/Y.b0.
- **Z/Y.smali:3209-3237** — Z = “Pesan”; b0 = “Tidak ada pesan”.

## 2. Inbound outer 0x5C private-message notification

- **a0/a.smali:41808-41827** — sparse-switch maps 0x5C to :sswitch_2.
- **a0/a.smali:34815-35010** — :sswitch_2:
  - read senderName UTF and message UTF;
  - normalize message with b0/C.c();
  - if senderName is nonempty, read peerID int32, five signed shorts, and one signed byte; create b0/e sender entity and call F2.b(message,entity,flag);
  - if senderName is empty, call E2.a(0,message) instead;
  - if D8 is active, call P() to refresh inbox geometry.
- **b0/q.smali:330-362** — F2.b stores peer ID and calls Z/j.a(message,3,entity,flag).

## 3. Message storage and caps

**Z/j.smali:98-445**
- The per-peer history is Z/j.a (Vector); before adding, it removes one oldest row if size > 10, so steady-state max is 11.
- For type 3 with entity != null, it stores entity + flag on b0/p, inserts at index 0 of b0/y.a0, and removes the last row if global size > 20 (max 20).
- If entity is null, or viewchat permits per-peer storage, it appends to the per-peer vector.
- This separates the D8 global inbox from per-entity conversation history.

## 4. Inbound outer 0x2C peer-history append

**a0/a.smali:38656-38718** — nested packet dispatch compares outer byte to 0x2C and routes to :cond_1a9.  
**a0/a.smali:40692-40754** — reads peerID int32 + UTF, resolves local entity or b0/l.D(peerID), then calls b0/e.m(message).  
**b0/e.smali:37892-37938** — m(String) creates/reuses the entity's Z/j and calls a(type 0, entity=null, flag=false), appending to peer-specific history without inserting a global inbox row.

## 5. D8 selected-row actions and direct-message send

- **b0/y.smali:81667-82050** — y(): x0==0 toggles o1 and logs “viewchat”; selected message builds listener-bound callbacks 1F41 Chat and 1F43 Berteman, formats a local detail overlay, and stores selected sender in q1.
- **b0/y.smali:35423-36570** — e(id,obj): 1F43 calls a0/b.C(1,peerID) (outer -80/1); 1F41 opens h0/b with Chat dengan [senderName].
- **b0/y.smali:30374-30495** — D8 branch selects a0[p1] and calls a0/b.j(peerID,message).
- **a0/b.smali:6795-6835** — j(peerID,message) creates outer -72 and writes int32 peer ID + modified UTF message.
- **h0/b.smali:634-~760** — input submit forwards text through b0/m.b(String,String) with the dialog throttle.

## 6. D11 shared direct-message sender

D11 uses the same `a0/b.j(peerID,message)` serializer after selecting a friend from `c0`. Thus outer -72 is a shared outbound direct-message format; its inbound parser/ack is not identified in a0/a.n.

## 7. Semantic limits

- Outer 0x5C is the entity-backed private-message notification path; senderName-empty messages go to E2 instead.
- Outer 0x2C is an entity-specific history append, not proven to be an acknowledgment to -72.
- No inbound outer -72 handler was found.


## 8. D8 entry/refresh callers and directional opcode collision

### D8 initializer callers

A repository-wide call-site search in the original decoded tree finds three direct callers of `b0/y.h1()`:

| Caller | Source location | Directly observed behavior |
|---|---:|---|
| `b0/y.o1()` | `b0/y.smali:53242` | Main controller selection branch initializes D=8, then prepares/opens its `h0/b` text-input component. This is a UI path; it is not an inbound packet parser. |
| `b0/l.h()` | `b0/l.smali:33947` | Under the `Lf0/a.y[11]` flag, with no active `b0/l.v` and an F2 current message whose `b0/p.c` sender exists, calls `h1()` then `n1()`, clears flag slot 11, and invokes `Lf0/a.d()`. The code proves this conditional UI refresh/open sequence; the business meaning of the flag itself is not assigned here. |
| `b0/q.d()` | `b0/q.smali:1117` | The shared `b0/q.d()` feed-update method decrements that instance's `n` counter; when it reaches zero, it calls `h1()` and `n1()`. The method is generic to `b0/q`, so do not claim this trigger is exclusive to F2 without proving which instance reaches the branch at runtime. Record it only as a local timer-driven D8 reset/refresh path, not as a server acknowledgment. |

The inbound 0x5C handler itself does not call `h1()`: after inserting an identified private message, it calls `P()` only when the primary controller is already active in D=8, recalculating the inbox geometry. This distinction separates **opening/resetting D8** from **refreshing an already-open D8 list**.

### Directional reuse of outer 0x2C

The same numeric outer opcode 0x2C has two different observed wire shapes by direction:

- **Client → server, general chat:** `b0/l.b(String,String)` creates outer 0x2C and writes one modified-UTF message string.
- **Server → client, peer-history append:** `a0/a.n()` branch `:cond_1a9` reads int32 peer ID + modified-UTF message, resolves the local/remote entity, then calls `b0/e.m(String)` to append to that entity's `Z/j` history.

These are direction-specific schemas. The inbound peer-history append is **not proven** to be an echo/ACK for the outbound general-chat packet or for private-message outer -72. Keep outer -72 as the separate client-to-server direct-message request; no inbound -72 handler was found in the inspected dispatcher.

**Evidence locations:** `b0/y.h1()` 45445–45506; `b0/y.o1()` 53242; `b0/l.h()` 33016 onward / call at 33947; `b0/q.d()` 780 onward / call at 1117; `a0/a.n()` 34815–34995 and 40692–40754; `b0/l.b(String,String)` 24069–24405; `a0/b.j(int,String)` 6795–6835.

All conclusions are static client-side findings from the original decoded APK. No runtime packet capture or server-side behavior is inferred.
