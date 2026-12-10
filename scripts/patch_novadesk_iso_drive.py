#!/usr/bin/env python3
"""Patch QubeVM's QEMU drive builder so ISO images are explicit raw, read-only media.

The NovaDesk Virtual workflow decodes the upstream QubeVM APK with Apktool.
This patch is applied to the decoded VMExecutor class before the APK is rebuilt.
"""
from pathlib import Path
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: patch_novadesk_iso_drive.py <apktool-decoded-directory>")

ROOT = Path(sys.argv[1])
candidates = list(ROOT.glob("smali*/com/max2idea/android/qube/jni/VMExecutor.smali"))
if not candidates:
    candidates = [
        p for p in ROOT.rglob("VMExecutor.smali")
        if p.as_posix().endswith("/com/max2idea/android/qube/jni/VMExecutor.smali")
    ]

if len(candidates) != 1:
    raise SystemExit(
        "Expected exactly one decoded QubeVM VMExecutor.smali file; "
        f"found {len(candidates)}. The upstream APK layout may have changed."
    )

smali_path = candidates[0]
data = smali_path.read_text(encoding="utf-8")

signature = re.compile(
    r"(?m)^\.method\s+[^\n]*\baddNoneDrive"
    r"\(Ljava/util/ArrayList;Ljava/lang/String;Ljava/lang/String;"
    r"Ljava/lang/String;Ljava/lang/String;\)V\s*$"
)
matches = list(signature.finditer(data))
if len(matches) != 1:
    raise SystemExit(
        "Expected exactly one VMExecutor.addNoneDrive(ArrayList,String,String,String,String) "
        f"method; found {len(matches)}. The upstream APK may have changed."
    )

start = matches[0].start()
end_match = re.search(r"(?m)^\.end method\s*$", data[matches[0].end():])
if not end_match:
    raise SystemExit("Could not find the end of VMExecutor.addNoneDrive")

end = matches[0].end() + end_match.end()
old_method = data[start:end]
if "format=raw,readonly=on" in old_method:
    print("ISO drive format fix is already present; no change needed.")
    raise SystemExit(0)

replacement = """.method private addNoneDrive(Ljava/util/ArrayList;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V
    .locals 3

    new-instance v0, Ljava/lang/StringBuilder;
    const-string v1, "if=none,id="
    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V
    invoke-virtual {v0, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v0

    const-string v1, ",media="
    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v0
    invoke-virtual {v0, p3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v0

    const-string v1, ""
    invoke-virtual {p4, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-nez v1, :skip_file

    const-string v1, ",file="
    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v0
    invoke-static {p4}, Lcom/max2idea/android/qube/jni/VMExecutor;->qemuOpt(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v1
    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v0

    # ISO files are raw disk images. They must be opened read-only so
    # multiple VM readers do not contend for an unnecessary write lock.
    invoke-virtual {p4}, Ljava/lang/String;->toLowerCase()Ljava/lang/String;
    move-result-object v1
    const-string v2, ".iso"
    invoke-virtual {v1, v2}, Ljava/lang/String;->endsWith(Ljava/lang/String;)Z
    move-result v1
    if-eqz v1, :skip_iso_options

    const-string v1, ",format=raw,readonly=on"
    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v0

    :skip_iso_options
    :skip_file
    if-eqz p5, :skip_cache
    const-string v1, "default"
    invoke-virtual {p5, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-nez v1, :skip_cache

    const-string v1, ",cache="
    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v0
    invoke-virtual {v0, p5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v0

    :skip_cache
    const-string v1, "-drive"
    invoke-virtual {p1, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z
    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v1
    invoke-virtual {p1, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z
    return-void
.end method"""

data = data[:start] + replacement + data[end:]
smali_path.write_text(data, encoding="utf-8")
print(
    "NovaDesk ISO fix applied: .iso drive images now include format=raw and readonly=on "
    "in QEMU's -drive options."
)
