#!/usr/bin/env python3
"""Ensure NovaDesk Virtual never exposes a 32-bit CPU to a 64-bit x86 guest."""
from pathlib import Path
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: patch_novadesk_x64_cpu.py <apktool-decoded-directory>")

root = Path(sys.argv[1])
candidates = list(root.glob("smali*/com/max2idea/android/qube/machine/Machine.smali"))
if not candidates:
    candidates = [
        p for p in root.rglob("Machine.smali")
        if p.as_posix().endswith("/com/max2idea/android/qube/machine/Machine.smali")
    ]

if len(candidates) != 1:
    raise SystemExit(
        "Expected exactly one decoded QubeVM Machine.smali file; "
        f"found {len(candidates)}. The upstream APK layout may have changed."
    )

path = candidates[0]
data = path.read_text(encoding="utf-8")
signature = re.compile(r"(?m)^\.method public getCpu\(\)Ljava/lang/String;\s*$")
matches = list(signature.finditer(data))
if len(matches) != 1:
    raise SystemExit(
        "Expected exactly one Machine.getCpu() method; "
        f"found {len(matches)}. The upstream APK may have changed."
    )

end_match = re.search(r"(?m)^\.end method\s*$", data[matches[0].end():])
if not end_match:
    raise SystemExit("Could not find end of Machine.getCpu()")
start = matches[0].start()
end = matches[0].end() + end_match.end()

replacement = """.method public getCpu()Ljava/lang/String;
    .locals 2

    iget-object v0, p0, Lcom/max2idea/android/qube/machine/Machine;->cpu:Ljava/lang/String;
    if-eqz v0, :force_64bit

    const-string v1, "qemu32"
    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-nez v1, :force_64bit

    const-string v1, "Default"
    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-eqz v1, :return_cpu

    :force_64bit
    const-string v0, "qemu64"

    :return_cpu
    return-object v0
.end method"""

old = data[start:end]
if "qemu64" in old and "force_64bit" in old:
    print("64-bit CPU compatibility patch is already present.")
    raise SystemExit(0)

data = data[:start] + replacement + data[end:]
path.write_text(data, encoding="utf-8")
print("NovaDesk CPU fix applied: null, Default, and qemu32 CPU selections resolve to qemu64.")
