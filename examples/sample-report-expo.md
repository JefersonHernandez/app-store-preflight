# Pre-submission report — BLOCKED

- **Project:** `tests/fixtures/expo-bad`
- **Stack:** Expo (managed — no ios/ or android/ folders; native results are estimates)
- **Expo SDK:** 52.0.11 · **React Native:** 0.76.3
- **Platforms:** android, ios · **Rules as of:** 2026-11-27
- **Findings:** 5 critical · 12 high · 5 medium · 3 low · 1 info

## Fix plan

| # | Severity | Rule | Issue | Platforms |
|---|---|---|---|---|
| 1 | critical | AND-PERM-001 | SMS / Call Log permission (default-handler only) | android |
| 2 | critical | AND-SDK-001 | targetSdk below the Google Play minimum | android |
| 3 | critical | IOS-SDK-001 | Build toolchain older than the App Store minimum (Xcode 26 / iOS 26 SDK) | ios |
| 4 | critical | X-EXPO-001 | Expo SDK too old for current store toolchain requirements | ios/android |
| 5 | critical | X-SEC-001 | Secret credential embedded in the app | ios/android |
| 6 | high | AND-PERM-003 | Broad photo/video access (READ_MEDIA_IMAGES / READ_MEDIA_VIDEO) | android |
| 7 | high | AND-PERM-004 | Broad contacts access (READ_CONTACTS) | android |
| 8 | high | AND-PERM-005 | Background location access | android/ios |
| 9 | high | AND-SDK-002 | React Native version without 16 KB page size support | android |
| 10 | high | IOS-AUTH-001 | Third-party social login without Sign in with Apple (or an equivalent private option) | ios |
| 11 | high | IOS-IAP-001 | External payment SDK without store in-app purchase | ios/android |
| 12 | high | IOS-PERM-002 | Purpose string is generic, a template default, or too short | ios |
| 13 | high | IOS-PRIV-003 | Tracking/ads SDK present without App Tracking Transparency | ios |
| 14 | high | X-ACCT-001 | Account creation without an in-app account deletion path | ios/android |
| 15 | high | X-AI-001 | Personal data may be sent to a third-party AI service without visible consent | ios/android |
| 16 | high | X-PRIV-001 | No privacy policy link found inside the app | ios/android |
| 17 | high | X-UGC-001 | User-generated content without report/block tools | ios/android |
| 18 | medium | IOS-PRIV-002 | React Native / Expo app without an app-level privacy manifest | ios |
| 19 | medium | X-META-001 | Placeholder or unfinished content in the app | ios/android |
| 20 | medium | X-META-002 | Mentions of Android / Google Play in user-facing strings | ios |
| 21 | medium | X-META-003 | App name looks like a test/beta build | ios/android |
| 22 | medium | X-SEC-002 | Hard-coded http:// endpoints | ios/android |
| 23 | low | IOS-ENC-001 | Export compliance key not set (ITSAppUsesNonExemptEncryption) | ios |
| 24 | low | X-A11Y-001 | Font scaling disabled | ios/android |
| 25 | low | X-A11Y-002 | Touchable elements without accessibility labels | ios/android |
| 26 | info | X-REVIEW-001 | Login required — reviewers need a working demo account | ios/android |

## Details

### 1. [CRITICAL] AND-PERM-001 — SMS / Call Log permission (default-handler only)

- `RECEIVE_SMS (app config: android.permissions)`

**Why:** Only default SMS/phone/assistant handlers or approved exceptions may request these. READ_CALL_LOG is no longer allowed for phone-call account verification (2027-01-27).

**Fix:** Remove the permission (Expo: android.blockedPermissions). For OTP use SMS Retriever / SMS User Consent API.

**Reference:** Google Play SMS and Call Log Permissions policy

### 2. [CRITICAL] AND-SDK-001 — targetSdk below the Google Play minimum

- `targetSdk 35 (Expo SDK 52 default (35 or lower)) < 36`

**Why:** Play Console blocks new apps and updates whose targetSdk is below the current requirement.

**Fix:** Raise targetSdkVersion (Expo: SDK 54+ targets 36, or expo-build-properties android.targetSdkVersion: 36) and test Android 16 behaviour changes (edge-to-edge, predictive back).

**Reference:** Google Play target API level requirement (API 36 for new apps and updates since 2026-08-31)

