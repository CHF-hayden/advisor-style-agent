"""Read local evidence batches without writing to a working profile."""
from __future__ import annotations

import json
from pathlib import Path

from llm.profile_manager import (
    CONFIRMED_STYLE_FIELDS, MEMORY_ROOT, PROJECT_ROOT, slugify_profile_id,
)


def _require_text(record: dict, *keys: str) -> None:
    if not isinstance(record, dict):
        raise ValueError("Expected an object in the review batch.")
    for key in keys:
        if not isinstance(record.get(key), str) or not record[key].strip():
            raise ValueError(f"Expected a nonempty string for {key}.")


def load_review_queue(profile_id: str, root: Path | None = None) -> list[dict]:
    """Use the first batch for each stable source ID, in filename order."""
    profile_id = slugify_profile_id(profile_id)
    folder = (root or MEMORY_ROOT / "review_batches") / profile_id
    files = sorted(folder.glob("*.json"))
    if root is None and profile_id == "example_supervisor" and not files:
        files = [PROJECT_ROOT / "templates" / "example_review_batch.json"]

    seen_sources, seen_rules = set(), set()
    queue = []
    for path in files:
        batch = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(batch, dict) or batch.get("profile_id") != profile_id:
            raise ValueError(f"Profile mismatch in {path.name}.")
        if not all(isinstance(batch.get(key), list) for key in ("sources", "candidates")):
            raise ValueError(f"Expected sources and candidates lists in {path.name}.")

        sources = {}
        for source in batch["sources"]:
            _require_text(source, "id", "citation", "attribution")
            key = source["id"].strip().casefold()
            if key in sources:
                raise ValueError(f"Duplicate source ID in {path.name}.")
            sources[key] = source
        for item in batch["candidates"]:
            _require_text(item, "id", "source_id", "field", "scope", "rule",
                          "evidence", "rationale", "confidence")
            key = item["source_id"].strip().casefold()
            if key not in sources or item["field"] not in CONFIRMED_STYLE_FIELDS:
                raise ValueError(f"Unknown source or style field in {path.name}.")
            if key in seen_sources:
                continue
            if item["id"] in seen_rules:
                raise ValueError(f"Duplicate candidate ID in {path.name}.")
            seen_rules.add(item["id"])
            queue.append({
                **item,
                "source": sources[key],
                "guidance": f"[{item['scope'].strip()}] {item['rule'].strip()}",
            })
        seen_sources.update(sources)
    return queue
