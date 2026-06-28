"""
core/matcher.py
===============
Candidate–Job Matching Engine — SmartHire Intelligent Hiring Assistant

This module contains the scoring system that evaluates how well a Candidate
fits a JobRequirement. It uses the Strategy design pattern so different
scoring algorithms can be swapped in and out — and compared (A/B testing).

Architecture — Strategy Pattern:
    ScoringStrategy (abstract base class)
        ├── BasicScoring      ← Simple additive scoring (transparent, fast)
        └── WeightedScoring   ← Weighted by skill importance + experience bonus

Both strategies return a MatchResult with full sub-score breakdown.

Scoring Components (both algorithms):
    1. Skill Score     — What fraction of required skills does the candidate have?
    2. Experience Score — Does candidate meet/exceed experience requirement?
    3. Education Score  — Does candidate meet the education requirement?
    4. Bonus Score      — Do they have any preferred (nice-to-have) skills?

Score Ranges:
    0–39   → Not Recommended
    40–59  → Maybe
    60–79  → Recommend
    80–100 → Strongly Recommend

A/B Comparison:
    The ABTestRunner class runs both algorithms on the same candidate+job
    and returns both results side-by-side, with a comparison summary.

Author: SmartHire Capstone Project
"""

import os
import sys
from abc import ABC, abstractmethod
from typing import List, Dict, Tuple, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import Candidate, JobRequirement, MatchResult
from utils.fuzzy_match import fuzzy_skill_match, find_best_skill_match


# ─────────────────────────────────────────────────────────────────────
# EDUCATION HIERARCHY
# Used to compare education levels.
# Higher number = more advanced degree.
# ─────────────────────────────────────────────────────────────────────

EDUCATION_LEVELS = {
    "high school": 1,
    "associate's": 2,
    "bachelor's": 3,
    "master's": 4,
    "phd": 5,
    "not specified": 0,
    "any": 0,
}


def education_rank(edu_string: str) -> int:
    """
    Convert education label to a numeric rank for comparison.

    Args:
        edu_string : Education level string (e.g., "Master's", "PhD")

    Returns:
        Integer rank (0 = unknown/any, 1 = High School, ..., 5 = PhD)
    """
    return EDUCATION_LEVELS.get(edu_string.lower().strip(), 0)


# ─────────────────────────────────────────────────────────────────────
# ABSTRACT BASE CLASS — ScoringStrategy
# ─────────────────────────────────────────────────────────────────────

