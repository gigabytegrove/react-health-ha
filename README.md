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
  <a href="https://github.com/gigabytegrove/react-health-ha/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/gigabytegrove/react-health-ha?label=Release"></a>
  <a href="https://paypal.me/gigabytegrove"><img alt="Support on PayPal" src="https://img.shields.io/badge/Support-PayPal-0070BA?logo=paypal&logoColor=white"></a>
</p>

[![Join the Gigabyte Grove Discord](https://img.shields.io/badge/Discord-Join%20Our%20Community-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/6Nvbc5cjtj)

**Join the Gigabyte Grove community.** Join our [official Discord community](https://discord.gg/6Nvbc5cjtj) to get faster help, connect with other users and developers, suggest features, test upcoming releases, and contribute to the development and continued support of this project.

**Useful links:** [Install](#installation-and-updates) · [Supported devices](#supported-devices) · [Changelog](CHANGELOG.md) · [Releases](https://github.com/gigabytegrove/react-health-ha/releases) · [Report a problem](https://github.com/gigabytegrove/react-health-ha/issues) · [Source code](https://github.com/gigabytegrove/react-health-ha) · [Support development](https://paypal.me/gigabytegrove)

> **IMPORTANT MEDICAL DISCLAIMER**
>
> React Health for Home Assistant is intended solely for informational and personal monitoring purposes.
>
> This application does not and will never replace a licensed physician, sleep specialist, respiratory therapist or other qualified healthcare professional.
>
> The measurements, classifications, summaries and notifications provided by this application do not constitute medical advice, diagnosis or treatment recommendations.
>
> Always consult your physician regarding your readings, symptoms, equipment settings and prescribed treatment. Never change prescribed therapy settings, discontinue treatment or delay seeking medical attention based on information provided by this application.
>
> Data may be incomplete, delayed, inaccurate or unavailable. A low AHI reading does not guarantee effective treatment or establish that a medical condition is controlled.
>
> This application is not a medical device, emergency monitoring system or substitute for professional medical care. Do not rely on it for medical alarms or safety-critical decisions.
>
> If you are experiencing a medical emergency, seek immediate medical assistance.
>
> [Full medical disclaimer](docs/MEDICAL-DISCLAIMER.md)

## Current version

Version 0.2.2 bundles native therapy sensors, plain-English AHI
reading bands, readable report dates, duration formatting, a
Home Assistant-themed dashboard card and reminder blueprints.

The medical disclaimer is permanent. Starting with package version 0.2.1,
new users must acknowledge a dedicated medical disclaimer screen before
entering account credentials. Existing acknowledgments are preserved;
only existing entries without acknowledgment receive a persistent notice.

This is a regular software release for informational monitoring, not a clinically validated medical product. Measurement scaling and broader model compatibility remain under development.

## What can I use it for?

Retrieve therapy reports from your React Health Plus account and
expose them as native Home Assistant entities.

The integration polls the vendor cloud hourly and does not modify
machine settings. Measurement scaling and broader device compatibility
remain under development.

## Features

- Read-only cloud retrieval and hourly polling.
- Automatic Cognito ID-token authentication and renewal.
- Plain-English AHI reading bands and therapy summaries.
- Therapy duration formatted as hours and minutes.
- Therapy report dates formatted as MM-DD-YYYY.
- Native numeric duration and date sensors for automations.
- Bundled Home Assistant-themed dashboard card.
- Bundled, configurable reminder blueprints.
- Permanent medical disclaimer and acknowledgment.
- Redacted diagnostics and existing entity ID compatibility.

## Requirements

- Home Assistant 2026.3 or newer is the declared minimum.
- Your own React Health Plus email/password account.
- Internet connectivity to React Health and AWS Cognito.
- The pinned pycognito 2024.5.1 dependency, installed automatically
  by Home Assistant.

Installation and runtime imports have been verified on Home Assistant
Container. Compatibility across other versions and installation
types remains to be tested.

## Installation and updates

### HACS

The integration includes HACS metadata and the standard custom integration layout. It is not part of the HACS default catalog, so add it as a custom repository.

1. In HACS, open **⋮ → Custom repositories**.
2. Enter `https://github.com/gigabytegrove/react-health-ha`, choose **Integration**, and add it.
3. Open **React Health** in HACS, download it, and restart Home Assistant.
4. Follow the [setup instructions](#setup).

### Manual installation

1. Back up your Home Assistant configuration.
2. Open [GitHub Releases](https://github.com/gigabytegrove/react-health-ha/releases) and download the source archive of the latest release.
3. Extract the archive.
4. Copy the entire `custom_components/react_health` folder into your Home Assistant configuration directory. The final location must be `<config>/custom_components/react_health/manifest.json`.
5. Restart Home Assistant.
6. Follow the [setup instructions](#setup).

For Home Assistant Container, copy into the host directory mounted as `/config`, not a temporary directory inside the running container.

### Python dependency

Home Assistant is intended to install the pinned `pycognito==2024.5.1` dependency from the integration manifest. Do not manually install Python packages inside a normal Home Assistant installation. The pinned dependency and runtime imports have been verified on Home Assistant Container.

## Setup

1. Open Settings > Devices & services > Add integration.
2. Select React Health.
3. Read the full medical disclaimer on the first setup screen. Enable the acknowledgment and select Submit. Leaving it unchecked prevents setup from continuing.
4. On the separate account screen, enter your React Health Plus email and password.
5. Open the registered device.

Existing users can acknowledge the disclaimer through Configure
on the integration entry. Acknowledgment dismisses the outstanding notice
and is retained across restarts. Existing therapy sensors remain operational.

## Home Assistant entities

- Latest reported AHI and informational AHI level.
- Plain-English therapy summary.
- Therapy duration in hours and minutes.
- Last therapy report in MM-DD-YYYY format.
- Therapy reports available.
- Lowest and highest retrieved AHI.
- Permanent medical disclaimer sensor.
- Numeric duration, native date and technical diagnostic entities.

AHI reading bands are Low (below 5), Mild (5 to below 15), Moderate (15 to
below 30) and Severe (30 and above), the usual adult AHI ranges.
They describe one reported number and are not a diagnosis.

If a night has several reports, the longest one is shown as reported. During a
cloud outage the last retrieved report stays visible; check Last therapy report
and Reports endpoint status to see how current it is.
Measurement units and scaling remain subject to vendor validation.

## Dashboard card

After installing the integration, refresh Home Assistant and add
React Health Therapy Summary from the dashboard card picker.

The card is bundled with the integration and inherits the active
Home Assistant theme. No separate card download is required.

If automatic card loading is unavailable, register
`/react_health/frontend/therapy-card.js?v=0.2.2` as a JavaScript
Module under Settings > Dashboards > Resources.

The custom card type is `custom:react-health-therapy-card`.

Previously installed standalone summary cards are not modified.
Replace them with the bundled card to receive the permanent
medical disclaimer and new presentation features.

## Therapy reminders

Two automation blueprints are bundled with the integration.

The bedtime reminder requires a reliable local activity sensor.
The missing-report reminder checks recent cloud report availability.

No reminder is automatically enabled. Configure the desired blueprint
through Settings > Automations & scenes > Blueprints.

Cloud reports cannot establish live machine operation or whether
the user is currently wearing the mask.

## Supported devices

Live cloud retrieval has been verified against one registered CPAP
device. Broader model compatibility has not yet been established.

The React Health Plus application supports several Luna CPAP, APAP
and bilevel product families. Their presence in the application does
not independently establish compatibility with this integration.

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

- [Release v0.2](docs/releases/v0.2.md) — release notes and known limitations.
- [Changelog](CHANGELOG.md) — version history and release limitations.
- [APK research findings](docs/APK-FINDINGS.md) — static application evidence and next qualification steps.

## Development and releases

### Standalone API probe

    python3.12 -m venv .venv
    . .venv/bin/activate
    python -m pip install -r requirements-probe.txt
    python tools/probe.py --token-type id

The probe prompts for credentials and prints redacted response
metadata. It does not print therapy measurements or authorization
tokens.

### Validation

    python -m unittest discover -s tests -v
    python -m compileall -q custom_components tools tests

Version 0.1.1 previously passed 20 offline regression tests, live account
authentication, device retrieval, full report retrieval, installation
and entity registration.

### Remaining development

- Complete therapy field mappings and verify measurement units.
- Verify displayed sensor states against the vendor application.
- Add persistent report caching and incremental synchronization.
- Improve device-specific entity organization.
- Expand compatibility and reauthentication testing.

Releases are built and validated locally. GitHub Actions are disabled.

This project is maintained by **Gigabyte Grove**.

Original author: **Brad Trammell**.

## Branding

The supplied React Health artwork is included in `custom_components/react_health/brand/` as 256 × 256 and 512 × 512 PNG images. Both retain the original artwork and background. No vendor APK or binary is redistributed. React Health branding belongs to its respective owner; this independent integration is not endorsed by React Health.

## License

A distribution license has not yet been selected.

## Support Gigabyte Grove

If this project is useful to you, you can support ongoing Gigabyte Grove development with an optional [PayPal donation](https://paypal.me/gigabytegrove). Donations are appreciated but never required to use this integration.
