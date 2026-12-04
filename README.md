# React Health for Home Assistant

An independent Gigabyte Grove development project. Version **0.1.0**. This is an API discovery build, not a working therapy-data release. It is not affiliated with or endorsed by React Health.

## What this build does

- Uses the Cognito user pool and public app client ID recovered from React Health Plus 5.8.5, with email/password SRP sign-in through pycognito.
- Tries only `GET /devices` and `GET /reports` against the production-looking API base observed in the APK. Those methods, route associations, bearer token choice, query parameters and response contracts are **not yet verified**.
- Exposes three Home Assistant diagnostic entities: devices endpoint status, reports endpoint status, and last API check (not the time of the last CPAP sync). Polls once per hour.
- Offers redacted diagnostics containing HTTP status, response structure and array lengths, not scalar account or therapy values. Unknown JSON keys are omitted; only fixed allowlisted field names appear. Lengths and the check timestamp can still be sensitive metadata; review before sharing.
- Uses the supplied React Health logo, resized from 140×140 to 256×256 and 512×512. The original background is retained. No APK contents or vendor binaries are redistributed.

This build has no treatment controls and does not expose therapy measurements, infer treatment status, or use data for clinical decisions. No real-time CPAP state is established. Google/Apple sign-in, MFA and account challenges are not implemented.

## Install for initial testing

Target: Home Assistant 2026.3 or later (local brand assets supported). This minimum is an intended target, not a tested compatibility statement.

1. Back up your Home Assistant configuration.
2. Copy `custom_components/react_health` from this ZIP into your configuration directory's `custom_components/` folder. The resulting file should be `<config>/custom_components/react_health/manifest.json`.
3. Restart Home Assistant. It must have Internet access to install the pinned `pycognito` dependency and contact Cognito and the React Health API.
4. Open Settings → Devices & services → Add integration → React Health.
5. Enter your own React Health Plus email and password. Start with API token type `id`. A successful Cognito sign-in is not proof of working therapy retrieval. Only use `access` as a second deliberate compatibility test, not repeated retries.
6. Check the three diagnostic entities. Use the integration entry menu → Download diagnostics to obtain the structural probe result. If the integration cannot load, use the standalone probe below.

Credentials are stored in Home Assistant's config entry storage, which is not encrypted by this integration. Protect `.storage`, backups and access to Home Assistant. Do not paste credentials or tokens into chats or issues. Do not expose this development integration directly to the Internet.

The project repository is [gigabytegrove/react-health-ha](https://github.com/gigabytegrove/react-health-ha). HACS metadata and layout are included for future distribution. The repository is private during initial testing; use manual installation for now. This integration is not registered in the HACS default catalog.

## Standalone probe (recommended first)

Use a local Linux terminal with Python 3.12 (the pinned package documents Python 3.8–3.12 support). From the extracted project directory:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-probe.txt
python tools/probe.py --token-type id
```

The email prompt is visible; the password is entered without echo. Credentials are not written to disk by this tool. If prompted for unsupported account challenges, stop. If you receive a 401/403 after successful authentication, the alternative token mode can be tested once:

```sh
python tools/probe.py --token-type access
```

HTTP 200 plus `json_received` means a JSON response was received, not that it contains a valid device or report. A 404, 405, 400, 401 or 403 could mean an incorrect method, route association, token type, required parameters or other authorization requirements; do not infer the reason from the status alone. Stop on repeated errors or throttling; do not attempt to bypass authorization.

## Offline verification

```sh
python -m unittest discover -s tests -v
python -m compileall -q custom_components tools tests
```

Nine standard-library tests passed in the build environment with injected mock auth and HTTP objects. Actual pycognito installation failed in that environment because the package index did not return the requested distribution. The Home Assistant runtime is absent. No live login or vendor request was performed. See `docs/APK-FINDINGS.md` for the static evidence and next qualification steps.

## Development progression

1. Establish authorized sign-in and the correct read-only request contracts with an account owner.
2. Confirm device identity, models, report list and date filtering/pagination.
3. Compare the response fields and units against the account owner's own app report; build privacy-safe synthetic fixtures.
4. Add typed per-device therapy sensors, data freshness and explicit unavailable states. Test history, multiple devices, empty responses, timezone boundaries, auth refresh and cloud throttling.
5. Test installation/unload/reload/reauth on an actual Home Assistant instance before any public stable release.
