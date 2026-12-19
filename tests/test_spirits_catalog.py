import os
import tempfile
import unittest
from unittest.mock import patch
from barcode_lookup import _spirits_catalog

class CatalogTests(unittest.TestCase):
    def test_weller(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "catalog.csv")
            with open(path, "w") as f:
                f.write("088004025748,Weller Reserve 7YR Bourbon,90,750\n")
            with patch.dict(os.environ, {"SPIRITS_CATALOG_PATH": path}):
                result = _spirits_catalog("0088004025748")
                self.assertEqual(result["abv"], 45)
                self.assertEqual(result["quantity"], "750 mL")
                self.assertIsNone(_spirits_catalog("088004025749"))
