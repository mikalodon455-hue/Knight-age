#!/usr/bin/env python3
"""Reuse the cached player sprite wrapper in the per-frame mount/overlay renderer."""
from pathlib import Path
p = Path('decoded/smali/b0/e.smali')
s = p.read_text(encoding='utf-8')
start = s.index('.method public final l0(La0/b;)V')
end = s.index('.end method', start) + len('.end method')
method = s[start:end]
old = """    new-instance v1, Ljava/lang/StringBuilder;

    invoke-direct {v1}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v1, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    iget-short v2, v0, Lb0/e;->e1:S

    sub-int/2addr v2, v5

    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {v1, v11}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v1

    invoke-static {v1}, LM/a;->q(Ljava/lang/String;)Lg0/a;

    move-result-object v2
"""
new = """    const/4 v2, 0x1

    invoke-virtual {v0, v2}, Lb0/e;->cachePlayerSprite(Z)Lg0/a;

    move-result-object v2
"""
count = method.count(old)
if count == 0:
    if 'cachePlayerSprite(Z)Lg0/a;' in method:
        print('Mount/overlay sprite cache already applied.')
        raise SystemExit(0)
    raise SystemExit('Expected _1 sprite lookups in player overlay renderer were not found.')
if count != 2:
    raise SystemExit(f'Expected exactly two _1 lookups in l0(), found {count}.')
method = method.replace(old, new, 2)
s = s[:start] + method + s[end:]
p.write_text(s, encoding='utf-8')
print('OK: both per-frame _1 sprite lookups in l0() now reuse the player sprite cache.')
