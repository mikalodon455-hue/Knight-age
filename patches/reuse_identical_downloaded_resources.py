from pathlib import Path

target = Path("decoded/smali/a0/a.smali")
text = target.read_text(encoding="utf-8")

method_start = ".method public final n(LY/a;)V"
method_end = "\n.end method"
start = text.find(method_start)
if start < 0:
    raise SystemExit("Resource packet handler method n(LY/a;)V not found")
end = text.find(method_end, start)
if end < 0:
    raise SystemExit("Could not isolate resource packet handler")
method = text[start:end]

if ".locals 42" not in method:
    raise SystemExit("Unexpected local register layout; refusing to patch")
method = method.replace(".locals 42", ".locals 44", 1)

old_save = """    .line 1637
    invoke-static {v5, v7}, LM/a;->Y(Ljava/lang/String;[B)V
"""
new_save = """    .line 1637
    # Compare against the fully saved local resource. This is byte-for-byte
    # validation, not a filename/length-only shortcut.
    const/4 v42, 0x0

    invoke-static {v5}, LM/a;->C(Ljava/lang/String;)[B
    move-result-object v43

    if-eqz v43, :resource_cache_checked

    invoke-static {v43, v7}, Ljava/util/Arrays;->equals([B[B)Z
    move-result v42

    :resource_cache_checked
    if-nez v42, :resource_cache_skip_write

    invoke-static {v5, v7}, LM/a;->Y(Ljava/lang/String;[B)V

    :resource_cache_skip_write
"""
if method.count(old_save) != 1:
    raise SystemExit(f"Expected one resource save site, found {method.count(old_save)}")
method = method.replace(old_save, new_save, 1)

old_sleep = """    .line 1640
    sget v5, LM/a;->m:I
"""
new_sleep = """    .line 1640
    # An identical, already-complete resource needs no artificial pacing delay.
    if-eqz v42, :resource_cache_normal_pacing

    goto :cond_142

    :resource_cache_normal_pacing
    sget v5, LM/a;->m:I
"""
if method.count(old_sleep) != 1:
    raise SystemExit(f"Expected one resource pacing site, found {method.count(old_sleep)}")
method = method.replace(old_sleep, new_sleep, 1)

text = text[:start] + method + text[end:]
target.write_text(text, encoding="utf-8")
print("Added byte-for-byte local resource reuse: identical files are not rewritten and skip the per-file delay; all network bytes are still consumed.")
