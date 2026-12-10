#!/usr/bin/env python3
"""Add QEMU guest-error diagnostics to the NovaDesk Bliss diagnostic build."""
from pathlib import Path
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: patch_novadesk_guest_log.py <apktool-decoded-directory>")

root = Path(sys.argv[1])
files = list(root.glob("smali*/com/max2idea/android/qube/jni/VMExecutor.smali"))
if not files:
    files = [p for p in root.rglob("VMExecutor.smali")
             if p.as_posix().endswith("/com/max2idea/android/qube/jni/VMExecutor.smali")]
if len(files) != 1:
    raise SystemExit(f"Expected one VMExecutor.smali, found {len(files)}")

path = files[0]
data = path.read_text(encoding="utf-8")
needle = '    const-string v1, ",format=raw,readonly=on"\n'
if data.count(needle) != 1:
    raise SystemExit("Could not uniquely locate the ISO raw/read-only drive patch")

diagnostics = '''    # Capture QEMU guest-side failures separately from Android logcat.
    const-string v1, "-d"
    invoke-virtual {p1, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z
    const-string v1, "guest_errors"
    invoke-virtual {p1, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z
    const-string v1, "-D"
    invoke-virtual {p1, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z
    const-string v1, "/data/user/0/com.novadesk.virtual.blissdiag/cache/guest-errors.log"
    invoke-virtual {p1, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z
'''
if "guest-errors.log" in data:
    print("Guest error logging already present.")
    raise SystemExit(0)
data = data.replace(needle, diagnostics + needle, 1)
path.write_text(data, encoding="utf-8")
print("QEMU guest_errors logging enabled for the selected ISO.")
