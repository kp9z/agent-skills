---
name: push_to_testflight
description: Archive the current production iOS app, upload it to TestFlight through the project's CLI workflow, and attach English-only What to Test notes via the App Store Connect API when configured.
disable-model-invocation: true
---

# Push to TestFlight

Run only when the user explicitly invokes `$push_to_testflight` or `/push_to_testflight`. Invocation authorizes archiving, uploading the current project's production app to TestFlight, and setting its English-only What to Test notes when API access is configured. Finish after reporting the result; do not open Chrome, assign tester groups, or release to the App Store.

## Usage

```text
$push_to_testflight [dev|stg] [version]
/push_to_testflight [dev|stg] [version]
```

`dev` or `stg` optionally selects the environment (`staging` is accepted for `stg`); when omitted, match the previous upload. `version` is an optional positional marketing version, such as `1.0.1`. For example, `$push_to_testflight 1.0.1` archives and uploads version `1.0.1` with a separately selected build number. Accept numeric `x.y` or `x.y.z`; stop and report invalid or extra arguments before running release commands. Treat the supplied version as the intended version even when configuration or older archives differ. Pass it explicitly through the project's version override to archive and upload commands (and any required validation/export commands). When omitted, resolve the version from the user's release context or current release configuration as below.

## Resolve the release

1. Read the project's agent instructions, release script, and release configuration. Follow a release-document pointer when present. Use the production target, bundle ID, signing team, and distribution scope already configured by the project. In SkinSense, read `scripts/release.sh` and the release check in `docs/chat-development.md` ("Release check for SkinBie questions"). The script archives the `SkinSense Dev` scheme by default (`SKINSENSE_ENVIRONMENT=staging` selects Staging) and runs that chat-contract check before every export. The archive's environment sets distribution: Development builds upload internal-only (`testFlightInternalTestingOnly`), Staging builds upload App Store eligible, so they can join external TestFlight groups. Match the scheme of the previous upload unless the user asks otherwise. Other projects must supply their own supported CLI workflow; do not invent signing settings.
   Then read `docs/agents/push-to-testflight.md` in the repository being released, if it exists. It holds that repository's own release steps, such as docs to check against the release's changes, and says when each one runs and whether it blocks the upload. Follow it alongside the steps below and include each step's outcome in the release record and the final report. Its steps don't extend what this invocation authorizes: ask before anything beyond it, such as committing, pushing or deploying. When the file is absent, continue without it.
2. Use the version argument when supplied. Otherwise preserve the app version selected by the user or current release configuration, including three-part versions such as `1.0.1`; resolve any ambiguity between conversation, configuration, and archives before archiving. Keep the marketing version separate from the build number: `1.0.1 (5)` means version `1.0.1`, build `5`. Never bump the app version merely to resolve a duplicate build number.
3. Inspect existing archives, upload logs, and release records for the intended app. If configured API access is available, query Apple's existing builds through that access. For SkinSense, the App Store Connect API key is described by `~/.appstoreconnect/skinsense-api.json` (`issuer_id`, `key_id`, `private_key_path`); list `GET /v1/builds?filter[app]=<app id>&sort=-uploadedDate` with an ES256 JWT signed by `openssl dgst -sha256 -sign` (convert its DER signature to raw r‖s), since the system Python has no `jwt` or `cryptography` module. Choose a positive integer greater than the known build numbers, including manual uploads disclosed by the user. Local files alone cannot prove a number is unused on Apple. Announce the selected version/build and source commit, then proceed within the user's request.

## Build and upload

4. Run the project's required release checks. Reuse recorded passing checks only when they cover the same build inputs and configuration. Preserve the current checkout and unrelated changes; do not switch branches, merge, commit, or push source as part of uploading. If uncommitted app changes make the requested source unclear, clarify which source to release.
5. Reuse an existing archive only when its recorded source fingerprint, version, build number, production target, and signing configuration match this release and there is no successful upload record for it. A matching directory name or Git commit alone does not establish identical inputs when the tree was dirty. Otherwise archive once. Save a release record beside the ignored artifacts containing source commit, a fingerprint of actual build inputs (including dirty/untracked inputs), version/build, target, bundle ID, signing team, archive path, checks, and command results. Keep credentials out of this record.
6. Use the project's CLI upload command directly. Reuse its signing and export options. Use the existing Xcode account with `-allowProvisioningUpdates`, or an API key only if already configured. Keep `.p8` contents and account secrets outside chat, logs, and Git. Poll the running command to its exit status and inspect its final result; a launched command is not an uploaded build.

