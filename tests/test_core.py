import io
import json
from pathlib import Path
import sys
import unittest
from urllib.error import HTTPError, URLError

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / "custom_components/react_health"
    ),
)

from core import (
    AuthError,
    BASE_URL,
    Client,
    NoRedirect,
    TransportError,
    VERSION,
    check_complete,
    describe,
    summarize,
    MAX_BYTES,
)


class Auth:
    def __init__(self, pool, client, username):
        self.id_token = "id-test"
        self.access_token = "access-test"
        self.checks = 0

    def authenticate(self, password):
        if password == "reject":
            raise type(
                "NotAuthorizedException",
                (Exception,),
                {},
            )("secret")

    def check_token(self):
        self.checks += 1


class Response(io.BytesIO):
    status = 200


class Opener:
    def __init__(self, outcomes):
        self.outcomes = iter(outcomes)
        self.requests = []

    def open(self, request, timeout):
        self.requests.append((
            request.full_url,
            request.get_method(),
            request.get_header("Authorization"),
        ))

        outcome = next(self.outcomes)

        if isinstance(outcome, Exception):
            raise outcome

        return Response(outcome)


def body(key, rows):
    return json.dumps({
        "message": "private message",
        "data": {key: rows},
    }).encode()


DEV = body("devices", [{"id": 1}])

REPORT = body("reports", [
    {
        "record_date": "2026-12-01",
        "ahi": 7,
        "private@example.com": "secret",
    },
    {
        "record_date": "2026-12-02",
        "ahi": 2,
        "avg_leak": 3,
    },
])


