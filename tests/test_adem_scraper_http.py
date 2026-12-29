import json
import unittest
from unittest.mock import patch

from app.sources import adem


class FakeResponse:
    def __init__(self, text="", status_code=200):
        self.text = text
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(
                f"HTTP {self.status_code}"
            )


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.headers = {}

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        response = self.responses.pop(0)
        return response

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def ndjson(meta, items):
    return "\n".join([
        json.dumps({"type": "meta", **meta}),
        json.dumps({"type": "items", "items": items}),
    ])


class TestAdemHttpScraper(unittest.TestCase):

    def test_discovers_listing_config(self):
        config = {
            "endpoint": "/ctie/jobboard?id=example",
            "detailUrl": "/fr/jobboard/offre.html",
        }
        html = (
            '<div data-config=\''
            + json.dumps(config)
            + '\'></div>'
        )

        session = FakeSession([FakeResponse(html)])

        result = adem.discover_listing_config(session)

        self.assertEqual(result["endpoint"], config["endpoint"])
        self.assertEqual(result["detailUrl"], config["detailUrl"])

    def test_builds_detail_url_with_reference(self):
        result = adem.build_detail_url(
            "/fr/jobboard/offre.html",
            "807083",
        )

        self.assertIn("ref=807083", result)

    def test_parses_ndjson_listing(self):
        body = ndjson(
            {"total": 20, "page": 1, "pageCount": 1},
            [{"ref": "807083", "title": "Test vacancy"}],
        )

        response = FakeResponse(body)
        metadata, items = adem.parse_listing_response(response)

        self.assertEqual(metadata["total"], 20)
        self.assertEqual(items[0]["ref"], "807083")

    def test_rejects_invalid_ndjson(self):
        with self.assertRaises(RuntimeError):
            adem.parse_listing_response(
                FakeResponse("not-json")
            )

    def test_fetch_page_uses_page_parameter(self):
        body = ndjson(
            {"page": 1},
            [{"ref": "807083", "title": "Test vacancy"}],
        )
        session = FakeSession([FakeResponse(body)])

        result = adem.fetch_page(
            session,
            "/ctie/jobboard?id=example",
            1,
        )

        self.assertEqual(result[1][0]["ref"], "807083")
        self.assertEqual(
            session.calls[0][1]["params"],
            {"page": 1},
        )

    def test_fetch_page_returns_none_on_404(self):
        session = FakeSession([
            FakeResponse(status_code=404)
        ])

        result = adem.fetch_page(
            session,
            "/ctie/jobboard?id=example",
            2,
        )

        self.assertIsNone(result)

    def test_maps_api_item_to_existing_schema(self):
        item = {
            "ref": "807083",
            "title": "Employé polyvalent",
            "commune": "Walferdange",
            "domain": "Commerce",
            "publicationDate": "2026-12-28",
        }

        job = adem.normalize_job({
            "reference": item["ref"],
            "title": item["title"],
            "location": item["commune"],
            "sector": item["domain"],
            "publication_date": item["publicationDate"],
            "url": adem.build_detail_url(
                "/fr/jobboard/offre.html",
                item["ref"],
            ),
        })

        self.assertEqual(job["id"], "807083")
        self.assertEqual(job["reference"], "807083")
        self.assertEqual(job["location"], "Walferdange")
        self.assertEqual(job["sector"], "Commerce")
        self.assertEqual(job["publication_date"], "2026-12-28")
        self.assertEqual(job["source"], "adem")

    def test_rejects_empty_items_record(self):
        metadata, items = adem.parse_listing_response(
            FakeResponse(ndjson({"page": 1}, []))
        )

        self.assertEqual(items, [])


if __name__ == "__main__":
    unittest.main()
