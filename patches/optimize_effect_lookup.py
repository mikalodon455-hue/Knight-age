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
