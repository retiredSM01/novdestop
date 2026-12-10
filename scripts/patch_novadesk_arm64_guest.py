#!/usr/bin/env python3
"""Configure NovaDesk for an ARM64 guest with a lightweight Mac-inspired Linux desktop."""
from pathlib import Path
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: patch_novadesk_arm64_guest.py <apktool-decoded-directory>")

ROOT = Path(sys.argv[1])

def find_one(pattern: str, label: str) -> Path:
    matches = list(ROOT.glob(pattern))
    if not matches:
        matches = [p for p in ROOT.rglob(Path(pattern).name)
                   if p.as_posix().endswith(pattern.replace("*", ""))]
    if len(matches) != 1:
        raise SystemExit(f"Expected one {label}; found {len(matches)}")
    return matches[0]

def replace_method(path: Path, name: str, signature: str, body: str):
    data = path.read_text(encoding="utf-8")
    pat = re.compile(rf"(?m)^\.method\s+public\s+{re.escape(name)}{re.escape(signature)}\s*$")
    matches = list(pat.finditer(data))
    if len(matches) != 1:
        raise SystemExit(f"Expected one {path.name}:{name}{signature}; found {len(matches)}")
    start = matches[0].start()
    end_match = re.search(r"(?m)^\.end method\s*$", data[matches[0].end():])
    if not end_match:
        raise SystemExit(f"Could not find end of {name}")
    end = matches[0].end() + end_match.end()
    data = data[:start] + body + data[end:]
    path.write_text(data, encoding="utf-8")

# Make AArch64 the application's default guest architecture before activities
# are created. QubeEmuActivity then loads qemu-system-aarch64 at startup.
app_candidates = list(ROOT.glob("smali*/com/max2idea/android/qube/main/QubeApplication.smali"))
if not app_candidates:
    app_candidates = [p for p in ROOT.rglob("QubeApplication.smali")
                      if p.as_posix().endswith("/com/max2idea/android/qube/main/QubeApplication.smali")]
if len(app_candidates) != 1:
    raise SystemExit(f"Expected one QubeApplication.smali; found {len(app_candidates)}")

app_path = app_candidates[0]
app_data = app_path.read_text(encoding="utf-8")
clinit_pat = re.compile(r"(?m)^\\.method\\s+static\\s+constructor\\s+<clinit>\\(\\)V\\s*$")
clinit_matches = list(clinit_pat.finditer(app_data))
if len(clinit_matches) != 1:
    raise SystemExit(f"Expected one QubeApplication static initializer; found {len(clinit_matches)}")
clinit_start = clinit_matches[0].start()
clinit_end_match = re.search(r"(?m)^\\.end method\\s*$", app_data[clinit_matches[0].end():])
if not clinit_end_match:
    raise SystemExit("Could not locate end of QubeApplication static initializer")
clinit_end = clinit_matches[0].end() + clinit_end_match.end()
clinit = app_data[clinit_start:clinit_end]
old_arch = "Lcom/max2idea/android/qube/main/Config$Arch;->x86_64:Lcom/max2idea/android/qube/main/Config$Arch;"
new_arch = "Lcom/max2idea/android/qube/main/Config$Arch;->aarch64:Lcom/max2idea/android/qube/main/Config$Arch;"
if old_arch in clinit:
    clinit = clinit.replace(old_arch, new_arch, 1)
elif new_arch not in clinit:
    raise SystemExit("Could not locate default x86_64 architecture assignment in QubeApplication")
app_data = app_data[:clinit_start] + clinit + app_data[clinit_end:]
app_path.write_text(app_data, encoding="utf-8")

# Force an ARM64-appropriate virtual board profile. MT8183 has 4 GB RAM,
# so leave headroom for Android and give the guest 1.5 GB plus two TCG vCPUs.
machine_candidates = list(ROOT.glob("smali*/com/max2idea/android/qube/machine/Machine.smali"))
if not machine_candidates:
    machine_candidates = [p for p in ROOT.rglob("Machine.smali")
                          if p.as_posix().endswith("/com/max2idea/android/qube/machine/Machine.smali")]
if len(machine_candidates) != 1:
    raise SystemExit(f"Expected one Machine.smali; found {len(machine_candidates)}")
machine = machine_candidates[0]

replace_method(machine, "getArch", "()Ljava/lang/String;", """.method public getArch()Ljava/lang/String;
    .locals 1
    const-string v0, "aarch64"
    return-object v0
.end method""")
replace_method(machine, "getCpu", "()Ljava/lang/String;", """.method public getCpu()Ljava/lang/String;
    .locals 1
    const-string v0, "cortex-a72"
    return-object v0
.end method""")
replace_method(machine, "getMachineType", "()Ljava/lang/String;", """.method public getMachineType()Ljava/lang/String;
    .locals 1
    const-string v0, "virt"
    return-object v0
.end method""")
replace_method(machine, "getCDInterface", "()Ljava/lang/String;", """.method public getCDInterface()Ljava/lang/String;
    .locals 1
    const-string v0, "virtio-scsi-pci"
    return-object v0
.end method""")
replace_method(machine, "getBiosType", "()Ljava/lang/String;", """.method public getBiosType()Ljava/lang/String;
    .locals 1
    const-string v0, "UEFI"
    return-object v0
.end method""")
replace_method(machine, "getVga", "()Ljava/lang/String;", """.method public getVga()Ljava/lang/String;
    .locals 1
    const-string v0, "ramfb"
    return-object v0
.end method""")
replace_method(machine, "getCpuNum", "()I", """.method public getCpuNum()I
    .locals 1
    const/4 v0, 0x2
    return v0
.end method""")
replace_method(machine, "getMemory", "()I", """.method public getMemory()I
    .locals 1
    const/16 v0, 0x600
    return v0
.end method""")
replace_method(machine, "getEnableMTTCG", "()I", """.method public getEnableMTTCG()I
    .locals 1
    const/4 v0, 0x1
    return v0
.end method""")
replace_method(machine, "getEnableKVM", "()I", """.method public getEnableKVM()I
    .locals 1
    const/4 v0, 0x0
    return v0
.end method""")
replace_method(machine, "getNetwork", "()Ljava/lang/String;", """.method public getNetwork()Ljava/lang/String;
    .locals 1
    const-string v0, "User"
    return-object v0
.end method""")
replace_method(machine, "getNetworkCard", "()Ljava/lang/String;", """.method public getNetworkCard()Ljava/lang/String;
    .locals 1
    const-string v0, "virtio-net-pci"
    return-object v0
.end method""")
replace_method(machine, "getTcgBuffer", "()I", """.method public getTcgBuffer()I
    .locals 1
    const/16 v0, 0x200
    return v0
.end method""")

print("NovaDesk Mac-style VM profile applied: AArch64 guest, virt board, UEFI, Cortex-A72, 1.5 GB RAM, 2 TCG threads, virtio-SCSI CD-ROM, ramfb.")
