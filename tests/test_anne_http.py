import os
import unittest
from unittest.mock import patch

from ingest.anne_http import NoRedirect, api_request


@patch.dict(os.environ, {"ANNE_CLIENT_KEY": "test-client", "ANNE_API_KEY": "test-person"}, clear=True)
class AnneHttpTests(unittest.TestCase):
    def test_direct_credentials(self):
        req = api_request("/event?perPage=5")
        self.assertEqual(req.full_url, "https://anne-api.oefol.at/v1/event?perPage=5")
        self.assertEqual(req.get_header("X-client-key"), "test-client")
        self.assertIsNone(req.get_header("X-api-key"))
        self.assertIsNone(req.get_header("X-client-id"))
        protected = api_request("/user", protected=True)
        self.assertEqual(protected.get_header("X-client-key"), "test-client")
        self.assertEqual(protected.get_header("X-api-key"), "test-person")
        del os.environ["ANNE_API_KEY"]
        with self.assertRaises(RuntimeError):
            api_request("/user", protected=True)

    def test_gateway_only_receives_bearer(self):
        os.environ.update(ANNE_BASE_URL="https://gateway.test/v1/", ANNE_GATEWAY_TOKEN="token")
        for path in ("/event", "/user", "/eligibility/123"):
            req = api_request(path, protected=path != "/event")
            self.assertEqual(req.get_header("Authorization"), "Bearer token")
            self.assertIsNone(req.get_header("X-client-key"))
            self.assertIsNone(req.get_header("X-api-key"))
        self.assertEqual(req.full_url, "https://gateway.test/eligibility/123")

    def test_reject_unsafe_destinations_and_missing_credentials(self):
        for url in ["http://anne-api.oefol.at/v1", "https://other.test/v1"]:
            os.environ["ANNE_BASE_URL"] = url
            with self.assertRaises(RuntimeError):
                api_request("/event")
        del os.environ["ANNE_BASE_URL"], os.environ["ANNE_CLIENT_KEY"]
        with self.assertRaises(RuntimeError):
            api_request("/event")
        os.environ["ANNE_GATEWAY_TOKEN"] = "token"
        with self.assertRaises(RuntimeError):
            api_request("/event")
        self.assertIsNone(NoRedirect().redirect_request(None, None, 302, "", {}, "https://other.test"))
