<p align="center">
  <a href="https://github.com/gigabytegrove/react-health-ha">
    <img src="custom_components/react_health/brand/icon@2x.png" alt="React Health logo" width="240">
  </a>
</p>

<h1 align="center">React Health for Home Assistant</h1>
<p align="center">Read-only React Health CPAP and BiPAP therapy monitoring for Home Assistant.</p>

<p align="center">
  <a href="https://github.com/gigabytegrove/react-health-ha"><img alt="GitHub repository" src="https://img.shields.io/badge/GitHub-Repository-181717?logo=github&logoColor=white"></a>
  <a href="https://github.com/gigabytegrove/react-health-ha/stargazers"><img alt="GitHub stars" src="https://img.shields.io/badge/GitHub-Stars-181717?logo=github"></a>
  <a href="https://github.com/gigabytegrove/react-health-ha/forks"><img alt="GitHub forks" src="https://img.shields.io/badge/GitHub-Forks-181717?logo=github"></a>
  <a href="https://github.com/gigabytegrove/react-health-ha/issues"><img alt="GitHub issues" src="https://img.shields.io/badge/GitHub-Issues-181717?logo=github"></a>
  <a href="https://github.com/gigabytegrove/react-health-ha/releases"><img alt="Test version 0.1.0" src="https://img.shields.io/badge/Test%20version-0.1.0-orange"></a>
  <a href="https://paypal.me/gigabytegrove"><img alt="Support on PayPal" src="https://img.shields.io/badge/Support-PayPal-0070BA?logo=paypal&logoColor=white"></a>
</p>

