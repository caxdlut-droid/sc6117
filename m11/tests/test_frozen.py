"""The development-set scores hold only for the exact evaluated prompt, renderer, schema and rules."""
import hashlib
import inspect
import json
import unittest
from pathlib import Path

from sv11 import prompts
from sv11.config import Settings

# SHA-256 of the evaluated files (M11_English_v3_evaluated, frozen on 2026-12-02)
PROMPT = "fe28ddd2f3327238a41deed6c904096b8522f93bf33bc765d948bb7cee6f777e"
RENDER = "a655dbb1f79e0e466a0049e50976189d193bdb3d5fcf0370a6f16c9b1639a0da"
SCHEMA = "1ef12b9662f0cf7715458826ddf3bd2ab4d52e23315b726951087fea28edc894"
RULES = "3d0b2061292be9b8939254c1e80e1a52faa509bd15459e45a791d099b590530f"


def sha(x: bytes) -> str:
    return hashlib.sha256(x).hexdigest()


class FrozenTest(unittest.TestCase):
    def test_prompt_renderer_schema_rules_unchanged(self):
        self.assertEqual(prompts.PROMPT_VERSION, "m11_v3")
        self.assertEqual(sha(prompts.M11_V3_SYSTEM.encode()), PROMPT)
        self.assertEqual(sha(inspect.getsource(prompts.render_case).encode()), RENDER)
        self.assertEqual(sha(json.dumps(prompts.M11_SCHEMA, sort_keys=True).encode()), SCHEMA)
        self.assertEqual(sha((Path(__file__).resolve().parent.parent / "sv11" / "rules.py").read_bytes()), RULES)

    def test_default_settings_are_the_evaluated_ones(self):
        s = Settings()
        self.assertEqual((s.model, s.temperature, s.runs), ("gpt-4.1-mini", 0.2, 3))


if __name__ == "__main__":
    unittest.main()
