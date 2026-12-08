"""contracts/ must match the code: re-export and compare, and validate the examples."""
import json
import unittest

from sv11.schemas import AdviceIn, AdviceOut
from tools.export_contracts import contract_files


class ContractTest(unittest.TestCase):
    def test_committed_contracts_are_current(self):
        for path, text in contract_files().items():
            self.assertTrue(path.exists(), f"{path.name} missing: run tools/export_contracts.py")
            self.assertEqual(path.read_text(encoding="utf-8"), text,
                             f"{path.name} is out of date: run tools/export_contracts.py and tell M1-M5 / M9-M10")

    def test_examples_validate(self):
        files = {p.name: p for p in contract_files()}
        AdviceIn.model_validate(json.loads(files["m11_advice_request.json"].read_text(encoding="utf-8")))
        AdviceOut.model_validate(json.loads(files["m11_advice_response.json"].read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
