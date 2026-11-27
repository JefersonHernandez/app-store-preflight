# Pre-submission report — BLOCKED

- **Project:** `tests/fixtures/rn-bare-bad`
- **Stack:** React Native
- **Expo SDK:** — · **React Native:** 0.73.6
- **Platforms:** android, ios · **Rules as of:** 2026-11-27
- **Findings:** 6 critical · 7 high · 6 medium · 2 low · 0 info

## Fix plan

| # | Severity | Rule | Issue | Platforms |
|---|---|---|---|---|
| 1 | critical | AND-BILL-001 | Play Billing Library version no longer accepted | android |
| 2 | critical | AND-HC-001 | Health Connect permissions without the permissions-rationale activity | android |
| 3 | critical | AND-MAN-001 | android:debuggable="true" in the main manifest | android |
| 4 | critical | AND-PERM-001 | SMS / Call Log permission (default-handler only) | android |
| 5 | critical | AND-SDK-001 | targetSdk below the Google Play minimum | android |
| 6 | critical | IOS-PRIV-001 | Required-reason API used but not declared in a privacy manifest | ios |
| 7 | high | AND-FGS-001 | Foreground service without a typed FOREGROUND_SERVICE_* permission | android |
| 8 | high | AND-MAN-003 | Component with intent-filter but no android:exported | android |
| 9 | high | AND-SDK-002 | React Native version without 16 KB page size support | android |
| 10 | high | AND-SIGN-001 | Release build type signed with the debug keystore | android |
| 11 | high | IOS-IAP-002 | In-app purchases without a visible 'Restore purchases' path | ios/android |
| 12 | high | IOS-PERM-002 | Purpose string is generic, a template default, or too short | ios |
| 13 | high | IOS-PRIV-002 | React Native / Expo app without an app-level privacy manifest | ios |
| 14 | medium | AND-MAN-002 | Cleartext traffic allowed globally | android |
| 15 | medium | AND-PERM-006 | Advertising ID permission present | android |
| 16 | medium | AND-PERM-007 | Legacy storage permissions without maxSdkVersion | android |
| 17 | medium | IOS-ATS-001 | App Transport Security disabled globally (NSAllowsArbitraryLoads) | ios |
| 18 | medium | IOS-IAP-003 | Subscription paywall without Terms of Use / EULA link | ios/android |
| 19 | medium | IOS-PERM-003 | Background mode declared without matching functionality | ios |
| 20 | low | AND-MAN-004 | android:allowBackup="true" without backup rules | android |
| 21 | low | IOS-ENC-001 | Export compliance key not set (ITSAppUsesNonExemptEncryption) | ios |

## Details

### 1. [CRITICAL] AND-BILL-001 — Play Billing Library version no longer accepted

- `android/app/build.gradle: billing 6.x < 8`

**Why:** Play Console blocks uploads built against a deprecated Billing Library major.

**Fix:** Upgrade com.android.billingclient:billing to the supported major (8+), or upgrade react-native-iap / RevenueCat to a release that bundles it.

**Reference:** Play Billing Library deprecation (v7 last accepted 2026-08-31, extension to 2026-11-01)

### 2. [CRITICAL] AND-HC-001 — Health Connect permissions without the permissions-rationale activity

- `1 Health Connect permissions, e.g. android.permission.health.READ_STEPS`
- `no activity handling androidx.health.ACTION_SHOW_PERMISSIONS_RATIONALE`
- `no activity-alias for android.intent.action.VIEW_PERMISSION_USAGE (Android 14+)`

**Why:** Health Connect will not grant permissions unless the app exposes the ACTION_SHOW_PERMISSIONS_RATIONALE activity (and the VIEW_PERMISSION_USAGE alias on Android 14+), and Play requires the Health apps declaration.

**Fix:** Add the rationale activity and activity-alias (Expo: the react-native-health-connect / expo-health-connect config plugin), link the privacy policy, and fill the Health apps declaration with a justification per data type.

