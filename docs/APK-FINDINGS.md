# React Health Plus 5.8.5 — static inspection

## Input and method

- Source: user-supplied APKPure XAPK, package `e.lward.a3blunaqr`, version 5.8.5, version code 1793974110.
- XAPK SHA-256: `b0e4229ff080e09fdf003e91b9a250abde0010f0fe916a036efb40fa002a5a4d`.
- ARMv7 split `config.armeabi_v7a.apk` contains `lib/armeabi-v7a/libapp.so`; SHA-256 of that library: `55478f167f2e28e6e32670cc76f9edd2a867b3f9bc399142d72b455bf1c998ba`.
- ZIP manifest, asset names and printable native-library strings inspected. This is static string analysis, not full Dart AOT disassembly, runtime tracing or signature verification. Numeric suffixes on some extracted strings may be artifacts of the compiled representation.

## Observations

The manifest declares Internet, network-state, camera, notification and biometric permissions; no Bluetooth permissions were listed. That does not establish whether the CPAP itself provides local network interfaces. The app includes Flutter assets and compiled Dart code, Dio HTTP, AWS Amplify Cognito and Realm storage. QR scanning is present. Assets include Luna II, Luna G3 CPAP, Luna G3 BiPAP and Travel Luna imagery; this is not a verified compatibility list.

Cognito configuration includes a public app client ID and user pool ID (in `core.py`), region `us-east-1`, email usernames, `USER_SRP_AUTH`, hosted domain `rhpluslogin.reacthealth.com`, redirect `reacthealth://`, Google and Apple provider declarations, and ID/access token symbols. This is not evidence that every account can use direct SRP. The client ID is not a password or secret.

Observed URL literals:

- `https://ohgh20rrb9.execute-api.us-east-1.amazonaws.com/prod/v1` (production candidate used by the build)
- Other environment URLs were present; development and staging are excluded from the probe.
- `https://3b2go.com/api/patient` (separate candidate, excluded)

Observed route literals include `/devices`, `/reports`, `/devices/sync`, `/devices/validate`, `/profile`, `/profile-data`, `/profile/login`, `/scan-qr`, and `/ventilator-usage`. Only `/devices` and `/reports` are used, with a hypothesized GET method. No route-to-base call graph has been proven. The login/profile, device sync, registration and QR upload routes are deliberately excluded. Both `Bearer ` and token type names appear; the correct authorization header construction remains unverified.

App-specific class/file evidence:

- `core/auth/data/auth_api_service.dart`, `core/auth/data/amplify_service.dart`
- `core/http/interceptor/token_interceptor.dart`, `core/http/model/api_response.dart`
- `features/devices/data/devices_api_service.dart`, `features/devices/model/device.dart`
- `core/report/data/report_api_service.dart`, `core/report/data/report_repository.dart`
- `core/report/model/report_daily_stat.dart`, `report_daily_stat_v2.dart`, `report_daily_stat_v4.dart`, `report_daily_stat_v16.dart`, `therapy_settings.dart`
- Methods/symbols: `getDevices`, `getReports`, `getDailyStats`, `fetchDailyStats`, `syncReports`.

Potential metrics (names only, no verified wire format): `UsageTime`, `usageTime`, `AvgLeak`, `avgLeak`, `AvgPressure`, `avgPressure`, `avgPressureEpap`, `avgPressureIpap`, `ahiEc`, `reraIndex`, `leakTime`, `reportDate`, `deviceId`, `serialNumber`, `reportId`. App display strings include `Avg Leak (L/min)` and `Avg Pressure (cmH2O)`; these do not establish the raw API scale or units. Multiple report versions and local QR-derived records indicate parsing must be validated before exposing clinical measurements.

## Live qualification — 2026-12-04

