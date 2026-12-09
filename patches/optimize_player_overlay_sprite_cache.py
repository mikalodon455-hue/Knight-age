#!/usr/bin/env python3
"""Reuse the cached player sprite wrapper in the per-frame mount/overlay renderer."""
from pathlib import Path

p = Path('decoded/smali/b0/e.smali')
s = p.read_text(encoding='utf-8')
start = s.index('.method public final l0(La0/b;)V')
end = s.index('.end method', start) + len('.end method')
method = s[start:end]
needle = '    new-instance v1, Ljava/lang/StringBuilder;'
positions = []
cursor = 0
while True:
    pos = method.find(needle, cursor)
    if pos < 0:
        break
    positions.append(pos)
    cursor = pos + len(needle)
if len(positions) == 0:
    if 'cachePlayerSprite(Z)Lg0/a;' in method:
        print('Mount/overlay sprite cache already applied.')
        raise SystemExit(0)
    raise SystemExit('Player overlay sprite builders were not found.')
if len(positions) != 2:
    raise SystemExit(f'Expected exactly two player overlay sprite builders, found {len(positions)}.')

replacement = '''    const/4 v2, 0x1

    invoke-virtual {v0, v2}, Lb0/e;->cachePlayerSprite(Z)Lg0/a;

    move-result-object v2'''
for pos in reversed(positions):
    qpos = method.find('    invoke-static {v1}, LM/a;->q(Ljava/lang/String;)Lg0/a;', pos)
    if qpos < 0:
        raise SystemExit('Matching sprite resource lookup was not found.')
    marker = '    move-result-object v2'
    result_end = method.find(marker, qpos)
    if result_end < 0:
        raise SystemExit('Sprite wrapper result was not found.')
    result_end += len(marker)
    method = method[:pos] + replacement + method[result_end:]

s = s[:start] + method + s[end:]
p.write_text(s, encoding='utf-8')
print('OK: both per-frame _1 sprite lookups in l0() now reuse the player sprite cache.')
