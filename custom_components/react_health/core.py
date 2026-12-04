"""Experimental, read-only React Health transport and schema diagnostics."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from http.client import HTTPException
import threading
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

POOL_ID = "us-east-1_i5N4St6jR"
CLIENT_ID = "1mlgoc0slsm1os0euddt6citoh"
BASE_URL = "https://ohgh20rrb9.execute-api.us-east-1.amazonaws.com/prod/v1"
ROUTES = ("/devices", "/reports")
TOKEN_TYPES = ("id", "access")
MAX_BYTES = 8 * 1024 * 1024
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
KNOWN_FOLDED = {key.casefold(): key for key in sorted(KNOWN_KEYS)}


class AuthError(Exception):
    """Authentication did not succeed."""


class TransportError(Exception):
    """Network or protocol failure with a safe message."""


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

    def as_dict(self):
        return {"status": self.status, "outcome": self.outcome, "shape": self.shape}


class Client:
    """One account session; all vendor requests restricted to candidate GET routes."""

    def __init__(self, username, password, token_type="id", *, auth_factory=None, opener=None):
        if token_type not in TOKEN_TYPES:
            raise ValueError("Unsupported token selection")
        if not username.strip() or not password:
            raise ValueError("Email and password are required")
        self._username = username.strip()
        self._password = password
        self._token_type = token_type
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
        request = Request(BASE_URL + route, method="GET", headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/json",
            "User-Agent": "ReactHealthHA/0.1.0",
        })
        try:
            if self._opener is None:
                self._opener = build_opener(NoRedirect())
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
                return RouteResult(status, "json_received", shape)
        except HTTPError as exc:
            status = exc.code
            exc.close()
            return RouteResult(status, "http_error")
        except (URLError, TimeoutError, OSError, HTTPException):
            return RouteResult(None, "network_error")

    def poll(self):
        with self._lock:
            token = self._token()
            results = {route.strip("/"): self._get(route, token).as_dict() for route in ROUTES}
            return {"checked_at": datetime.now(timezone.utc).isoformat(), "routes": results}
