# NovaDesk App Space 2.1 — Primebook Android App Launcher

NovaDesk App Space is an independent Android application that provides a searchable launcher for Android apps installed on your Primebook. It is designed for Primebook Wi-Fi Gen 1 and uses its own macOS-inspired interface.

## What App Space does
- Lists installed apps that expose a normal Android launcher activity.
- Searches app names and package IDs.
- Launches selected apps through Android's regular app-launch mechanism.
- Keeps NovaDesk's own desktop, Notes and Calculator bundled locally.
- Displays Android version and the device's virtual-machine capability status.

## Important: this is not an Android virtual machine
App Space does **not** run an Android guest OS, install or execute arbitrary APKs inside a container, or bypass PrimeOS/Android. When you launch an app, Android starts that app normally under its existing package, permission, security, and compatibility rules. Some apps may not appear or may not work on the Primebook. Apps that require newer Android versions, Google services, special hardware, DRM, or device certification may remain incompatible.

The Primebook Wi-Fi Gen 1 is listed with PrimeOS based on Android 11. Android's Virtualization Framework is a newer system-level feature and is not something a regular third-party APK can enable on this device. This project therefore uses the supported app-launcher approach instead of promising a universal Android emulator.

## Build and download the APK
1. Open the **Actions** tab in this repository.
2. Choose **Build NovaDesk APK**.
3. Select **Run workflow** (or wait for the automatic build after a push to `main`).
4. Open the successful run.
5. Under **Artifacts**, download `NovaDesk-2.1-AppSpace-debug-apk`.
6. Extract the artifact ZIP and install `app-debug.apk` on the Primebook.

This is a debug APK for personal testing, not a Play Store release. The App Space build uses a different Android application ID from the earlier NovaDesk 2.0 test build so they can be installed side by side.

## Build environment
The GitHub Actions workflow reconstructs the compressed Android Studio project from `.novadesk-appspace/`, sets up Java 17 and the Android SDK, then runs Gradle `assembleDebug`.
