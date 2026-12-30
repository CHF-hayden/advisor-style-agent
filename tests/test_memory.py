from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from llm import memory_retriever as retrieval
from llm import profile_manager as profiles
from llm import revision_memory_manager as revisions
from llm import zotero_metadata_ingestor as zotero
from llm.rewrite_engine import build_rewrite_with_profile_result


class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.profile_dir = root / "profiles"
        self.revision_dir = root / "revision_memory"
        for module, name, path in (
            (profiles, "PROFILE_DIR", self.profile_dir),
            (profiles, "REVISION_MEMORY_DIR", self.revision_dir),
            (retrieval, "PROFILE_DIR", self.profile_dir),
            (retrieval, "REVISION_MEMORY_DIR", self.revision_dir),
            (revisions, "REVISION_MEMORY_DIR", self.revision_dir),
            (zotero, "PROFILE_DIR", self.profile_dir),
        ):
            patcher = patch.object(module, name, path)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_chinese_profiles_are_distinct_and_example_stays_read_only(self):
        profiles.save_profile("导师甲", profiles.create_empty_profile("导师甲"))
        profiles.save_profile("导师乙", profiles.create_empty_profile("导师乙"))
        self.assertEqual(profiles.list_profiles(), ["example_supervisor", "导师乙", "导师甲"])
        self.assertNotEqual(profiles.default_profile_path("导师甲"), profiles.default_profile_path("导师乙"))
        original = profiles.EXAMPLE_PROFILE_PATH.read_bytes()
        example = profiles.load_profile("example_supervisor")
        example["notes"] = "local change"
        profiles.save_profile("example_supervisor", example)
        self.assertEqual(original, profiles.EXAMPLE_PROFILE_PATH.read_bytes())
        self.assertEqual(profiles.load_profile("example_supervisor")["notes"], "local change")

    def test_bilingual_retrieval_and_legacy_excluded_from_confirmed_rules(self):
        profile = profiles.create_empty_profile("demo")
        profile["writing_style_features"] = ["Use chronological transitions.", "加强证据与解释之间的逻辑联系。"]
        profiles.save_profile("demo", profile)
        revisions.learn_from_revision_pair("原稿", "修改稿", "demo", save=True, approved=True,
                                          approved_rules=["谨慎表述证据与解释的联系。"])
        path = revisions.revision_memory_path("demo")
        records = json.loads(path.read_text(encoding="utf-8"))
        records.append({"learned_revision_patterns": ["早期未经核实的证据表述"]})
        records.append({"approved": False, "reusable_revision_patterns": ["未批准的证据表述"]})
        path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
        zotero.ingest_zotero_metadata("demo", "Title: 证据与解释\nYear: 2020\nAbstract: 证据来源。")
        found = retrieval.retrieve_supervisor_memory("demo", "证据与解释", limit=1)
        self.assertEqual(found["relevant_style_preferences"], ["加强证据与解释之间的逻辑联系。"])
        self.assertEqual(found["reusable_revision_patterns"], ["谨慎表述证据与解释的联系。"])
        self.assertEqual(found["tentative_legacy_patterns"], ["早期未经核实的证据表述"])
        self.assertEqual(found["relevant_zotero_sources"][0]["title"], "证据与解释")
        english = retrieval.retrieve_supervisor_memory("demo", "chronological transitions", limit=1)
        self.assertEqual(english["relevant_style_preferences"], ["Use chronological transitions."])

    def test_unapproved_preview_never_writes_and_requires_confirmation(self):
        preview = revisions.learn_from_revision_pair("original", "revised", "demo")
        self.assertFalse(preview["path"].exists())
        self.assertFalse(preview["record"]["approved"])
        with self.assertRaises(ValueError):
            revisions.learn_from_revision_pair("original", "revised", "demo", save=True)
        with self.assertRaises(ValueError):
            revisions.append_revision_memory(preview["record"])
        self.assertFalse(preview["path"].exists())

    def test_confirmed_rules_merge_without_duplicate_or_invalid_fields(self):
        profile = profiles.create_empty_profile("demo")
        profiles.save_profile("demo", profile)
        data = json.dumps({"writing_style_features": ["Use clear transitions."]})
        merged = profiles.merge_confirmed_style_rules("demo", data, "Synthetic example")
        profiles.save_profile("demo", merged)
        duplicate = profiles.merge_confirmed_style_rules("demo", data)
        self.assertEqual(duplicate["writing_style_features"], ["Use clear transitions."])
        self.assertEqual(len(duplicate["confirmed_style_updates"]), 1)
        with self.assertRaises(ValueError):
            profiles.merge_confirmed_style_rules("demo", '{"supervisor_name": ["private"]}')
        with self.assertRaises(ValueError):
            profiles.merge_confirmed_style_rules("demo", '{"tone": "not a list"}')
        self.assertEqual(profiles.load_profile("demo"), merged)

    def test_rewrite_prompt_contains_confirmed_guidance_not_raw_revision(self):
        revisions.learn_from_revision_pair("PRIVATE_OLD", "PRIVATE_NEW", "demo",
                                          save=True, approved=True, approved_rules=["Use precise transitions."])
        context = retrieval.assemble_revision_context("demo", "Improve transitions")["assembled_context"]
        output = build_rewrite_with_profile_result("Example draft.", profiles.load_profile("demo"),
                                                   revision_context=context)["prompt"]
        self.assertIn("Use precise transitions.", output)
        self.assertIn("Example draft.", output)
        self.assertNotIn("PRIVATE_OLD", output)
        self.assertNotIn("PRIVATE_NEW", output)

    def test_preview_does_not_mutate_existing_profile(self):
        profile = profiles.create_empty_profile("demo")
        before = json.dumps(profile, sort_keys=True)
        result = profiles.build_profile_update("demo", "general", "Abstracts", "Synthetic abstract", profile)
        self.assertEqual(before, json.dumps(profile, sort_keys=True))
        for field in profiles.CONFIRMED_STYLE_FIELDS:
            self.assertEqual(result["profile"][field], profile[field])

    def test_audit_notes_stay_out_of_rewrite_prompt(self):
        profile = profiles.merge_confirmed_style_rules(
            "demo", '{"tone":["State the limitation."]}', "PRIVATE_REVIEW_NOTE"
        )
        prompt = build_rewrite_with_profile_result("Mock draft", profile)["prompt"]
        self.assertIn("State the limitation.", prompt)
        self.assertNotIn("PRIVATE_REVIEW_NOTE", prompt)
        self.assertTrue(profile["confirmed_style_updates"])

    def test_approving_a_pair_alone_does_not_infer_preferences(self):
        record = revisions.build_revision_memory_record("One.", "Two.", "demo", approved=True)
        for field in ("style_preferences", "avoid_patterns", "reusable_revision_patterns"):
            self.assertEqual(record[field], [])


if __name__ == "__main__":
    unittest.main()
