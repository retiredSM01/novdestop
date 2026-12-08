#!/usr/bin/env python3
"""Rebrand QubeVM for NovaDesk and fix Android document-provider file selection."""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

if len(sys.argv) != 2:
    raise SystemExit("usage: patch_novadesk_qemu.py <apktool-decoded-directory>")

ROOT = Path(sys.argv[1])
ANDROID = "{http://schemas.android.com/apk/res/android}"
ET.register_namespace("android", "http://schemas.android.com/apk/res/android")

def parse_xml(path: Path):
    if not path.exists():
        raise SystemExit(f"Expected decoded APK resource missing: {path}")
    try:
        return ET.parse(path)
    except ET.ParseError as exc:
        raise SystemExit(f"Cannot parse {path}: {exc}") from exc

def save_xml(tree, path: Path):
    tree.write(path, encoding="utf-8", xml_declaration=True)

def patch_saf_file_picker():
    """Accept supported content:// providers instead of hard-coding one provider authority.

    QEMU opens SAF-selected files through ContentResolver/openFileDescriptor in
    FileUtils.get_fd(). The previous gate rejected Downloads/Documents providers
    before that code could try to open them.
    """
    candidates = list(ROOT.glob("smali*/com/max2idea/android/qube/files/FileUtils.smali"))
    if not candidates:
        candidates = [
            p for p in ROOT.rglob("FileUtils.smali")
            if p.as_posix().endswith("/com/max2idea/android/qube/files/FileUtils.smali")
        ]

    signature = re.compile(
        r"(?m)^\.method\s+[^\n]*\bgetFileUriFromIntent"
        r"\(Landroid/app/Activity;Landroid/content/Intent;Z\)Ljava/lang/String;\s*$"
    )
    replacement = """.method public static getFileUriFromIntent(Landroid/app/Activity;Landroid/content/Intent;Z)Ljava/lang/String;
    .locals 5

    if-eqz p1, :return_null

    invoke-virtual {p1}, Landroid/content/Intent;->getData()Landroid/net/Uri;
    move-result-object v0
    if-eqz v0, :unsupported

    invoke-virtual {v0}, Landroid/net/Uri;->getScheme()Ljava/lang/String;
    move-result-object v1
    if-eqz v1, :unsupported

    const-string v2, "content"
    invoke-virtual {v2, v1}, Ljava/lang/String;->equalsIgnoreCase(Ljava/lang/String;)Z
    move-result v3
    if-nez v3, :content_uri

    const-string v2, "file"
    invoke-virtual {v2, v1}, Ljava/lang/String;->equalsIgnoreCase(Ljava/lang/String;)Z
    move-result v3
    if-eqz v3, :unsupported

    invoke-virtual {v0}, Landroid/net/Uri;->getPath()Ljava/lang/String;
    move-result-object v1
    return-object v1

    :content_uri
    invoke-virtual {p1}, Landroid/content/Intent;->getFlags()I
    move-result v2
    and-int/lit8 v2, v2, 0x1
    if-eqz p2, :persist_permission
    or-int/lit8 v2, v2, 0x2

    :persist_permission
    :try_start_0
    invoke-virtual {p0}, Landroid/app/Activity;->getContentResolver()Landroid/content/ContentResolver;
    move-result-object v3
    invoke-virtual {v3, v0, v2}, Landroid/content/ContentResolver;->takePersistableUriPermission(Landroid/net/Uri;I)V
    :try_end_0
    .catch Ljava/lang/RuntimeException; {:try_start_0 .. :try_end_0} :persist_failed
    goto :uri_to_string

    :persist_failed
    move-exception v4

    :uri_to_string
    invoke-virtual {v0}, Landroid/net/Uri;->toString()Ljava/lang/String;
    move-result-object v1
    return-object v1

    :unsupported
    invoke-static {p0}, Lcom/max2idea/android/qube/files/FileUtils;->showFileNotSupported(Landroid/app/Activity;)V

    :return_null
    const/4 v0, 0x0
    return-object v0
.end method
"""

    patched = 0
    for smali_path in candidates:
        data = smali_path.read_text(encoding="utf-8")
        match = signature.search(data)
        if not match:
            continue
        end_match = re.search(r"(?m)^\.end method\s*$", data[match.end():])
        if not end_match:
            raise SystemExit(f"Could not find end of getFileUriFromIntent in {smali_path}")
        end_at = match.end() + end_match.end()
        data = data[:match.start()] + replacement + data[end_at:]
        smali_path.write_text(data, encoding="utf-8")
        patched += 1

    if patched != 1:
        raise SystemExit(
            "Expected to patch exactly one FileUtils.getFileUriFromIntent method; "
            f"patched {patched}. The upstream APK layout may have changed."
        )
    print("SAF picker fix applied: content:// URIs from Android Documents/Downloads providers are accepted.")

