"""Run from the repository root after installing Streamlit."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from streamlit.testing.v1 import AppTest


def widget(collection, label):
    return next(w for w in collection if w.label == label)


def rewrite_prompt(app):
    return next(x.value for x in app.code if "User draft:" in x.value)


def main():
    with TemporaryDirectory() as private_root:
        os.environ["ADVISORSTYLE_MEMORY_DIR"] = private_root
        root = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(root))
        at = AppTest.from_file(str(root / "app.py"), default_timeout=15).run()
        assert not at.exception, at.exception
        assert widget(at.selectbox, "Candidate ID").value == "demo-01"
        assert not list(Path(private_root).glob("profiles/*.json"))
        widget(at.text_area, "Your academic draft").set_value("Both were counted.")
        widget(at.button, "Prepare Profile-aware Rewrite").click().run()
        assert not at.exception, at.exception
        assert "Name the two groups" not in rewrite_prompt(at)
        widget(at.button, "Confirm demo-01 for example_supervisor").click().run()
        assert not at.exception, at.exception
        assert list(Path(private_root).glob("profiles/*.json"))
        widget(at.text_area, "Original text before revision").set_value("An observation.")
        widget(at.text_area, "Revised text after supervisor/Codex revision").set_value(
            "A carefully qualified observation."
        )
        widget(at.button, "Learn from Revision Pair").click().run()
        assert not at.exception, at.exception
        assert not list(Path(private_root).glob("revision_memory/*.json"))

        widget(at.checkbox, "I confirm this revision is useful or supervisor-approved; save it locally").check()
        widget(at.text_area, "Confirmed reusable style rules (optional; one per line)").set_value(
            "Qualify the observation."
        )
        widget(at.button, "Learn from Revision Pair").click().run()
        assert not at.exception, at.exception
        assert list(Path(private_root).glob("revision_memory/*.json"))

        widget(at.text_area, "Reviewed style-rule JSON").set_value(
            '{"tone":["Maintain clear wording."]}'
        )
        widget(at.checkbox, "I confirm these style observations").check()
        widget(at.button, "Merge Confirmed Style Rules").click().run()
        assert not at.exception, at.exception
        widget(at.text_area, "Your academic draft").set_value("Observation.")
        widget(at.button, "Prepare Profile-aware Rewrite").click().run()
        assert not at.exception, at.exception
        prompt = rewrite_prompt(at)
        assert "Qualify the observation." in prompt
        assert "Maintain clear wording." in prompt
        assert "Name the two groups" in prompt
        assert "mock-edit-01" not in prompt
        assert any("mock-edit-01" in x.value for x in at.code if "confirmed_style_updates" in x.value)
        print("Streamlit review, preview, approved save, rule merge and retrieval passed.")


if __name__ == "__main__":
    main()
