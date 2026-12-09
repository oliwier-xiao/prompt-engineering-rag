"""Run: .venv/Scripts/python.exe -m unittest discover tests"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ingest import course_summary  # noqa: E402


class CourseSummaryTest(unittest.TestCase):
    def test_exam(self):
        self.assertEqual(
            course_summary("Formy zajęć:\n\n**sem: 4 / W30 L15 P15 / 5 ECTS / E**"),
            "Semestr 4; godziny: W30 L15 P15; 5 ECTS; forma zaliczenia: egzamin",
        )

    def test_two_semesters(self):
        self.assertEqual(
            course_summary("Formy zajęć:\n\n**sem: 1, 2 / C60 / 0 ECTS / Z,Z**"),
            "Semestr 1, 2; godziny: C60; 0 ECTS; forma zaliczenia: "
            "zaliczenie bez egzaminu, zaliczenie bez egzaminu",
        )

    def test_no_hours_and_missing_field(self):
        self.assertEqual(
            course_summary("Formy zajęć:\n\n**sem: 7 / / 10 ECTS / Z**"),
            "Semestr 7; godziny: brak; 10 ECTS; forma zaliczenia: zaliczenie bez egzaminu",
        )
        self.assertEqual(course_summary("brak pola"), "")


if __name__ == "__main__":
    unittest.main()