class ScoringStrategy(ABC):
    """
    Abstract base class for all scoring algorithms.

    Defines the interface every strategy must implement. This forces
    any new scoring algorithm added in the future to produce consistent
    MatchResult objects, making them interchangeable throughout the system.

    Subclasses implement:
        calculate(candidate, job) → MatchResult
    """

    @abstractmethod
    def calculate(self, candidate: Candidate, job: JobRequirement) -> MatchResult:
        """
        Calculate how well the candidate matches the job.

        Args:
            candidate : A parsed Candidate with skills, experience, education
            job       : A JobRequirement with required skills, min experience, etc.

        Returns:
            A MatchResult with total score and full breakdown
        """
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the human-readable name of this strategy."""
        pass

    def _find_matched_skills(
        self,
        candidate_skills: List[str],
        required_skills: List[str],
        use_fuzzy: bool = True,
        threshold: int = 85
    ) -> Tuple[List[str], List[str]]:
        """
        Compare candidate skills against required skills.

        Shared logic used by both BasicScoring and WeightedScoring.
        Uses exact matching first, fuzzy matching as a fallback.

        Args:
            candidate_skills : Skills the candidate has
            required_skills  : Skills the job requires
            use_fuzzy        : Whether to allow fuzzy matching
            threshold        : Minimum fuzzy similarity score (0–100)

        Returns:
            Tuple of:
                matched_skills : Required skills the candidate has
                missing_skills : Required skills the candidate lacks
        """
        matched = []
        missing = []

        for required in required_skills:
            # First: exact match (fast path)
            if required.lower() in [s.lower() for s in candidate_skills]:
                matched.append(required)
                continue

            # Second: fuzzy match (catches "javascript" vs "java script")
            if use_fuzzy:
                best_match, score = find_best_skill_match(
                    required, candidate_skills, threshold
                )
                if best_match:
                    matched.append(required)  # Count it as matched
                    continue

            # No match found
            missing.append(required)

        return matched, missing

    def _find_bonus_skills(
        self,
        candidate_skills: List[str],
        preferred_skills: List[str]
    ) -> List[str]:
        """
        Find preferred (nice-to-have) skills the candidate also has.

        Args:
            candidate_skills  : Skills the candidate has
            preferred_skills  : Skills the job prefers (not required)

        Returns:
            List of preferred skills the candidate happens to have
        """
        candidate_set = {s.lower() for s in candidate_skills}
        return [
            skill for skill in preferred_skills
            if skill.lower() in candidate_set
        ]


# ─────────────────────────────────────────────────────────────────────
# STRATEGY 1: BASIC SCORING
# ─────────────────────────────────────────────────────────────────────

class BasicScoring(ScoringStrategy):
    """
    Simple, transparent additive scoring algorithm.

    Points are assigned in fixed amounts for each criterion:

        Skill match     : Up to 50 points
                          Each matched required skill = 50 / total_required
                          (so a perfect skill match always yields 50)

        Experience      : 30 points if candidate meets minimum requirement
                          Partial credit (15 pts) if within 1 year of minimum

        Education       : 20 points if candidate meets/exceeds requirement

        Bonus skills    : +2 points per preferred skill (capped at +10)

    Total range: 0 – 60 base + 10 bonus = 70 max... but wait —
    We still use 100-point scale: skill+exp+edu scores are proportional.
    See _normalize_to_100() below.

    Why Basic?
        Easy to explain to a non-technical hiring manager.
        "Your candidate got 60/100 because they matched 8 of 10 skills,
        have enough experience, but lack the required degree."
    """

    @property
    def name(self) -> str:
        return "BasicScoring"

    def calculate(self, candidate: Candidate, job: JobRequirement) -> MatchResult:
        """
        Run the basic scoring algorithm.

        Args:
            candidate : Parsed Candidate object
            job       : Job requirements to score against

        Returns:
            MatchResult with total_score and sub-scores filled in
        """
        result = MatchResult(
            candidate=candidate,
            job=job,
            algorithm_used=self.name
        )

        # ── COMPONENT 1: SKILL SCORE (max 50 pts) ──────────────────
        matched_skills, missing_skills = self._find_matched_skills(
            candidate.skills,
            job.required_skills,
            use_fuzzy=True
        )

        total_required = len(job.required_skills)
        if total_required > 0:
            skill_ratio = len(matched_skills) / total_required
            skill_score = round(skill_ratio * 50, 2)
        else:
            # No skills required → full skill points
            skill_score = 50.0
            result.notes.append("No specific skills required for this role.")

        result.matched_skills = matched_skills
        result.missing_skills = missing_skills
        result.skill_score = skill_score

        # ── COMPONENT 2: EXPERIENCE SCORE (max 30 pts) ─────────────
        min_exp = job.min_experience
        candidate_exp = candidate.experience

        if min_exp == 0:
            experience_score = 30.0
            result.notes.append("No minimum experience required.")
        elif candidate_exp >= min_exp:
            experience_score = 30.0
            if candidate_exp > min_exp:
                excess = candidate_exp - min_exp
                result.notes.append(
                    f"Candidate exceeds experience requirement by {excess} year(s)."
                )
        elif candidate_exp >= min_exp - 1:
            # Within 1 year of minimum → partial credit
            experience_score = 15.0
            result.notes.append(
                f"Candidate is 1 year short of the {min_exp}-year minimum. "
                f"Consider if other strengths compensate."
            )
        else:
            # Significantly under-qualified on experience
            shortfall = min_exp - candidate_exp
            experience_score = 0.0
            result.notes.append(
                f"Candidate is {shortfall} year(s) short of the "
                f"{min_exp}-year minimum experience requirement."
            )

        result.experience_score = experience_score

        # ── COMPONENT 3: EDUCATION SCORE (max 20 pts) ──────────────
        candidate_edu_rank = education_rank(candidate.education)
        required_edu_rank = education_rank(job.required_education)

        if required_edu_rank == 0 or candidate_edu_rank >= required_edu_rank:
            education_score = 20.0
        elif candidate_edu_rank == required_edu_rank - 1:
            # One level below required → partial credit
            education_score = 10.0
            result.notes.append(
                f"Candidate has {candidate.education} but {job.required_education} "
                f"is preferred. May still qualify depending on experience."
            )
        else:
            education_score = 0.0
            result.notes.append(
                f"Candidate's education ({candidate.education}) does not meet "
                f"the requirement of {job.required_education}."
            )

        result.education_score = education_score

        # ── BONUS POINTS: Preferred Skills (max +10 pts) ───────────
        bonus_skills = self._find_bonus_skills(
            candidate.skills, job.preferred_skills
        )
        bonus_score = min(len(bonus_skills) * 2, 10)
        result.bonus_skills = bonus_skills

        if bonus_skills:
            result.notes.append(
                f"Has {len(bonus_skills)} preferred skill(s): "
                f"{', '.join(bonus_skills[:5])}."
            )

        # ── TOTAL SCORE ─────────────────────────────────────────────
        raw_total = skill_score + experience_score + education_score + bonus_score

        # The base max is 100 (50+30+20), bonus can push to 110.
        # We cap at 100 — no one gets more than perfect.
        result.total_score = min(round(raw_total, 2), 100.0)

        # Store breakdown in candidate for report generation
        candidate.score = result.total_score
        candidate.matched_job = job.title
        candidate.score_breakdown = {
            "skill_score": result.skill_score,
            "experience_score": result.experience_score,
            "education_score": result.education_score,
            "bonus_score": bonus_score,
        }

        return result


# ─────────────────────────────────────────────────────────────────────
# STRATEGY 2: WEIGHTED SCORING
# ─────────────────────────────────────────────────────────────────────

class WeightedScoring(ScoringStrategy):
    """
    Advanced scoring algorithm with configurable skill weights.

    Improvements over BasicScoring:
        1. Skills can be individually weighted (from job.skill_weights dict)
           e.g., {"python": 2.0, "sql": 1.5, "excel": 0.8}
           High-weight skills contribute proportionally more to the score.

        2. Experience bonus tiers: instead of binary (meets/doesn't meet),
           candidates get proportional credit for partial experience.

        3. Education: maintains the same 20-point structure but with
           smooth degradation for each level below requirement.

        4. Skill gap penalty: missing critical weighted skills reduce the score.

    Score weights (configurable at init):
        skills_weight      : % of total score from skills (default: 50%)
        experience_weight  : % of total score from experience (default: 30%)
        education_weight   : % of total score from education (default: 20%)

    The weights must sum to 100.

    Args:
        skills_weight     : Points allocated to skill matching (0–100)
        experience_weight : Points allocated to experience matching (0–100)
        education_weight  : Points allocated to education matching (0–100)
    """

    def __init__(
        self,
        skills_weight: float = 50.0,
        experience_weight: float = 30.0,
        education_weight: float = 20.0
    ):
        # Validate weights sum to 100
        total = skills_weight + experience_weight + education_weight
        if abs(total - 100.0) > 0.01:
            raise ValueError(
                f"Scoring weights must sum to 100. Got {total:.1f}. "
                f"(skills={skills_weight}, exp={experience_weight}, "
                f"edu={education_weight})"
            )
        self._skills_weight = skills_weight
        self._experience_weight = experience_weight
        self._education_weight = education_weight

    @property
    def name(self) -> str:
        return (
            f"WeightedScoring("
            f"skills={self._skills_weight:.0f}%, "
            f"exp={self._experience_weight:.0f}%, "
            f"edu={self._education_weight:.0f}%)"
        )

    def _weighted_skill_score(
        self,
        candidate_skills: List[str],
        required_skills: List[str],
        skill_weights: Dict[str, float]
    ) -> Tuple[float, List[str], List[str]]:
        """
        Calculate skill score using per-skill weights.

        Default weight for any skill not in skill_weights dict is 1.0.
        Higher-weight skills contribute proportionally more.

        Args:
            candidate_skills : Skills the candidate has
            required_skills  : Skills the job requires
            skill_weights    : Dict mapping skill name → weight multiplier

        Returns:
            Tuple: (score_ratio 0.0–1.0, matched_skills, missing_skills)
        """
        if not required_skills:
            return 1.0, [], []

        total_weight = 0.0
        matched_weight = 0.0
        matched_skills = []
        missing_skills = []
        candidate_set = {s.lower() for s in candidate_skills}

        for skill in required_skills:
            # Get this skill's weight (default 1.0 if not specified)
            weight = skill_weights.get(skill.lower(), 1.0)
            total_weight += weight

            # Exact match check
            if skill.lower() in candidate_set:
                matched_weight += weight
                matched_skills.append(skill)
                continue

            # Fuzzy match fallback
            best_match, score = find_best_skill_match(skill, candidate_skills, 85)
            if best_match:
                matched_weight += weight
                matched_skills.append(skill)
            else:
                missing_skills.append(skill)

        if total_weight == 0:
            return 0.0, [], []

        return matched_weight / total_weight, matched_skills, missing_skills

    def calculate(self, candidate: Candidate, job: JobRequirement) -> MatchResult:
        """
        Run the weighted scoring algorithm.

        Args:
            candidate : Parsed Candidate object
            job       : Job requirements to score against

        Returns:
            MatchResult with total_score and sub-scores filled in
        """
        result = MatchResult(
            candidate=candidate,
            job=job,
            algorithm_used=self.name
        )

        # ── COMPONENT 1: WEIGHTED SKILL SCORE ──────────────────────
        skill_ratio, matched_skills, missing_skills = self._weighted_skill_score(
            candidate.skills,
            job.required_skills,
            job.skill_weights
        )
        skill_score = round(skill_ratio * self._skills_weight, 2)

        result.matched_skills = matched_skills
        result.missing_skills = missing_skills
        result.skill_score = skill_score

        # ── COMPONENT 2: PROPORTIONAL EXPERIENCE SCORE ─────────────
        min_exp = job.min_experience
        preferred_exp = job.preferred_experience or min_exp
        candidate_exp = candidate.experience

        if min_exp == 0:
            exp_score = self._experience_weight
            result.notes.append("No minimum experience required.")
        elif candidate_exp >= preferred_exp:
            # At or above preferred level → full marks
            exp_score = self._experience_weight
            if preferred_exp > 0:
                result.notes.append(
                    f"Candidate meets or exceeds preferred {preferred_exp}-year "
                    f"experience level."
                )
        elif candidate_exp >= min_exp:
            # Between minimum and preferred → proportional credit
            ratio = (candidate_exp - min_exp) / max(preferred_exp - min_exp, 1)
            floor_score = self._experience_weight * 0.7   # Minimum for meeting req
            ceiling_score = self._experience_weight
            exp_score = round(
                floor_score + (ceiling_score - floor_score) * ratio, 2
            )
            result.notes.append(
                f"Candidate meets minimum experience ({min_exp} yrs) but "
                f"preferred is {preferred_exp} yrs."
            )
        else:
            # Below minimum — proportional penalty
            ratio = candidate_exp / max(min_exp, 1)
            exp_score = round(self._experience_weight * ratio * 0.5, 2)
            result.notes.append(
                f"Candidate has {candidate_exp} yr(s) vs required {min_exp} yr(s). "
                f"Experience gap: {min_exp - candidate_exp} yr(s)."
            )

        result.experience_score = exp_score

        # ── COMPONENT 3: EDUCATION SCORE ───────────────────────────
        candidate_edu_rank = education_rank(candidate.education)
        required_edu_rank = education_rank(job.required_education)

        if required_edu_rank == 0:
            edu_score = self._education_weight
        else:
            gap = required_edu_rank - candidate_edu_rank
            if gap <= 0:
                edu_score = self._education_weight
            elif gap == 1:
                edu_score = self._education_weight * 0.5
                result.notes.append(
                    f"Education gap: {candidate.education} vs required "
                    f"{job.required_education}."
                )
            else:
                edu_score = 0.0
                result.notes.append(
                    f"Significant education gap: candidate has {candidate.education}, "
                    f"job requires {job.required_education}."
                )

        result.education_score = round(edu_score, 2)

        # ── BONUS: Preferred Skills ──────────────────────────────────
        bonus_skills = self._find_bonus_skills(
            candidate.skills, job.preferred_skills
        )
        # Each preferred skill = 1 extra point, capped at 10
        bonus_score = min(len(bonus_skills) * 1.5, 10)
        result.bonus_skills = bonus_skills

        if bonus_skills:
            result.notes.append(
                f"Preferred skill bonus: {len(bonus_skills)} match(es) — "
                f"{', '.join(bonus_skills[:5])}."
            )

        # ── TOTAL SCORE ─────────────────────────────────────────────
        raw_total = (
            result.skill_score +
            result.experience_score +
            result.education_score +
            bonus_score
        )
        result.total_score = min(round(raw_total, 2), 100.0)

        # Store breakdown
        candidate.score = result.total_score
        candidate.matched_job = job.title
        candidate.score_breakdown = {
            "skill_score": result.skill_score,
            "experience_score": result.experience_score,
            "education_score": result.education_score,
            "bonus_score": round(bonus_score, 2),
        }

        return result


# ─────────────────────────────────────────────────────────────────────
# A/B TEST RUNNER
# ─────────────────────────────────────────────────────────────────────

class ABTestRunner:
    """
    Runs multiple scoring strategies on the same candidate+job pair
    and returns a comparison of their results.

    Use this to:
        - Validate that both algorithms agree on a candidate
        - Identify candidates where algorithms diverge (interesting edge cases)
        - Tune algorithm weights by comparing outputs

    Usage:
        runner = ABTestRunner()
        comparison = runner.compare(candidate, job)
        print(comparison['summary'])
    """

    def __init__(self, strategies: Optional[List[ScoringStrategy]] = None):
        """
        Args:
            strategies : List of ScoringStrategy instances to compare.
                         Defaults to [BasicScoring(), WeightedScoring()]
        """
        if strategies is None:
            self.strategies = [
                BasicScoring(),
                WeightedScoring()
            ]
        else:
            self.strategies = strategies

    def compare(
        self,
        candidate: Candidate,
        job: JobRequirement
    ) -> Dict:
        """
        Run all strategies and compare their results.

        Args:
            candidate : The candidate to evaluate
            job       : The job to evaluate against

        Returns:
            Dictionary with:
                'results'   : List of MatchResult objects (one per strategy)
                'scores'    : Dict of algorithm_name → score
                'agreement' : True if all scores within 10 points of each other
                'summary'   : Human-readable comparison paragraph
        """
        results = []
        scores = {}

        for strategy in self.strategies:
            result = strategy.calculate(candidate, job)
            results.append(result)
            scores[strategy.name] = result.total_score

        # Check agreement (all scores within 10 points)
        score_values = list(scores.values())
        max_score = max(score_values)
        min_score = min(score_values)
        agreement = (max_score - min_score) <= 10.0

        # Build comparison summary
        score_lines = "\n".join(
            f"  • {name}: {score:.1f}/100"
            for name, score in scores.items()
        )
        avg_score = sum(score_values) / len(score_values)
        agreement_text = (
            "✅ Algorithms agree" if agreement
            else "⚠️  Algorithms diverge — manual review recommended"
        )

        summary = (
            f"A/B ALGORITHM COMPARISON for {candidate.name}\n"
            f"{'─' * 50}\n"
            f"{score_lines}\n"
            f"Average score : {avg_score:.1f}/100\n"
            f"Agreement     : {agreement_text}\n"
            f"Score range   : {min_score:.1f} – {max_score:.1f}\n"
        )

        return {
            "results": results,
            "scores": scores,
            "average_score": avg_score,
            "agreement": agreement,
            "score_range": (min_score, max_score),
            "summary": summary,
        }


# ─────────────────────────────────────────────────────────────────────
# BATCH MATCHING
# ─────────────────────────────────────────────────────────────────────

def rank_candidates(
    candidates: List[Candidate],
    job: JobRequirement,
    strategy: Optional[ScoringStrategy] = None,
    top_n: Optional[int] = None
) -> List[MatchResult]:
    """
    Score and rank a list of candidates against a single job.

    Args:
        candidates : List of Candidate objects to evaluate
        job        : The job to match against
        strategy   : Scoring strategy to use (defaults to WeightedScoring)
        top_n      : If set, return only the top N candidates

    Returns:
        List of MatchResult objects, sorted by total_score descending
    """
    if strategy is None:
        strategy = WeightedScoring()

    results = []
    for candidate in candidates:
        result = strategy.calculate(candidate, job)
        results.append(result)

    # Sort by total score, highest first
    results.sort(key=lambda r: r.total_score, reverse=True)

    if top_n is not None:
        return results[:top_n]

    return results