from pathlib import Path


path = Path("decoded/smali/G/i.smali")
source = path.read_text(encoding="utf-8")

method_start_token = ".method public b()LY/a;"
method_end_token = ".end method"

if source.count(method_start_token) != 1:
    raise SystemExit("Expected exactly one G/i.b() method")

method_start = source.index(method_start_token)
method_end = source.index(method_end_token, method_start) + len(method_end_token)
method = source[method_start:method_end]

if ":frame_truncated_resource_guard" in method or ":frame_complete_resource_guard" in method:
    raise SystemExit("Frame-length guard already present")

# G/i.b() allocates the packet buffer from the declared frame length in v2
# and counts bytes actually received from the socket in v7. EOF exits the
# read loop, but the original method forwarded the zero-padded buffer without
# checking that v7 == v2. Reject that incomplete frame before decryption.
anchor = "    :cond_4\n    iget-boolean v3, v0, Lg0/b;->m:Z"
if method.count(anchor) != 1:
    raise SystemExit("Expected unique packet-body completion anchor in G/i.b()")

replacement = """    :cond_4
    # Reject EOF-truncated frames before decryption and packet dispatch.
    if-ne v7, v2, :frame_truncated_resource_guard
    goto :frame_complete_resource_guard

    :frame_truncated_resource_guard
    new-instance v8, Ljava/io/EOFException;
    invoke-direct {v8}, Ljava/io/EOFException;-><init>()V
    throw v8

    :frame_complete_resource_guard
    iget-boolean v3, v0, Lg0/b;->m:Z"""

method = method.replace(anchor, replacement, 1)
source = source[:method_start] + method + source[method_end:]
path.write_text(source, encoding="utf-8")

print("Patched G/i.b(): reject truncated frames before decrypt/dispatch")