class Tests(unittest.TestCase):
    def client(self, outcomes, token="id"):
        opener = Opener(outcomes)

        return Client(
            "test@example.com",
            "test",
            token,
            auth_factory=Auth,
            opener=opener,
        ), opener

    def test_live_shape_and_legacy_token(self):
        client, opener = self.client(
            [DEV, REPORT, DEV, REPORT],
            "access",
        )

        result = client.poll()

        self.assertEqual(
            result["summary"]["device_count"], 1
        )
        self.assertEqual(
            result["summary"]["report_count"], 2
        )
        self.assertEqual(
            result["summary"]["latest_date"],
            "2026-12-02",
        )
        self.assertEqual(
            result["summary"]["raw"],
            {"ahi": 2, "leak": 3},
        )
        self.assertEqual(
            result["summary"]["ahi_max"], 7
        )

        client.poll()

        self.assertEqual(client._auth.checks, 1)

        self.assertEqual(
            opener.requests,
            [
                (BASE_URL + route + ("?allData=1" if route == "/devices/sync" else ""), "GET", "Bearer id-test")
                for route in (
                    "/devices",
                    "/devices/sync",
                ) * 2
            ],
        )

    def test_redaction(self):
        result = json.dumps(
            describe(json.loads(REPORT))
        )

        for value in (
            "private@example.com",
            "secret",
            "2026-12-01",
            "private message",
        ):
            self.assertNotIn(value, result)

    def test_route_restrictions(self):
        client, _ = self.client([])

        with self.assertRaises(ValueError):
            client._get("/profile/login", "token")

    def test_auth_rejection(self):
        with self.assertRaises(AuthError):
            Client(
                "test",
                "reject",
                auth_factory=Auth,
            ).authenticate()

    def test_http_error_stops(self):
        for code in (401, 403, 429):
            # A refused login is renewed once; other errors are not repeated.
            attempts = 2 if code in (401, 403) else 1
            client, opener = self.client([
                HTTPError(
                    BASE_URL,
                    code,
                    "secret",
                    {},
                    io.BytesIO(b"private"),
                )
                for _ in range(attempts)
            ])

            result = client.poll()

            self.assertEqual(
                result["routes"]["devices"]["status"],
                code,
            )
            self.assertEqual(
                result["routes"]["reports"]["outcome"],
                "not_requested",
            )
            self.assertEqual(len(opener.requests), attempts)
            self.assertNotIn(
                "secret",
                json.dumps(result),
            )

    def test_network(self):
        client, _ = self.client([
            URLError("secret"),
            REPORT,
        ])

        self.assertEqual(
            client.poll()["routes"]["devices"]["outcome"],
            "network_error",
        )

    def test_invalid_json(self):
        client, _ = self.client([DEV, b"invalid"])

        self.assertEqual(
            client.poll()["routes"]["reports"]["outcome"],
            "invalid_json",
        )

    def test_invalid_envelope(self):
        client, _ = self.client([
            DEV,
            b'{"reports":[]}',
        ])

        self.assertEqual(
            client.poll()["routes"]["reports"]["outcome"],
            "invalid_response",
        )

    def test_invalid_rows(self):
        client, _ = self.client([
            DEV,
            body("reports", ["invalid"]),
        ])

        self.assertEqual(
            client.poll()["routes"]["reports"]["outcome"],
            "invalid_response",
        )

    def test_large(self):
        client, _ = self.client([
            b" " * (MAX_BYTES + 1),
            REPORT,
        ])

        self.assertEqual(
            client.poll()["routes"]["devices"]["outcome"],
            "response_too_large",
        )

    def test_no_redirect(self):
        self.assertIsNone(
            NoRedirect().redirect_request(
                None,
                None,
                302,
                "",
                {},
                "https://elsewhere.example",
            )
        )

    def test_depth(self):
        value = "secret"

        for _ in range(8):
            value = {"data": value}

        self.assertIn(
            "depth_limit",
            json.dumps(describe(value)),
        )

    def test_ambiguous_date(self):
        result = summarize(
            [{}],
            [
                {"date": "2026-12-02", "ahi": 2},
                {"date": "2026-12-02", "ahi": 4},
            ],
        )

        self.assertEqual(result["raw"], {})

    def test_missing_date(self):
        result = summarize(
            [{}],
            [{"ahi": 2}, {"ahi": 4}],
        )

        self.assertIsNone(result["latest_date"])
        self.assertEqual(result["ahi_min"], 2)
        self.assertEqual(result["ahi_max"], 4)

    def test_multiple_devices(self):
        result = summarize(
            [{}, {}],
            [{"date": "2026-12-02", "ahi": 2}],
        )

        self.assertEqual(result["device_count"], 2)
        self.assertEqual(result["raw"], {"ahi": 2})
        self.assertEqual(result["ahi_min"], 2)

    def test_longest_report_describes_a_night(self):
        result = summarize([{}], [
            {"date": "2026-12-02", "ahi": 9, "treat_minutes": 40},
            {"date": "2026-12-02", "ahi": 2, "treat_minutes": 420},
        ])

        self.assertEqual(
            result["raw"], {"ahi": 2, "duration_minutes": 420}
        )

    def test_equally_long_reports_are_not_guessed(self):
        result = summarize([{}], [
            {"date": "2026-12-02", "ahi": 9, "treat_minutes": 60},
            {"date": "2026-12-02", "ahi": 2, "treat_minutes": 60},
        ])

        self.assertEqual(result["raw"], {})

    def test_repeated_identical_report_counts_once(self):
        report = {"date": "2026-12-02", "ahi": 2}
        result = summarize([{}], [report, dict(report)])

        self.assertEqual(result["raw"], {"ahi": 2})

    def test_unreadable_old_report_does_not_hide_current_reading(self):
        result = summarize([{}], [
            {"date": None, "ahi": None},
            {"date": "2026-12-02", "ahi": 2},
        ])

        self.assertEqual(result["latest_date"], "2026-12-02")
        self.assertEqual(result["raw"], {"ahi": 2})
        self.assertEqual(result["ahi_max"], 2)

    def test_agreeing_aliases(self):
        result = summarize(
            [{}],
            [{"date": "2026-12-02", "ahi": 2, "AHI": 2}],
        )

        self.assertEqual(result["raw"], {"ahi": 2})

    def test_expired_login_is_renewed_once(self):
        client, opener = self.client([
            HTTPError(BASE_URL, 401, "expired", {}, io.BytesIO()),
            DEV,
            REPORT,
        ])

        result = client.poll()

        check_complete(result)
        self.assertEqual(len(opener.requests), 3)

    def test_failed_polls_are_not_successes(self):
        for code, error in (
            (401, AuthError), (403, TransportError),
            (429, TransportError), (500, TransportError),
        ):
            client, _ = self.client([
                HTTPError(BASE_URL, code, "secret", {}, io.BytesIO())
                for _ in range(2)
            ])

            with self.assertRaises(error) as caught:
                check_complete(client.poll())

            self.assertNotIn("secret", str(caught.exception))

    def test_partial_failure_is_not_a_success(self):
        client, _ = self.client([DEV, URLError("offline")])

        with self.assertRaises(TransportError):
            check_complete(client.poll())

    def test_version_comes_from_the_manifest(self):
        component = (
            Path(__file__).resolve().parents[1]
            / "custom_components/react_health"
        )
        manifest = json.loads((component / "manifest.json").read_text())

        self.assertEqual(VERSION, manifest["version"])
        self.assertTrue(manifest["codeowners"])

        for path in component.glob("*.py"):
            self.assertNotIn(manifest["version"], path.read_text())

    def test_bad_values(self):
        result = summarize(
            [{}],
            [{
                "date": "2026-12-02",
                "ahi": True,
                "avgLeak": float("nan"),
                "usageTime": float("inf"),
            }],
        )

        self.assertEqual(result["raw"], {})
        self.assertIsNone(result["ahi_min"])

    def test_empty(self):
        result = summarize([], [])

        self.assertEqual(result["report_count"], 0)
        self.assertIsNone(result["latest_date"])

    def test_conflicting_aliases(self):
        result = summarize(
            [{}],
            [{
                "date": "2026-12-02",
                "ahi": 1,
                "AHI": 2,
            }],
        )

        self.assertEqual(result["raw"], {})

    def test_conflicting_dates(self):
        result = summarize(
            [{}],
            [{
                "date": "2026-12-02",
                "record_date": "2026-12-01",
                "ahi": 1,
            }],
        )

        self.assertIsNone(result["latest_date"])

    def test_failed_data(self):
        result = summarize(None, None)

        self.assertIsNone(result["report_count"])
        self.assertIsNone(result["device_count"])


if __name__ == "__main__":
    unittest.main()
