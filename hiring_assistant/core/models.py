"""
core/models.py
==============
Data Models for SmartHire — Intelligent Hiring Assistant

This module defines the core data structures that flow through the entire
pipeline. Every other module imports from here. Think of these as the
"blueprints" for the information the system works with.

Design Decisions:
    - Using @dataclass for clean, readable definitions with auto __init__
    - Type annotations throughout for clarity and IDE support
    - Default factory values prevent mutable default argument bugs
    - __post_init__ for computed/derived fields after construction
    - __str__ / __repr__ for easy debugging and logging

Author: SmartHire Capstone Project
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict
from datetime import datetime


# ─────────────────────────────────────────────
# CANDIDATE MODEL
# ─────────────────────────────────────────────

@dataclass
class Candidate:
    """
    Represents a job applicant parsed from their resume.

    This is the central object that travels through the entire pipeline —
    from raw text parsing → matching engine → report generation → file export.

    Attributes:
        name         : Full name extracted from resume header
        email        : Contact email address
        phone        : Contact phone number
        skills       : List of technical and soft skills found
        experience   : Total years of professional experience (integer)
        education    : Highest education level (e.g. "Bachelor's", "Master's")
        job_titles   : List of previous/current job titles held
        companies    : List of companies the candidate has worked at
        summary      : Professional summary / objective statement if present
        raw_text     : The original unprocessed resume text (for reference)
        parsed_at    : Timestamp of when this candidate was parsed
        score        : Match score (0–100), set later by the matching engine
        matched_job  : Title of the job this candidate was scored against
    """

    # -- Core Identity Fields --
    name: str = "Unknown"
    email: str = ""
    phone: str = ""

    # -- Qualification Fields --
    skills: List[str] = field(default_factory=list)
    experience: int = 0                  # Years of experience (whole number)
    education: str = "Not specified"

    # -- Work History Fields --
    job_titles: List[str] = field(default_factory=list)
    companies: List[str] = field(default_factory=list)
    summary: str = ""

    # -- System / Metadata Fields --
    raw_text: str = ""
    parsed_at: str = ""
    score: float = 0.0
    matched_job: str = ""
    score_breakdown: Dict[str, float] = field(default_factory=dict)

    def __post_init__(self):
        """
        Called automatically after __init__ by Python's dataclass machinery.
        We use this to:
          1. Normalize skills to lowercase (consistent comparison)
          2. Set the parsed_at timestamp if not provided
          3. Deduplicate skills list
        """
        # Normalize all skills to lowercase and strip whitespace
        self.skills = list(set(
            skill.strip().lower()
            for skill in self.skills
            if skill.strip()
        ))

        # Set parse timestamp if not already set
        if not self.parsed_at:
            self.parsed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Normalize name — title case
        if self.name and self.name != "Unknown":
            self.name = self.name.strip().title()

    def __str__(self) -> str:
        """Human-readable one-line summary — useful for quick console output."""
        return (
            f"Candidate({self.name} | "
            f"{self.experience} yrs exp | "
            f"{len(self.skills)} skills | "
            f"Score: {self.score:.1f}/100)"
        )

    def __repr__(self) -> str:
        """Detailed developer representation for debugging."""
        return (
            f"Candidate(name={self.name!r}, email={self.email!r}, "
            f"experience={self.experience}, skills={self.skills!r})"
        )

    def to_dict(self) -> dict:
        """
        Convert the Candidate to a plain Python dictionary.
        Used for JSON serialization and file export.
        """
        return {
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "skills": self.skills,
            "experience": self.experience,
            "education": self.education,
            "job_titles": self.job_titles,
            "companies": self.companies,
            "summary": self.summary,
            "score": self.score,
            "matched_job": self.matched_job,
            "score_breakdown": self.score_breakdown,
            "parsed_at": self.parsed_at,
        }

    @property
    def skill_count(self) -> int:
        """Convenience property — number of skills the candidate has."""
        return len(self.skills)

    @property
    def recommendation_label(self) -> str:
        """
        Returns a human-readable hiring recommendation based on score.
        Thresholds:
            80–100 → Strongly Recommend
            60–79  → Recommend
            40–59  → Maybe
            0–39   → Not Recommended
        """
        if self.score >= 80:
            return "✅ STRONGLY RECOMMEND"
        elif self.score >= 60:
            return "✓  RECOMMEND"
        elif self.score >= 40:
            return "⚠  MAYBE — Review Carefully"
        else:
            return "✗  NOT RECOMMENDED"


# ─────────────────────────────────────────────
# JOB REQUIREMENT MODEL
# ─────────────────────────────────────────────

@dataclass
class JobRequirement:
    """
    Represents a job posting / open position that candidates are matched against.

    This is loaded from a JSON file (or built programmatically) and passed into
    the matching engine alongside a Candidate to produce a match score.

    Attributes:
        title              : Job title (e.g. "Senior Python Developer")
        department         : Team or department (e.g. "Engineering")
        required_skills    : Skills that are MANDATORY for this role
        preferred_skills   : Skills that are a bonus but not required
        min_experience     : Minimum years of experience required
        preferred_experience : Ideal years of experience
        required_education : Minimum education level needed
        description        : Full job description text
        location           : Office location or "Remote"
        salary_range       : Salary band as a string (e.g. "$90k–$120k")
        skill_weights      : Optional dict to weight specific skills higher
    """

    title: str = "Unknown Position"
    department: str = "General"
    required_skills: List[str] = field(default_factory=list)
    preferred_skills: List[str] = field(default_factory=list)
    min_experience: int = 0
    preferred_experience: int = 0
    required_education: str = "Any"
    description: str = ""
    location: str = "On-site"
    salary_range: str = "Negotiable"
    skill_weights: Dict[str, float] = field(default_factory=dict)

    def __post_init__(self):
        """Normalize skills to lowercase for consistent comparison."""
        self.required_skills = [s.strip().lower() for s in self.required_skills]
        self.preferred_skills = [s.strip().lower() for s in self.preferred_skills]
        self.skill_weights = {
            k.strip().lower(): v
            for k, v in self.skill_weights.items()
        }

    def __str__(self) -> str:
        return (
            f"JobRequirement({self.title} | "
            f"{len(self.required_skills)} required skills | "
            f"Min {self.min_experience} yrs)"
        )

    def to_dict(self) -> dict:
        """Convert to plain dict for JSON serialization."""
        return {
            "title": self.title,
            "department": self.department,
            "required_skills": self.required_skills,
            "preferred_skills": self.preferred_skills,
            "min_experience": self.min_experience,
            "preferred_experience": self.preferred_experience,
            "required_education": self.required_education,
            "description": self.description,
            "location": self.location,
            "salary_range": self.salary_range,
            "skill_weights": self.skill_weights,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "JobRequirement":
        """
        Class method to construct a JobRequirement from a dictionary.
        Used when loading job data from JSON files.

        Args:
            data : Dictionary with job fields (typically loaded from JSON)

        Returns:
            A new JobRequirement instance populated with the dict's values
        """
        return cls(
            title=data.get("title", "Unknown"),
            department=data.get("department", "General"),
            required_skills=data.get("required_skills", []),
            preferred_skills=data.get("preferred_skills", []),
            min_experience=data.get("min_experience", 0),
            preferred_experience=data.get("preferred_experience", 0),
            required_education=data.get("required_education", "Any"),
            description=data.get("description", ""),
            location=data.get("location", "On-site"),
            salary_range=data.get("salary_range", "Negotiable"),
            skill_weights=data.get("skill_weights", {}),
        )


# ─────────────────────────────────────────────
# MATCH RESULT MODEL
# ─────────────────────────────────────────────

@dataclass
class MatchResult:
    """
    Encapsulates the complete result of matching one Candidate to one Job.

    Produced by the matching engine and consumed by the reporter.
    Stores not just the score, but the full breakdown so reports can explain
    *why* a candidate received their score — transparent, auditable scoring.

    Attributes:
        candidate         : The Candidate object that was evaluated
        job               : The JobRequirement they were matched against
        total_score       : Final weighted score (0.0–100.0)
        skill_score       : Sub-score from skill matching component
        experience_score  : Sub-score from experience matching component
        education_score   : Sub-score from education matching component
        matched_skills    : Skills the candidate HAS that the job WANTS
        missing_skills    : Skills the job REQUIRES that the candidate LACKS
        bonus_skills      : Preferred skills the candidate happens to have
        algorithm_used    : Name of scoring strategy used (Basic / Weighted)
        notes             : List of human-readable notes about the match
    """

    candidate: Candidate = field(default_factory=Candidate)
    job: JobRequirement = field(default_factory=JobRequirement)
    total_score: float = 0.0
    skill_score: float = 0.0
    experience_score: float = 0.0
    education_score: float = 0.0
    matched_skills: List[str] = field(default_factory=list)
    missing_skills: List[str] = field(default_factory=list)
    bonus_skills: List[str] = field(default_factory=list)
    algorithm_used: str = "BasicScoring"
    notes: List[str] = field(default_factory=list)

    @property
    def recommendation(self) -> str:
        """Delegate to Candidate's recommendation label after setting score."""
        self.candidate.score = self.total_score
        return self.candidate.recommendation_label

    def to_dict(self) -> dict:
        """Full serialization including nested candidate and job dicts."""
        return {
            "candidate": self.candidate.to_dict(),
            "job": self.job.to_dict(),
            "total_score": round(self.total_score, 2),
            "skill_score": round(self.skill_score, 2),
            "experience_score": round(self.experience_score, 2),
            "education_score": round(self.education_score, 2),
            "matched_skills": self.matched_skills,
            "missing_skills": self.missing_skills,
            "bonus_skills": self.bonus_skills,
            "algorithm_used": self.algorithm_used,
            "notes": self.notes,
            "recommendation": self.recommendation,
        }