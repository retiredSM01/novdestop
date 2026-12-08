#!/usr/bin/env python3
"""Apply a Primebook-focused, lightweight NovaDesk skin/config to VirtualApp."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])

def read(rel):
    p = root / rel
    if not p.exists():
        raise SystemExit(f"Missing expected upstream file: {rel}")
    return p.read_text(encoding="utf-8")

def write(rel, value):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8")

# Keep only the Primebook's ARM64 native libraries in both the host and engine.
for rel in ("app/build.gradle", "lib/build.gradle"):
    data = read(rel)
    data, n = re.subn(
        r'abiFilters\s+"arm64-v8a",\s*"armeabi-v7a",\s*"x86_64"',
        'abiFilters "arm64-v8a"', data
    )
    if n == 0:
        raise SystemExit(f"Could not find ABI filter in {rel}")
    if rel == "app/build.gradle":
        data = data.replace("targetSdkVersion 33", "targetSdkVersion 30")
        data = data.replace("versionCode 1", "versionCode 2")
        data = data.replace('versionName "1.0.0"', 'versionName "1.0.1"')
        data = data.replace("include 'arm64-v8a', 'armeabi-v7a', 'x86_64'", "include 'arm64-v8a'")
    write(rel, data)

# Fluent, dark Windows-inspired palette, with no extra UI libraries.
colors_rel = "app/src/main/res/values/colors.xml"
colors = read(colors_rel)
palette = {
    "colorPrimary": "#152238",
    "colorPrimaryDark": "#09111F",
    "colorPrimaryRavel": "#152238",
    "colorAccent": "#60A5FA",
    "mainTextColor": "#F8FAFC",
    "primary": "#152238",
    "primary_dark": "#09111F",
    "primary_light": "#243754",
    "accent": "#60A5FA",
    "primary_text": "#F8FAFC",
    "secondary_text": "#A9B8CC",
    "desktopColorA": "#0B1220",
    "desktopColorB": "#111D30",
    "desktopColorC": "#17263D",
    "desktopColorD": "#101A2B",
}
for name, value in palette.items():
    pattern = rf'(<color\s+name="{re.escape(name)}">\s*)#[0-9A-Fa-f]{{6,8}}(\s*</color>)'
    colors, n = re.subn(pattern, rf'\g<1>{value}\g<2>', colors, count=1)
    if n == 0:
        raise SystemExit(f"Could not theme color resource {name}")
write(colors_rel, colors)

# Rename the app in the launcher and its empty state.
strings_rel = "app/src/main/res/values/strings.xml"
strings = read(strings_rel)
strings = re.sub(r'(<string\s+name="app_name">).*?(</string>)', r'\1NovaDesk Virtual\2', strings, count=1)
strings = re.sub(r'(<string\s+name="vxp">).*?(</string>)', r'\1NovaDesk Virtual\2', strings, count=1)
strings = re.sub(r'(<string\s+name="home_empty_hint">).*?(</string>)',
                 r'\1No virtual apps yet. Press + to add an app or APK.\2', strings, count=1)
write(strings_rel, strings)

# Main virtual-app desktop. Keep every view ID consumed by NewHomeActivity.
home = r'''<?xml version="1.0" encoding="utf-8"?>
<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:app="http://schemas.android.com/apk/res-auto"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:background="#0B1220">

    <LinearLayout
        android:layout_width="match_parent"
        android:layout_height="match_parent"
        android:orientation="vertical"
        android:background="#0B1220">

        <android.support.v7.widget.Toolbar
            android:id="@+id/home_toolbar"
            android:layout_width="match_parent"
            android:layout_height="56dp"
            android:minHeight="56dp"
            android:background="#152238"
            android:elevation="3dp"
            android:paddingStart="12dp"
            android:paddingEnd="12dp"
            android:theme="@style/ToolBarColorStyle"
            app:title="@string/app_name"
            app:subtitle="Private Android app space"
            app:subtitleTextColor="#A9B8CC"
            app:titleTextColor="#F8FAFC" />

        <LinearLayout
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:orientation="vertical"
            android:paddingStart="20dp"
            android:paddingEnd="20dp"
            android:paddingTop="16dp"
            android:paddingBottom="10dp">

            <TextView
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:text="NOVA DESK  •  VIRTUAL SPACE"
                android:textColor="#60A5FA"
                android:textSize="10sp"
                android:textStyle="bold"
                android:letterSpacing="0.08" />

            <TextView
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:layout_marginTop="4dp"
                android:text="Your virtual apps"
                android:textColor="#F8FAFC"
                android:textSize="22sp"
                android:textStyle="bold" />

            <TextView
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:layout_marginTop="3dp"
                android:text="Install compatible APKs or clone apps into this separate space."
                android:textColor="#A9B8CC"
                android:textSize="12sp" />
        </LinearLayout>

        <FrameLayout
            android:layout_width="match_parent"
            android:layout_height="0dp"
            android:layout_weight="1">

            <android.support.v7.widget.RecyclerView
                android:id="@+id/home_recycler_view"
                android:layout_width="match_parent"
                android:layout_height="match_parent"
                android:clipToPadding="false"
                android:paddingStart="14dp"
                android:paddingEnd="14dp"
                android:paddingTop="8dp"
                android:paddingBottom="84dp" />

            <LinearLayout
                android:id="@+id/home_empty_view"
                android:layout_width="match_parent"
                android:layout_height="match_parent"
                android:gravity="center"
                android:orientation="vertical"
                android:padding="28dp"
                android:visibility="gone">

                <TextView
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:text="Nothing here yet"
                    android:textColor="#F8FAFC"
                    android:textSize="20sp"
                    android:textStyle="bold" />

                <TextView
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="8dp"
                    android:gravity="center"
                    android:text="@string/home_empty_hint"
                    android:textColor="#A9B8CC"
                    android:textSize="13sp" />
            </LinearLayout>

            <ProgressBar
                android:id="@+id/home_progress_bar"
                android:layout_width="40dp"
                android:layout_height="40dp"
                android:layout_gravity="center"
                android:visibility="gone" />
        </FrameLayout>
    </LinearLayout>

    <android.support.design.widget.FloatingActionButton
        android:id="@+id/home_fab_add"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:layout_gravity="end|bottom"
        android:layout_margin="22dp"
        android:src="@drawable/ic_add"
        app:backgroundTint="#2563EB"
        app:elevation="7dp" />
</FrameLayout>
'''
write("app/src/main/res/layout/activity_home.xml", home)

item = r'''<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent"
    android:layout_height="wrap_content"
    android:layout_margin="6dp"
    android:minHeight="112dp"
    android:gravity="center"
    android:orientation="vertical"
    android:padding="12dp"
    android:background="@drawable/bg_vm_app_tile"
    android:clickable="true"
    android:focusable="true">

    <FrameLayout
        android:layout_width="wrap_content"
        android:layout_height="wrap_content">

        <ImageView
            android:id="@+id/home_item_icon"
            android:layout_width="48dp"
            android:layout_height="48dp"
            android:contentDescription="@string/desktop" />

        <ProgressBar
            android:id="@+id/home_item_progress"
            style="?android:attr/progressBarStyleSmall"
            android:layout_width="18dp"
            android:layout_height="18dp"
            android:layout_gravity="bottom|end"
            android:visibility="gone" />
    </FrameLayout>

    <TextView
        android:id="@+id/home_item_name"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="9dp"
        android:ellipsize="end"
        android:gravity="center"
        android:maxLines="1"
        android:textColor="#F8FAFC"
        android:textSize="12sp" />
</LinearLayout>
'''
write("app/src/main/res/layout/item_home_app.xml", item)

tile = r'''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#17263D" />
    <corners android:radius="16dp" />
    <stroke android:width="1dp" android:color="#2B405D" />
</shape>
'''
write("app/src/main/res/drawable/bg_vm_app_tile.xml", tile)

# Dark splash/status/navigation colors.
splash_rel = "app/src/main/res/drawable/splash.xml"
splash = read(splash_rel).replace("@android:color/white", "#0B1220")
write(splash_rel, splash)

styles_rel = "app/src/main/res/values/styles.xml"
styles = read(styles_rel)
styles = styles.replace('<item name="android:windowBackground">@android:color/white</item>',
                        '<item name="android:windowBackground">#0B1220</item>')
styles = styles.replace('<item name="android:statusBarColor">@color/colorPrimaryDark</item>',
                        '<item name="android:statusBarColor">#09111F</item>')
styles = styles.replace('<item name="android:textAllCaps">false</item>',
                        '<item name="android:textAllCaps">false</item>', 1)
write(styles_rel, styles)


# Avoid asking users for broad MANAGE_EXTERNAL_STORAGE access on Android 11.
# VirtualApp's storage layer has an app-private fallback when this permission is absent.
manifest_rel = "app/src/main/AndroidManifest.xml"
manifest = read(manifest_rel)
manifest, removed = re.subn(
    r'\s*<uses-permission\s+android:name="android.permission.MANAGE_EXTERNAL_STORAGE"[^>]*/>\s*',
    '\n', manifest, count=1
)
if removed != 1:
    raise SystemExit("Could not remove the All files access permission request")
write(manifest_rel, manifest)

# Skip the upstream All files access settings screen; continue with scoped/app-private storage.
splash_activity = r'''package io.virtualapp.splash;

import android.os.Bundle;

import com.lody.virtual.client.core.VirtualCore;

import io.virtualapp.abs.ui.VActivity;
import io.virtualapp.abs.ui.VUiKit;
import io.virtualapp.home.NewHomeActivity;

public class SplashActivity extends VActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        proceedToHome();
    }

    private void proceedToHome() {
        VUiKit.defer().when(() -> {
            long time = System.currentTimeMillis();
            if (!VirtualCore.get().isEngineLaunched()) {
                VirtualCore.get().waitForEngine();
            }
            long delta = 800L - (System.currentTimeMillis() - time);
            if (delta > 0) {
                VUiKit.sleep(delta);
            }
        }).done((res) -> {
            NewHomeActivity.goHome(this);
            finish();
            overridePendingTransition(android.R.anim.fade_in, android.R.anim.fade_out);
        });
    }
}
'''
write("app/src/main/java/io/virtualapp/splash/SplashActivity.java", splash_activity)

print("Primebook patch applied: Android 11 target, ARM64-only native libraries, no All files access prompt, Windows 11-inspired dark desktop.")