**Reference:** Health Connect: declare access / privacy policy intent; Google Play Health apps policy

### 3. [CRITICAL] AND-MAN-001 — android:debuggable="true" in the main manifest

- `android/app/src/main/AndroidManifest.xml`

**Why:** Play Console rejects debuggable bundles, and they expose the app to runtime inspection.

**Fix:** Remove the attribute; Gradle sets it per build type.

**Reference:** Google Play: debuggable APKs are rejected

### 4. [CRITICAL] AND-PERM-001 — SMS / Call Log permission (default-handler only)

- `READ_SMS (android/app/src/main/AndroidManifest.xml)`

**Why:** Only default SMS/phone/assistant handlers or approved exceptions may request these. READ_CALL_LOG is no longer allowed for phone-call account verification (2027-01-27).

**Fix:** Remove the permission (Expo: android.blockedPermissions). For OTP use SMS Retriever / SMS User Consent API.

**Reference:** Google Play SMS and Call Log Permissions policy

### 5. [CRITICAL] AND-SDK-001 — targetSdk below the Google Play minimum

- `targetSdk 34 (android/build.gradle) < 36`

**Why:** Play Console blocks new apps and updates whose targetSdk is below the current requirement.

**Fix:** Raise targetSdkVersion (Expo: SDK 54+ targets 36, or expo-build-properties android.targetSdkVersion: 36) and test Android 16 behaviour changes (edge-to-edge, predictive back).

**Reference:** Google Play target API level requirement (API 36 for new apps and updates since 2026-08-31)

### 6. [CRITICAL] IOS-PRIV-001 — Required-reason API used but not declared in a privacy manifest

- `UserDefaults not declared — ios/MyApp/AppDelegate.swift:3: func launched() { let d = UserDefaults.standard; let t = ProcessInfo.processInfo.systemUptime; print(d, t) }`
- `SystemBootTime not declared — ios/MyApp/AppDelegate.swift:3: func launched() { let d = UserDefaults.standard; let t = ProcessInfo.processInfo.systemUptime; print(d, t) }`

**Why:** App Store Connect rejects uploads (ITMS-91053) when code or bundled SDKs call required-reason APIs without a matching NSPrivacyAccessedAPITypes entry.

**Fix:** Add the category with an approved reason code to PrivacyInfo.xcprivacy (bare) or expo.ios.privacyManifests.NSPrivacyAccessedAPITypes (Expo), then rebuild.

**Reference:** Apple: Privacy manifest files / Describing use of required reason API (enforced since 2024-05-01)

### 7. [HIGH] AND-FGS-001 — Foreground service without a typed FOREGROUND_SERVICE_* permission

- `FOREGROUND_SERVICE (android/app/src/main/AndroidManifest.xml) without FOREGROUND_SERVICE_<TYPE>`

**Why:** Apps targeting API 34+ must declare a foregroundServiceType and its matching permission, and justify each type in Play Console (with a video).

**Fix:** Add android:foregroundServiceType to each service and the matching FOREGROUND_SERVICE_<TYPE> permission; complete the Foreground service permissions declaration in Play Console. Geofencing is being removed as an allowed use (deadline 2027-01-27) — use the Geofence API instead.

**Reference:** Android 14 foreground service types; Play Console foreground service declaration

### 8. [HIGH] AND-MAN-003 — Component with intent-filter but no android:exported

- `android/app/src/main/AndroidManifest.xml: <activity .MainActivity>`

**Why:** Apps targeting API 31+ fail to install, and the upload is rejected, if an activity/service/receiver with an intent-filter lacks android:exported.

**Fix:** Set android:exported explicitly on every component that has an intent-filter.

**Reference:** Android 12+ requirement

### 9. [HIGH] AND-SDK-002 — React Native version without 16 KB page size support

- `react-native 0.73.6 < 0.77`

**Why:** New apps and updates that target Android 15+ must ship native libraries aligned for 16 KB pages.

