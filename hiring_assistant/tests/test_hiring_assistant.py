"""
tests/test_hiring_assistant.py
==============================
Comprehensive Unit Test Suite for SmartHire Intelligent Hiring Assistant

Verifies the correctness of:
  - Candidate, JobRequirement, and MatchResult models
  - Text cleaning and parser regex extractors
  - Basic and Weighted matching algorithms
  - Exporters and file managers
"""

import os
import sys
import unittest
import tempfile
import json
import shutil

# Ensure hiring_assistant folder is in the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import Candidate, JobRequirement, MatchResult
from core.parser import clean_text, extract_name, extract_email, extract_phone, extract_skills, extract_experience, extract_education, parse_resume
from core.matcher import education_rank, BasicScoring, WeightedScoring, ABTestRunner
from utils.fuzzy_match import fuzzy_skill_match, find_best_skill_match, categorize_skill_overlap
from utils.file_manager import ensure_directory, load_job_from_json, save_match_result_json
from reports.reporter import generate_quick_summary, generate_candidate_report
from reports.exporter import export_as_html


class TestHiringAssistantModels(unittest.TestCase):
    """Test data models dataclass definitions and metadata properties."""

    def test_candidate_normalization(self):
        c = Candidate(
            name="  john doe  ",
            email="JOHN@EXAMPLE.COM",
            skills=["Python ", "  Django", "python"],
            experience=5,
            education="Bachelor's"
        )
        # Check title casing of name
        self.assertEqual(c.name, "John Doe")
        # Check skill normalization: lowercase, trimmed, deduplicated
        self.assertIn("python", c.skills)
        self.assertIn("django", c.skills)
        self.assertEqual(len(c.skills), 2)
        # Check dictionary conversion
        c_dict = c.to_dict()
        self.assertEqual(c_dict["name"], "John Doe")
        self.assertEqual(c_dict["email"], "JOHN@EXAMPLE.COM")

    def test_job_requirement_normalization(self):
        job = JobRequirement(
            title="Python Developer",
            required_skills=["  Python ", "Django"],
            preferred_skills=["Docker  "],
            min_experience=3
        )
        self.assertEqual(job.required_skills, ["python", "django"])
        self.assertEqual(job.preferred_skills, ["docker"])

    def test_recommendation_label(self):
        c = Candidate(name="Alice")
        c.score = 90.0
        self.assertEqual(c.recommendation_label, "✅ STRONGLY RECOMMEND")
        c.score = 70.0
        self.assertEqual(c.recommendation_label, "✓  RECOMMEND")
        c.score = 50.0
        self.assertEqual(c.recommendation_label, "⚠  MAYBE — Review Carefully")
        c.score = 25.0
        self.assertEqual(c.recommendation_label, "✗  NOT RECOMMENDED")


class TestHiringAssistantParser(unittest.TestCase):
    """Test parser cleaning helper and regex info extractors."""

    def test_text_cleaning(self):
        raw = "Line 1\r\nLine 2\n\n\n\nLine 3  \r"
        cleaned = clean_text(raw)
        # Windows endings converted, 3+ blank lines collapsed to 2 (3 newlines)
        self.assertEqual(cleaned, "Line 1\nLine 2\n\n\nLine 3")

    def test_name_extractor(self):
        text = "Jane Doe\nEmail: jane@mail.com\nPhone: (555) 123-4567\n"
        self.assertEqual(extract_name(text), "Jane Doe")

        bad_text = "RESUME\nLocation: Seattle\n(555) 111-2222\nj@mail.com\nSoftware Dev"
        # Should fallback to Software Dev or similar capitalizing line
        self.assertEqual(extract_name(bad_text), "Software Dev")

    def test_email_extractor(self):
        text = "Contact: john.smith+work@innovations.co.uk in text"
        self.assertEqual(extract_email(text), "john.smith+work@innovations.co.uk")
        self.assertEqual(extract_email("no email here"), "")

    def test_phone_extractor(self):
        text1 = "Call me at +1-555-666-7777 tomorrow"
        self.assertEqual(extract_phone(text1), "+1-555-666-7777")
        text2 = "Call (555) 321-4321"
        self.assertEqual(extract_phone(text2), "(555) 321-4321")

    def test_skills_extractor(self):
        text = "Experienced in Python and django development, using Git and Docker."
        skills = extract_skills(text)
        self.assertIn("python", skills)
        self.assertIn("django", skills)
        self.assertIn("git", skills)
        self.assertIn("docker", skills)

    def test_experience_extractor(self):
        # Pass 1: Explicit
        text1 = "Summary: 5+ years of professional experience in backend dev."
        self.assertEqual(extract_experience(text1), 5)

        # Pass 2: Date ranges
        text2 = "Developer at Org A\n2018 - 2021\nDev at Org B\n2021 - Present"
        # 2024 (current base in code) - 2021 = 3 yrs. 2021 - 2018 = 3 yrs. Total = 6 yrs.
        self.assertEqual(extract_experience(text2), 6)

    def test_education_extractor(self):
        text = "Education:\nMaster's of Computer Science, UT Austin"
        self.assertEqual(extract_education(text), "Master's")
        text_phd = "Doctoral degree PhD in Physics"
        self.assertEqual(extract_education(text_phd), "PhD")


