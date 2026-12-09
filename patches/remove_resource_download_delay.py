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
sleep_call = "    invoke-static {v5, v6}, Ljava/lang/Thread;->sleep(J)V"
count = method.count(sleep_call)
if count != 1:
    raise SystemExit(f"Expected exactly one artificial resource sleep, found {count}; refusing to patch")

# The resource bytes have already been read fully and saved before this point.
# Remove only the local sleep call. Keep packet parsing, file writes, progress
# updates, clienttype branches, labels, and protocol messages unchanged.
method = method.replace(sleep_call + "\n", "", 1)
text = text[:start] + method + text[end:]
target.write_text(text, encoding="utf-8")

if "Ljava/lang/Thread;->sleep(J)V" in method:
    raise SystemExit("A Thread.sleep call remains in the resource packet handler")

print("Removed the artificial per-resource Thread.sleep. Resource reads, writes, progress updates, and server protocol are unchanged.")