For SkinSense, set the resolved values explicitly on both commands (`release_environment` is `development` or `staging`); the script otherwise defaults the version to `1.0`:

```sh
SKINSENSE_ENVIRONMENT="$release_environment" DEVELOPMENT_TEAM="$release_team" VERSION="$release_version" BUILD_NUMBER="$release_build" scripts/release.sh archive
DEVELOPMENT_TEAM="$release_team" VERSION="$release_version" BUILD_NUMBER="$release_build" scripts/release.sh upload
```

Skip the archive command for a verified reusable archive. A separate validate/export pass is needed only when the project's release checks require it or a specific failure calls for diagnosis; uploading already performs export. Preserve exit status when capturing logs.

`scripts/release.sh upload` authenticates only through the Xcode account. When it fails on account access and the API key above is configured, rerun `scripts/release.sh check-chat` with the same values, then run the script's own export with the key added, reusing the `upload-options.plist` the failed run wrote into the release directory:

```sh
xcodebuild -exportArchive -archivePath "$release_dir/SkinSense.xcarchive" \
  -exportPath "$release_dir/upload" -exportOptionsPlist "$release_dir/upload-options.plist" \
  -allowProvisioningUpdates -authenticationKeyPath "$key_path" \
  -authenticationKeyID "$key_id" -authenticationKeyIssuerID "$issuer_id" > "$release_dir/upload.log" 2>&1
```

Read the three key values from the JSON file into shell variables; never print them. Record in the release record that the key route was used.

## What to Test notes

7. When configured App Store Connect API access is available, attach English-only (`en-US`) What to Test notes after `upload` succeeds. Use concise feature/change bullets supplied by the user, or draft 2–4 concise bullets from the commits since the previous TestFlight build. When the repository's release steps need the bullets earlier, draft them then and reuse them here.

For SkinSense, run `scripts/testflight_notes.py` against the uploaded archive so `Environment`, `Version`, and `Build` are read directly from `Info.plist`:

```sh
python3 scripts/testflight_notes.py \
  --archive "$release_dir/SkinSense.xcarchive" \
  --item "<concise feature change 1>" \
  --item "<concise feature change 2>"
```

The script waits for Apple build processing (`processingState == VALID`) and creates or updates the `en-US` `betaBuildLocalizations` entry with:

```text
Environment: <Development|Staging>
Build: <version> (<build>)

What to test:
- <concise feature change 1>
- <concise feature change 2>
```

Save the posted note summary in the release record. To revise notes on an already-uploaded build later without re-uploading, pass `--environment`, `--version`, and `--build` instead of `--archive`.

## Failures and completion

- What to Test notes timeout or API failure: the build is already uploaded. Report the upload success, log path, exact notes error, and the `scripts/testflight_notes.py` command to retry once processing completes; do not re-upload.

- Release-check hold from a network timeout (for example SkinSense's `chat-contract.json` with `decision: hold` and curl 28 fetching `openapi.json`): no export ran. Confirm the host answers, keep the hold record (copy it to `chat-contract-timeout-hold.json`), and retry once with the same archive. A hold for any other reason is a real failure; report it.
- Account-access failure ("App Store Connect access for <team> is required"): when a configured API key exists, take the key route above with the same archive first. Otherwise, or if the key route also fails on access, stop and report the exact error. Ask the user to complete Xcode authentication. After they confirm, retry with the same archive. If a manual upload may have happened meanwhile, check its outcome or validate first to avoid another upload of the same build. Account visibility in Settings alone does not establish CLI authentication.
- Duplicate build: Apple received a build with that number. Confirm whether it was this same archive before treating the request as complete. For a new upload, preserve the app version, choose a higher build number using the available evidence, and rearchive. Allow one duplicate-number recovery per invocation; stop on another collision rather than repeatedly uploading.
- Connection loss or an uncertain upload result: inspect the existing log and available Apple build status before retrying. If receipt cannot be determined, report the uncertainty and request the missing outcome. Do not blindly repeat an upload.
- Build, signing, or validation failure: report the error and relevant artifact/log paths. Do not repeatedly retry unchanged commands or alter account/security settings.
- Success: record the CLI's explicit upload success and report the version/build, log path, and posted `en-US` What to Test note (or state "uploaded; What to Test notes skipped (no API key configured)" when no API key is present). End here.
