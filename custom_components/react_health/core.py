"""Experimental, read-only React Health transport and schema diagnostics."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
import json
import math
from http.client import HTTPException
from pathlib import Path
import threading
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

VERSION = json.loads(
    Path(__file__).with_name("manifest.json").read_text(encoding="utf-8")
)["version"]
POOL_ID = "us-east-1_i5N4St6jR"
CLIENT_ID = "1mlgoc0slsm1os0euddt6citoh"
BASE_URL = "https://bca4wi2iei.execute-api.us-east-1.amazonaws.com/Prod"
ROUTES = ("/devices", "/devices/sync")
ROUTE_KEYS = dict(zip(ROUTES, ("devices", "reports")))
TOKEN_TYPES = ("id",)
MAX_BYTES = 32 * 1024 * 1024
# Strings observed in the supplied app; additional generic wrapper names are
# diagnostic hypotheses, not an asserted vendor response schema.
KNOWN_KEYS = frozenset({
    "devices", "reports", "data", "result", "results", "items", "message",
    "status", "statusCode", "nextToken", "nextPage", "pagination", "total",
    "deviceId", "serialNumber", "reportId", "reportDate", "usageTime",
    "avgLeak", "avgPressure", "avgPressureEpap", "avgPressureIpap", "ahiEc",
    "reraIndex", "leakTime", "leakAlert", "startDate", "endDate", "scanDate",
    "uploadDate", "dailyStats", "dailyStat", "therapySettings", "model",
    "manufacturer", "id", "name", "type", "date", "AHI", "ahi", "code",
})
DATE_KEYS = (
    "record_date", "report_date", "reportDate",
    "ReportDate", "date", "day",
)

RAW_FIELDS = {
    "duration_minutes": ("treat_minutes",),
    "ahi": ("ahi", "AHI"),
    "usage": ("usageTime", "UsageTime", "usage_time"),
    "leak": ("avgLeak", "AvgLeak", "avg_leak"),
    "pressure": ("avgPressure", "AvgPressure", "avg_pressure", "avg_treat_p"),
    "ipap": ("avgPressureIpap", "AvgPressureIpap", "avg_pressure_ipap", "avg_ipap"),
    "epap": ("avgPressureEpap", "AvgPressureEpap", "avg_pressure_epap", "avg_epap"),
    "rera": ("reraIndex", "rera_index"),
}

KNOWN_KEYS = KNOWN_KEYS.union(DATE_KEYS, *(RAW_FIELDS.values()))
KNOWN_FOLDED = {
    key.casefold(): key for key in sorted(KNOWN_KEYS)
}


def records(payload, key):
    if (
        not isinstance(payload, dict)
        or not isinstance(payload.get("data"), dict)
    ):
        raise ValueError("Invalid data envelope")

    rows = payload["data"].get(key)

    if (
        not isinstance(rows, list)
        or any(not isinstance(row, dict) for row in rows)
    ):
        raise ValueError("Invalid records array")

    return rows


def report_date(row):
    days = set()

    for key in DATE_KEYS:
        if key not in row or row[key] is None:
            continue

        value = row[key]

        if not isinstance(value, str):
            return None

        try:
            day = (
                date.fromisoformat(value)
                if len(value) == 10
                else datetime.fromisoformat(
                    value.replace("Z", "+00:00")
                ).date()
            )

        except ValueError:
            return None

        days.add(day)

    return next(iter(days)) if len(days) == 1 else None


def raw_number(row, aliases):
    values = [
        row[key]
        for key in aliases
        if key in row and row[key] is not None
    ]

    # The same field can arrive under two spellings. Equal values agree;
    # different values are ambiguous and are never guessed.
    if not values or any(value != values[0] for value in values[1:]):
        return None

    value = values[0]

    if (
        type(value) not in (int, float)
        or not 0 <= value <= 1e12
        or not math.isfinite(value)
    ):
        return None

    return value


def main_report(rows):
    """Choose the report that describes a night, or None when it is unclear.

    A night can contain several reports, such as a nap or a partial upload. The
    longest one is shown exactly as reported; values are never combined.
    """
    unique = [
        row for index, row in enumerate(rows)
        if row not in rows[:index]
    ]

    if len(unique) == 1:
        return unique[0]

    durations = [
        raw_number(row, RAW_FIELDS["duration_minutes"])
        for row in unique
    ]

    if any(value is None for value in durations):
        return None

    longest = max(durations)

    if durations.count(longest) != 1:
        return None

    return unique[durations.index(longest)]


def summarize(devices, reports):
    result = {
        "device_count": (
            len(devices) if devices is not None else None
        ),
        "report_count": (
            len(reports) if reports is not None else None
        ),
        "latest_date": None,
        "raw": {},
        "ahi_min": None,
        "ahi_max": None,
    }

    if not reports:
        return result

    dated = [
        (report_date(row), row)
        for row in reports
    ]

    valid_dates = [
        day for day, _ in dated
        if day is not None
    ]

    # One unreadable old report must not hide every current reading.
    latest = max(valid_dates) if valid_dates else None

    if latest is not None:
        result["latest_date"] = latest.isoformat()

    # These are account-level reports. An account keeps earlier machines, so
    # the number of registered devices does not affect them.
    ahis = [
        value for row in reports
        if (value := raw_number(row, RAW_FIELDS["ahi"])) is not None
    ]

    if ahis:
        result.update(
            ahi_min=min(ahis),
            ahi_max=max(ahis),
        )

    if latest is None:
        return result

    rows = [
        row for day, row in dated
        if day == latest
    ]

    if (report := main_report(rows)) is not None:
        result["raw"] = {
            name: value
            for name, aliases in RAW_FIELDS.items()
            if (value := raw_number(report, aliases)) is not None
        }

    return result


class AuthError(Exception):
    """Authentication did not succeed."""


class TransportError(Exception):
    """Network or protocol failure with a safe message."""


def refused(result):
    """Return whether the reports service refused the account's login."""
    return any(
        route["status"] in (401, 403)
        for route in result["routes"].values()
    )


