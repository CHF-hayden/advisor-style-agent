import json
import tempfile
import unittest
from pathlib import Path

from llm.review_batches import load_review_queue


class ReviewBatchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = {"id": "s1", "citation": "虚构批注甲", "attribution": "synthetic"}
        self.rule = {
            "id": "r1",
            "source_id": "s1",
            "field": "tone",
            "scope": "中文讨论段",
            "rule": "说明另一种可能的解释。",
            "evidence": "虚构批注甲的第一句",
            "rationale": "帮助读者判断推断的适用范围。",
            "confidence": "low",
        }

    def write_batch(self, name, profile_id="demo", **changes):
        batch = {
            "profile_id": profile_id,
            "sources": [self.source],
            "candidates": [{**self.rule, **changes}],
        }
        folder = self.root / "demo"
        folder.mkdir(exist_ok=True)
        (folder / name).write_text(json.dumps(batch, ensure_ascii=False), encoding="utf-8")

    def test_empty_queue_does_not_create_files_or_folders(self):
        self.assertEqual(load_review_queue("demo", self.root), [])
        self.assertEqual(list(self.root.iterdir()), [])

    def test_first_batch_keeps_source_and_scope_when_source_is_repeated(self):
        self.write_batch("001.json")
        self.write_batch("002.json", id="r2", rule="重复材料中的其他建议。")
        item, = load_review_queue("demo", self.root)
        self.assertEqual(item["id"], "r1")
        self.assertEqual(item["source"], self.source)
        self.assertIn(self.rule["scope"], item["guidance"])
        self.assertIn(self.rule["rule"], item["guidance"])

    def test_invalid_source_field_or_profile_is_rejected(self):
        for changes in ({"source_id": "missing"}, {"field": "profile_id"}, {"profile_id": "other"}):
            with self.subTest(**changes):
                self.write_batch("001.json", **changes)
                with self.assertRaises(ValueError):
                    load_review_queue("demo", self.root)