**Fix:** Upgrade to React Native 0.77+ (Expo SDK 53+) and check every native dependency; verify in Play Console > App bundle explorer.

**Reference:** Google Play 16 KB page size requirement (since 2025-11-01 for apps targeting Android 15+)

### 10. [HIGH] AND-SIGN-001 — Release build type signed with the debug keystore

- `android/app/build.gradle: release uses signingConfigs.debug`

**Why:** The React Native template signs release builds with the debug key; Play rejects bundles signed in debug mode.

**Fix:** Create a release/upload keystore and a release signingConfig (or let EAS manage credentials).

**Reference:** Google Play: app signing

### 11. [HIGH] IOS-IAP-002 — In-app purchases without a visible 'Restore purchases' path

- `IAP: react-native-iap`
- `no restorePurchases/getAvailablePurchases call or 'Restore purchases' text found`

**Why:** Apps with restorable purchases or subscriptions must offer a restore mechanism; it is a very common rejection.

**Fix:** Add a 'Restore purchases' button on the paywall and in settings that calls restorePurchases()/getAvailablePurchases().

**Reference:** App Review Guideline 3.1.1 (restore mechanism)

### 12. [HIGH] IOS-PERM-002 — Purpose string is generic, a template default, or too short

- `NSCameraUsageDescription = "$(PRODUCT_NAME) needs camera access" (ios/MyApp/Info.plist)`

**Why:** App Review rejects strings like 'Allow $(PRODUCT_NAME) to access your camera' because they do not say why the data is needed or how it is used.

**Fix:** Rewrite as: what the feature does + why it needs the resource + example. E.g. 'Used to take your progress photos so you can compare them over time.' Localize it if the app is localized.

**Reference:** App Review Guideline 5.1.1(i)/(ii) — purpose strings must explain the use

### 13. [HIGH] IOS-PRIV-002 — React Native / Expo app without an app-level privacy manifest

- `no PrivacyInfo.xcprivacy under ios/ and no expo.ios.privacyManifests`

**Why:** React Native core uses UserDefaults, file timestamps and system boot time. Without an app-level manifest those categories are usually undeclared.

**Fix:** Bare RN: keep ios/<App>/PrivacyInfo.xcprivacy (RN >= 0.74 template) and include it in the target. Expo: set expo.ios.privacyManifests with NSPrivacyAccessedAPICategoryUserDefaults (CA92.1), FileTimestamp (C617.1 / 0A2A.1), SystemBootTime (35F9.1) and any other category your SDKs need.

**Reference:** Apple: Privacy manifest files

### 14. [MEDIUM] AND-MAN-002 — Cleartext traffic allowed globally

- `android/app/src/main/AndroidManifest.xml: usesCleartextTraffic="true"`

**Why:** usesCleartextTraffic=true allows HTTP for every domain and contradicts 'data is encrypted in transit' in Data safety.

**Fix:** Remove it and use a network_security_config with domain-specific exceptions only for development hosts.

**Reference:** Android network security config; Play Data safety (encryption in transit)

### 15. [MEDIUM] AND-PERM-006 — Advertising ID permission present

- `com.google.android.gms.permission.AD_ID (android/app/src/main/AndroidManifest.xml)`

**Why:** AD_ID (often added by Firebase Analytics or ad SDKs) requires the Advertising ID declaration and matching Data safety answers; apps for children must not send it.

**Fix:** Complete Play Console > App content > Advertising ID, or remove it with tools:node="remove" / Expo android.blockedPermissions if you do not use it.

**Reference:** Google Play Advertising ID declaration; Families policy

### 16. [MEDIUM] AND-PERM-007 — Legacy storage permissions without maxSdkVersion

- `android/app/src/main/AndroidManifest.xml: android.permission.WRITE_EXTERNAL_STORAGE`

**Why:** READ/WRITE_EXTERNAL_STORAGE do nothing on modern Android but still show in the listing and raise reviewer questions.

**Fix:** Add android:maxSdkVersion="32" (read) / "28" (write) or remove them.

**Reference:** Android scoped storage

