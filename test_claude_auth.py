"""Offline tests for claude_auth.py: the API-key path, GitHub's identity token, and (when the Claude SDK is
installed) keyless sign-in end to end against a fake GitHub token service and Claude API on 127.0.0.1.

    python3 test_claude_auth.py        # the keyless tests skip themselves without the SDK
"""
import importlib.util
import json
import os
import sys
import threading
import unittest
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import claude_auth  # noqa: E402

ENV = ["ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_FEDERATION_RULE_ID", "ANTHROPIC_ORGANIZATION_ID",
       "ANTHROPIC_SERVICE_ACCOUNT_ID", "ANTHROPIC_WORKSPACE_ID", "ACTIONS_ID_TOKEN_REQUEST_URL",
       "ACTIONS_ID_TOKEN_REQUEST_TOKEN", "ANTHROPIC_IDENTITY_TOKEN_FILE", "ANTHROPIC_BASE_URL"]
HAS_SDK = importlib.util.find_spec("anthropic") is not None
FAKE_JWT = "eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiJyZXBvOkppYXlpaHVhMjAwMS9jc3AtZGlnZXN0In0.c2lnbmF0dXJl"
BODY = {"model": "claude-haiku-5-5", "max_tokens": 5, "messages": [{"role": "user", "content": "hi"}]}


class Base(unittest.TestCase):
    def setUp(self):
        self._saved = {k: os.environ.pop(k) for k in ENV if k in os.environ}
        claude_auth._client = None

    def tearDown(self):
        for k in ENV:
            os.environ.pop(k, None)
        os.environ.update(self._saved)
        claude_auth._client = None


class Credential(Base):
    def test_a_key(self):
        os.environ["ANTHROPIC_API_KEY"] = "sk-ant-test"
        self.assertEqual(claude_auth.credential(), "sk-ant-test")
        self.assertEqual(claude_auth.describe("sk-ant-test"), "API key")

    def test_an_empty_key_is_none(self):  # what GitHub passes for a missing secret
        os.environ["ANTHROPIC_API_KEY"] = ""
        self.assertIsNone(claude_auth.credential())
        self.assertEqual(claude_auth.describe(None), "none")

    def test_keyless_wins_over_a_leftover_key(self):
        os.environ.update(ANTHROPIC_API_KEY="sk-ant-old", ANTHROPIC_FEDERATION_RULE_ID="fdrl_x",
                          ANTHROPIC_ORGANIZATION_ID="org")
        self.assertEqual(claude_auth.credential(), claude_auth.FEDERATION)
        self.assertEqual(claude_auth.describe(claude_auth.FEDERATION), "workload identity federation (identity token file)")
        os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"] = "https://gh.example/token"
        self.assertEqual(claude_auth.describe(claude_auth.FEDERATION), "workload identity federation (GitHub OIDC)")

    def test_half_set_up_keyless_is_ignored(self):
        os.environ.update(ANTHROPIC_API_KEY="sk-ant-test", ANTHROPIC_FEDERATION_RULE_ID="fdrl_x")
        self.assertEqual(claude_auth.credential(), "sk-ant-test")


class FakeResp:
    def __init__(self, data):
        self.data = data

    def read(self):
        return json.dumps(self.data).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class KeyPath(Base):
    def test_the_request_is_unchanged(self):
        seen = {}

        def fake(req, timeout=None):
            seen.update(url=req.full_url, headers={k.lower(): v for k, v in req.header_items()},
                        body=json.loads(req.data), timeout=timeout)
            return FakeResp({"content": [{"type": "text", "text": "hi"}], "stop_reason": "end_turn"})

        with mock.patch("urllib.request.urlopen", fake):
            r = claude_auth.post(BODY, "sk-ant-test", betas=["b1", "b2"], timeout=7)
        self.assertEqual(r["content"][0]["text"], "hi")
        self.assertEqual(seen["url"], "https://api.anthropic.com/v1/messages")
        self.assertEqual(seen["headers"]["x-api-key"], "sk-ant-test")
        self.assertEqual(seen["headers"]["anthropic-version"], "2023-06-01")
        self.assertEqual(seen["headers"]["anthropic-beta"], "b1,b2")
        self.assertEqual(seen["body"], BODY)
        self.assertEqual(seen["timeout"], 7)


class GitHubToken(Base):
    def _url_asked(self, url):
        os.environ.update(ACTIONS_ID_TOKEN_REQUEST_URL=url, ACTIONS_ID_TOKEN_REQUEST_TOKEN="runner-token")
        seen = {}

        def fake(req, timeout=None):
            seen.update(url=req.full_url, auth=req.get_header("Authorization"))
            return FakeResp({"value": FAKE_JWT})

        with mock.patch("urllib.request.urlopen", fake):
            self.assertEqual(claude_auth.github_oidc_token(), FAKE_JWT)
        self.assertEqual(seen["auth"], "Bearer runner-token")
        return seen["url"]

    def test_audience_joins_githubs_own_query(self):
        self.assertEqual(self._url_asked("https://gh.example/token?api-version=2.0"),
                         "https://gh.example/token?api-version=2.0&audience=https%3A%2F%2Fapi.anthropic.com")

    def test_audience_without_a_query(self):
        self.assertEqual(self._url_asked("https://gh.example/token"),
                         "https://gh.example/token?audience=https%3A%2F%2Fapi.anthropic.com")


