---
name: app-store-preflight
description: Pre-submission compliance audit for iOS and Android apps (Expo, React Native, native, Flutter) before uploading to the App Store or Google Play, plus fix plans after a rejection. Use when the user is about to submit or update an app, asks whether a build will pass review, mentions App Review guidelines, Play policy, privacy manifest, purpose strings, Data safety, App Privacy labels, targetSdk, account deletion, IAP rules, or pastes a rejection message.
---

# App Store Preflight

Audit a mobile project the way App Review and Play policy review will look at it, then hand back a severity-ordered fix plan and a clear verdict: **BLOCKED**, **REVIEW** or **CLEAR**.

Reply in the user's language. Keep rule IDs, file paths and guideline numbers as they are.

## 1. Locate the project and the scanner

- Project root = the folder with `package.json` (Expo/RN), `pubspec.yaml` (Flutter), or `ios/` / `android/`.
- Scanner = `scripts/preflight.py` next to this file (Python 3.8+, stdlib only, read-only, no network).
  If this skill was installed without its scripts, clone the repo that ships it, or skip to step 3 and do the checks by hand using `references/`.

Ask only if it is unclear which app/brand to audit. For white-label projects, ask which brand (env vars) to evaluate.

## 2. Run the automated scan

```bash
python3 scripts/preflight.py /path/to/app                     # text report
python3 scripts/preflight.py /path/to/app --format md -o preflight-report.md
```

Useful flags:

| Flag | When |
|---|---|
| `--expo-config` | Project uses `app.config.js/ts` (dynamic). Needs `node_modules`. Set the brand's env vars first, e.g. `APP_VARIANT=sano python3 … --expo-config`. |
| `--deep` | Also scan native iOS code of direct dependencies for required-reason APIs without their own privacy manifest. |
| `--platform ios\|android` | Audit one store only. |
| `--ignore RULE-ID` / `.preflightignore` | Accepted risks. Always say in the report what was ignored and why. |
| `--strict` | CI: exit 1 on high findings (critical always exits 2). |

For **managed Expo** (no `ios/`/`android/`), native results are estimates. For the most accurate pass, run `npx expo prebuild --clean` in a scratch copy and scan that copy too.

Exit codes: `0` clear/review, `1` review with `--strict`, `2` blocked, `3` not a mobile project.

## 3. Verify findings before reporting them

The scan is heuristic. Before presenting a finding as fact, open the evidence file/line and confirm it:

- **critical** findings are deterministic (versions, manifest attributes, missing keys) — confirm the value, then report.
- **high** findings are pattern-based (account deletion, AI consent, UGC, payments) — read the surrounding code. Downgrade or drop false positives, and say so.
- Payments: digital goods → IAP required; physical goods or real-world services (in-person classes, gym memberships, coaching sessions done in person) → external payment is allowed. Ask if unclear.
- Rules are dated (`rules/rules.json` → `as_of`, `thresholds`). If today is well past `as_of`, check the current Apple "Upcoming requirements" page and Google Play "Policy deadlines" page and mention any newer requirement.

## 4. Walk the manual checks

A code scan cannot see store accounts, listings or the backend. Go through the "Manual checks" block the scan prints (it adapts to the features found) and `references/manual-checklist.md`. Ask the user only about items you cannot verify; mark the rest done or not applicable.

Use the "Declaration hints" block to cross-check App Privacy (Apple) and Data safety (Play): every SDK listed must be reflected in the answers.

## 5. Deliver the fix plan

Output, in this order:

1. **Verdict** — BLOCKED / REVIEW / CLEAR, one line on why.
2. **Fix plan table** — `# | Severity | Rule | Issue | Where | Fix`, criticals first. Criticals are release blockers.
3. **Concrete patches** for the top items when the fix is mechanical (Info.plist / app.json keys, manifest attributes, gradle versions, purpose-string rewrites). Write purpose strings as *feature + why + example*.
4. **Manual checklist** with what is still open.
5. **Review notes draft** when relevant (demo account, how to reach gated features, why background location / external payments / AI are used).

Do not edit the user's files unless they ask; offer the patch.

## 6. After a rejection

When the user pastes a rejection (Resolution Center or Play policy email):

1. Map the cited guideline/policy to rules with `references/rejection-playbook.md`.
2. Run the scan focused on that area and confirm the root cause in code or metadata.
3. Give the fix, the exact reply text for Resolution Center / Play appeal, and what to change in metadata or review notes.
4. Never advise resubmitting an unchanged build without a reply or explanation; one clear reply with evidence beats several resubmissions. Appeal to the App Review Board only after replying.

## Files

- `scripts/preflight.py` — scanner (stdlib only).
- `rules/rules.json` — rule catalog: severity, why, fix, references, yearly thresholds.
- `references/manual-checklist.md` — store-side checks per platform.
- `references/rejection-playbook.md` — common rejections → cause → fix → reply template.
- `references/deadlines.md` — dated requirements to re-check each year.
- `references/expo-notes.md` — Expo/React Native specifics (config plugins, blockedPermissions, privacy manifests, white-label).
