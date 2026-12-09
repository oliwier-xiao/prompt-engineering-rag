"""Run: .venv/Scripts/python.exe -m unittest discover tests"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ingest import REDACTED, course_summary, redact  # noqa: E402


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


class PrivateUrlTest(unittest.TestCase):
    def test_masks_private_pages(self):
        for url in (
            "https://jan.v.prz.edu.pl/materialy-do-pobrania/x",
            "http://jan.sd.prz.edu.pl",
            "https://jkowal.kia.prz.edu.pl/dydaktyk.html",
        ):
            with self.subTest(url=url):
                self.assertEqual(redact(f"Materiały: **{url}**"), f"Materiały: **{REDACTED}**")

    def test_keeps_unit_pages(self):
        for url in (
            "https://materialy.kia.prz.edu.pl",
            "www.automatyka.kia.prz.edu.pl",
            "https://office.kia.prz.edu.pl",
            "https://keipi.prz.edu.pl/dydaktyka-g/materialy-dla-studentow",
        ):
            with self.subTest(url=url):
                self.assertEqual(redact(f"Materiały: **{url}**"), f"Materiały: **{url}**")

    def test_sentence_punctuation_and_email(self):
        self.assertEqual(redact("Strona (https://jan.v.prz.edu.pl)."), f"Strona ({REDACTED}).")
        self.assertEqual(redact("Kontakt: jan@kia.prz.edu.pl"), f"Kontakt: {REDACTED}")


if __name__ == "__main__":
    unittest.main()
