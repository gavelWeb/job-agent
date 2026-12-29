import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.sources.adem_details import (
    discover_offer_endpoint,
    fetch_one,
)


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self.payload = payload
        self.text = text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, timeout=None):
        self.calls.append((url, timeout))
        response = self.responses.pop(0)
        return response


class TestAdemDetailsHTTP(unittest.TestCase):

    def test_discover_offer_endpoint(self):
        html = """
        <html>
          <div data-config='{"offerEndpoint":"/ctie/jobboard/offer?id=ABC123"}'>
          </div>
        </html>
        """
        session = FakeSession([FakeResponse(text=html)])

        endpoint = discover_offer_endpoint(session)

        self.assertEqual(
            endpoint,
            "/ctie/jobboard/offer?id=ABC123",
        )
        self.assertEqual(len(session.calls), 1)

    def test_discover_endpoint_fails_without_config(self):
        session = FakeSession([
            FakeResponse(text="<html><body>No config</body></html>")
        ])

        with self.assertRaises(RuntimeError):
            discover_offer_endpoint(session)

    def test_fetch_one_success_and_cache(self):
        detail = {
            "ref": "806558",
            "title": "Linux Administrator",
            "description": [{"text": "Manage Linux servers."}],
        }
        session = FakeSession([
            FakeResponse(payload=detail)
        ])

        with tempfile.TemporaryDirectory() as temp_dir:
            cache_path = Path(temp_dir) / "cache.jsonl"

            record = fetch_one(
                session=session,
                endpoint="/ctie/jobboard/offer?id=ABC123",
                reference="806558",
                cache_lock=__import__("threading").Lock(),
                cache_path=cache_path,
            )

            self.assertEqual(record["status"], "complete")
            self.assertEqual(record["attempts"], 1)
            self.assertEqual(record["detail"]["ref"], "806558")

            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            self.assertEqual(cached["reference"], "806558")
            self.assertEqual(cached["status"], "complete")

            self.assertIn("id=ABC123", session.calls[0][0])
            self.assertIn("ref=806558", session.calls[0][0])

    def test_fetch_one_retries_temporary_http_status(self):
        detail = {
            "ref": "806558",
            "description": "Vacancy description",
        }
        session = FakeSession([
            FakeResponse(status_code=503),
            FakeResponse(payload=detail),
        ])

        with tempfile.TemporaryDirectory() as temp_dir:
            cache_path = Path(temp_dir) / "cache.jsonl"

            with patch("app.sources.adem_details.time.sleep"):
                record = fetch_one(
                    session=session,
                    endpoint="/ctie/jobboard/offer?id=ABC123",
                    reference="806558",
                    cache_lock=__import__("threading").Lock(),
                    cache_path=cache_path,
                    retries=3,
                )

            self.assertEqual(record["status"], "complete")
            self.assertEqual(record["attempts"], 2)
            self.assertEqual(len(session.calls), 2)

    def test_fetch_one_rejects_reference_mismatch(self):
        session = FakeSession([
            FakeResponse(payload={
                "ref": "999999",
                "description": "Wrong vacancy",
            })
        ])

        with tempfile.TemporaryDirectory() as temp_dir:
            cache_path = Path(temp_dir) / "cache.jsonl"

            record = fetch_one(
                session=session,
                endpoint="/ctie/jobboard/offer?id=ABC123",
                reference="806558",
                cache_lock=__import__("threading").Lock(),
                cache_path=cache_path,
                retries=1,
            )

            self.assertEqual(record["status"], "failed")
            self.assertIn("Reference mismatch", record["error"])

    def test_fetch_one_marks_empty_description_incomplete(self):
        session = FakeSession([
            FakeResponse(payload={
                "ref": "806558",
                "description": [],
            })
        ])

        with tempfile.TemporaryDirectory() as temp_dir:
            cache_path = Path(temp_dir) / "cache.jsonl"

            record = fetch_one(
                session=session,
                endpoint="/ctie/jobboard/offer?id=ABC123",
                reference="806558",
                cache_lock=__import__("threading").Lock(),
                cache_path=cache_path,
            )

            self.assertEqual(record["status"], "incomplete")


if __name__ == "__main__":
    unittest.main()
