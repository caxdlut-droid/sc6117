"""Fake OpenAI client for offline tests: answers in the M11 schema and cites ids from the case."""
from __future__ import annotations

import json
import re
from types import SimpleNamespace

ID_LINE = re.compile(r"^\[([^\]]+)\] ", re.M)


class FakeOpenAI:
    """verdicts: one per call, cycled. bad_first: the first call cites an unknown id (exercises the retry)."""

    def __init__(self, verdicts=("drop", "drop", "drop"), confidence="high", bad_first=False, fail=False):
        self.verdicts, self.confidence, self.bad_first, self.fail = list(verdicts), confidence, bad_first, fail
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, *, model, temperature, messages, response_format):
        self.calls.append({"model": model, "temperature": temperature, "messages": messages,
                           "response_format": response_format})
        if self.fail:
            raise ValueError("fake API failure")
        user = messages[1]["content"]
        ids = ID_LINE.findall(user)
        n = len(self.calls) - 1
        v = self.verdicts[n % len(self.verdicts)]
        cite = ids[:2] if not (self.bad_first and n == 0) else ["NOT-A-REAL-ID"]
        out = {"verdict": v, "confidence": self.confidence,
               "reasons": [{"claim": f"Fake reason for {v}", "evidence_ids": cite}],
               "counter_evidence": [{"claim": "Fake counterargument", "evidence_ids": ids[-1:]}],
               "pivot_target": "Keep the use case and revisit the pricing model" if v == "pivot" else None,
               "pivot_evidence_ids": ids[:1] if v == "pivot" else [],
               "key_gaps": ["fake gap"], "next_steps": ["fake step"]}
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(out)))],
                               usage=SimpleNamespace(prompt_tokens=1000, completion_tokens=200))
