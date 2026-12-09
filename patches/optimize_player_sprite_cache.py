#!/usr/bin/env python3
from pathlib import Path

p = Path('decoded/smali/b0/e.smali')
s = p.read_text(encoding='utf-8')
field_anchor = '.field public l4:Lg0/a;\n'
fields = '.field public zz0:S\n.field public zz1:Lg0/a;\n.field public zz2:Lg0/a;\n.field public zz3:Ljava/lang/String;\n'
if '->zz0:S' not in s:
    if field_anchor not in s: raise SystemExit('Player field insertion point not found')
    s = s.replace(field_anchor, field_anchor + '\n' + fields, 1)
helper = '''.method public final cachePlayerSprite(Z)Lg0/a;
    .locals 5
    iget-short v0, p0, Lb0/e;->e1:S
    iget-short v1, p0, Lb0/e;->zz0:S
    if-ne v0, v1, :cond_new_id
    goto :cond_check_prefix
    :cond_new_id
    iput-short v0, p0, Lb0/e;->zz0:S
    const/4 v1, 0x0
    iput-object v1, p0, Lb0/e;->zz1:Lg0/a;
    iput-object v1, p0, Lb0/e;->zz2:Lg0/a;
    :cond_check_prefix
    iget-object v0, p0, Lb0/e;->c2:Ljava/lang/String;
    iget-object v1, p0, Lb0/e;->zz3:Ljava/lang/String;
    if-ne v0, v1, :cond_new_prefix
    goto :cond_select_cache
    :cond_new_prefix
    iput-object v0, p0, Lb0/e;->zz3:Ljava/lang/String;
    const/4 v1, 0x0
    iput-object v1, p0, Lb0/e;->zz1:Lg0/a;
    iput-object v1, p0, Lb0/e;->zz2:Lg0/a;
    :cond_select_cache
    if-eqz p1, :cond_suffix_zero
    iget-object v0, p0, Lb0/e;->zz2:Lg0/a;
    if-nez v0, :cond_return
    const-string v1, "_1"
    goto :cond_create
    :cond_suffix_zero
    iget-object v0, p0, Lb0/e;->zz1:Lg0/a;
    if-nez v0, :cond_return
    const-string v1, "_0"
    :cond_create
    new-instance v2, Ljava/lang/StringBuilder;
    invoke-direct {v2}, Ljava/lang/StringBuilder;-><init>()V
    iget-object v3, p0, Lb0/e;->c2:Ljava/lang/String;
    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    iget-short v3, p0, Lb0/e;->e1:S
    sget-short v4, Lb0/e;->M4:S
    sub-int/2addr v3, v4
    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;
    invoke-virtual {v2, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v2
    invoke-static {v2}, LM/a;->q(Ljava/lang/String;)Lg0/a;
    move-result-object v0
    if-eqz v0, :cond_return
    if-eqz p1, :cond_store_zero
    iput-object v0, p0, Lb0/e;->zz2:Lg0/a;
    goto :cond_return
    :cond_store_zero
    iput-object v0, p0, Lb0/e;->zz1:Lg0/a;
    :cond_return
    return-object v0
.end method

'''
anchor = '.method public c0(La0/b;)V\n'
if 'cachePlayerSprite(Z)Lg0/a;' not in s:
    if anchor not in s: raise SystemExit('Player render method insertion point not found')
    s = s.replace(anchor, helper + anchor, 1)
old0 = '''    new-instance v8, Ljava/lang/StringBuilder;
    invoke-direct {v8}, Ljava/lang/StringBuilder;-><init>()V
    invoke-virtual {v8, v10}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    iget-short v9, v7, Lb0/e;->e1:S
    sub-int/2addr v9, v11
    invoke-virtual {v8, v9}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;
    invoke-virtual {v8, v15}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    invoke-virtual {v8}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v8
    .line 42
    invoke-static {v8}, LM/a;->q(Ljava/lang/String;)Lg0/a;
    move-result-object v8
'''
new0 = '''    const/4 v8, 0x0
    invoke-virtual {v7, v8}, Lb0/e;->cachePlayerSprite(Z)Lg0/a;
    move-result-object v8
'''
if old0 in s: s = s.replace(old0, new0, 1)
elif 'cachePlayerSprite(Z)Lg0/a;' not in s: raise SystemExit('_0 lookup not found')
old1 = '''    new-instance v2, Ljava/lang/StringBuilder;
    invoke-direct {v2}, Ljava/lang/StringBuilder;-><init>()V
    invoke-virtual {v2, v10}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    iget-short v8, v7, Lb0/e;->e1:S
    sub-int/2addr v8, v11
    invoke-virtual {v2, v8}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;
    invoke-virtual {v2, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v2
    .line 56
    invoke-static {v2}, LM/a;->q(Ljava/lang/String;)Lg0/a;
    move-result-object v2
'''
new1 = '''    const/4 v2, 0x1
    invoke-virtual {v7, v2}, Lb0/e;->cachePlayerSprite(Z)Lg0/a;
    move-result-object v2
'''
if old1 in s: s = s.replace(old1, new1, 1)
elif 'cachePlayerSprite(Z)Lg0/a;' not in s: raise SystemExit('_1 lookup not found')
p.write_text(s, encoding='utf-8')
print('OK: cache _0/_1 player animation sprite wrappers; invalidate when sprite ID or prefix changes.')