### 3. [CRITICAL] IOS-SDK-001 — Build toolchain older than the App Store minimum (Xcode 26 / iOS 26 SDK)

- `eas.json build.production.ios.image = macos-sonoma-14.6-xcode-16.1`

**Why:** Since 2026-04-28 uploads must be built with Xcode 26 or later using the iOS 26 SDK.

**Fix:** Upgrade the build image (eas.json ios.image, CI xcode-version) to Xcode 26+. Expo: SDK 54+ defaults to Xcode 26 on EAS.

**Reference:** Apple: SDK minimum requirements (since 2026-04-28)

### 4. [CRITICAL] X-EXPO-001 — Expo SDK too old for current store toolchain requirements

- `expo 52.0.11 < 54`

**Why:** Expo SDK < 54 targets Android API 35 or lower and is not built with Xcode 26 by default, so both stores block the upload.

**Fix:** Upgrade with npx expo install expo@latest --fix and check the SDK changelog for breaking changes.

**Reference:** Expo SDK 54+: Xcode 26 on EAS and Android API 36

### 5. [CRITICAL] X-SEC-001 — Secret credential embedded in the app

- `.env:1: OpenAI secret key (sk-proj-…)`
- `.env:1: EXPO_PUBLIC_OPENAI_API_KEY is inlined into the JS bundle`
- `eas.json build.production.env.EXPO_PUBLIC_STRIPE_SECRET is inlined into the JS bundle`

**Why:** Anything in the bundle can be extracted. Secret API keys (AI providers, Stripe secret, AWS, private keys) get abused and billed to you. EXPO_PUBLIC_* variables are inlined into the JS bundle.

**Fix:** Move the call behind your backend, rotate the key now, and keep only publishable/restricted keys in the client.

**Reference:** OWASP MASVS-STORAGE / MASVS-CRYPTO

### 6. [HIGH] AND-PERM-003 — Broad photo/video access (READ_MEDIA_IMAGES / READ_MEDIA_VIDEO)

- `READ_MEDIA_IMAGES (app config: android.permissions)`

**Why:** Only apps whose core purpose needs broad access (gallery, editor...) may keep these; everyone else must use the Android Photo Picker.

**Fix:** Use the system photo picker (expo-image-picker / react-native-image-picker use it) and block the permissions (Expo: android.blockedPermissions: ["android.permission.READ_MEDIA_IMAGES", "android.permission.READ_MEDIA_VIDEO"]).

**Reference:** Google Play Photo and Video Permissions policy

### 7. [HIGH] AND-PERM-004 — Broad contacts access (READ_CONTACTS)

- `READ_CONTACTS (app config: android.permissions)`

**Why:** Apps that do not need full, ongoing access to the contact list must use the Android Contact Picker or Sharesheet; broad access needs a declaration.

**Fix:** Switch invite/share flows to the Contact Picker or Sharesheet and drop READ_CONTACTS, or submit the declaration.

**Reference:** Google Play Contacts Permissions policy (announced 2026-04-15; see Policy Deadlines page)

### 8. [HIGH] AND-PERM-005 — Background location access

- `UIBackgroundModes contains 'location' (app config: expo-location isIosBackgroundLocationEnabled)`
- `ACCESS_BACKGROUND_LOCATION (expo-location isAndroidBackgroundLocationEnabled)`
- _Note:_ iOS: reviewers must be able to see the background-location feature.

**Why:** Background location needs a prominent in-app disclosure before the runtime prompt, a Play Console declaration with video, and a visible feature on iOS.

**Fix:** Prefer foreground-only location (Play now recommends the location button for one-time precise access). If background is core, add the disclosure screen and prepare the declaration video.

**Reference:** Google Play Location Permissions policy; App Review Guideline 5.1.1 / 2.5.4

### 9. [HIGH] AND-SDK-002 — React Native version without 16 KB page size support

- `react-native 0.76.3 < 0.77`

**Why:** New apps and updates that target Android 15+ must ship native libraries aligned for 16 KB pages.

**Fix:** Upgrade to React Native 0.77+ (Expo SDK 53+) and check every native dependency; verify in Play Console > App bundle explorer.

**Reference:** Google Play 16 KB page size requirement (since 2025-11-01 for apps targeting Android 15+)

### 10. [HIGH] IOS-AUTH-001 — Third-party social login without Sign in with Apple (or an equivalent private option)

- `social login: @react-native-google-signin/google-signin`

