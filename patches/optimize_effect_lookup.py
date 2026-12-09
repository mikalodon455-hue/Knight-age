#!/usr/bin/env python3
"""Apply a conservative render-path optimization to Chú Bé Rồng 2.5.0."""
from pathlib import Path

p = Path("decoded/smali/m/e.smali")
s = p.read_text(encoding="utf-8")
old = """    invoke-static {v0}, Lm/e;->b(I)Lm/f;

    .line 9
    .line 10
    .line 11
    move-result-object v1

    .line 12
    if-nez v1, :cond_1

    .line 13
    .line 14
    return-void

    .line 15
    :cond_1
    invoke-static {v0}, Lm/e;->b(I)Lm/f;

    .line 16
    .line 17
    .line 18
    move-result-object v1

    .line 19
    iget-object v1, v1, Lm/f;->a:Ld0/a;
"""
new = """    invoke-static {v0}, Lm/e;->b(I)Lm/f;

    .line 9
    .line 10
    .line 11
    move-result-object v2

    .line 12
    if-nez v2, :cond_1

    .line 13
    .line 14
    return-void

    .line 15
    :cond_1
    iget-object v1, v2, Lm/f;->a:Ld0/a;
"""
if old not in s:
    if "move-result-object v2\n\n    .line 12\n    if-nez v2, :cond_1" in s and "invoke-static {v0}, Lm/e;->b(I)Lm/f;" in s:
        print("Patch already applied; leaving file unchanged.")
        raise SystemExit(0)
    raise SystemExit("Expected original lookup sequence not found; refusing to patch.")
s = s.replace(old, new, 1)
old2 = """    :try_start_0
    invoke-static {v0}, Lm/e;->b(I)Lm/f;

    .line 24
    .line 25
    .line 26
    move-result-object v2

    .line 27
    iget v3, p0, Lm/e;->h:I
"""
new2 = """    :try_start_0
    iget v3, p0, Lm/e;->h:I
"""
if old2 not in s:
    raise SystemExit("Expected third lookup sequence not found; refusing partial patch.")
s = s.replace(old2, new2, 1)
p.write_text(s, encoding="utf-8")
print("OK: effect render lookup reduced from 3 list scans to 1.")


# Shared-effect draw pass: reuse the effect definition already resolved.
shared = Path("decoded/smali/m/c.smali")
t = shared.read_text(encoding="utf-8")
old_shared = """    move-result-object v3

    .line 38
    iget-object v3, v3, Lm/f;->a:Ld0/a;
"""
new_shared = """    move-result-object v3

    .line 38
    move-object v4, v3

    iget-object v3, v4, Lm/f;->a:Ld0/a;
"""
if old_shared in t:
    t = t.replace(old_shared, new_shared, 1)
    old_lookup = """    invoke-static {v2}, Lm/e;->b(I)Lm/f;

    .line 43
    .line 44
    .line 45
    move-result-object v4

"""
    if old_lookup not in t:
        raise SystemExit("Expected shared-effect duplicate lookup not found.")
    t = t.replace(old_lookup, "", 1)
elif "move-object v4, v3" not in t:
    raise SystemExit("Expected shared-effect render sequence not found.")
shared.write_text(t, encoding="utf-8")
print("OK: shared-effect draw lookup reduced from 2 scans to 1 per matching effect.")


# Shared-effect collection: retain the already fetched object rather than
# calling Vector.elementAt(index) a second time for matching entries.
old_item = """    move-result-object v2

    .line 14
    check-cast v2, Lm/e;

    .line 15
    .line 16
    iget v2, v2, Lm/e;->o:I
"""
new_item = """    move-result-object v2

    .line 14
    check-cast v2, Lm/e;

    move-object v4, v2

    .line 15
    .line 16
    iget v2, v2, Lm/e;->o:I
"""
old_second = """    invoke-virtual {v1, v0}, Ljava/util/Vector;->elementAt(I)Ljava/lang/Object;

    .line 22
    .line 23
    .line 24
    move-result-object v1

    .line 25
    check-cast v1, Lm/e;
"""
new_second = """    move-object v1, v4

    .line 25
    check-cast v1, Lm/e;
"""
if old_item in t and old_second in t:
    t = t.replace(old_item, new_item, 1)
    t = t.replace(old_second, new_second, 1)
elif "move-object v4, v2" not in t:
    raise SystemExit("Expected shared-effect list iteration not found.")
shared.write_text(t, encoding="utf-8")
print("OK: shared-effect iteration reuses its fetched list item.")
