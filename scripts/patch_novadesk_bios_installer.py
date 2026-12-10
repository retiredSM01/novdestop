#!/usr/bin/env python3
"""Repair QubeVM's BIOS/ROM asset installer directory-creation logic."""
from pathlib import Path
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: patch_novadesk_bios_installer.py <apktool-decoded-directory>")

ROOT = Path(sys.argv[1])
candidates = list(ROOT.glob("smali*/com/max2idea/android/qube/files/FileInstaller.smali"))
if not candidates:
    candidates = [
        p for p in ROOT.rglob("FileInstaller.smali")
        if p.as_posix().endswith("/com/max2idea/android/qube/files/FileInstaller.smali")
    ]
if len(candidates) != 1:
    raise SystemExit(
        "Expected exactly one decoded FileInstaller.smali file; "
        f"found {len(candidates)}. The upstream APK layout may have changed."
    )

path = candidates[0]
data = path.read_text(encoding="utf-8")
method_sig = re.compile(
    r"(?m)^\.method public static installFiles\(Landroid/app/Activity;Z\)V\s*$"
)
matches = list(method_sig.finditer(data))
if len(matches) != 1:
    raise SystemExit(f"Expected one installFiles method, found {len(matches)}")
start = matches[0].start()
tail = data[matches[0].end():]
end_match = re.search(r"(?m)^\.end method\s*$", tail)
if not end_match:
    raise SystemExit("Could not find end of FileInstaller.installFiles")
end = matches[0].end() + end_match.end()
method = data[start:end]

# The upstream method has two directory setup branches. Both currently treat a
# successful mkdirs() as a failure; the machine-directory branch also calls
# mkdirs() on the base-directory object instead of the machine-directory object.
changed = 0

# Fix the base directory's inverted mkdirs() result test.
base_call = re.search(
    r"invoke-static \{\}, Lcom/max2idea/android/qube/main/QubeApplication;"
    r"->getBasefileDir\(\)Ljava/lang/String;",
    method
)
if not base_call:
    raise SystemExit("Could not locate base directory setup")
base_mkdir = re.search(
    r"(invoke-virtual \{([vp]\d+)\}, Ljava/io/File;->mkdirs\(\)Z\s*\n"
    r"\s*move-result ([vp]\d+)\s*\n"
    r"\s*)if-eqz \3,",
    method[base_call.end():]
)
if not base_mkdir:
    raise SystemExit("Could not locate base mkdirs() failure branch")
absolute = base_call.end() + base_mkdir.start()
method = (
    method[:absolute]
    + base_mkdir.group(1) + "if-nez " + base_mkdir.group(3) + ","
    + method[absolute + len(base_mkdir.group(0)):]
)
changed += 1

# Find the File register built from getMachineDir(), then use that object for
# mkdirs() and invert its success check in the second setup branch.
machine_call = re.search(
    r"invoke-static \{\}, Lcom/max2idea/android/qube/main/QubeApplication;"
    r"->getMachineDir\(\)Ljava/lang/String;",
    method
)
if not machine_call:
    raise SystemExit("Could not locate machine directory setup")
construct = re.search(
    r"move-result-object ([vp]\d+)\s*\n"
    r"\s*invoke-direct \{([vp]\d+), \1\}, Ljava/io/File;-><init>\(Ljava/lang/String;\)V",
    method[machine_call.end():]
)
if not construct:
    raise SystemExit("Could not identify the machine directory File register")
machine_file_reg = construct.group(2)
machine_mkdir = re.search(
    r"invoke-virtual \{([vp]\d+)\}, Ljava/io/File;->mkdirs\(\)Z\s*\n"
    r"\s*move-result ([vp]\d+)\s*\n"
    r"\s*if-eqz \2,",
    method[machine_call.end():]
)
if not machine_mkdir:
    raise SystemExit("Could not locate machine mkdirs() branch")
machine_abs = machine_call.end() + machine_mkdir.start()
old_reg = machine_mkdir.group(1)
new_block = machine_mkdir.group(0).replace(
    "invoke-virtual {" + old_reg + "}",
    "invoke-virtual {" + machine_file_reg + "}",
    1
)
new_block = re.sub(
    r"if-eqz (" + re.escape(machine_mkdir.group(2)) + r"),",
    r"if-nez \1,",
    new_block,
    count=1
)
method = method[:machine_abs] + new_block + method[machine_abs + len(machine_mkdir.group(0)):]
changed += 1

if changed != 2:
    raise SystemExit(f"Expected two BIOS installer directory fixes, applied {changed}")

data = data[:start] + method + data[end:]
path.write_text(data, encoding="utf-8")
print("BIOS asset installer fixed: directory creation now checks failure correctly and uses the machine-directory path.")
