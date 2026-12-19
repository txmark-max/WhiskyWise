"""Unit tests for optional external barcode provider; no network calls."""
import os
import unittest
from unittest.mock import patch

import barcode_lookup as lookup


class BarcodeLookupTests(unittest.TestCase):
    @patch.dict(os.environ, {"EXTERNAL_BARCODE_LOOKUP": "true"})
    @patch.object(lookup, "_get_json")
    def test_open_food_facts_exact_match(self, get_json):
        get_json.return_value = {
            "status": 1,
            "product": {"code": "012345678905", "product_name": "Example Bourbon",
                        "brands": "Sample Distillery", "quantity": "750 ml"}
        }
        result = lookup.lookup_external_barcode("012345678905")
        self.assertEqual(result["name"], "Example Bourbon")
        self.assertEqual(result["source"], "open_food_facts")
        self.assertEqual(result["distillery"], "Sample Distillery")
        self.assertIsNone(result["abv"])

    @patch.dict(os.environ, {"EXTERNAL_BARCODE_LOOKUP": "true"})
    @patch.object(lookup, "_get_json")
    def test_fallback_to_upcitemdb(self, get_json):
        get_json.side_effect = [
            {"status": 0},
            {"code": "OK", "items": [{"ean": "012345678905", "title": "Sample Rye", "brand": "Sample"}]},
        ]
        result = lookup.lookup_external_barcode("012345678905")
        self.assertEqual(result["source"], "upcitemdb")
        self.assertEqual(get_json.call_count, 2)

    @patch.dict(os.environ, {"EXTERNAL_BARCODE_LOOKUP": "true"})
    @patch.object(lookup, "_get_json")
    def test_upca_matches_ean13_with_leading_zero(self, get_json):
        get_json.side_effect = [
            {"status": 0},
            {"code": "OK", "items": [{"ean": "0012345678905", "title": "Sample Bourbon"}]},
        ]
        result = lookup.lookup_external_barcode("012345678905")
        self.assertEqual(result["name"], "Sample Bourbon")

    @patch.dict(os.environ, {"EXTERNAL_BARCODE_LOOKUP": "true"})
    @patch.object(lookup, "_get_json")
    def test_reject_mismatched_upc(self, get_json):
        get_json.side_effect = [
            {"status": 0},
            {"code": "OK", "items": [{"ean": "000000000000", "title": "Wrong Item"}]},
        ]
        self.assertIsNone(lookup.lookup_external_barcode("012345678905"))

    @patch.dict(os.environ, {"EXTERNAL_BARCODE_LOOKUP": "false"})
    @patch.object(lookup, "_get_json")
    def test_disabled_does_not_contact_providers(self, get_json):
        self.assertIsNone(lookup.lookup_external_barcode("012345678905"))
        get_json.assert_not_called()

    @patch.object(lookup, "_get_json")
    def test_invalid_upc_does_not_contact_providers(self, get_json):
        self.assertIsNone(lookup.lookup_external_barcode("../../../etc/passwd"))
        get_json.assert_not_called()

    @patch.dict(os.environ, {"EXTERNAL_BARCODE_LOOKUP": "true"})
    @patch.object(lookup, "_get_json")
    def test_providers_unavailable(self, get_json):
        get_json.return_value = None
        self.assertIsNone(lookup.lookup_external_barcode("012345678905"))


if __name__ == "__main__":
    unittest.main()
