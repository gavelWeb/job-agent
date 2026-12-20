import json
import tempfile
import unittest
from pathlib import Path

from app.sources.adem_details import (
    build_offer_url,
    extract_description,
    load_cache,
    map_detail,
    write_enriched,
)


class TestAdemDetails(unittest.TestCase):
    def test_build_offer_url_preserves_content_id_and_adds_reference(self):
        url = build_offer_url(
            "/ctie/jobboard/offer?id=CONTENT_ID",
            "806558",
        )
        self.assertIn("id=CONTENT_ID", url)
        self.assertIn("ref=806558", url)

    def test_extract_description_from_text_blocks(self):
        description = extract_description([
            {"text": "First paragraph"},
            {"content": "Second paragraph"},
        ])
        self.assertEqual(
            description,
            "First paragraph\n\nSecond paragraph",
        )

    def test_map_detail_preserves_listing_and_adds_details(self):
        listing = {
            "id": "806558",
            "reference": "806558",
            "source": "adem",
            "title": "Original title",
            "company": "Example S.A.",
            "location": "Mersch",
        }
        detail = {
            "ref": "806558",
            "title": "Linux Administrator",
            "commune": "Luxembourg",
            "contract": "CDI",
            "duration": "",
            "time": "Full-time",
            "hours": "40 hours",
            "description": [{"text": "Manage Linux servers."}],
            "languages": ["French", "English"],
            "skills": ["Linux", "Networking"],
        }

        result = map_detail(listing, detail)

        self.assertEqual(result["id"], "806558")
        self.assertEqual(result["source"], "adem")
        self.assertEqual(result["title"], "Linux Administrator")
        self.assertEqual(result["location"], "Luxembourg")
        self.assertEqual(result["description"], "Manage Linux servers.")
        self.assertEqual(result["detail_status"], "complete")
        self.assertIn("CDI", result["contract_type"])
        self.assertIn("40 hours", result["working_hours"])
        self.assertIn("Linux", result["requirements"])

    def test_empty_description_is_incomplete(self):
        result = map_detail(
            {"id": "123", "reference": "123", "title": "Example"},
            {"ref": "123", "description": []},
        )
        self.assertEqual(result["detail_status"], "incomplete")
        self.assertEqual(result["description"], "")

    def test_cache_uses_latest_record_for_reference(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            cache_path = Path(temp_dir) / "cache.jsonl"
            records = [
                {"reference": "123", "status": "failed"},
                {"reference": "123", "status": "complete"},
            ]
            cache_path.write_text(
                "".join(json.dumps(item) + "\n" for item in records),
                encoding="utf-8",
            )

            cache = load_cache(cache_path)
            self.assertEqual(cache["123"]["status"], "complete")

    def test_enriched_export_marks_uncached_listings_pending(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "enriched.json"
            listings = [{"id": "123", "reference": "123", "title": "Example"}]

            result = write_enriched(listings, {}, output_path)

            self.assertEqual(result[0]["detail_status"], "pending")
            self.assertTrue(output_path.exists())


if __name__ == "__main__":
    unittest.main()