### 17. [MEDIUM] IOS-ATS-001 — App Transport Security disabled globally (NSAllowsArbitraryLoads)

- `NSAllowsArbitraryLoads = true (ios/MyApp/Info.plist)`

**Why:** Global ATS exceptions weaken security; App Review can ask for justification.

**Fix:** Remove NSAllowsArbitraryLoads and use per-domain NSExceptionDomains only where unavoidable; serve everything over HTTPS.

**Reference:** App Review Guideline 2.5 / Apple ATS documentation

### 18. [MEDIUM] IOS-IAP-003 — Subscription paywall without Terms of Use / EULA link

- `no Terms of Use / EULA reference found in app sources`

**Why:** Auto-renewable subscriptions need the price, period, what is included, and functional links to the Terms of Use (EULA) and Privacy Policy, both in the app and in the store metadata.

**Fix:** Show price/period clearly on the paywall and add links to Terms of Use and Privacy Policy; add the EULA link to the App Store description or the custom EULA field.

**Reference:** App Review Guideline 3.1.2(c); Google Play Subscriptions policy

### 19. [MEDIUM] IOS-PERM-003 — Background mode declared without matching functionality

- `UIBackgroundModes contains 'audio' (ios/MyApp/Info.plist) but no audio playback library found`

**Why:** Background audio, location or VoIP modes must be used for their intended purpose; reviewers reject apps that declare them without visible use.

**Fix:** Remove unused UIBackgroundModes entries (Expo: ios.infoPlist.UIBackgroundModes or plugin flags) or explain the feature in the review notes.

**Reference:** App Review Guideline 2.5.4

### 20. [LOW] AND-MAN-004 — android:allowBackup="true" without backup rules

- `android/app/src/main/AndroidManifest.xml`

**Why:** Tokens and personal data in app storage get copied to cloud backups and device transfers.

**Fix:** Set allowBackup=false or add dataExtractionRules/fullBackupContent that exclude secrets.

**Reference:** Android data backup

### 21. [LOW] IOS-ENC-001 — Export compliance key not set (ITSAppUsesNonExemptEncryption)

- `ITSAppUsesNonExemptEncryption not set`

**Why:** Without it, every build waits for the export-compliance question in App Store Connect, which blocks TestFlight and automated submissions.

**Fix:** Set ITSAppUsesNonExemptEncryption=false if the app only uses HTTPS/standard OS crypto (Expo: ios.config.usesNonExemptEncryption: false).

**Reference:** App Store Connect export compliance

## Declaration hints (App Privacy / Data safety)

| SDK | What to declare |
|---|---|
| `react-native-iap` | Purchase history — App functionality |

## Manual checks

- [ ] Demo account works, never expires, has realistic data, and is entered in App Review Information / Play App access.
- [ ] Backend, CMS and third-party services are up and production-configured during review (no staging URLs).
- [ ] App Privacy (Apple) and Data safety (Play) answers match what the app and every SDK actually collect — see 'Declaration hints'.
- [ ] Privacy policy URL in the listing is public, loads, and matches the in-app link.
- [ ] Screenshots show the real current UI (no other-platform devices, no fake features); name, subtitle and keywords have no competitor names.
- [ ] Age rating questionnaires answered (Apple: new 13+/16+/18+ questions and descriptors; Play: IARC).
- [ ] Support URL / contact email work; EU trader status provided if distributed in the EU (DSA).
- [ ] Version and build number / versionCode incremented; release notes written.
- [ ] Play Console foreground-service declaration filled for each type, with a video of the user-visible task.
- [ ] Health data not used for ads/marketing or stored in iCloud; medical disclaimers shown; Play Health apps declaration filled per data type.
- [ ] IAP products/subscriptions are 'Ready to Submit' and attached to this version; paywall shows price, period, trial terms, Restore, Terms and Privacy links.
- [ ] Sandbox / license-tester purchase tested end to end, including restore on a fresh install.

**Verdict: BLOCKED**

