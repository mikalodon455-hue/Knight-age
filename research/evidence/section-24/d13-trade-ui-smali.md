# Section 24 evidence — D=13 trade offer UI, item quantity, ready/exit and inbound updates

**Source:** GitHub Actions artifact 16726140042, workflow run 49224363174; nested `decoded-project-original.zip`, extracted from `decoded-original/smali/`.

**Target:** Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode 292.  
**Original APK SHA-256:** `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

## Source-file SHA-256 manifest

| Smali file | SHA-256 |
|---|---|
| `a0/a.smali` | `6b1d39420b65a585bd983c5ec3746e274ab0ac11c31f4b5120a0a84c554c18b2` |
| `a0/b.smali` | `10e58bb269a7464dcbe18c8e111091a98fde87cab9b1f6ebf1558d164c9d16e4` |
| `b0/y.smali` | `e116912758c791358c1f184a677a7cbf122a9339e4cfe8d2d636a99b9681f714` |
| `Z/Y.smali` | `449357c979e6031720e87d5dd6a46bdc652806d75dccd124fa0dde2004267858` |
| `Z/l.smali` | `4d8a0b4e2dd883d2e97acd02f89faa40ba2cc0eaa9cb0960bc37b3f0b33cf108` |
| `Z/q.smali` | `84926afd37b6b594e022b0b10407d3573fe4ee78f1b94acd6629525c2e9e020d` |

## 1. D=13 initialization and split layout

**`b0/y.smali:32666–32930`, method `c1(Lb0/e;)`:**

- Sets `D=13), resets `z/x/y), clears the primary controller's `d0` and `e0` vectors, and resets its transfer counters `v/w`.
- Wide-layout condition is exactly `Lf0/a.T > 2 * b0/y.L2`. When true, it creates a second `b0/y` controller in `Lf0/a.d0`, sets its state to 13, installs the Receive-side tab definition, and initializes that controller.
- The primary controller receives the Inventory/Give tab definitions; the secondary receives the Receive tab definition.
- The same peer object passed to `c1(peer)` is assigned to secondary `l0` (wide layout) and then to primary `l0`. Thus the two controllers share one peer object reference.
- The inbound -86/1 caller then calls primary `n1()` and sends -79 with the peer ID; the secondary's own `n1()` is part of its setup.

This is a width-threshold split, not a second peer lookup. The -79 handler still reads only primary `c0.l0`.

## 2. Inventory selection creates the Give action

**`b0/y.smali:80742–81404`, method `x()`:**

- Rejects the selection if the local player's `w` field equals 14, and returns when `x0 == -1`.
- For a nonzero selected row it resolves the selected `Z/l` from the local inventory/equipment arrays and stores it in controller field `T`.
- When the primary controller is in D=13, it creates a listener-bound `Z/c` callback with ID `0x1B58`, carrying the selected `Z/l` object.
- Its localized label is `Z/Y.p4`, whose value is **“Gunakan untuk bertukar”** (“Use for trade”). The same method uses a different callback ID/label for D=12 combination; those two screens are separate.

The item selected for offering is therefore drawn from the local player's item arrays; it is not a server-provided Receive record.

## 3. Callback 0x1B58: validation, quantity prompt, local copy and outbound /2

**`b0/y.smali:35717–36063`, listener method `e(int,Object)`:**

1. If controller flag `x` is already true, it shows `Z/Y.a4`: “Harap diunlock sebelum bertukar item ini” (“Unlock this item before trading it”) and returns.
2. It scans the primary Give vector `d0`. If an existing row has the same `Z/l.f` slot key as the selected item, it shows `Z/Y.Z3`: “Kamu telah memiliki item ini” (“You already have this item”) and returns.
3. If the selected stack quantity `Z/l.g > 1`, it opens an amount input. The localized prompt is `Z/Y.W3` (“Masukkan jumlah yang hendak ditukarkan”); the input label `Z/Y.X3` is “Masukkan jumlah”.
4. If the stack quantity is 1, it marks the selected source row, clones the relevant item fields into a new `Z/l`, appends the clone to `d0`, and sends outer -86/subcommand 2.
5. The amount-input submit path is `b0/y.b(String,String)`, around lines 30504–30664. It parses a positive integer and rejects a value greater than the selected stack's available `g) quantity. A valid value is copied into a new `Z/l`, appended to `d0), and sent through the same /2 sender. Invalid/non-numeric input uses the localized quantity error `Z/Y.U3): “Jumlah salah, harap ulang kembali”.

