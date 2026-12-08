#!/usr/bin/env python3
"""Rebrand a decoded QubeVM APK for NovaDesk without changing its VM engine.

This intentionally preserves QubeVM's Java/native classes and package-scoped
components. Only user-visible branding, launcher icon, and Material theme are
changed so the QEMU engine remains intact.
"""
from pathlib import Path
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

# The merged QubeVM manifest keeps the original QEMU app components untouched.
manifest_path = ROOT / "AndroidManifest.xml"
manifest_tree = parse_xml(manifest_path)
manifest_root = manifest_tree.getroot()
application = manifest_root.find("application")
if application is None:
    raise SystemExit("Decoded QubeVM manifest has no <application> node")
application.set(ANDROID + "label", "@string/app_name")
application.set(ANDROID + "icon", "@drawable/novadesk_icon")
application.set(ANDROID + "roundIcon", "@drawable/novadesk_icon")
manifest_root.set(ANDROID + "versionCode", "101")
manifest_root.set(ANDROID + "versionName", "1.0.0")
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
                "Welcome to NovaDesk Virtual. This app uses the QEMU virtual "
                "machine engine to boot a separate guest operating system. "
                "The guest has its own virtual CPU, memory and disk image. "
                "Performance depends on the guest architecture and the host "
                "device. Download guest system images only from trusted sources."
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

# Apply Windows 11-inspired dark navy surfaces and blue accent to the existing
# Material 3 theme. Use style items rather than adding a new UI dependency.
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

# Create a compact NovaDesk launcher icon: four blue panes on a dark rounded
# square. Vector drawable remains sharp on different Primebook screen densities.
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

print("NovaDesk branding applied. QEMU/native VM engine and original VM controls preserved.")
