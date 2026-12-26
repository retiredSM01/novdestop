plugins {
    id("com.android.application")
}
android {
    namespace = "com.novadesk.primeos"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.novadesk.primeos"
        minSdk = 23
        targetSdk = 30
        versionCode = 100
        versionName = "1.0.0"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_1_8
        targetCompatibility = JavaVersion.VERSION_1_8
    }
}