def check_complete(result):
    """Raise unless every route returned usable data."""
    failed = {
        name: route["status"] or route["outcome"]
        for name, route in result["routes"].items()
        if route["outcome"] not in ("json_received", "not_requested")
    }

    if any(status == 401 for status in failed.values()):
        raise AuthError("React Health refused the account login")

    if failed:
        raise TransportError(
            "React Health reports unavailable: "
            + ", ".join(f"{name} {status}" for name, status in failed.items())
        )


class NoRedirect(HTTPRedirectHandler):
    """Do not forward account tokens to redirect destinations."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def describe(value, depth=0):
    """Return bounded structural metadata only, never scalar values or unknown keys."""
    if depth >= 5:
        return {"type": "depth_limit"}
    if isinstance(value, dict):
        fields = {}
        unknown = 0
        for key, item in value.items():
            safe_key = KNOWN_FOLDED.get(key.casefold())
            if safe_key is None:
                unknown += 1
            elif safe_key not in fields:
                fields[safe_key] = describe(item, depth + 1)
        return {"type": "object", "fields": fields, "other_fields": unknown}
    if isinstance(value, list):
        examples = []
        for item in value[:5]:
            shape = describe(item, depth + 1)
            if shape not in examples:
                examples.append(shape)
        return {"type": "array", "length": len(value), "sample_shapes": examples}
    if value is None:
        return {"type": "null"}
    if isinstance(value, bool):
        return {"type": "boolean"}
    if isinstance(value, (float, int)):
        return {"type": "number"}
    return {"type": "string"}


@dataclass(frozen=True)
class RouteResult:
    status: int | None
    outcome: str
    shape: dict | None = None
    rows: list | None = field(default=None, repr=False, compare=False)

    def as_dict(self):
        return {"status": self.status, "outcome": self.outcome, "shape": self.shape}


class Client:
    """One account session; all vendor requests restricted to candidate GET routes."""

    def __init__(self, username, password, token_type="id", *, auth_factory=None, opener=None):
        if token_type not in ("id", "access"):
            raise ValueError("Unsupported token selection")
        if not username.strip() or not password:
            raise ValueError("Email and password are required")
        self._username = username.strip()
        self._password = password
        self._token_type = "id"  # Accept legacy entries; use verified ID token.
        self._auth_factory = auth_factory
        self._auth = None
        self._opener = opener
        self._lock = threading.RLock()

    def _login(self):
        try:
            factory = self._auth_factory
            if factory is None:
                from pycognito import Cognito
                factory = Cognito
            auth = factory(POOL_ID, CLIENT_ID, username=self._username)
            auth.authenticate(password=self._password)
            if not auth.id_token or not auth.access_token:
                raise AuthError("Cognito did not return both tokens")
            self._auth = auth
        except AuthError:
            raise
        except Exception as exc:
            self._auth = None
            name = type(exc).__name__
            if name in {"NotAuthorizedException", "UserNotFoundException", "UserNotConfirmedException", "PasswordResetRequiredException", "ForceChangePasswordException", "SMSMFAChallengeException", "SoftwareTokenMFAChallengeException", "NewPasswordRequiredException"}:
                raise AuthError("Cognito rejected login or requires an account challenge") from None
            raise TransportError("Cognito authentication could not complete") from None

    def authenticate(self):
        with self._lock:
            self._login()

    def _token(self):
        if self._auth is None:
            self._login()
        else:
            try:
                self._auth.check_token()
            except Exception as exc:
                self._auth = None
                if type(exc).__name__ == "NotAuthorizedException":
                    # Recover from a revoked/expired refresh token once.
                    self._login()
                else:
                    raise TransportError("Cognito token refresh failed") from None
        token = getattr(self._auth, self._token_type + "_token", None)
        if not isinstance(token, str) or not token or "\r" in token or "\n" in token:
            raise AuthError("Cognito token unavailable")
        return token

    def _get(self, route, token):
        if route not in ROUTES:
            raise ValueError("Route not permitted")
        url = BASE_URL + route
        if route == "/devices/sync":
            url += "?allData=1"
        request = Request(url, method="GET", headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/json",
            "User-Agent": f"ReactHealthHA/{VERSION}",
        })
        try:
            if self._opener is None:
                self._opener = build_opener(ProxyHandler({}), NoRedirect())
            with self._opener.open(request, timeout=20) as response:
                status = response.status
                if status != 200:
                    return RouteResult(status, "unexpected_status")
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    return RouteResult(status, "response_too_large")
                try:
                    payload = json.loads(body)
                    shape = describe(payload)
                except (ValueError, UnicodeError, RecursionError):
                    return RouteResult(status, "invalid_json")
                try:
                    rows = records(payload, ROUTE_KEYS[route])
                except ValueError:
                    return RouteResult(status, "invalid_response", shape)

                return RouteResult(
                    status, "json_received", shape, rows
                )
        except HTTPError as exc:
            status = exc.code
            exc.close()
            return RouteResult(status, "http_error")
        except (URLError, TimeoutError, OSError, HTTPException):
            return RouteResult(None, "network_error")

    def poll(self):
        """Read every route, renewing a refused login once."""
        with self._lock:
            result = self._poll_once()

            if refused(result):
                self._auth = None
                result = self._poll_once()

            return result

    def _poll_once(self):
        with self._lock:
            token = self._token()
            results = {}
            rows = {}
            blocked = False

            for route in ROUTES:
                key = ROUTE_KEYS[route]

                item = (
                    RouteResult(None, "not_requested")
                    if blocked else self._get(route, token)
                )

                results[key] = item.as_dict()
                rows[key] = item.rows

                blocked = blocked or item.status in (401, 403, 429)

            return {
                "checked_at": datetime.now(timezone.utc).isoformat(),
                "routes": results,
                "summary": summarize(
                    rows["devices"],
                    rows["reports"],
                ),
            }
