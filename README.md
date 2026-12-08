# NovaDesk 2.0 — Primebook Android Desktop

A lightweight, macOS-inspired desktop workspace packaged as a standalone Android app for landscape devices such as the Primebook Wi-Fi Gen 1.

## Source project

The complete Android Studio source project is included in [NovaDesk-2.0-source.zip](./NovaDesk-2.0-source.zip). It includes the Java Android wrapper, the offline desktop UI (HTML/CSS/JavaScript), Android resources, and Gradle configuration.

## Build the APK

1. Open the **Actions** tab.
2. Run **Build NovaDesk APK** (or let it run after a push to `main`).
3. Open the completed workflow run.
4. Download the `NovaDesk-2.0-debug-apk` artifact.
5. Extract it and install `app-debug.apk` on the Primebook.

The APK is a debug build for personal testing. It is not a Play Store release.

## About this project

NovaDesk is an independent Android application with its own launcher activity and locally bundled interface. The built-in desktop works offline and does not depend on PrimeOS-branded apps. Android still runs underneath, and the UI uses Android System WebView as its embedded rendering runtime. NovaDesk is not a replacement bootable OS or firmware.

Notes and workspace data are saved in the app's private data area. Export important notes before clearing app data or uninstalling.

## Repository layout

The source archive contains the full Android project, including its own project README and original APK-build workflow. The repository-level workflow here unpacks that source and builds the APK automatically.
