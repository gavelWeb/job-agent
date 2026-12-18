import unittest

from app.sources.adem import is_unavailable, normalize_job


class TestAdemScraper(unittest.TestCase):
    def test_normalizes_reference_as_stable_external_id(self):
        job = normalize_job({
            "reference": "803681",
            "title": "Linux Administrator",
            "company": "Example S.A.",
            "location": "Mersch",
            "url": "/fr/jobboard/offre/803681",
            "sector": "INFORMATIQUE",
            "publication_date": "17/12/2026",
        }, scraped_at="2026-12-18T10:00:00+00:00")

        self.assertEqual(job["id"], "803681")
        self.assertEqual(job["source"], "adem")
        self.assertEqual(job["url"], "https://adem.public.lu/fr/jobboard/offre/803681")
        self.assertEqual(job["company"], "Example S.A.")

    def test_uses_url_slug_when_reference_is_missing(self):
        job = normalize_job({
            "title": "Technicien informatique",
            "url": "https://adem.public.lu/fr/jobboard/offre/technicien-123",
        })
        self.assertEqual(job["id"], "technicien-123")

    def test_rejects_cards_without_title_or_identity(self):
        self.assertIsNone(normalize_job({"title": "", "reference": "12345"}))
        self.assertIsNone(normalize_job({"title": "Linux Administrator"}))

    def test_detects_french_and_english_outage_messages(self):
        self.assertTrue(is_unavailable(
            "Les offres d’emploi ne peuvent pas être affichées pour le moment."
        ))
        self.assertTrue(is_unavailable(
            "Job offers cannot be displayed at the moment. Please try again later."
        ))
        self.assertFalse(is_unavailable("2618 offres d'emploi"))


if __name__ == "__main__":
    unittest.main()