Account-owner testing of 0.1.0 on Home Assistant Container confirmed installation of pycognito 2024.5.1 and successful Cognito SRP sign-in, with ID, access and refresh tokens returned. Both candidate GET routes, `/devices` and `/reports`, returned HTTP 403 with both ID and access bearer tokens. A subsequent ID-token diagnostic identified `ForbiddenException` and the response message `Forbidden`, with API Gateway request identifiers present.

AWS documents several causes of this response, including invalid/missing API key, disabled default execute-api endpoint and incorrect stage. The response does not prove which applies here: https://repost.aws/knowledge-center/api-gateway-troubleshoot-403-forbidden

Reinspection of the original XAPK confirmed that its only architecture-specific application binary is ARMv7 (32-bit); no ARM64 application split is included. The Flutter asset directory contains no standalone environment configuration file. The compiled snapshot contains both `/devices` and `/devices/`, the `EnvironmentConfig`, `ReportServer` and `TokenInterceptor` symbols, and an additional URL literal `https://bca4wi2iei.execute-api.us-east-1.amazonaws.com/Prod/`. The relationship between the latter address and the report/device call sites remains unproven. The existence of generic API-key symbols alone is not evidence that these routes require an API key.

The vendor's current mobile application privacy policy confirms that registered users can synchronize therapy usage from the cloud: https://rhcinfo.reacthealth.com/RHPlusPrivacyPolicyv3.html. No documented public patient-app API contract was located.

**Outstanding blocker:** recover the actual production endpoint and read-only request contract. The available environment lacks a compatible Flutter ARMv7 snapshot analyzer and direct vendor connectivity. No additional authenticated requests were made. Do not switch to speculative hosts, redistribute embedded credentials, or publish therapy sensor mappings before the contract is verified. Do not require phone traffic capture for this investigation.

## Exact URL literal verification — 2026-12-04

The ARM32 OneByteString length word was checked against the original XAPK, not just printable-string output. The primary URL begins at file offset 0x53cf4c. The secondary URL begins at 0x43cedc and ends with `/Prod/`; the following printable `2` is outside the string object. The exact legacy URL begins at 0x42cb74. The literal `/devices/` at 0x46e20c is distinct from `/devices` at 0x583f74. These are confirmed literals, not confirmed callable routes. No credentials were transferred to the secondary host and the production client configuration remains unchanged.

The r2flutter first-party support matrix identifies AArch64 as the actual analysis target (https://github.com/radareorg/r2flutter/blob/main/doc/support.md). The current container cannot resolve GitHub DNS for tool installation. The original APK is ARM32; the matching ARM64 binary has not been retrieved and authenticated request construction is still unresolved.

## Verification needed

Use the account owner's ordinary login and a populated account. Confirm whether the candidate routes return JSON, whether the report data is available independently of QR scans, how the server handles dates and pagination, and which token type is appropriate. If the first probe fails, investigate the actual request contract through static analysis or authorized observation of the owner's app traffic; do not brute-force routes or bypass authentication. Do not collect other accounts' data. A report date does not establish live machine activity.

## External implementation references

- https://pypi.org/project/pycognito/2024.5.1/
- https://contributors.home-assistant.io/core/integrations/file-structure/
- https://contributors.home-assistant.io/core/integrations/config-flow/
- https://contributors.home-assistant.io/architecture/core/data-updates/
- https://contributors.home-assistant.io/core/integrations/brands/
- https://hacs.dev/docs/publish/integration/
- https://play.google.com/store/apps/details?id=e.lward.a3blunaqr


## Qualification update - 2026-12-04

Earlier API discovery limitations have been superseded by ARM64
application analysis and successful live qualification.

- Both services use the authenticated API client.
- Device retrieval uses GET /devices.
- Report retrieval uses GET /devices/sync?allData=1.
- Cognito ID-token authorization returned HTTP 200.
- Both expected data arrays were validated.
- Home Assistant installation and entity registration passed.

The original investigation notes remain as historical development
evidence. Measurement units and broader model compatibility
remain unverified.