# The Android package ID is changed so this fixed build can be installed
# beside the earlier test APK, without forcing an uninstall/data wipe.
manifest_path = ROOT / "AndroidManifest.xml"
manifest_tree = parse_xml(manifest_path)
manifest_root = manifest_tree.getroot()
application = manifest_root.find("application")
if application is None:
    raise SystemExit("Decoded QubeVM manifest has no <application> node")

old_package = manifest_root.get("package")
if not old_package:
    raise SystemExit("Decoded APK manifest has no package ID")

new_package = "com.novadesk.virtualfix"
for node in manifest_root.iter():
    # Resolve relative component names before changing the application package.
    component_name = node.get(ANDROID + "name")
    if component_name and component_name.startswith("."):
        node.set(ANDROID + "name", old_package + component_name)

    # Update package-scoped permission/authority strings, not Java class names.
    for attribute in ("authorities", "permission", "readPermission", "writePermission", "taskAffinity"):
        value = node.get(ANDROID + attribute)
        if value and old_package in value:
            node.set(ANDROID + attribute, value.replace(old_package, new_package))

manifest_root.set("package", new_package)
application.set(ANDROID + "label", "@string/app_name")
application.set(ANDROID + "icon", "@drawable/novadesk_icon")
application.set(ANDROID + "roundIcon", "@drawable/novadesk_icon")
manifest_root.set(ANDROID + "versionCode", "102")
manifest_root.set(ANDROID + "versionName", "1.0.1")
save_xml(manifest_tree, manifest_path)

# Update labels in every values folder, including upstream library resources.
updated = set()
for strings_path in ROOT.glob("res/values*/strings.xml"):
    tree = parse_xml(strings_path)
    changed = False
    for node in tree.getroot().findall("string"):
        name = node.get("name")
        replacements = {
            "app_name": "NovaDesk Virtual",
            "app_short_name": "NovaDesk",
            "welcomeText": (
                "Welcome to NovaDesk Virtual. This app runs a separate guest "
                "operating system using QEMU. Select local ISO and disk images "
                "with the Android file picker. If a file is rejected, use the "
                "device's Downloads or internal shared-storage folder."
            ),
            "about_independent": "NovaDesk Virtual uses the QEMU virtual machine engine.",
        }
        if name in replacements:
            node.text = replacements[name]
            updated.add(name)
            changed = True
    if changed:
        save_xml(tree, strings_path)

required = {"app_name", "app_short_name"}
if not required.issubset(updated):
    raise SystemExit(f"Could not find required app strings: {sorted(required - updated)}")

# Apply Windows 11-inspired dark navy surfaces and blue accent.
style_candidates = list(ROOT.glob("res/values*/styles.xml"))
if not style_candidates:
    raise SystemExit("No styles.xml found in decoded APK")
style_patched = False
for styles_path in style_candidates:
    tree = parse_xml(styles_path)
    for style in tree.getroot().findall("style"):
        if style.get("name") != "AppTheme":
            continue
        values = {
            "colorPrimary": "#2563EB",
            "colorOnPrimary": "#FFFFFF",
            "colorSecondary": "#60A5FA",
            "colorOnSecondary": "#071426",
            "colorTertiary": "#38BDF8",
            "colorSurface": "#111D30",
            "colorOnSurface": "#F8FAFC",
            "colorSurfaceVariant": "#1B2A41",
            "colorOnSurfaceVariant": "#A9B8CC",
            "android:windowBackground": "#0B1220",
            "android:statusBarColor": "#09111F",
            "android:navigationBarColor": "#09111F",
            "android:windowLightStatusBar": "false",
        }
        existing = {item.get("name"): item for item in style.findall("item")}
        for name, value in values.items():
            item = existing.get(name)
            if item is None:
                item = ET.SubElement(style, "item", {"name": name})
            item.text = value
        style_patched = True
    if style_patched:
        save_xml(tree, styles_path)
        break
if not style_patched:
    raise SystemExit("Could not locate the AppTheme style to apply NovaDesk colors")

# Compact Windows-style NovaDesk launcher icon.
icon_path = ROOT / "res/drawable/novadesk_icon.xml"
icon_path.parent.mkdir(parents=True, exist_ok=True)
icon_path.write_text("""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="48dp"
    android:height="48dp"
    android:viewportWidth="48"
    android:viewportHeight="48">
    <path android:fillColor="#0B1220"
        android:pathData="M9,4 L39,4 Q44,4 44,9 L44,39 Q44,44 39,44 L9,44 Q4,44 4,39 L4,9 Q4,4 9,4 Z"/>
    <path android:fillColor="#60A5FA"
        android:pathData="M11,11 L22,11 L22,22 L11,22 Z M26,11 L37,11 L37,22 L26,22 Z M11,26 L22,26 L22,37 L11,37 Z M26,26 L37,26 L37,37 L26,37 Z"/>
</vector>
""", encoding="utf-8")

patch_saf_file_picker()
print("NovaDesk Virtual 1.0.1 ready: separate install, Windows-inspired theme, and broadened Android SAF file-picker support.")
