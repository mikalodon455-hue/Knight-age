# Section 24 evidence — D=10 action menu, trade direction, and l0 cleanup

**Source:** GitHub Actions artifact 16722836875, workflow run 49224363174; nested decoded-project-original.zip; extracted from decoded-original/smali/.

**Original APK SHA-256:** 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448.

## Source-file SHA-256 manifest

| Smali file | SHA-256 |
|---|---|
| a0/a.smali | 6b1d39420b65a585bd983c5ec3746e274ab0ac11c31f4b5120a0a84c554c18b2 |
| a0/b.smali | 10e58bb269a7464dcbe18c8e111091a98fde87cab9b1f6ebf1558d164c9d16e4 |
| b0/e.smali | 069485f2600afcb0cd0ad2c61dfc6e218440f1e65be7aa1f93ec56c938d12e0b |
| b0/l.smali | aa6840500ca34b1874ea14fcc4c2c4ab277917871030b32f0326a0fe5a48d01d |
| b0/y.smali | e116912758c791358c1f184a677a7cbf122a9339e4cfe8d2d636a99b9681f714 |
| Z/c.smali | ae0ce04668d3d800d0815fb97c91ff74073fcdd15692545372be6ca85ccb4609 |
| Z/Y.smali | 449357c979e6031720e87d5dd6a46bdc652806d75dccd124fa0dde2004267858 |
| b0/H.smali | 74f314753fb0e0b5997a5ec6ccb253da38520c93759a053a4fabee2e19bc3d6e |

## 1. Trade callback register flow

**Z/c.smali:1335-1363**, inside d(): for event IDs other than 1, v4 is set to zero; v8 is set to -1.

~~~smali
sget-object v4, Lb0/C;->a:[S
if-eq v0, v1, :cond_16
const/4 v4, 0x0
const/4 v5, 0x2
...
const/4 v8, -0x1
const/4 v9, 0x0
~~~

**Z/c.smali:2100-2121**, callback 0x2B69:

~~~smali
:pswitch_b
check-cast v2, Lb0/e;
if-eqz v2, :cond_17
invoke-static {}, La0/b;->D()La0/b;
move-result-object v0
iget v1, v2, Lb0/e;->y:I
invoke-virtual {v0, v4, v1, v8, v8}, La0/b;->R(BIBI)V
~~~

**a0/b.smali:3605-3641**, R(BIBI) writes subcommand byte; writes p2 as int32 for subcommands 0 and 1; writes p3 byte + p4 int32 only for subcommand 2:

~~~smali
invoke-virtual {v0, p1}, Ljava/io/DataOutputStream;->writeByte(I)V
if-eqz p1, :cond_0
const/4 v2, 0x1
if-ne p1, v2, :cond_1
:cond_0
invoke-virtual {v0, p2}, Ljava/io/DataOutputStream;->writeInt(I)V
:cond_1
const/4 p2, 0x2
if-ne p1, p2, :cond_2
invoke-virtual {v0, p3}, Ljava/io/DataOutputStream;->writeByte(I)V
invoke-virtual {v0, p4}, Ljava/io/DataOutputStream;->writeInt(I)V
~~~

Thus callback 0x2B69 sends outer -86 with body byte 0 + int32 peer ID. The Yes callback 0x2B6A sends byte 1 + int32 peer ID.

## 2. D=10 entry and server-provided menu rows

**b0/e.smali:13013-13027** creates nearby Menu callback 0x2B67 under the observed coordinate-distance bounds.

~~~smali
new-instance v8, LZ/c;
sget-object v10, LZ/Y;->b1:Ljava/lang/String;
const/16 v15, 0x2b67
invoke-direct {v8, v15, v10}, LZ/c;-><init>(ILjava/lang/String;)V
iput-object v8, v0, Lb0/e;->c0:LZ/c;
const/4 v10, 0x0
iput-boolean v10, v8, LZ/c;->f:Z
~~~

**Z/c.smali:2156-2296** — callback 0x2B67 assigns D=10, stores l0, calls n1(), sends N(peerId) and b0(peerId).

**b0/l.smali:51777-51930** — x(Z) calls t0(), assigns D=10, stores l0, calls n1(), then sends N(peerId) and b0(peerId).

**a0/b.smali:4862-4917** — b0(I) sends outer -30 with subtype 0x3F and int32 peer ID.

**a0/a.smali:8750-8853** — inbound -30 subtype 0x3F reads count; for each row reads UTF label, UTF description, signed short action ID; appends the short to i0 and a Z/c callback 0x2B6B to b0. b0/H.c() only sets notice/loading fields; it does not clear b0.

**b0/y.smali:18005-18028** — D=10 header uses Z/Y.l5 (“Apa yang ingin kamu lakukan”, “What do you want to do?”).

**b0/y.smali:52632-52729** — o1() maps the selected row to local callback or dynamic short action; after callback dispatch it clears b0/i0 and assigns null to l0.

## 3. Server-defined action selection

**Z/c.smali:1854-1965** — callback 0x2B6B sends outer -30 subtype 0x40, int32 peer ID and short action ID.

~~~smali
const/16 v5, 0x40
invoke-virtual {v4, v5}, Ljava/io/DataOutputStream;->writeByte(I)V
invoke-virtual {v4, v1}, Ljava/io/DataOutputStream;->writeInt(I)V
invoke-virtual {v4, v2}, Ljava/io/DataOutputStream;->writeShort(I)V
~~~

No inbound 0x40 branch is present in a0/a.k(); its response or follow-up opcode remains unknown.

## 4. 0x2EE4 re-entry path

**b0/l.smali:47234-47251** creates callback 0x2EE4 for a Z/K object. **Z/c.smali:1721-1726** dispatches it to b0/l.A(K,true). **b0/l.smali:18753-18887** shows the normal path sends outer 0x22 with the selected Z/N.a short, stores the Z/K object, and calls x(true), which can re-enter D=10 if guards pass.

## 5. D=10 versus D=13 l0 lifecycle

- b0/y.M() does not clear l0 when closing D=13.
- b0/y.o1() initializes v13 to null; the common Z0 selection block invokes the selected callback, clears b0/i0, then assigns v13 to l0. Thus D=10 selection clears l0.
- Inbound -79 has no ID/D guard and returns early if primary l0 is null; if l0 has been replaced, it uses the current target reference.

## 6. Global counts across all 580 decoded Smali files

- exactly 3 references to La0/b;->N(I)V: a0/a.smali:28630, b0/l.smali:51901, Z/c.smali:2296;
- exactly 1 reference to Lb0/y;->c1(Lb0/e;)V: a0/a.smali:28618;
- exactly 2 references to La0/b;->b0(I)V: b0/l.smali:51930, Z/c.smali:2325.
