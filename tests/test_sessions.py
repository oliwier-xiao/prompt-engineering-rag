"""Tests for src/sessions.py: local session files and the "5 z projektu" paywall.

Run: .venv/bin/python -m unittest discover tests
"""

import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import sessions as s  # noqa: E402

RESULT = {
    "answer": "5 ECTS.",
    "settings": {"mode": "rag", "llm_model": "m", "temperature": 0.2, "seed": 42,
                 "prompt_version": "v3", "top_k": 5, "git_commit": "abc"},
    "chunks": [{"source_file": "a.html", "section": "Podstawowe", "score": 0.7, "text": "x" * 2000}],
}


class PaywallTest(unittest.TestCase):
    def ask(self, pw, n=1):
        for _ in range(n):
            self.assertFalse(s.is_locked(pw))
            pw = s.count_prompt(pw)
        return pw

    def test_locks_exactly_after_second_prompt(self):
        pw = self.ask(s.new_paywall(), 1)
        self.assertFalse(s.is_locked(pw))
        pw = self.ask(pw, 1)
        self.assertTrue(s.is_locked(pw))

    def test_no_keeps_lock(self):
        pw = s.apply_choice(self.ask(s.new_paywall(), 2), s.CHOICE_NO)
        self.assertTrue(s.is_locked(pw))

    def test_maybe_gives_one_prompt_then_only_yes(self):
        pw = s.apply_choice(self.ask(s.new_paywall(), 2), s.CHOICE_MAYBE)
        pw = self.ask(pw, 1)
        self.assertTrue(s.is_locked(pw))
        self.assertFalse(s.can_choose_maybe(pw))
        self.assertTrue(s.is_locked(s.apply_choice(pw, s.CHOICE_MAYBE)))
        pw = s.apply_choice(pw, s.CHOICE_YES)
        self.ask(pw, 10)

    def test_choice_ignored_when_unlocked(self):
        pw = s.apply_choice(self.ask(s.new_paywall(), 1), s.CHOICE_MAYBE)
        self.assertFalse(pw["grace_used"])


class StorageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / ".rag_sessions"

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_load_and_index(self):
        pw = s.count_prompt(s.new_paywall())
        sid = s.save_turn(None, "  Ile   ECTS ma przedmiot?  ", RESULT, None, "rag", pw, self.root)
        self.assertTrue(s.valid_id(sid))
        meta = s.get_meta(sid, self.root)
        self.assertEqual(meta["title"], "Ile ECTS ma przedmiot?")
        self.assertEqual(meta["paywall"]["prompt_count"], 1)
        events = s.load_events(sid, self.root)
        self.assertEqual([e["type"] for e in events], ["user", "assistant", "paywall"])
        self.assertNotIn("git_commit", events[1]["settings"])
        self.assertLess(len(events[1]["sources"][0]["text"]), 800)

    def test_turns_are_capped(self):
        sid = None
        for i in range(s.MAX_TURNS + 5):
            sid = s.save_turn(sid, f"q{i}", RESULT, None, "rag", s.new_paywall(), self.root)
        turns = {e["turn"] for e in s.load_events(sid, self.root) if "turn" in e}
        self.assertEqual(len(turns), s.MAX_TURNS)
        self.assertEqual(max(turns), s.MAX_TURNS + 5)

    def test_error_turn_and_delete(self):
        sid = s.save_turn(None, "q", None, "429", "no_rag", s.new_paywall(), self.root)
        self.assertTrue(s.load_events(sid, self.root)[1]["error"])
        self.assertTrue(s.delete_session(sid, self.root))
        self.assertEqual(s.load_index(self.root), [])
        self.assertFalse((self.root / f"{sid}.jsonl").exists())

    def test_rejects_path_traversal_ids(self):
        self.assertFalse(s.valid_id("../../etc/passwd"))
        self.assertEqual(s.load_events("../x", self.root), [])
        self.assertFalse(s.delete_session("../x", self.root))

    def test_broken_index_reads_empty(self):
        self.root.mkdir(parents=True)
        (self.root / "index.json").write_text("{nie json", encoding="utf-8")
        self.assertEqual(s.load_index(self.root), [])

    def test_save_paywall_persists_choice(self):
        pw = s.count_prompt(s.count_prompt(s.new_paywall()))
        sid = s.save_turn(None, "q", RESULT, None, "rag", pw, self.root)
        s.save_paywall(sid, s.apply_choice(pw, s.CHOICE_YES), self.root)
        self.assertTrue(s.get_meta(sid, self.root)["paywall"]["unlocked"])
        data = json.loads((self.root / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(data["version"], 1)

    def test_group_by_day(self):
        now = datetime.now().astimezone()
        items = [{"id": "a", "updated_at": now.isoformat()},
                 {"id": "b", "updated_at": (now - timedelta(days=1)).isoformat()},
                 {"id": "c", "updated_at": (now - timedelta(days=5)).isoformat()}]
        groups = s.group_by_day(items, now)
        self.assertEqual([g for g, _ in groups], ["Dzisiaj", "Wczoraj", "Starsze"])


if __name__ == "__main__":
    unittest.main()
