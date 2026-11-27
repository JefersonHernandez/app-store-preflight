# Expo / React Native notes

## Static vs. evaluated config

- `app.json` is read directly.
- `app.config.js/ts` is code. The scanner reads it statically (regex) by default; use `--expo-config` to run `npx expo config --type introspect` (needs `node_modules`). For white-label apps, export the brand's env vars first so the right brand is evaluated.
- Without `ios/` and `android/`, native findings are estimates. For the definitive pass: copy the project, run `npx expo prebuild --clean`, and scan the copy.

## Purpose strings (iOS)

Config plugins write a generic default ("Allow $(PRODUCT_NAME) to access your camera") when you do not pass the option. Set them explicitly:

```json
["expo-camera", { "cameraPermission": "Used to take progress photos so you can compare them over time.", "microphonePermission": false }],
["expo-image-picker", { "photosPermission": "Lets you choose a profile or progress photo from your library." }],
["expo-location", { "locationWhenInUsePermission": "Shows gyms near you and the distance to your next class." }]
```

Pass `false` to options you do not need (e.g. microphone) so the key is not added. Localize strings with `locales` in app config.

## Android permissions

Libraries merge their own permissions, and the prebuild template adds `SYSTEM_ALERT_WINDOW` (only needed for the dev menu in debug builds). Remove what you do not need:

```json
"android": {
  "blockedPermissions": [
    "android.permission.READ_MEDIA_IMAGES",
    "android.permission.READ_MEDIA_VIDEO",
    "android.permission.RECORD_AUDIO",
    "android.permission.ACCESS_BACKGROUND_LOCATION",
    "android.permission.SYSTEM_ALERT_WINDOW",
    "com.google.android.gms.permission.AD_ID"
  ]
}
```

Check the real result with `npx expo prebuild` + `android/app/src/main/AndroidManifest.xml`, or the merged manifest of a release build.

## Privacy manifest (iOS)

```json
"ios": {
  "privacyManifests": {
    "NSPrivacyAccessedAPITypes": [
      { "NSPrivacyAccessedAPIType": "NSPrivacyAccessedAPICategoryUserDefaults", "NSPrivacyAccessedAPITypeReasons": ["CA92.1"] },
      { "NSPrivacyAccessedAPIType": "NSPrivacyAccessedAPICategoryFileTimestamp", "NSPrivacyAccessedAPITypeReasons": ["C617.1"] },
      { "NSPrivacyAccessedAPIType": "NSPrivacyAccessedAPICategorySystemBootTime", "NSPrivacyAccessedAPITypeReasons": ["35F9.1"] },
      { "NSPrivacyAccessedAPIType": "NSPrivacyAccessedAPICategoryDiskSpace", "NSPrivacyAccessedAPITypeReasons": ["E174.1"] }
    ]
  }
}
```

Confirm reason codes against Apple's current list for what each SDK actually does.

## Export compliance

`"ios": { "config": { "usesNonExemptEncryption": false } }` when the app only uses HTTPS and OS crypto.

## Secrets

`EXPO_PUBLIC_*` variables are inlined into the JavaScript bundle. Never put secret keys (AI providers, Stripe secret, Supabase service_role) there; call them from your backend.

## White-label (one codebase, many apps)

- Scan each brand: `APP_VARIANT=<brand> python3 scripts/preflight.py . --expo-config`.
- Each brand should be published from the client's own developer account (Apple 4.2.6) with its own name, icon, screenshots and description to avoid 4.3 spam / Play repetitive-content rejections.
- Keep per-brand purpose strings and privacy-policy URLs in the brand config so they cannot drift.
