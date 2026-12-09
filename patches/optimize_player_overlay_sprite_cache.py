#!/usr/bin/env python3
"""Reuse the cached player sprite wrapper in the per-frame mount/overlay renderer."""
from pathlib import Path
import re

p = Path('decoded/smali/b0/e.smali')
s = p.read_text(encoding='utf-8')
start = s.index('.method public final l0(La0/b;)V')
end = s.index('.end method', start) + len('.end method')
method = s[start:end]
pattern = re.compile(
    r'    new-instance v1, Ljava/lang/StringBuilder;'
    r'.*?'
    r'    invoke-static \{v1\}, LM/a;->q\(Ljava/lang/String;\)Lg0/a;'
    r'\s*'
    r'    move-result-object v2',
    re.S,
)
matches = list(pattern.finditer(method))
if len(matches) == 0:
    if 'cachePlayerSprite(Z)Lg0/a;' in method:
        print('Mount/overlay sprite cache already applied.')
        raise SystemExit(0)
    raise SystemExit('Expected _1 sprite lookups in player overlay renderer were not found.')
if len(matches) != 2:
    raise SystemExit(f'Expected exactly two _1 lookups in l0(), found {len(matches)}.')
replacement = '''    const/4 v2, 0x1

    invoke-virtual {v0, v2}, Lb0/e;->cachePlayerSprite(Z)Lg0/a;

    move-result-object v2'''
method = pattern.sub(replacement, method)
s = s[:start] + method + s[end:]
p.write_text(s, encoding='utf-8')
print('OK: both per-frame _1 sprite lookups in l0() now reuse the player sprite cache.')
