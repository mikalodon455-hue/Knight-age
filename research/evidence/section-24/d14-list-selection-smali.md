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
