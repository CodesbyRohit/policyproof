#!/usr/bin/env python3
"""Offline tests only; never invokes gcloud or contacts the network."""

import io
import json
import unittest
import urllib.error
from unittest.mock import Mock
import lookup_context_evidence as app

PROJECT, LOCATION = "test-project", "us"
ENTRY = f"projects/{PROJECT}/locations/{LOCATION}/entryGroups/@bigquery/entries/bigquery.googleapis.com/projects/{PROJECT}/datasets/sample/tables/rules"


class ContextTests(unittest.TestCase):
    def call(self, data):
        opener = Mock()
        opener.open.return_value = io.BytesIO(json.dumps(data).encode())
        receipt = app.capture(PROJECT, LOCATION, ENTRY, token_provider=lambda: "test-token", opener=opener)
        return receipt, opener.open.call_args.args[0]

    def test_checks_endpoint_and_omits_private_response(self):
        receipt, request = self.call({"context": "private fixture"})
        self.assertEqual(receipt["status"], "nonempty-context")
        self.assertEqual(receipt["context_characters"], 15)
        self.assertNotIn("private fixture", json.dumps(receipt))
        self.assertNotIn(PROJECT, json.dumps(receipt))
        self.assertNotIn("test-token", json.dumps(receipt))
        self.assertEqual(request.full_url, f"{app.HOST}/v1/projects/{PROJECT}/locations/us:lookupContext")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(json.loads(request.data)["resources"], [ENTRY])

    def test_cross_project_and_invalid_location_rejected_before_auth(self):
        token = Mock()
        for target, location in [(ENTRY.replace(PROJECT, "other-project"), "us"), (ENTRY, "../x")]:
            with self.assertRaises(app.LookupError):
                app.capture(PROJECT, location, target, token_provider=token)
        token.assert_not_called()

    def test_empty_and_malformed_payload(self):
        for data in ({}, {"context": "   "}, {"context": []}, []):
            with self.subTest(data=data), self.assertRaises(app.LookupError):
                self.call(data)

    def test_http_error_does_not_disclose_data_or_fallback(self):
        opener = Mock()
        opener.open.side_effect = urllib.error.HTTPError("https://example.test", 403, "private", {}, None)
        with self.assertRaisesRegex(app.LookupError, r"^LookupContext failed \(HTTP 403\); no evidence captured\.$"):
            app.capture(PROJECT, LOCATION, ENTRY, token_provider=lambda: "test-token", opener=opener)

    def test_redirect_blocking(self):
        self.assertIsNone(app.NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.test"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
