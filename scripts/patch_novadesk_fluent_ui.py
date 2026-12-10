#!/usr/bin/env python3
"""Apply NovaDesk's Fluent-style dark UI skin to the decoded QubeVM APK."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

if len(sys.argv) != 2:
    raise SystemExit("usage: patch_novadesk_fluent_ui.py <apktool-decoded-directory>")

ROOT = Path(sys.argv[1])
ANDROID = "http://schemas.android.com/apk/res/android"
ET.register_namespace("android", ANDROID)

def write_text(relative, value):
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")

# QubeVM uses this drawable for its main configuration sections. Turn the
# old thin outlined panels into filled, rounded Fluent-style cards.
border = ROOT / "res/drawable/border.xml"
if border.exists():
    write_text("res/drawable/border.xml", """<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android"
    android:shape="rectangle">
    <solid android:color="#15243A" />
    <corners android:radius="20dp" />
    <stroke android:width="1dp" android:color="#304765" />
</shape>
""")

# Give the machine selector and other spinners a consistent modern surface.
write_text("res/drawable/bg_machine_spinner.xml", """<?xml version="1.0" encoding="utf-8"?>
<ripple xmlns:android="http://schemas.android.com/apk/res/android"
    android:color="#334F75">
    <item android:id="@android:id/mask">
        <shape android:shape="rectangle">
            <solid android:color="#FFFFFF" />
            <corners android:radius="14dp" />
        </shape>
    </item>
    <item>
        <selector>
            <item android:state_enabled="false">
                <shape android:shape="rectangle">
                    <solid android:color="#101B2C" />
                    <stroke android:width="1dp" android:color="#263A54" />
                    <corners android:radius="14dp" />
                    <padding android:left="14dp" android:top="8dp"
                        android:right="14dp" android:bottom="8dp" />
                </shape>
            </item>
            <item>
                <shape android:shape="rectangle">
                    <solid android:color="#1B2D46" />
                    <stroke android:width="1dp" android:color="#3B82F6" />
                    <corners android:radius="14dp" />
                    <padding android:left="14dp" android:top="8dp"
                        android:right="14dp" android:bottom="8dp" />
                </shape>
            </item>
        </selector>
    </item>
</ripple>
""")

# Reapply the palette at the resource/theme level without changing any view IDs
# or behavior. This keeps the original controls and VM settings fully functional.
style_candidates = list(ROOT.glob("res/values*/styles.xml"))
theme_values = {
    "colorPrimary": "#2563EB",
    "colorOnPrimary": "#FFFFFF",
    "colorSecondary": "#60A5FA",
    "colorOnSecondary": "#071426",
    "colorTertiary": "#38BDF8",
    "colorSurface": "#0B1424",
    "colorOnSurface": "#F4F7FC",
    "colorSurfaceVariant": "#17263D",
    "colorOnSurfaceVariant": "#A9B8CC",
    "colorOutline": "#304765",
    "colorOutlineVariant": "#253A54",
    "android:windowBackground": "#0B1424",
    "android:statusBarColor": "#09111F",
    "android:navigationBarColor": "#09111F",
    "android:windowLightStatusBar": "false",
    "android:windowLightNavigationBar": "false",
}
patched = False
for styles_path in style_candidates:
    try:
        tree = ET.parse(styles_path)
    except ET.ParseError:
        continue
    root = tree.getroot()
    for style in root.findall("style"):
        if style.get("name") != "AppTheme":
            continue
        existing = {item.get("name"): item for item in style.findall("item")}
        for name, value in theme_values.items():
            item = existing.get(name)
            if item is None:
                item = ET.SubElement(style, "item", {"name": name})
            item.text = value
        tree.write(styles_path, encoding="utf-8", xml_declaration=True)
        patched = True
        break
    if patched:
        break
if not patched:
    raise SystemExit("Could not locate AppTheme in decoded styles.xml")

print("NovaDesk Fluent UI applied: rounded filled cards, modern selectors, navy surfaces, blue accent.")
