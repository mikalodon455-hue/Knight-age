#!/usr/bin/env python3
"""Invalidate the direct sprite index whenever an effect replaces its sprite array."""
from pathlib import Path
p = Path('decoded/smali/m/f.smali')
s = p.read_text(encoding='utf-8')
patches = [
    ('    iput-object v4, v0, Lm/f;->b:[Lm/k;\n', '    iput-object v4, v0, Lm/f;->b:[Lm/k;\n    const/4 v5, 0x0\n    iput-object v5, v0, Lm/f;->j:[Lm/k;\n'),
    ('    iput-object v1, p0, Lm/f;->b:[Lm/k;\n', '    iput-object v1, p0, Lm/f;->b:[Lm/k;\n    const/4 v2, 0x0\n    iput-object v2, p0, Lm/f;->j:[Lm/k;\n'),
]
for old, new in patches:
    count=s.count(old)
    if count:
        s=s.replace(old,new)
    elif new not in s:
        raise SystemExit('Expected sprite-array assignment not found; refusing incomplete invalidation patch.')
# There are two p0 assignments in separate loaders. Both must be invalidated.
if s.count('iput-object v2, p0, Lm/f;->j:[Lm/k;') != 2:
    raise SystemExit('Expected both p0 sprite-array loaders to invalidate the cache.')
p.write_text(s, encoding='utf-8')
print('OK: direct sprite cache invalidated at all three sprite-array replacement sites.')
