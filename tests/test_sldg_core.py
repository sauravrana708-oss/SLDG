import io
import sqlite3
import tempfile
import unittest
from pathlib import Path

from docx import Document

from career_data import CAREERS
from sldg_core import (
    analyze_resume,
    create_connection,
    extract_resume,
    hash_password,
    score_assessment,
    verify_password,
)


class SldgCoreTests(unittest.TestCase):
    def test_existing_database_is_upgraded_without_losing_student_data(self):
        with tempfile.TemporaryDirectory() as folder:
            database_path = Path(folder) / "sldg.db"
            legacy = sqlite3.connect(database_path)
            legacy.execute(
                """CREATE TABLE users(
                    email TEXT PRIMARY KEY, name TEXT, password TEXT, salt TEXT,
                    stage TEXT, city TEXT, budget INTEGER, interests TEXT,
                    goal TEXT, created TEXT
                )"""
            )
            legacy.execute(
                "INSERT INTO users VALUES(?,?,?,?,?,?,?,?,?,?)",
                ("student@example.com", "A Student", "hash", "salt", "12th Pass",
                 "Pune", 25000, "Arts & Humanities", "Study", "2025-01-01"),
            )
            legacy.commit()
            legacy.close()

            connection = create_connection(database_path)
            student = connection.execute(
                "SELECT * FROM users WHERE email=?", ("student@example.com",)
            ).fetchone()
            tables = {
                row["name"]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            connection.close()

            self.assertEqual(student["city"], "Pune")
            self.assertEqual(student["budget"], 25000)
            self.assertEqual(student["language"], "English")
            self.assertIn("applications", tables)
            self.assertIn("assessments", tables)
            self.assertIn("mock_practice", tables)

    def test_password_hashing_is_salted_and_verifiable(self):
        password = "test-password-123"
        first = hash_password(password, "salt-one")
        second = hash_password(password, "salt-two")

        self.assertNotEqual(first, second)
        self.assertTrue(verify_password(password, "salt-one", first))
        self.assertFalse(verify_password("wrong-password", "salt-one", first))

    def test_assessment_returns_normalized_scores_for_every_seen_field(self):
        questions = [
            {"choices": [("technology", ("Build software", "Software banao")),
                         ("medical", ("Support health", "Health support"))]},
            {"choices": [("technology", ("Analyse data", "Data analyse karo")),
                         ("arts", ("Research stories", "Stories par research karo"))]},
        ]
        scores, selected = score_assessment(
            ["technology", "technology"], questions
        )

        self.assertEqual(scores, {"technology": 100, "medical": 0, "arts": 0})
        self.assertEqual(selected, {"technology": 2})

    def test_resume_extraction_and_job_keyword_feedback(self):
        resume = (
            "Student Name student@example.com\nSummary\nEducation\n"
            "Skills Python SQL\nProjects Built a data dashboard"
        )
        extracted = extract_resume("resume.txt", resume.encode("utf-8"))
        report = analyze_resume(extracted, "Python SQL communication")

        self.assertIn("student@example.com", extracted)
        self.assertTrue(report["sections"]["Contact details"])
        self.assertEqual(report["matched_terms"], ["python", "sql"])
        self.assertEqual(report["missing_terms"], ["communication"])
        self.assertLess(report["score"], 100)

    def test_docx_resume_text_includes_paragraphs_and_table_content(self):
        document = Document()
        document.add_paragraph("Education")
        table = document.add_table(rows=1, cols=1)
        table.cell(0, 0).text = "Project experience"
        buffer = io.BytesIO()
        document.save(buffer)

        extracted = extract_resume("resume.docx", buffer.getvalue())

        self.assertIn("Education", extracted)
        self.assertIn("Project experience", extracted)

    def test_career_catalog_contains_every_requested_nontechnical_domain(self):
        required_domains = {
            "medical", "engineering", "commerce", "arts", "law", "design",
            "government", "teaching", "agriculture", "defence", "management",
            "hospitality", "vocational",
        }
        available_domains = {career["id"] for career in CAREERS}

        self.assertTrue(required_domains.issubset(available_domains))
        for career in CAREERS:
            self.assertTrue(career["description"])
            self.assertTrue(career["eligibility"])
            self.assertTrue(career["skills"])
            self.assertTrue(career["courses"])
            self.assertTrue(career["opportunities"])


if __name__ == "__main__":
    unittest.main()
