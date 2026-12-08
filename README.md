# NovaDesk 2.0 — Primebook Android Desktop

A lightweight macOS-inspired desktop workspace packaged as a standalone Android app for landscape devices such as the Primebook Wi-Fi Gen 1.

## Build the APK
1. Open the **Actions** tab.
2. Select **Build NovaDesk APK**.
3. Choose **Run workflow**.
4. Open the completed run and download the `NovaDesk-2.0-debug-apk` artifact.
5. Extract the artifact and install `app-debug.apk` on the Primebook.

The APK is a debug build for personal testing, not a Play Store release.

## About NovaDesk
NovaDesk is an independent Android application with its own launcher activity and locally bundled desktop interface. Its built-in apps work offline and do not depend on PrimeOS-branded applications. Android still runs underneath; the interface is rendered by the Android System WebView embedded inside the app. NovaDesk is not replacement firmware or a bootable operating system.

Notes and workspace data are stored in the app's private data area. Export important notes before clearing app data or uninstalling.

## Source
The full Android Studio source project is contained in the `.novadesk-source/` payload and extracted automatically by the GitHub Actions build workflow.