**Useful links:** [Install](#installation-and-updates) · [Supported devices](#supported-devices) · [Changelog](CHANGELOG.md) · [Releases](https://github.com/gigabytegrove/react-health-ha/releases) · [Report a problem](https://github.com/gigabytegrove/react-health-ha/issues) · [Source code](https://github.com/gigabytegrove/react-health-ha) · [Support development](https://paypal.me/gigabytegrove)

> **Before you begin:** React Health for Home Assistant is an independent Gigabyte Grove project, not an official React Health product. Version **0.1.0** is an API discovery test build. It does not yet provide validated therapy measurements, real-time machine status or treatment controls.

## Current version

**0.1.0** is the initial test version. The repository is private while authentication, API response formats and Home Assistant compatibility are being qualified. Test releases are identified as prereleases on GitHub; version numbers use normal numeric versioning without development suffixes.

## What can I use it for?

The long-term purpose is to make supported React Health CPAP and BiPAP therapy reports available as native Home Assistant entities. The current build tests account connectivity and read-only API access before exposing clinical measurements.

## Features

- Home Assistant UI configuration using a React Health Plus email/password account.
- AWS Cognito SRP authentication and token renewal through pycognito.
- Candidate read-only requests to the device and report endpoints.
- Hourly cloud polling and three diagnostic entities.
- Reauthentication through Home Assistant.
- Redacted structural diagnostics and a standalone API probe.
- Supplied React Health branding.

The API methods, route associations, token choice, query parameters and response schemas remain unverified against a live account. Google/Apple sign-in, MFA and other account challenges are not implemented.

## Requirements

- [Home Assistant](https://www.home-assistant.io/) 2026.3 or newer is the intended minimum; actual runtime compatibility has not yet been qualified.
- Your own React Health Plus email/password account.
- Internet access from Home Assistant to AWS Cognito, the React Health API and the Python package index for dependency installation.

## Installation and updates

### HACS

The integration includes HACS metadata and the standard custom integration layout. HACS distribution is planned, but the repository remains private during initial testing and is not part of the HACS default catalog.

Use manual installation for the current test build. The Add to HACS badge and public repository installation instructions will be enabled when distribution is ready.

### Manual installation

1. Back up your Home Assistant configuration.
2. Open [GitHub Releases](https://github.com/gigabytegrove/react-health-ha/releases) and download the available test release archive using an authorized GitHub account. If a release has not yet been published, download the source from the repository.
3. Extract the archive.
4. Copy the entire `custom_components/react_health` folder into your Home Assistant configuration directory. The final location must be `<config>/custom_components/react_health/manifest.json`.
5. Restart Home Assistant.
6. Follow the [setup instructions](#setup).

For Home Assistant Container, copy into the host directory mounted as `/config`, not a temporary directory inside the running container.

### Python dependency

Home Assistant is intended to install the pinned `pycognito==2024.5.1` dependency from the integration manifest. Do not manually install Python packages inside a normal Home Assistant installation. Dependency installation and the Home Assistant runtime still require qualification.

## Setup

1. Open **Settings → Devices & services → Add integration**.
2. Search for **React Health**.
3. Enter your own React Health Plus email and password.
4. Leave the API token type set to `id` for the initial test.
5. Submit the form and inspect the diagnostic entities.

Successful Cognito authentication is not proof that therapy data can be retrieved. If the requests return 401 or 403 after authentication, the `access` token mode may be tested once as a deliberate compatibility check using the standalone probe. Stop on repeated errors or throttling.

No changes to `configuration.yaml` are required.

## Home Assistant entities

| Entity | Description |
| --- | --- |
| Devices endpoint status | HTTP status or request outcome for the candidate devices endpoint |
| Reports endpoint status | HTTP status or request outcome for the candidate reports endpoint |
| Last API check | Timestamp of the last integration check, not the last CPAP sync |

These are diagnostic entities only. A successful HTTP response does not establish that a valid therapy report was returned.

## Supported devices

No physical machine has yet been qualified with this integration.

The React Health Plus 5.8.5 application contains model-related assets for Luna II, Luna G3 CPAP/APAP, Luna G3 bilevel and Travel Luna. These are investigation targets, not confirmed supported models.

The planned therapy entities include usage, AHI, leak, pressure, IPAP/EPAP and report timestamps. They will be added only after the response contracts, units and model-specific behavior have been verified.

## Update React Health

1. Back up Home Assistant.
2. Obtain the next test release from [GitHub Releases](https://github.com/gigabytegrove/react-health-ha/releases).
3. Replace the entire `custom_components/react_health` code directory with the new version.
4. Restart Home Assistant and check the existing integration entry.

Keep existing configuration entries unless a documented migration specifically requires otherwise.

## Privacy and network use

- This integration communicates with the vendor cloud using the account you configure. Local-only operation has not been established.
- Account credentials are stored in Home Assistant config entry storage, which is not encrypted by this integration. Protect `.storage`, backups and access to Home Assistant.
- Diagnostic exports contain HTTP status, response structure, array lengths and check timestamps. Scalar account and therapy values are omitted, and unknown JSON keys are excluded.
- Array lengths and timestamps can still be sensitive metadata; review diagnostics before sharing.
- No therapy settings, prescribed pressures or machine operation are changed.
- Do not use this test build for clinical decisions, medical alarms or safety-critical automations.

## Get help

For problems, [open a GitHub issue](https://github.com/gigabytegrove/react-health-ha/issues) with the integration version, Home Assistant version, exact device model, visible error and steps to reproduce.

Download diagnostics from the integration entry menu in Home Assistant if the integration loads. Review the export before sharing it.

**Do not post** passwords, authorization tokens, serial numbers, account identifiers, personal health information or unredacted cloud responses.

## Documentation

- [Changelog](CHANGELOG.md) — version history and release limitations.
- [APK research findings](docs/APK-FINDINGS.md) — static application evidence and next qualification steps.

## Development and releases

### Standalone API probe

From the project directory on a Linux machine with Python 3.12:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-probe.txt
python tools/probe.py --token-type id
```

The email prompt is visible; the password is entered without echo. The probe does not save credentials to disk. Stop if an unsupported account challenge occurs.

If authenticated endpoint requests return 401 or 403, test the alternate token type once:

```sh
python tools/probe.py --token-type access
```

HTTP 200 with `json_received` confirms receipt of JSON only. A 400, 401, 403, 404 or 405 does not establish the reason for failure. Do not attempt to bypass authorization.

### Validation

```sh
python -m unittest discover -s tests -v
python -m compileall -q custom_components tools tests
```

Nine offline tests passed using mock authentication and HTTP objects. Python compilation and JSON validation passed. The build environment could not install the pinned pycognito distribution and did not contain the Home Assistant runtime. Live authentication, actual report retrieval and runtime compatibility remain unverified.

### Development progression

1. Qualify authorized account sign-in and read-only request contracts.
2. Confirm device identity, models, report formats and date filtering.
3. Verify measurement units against the account owner's app and create synthetic test fixtures.
4. Implement typed per-device sensors, freshness and unavailable states.
5. Validate installation, reload, unload and reauthentication on Home Assistant.

Version numbers come from `custom_components/react_health/manifest.json`. Test versions are marked as GitHub prereleases. Builds and validation run locally; GitHub Actions are disabled. Documentation-only changes do not increment the integration version.

This project is maintained by **Gigabyte Grove**. The original project author is **Brad Trammell**.

## Branding

The supplied React Health artwork is included in `custom_components/react_health/brand/` as 256 × 256 and 512 × 512 PNG images. Both retain the original artwork and background. No vendor APK or binary is redistributed. React Health branding belongs to its respective owner; this independent integration is not endorsed by React Health.

## License

A distribution license has not yet been selected. The repository remains private during development.

## Support Gigabyte Grove

If this project is useful to you, you can support ongoing Gigabyte Grove development with an optional [PayPal donation](https://paypal.me/gigabytegrove). Donations are appreciated but never required to use this integration.
