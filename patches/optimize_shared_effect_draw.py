#!/usr/bin/env python3
from pathlib import Path
p = Path('decoded/smali/m/c.smali')
s = p.read_text(encoding='utf-8')
old = '''    move-result-object v3\n\n    .line 38\n    iget-object v3, v3, Lm/f;->a:Ld0/a;\n'''
new = '''    move-result-object v3\n\n    .line 38\n    move-object v4, v3\n\n    iget-object v3, v4, Lm/f;->a:Ld0/a;\n'''
if old in s:
    s = s.replace(old, new, 1)
    old2 = '''    invoke-static {v2}, Lm/e;->b(I)Lm/f;\n\n    .line 43\n    .line 44\n    .line 45\n    move-result-object v4\n\n'''
    if old2 not in s:
        raise SystemExit('duplicate lookup not found')
    s = s.replace(old2, '', 1)
elif 'move-object v4, v3' not in s:
    raise SystemExit('original lookup not found')
p.write_text(s, encoding='utf-8')
print('Shared effect draw lookup reduced to one lookup per effect.')
