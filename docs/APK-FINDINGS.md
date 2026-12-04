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
