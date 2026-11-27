# Manual checklist (store side)

Things a code scan cannot verify. Mark each item ✅ done, ❌ open, or N/A.

## Both stores

- [ ] **Demo account** — non-expiring, with realistic data, reaches every gated feature. If login is by SMS/OTP, magic link or invitation only, give reviewers a fixed code or a bypass number.
- [ ] **Backend up** — production endpoints, no maintenance window during review, feature flags on for the reviewer account.
- [ ] **Privacy policy** — public URL, loads without login, lists data collected, purposes, third parties (including AI providers), retention, and how to delete data. Same URL in the listing and in the app.
- [ ] **Account deletion** — in-app path starts real deletion (not deactivation); Play also needs a public web URL where users can request deletion without reinstalling.
- [ ] **Data declarations** — App Privacy (Apple) and Data safety (Play) cover every SDK in "Declaration hints" and every field the backend stores. "Data is encrypted in transit" only if there are no http:// calls.
- [ ] **Metadata** — no prices in screenshots or descriptions that may change, no competitor or other-platform names, no "beta"/"test", no claims the app cannot show.
- [ ] **Screenshots** — real current UI, right device sizes, no misleading content.
- [ ] **Age rating** — Apple questionnaire with the new 13+/16+/18+ questions and content descriptors; Play IARC questionnaire answered for this version.
- [ ] **Contact info** — support URL and email work.
- [ ] **Versioning** — version and build number / versionCode bumped; release notes written.

## Apple (App Store Connect)

- [ ] App Review Information: contact, demo credentials, notes explaining non-obvious features (background modes, hardware, region locks, QR codes, external payments for real-world services).
- [ ] Export compliance answered or `ITSAppUsesNonExemptEncryption` set.
- [ ] In-app purchases and subscriptions are "Ready to Submit" and **attached to this version**; each has a review screenshot; subscription group display names and localizations filled.
- [ ] Paid Applications agreement active; tax and banking complete (otherwise IAP fails in review).
- [ ] Sign in with Apple configured on the Services ID / key if offered.
- [ ] EU distribution: trader status (Digital Services Act) provided.
- [ ] Accessibility Nutrition Labels (optional) only claim features you have tested with VoiceOver, Larger Text, etc.
- [ ] White-label/template apps: submitted from the **client's own** developer account (Guideline 4.2.6), with unique name, icon, screenshots and description (4.3).

## Google Play (Play Console → Policy → App content)

- [ ] **App access** — instructions + credentials for restricted parts.
- [ ] **Ads** declaration matches the SDKs.
- [ ] **Advertising ID** declaration (if `AD_ID` is in the merged manifest).
- [ ] **Data safety** form (and the CSV if you manage many apps) matches "Declaration hints".
- [ ] **Health apps** declaration — required for every app; fill the Health Connect questions if any `health.*` permission is used.
- [ ] **Sensitive permissions** declarations with demo videos: background location, foreground service types, exact alarm, contacts (broad access), photos/videos (broad access), SMS/Call log, QUERY_ALL_PACKAGES, accessibility.
- [ ] **Target audience** — if children are in the audience, Families policy (no AD_ID, certified ad SDKs only).
- [ ] **Financial features / Government / News** declarations if they apply.
- [ ] **Account deletion** URL in Data safety.
- [ ] Testing track requirements met for new personal developer accounts (closed test with testers for the required period before production access).
- [ ] Merged manifest checked in Android Studio (or `bundletool dump manifest`) — libraries can add permissions the app config does not show.

## Feature-specific

| Feature | Check |
|---|---|
| Subscriptions | Paywall shows price, period, trial length and what happens after; Restore button; Terms (EULA) and Privacy links; cancellation explained. |
| External payments | Only physical goods or real-world services; say so in review notes. |
| Health / fitness | No health data for ads or in iCloud; disclaimers for medical-like features; Health apps declaration (Play). |
| Third-party AI | Consent screen naming the provider and data before the first request; report button for AI output; privacy policy updated. |
| User-generated content | Report, block, moderation, EULA at sign-up, contact channel. |
| Background location | Prominent disclosure before the system dialog; feature visible to reviewers; Play declaration video. |
| Push notifications | Marketing pushes only with opt-in; app works if notifications are denied. |
| Kids | Families policy (Play), Kids category rules (Apple), no third-party analytics/ads that are not certified. |
