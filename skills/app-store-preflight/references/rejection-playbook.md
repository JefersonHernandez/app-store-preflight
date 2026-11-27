# Rejection playbook

Map the guideline or policy named in the rejection to the likely cause, the fix, and a reply. Always confirm the cause in the code or metadata before replying.

## Apple (App Review)

| Guideline | Usual cause | Fix | Related rules |
|---|---|---|---|
| 2.1 Information Needed | Demo account missing/broken, backend down, feature hard to find | Working credentials + steps in review notes; keep backend up | X-REVIEW-001 |
| 2.1 App Completeness | Crash on launch or on a permission prompt, placeholder content, broken links | Test the release build on a clean device; remove placeholders | IOS-PERM-001, X-META-001 |
| 2.3.3 / 2.3.10 | Screenshots not showing the app; Android/Google Play mentioned | Retake screenshots; gate other-platform text | X-META-002 |
| 2.5.4 | Background mode declared without visible use | Remove the mode or explain/show the feature | IOS-PERM-003 |
| 3.1.1 | Digital goods sold outside IAP; no restore | Move to IAP or prove real-world service; add Restore | IOS-IAP-001, IOS-IAP-002 |
| 3.1.2 | Subscription info incomplete | Price/period/terms on paywall; EULA + privacy links in app and metadata | IOS-IAP-003 |
| 4.2 / 4.2.6 | Thin web wrapper; app from a template service submitted by the vendor | Native value; submit from the client's own account | X-WL-001 |
| 4.3(a) | Near-duplicate apps (spam) | Distinct content and listings, or merge into one app | X-WL-001 |
| 4.8 | Third-party login without an equivalent private login option | Add Sign in with Apple | IOS-AUTH-001 |
| 5.1.1(i) | Privacy policy missing or incomplete; purpose strings vague | Policy link in app and listing; rewrite strings | X-PRIV-001, IOS-PERM-002 |
| 5.1.1(v) | No in-app account deletion | Add deletion that removes the account and data | X-ACCT-001 |
| 5.1.2 | Tracking without ATT; data shared without permission | ATT prompt; consent flows | IOS-PRIV-003 |
| 5.1.2(i) | Personal data sent to third-party AI without disclosure and permission | Consent screen naming provider and data; privacy policy update | X-AI-001 |
| 5.1.3 | Health data misuse or missing purpose strings | Purpose strings; no ads/iCloud for health data | IOS-HEALTH-001 |
| ITMS-91053 (upload email) | Required-reason API without privacy-manifest entry | Declare categories with reason codes | IOS-PRIV-001/002 |
| ITMS-90683 (upload email) | Missing purpose string for an API in the binary | Add the Info.plist key | IOS-PERM-001 |

### Reply template (Resolution Center)

> Hello App Review team,
> Thank you for the feedback on guideline **{guideline}**. We have **{what changed}** in build **{version (build)}**.
> To verify: **{steps}** using the demo account **{user}** / **{password}**.
> {Optional: why the feature complies — e.g. "Memberships sold in the app are for in-person gym access, a real-world service under 3.1.3(e)."}
> Best regards, {name}

Reply in Resolution Center first. Appeal to the App Review Board only if you believe the decision is wrong after replying, once per rejection.

## Google Play

| Policy / email | Usual cause | Fix | Related rules |
|---|---|---|---|
| Target API level | targetSdk below the yearly minimum | Raise targetSdk; request extension if eligible | AND-SDK-001 |
| Billing Library deprecation | Old com.android.billingclient | Upgrade to the supported major | AND-BILL-001 |
| 16 KB page size | Native libs not 16 KB aligned | Upgrade RN/Flutter/NDK libs | AND-SDK-002 |
| Permissions and APIs that access sensitive information | Restricted permission without declaration | Remove or declare with video | AND-PERM-001…005 |
| Photo and Video Permissions | READ_MEDIA_* without core need | Photo picker; block permissions | AND-PERM-003 |
| Location Permissions | Background location without disclosure/declaration | Prominent disclosure; declaration video; or foreground only | AND-PERM-005 |
| Foreground service | Missing type or declaration | Types + Play Console declaration | AND-FGS-001 |
| User Data / Data safety mismatch | SDK collects data not declared | Update Data safety from "Declaration hints" | X-SEC-002, hints |
| Account deletion | No in-app path or web URL | Add both | X-ACCT-001 |
| Health apps / Health Connect | Missing declaration or rationale activity | Fill declaration; add rationale activity | AND-HC-001 |
| User Generated Content | No reporting/blocking/moderation | Add tools and moderation | X-UGC-001 |
| AI-Generated Content | No way to report offensive AI output | Add in-app reporting | X-AI-001 |
| Spam / Repetitive content | Many near-identical apps | Differentiate or consolidate | X-WL-001 |
| Broken functionality / App access | Reviewer could not log in | Credentials in App access | X-REVIEW-001 |

Fix the issue, upload a new build to the same track, then use the "appeal" link only if you disagree. Repeated rejections for the same issue can lead to account-level penalties, so make sure the fix is complete before resubmitting.