class FakeServices(BaseHTTPRequestHandler):
    """127.0.0.1 stand-in for GitHub's token service (GET) and the Claude API (token exchange, messages)."""
    log, fail_exchange, fail_messages = [], False, False

    def log_message(self, *a):
        pass

    def _send(self, code, data):
        b = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        FakeServices.log.append(("github", self.path, {k.lower(): v for k, v in self.headers.items()}))
        self._send(200, {"value": FAKE_JWT})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        FakeServices.log.append((self.path, body, {k.lower(): v for k, v in self.headers.items()}))
        if self.path == "/v1/oauth/token":
            if FakeServices.fail_exchange:
                return self._send(401, {"type": "error", "error": {"type": "authentication_error",
                                                                    "message": "identity token does not match the federation rule"}})
            return self._send(200, {"access_token": "access-123", "token_type": "Bearer", "expires_in": 600})
        if self.path == "/v1/messages":
            if FakeServices.fail_messages:
                return self._send(429, {"type": "error", "error": {"type": "rate_limit_error", "message": "slow down"}})
            return self._send(200, {"id": "msg_1", "type": "message", "role": "assistant", "model": body.get("model"),
                                    "content": [{"type": "text", "text": "ok"}], "stop_reason": "end_turn",
                                    "stop_details": None, "usage": {"input_tokens": 3, "output_tokens": 1}})
        self._send(404, {"type": "error", "error": {"type": "not_found_error", "message": self.path}})


@unittest.skipUnless(HAS_SDK, "the Claude SDK isn't installed (only keyless sign-in needs it)")
class Keyless(Base):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), FakeServices)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        super().setUp()
        FakeServices.log, FakeServices.fail_exchange, FakeServices.fail_messages = [], False, False
        os.environ.update(ANTHROPIC_BASE_URL=self.base, ANTHROPIC_API_KEY="sk-ant-old",
                          ANTHROPIC_FEDERATION_RULE_ID="fdrl_test", ANTHROPIC_ORGANIZATION_ID="00000000-0000-4000-8000-000000000000",
                          ANTHROPIC_SERVICE_ACCOUNT_ID="svac_test",
                          ACTIONS_ID_TOKEN_REQUEST_URL=self.base + "/github-token?api-version=2.0",
                          ACTIONS_ID_TOKEN_REQUEST_TOKEN="runner-token")

    def test_signs_in_with_github_and_sends_the_same_body(self):
        r = claude_auth.post(BODY, claude_auth.credential(), betas=["server-side-fallback-2026-07-01"])
        self.assertIsInstance(r, dict)
        self.assertEqual(r["content"][0]["text"], "ok")
        self.assertEqual([e[0] for e in FakeServices.log], ["github", "/v1/oauth/token", "/v1/messages"])
        _, path, gh = FakeServices.log[0]
        self.assertIn("audience=https%3A%2F%2Fapi.anthropic.com", path)
        self.assertEqual(gh["authorization"], "Bearer runner-token")
        _, ex, _ = FakeServices.log[1]
        self.assertEqual(ex["grant_type"], "urn:ietf:params:oauth:grant-type:jwt-bearer")
        self.assertEqual(ex["assertion"], FAKE_JWT)
        self.assertEqual((ex["federation_rule_id"], ex["organization_id"], ex["service_account_id"]),
                         ("fdrl_test", "00000000-0000-4000-8000-000000000000", "svac_test"))
        _, msg, h = FakeServices.log[2]
        self.assertEqual(msg, BODY)
        self.assertEqual(h["authorization"], "Bearer access-123")
        self.assertNotIn("x-api-key", h)  # a leftover key never leaves the runner
        self.assertEqual(set(h["anthropic-beta"].split(",")), {"server-side-fallback-2026-07-01", "oauth-2025-04-20"})

    def test_one_sign_in_for_many_calls(self):
        for _ in range(3):
            claude_auth.post(BODY, claude_auth.credential())
        paths = [e[0] for e in FakeServices.log]
        self.assertEqual((paths.count("/v1/oauth/token"), paths.count("/v1/messages")), (1, 3))

    def test_an_api_error_is_an_http_error(self):
        FakeServices.fail_messages = True
        with self.assertRaises(urllib.error.HTTPError) as c:
            claude_auth.post(BODY, claude_auth.credential())
        self.assertEqual(c.exception.code, 429)
        self.assertIn("rate_limit_error", c.exception.read().decode())

    def test_a_refused_sign_in_is_a_401(self):
        FakeServices.fail_exchange = True
        with self.assertRaises(urllib.error.HTTPError) as c:
            claude_auth.post(BODY, claude_auth.credential())
        self.assertEqual(c.exception.code, 401)
        self.assertNotIn("/v1/messages", [e[0] for e in FakeServices.log])

    def test_judge_gives_up_at_once_like_with_a_bad_key(self):
        import judge
        FakeServices.fail_exchange = True
        with mock.patch("time.sleep") as slept, self.assertRaises(judge.JudgeError) as c:
            judge._post(BODY, claude_auth.credential())
        self.assertIn("HTTP 401", str(c.exception))
        slept.assert_not_called()

    def test_digester_call(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "review"))
        import digester
        self.assertEqual(digester.credential(), claude_auth.FEDERATION)
        self.assertEqual(digester._text_of(digester._api_call(BODY, digester.credential())), "ok")


if __name__ == "__main__":
    unittest.main(verbosity=2)
