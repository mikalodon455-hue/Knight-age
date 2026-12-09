#!/usr/bin/env python3
"""Build a lazy 256-slot sprite-ID index for the hot effect draw loop."""
from pathlib import Path

p = Path("decoded/smali/m/f.smali")
s = p.read_text(encoding="utf-8")

field_old = ".field public i:I\n"
field_new = ".field public i:I\n\n.field public j:[Lm/k;\n"
if field_old in s:
    s = s.replace(field_old, field_new, 1)
elif ".field public j:[Lm/k;" not in s:
    raise SystemExit("Expected Lm/f; field layout not found.")

method_old = ".method public final a(IIIIILa0/b;)V\n    .locals 19\n"
method_new = ".method public final a(IIIIILa0/b;)V\n    .locals 25\n"
if method_old in s:
    s = s.replace(method_old, method_new, 1)
elif method_new not in s:
    raise SystemExit("Expected effect draw method not found.")

block = """    move-object/from16 v18, v0

    # Lazily build a direct sprite-id table once per effect definition.
    iget-object v0, v1, Lm/f;->j:[Lm/k;
    if-nez v0, :sprite_cache_ready
    iget-object v20, v1, Lm/f;->b:[Lm/k;
    if-eqz v20, :sprite_cache_ready
    const/16 v21, 0x100
    new-array v0, v21, [Lm/k;
    array-length v22, v20
    const/4 v23, 0x0
    :sprite_cache_build_loop
    if-ge v23, v22, :sprite_cache_build_done
    aget-object v24, v20, v23
    iget v19, v24, Lm/k;->a:I
    and-int/lit16 v19, v19, 0xff
    aget-object v21, v0, v19
    if-nez v21, :sprite_cache_next
    aput-object v24, v0, v19
    :sprite_cache_next
    add-int/lit8 v23, v23, 0x1
    goto :sprite_cache_build_loop
    :sprite_cache_build_done
    iput-object v0, v1, Lm/f;->j:[Lm/k;
    :sprite_cache_ready
"""
if "move-object/from16 v18, v0\n\n    # Lazily build a direct sprite-id table" not in s:
    needle = """    array-length v4, v0

    .line 12
    if-eqz v4, :cond_9

"""
    if needle not in s:
        raise SystemExit("Could not locate safe cache initialization point.")
    s = s.replace(needle, needle + block + "\n", 1)

s = s.replace("    aget-object v4, v0, p1\n", "    aget-object v4, v18, p1\n", 1)

old_lookup = """    move v7, v5

    .line 32
    :goto_1
    iget-object v8, v1, Lm/f;->b:[Lm/k;

    .line 33
    .line 34
    array-length v9, v8

    .line 35
    if-ge v7, v9, :cond_1

    .line 36
    .line 37
    aget-object v8, v8, v7

    .line 38
    .line 39
    iget v9, v8, Lm/k;->a:I

    .line 40
    .line 41
    if-ne v9, v0, :cond_0

    .line 42
    .line 43
    goto :goto_2

    .line 44
    :cond_0
    add-int/lit8 v7, v7, 0x1

    .line 45
    .line 46
    goto :goto_1

    .line 47
    :cond_1
    const/4 v8, 0x0

    .line 48
    :goto_2
"""
new_lookup = """    iget-object v8, v1, Lm/f;->j:[Lm/k;
    and-int/lit16 v0, v0, 0xff
    aget-object v8, v8, v0

    .line 48
    :goto_2
"""
if old_lookup in s:
    s = s.replace(old_lookup, new_lookup, 1)
elif "and-int/lit16 v0, v0, 0xff\n    aget-object v8, v8, v0" not in s:
    raise SystemExit("Expected sprite linear-search loop not found.")

p.write_text(s, encoding="utf-8")
print("OK: effect sprite resolution now uses a lazily built direct ID table.")