**Why:** Apps that offer a third-party login (Google, Facebook...) as the primary account must also offer a login option that limits data to name and email and allows hiding the email; Sign in with Apple is the usual way to satisfy it.

**Fix:** Add expo-apple-authentication / @invertase/react-native-apple-authentication / sign_in_with_apple with the same weight as the other buttons, or document why an exemption applies (company-only accounts, education, government ID...).

**Reference:** App Review Guideline 4.8 Login Services

### 11. [HIGH] IOS-IAP-001 — External payment SDK without store in-app purchase

- `payment SDKs: @stripe/stripe-react-native`
- `src/screens/Shop.tsx:2: export const buy = () => Linking.openURL('https://buy.stripe.com/test_123');`

**Why:** Digital content, subscriptions and premium features consumed in the app must use Apple IAP / Google Play Billing. Physical goods and real-world services (in-person classes, gym memberships) are exempt.

**Fix:** If you sell digital goods, add StoreKit/Play Billing (react-native-iap, expo-iap, RevenueCat). If only real-world services are sold, explain it in the review notes. US storefront external-link rules differ — check the current entitlement terms.

**Reference:** App Review Guideline 3.1.1 / 3.1.3; Google Play Payments policy

### 12. [HIGH] IOS-PERM-002 — Purpose string is generic, a template default, or too short

- `NSLocationWhenInUseUsageDescription = "Location needed" (app config: ios.infoPlist)`
- `NSCameraUsageDescription ← Expo default from expo-camera (no cameraPermission set)`
- `NSMicrophoneUsageDescription ← Expo default from expo-camera (no microphonePermission set)`
- `NSPhotoLibraryUsageDescription ← Expo default from expo-image-picker (no photosPermission set)`
- `NSLocationAlwaysAndWhenInUseUsageDescription ← expo-location plugin`
- _Note:_ Expo writes a generic 'Allow $(PRODUCT_NAME) to …' text when the plugin option is not set.

**Why:** App Review rejects strings like 'Allow $(PRODUCT_NAME) to access your camera' because they do not say why the data is needed or how it is used.

**Fix:** Rewrite as: what the feature does + why it needs the resource + example. E.g. 'Used to take your progress photos so you can compare them over time.' Localize it if the app is localized.

**Reference:** App Review Guideline 5.1.1(i)/(ii) — purpose strings must explain the use

### 13. [HIGH] IOS-PRIV-003 — Tracking/ads SDK present without App Tracking Transparency

- `tracking/ads SDKs: react-native-google-mobile-ads`
- `NSUserTrackingUsageDescription missing`
- `no ATT request found (expo-tracking-transparency / requestTrackingAuthorization)`

**Why:** Ad and attribution SDKs read the IDFA or fingerprint devices. Apple requires the ATT prompt and a NSUserTrackingUsageDescription before tracking, and the App Privacy label must say 'used to track'.

**Fix:** Add expo-tracking-transparency (or ATTrackingManager) with a clear NSUserTrackingUsageDescription and request permission before the SDK initialises; or configure the SDK in non-tracking mode and declare accordingly.

**Reference:** App Review Guideline 5.1.2; App Privacy details (tracking)

### 14. [HIGH] X-ACCT-001 — Account creation without an in-app account deletion path

- `src/screens/SignUp.tsx:4: const go = () => fetch('http://api.example.com/v1/register');`
- `src/screens/SignUp.tsx:6: <Text allowFontScaling={false}>Create an account</Text>`
- `no 'delete account' flow or API call found`

**Why:** Apps that let users create an account must let them start full account deletion inside the app; Play also needs a public web URL for deletion requests.

**Fix:** Add 'Delete account' in settings that deletes the account and its data (not just deactivates it), confirms the result, and add the web deletion URL in Play Console > Data safety.

**Reference:** App Review Guideline 5.1.1(v); Google Play User Data policy — account deletion (in app + web link)

### 15. [HIGH] X-AI-001 — Personal data may be sent to a third-party AI service without visible consent

- `AI SDKs: openai`
- `src/screens/Shop.tsx:4: export async function ask(q) { return fetch('https://api.openai.com/v1/chat/completions', { body: q }); }`
- `no AI consent/disclosure text found`

**Why:** Apple requires apps to say which personal data goes to which AI provider and to get explicit permission first; Play also requires in-app reporting of offensive AI output.