**Outbound serializer:** `a0/b.smali:3573–3655`, `R(BIBI)`. For subcommand 2 it writes exactly:

```
outer -86
byte 2
byte itemSlotKey   // selected Z/l.f, narrowed to signed byte
int32 quantity     // selected amount
```

The client adds the item to its local Give vector before sending. This proves local optimistic presentation, not server acceptance or transfer completion.

## 4. Callback 0x1B59: handler exists, UI construction not found

**`b0/y.smali:36064–36138`:**

The listener has a branch for ID `0x1B59`. It clears the selected row's local flag, removes that `Z/l` from primary `d0`, may refresh the secondary controller when its `E) state equals 1, and invokes `R(4,...)`.

For outer -86/subcommand 4, `R(BIBI)` writes only the subcommand byte; the supplied slot-key arguments are not serialized by this encoder.

**Important reachability limit:** a repository-wide exact search across all 580 original Smali files finds the literal `0x1B59` only at this handler branch. No constructor of a `Z/c` callback with ID `0x1B59` was found. The handler's intended removal behavior is clear, but this pass did **not** establish a normal UI path that creates/triggers it. Do not describe removal as a confirmed visible button/action until a dynamic ID-construction path is found.

## 5. Callback 0x1B5A: local ready/confirm action

**`b0/y.smali:36139–36172`:**

- Sets controller flag `z=true) first.
- Calls `Lf0/a.j()`.
- Sends outer -86/subcommand 7 through `R(7,-1,-1,-1)`.
- Calls `M()` after the send.

Because `M()` sends /3 only when `D==13 && z==false), this callback's order suppresses that /3 branch. The packet body is one byte: `[7]`. This is a local callback path and must not be conflated with inbound -86/7, which does not set `z).

The callback is created in `b0/y.smali:54477–54483` as ID `0x1B5A`.

## 6. Inbound outer -86 state updates

**`a0/a.smali:28557–28934`, dispatcher branch `:pswitch_23`:**

| Subcommand | Client-side behavior verified |
|---:|---|
| 0 | Reads peer ID and opens the trade invitation prompt via `b0/l.O(id)`. |
| 1 | Reads peer ID, resolves the entity, calls primary `c1(peer)`, initializes primary `n1()`, then sends -79 with the peer ID. |
| 2 | Reads one signed byte and removes the first matching `Z/l` from primary Give vector `d0` by `Z/l.f`. |
| 6 | Sets `y=true` on primary and secondary (if present); clears their Receive vectors `e0`; reads int32 state/value, signed-byte record count, then each item as signed short definition ID, int32 quantity, unsigned-byte nested-part count and nested `Z/o` parts. Records are appended to secondary `e0` when it exists, otherwise primary `e0`. It updates the corresponding controller's `w) field and refreshes the secondary/primary panel according to the active layout. |
| 7 | Calls `b0/H.a()`; if primary controller's active flag `a) is true, calls primary `M()`. This branch does not set `z), does not perform the /6 vector clearing/parsing, and does not call secondary `M()`. |

No explicit branches for subcommands 3, 4 or 5 were found in this parser. The signed /6 count is used directly as the loop bound; a nonpositive count skips record creation after the vectors have already been cleared. The nested part count is unsigned.

## 7. Shared exit behavior and important distinction

**`b0/y.smali:13022–13476`, method `M()`:**

- If `v0 > 0), it sets `m1=false` and returns before state-specific packet sends or the rest of the exit cleanup.
- Otherwise, if `D==13 && z==false`, it sends outer -86/subcommand 3 (one-byte body).
- D=15 has a separate outer -118 path; other states have their own navigation/cleanup branches. `M()` is not globally a trade-close method.
- In the /7 inbound path, only primary `M()` is called; the secondary controller is not sent through its own `M()` before the global secondary reference is cleared later in primary cleanup.
- In local callback 0x1B5A, `z=true` is set before /7 and M(), so the local ready action does not trigger /3.

The conditional inbound chain `-86/7 → primary M() → outbound -86/3` remains possible only when primary is active, D=13, `z=false`, and the `v0) early-return guard permits it. This is static control-flow evidence, not a runtime observation.

