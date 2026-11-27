# app-store-preflight

Static pre-submission compliance scan for **App Store** and **Google Play**, plus an agent skill that turns the scan into a fix plan.

Works with **Expo / React Native**, **native iOS**, **native Android** and **Flutter**. Python 3.8+, standard library only, read-only, no network.

```bash
python3 skills/app-store-preflight/scripts/preflight.py /path/to/app
```

```
[CRITICAL] AND-SDK-001 — targetSdk below the Google Play minimum  (android)
    • targetSdk 34 (android/build.gradle) < 36
[HIGH] IOS-PERM-002 — Purpose string is generic, a template default, or too short  (ios)
    • NSCameraUsageDescription ← Expo default from expo-camera (no cameraPermission set)
...
BLOCKED.
```

## What it checks

| Area | Examples |
|---|---|
| Build requirements | Xcode 26 / iOS 26 SDK (EAS image, CI), Android targetSdk 36, Play Billing Library 8, 16 KB pages (RN ≥ 0.77), Expo SDK ≥ 54 |
| iOS privacy | Required-reason APIs vs. privacy manifests (app and, with `--deep`, dependencies), ATT for ads/attribution SDKs, tracking domains |
| Permissions | Missing or generic purpose strings (incl. Expo plugin defaults), unused background modes, Play restricted permissions (SMS/Call log, photos/videos, contacts, background location, exact alarms, full-screen intent, QUERY_ALL_PACKAGES…), foreground-service types, AD_ID, legacy storage |
| Health | HealthKit purpose strings, Health Connect permissions-rationale activity |
| Accounts & login | Sign-up without account deletion, social login without Sign in with Apple, demo-account reminder |
| Payments | External payments without IAP, missing Restore, missing Terms/EULA |
| AI | Third-party AI SDKs/endpoints without visible consent (Apple 5.1.2(i), Play User Data / AI-Generated Content) |
| Security | Secret keys in the app (OpenAI, Anthropic, Stripe secret, AWS, private keys, Supabase service_role, `EXPO_PUBLIC_*` secrets), http:// endpoints, debuggable, cleartext, exported components, debug-signed release, SafetyNet |
| Content | Placeholder text, Android/Google Play mentions in iOS builds, beta/test app names, UGC without report/block, white-label/template apps |
| Accessibility | Font scaling disabled, unlabeled touchables |

It also prints **Declaration hints** (what each SDK means for App Privacy / Data safety) and a **manual checklist** adapted to the features found, for the things a code scan cannot see (demo account, listings, console declarations).

Every rule lives in [`rules/rules.json`](skills/app-store-preflight/rules/rules.json) with severity, reason, fix and references. Yearly thresholds (target API, Xcode, Billing Library) are in `thresholds` so they can be bumped without code changes.

## Options

```
--platform ios|android|both   audit one store
--format text|md|json         report format (-o FILE to also write it)
--expo-config                 evaluate app.config.js/ts with `npx expo config` (needs node_modules)
--deep                        scan native iOS code of direct dependencies for required-reason APIs
--min-severity LEVEL          hide lower severities
--ignore RULE-ID              ignore a rule (also .preflightignore, one id per line, # comments)
--exclude-dir NAME            skip an extra directory name
--strict                      exit 1 on high findings
```

Exit codes: `0` CLEAR/REVIEW · `1` REVIEW with `--strict` · `2` BLOCKED · `3` not a mobile project.

### CI (GitHub Actions)

```yaml
- name: Store preflight
  run: python3 tools/app-store-preflight/scripts/preflight.py . --format md -o preflight.md --strict
```

### White-label projects

```bash
APP_VARIANT=brand-a python3 skills/app-store-preflight/scripts/preflight.py . --expo-config
APP_VARIANT=brand-b python3 skills/app-store-preflight/scripts/preflight.py . --expo-config
```

## Install as a Claude plugin

Claude Code:

```
/plugin install app-store-preflight --marketplace JefersonHernandez/app-store-preflight
```

(or `/plugin marketplace add JefersonHernandez/app-store-preflight` and then `/plugin install app-store-preflight@jefersonhernandez`)

Claude app: install the `.plugin` file from a release, or add this repository as a plugin marketplace.

Then just ask: *"audit this app before I submit it"*, *"will this build pass App Review?"* or paste a rejection message.

The skill (`skills/app-store-preflight/SKILL.md`) tells Claude how to run the scan, verify findings, walk the manual checks and deliver a fix plan or a rejection reply. Other agents can use the same folder as a plain skill.

## Repository layout

```
.claude-plugin/          plugin.json, marketplace.json, icon
skills/app-store-preflight/
  SKILL.md               agent instructions
  scripts/preflight.py   scanner (stdlib only)
  rules/rules.json       rule catalog + yearly thresholds
  references/            manual checklist, rejection playbook, deadlines, Expo notes
tests/                   unit tests + fixtures
examples/                sample reports
```

## Limits

- Static analysis: heuristics can miss things or flag false positives. High findings should be confirmed in code.
- Managed Expo projects without `ios/`/`android/` get estimated native results; scan a `npx expo prebuild` copy for the final pass.
- Store accounts, listings, console declarations and backend behaviour are outside a code scan — use the manual checklist.
- Policies change. Check `references/deadlines.md` and the official pages; this is not legal advice.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
