# Evidence — outer -30/0x3F response association and list lifecycle

**Source:** GitHub Actions artifact 16722836875, workflow run 49224363174; original decoded Smali.

## Source-file SHA-256

| File | SHA-256 |
|---|---|
| a0/a.smali | 6b1d39420b65a585bd983c5ec3746e274ab0ac11c31f4b5120a0a84c554c18b2 |
| b0/y.smali | e116912758c791358c1f184a677a7cbf122a9339e4cfe8d2d636a99b9681f714 |
| b0/H.smali | 74f314753fb0e0b5997a5ec6ccb253da38520c93759a053a4fabee2e19bc3d6e |
| b0/e.smali | 069485f2600afcb0cd0ad2c61dfc6e218440f1e65be7aa1f93ec56c938d12e0b |

## 1. Parser uses current I0, not l0

**a0/a.smali:8790-8853**, outer -30 submode 0x3F:
- reads signed byte count; non-positive count returns before list reset;
- for positive count, clears c0.i0, calls b0/H.c(), obtains c0.b0;
- reads label UTF, description UTF and action short;
- obtains b0/e.I0, writes the short to I0.B, constructs callback 0x2B6B with that I0 object, and appends it to b0.

The response record has no peer ID field. No D or l0 comparison appears in this branch.

## 2. H.c() and L0() do not clear the action list

**b0/H.smali:357-380** — H.c() sets notice/loading fields; it does not touch b0/i0.

**b0/y.smali:12891-13020** — L0() recalculates layout/scroll geometry; it does not clear b0/i0.

## 3. Selection depends on b0.size - i0.size

**b0/y.smali:52632-52729**, o1():
- computes local row count from b0.size - i0.size;
- maps a server row to i0[selectedIndex - localCount];
- writes the selected short to current peer B;
- dispatches the selected callback;
- clears b0, i0 and l0 in the common Z0 cleanup.

If another positive response appends more callbacks to b0 but replaces i0 with only the newest response's codes, the offset treats older server rows as local rows. If a response arrives after selection cleanup, the parser still mutates current I0 and b0 because it has no D/l0 guard.

## 4. Distinct target references

- Inbound -79 reads/discards its int32 and stores int64/UTF values through primary controller l0.
- Inbound -30/0x3F uses current global I0 for both callback object and B field.
- Neither branch compares a response correlation ID to the original request target.

These are static association/list-lifecycle findings, not proof of an observed network race or runtime corruption.
