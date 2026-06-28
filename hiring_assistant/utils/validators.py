"""
utils/validators.py
===================
Input Validation Utilities — SmartHire Intelligent Hiring Assistant

Validates data at key pipeline entry points:
    - Resume text (not empty, minimum length)
    - Candidate objects (required fields present)
    - Job requirements (valid structure)
    - Scoring weights (must sum to 100)
    - File paths (exist and are readable)

Returns clear, actionable error messages rather than raw Python exceptions.

Author: SmartHire Capstone Project
"""

import os
import re
from typing import Tuple, List

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import Candidate, JobRequirement


# Minimum character threshold to consider a resume "real"
MIN_RESUME_LENGTH = 100


def validate_resume_text(text: str) -> Tuple[bool, str]:
    """
    Validate raw resume text before parsing.

    Checks:
        - Not None or empty
        - Minimum length (at least MIN_RESUME_LENGTH characters)
        - Contains some readable ASCII text (not binary garbage)

    Args:
        text : Raw resume text string

    Returns:
        Tuple of (is_valid: bool, message: str)
        If valid: (True, "OK")
        If invalid: (False, "Description of the problem")
    """
    if text is None:
        return False, "Resume text is None. Expected a string."

    if not isinstance(text, str):
        return False, f"Resume text must be a string. Got: {type(text).__name__}"

    if not text.strip():
        return False, "Resume text is empty or contains only whitespace."

    if len(text.strip()) < MIN_RESUME_LENGTH:
        return False, (
            f"Resume text is too short ({len(text.strip())} characters). "
            f"A valid resume should have at least {MIN_RESUME_LENGTH} characters."
        )

    # Check for minimum readable content (at least some alpha chars)
    alpha_chars = sum(1 for c in text if c.isalpha())
    if alpha_chars < 50:
        return False, (
            "Resume text doesn't appear to contain enough readable content. "
            "Make sure you're providing plain text, not binary data."
        )

    return True, "OK"


def validate_candidate(candidate: Candidate) -> Tuple[bool, List[str]]:
    """
    Validate a Candidate object before passing it to the matching engine.

    A candidate is valid if they have at minimum:
        - A name that's not "Unknown"
        - At least one skill OR some experience

    We use a list of warnings (not hard failures) for missing optional fields.

    Args:
        candidate : Candidate object to validate

    Returns:
        Tuple of (is_valid: bool, warnings: List[str])
        is_valid is True even if there are warnings (soft validation).
    """
    warnings = []

    if not candidate or not isinstance(candidate, Candidate):
        return False, ["Input is not a valid Candidate object."]

    if candidate.name == "Unknown" or not candidate.name:
        warnings.append(
            "Candidate name not found. Report will show 'Unknown'."
        )

    if not candidate.email:
        warnings.append("No email address found in resume.")

    if not candidate.skills:
        warnings.append(
            "No skills extracted from resume. Skill matching score will be 0. "
            "Consider checking that the resume contains recognizable skill keywords."
        )

    if candidate.experience == 0:
        warnings.append(
            "Experience years could not be determined. "
            "Experience score may be 0 even if candidate has work history."
        )

    if candidate.education == "Not specified":
        warnings.append(
            "Education level not detected. "
            "Education score may be affected."
        )

    # At least one of skills or experience must be > 0 to be meaningful
    has_meaningful_data = bool(candidate.skills) or candidate.experience > 0
    if not has_meaningful_data:
        return False, warnings + [
            "CRITICAL: No skills AND no experience detected. "
            "This candidate profile has no data to score against. "
            "Please check the resume text."
        ]

    return True, warnings


def validate_job_requirement(job: JobRequirement) -> Tuple[bool, List[str]]:
    """
    Validate a JobRequirement object.

    Args:
        job : JobRequirement object to validate

    Returns:
        Tuple of (is_valid: bool, warnings: List[str])
    """
    warnings = []

    if not job or not isinstance(job, JobRequirement):
        return False, ["Input is not a valid JobRequirement object."]

    if not job.title or job.title == "Unknown Position":
        warnings.append("Job title is missing or unknown.")

    if not job.required_skills:
        warnings.append(
            "No required skills specified for this job. "
            "All candidates will receive full skill match points."
        )

    if job.min_experience < 0:
        return False, ["min_experience cannot be negative."]

    if job.min_experience > 50:
        warnings.append(
            f"min_experience of {job.min_experience} years seems very high. "
            "Verify this is intentional."
        )

    return True, warnings


def validate_scoring_weights(
    skills_weight: float,
    experience_weight: float,
    education_weight: float
) -> Tuple[bool, str]:
    """
    Validate that scoring weights are legal (sum to 100, all non-negative).

    Args:
        skills_weight     : Points allocated to skills
        experience_weight : Points allocated to experience
        education_weight  : Points allocated to education

    Returns:
        Tuple of (is_valid: bool, message: str)
    """
    weights = {
        "skills_weight": skills_weight,
        "experience_weight": experience_weight,
        "education_weight": education_weight,
    }

    # All must be non-negative
    for name, value in weights.items():
        if value < 0:
            return False, f"{name} cannot be negative. Got: {value}"

    # Must sum to 100
    total = sum(weights.values())
    if abs(total - 100.0) > 0.01:
        return False, (
            f"Scoring weights must sum to 100. Got {total:.2f}. "
            f"(skills={skills_weight}, exp={experience_weight}, "
            f"edu={education_weight})"
        )

    return True, "OK"


def validate_file_path(filepath: str, expected_ext: str = None) -> Tuple[bool, str]:
    """
    Validate that a file path is readable.

    Args:
        filepath     : Path to validate
        expected_ext : Expected file extension (e.g., '.txt', '.json')

    Returns:
        Tuple of (is_valid: bool, message: str)
    """
    if not filepath:
        return False, "File path is empty."

    if not isinstance(filepath, str):
        return False, f"File path must be a string. Got: {type(filepath).__name__}"

    if not os.path.exists(filepath):
        return False, f"File not found: '{filepath}'"

    if not os.path.isfile(filepath):
        return False, f"Path exists but is not a file: '{filepath}'"

    if not os.access(filepath, os.R_OK):
        return False, f"File exists but is not readable (check permissions): '{filepath}'"

    if expected_ext and not filepath.endswith(expected_ext):
        return False, (
            f"Expected a '{expected_ext}' file but got: '{filepath}'. "
            f"The file extension doesn't match."
        )

    return True, "OK"