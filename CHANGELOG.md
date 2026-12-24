# Changelog

## 0.2.2 - 2026-12-24

- Fixed: an outage or error from the React Health service no longer erases readings. The last retrieved report stays visible, and the endpoint status sensors show the failure.
- Fixed: a refused login is renewed once automatically. If it is still refused, Home Assistant asks you to sign in again.
- Fixed: accounts with more than one registered machine now show therapy readings.
- Fixed: nights with several reports now show the longest report, exactly as reported. Reports of equal or unknown length are still left blank rather than guessed.
- Fixed: one old report without a date or AHI no longer hides current readings.
- Changed: AHI bands now use the usual adult names. **Automations that compare the AHI level must be updated:** 5 to below 15 is now `Mild` (was `Moderate`), 15 to below 30 is now `Moderate` (was `High`), and 30 or more is now `Severe` (was `Very high`). `Low` is unchanged.
- Changed: the report download limit is 32 MB instead of 8 MB, which leaves room for long histories.
- The version shown in diagnostics and used for the dashboard card now always matches the installed version, so browsers load the updated card.
- Added the missing code owner to the manifest, and corrected installation instructions for the public repository.
- Not yet verified against a live account with several machines or several reports in one night.

## 0.2.1 - 2026-12-08

- Present the full medical disclaimer in a dedicated first-time setup step before requesting account credentials.
- Require explicit, unchecked-by-default acknowledgment before authentication or entry creation.
- Preserve existing acknowledgment versions, reauthentication, account data and entity IDs.
- Add offline regression tests for disclaimer gating and translation consistency.

## 0.2.0 (v0.2) - 2026-12-04

Promotes the approved 0.1.2 implementation to the first regular release. Includes all bundled therapy sensors, the native-themed dashboard card, reminder blueprints and the permanent medical disclaimer. Existing account configuration and entity IDs are retained. Measurement and model limitations remain unchanged.

See [release notes](docs/releases/v0.2.md).

## 0.1.2 - 2026-12-04

- Added permanent medical disclaimer and setup acknowledgment.
- Added an acknowledgment notice for existing installations.
- Added plain-English AHI reading bands and therapy summaries.
- Added readable therapy duration and report date sensors.
- Moved registered device count into diagnostics.
- Renamed report count to Therapy reports available.
- Bundled a native-themed dashboard card.
- Bundled bedtime and missing-report reminder blueprints.
- Preserved existing entity IDs and account configuration.

Medical interpretation, measurement units and broader device
compatibility remain under development. Cloud reports are not
live machine monitoring. Always consult your physician.

## 0.1.1 - 2026-12-04

First cloud-qualified prerelease.

### Added

- Live registered device and therapy report retrieval.
- Full report synchronization.
- Device count, report count and latest report date entities.
- Raw latest, minimum and maximum AHI entities.
- Experimental raw therapy measurement entities.
- Expanded regression coverage to 20 tests.

### Fixed

- Corrected the production API endpoint and report route.
- Corrected authentication to use the Cognito ID token.
- Request full report synchronization instead of default
  incremental responses.
- Restricted diagnostic exports to structural response metadata.

### Compatibility

- Existing account configuration and diagnostic entity IDs are retained.
- Installation and entity registration verified on Home Assistant Container.

### Known limitations

- Measurement units and some therapy field mappings remain unverified.
- Persistent report caching and incremental polling are not implemented.
- Broader device compatibility remains to be tested.
- Intended for informational monitoring only.

## 0.1.0 — 2026-12-04

Initial test release (API discovery, not production-qualified).

- Cognito SRP email/password authentication and token refresh.
- Candidate read-only devices and reports API requests.
- Home Assistant UI setup, reauthentication and hourly polling.
- Three diagnostic entities and redacted structural diagnostics.
- Standalone API probe, APK research documentation and offline tests.
- Supplied React Health branding and HACS metadata.

No therapy measurements, real-time status, or treatment controls are implemented. Live authentication and Home Assistant runtime testing are outstanding.