**Fix:** Before the first AI request, show a consent screen naming the provider and the data sent; store the choice; offer a non-AI path when declined; update the privacy policy; add a 'report this response' action for generated content.

**Reference:** App Review Guideline 5.1.2(i) (third-party AI, Nov 2025); Google Play User Data policy — third-party AI (Jul 2026); Google Play AI-Generated Content policy

### 16. [HIGH] X-PRIV-001 — No privacy policy link found inside the app

- `no privacy-policy link/text found in app sources`

**Why:** Both stores require a privacy policy URL in the listing and an easily accessible link inside the app.

**Fix:** Add a 'Privacy policy' link in settings and on sign-up screens that opens the same URL as in the store listing.

**Reference:** App Review Guideline 5.1.1(i); Google Play User Data policy

### 17. [HIGH] X-UGC-001 — User-generated content without report/block tools

- `UGC SDKs: stream-chat-expo`
- `no report/block action found`

**Why:** Apps with chat, posts or comments must filter objectionable content, let users report and block, act on reports, and publish contact information.

**Fix:** Add report and block actions, a moderation process, terms users must accept (EULA with zero tolerance), and a contact channel.

**Reference:** App Review Guideline 1.2; Google Play User Generated Content policy

### 18. [MEDIUM] IOS-PRIV-002 — React Native / Expo app without an app-level privacy manifest

- `expo.ios.privacyManifests not set`
- _Note:_ Managed Expo: after `npx expo prebuild`, confirm ios/<App>/PrivacyInfo.xcprivacy covers UserDefaults, FileTimestamp, SystemBootTime and DiskSpace, or declare them in app config.

**Why:** React Native core uses UserDefaults, file timestamps and system boot time. Without an app-level manifest those categories are usually undeclared.

**Fix:** Bare RN: keep ios/<App>/PrivacyInfo.xcprivacy (RN >= 0.74 template) and include it in the target. Expo: set expo.ios.privacyManifests with NSPrivacyAccessedAPICategoryUserDefaults (CA92.1), FileTimestamp (C617.1 / 0A2A.1), SystemBootTime (35F9.1) and any other category your SDKs need.

**Reference:** Apple: Privacy manifest files

### 19. [MEDIUM] X-META-001 — Placeholder or unfinished content in the app

- `src/screens/SignUp.tsx:7: <Text>Lorem ipsum dolor sit amet</Text>`

**Why:** Lorem ipsum, 'coming soon' screens or test labels are treated as an incomplete app.

**Fix:** Remove or hide unfinished features before submitting; replace placeholder copy.

**Reference:** App Review Guideline 2.1 / 2.3.3; Google Play Minimum Functionality

### 20. [MEDIUM] X-META-002 — Mentions of Android / Google Play in user-facing strings

- `src/screens/SignUp.tsx:8: <Text>Also available on Google Play for Android phones</Text>`

**Why:** Apple rejects apps that show other mobile platforms in the app or metadata; in shared RN code these strings often leak into the iOS build.

**Fix:** Gate the text with Platform.OS or use neutral wording ('the app store').

**Reference:** App Review Guideline 2.3.10

### 21. [MEDIUM] X-META-003 — App name looks like a test/beta build

- `app name: Fitmewise Beta`

**Why:** Beta, demo or test builds belong in TestFlight / testing tracks, not in production review.

**Fix:** Use the production display name for store builds.

**Reference:** App Review Guideline 2.2; Google Play Metadata policy

### 22. [MEDIUM] X-SEC-002 — Hard-coded http:// endpoints

- `src/screens/SignUp.tsx:4: const go = () => fetch('http://api.example.com/v1/register');`

**Why:** Cleartext requests are blocked by default on both platforms and contradict the 'encrypted in transit' declaration.

**Fix:** Use https:// endpoints; keep http only for local development hosts behind __DEV__.

**Reference:** Apple ATS; Android cleartext policy; Data safety 'encrypted in transit'

### 23. [LOW] IOS-ENC-001 — Export compliance key not set (ITSAppUsesNonExemptEncryption)

- `ITSAppUsesNonExemptEncryption not set`

**Why:** Without it, every build waits for the export-compliance question in App Store Connect, which blocks TestFlight and automated submissions.

**Fix:** Set ITSAppUsesNonExemptEncryption=false if the app only uses HTTPS/standard OS crypto (Expo: ios.config.usesNonExemptEncryption: false).

**Reference:** App Store Connect export compliance

