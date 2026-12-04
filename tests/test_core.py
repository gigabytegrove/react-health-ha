import io
import json
from pathlib import Path
import sys
import unittest
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "react_health"))
from core import AuthError, BASE_URL, Client, NoRedirect, TransportError, describe


class Auth:
    def __init__(self, pool, client, username):
        self.id_token = "id-test"
        self.access_token = "access-test"
        self.checks = 0

    def authenticate(self, password):
        if password == "reject":
            raise type("NotAuthorizedException", (Exception,), {})("private detail")

    def check_token(self):
        self.checks += 1


class Response(io.BytesIO):
    status = 200


class Opener:
    def __init__(self, outcomes):
        self.outcomes = iter(outcomes)
        self.requests = []

    def open(self, req, timeout):
        self.requests.append((req.full_url, req.get_method(), req.get_header("Authorization"), timeout))
        outcome = next(self.outcomes)
        if isinstance(outcome, Exception):
            raise outcome
        return Response(outcome)


def fixture():
    return b'{"reports":[{"reportDate":"2026-12-01","usageTime":42,"private@example.com":"private detail"}]}'


class CoreTests(unittest.TestCase):
    def test_redaction(self):
        result = json.dumps(describe(json.loads(fixture())))
        for secret in ("2026-12-01", "42", "private@example.com", "private detail"):
            self.assertNotIn(secret, result)
        self.assertIn('"usageTime"', result)
        self.assertIn('"other_fields": 1', result)

    def test_allowed_requests_and_refresh(self):
        opener = Opener([fixture()] * 4)
        client = Client("test@example.com", "test", auth_factory=Auth, opener=opener)
        self.assertEqual(client.poll()["routes"]["reports"]["outcome"], "json_received")
        client.poll()
        self.assertEqual(client._auth.checks, 1)
        self.assertEqual(opener.requests, [(BASE_URL + r, "GET", "Bearer id-test", 20) for r in ("/devices", "/reports") * 2])
        with self.assertRaises(ValueError):
            client._get("/profile/login", "token")

    def test_access_token(self):
        opener = Opener([b'[]', b'[]'])
        Client("test@example.com", "test", "access", auth_factory=Auth, opener=opener).poll()
        self.assertEqual(opener.requests[0][2], "Bearer access-test")

    def test_http_error_body_not_exposed(self):
        opener = Opener([HTTPError(BASE_URL, 403, "secret", {}, io.BytesIO(b"private")), b'invalid'])
        result = Client("test@example.com", "test", auth_factory=Auth, opener=opener).poll()
        self.assertEqual(result["routes"]["devices"]["status"], 403)
        self.assertEqual(result["routes"]["reports"]["outcome"], "invalid_json")
        self.assertNotIn("secret", json.dumps(result))

    def test_network_error(self):
        result = Client("test@example.com", "test", auth_factory=Auth, opener=Opener([URLError("private"), b'[]'])).poll()
        self.assertEqual(result["routes"]["devices"]["outcome"], "network_error")

    def test_bad_auth(self):
        with self.assertRaisesRegex(AuthError, "Cognito rejected"):
            Client("test@example.com", "reject", auth_factory=Auth).authenticate()

    def test_no_redirect(self):
        self.assertIsNone(NoRedirect().redirect_request(None, None, 302, "", {}, "https://elsewhere.example"))

    def test_large_response(self):
        from core import MAX_BYTES
        result = Client("test@example.com", "test", auth_factory=Auth, opener=Opener([b' ' * (MAX_BYTES + 1), b'[]'])).poll()
        self.assertEqual(result["routes"]["devices"]["outcome"], "response_too_large")

    def test_depth_limit(self):
        value = "secret"
        for _ in range(8):
            value = {"data": value}
        self.assertIn("depth_limit", json.dumps(describe(value)))


if __name__ == '__main__':
    unittest.main()
