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

# Start QubeVM in AArch64 guest mode so it loads qemu-system-aarch64 instead
# of emulating an x86_64 guest on the MT8183 ARM64 host.
activity_candidates = list(ROOT.glob("smali*/com/qubevm/main/QubeEmuActivity.smali"))
if not activity_candidates:
    activity_candidates = [p for p in ROOT.rglob("QubeEmuActivity.smali")
                           if p.as_posix().endswith("/com/qubevm/main/QubeEmuActivity.smali")]
if len(activity_candidates) != 1:
    raise SystemExit(f"Expected one QubeEmuActivity.smali; found {len(activity_candidates)}")

activity = activity_candidates[0]
data = activity.read_text(encoding="utf-8")
method_pat = re.compile(r"(?m)^\.method public onCreate\(Landroid/os/Bundle;\)V\s*$")
ms = list(method_pat.finditer(data))
if len(ms) != 1:
    raise SystemExit(f"Expected one QubeEmuActivity.onCreate; found {len(ms)}")
mstart = ms[0].start()
mend_match = re.search(r"(?m)^\.end method\s*$", data[ms[0].end():])
if not mend_match:
    raise SystemExit("Could not find QubeEmuActivity.onCreate end")
mend = ms[0].end() + mend_match.end()
method = data[mstart:mend]

if "Config$Arch;->aarch64" not in method:
    reg = re.search(r"(?m)^\\s*\\.locals\\s+(\\d+)\\s*$", method)
    if reg:
        old_locals = int(reg.group(1))
        new_reg = f"v{old_locals}"
        method = method[:reg.start(1)] + str(old_locals + 1) + method[reg.end(1):]
        directive_end = reg.end()
    else:
        regs = re.search(r"(?m)^\\s*\\.registers\\s+(\\d+)\\s*$", method)
        if regs:
            # onCreate has p0=this and p1=Bundle, i.e. two input registers.
            old_total = int(regs.group(1))
            new_reg = f"v{old_total - 2}"
            method = method[:regs.start(1)] + str(old_total + 1) + method[regs.end(1):]
            directive_end = regs.end()
        else:
            # Some Apktool builds omit a zero-local directive entirely.
            header_end = method.find("\\n") + 1
            if header_end <= 0:
                raise SystemExit("Malformed QubeEmuActivity.onCreate method")
            method = method[:header_end] + "    .locals 1\\n" + method[header_end:]
            new_reg = "v0"
            directive_end = header_end + len("    .locals 1")

    arch_set = (
        f"    sget-object {new_reg}, Lcom/max2idea/android/qube/main/Config$Arch;->aarch64:Lcom/max2idea/android/qube/main/Config$Arch;\\n"
        f"    sput-object {new_reg}, Lcom/max2idea/android/qube/main/QubeApplication;->arch:Lcom/max2idea/android/qube/main/Config$Arch;\\n"
    )
    # Inject immediately after the register directive, before any original activity code.
    method = method[:directive_end] + "\\n" + arch_set + method[directive_end:]
    data = data[:mstart] + method + data[mend:]
    activity.write_text(data, encoding="utf-8")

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
