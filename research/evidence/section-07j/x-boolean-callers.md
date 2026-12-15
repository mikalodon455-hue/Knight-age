# Evidence — x(Z) boolean callers and O/P trigger checks

**Source:** GitHub Actions artifact 16722836875, workflow run 49224363174; decoded-project-original.zip; all 580 decoded Smali files searched.

## Source-file SHA-256

| File | SHA-256 |
|---|---|
| b0/l.smali | aa6840500ca34b1874ea14fcc4c2c4ab277917871030b32f0326a0fe5a48d01d |
| b0/e.smali | 069485f2600afcb0cd0ad2c61dfc6e218440f1e65be7aa1f93ec56c938d12e0b |
| f0/a.smali | 12e8652757e8fa2809443915401fe1b3e9f9e5c433a03c34f68f31508b927828 |
| h0/k.smali | f695941012aba0cadf856428db78f0058de92ea3bc71efda41ae1990727601be |
| Z/X.smali | 5071a0226b1fa4246a07db39c2f96db4b45ad416bc99266585f88ef0a48ea628 |
| b0/J.smali | 752061706173de3aec7db2f6b6a700cb6a321f2bf3689234d5bd23bfeb649074 |

## 1. False call-site

**b0/l.smali:33016-33030** — h() initializes v6 to zero.

~~~smali
.method public final h()V
    .locals 22
    ...
    const/4 v6, 0x0
    ...
~~~

**b0/l.smali:35022-35043** — under the w==1 branch, if the indexed boolean is true, the code clears it with v6 and passes that same register to x(Z).

~~~smali
iget v2, v2, Lb0/e;->w:I
const/16 v3, 0x8
const/16 v7, -0xa
const/4 v8, 0x1
if-ne v2, v8, :cond_67
aget-boolean v2, v1, v4
if-eqz v2, :cond_5c
aput-boolean v6, v1, v4
invoke-virtual {v0, v6}, Lb0/l;->x(Z)V
~~~

A full scan of h() finds no write to v6 between its initialization and this call-site. Therefore this call passes false.

## 2. Reachability from the global update loop

**f0/a.smali:12543-12567**

~~~smali
sget-object v0, Lf0/a;->c0:Lb0/y;
iget-boolean v0, v0, Lb0/y;->a:Z
if-nez v0, :cond_22
sget-object v0, Lm/b;->I:Lm/b;
if-nez v0, :cond_22
sget-object v0, Lf0/a;->a0:Lh0/k;
invoke-virtual {v0}, Lh0/k;->h()V
~~~

b0/l extends h0/k; h0/k constructor stores the active controller instance in f0/a.a0. The virtual call therefore dispatches to b0/l.h() when b0/l is the active controller.

## 3. x(false) predispatch

**b0/l.smali:48115-48268** — p1=false checks O() then P(); when a matching trigger and E0 guards permit, it invokes the trigger callback and jumps to the method exit. Otherwise execution falls through to the common action path.

~~~smali
if-nez p1, :cond_1
invoke-static {}, Lb0/e;->a0()Lb0/e;
move-result-object v2
invoke-virtual {v2}, Lb0/e;->O()LZ/X;
move-result-object v2
...
iget-object v1, v6, LZ/G;->j:LZ/c;
invoke-virtual {v1}, LZ/c;->d()V
goto/16 :goto_28
...
:cond_2
if-nez p1, :cond_4
invoke-static {}, Lb0/e;->a0()Lb0/e;
move-result-object v2
invoke-virtual {v2}, Lb0/e;->P()LZ/X;
move-result-object v6
...
iget-object v1, v6, LZ/G;->j:LZ/c;
invoke-virtual {v1}, LZ/c;->d()V
goto/16 :goto_28
~~~

## 4. O()/P() geometry and flags

**b0/e.smali:10604-10794** — O() scans b0/J.y; requires player coordinates inside the Z/X rectangle, Z/X.e=true and Z/X.f=true, with the associated Z/G state accepted.

**b0/e.smali:15801-15990** — P() scans the same vector and rectangle; requires Z/X.e=true and Z/X.f=false.

The Z/X fields a,c are horizontal bounds; b,d are vertical bounds. These are rectangular trigger checks. The action/business label for each Z/X record is not inferred.

## 5. All direct x(Z) call-sites

| Source line | Method | Argument |
|---|---|---|
| b0/l.smali:33527 | h() | true |
| b0/l.smali:35041 | h() | false |
| b0/l.smali:35370 | h() | true |
| b0/l.smali:35586 | h() | true |
| b0/l.smali:35824 | h() | true |
| b0/l.smali:36206 | h() | true |
| b0/l.smali:47899 | w() | true |
| b0/l.smali:53907 | y() | true |
| b0/l.smali:18887 | A() | true |
| Z/c.smali:2888 | d() | true |

Total: 10 direct callers, 9 true and 1 false.
