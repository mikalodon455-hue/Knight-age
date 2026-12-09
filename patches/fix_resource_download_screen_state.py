#!/usr/bin/env python3
"""Keep resource-download UI visible whenever the local resource version is absent."""
from pathlib import Path

p = Path("decoded/smali/b0/E.smali")
s = p.read_text(encoding="utf-8")

def patch_method(src, signature, next_signature, scratch):
    start = src.index(signature)
    end = src.index(next_signature, start) if next_signature else len(src)
    method = src[start:end]

    # Re-evaluate the resource marker on every entry, rather than inheriting
    # a stale J flag from a previous server/update transition.
    reset = f"    const/4 {scratch}, 0x0\n    sput-boolean {scratch}, Lb0/E;->J:Z\n\n"
    if "sput-boolean" not in method[:500]:
        marker = "    .locals "
        pos = method.index("\n", method.index(marker)) + 1
        method = method[:pos] + reset + method[pos:]
    elif f"sput-boolean {scratch}, Lb0/E;->J:Z" not in method:
        marker = "    .locals "
        pos = method.index("\n", method.index(marker)) + 1
        method = method[:pos] + reset + method[pos:]

    old = f"    sput-boolean v4, Lb0/E;->C:Z"
    new = f"    sget-boolean {scratch}, Lb0/E;->J:Z\n    sput-boolean {scratch}, Lb0/E;->C:Z"
    if old in method:
        method = method.replace(old, new, 1)
    elif new not in method:
        raise SystemExit(f"Could not find expected C flag assignment in {signature}")

    return src[:start] + method + src[end:]

# f() initializes the server-selection/update flow.
s = patch_method(s, ".method public final f()V", ".method public final g()V", "v6")
# s() enters the corresponding resource/server update path.
s = patch_method(s, ".method public final s()V", None, "v5")

p.write_text(s, encoding="utf-8")
print("OK: J is reset and derived from ResVersion on both resource-entry paths.")
print("OK: C now mirrors J, so missing resources cannot suppress the download screen.")
