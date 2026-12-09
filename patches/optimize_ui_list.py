#!/usr/bin/env python3
"""Cache immutable UI row text to avoid per-frame allocations in list windows."""
from pathlib import Path

p = Path("decoded/smali/b0/t.smali")
s = p.read_text(encoding="utf-8")

old = """    iget-object v0, v8, LZ/c;->c:[Ljava/lang/String;

    .line 97
    .line 98
    if-nez v0, :cond_2

    .line 99
    .line 100
    new-array v0, v1, [Ljava/lang/String;

    .line 101
    .line 102
    iget-object v2, p0, Lb0/t;->b:Lh0/g;

    .line 103
    .line 104
    invoke-virtual {v2, v7}, Ljava/util/Vector;->elementAt(I)Ljava/lang/Object;

    .line 105
    .line 106
    .line 107
    move-result-object v2

    .line 108
    check-cast v2, LZ/c;

    .line 109
    .line 110
    iget-object v2, v2, LZ/c;->b:Ljava/lang/String;

    .line 111
    .line 112
    aput-object v2, v0, v6

    .line 113
    .line 114
    :cond_2
"""
new = """    iget-object v0, v8, LZ/c;->c:[Ljava/lang/String;

    .line 97
    .line 98
    if-nez v0, :cond_2

    .line 99
    .line 100
    new-array v0, v1, [Ljava/lang/String;

    .line 101
    .line 102
    iget-object v2, v8, LZ/c;->b:Ljava/lang/String;

    .line 103
    .line 104
    aput-object v2, v0, v6

    iput-object v0, v8, LZ/c;->c:[Ljava/lang/String;

    .line 113
    .line 114
    :cond_2
"""
if old not in s:
    if "iput-object v0, v8, LZ/c;->c:[Ljava/lang/String;" in s:
        print("UI text cache already applied.")
        raise SystemExit(0)
    raise SystemExit("Expected UI list allocation block not found; refusing to patch.")

s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")
print("OK: UI list row strings are cached on the row object; no new String[] allocation each frame.")
print("OK: duplicate Vector.elementAt(index) call removed from the cache-miss path.")