## 8. Evidence limits

- No live server, packet capture, or runtime test was used.
- The client does not prove whether /7 commits, locks, confirms, or finalizes a transaction.
- No server-side validation, atomicity, item transfer success, or currency/fee rules are inferred.
- The /4 removal handler is documented as code, but its visible callback constructor was not found in the complete original Smali tree.
- The meaning of the int32 state/value in inbound /6 remains unknown.

## 9. Original-versus-optimized cross-check

The artifact also contains the decoded optimized project. Its `b0/y.smali` SHA-256 is byte-for-byte identical to the original file above (`e116912758c791358c1f184a677a7cbf122a9339e4cfe8d2d636a99b9681f714`). The optimized tree also has the same two `0x1B58` literals (handler + constructor) and the same single `0x1B59` literal (handler only). This cross-check does not prove that no ID can be synthesized at runtime, but it rules out a difference between the two decoded builds for this class.


## 10. Targeted parser/dispatch comparison against the current optimized artifact

The current successful Actions artifact (workflow run **49393138274**, artifact **16812042801**) contains both `decoded-project-original.zip` and `decoded-project-optimized.zip`. I compared the D13-specific parser block and dispatch mapping directly, rather than comparing the entire `a0/a.smali` file (which differs elsewhere because of resource-download/cache changes).

- The complete outer -86 `:pswitch_23` parser block, ending at the next actual label `:pswitch_24`, is byte-identical between original and optimized decoded trees. Block SHA-256 in both: `7ca2c3a8a4e61ff957b85c9aaa9196713677148a939922836e9f326f3a69da26`.
- The packed-switch table `:pswitch_data_6` with base `-0x58` is byte-identical. Block SHA-256 in both: `dd529caed77a80736976d9ed61b0769e9cf68f7b9163702f0fb2502cd5e847f2`. Outer -86 is index 2 from -0x58 and maps to `:pswitch_23`.
- Whole files `a0/b.smali`, `b0/y.smali`, `Z/Y.smali`, `Z/l.smali`, and `Z/q.smali` are byte-identical between the two decoded trees. The whole `a0/a.smali` is not identical; only the D13 parser block and its dispatch table are confirmed unchanged here.

This targeted cross-check supports the client-side D13 parser/action reconstruction in both APKs without implying that the resource optimization changed or validated server behavior. No runtime test was performed.


## 11. Callback 0x1B59 reachability re-check

A second pass over the original D13 UI construction path confirms the existing reachability limit:

- `0x1B58`: one handler literal at `b0/y.smali:35717` and one constructor literal at `b0/y.smali:81010`. The constructor is in the Inventory-selection method `x()`, with the selected `Z/l` as payload.
- `0x1B59`: one literal at `b0/y.smali:36064`, inside listener method `e(int,Object)` only. The handler expects a `Z/l`, removes it from primary Give vector `d0`, and sends /4.
- `0x1B5A`: handler literal at `b0/y.smali:36139` and constructor literal at `b0/y.smali:54481`. The constructor is in the D13 ready/confirm popup path.

The D13 Inventory menu construction in `b0/y.x()` creates 0x1B58; the D13 ready/confirm popup in `b0/y.o1()` creates 0x1B5A. The D13 row/input branch also creates other state-specific callbacks, but this pass found no 0x1B59 constructor there, no 0x1B58→0x1B59 arithmetic derivation, and no separate D13-local callback object carrying 0x1B59. Generic callback forwarding/copying exists elsewhere in the app, but no concrete chain from those generic paths to a D13 0x1B59 payload was established.

**Disposition:** retain 0x1B59 as a handler-only branch with no demonstrated normal user-facing trigger. This does not prove that the branch is impossible at runtime; it means the complete D13 local construction paths reviewed here do not expose it. Reopen only if a concrete runtime or data-driven callback source is found.
