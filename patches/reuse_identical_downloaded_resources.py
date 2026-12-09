from pathlib import Path

# Add a streaming byte-for-byte comparison helper. It avoids loading an
# existing resource into a second full-size byte array.
helper_file = Path("decoded/smali/M/a.smali")
helper_text = helper_file.read_text(encoding="utf-8")
helper = r"""
.method public static final D(Ljava/lang/String;[B)Z
    .locals 9

    :try_start_0
    sget-object v0, Lcom/blue/dragonball/MainActivity;->f:Lcom/blue/dragonball/MainActivity;

    new-instance v1, Ljava/lang/StringBuilder;
    invoke-direct {v1}, Ljava/lang/StringBuilder;-><init>()V
    invoke-virtual {v1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    const-string v2, "2.5.0"
    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v1

    invoke-virtual {v0, v1}, Landroid/content/Context;->openFileInput(Ljava/lang/String;)Ljava/io/FileInputStream;
    move-result-object v0

    const/16 v1, 0x400
    new-array v1, v1, [B
    const/4 v2, 0x0
    array-length v3, p1

    :compare_read
    invoke-virtual {v0, v1}, Ljava/io/FileInputStream;->read([B)I
    move-result v4
    const/4 v5, -0x1
    if-eq v4, v5, :compare_eof

    const/4 v5, 0x0
    :compare_byte
    if-ge v5, v4, :compare_chunk_done
    add-int v7, v2, v5
    if-ge v7, v3, :compare_mismatch
    aget-byte v6, v1, v5
    aget-byte v8, p1, v7
    if-ne v6, v8, :compare_mismatch
    add-int/lit8 v5, v5, 0x1
    goto :compare_byte

    :compare_chunk_done
    add-int/2addr v2, v4
    goto :compare_read

    :compare_eof
    if-ne v2, v3, :compare_mismatch
    invoke-virtual {v0}, Ljava/io/FileInputStream;->close()V
    const/4 v0, 0x1
    return v0

    :compare_mismatch
    invoke-virtual {v0}, Ljava/io/FileInputStream;->close()V
    const/4 v0, 0x0
    return v0

    :try_end_0
    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_0} :compare_failed

    :compare_failed
    const/4 v0, 0x0
    return v0
.end method

"""
if "D(Ljava/lang/String;[B)Z" not in helper_text:
    marker = ".method public static final Y(Ljava/lang/String;[B)V"
    if marker not in helper_text:
        raise SystemExit("Could not find resource writer LM/a.Y")
    helper_text = helper_text.replace(marker, helper + marker, 1)
    helper_file.write_text(helper_text, encoding="utf-8")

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
method = method.replace(".locals 42", ".locals 43", 1)

old_save = """    .line 1637
    invoke-static {v5, v7}, LM/a;->Y(Ljava/lang/String;[B)V
"""
new_save = """    .line 1637
    # Compare existing private resource with the complete incoming payload.
    # Missing, truncated, or different files return false and are replaced.
    invoke-static {v5, v7}, LM/a;->D(Ljava/lang/String;[B)Z
    move-result v42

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
    # Identical local resources skip the artificial per-file delay.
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
print("Added streaming byte-for-byte resource reuse. Complete identical files are retained; missing, truncated, or different files are written. Server payload is still fully consumed.")
