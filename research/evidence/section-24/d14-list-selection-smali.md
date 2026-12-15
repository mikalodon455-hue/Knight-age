# Evidence — outer -91 state-14 list and selected-index request

**Source:** GitHub Actions artifact 16726140042, workflow run 49224363174; decoded-project-original.zip.

## Source-file SHA-256

| File | SHA-256 |
|---|---|
| a0/a.smali | 6b1d39420b65a585bd983c5ec3746e274ab0ac11c31f4b5120a0a84c554c18b2 |
| b0/y.smali | e116912758c791358c1f184a677a7cbf122a9339e4cfe8d2d636a99b9681f714 |
| g0/b.smali | 1cd620e49a755c9cd6772a4cc1d5a7c7499114ce70c10e80854bc2ca8e30527e |

## 1. Inbound list body

**a0/a.smali:29323-29396**, `:pswitch_27`:
- reads signed byte count;
- allocates K/L string arrays;
- reads two modified UTF strings per row;
- calls b0/y.g1() then b0/y.n1().

**b0/y.smali:29398-29448**, g1(): sets D=14 and 24-unit row spacing. **b0/y.smali:19542-19625** renders K[i] and L[i] in two columns.

## 2. State-14 input trigger

**b0/y.smali:55105-55122**, o1() packed-switch table: base 7; D=14 maps to `:pswitch_6`.

**b0/y.smali:54138-54155**, `:pswitch_6`: after its selection guard, sets `r1=true` and calls `M()`.

## 3. Outbound -91 packet

**b0/y.smali:52439-52578**:
- outer guard: `m>=q0-10`, `n>=q0-10`, `k0==0`;
- requires `r1=true`, local entity `L>0`, `w!=14`;
- D=14 branch constructs `LY/a(-0x5b)`;
- writes `x0` using `DataOutputStream.writeByte`;
- enqueues via `g0/b.j(LY/a)`.

Global search across the 580 decoded Smali files found no other `new LY/a(-0x5b)` constructor. Thus the outbound body is exactly one selected-index byte, not the initial list-fetch request.

## 4. Semantic limits

The server-fed rows remain two arbitrary UTF fields without entity IDs or type codes. The selected index is sent back under the state/scroll guards. The category and initial request trigger remain unknown.


## 5. Original/optimized cross-check and complete caller inventory

### Initializer caller

A repository-wide search of the original decoded tree finds exactly one direct call to `b0/y.g1()`: `a0/a.smali` in the inbound outer -91 parser at line 29389. The other textual `->g1()V` hits in `b0/e.smali` are calls to `b0/e.g1()`, a different class/method. Thus the state-14 initializer is reached directly from the server-fed list parser; no independent local initializer caller was found.

This does **not** prove which earlier request, if any, caused the server to send the list. No request/fetch packet is correlated to this response by the direct caller graph. Keep the initial fetch trigger unknown.

### Exact dispatcher arithmetic

The parser's packed-switch table `:pswitch_data_5` has base signed value `-0x63` and maps its ninth entry (index 8) to `:pswitch_27`. Therefore the outer value is `-0x63 + 8 = -0x5B`, signed decimal **-91**, byte **0xA5**. The parser body reads a signed-byte row count and two modified UTF strings per row, then calls `g1()` and `n1()`.

### One outbound constructor; delayed guarded send

A repository-wide search of the original 580-file Smali tree finds exactly one constructor of `LY/a(-0x5b)`: `b0/y.o1()` at line 52558. It writes only the selected index `x0` with `DataOutputStream.writeByte`, then enqueues the packet. No row text or entity ID is serialized.

The D=14 input slot is index 7 of the `b0/y.o1()` packed-switch with base 7, mapping to `:pswitch_6`. When its selection guard passes, it sets `r1=true` and calls the shared `M()` routine. For D=14, `M()` is not itself the -91 sender: its state-14 branch observes `r1` and sets `m1=true`; the later `o1()` pass performs the actual -91 send only when all guards hold:
- `r1 == true`;
- local entity `L > 0`;
- `w != 14`;
- `m >= q0-10` and `n >= q0-10`;
- `k0 == 0`.

This preserves the distinction between local selection/exit bookkeeping and the later index-only network request. No server ACK or business meaning for the selected row is established.

### Original versus optimized artifact

Compared the exact current Actions artifact's `decoded-project-original.zip` and `decoded-project-optimized.zip`:
- `b0/y.smali` is byte-identical (SHA-256 `e116912758c791358c1f184a677a7cbf122a9339e4cfe8d2d636a99b9681f714`).
- The complete `:pswitch_27` inbound parser block in `a0/a.smali` is byte-identical in both trees (block SHA-256 `b97d76a6679f893e348ddaa1fbb59550ba07c42c068c25dba95bf0dc04b1d605`).
- The `:pswitch_data_5` dispatcher table block is byte-identical (block SHA-256 `812a88cc99e2af0f3c2cd9fe5bc05a17deeb0e0d6bf27ed7f4c1f5361df13559`).

The whole `a0/a.smali` differs elsewhere due to resource-path optimizations; this targeted comparison confirms the D14 parser and its dispatch mapping are unchanged. Static comparison only; no runtime behavior is inferred.
