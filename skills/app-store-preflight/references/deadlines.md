# Dated requirements (re-check every year)

Last reviewed: 2026-11-27. Thresholds used by the scanner live in `rules/rules.json → thresholds`; update both together.

## Apple

| Since | Requirement | Scanner |
|---|---|---|
| 2024-05-01 | Required-reason APIs must be declared in privacy manifests (app and SDKs) | IOS-PRIV-001/002 |
| 2025-11-13 | Guideline 5.1.2(i) names third-party AI: disclose and get explicit permission before sharing personal data | X-AI-001 |
| 2026-01-31 | New age-rating questionnaire (13+/16+/18+) must be answered or updates are blocked | manual |
| 2026-04-28 | Uploads must be built with Xcode 26+ and the iOS/iPadOS 26 SDK | IOS-SDK-001 (`apple_min_xcode_major`) |
| 2026-11-16 | New age-rating content descriptors (e.g. shared location) in App Store Connect | manual |

Where to check: developer.apple.com/news/upcoming-requirements and the App Review Guidelines change log.

## Google Play

| Date | Requirement | Scanner |
|---|---|---|
| 2025-11-01 | 16 KB page-size support for new apps/updates targeting Android 15+ | AND-SDK-002 |
| 2026-08-31 | New apps and updates must target API 36 (extension to 2026-11-01 on request) | AND-SDK-001 (`android_min_target_sdk`) |
| 2026-08-31 | Play Billing Library 7 no longer accepted for new apps/updates (extension to 2026-11-01) | AND-BILL-001 (`play_billing_min_major`) |
| 2026 (Apr/Jul announcements) | Contacts Permissions policy (Contact Picker), location button guidance, third-party AI in User Data policy | AND-PERM-004/005, X-AI-001 |
| 2027-01-27 | Geofencing removed as an allowed foreground-service use; READ_CALL_LOG no longer allowed for phone-call verification; Contacts policy deadline per the Policy Deadlines page | AND-FGS-001, AND-PERM-001/004 |
| ~2027-08-31 | Expected next yearly bump (target API 37, Billing Library 8 → 9) — confirm when announced | update thresholds |

Where to check: Play Console Help → "Policy deadlines", developer.android.com/google/play/requirements/target-sdk, Play Billing deprecation FAQ.

## Expo / React Native

| Expo SDK | RN | targetSdk | iOS build |
|---|---|---|---|
| 52 | 0.76 | ≤ 35 | Xcode 16 by default (fails Apple minimum) |
| 53 | 0.79 | 35 | Xcode 16 by default (can opt in to an Xcode 26 EAS image) |
| 54 | 0.81 | 36 | Xcode 26 default on EAS |
| 55+ | 0.83+ | 36 | Xcode 26 |

The scanner treats Expo SDK < 54 as blocked (`expo_min_sdk`).