class TestHiringAssistantMatcher(unittest.TestCase):
    """Test match scoring algorithms and weight calibrations."""

    def setUp(self):
        self.job = JobRequirement(
            title="Python Dev",
            required_skills=["python", "django", "sql"],
            preferred_skills=["docker", "aws"],
            min_experience=3,
            required_education="Bachelor's"
        )
        self.candidate = Candidate(
            name="Bob",
            skills=["python", "django", "docker"],
            experience=4,
            education="Bachelor's"
        )

    def test_education_ranking(self):
        self.assertEqual(education_rank("PhD"), 5)
        self.assertEqual(education_rank("Master's"), 4)
        self.assertEqual(education_rank("bachelor's"), 3)
        self.assertEqual(education_rank("high school"), 1)
        self.assertEqual(education_rank("Any"), 0)

    def test_basic_scoring_algorithm(self):
        scorer = BasicScoring()
        result = scorer.calculate(self.candidate, self.job)
        
        # Skill points: matches python, django (2 of 3 required) = 2/3 * 50 = 33.33 pts
        self.assertAlmostEqual(result.skill_score, 33.33, places=1)
        # Exp points: candidate 4 >= job 3 = 30 pts
        self.assertEqual(result.experience_score, 30.0)
        # Edu points: Bachelor's meets Bachelor's = 20 pts
        self.assertEqual(result.education_score, 20.0)
        # Bonus points: preferred skill matched "docker" (+2 pts)
        self.assertIn("docker", result.bonus_skills)
        self.assertEqual(result.total_score, 33.33 + 30.0 + 20.0 + 2.0)

    def test_weighted_scoring_algorithm(self):
        self.job.skill_weights = {"python": 3.0, "django": 1.0, "sql": 1.0}
        scorer = WeightedScoring(skills_weight=60.0, experience_weight=20.0, education_weight=20.0)
        result = scorer.calculate(self.candidate, self.job)

        # Match skills: python (w=3), django (w=1). Total weights matched = 4.0. Total possible = 5.0.
        # Ratio = 4/5 = 80%. Skill score = 0.8 * 60 = 48.0 pts
        self.assertEqual(result.skill_score, 48.0)
        # Experience fit: 4 yrs exceeds min 3. Max = 20.0
        self.assertEqual(result.experience_score, 20.0)
        # Education match: meets = 20.0
        self.assertEqual(result.education_score, 20.0)
        # Bonus: docker matched. (+1.5 pts)
        self.assertEqual(result.total_score, 48.0 + 20.0 + 20.0 + 1.5)

    def test_ab_test_runner(self):
        runner = ABTestRunner()
        comparison = runner.compare(self.candidate, self.job)
        self.assertTrue("results" in comparison)
        self.assertTrue("scores" in comparison)
        self.assertTrue(comparison["average_score"] > 0)


class TestHiringAssistantFuzzy(unittest.TestCase):
    """Test string similarity fuzzy logic for skill aliases."""

    def test_skill_normalization(self):
        from utils.fuzzy_match import normalize_skill
        self.assertEqual(normalize_skill("js"), "javascript")
        self.assertEqual(normalize_skill("postgres"), "postgresql")

    def test_fuzzy_skill_match(self):
        # Exact match synonym
        self.assertTrue(fuzzy_skill_match("java script", "javascript"))
        # Close spellings (needs fuzzywuzzy library)
        self.assertTrue(fuzzy_skill_match("postgre sql", "postgresql"))
        # Dangerous block guard
        self.assertFalse(fuzzy_skill_match("java", "javascript"))

    def test_categorize_skill_overlap(self):
        overlap = categorize_skill_overlap(
            candidate_skills=["python", "django", "reactjs", "c++"],
            required_skills=["python", "sql", "react"],
            preferred_skills=["docker"]
        )
        self.assertIn("python", overlap["matched_required"])
        self.assertIn("react", overlap["matched_required"]) # fuzzy matched reactjs
        self.assertIn("sql", overlap["missing_required"])
        self.assertIn("c++", overlap["extra_skills"])


class TestHiringAssistantFileExporter(unittest.TestCase):
    """Test file manager directory checking, file exports, and report output generators."""

    def setUp(self):
        # Setup temporary directories for tests
        self.test_dir = tempfile.mkdtemp()
        self.job = JobRequirement(title="Test Job", required_skills=["python"])
        self.cand = Candidate(name="Test Candidate", skills=["python"], experience=5)
        self.res = MatchResult(
            candidate=self.cand,
            job=self.job,
            total_score=85.0,
            skill_score=50.0,
            experience_score=20.0,
            education_score=15.0,
            matched_skills=["python"],
            notes=["Note 1"]
        )

    def tearDown(self):
        # Clean up temporary folders
        shutil.rmtree(self.test_dir)

    def test_directory_creation(self):
        path = os.path.join(self.test_dir, "nested", "outputs")
        ensure_directory(path)
        self.assertTrue(os.path.exists(path))

    def test_save_json(self):
        filepath = save_match_result_json(self.res, self.test_dir)
        self.assertTrue(os.path.exists(filepath))
        # Verify JSON content
        with open(filepath, 'r') as f:
            data = json.load(f)
        self.assertEqual(data["candidate"]["name"], "Test Candidate")
        self.assertEqual(data["total_score"], 85.0)

    def test_export_html(self):
        filepath = export_as_html(self.res, self.test_dir)
        self.assertTrue(os.path.exists(filepath))
        with open(filepath, 'r', encoding='utf-8') as f:
            html = f.read()
        self.assertIn("SmartHire", html)
        self.assertIn("Test Candidate", html)

    def test_report_string_generator(self):
        report = generate_candidate_report(self.res)
        self.assertIn("CANDIDATE ANALYSIS REPORT", report)
        self.assertIn("Test Candidate", report)
        self.assertIn("Test Job", report)

        summary = generate_quick_summary(self.res)
        self.assertIn("Test Candidate", summary)
        self.assertIn("Test Job", summary)


if __name__ == "__main__":
    unittest.main()
