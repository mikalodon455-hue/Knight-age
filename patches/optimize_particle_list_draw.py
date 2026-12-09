#!/usr/bin/env python3
"""Snapshot particle-list length once per draw instead of synchronizing Vector.size repeatedly."""
from pathlib import Path
p = Path('decoded/smali/m/n.smali')
s = p.read_text(encoding='utf-8')
start = s.index('.method public final a(La0/b;)V')
end = s.index('.end method', start) + len('.end method')
method = s[start:end]
if 'move-result v19' in method and 'move/from16 v5, v19' in method:
    print('Particle draw size snapshot already applied.')
    raise SystemExit(0)
method = method.replace('.method public final a(La0/b;)V\n    .locals 19', '.method public final a(La0/b;)V\n    .locals 20', 1)
old_start = """    invoke-virtual {v3}, Ljava/util/AbstractCollection;->size()I

    .line 22
    .line 23
    .line 24
    move-result v4

    .line 25
    div-int/lit8 v4, v4, 0x2
"""
new_start = """    invoke-virtual {v3}, Ljava/util/AbstractCollection;->size()I

    .line 22
    .line 23
    .line 24
    move-result v19

    move/from16 v4, v19

    .line 25
    div-int/lit8 v4, v4, 0x2
"""
if old_start not in method: raise SystemExit('Initial particle list size read not found')
method = method.replace(old_start, new_start, 1)
replacements = [
("""    invoke-virtual {v3}, Ljava/util/AbstractCollection;->size()I

    .line 28
    .line 29
    .line 30
    move-result v5
""", """    move/from16 v5, v19
"""),
("""    invoke-virtual {v3}, Ljava/util/AbstractCollection;->size()I

    .line 87
    .line 88
    .line 89
    move-result v5
""", """    move/from16 v5, v19
"""),
("""    invoke-virtual {v3}, Ljava/util/AbstractCollection;->size()I

    .line 138
    .line 139
    .line 140
    move-result v1
""", """    move/from16 v1, v19
"""),
]
for old,new in replacements:
    if old not in method: raise SystemExit('A repeated particle list size read was not found')
    method = method.replace(old,new,1)
s = s[:start] + method + s[end:]
p.write_text(s, encoding='utf-8')
print('OK: particle draw pass uses one stable list-size snapshot for all three loops.')