### 24. [LOW] X-A11Y-001 — Font scaling disabled

- `src/screens/SignUp.tsx:6: <Text allowFontScaling={false}>Create an account</Text>`

**Why:** allowFontScaling={false} blocks Dynamic Type / font size settings, so you cannot claim 'Larger Text' support.

**Fix:** Allow scaling and cap it with maxFontSizeMultiplier where layouts break.

**Reference:** Apple Accessibility Nutrition Labels (Larger Text); Android accessibility

### 25. [LOW] X-A11Y-002 — Touchable elements without accessibility labels

- `5 of 6 touchables have no accessibilityLabel`
- `src/screens/SignUp.tsx:9: <Pressable>`
- `src/screens/SignUp.tsx:10: <Pressable>`
- `src/screens/SignUp.tsx:11: <Pressable>`

**Why:** Icon-only buttons without accessibilityLabel are announced as 'button' by VoiceOver/TalkBack.

**Fix:** Add accessibilityLabel and accessibilityRole to icon-only touchables; test with VoiceOver and TalkBack.

**Reference:** Apple Accessibility Nutrition Labels (VoiceOver); Android TalkBack

### 26. [INFO] X-REVIEW-001 — Login required — reviewers need a working demo account

- `src/screens/Shop.tsx:3: export const login = () => signInWithGoogle();`

**Why:** The top cause of 'Information Needed' / 2.1 rejections is a missing or broken demo account, or a backend that is down during review.

**Fix:** Put a non-expiring demo account with sample data in App Review Information and Play Console > App access; keep the backend up during review; describe any hardware, region or QR prerequisites.

**Reference:** App Review Guideline 2.1 (demo account); Google Play App access declaration

## Declaration hints (App Privacy / Data safety)

| SDK | What to declare |
|---|---|
| `@react-native-firebase/analytics` | Analytics: App interactions, Device or other IDs (app-instance ID); Advertising ID on Android unless disabled |
| `@sentry/react-native` | Crash logs, Diagnostics; User IDs/Email if you call setUser() |
| `@stripe/stripe-react-native` | Payment info collected and processed by Stripe — declare as collected; Purchase history |
| `expo-camera` | Photos or videos (if stored or uploaded); Audio if recording |
| `expo-image-picker` | Photos or videos (if uploaded) |
| `expo-location` | Precise and/or Approximate location (purpose: App functionality) |
| `react-native-google-mobile-ads` | Device or other IDs, Advertising data, Coarse location — Third-party advertising / Tracking |
| `openai` | User content / any personal data sent in prompts — shared with the AI provider |

## Manual checks

- [ ] Demo account works, never expires, has realistic data, and is entered in App Review Information / Play App access.
- [ ] Backend, CMS and third-party services are up and production-configured during review (no staging URLs).
- [ ] App Privacy (Apple) and Data safety (Play) answers match what the app and every SDK actually collect — see 'Declaration hints'.
- [ ] Privacy policy URL in the listing is public, loads, and matches the in-app link.
- [ ] Screenshots show the real current UI (no other-platform devices, no fake features); name, subtitle and keywords have no competitor names.
- [ ] Age rating questionnaires answered (Apple: new 13+/16+/18+ questions and descriptors; Play: IARC).
- [ ] Support URL / contact email work; EU trader status provided if distributed in the EU (DSA).
- [ ] Version and build number / versionCode incremented; release notes written.
- [ ] AI consent screen appears before the first request and names the provider; AI output can be reported; privacy policy lists AI providers.
- [ ] If your backend calls an AI provider on the user's behalf, the same disclosure applies even though the app has no AI SDK.
- [ ] Prominent disclosure screen before the system prompt; Play location declaration with demo video; iOS review notes explain the background use.
- [ ] Confirm every item sold outside IAP is a physical good or real-world service (e.g. in-person classes); explain it in the review notes.
- [ ] Location purpose strings explain the feature; app works (degraded) if location is denied.
- [ ] Login-gated content is reachable with the demo account; if login uses SMS/OTP, give reviewers a bypass number or code.
- [ ] Account deletion deletes the data (not just deactivates), works with the demo account, and Play has the web deletion URL.
- [ ] ATT prompt appears before any tracking SDK starts; App Privacy marks the data as 'used to track you'.
- [ ] Report and block work and are visible; moderation process and response time documented; EULA accepted at sign-up.

**Verdict: BLOCKED**

