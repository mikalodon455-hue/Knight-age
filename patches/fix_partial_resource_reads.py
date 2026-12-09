from pathlib import Path

target = Path("decoded/smali/a0/a.smali")
text = target.read_text(encoding="utf-8")

old = "invoke-virtual {v8, v7, v9, v6}, Ljava/io/DataInputStream;->read([BII)I"
new = "invoke-virtual {v8, v7, v9, v6}, Ljava/io/DataInputStream;->readFully([BII)V"

count = text.count(old)
if count != 1:
    raise SystemExit(f"Expected exactly one resource-download read() call, found {count}")

text = text.replace(old, new, 1)
target.write_text(text, encoding="utf-8")
print("Patched resource download to readFully(): exact byte count required before saving/progress.")
