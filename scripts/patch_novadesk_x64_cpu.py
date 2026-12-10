#!/usr/bin/env python3
"""Apply a Bliss OS x86-64-v2 boot profile to NovaDesk's QEMU guest settings."""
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
descriptor = "Lcom/max2idea/android/qube/machine/Machine;"

def replace_method(name: str, signature: str, body: str) -> None:
    global data
    pattern = re.compile(
        rf"(?m)^\.method\s+public\s+{re.escape(name)}{re.escape(signature)}\s*$"
    )
    matches = list(pattern.finditer(data))
    if len(matches) != 1:
        raise SystemExit(
            f"Expected exactly one Machine.{name}{signature} method; "
            f"found {len(matches)}. The upstream APK layout may have changed."
        )
    start = matches[0].start()
    end_match = re.search(r"(?m)^\.end method\s*$", data[matches[0].end():])
    if not end_match:
        raise SystemExit(f"Could not find end of Machine.{name}()")
    end = matches[0].end() + end_match.end()
    data = data[:start] + body + data[end:]

replace_method("getCpu", "()Ljava/lang/String;", """.method public getCpu()Ljava/lang/String;
    .locals 2

    iget-object v0, p0, Lcom/max2idea/android/qube/machine/Machine;->cpu:Ljava/lang/String;
    if-eqz v0, :force_westmere

    const-string v1, "Default"
    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-nez v1, :force_westmere

    const-string v1, "qemu32"
    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-nez v1, :force_westmere

    const-string v1, "qemu64"
    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-nez v1, :force_westmere

    return-object v0

    :force_westmere
    const-string v0, "Westmere"
    return-object v0
.end method""")

replace_method("getMachineType", "()Ljava/lang/String;", """.method public getMachineType()Ljava/lang/String;
    .locals 2

    iget-object v0, p0, Lcom/max2idea/android/qube/machine/Machine;->machineType:Ljava/lang/String;
    if-eqz v0, :force_q35

    const-string v1, "Default"
    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-nez v1, :force_q35

    return-object v0

    :force_q35
    const-string v0, "q35"
    return-object v0
.end method""")

replace_method("getCDInterface", "()Ljava/lang/String;", """.method public getCDInterface()Ljava/lang/String;
    .locals 2

    iget-object v0, p0, Lcom/max2idea/android/qube/machine/Machine;->cdInterface:Ljava/lang/String;
    if-eqz v0, :force_ahci

    const-string v1, "Default"
    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-nez v1, :force_ahci

    const-string v1, "ide"
    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-nez v1, :force_ahci

    return-object v0

    :force_ahci
    const-string v0, "ahci"
    return-object v0
.end method""")

replace_method("getBootDevice", "()Ljava/lang/String;", """.method public getBootDevice()Ljava/lang/String;
    .locals 2

    iget-object v0, p0, Lcom/max2idea/android/qube/machine/Machine;->bootDevice:Ljava/lang/String;
    if-eqz v0, :force_cdrom

    const-string v1, "Default"
    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-nez v1, :force_cdrom

    return-object v0

    :force_cdrom
    const-string v0, "CDROM"
    return-object v0
.end method""")

replace_method("getEnableMTTCG", "()I", """.method public getEnableMTTCG()I
    .locals 1
    const/4 v0, 0x1
    return v0
.end method""")

replace_method("getCpuNum", "()I", """.method public getCpuNum()I
    .locals 1
    const/4 v0, 0x2
    return v0
.end method""")

replace_method("getMemory", "()I", """.method public getMemory()I
    .locals 2

    iget v0, p0, Lcom/max2idea/android/qube/machine/Machine;->memory:I
    const/16 v1, 0x800
    if-lt v0, v1, :force_memory
    return v0

    :force_memory
    move v0, v1
    return v0
.end method""")

path.write_text(data, encoding="utf-8")
print("Bliss profile patch applied: Westmere CPU, Q35, AHCI CD-ROM, CD-first boot, and minimum 2048 MB RAM.")
