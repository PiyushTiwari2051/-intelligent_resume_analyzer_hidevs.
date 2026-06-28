"""
utils/fuzzy_match.py
====================
Fuzzy String Matching for Skill Comparison — SmartHire

Handles the real-world messiness of skill matching:
    - "javascript" vs "java script" (extra space)
    - "postgre sql" vs "postgresql" (typo)
    - "scikit learn" vs "scikit-learn" (hyphen vs space)
    - "node" vs "node.js" (abbreviation)

Uses fuzzywuzzy (Levenshtein distance under the hood) with a configurable
similarity threshold (default: 85 out of 100).

Author: SmartHire Capstone Project
"""

from typing import Optional, Tuple, List

try:
    from fuzzywuzzy import fuzz
    FUZZY_AVAILABLE = True
except ImportError:
    FUZZY_AVAILABLE = False
    print("[Warning] fuzzywuzzy not installed. Fuzzy matching disabled.")
    print("  Install with: pip install fuzzywuzzy python-Levenshtein")


# ─────────────────────────────────────────────────────────────────────
# SKILL SYNONYMS MAP
# Maps common abbreviations / alternate forms to canonical names.
# Applied BEFORE fuzzy matching for known common variations.
# ─────────────────────────────────────────────────────────────────────

SKILL_SYNONYMS = {
    # JavaScript variants
    "js": "javascript",
    "java script": "javascript",
    "es6": "javascript",
    "ecmascript": "javascript",
    "node": "node.js",
    "nodejs": "node.js",

    # Python variants
    "py": "python",
    "python3": "python",
    "python 3": "python",

    # Machine Learning
    "ml": "machine learning",
    "deep learning": "deep learning",
    "dl": "deep learning",
    "nlp": "nlp",
    "natural language processing": "nlp",
    "computer vision": "computer vision",
    "cv": "computer vision",

    # Cloud
    "amazon web services": "aws",
    "google cloud": "gcp",
    "google cloud platform": "gcp",
    "microsoft azure": "azure",

    # Databases
    "postgres": "postgresql",
    "postgre sql": "postgresql",
    "mongo": "mongodb",
    "mongo db": "mongodb",
    "elastic search": "elasticsearch",
    "dynamo db": "dynamodb",

    # Frameworks
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "react js": "react",
    "reactjs": "react",
    "vue js": "vue",
    "vuejs": "vue",
    "angular js": "angular",
    "angularjs": "angular",

    # DevOps
    "k8s": "kubernetes",
    "ci cd": "ci/cd",
    "github actions": "ci/cd",

    # General
    "oop": "object-oriented programming",
    "rest": "rest api",
    "restful": "rest api",
    "api": "rest api",
    "vcs": "git",
    "version control": "git",
}


def normalize_skill(skill: str) -> str:
    """
    Normalize a skill string before comparison.

    Steps:
        1. Lowercase and strip whitespace
        2. Check against synonyms map
        3. Return canonical form

    Args:
        skill : A skill string to normalize

    Returns:
        Canonical, lowercase skill string
    """
    normalized = skill.strip().lower()
    # Check synonym map
    return SKILL_SYNONYMS.get(normalized, normalized)


def fuzzy_skill_match(
    skill_a: str,
    skill_b: str,
    threshold: int = 85
) -> bool:
    """
    Determine if two skill strings are similar enough to be considered a match.

    Uses a combination of:
        - Synonym normalization (fastest — no fuzzy needed)
        - Exact match after normalization
        - fuzz.ratio() for overall character similarity
        - fuzz.partial_ratio() for substring containment (e.g., "java" in "javascript")
        - fuzz.token_sort_ratio() for word-order invariance

    Args:
        skill_a   : First skill string
        skill_b   : Second skill string
        threshold : Minimum similarity score (0–100) to count as a match

    Returns:
        True if the skills are similar enough, False otherwise
    """
    # Normalize both skills first
    norm_a = normalize_skill(skill_a)
    norm_b = normalize_skill(skill_b)

    # Exact match after normalization
    if norm_a == norm_b:
        return True

    # No fuzzy library? Fall back to exact match only
    if not FUZZY_AVAILABLE:
        return False

    # Compute multiple similarity ratios and take the highest
    ratio = fuzz.ratio(norm_a, norm_b)
    partial = fuzz.partial_ratio(norm_a, norm_b)
    token_sort = fuzz.token_sort_ratio(norm_a, norm_b)

    best_score = max(ratio, partial, token_sort)

    # Special guard: prevent "java" from matching "javascript"
    # (partial_ratio would score this very high, but they're different)
    dangerous_pairs = [
        ("java", "javascript"),
        ("c", "c++"),
        ("c", "c#"),
        ("r", "ruby"),
        ("r", "rust"),
        ("go", "golang"),
    ]
    for pair in dangerous_pairs:
        if (norm_a in pair) and (norm_b in pair) and (norm_a != norm_b):
            # These look similar but are different skills — don't match
            return False

    return best_score >= threshold


def find_best_skill_match(
    target_skill: str,
    skill_pool: List[str],
    threshold: int = 85
) -> Tuple[Optional[str], int]:
    """
    Find the best matching skill from a pool for a given target.

    Args:
        target_skill : The skill we're looking for
        skill_pool   : List of skills to search through
        threshold    : Minimum similarity score to accept

    Returns:
        Tuple of (best_match_string, score) or (None, 0) if no match found
    """
    if not skill_pool:
        return None, 0

    norm_target = normalize_skill(target_skill)
    best_match = None
    best_score = 0

    for skill in skill_pool:
        norm_skill = normalize_skill(skill)

        # Fast path: exact match
        if norm_target == norm_skill:
            return skill, 100

        if not FUZZY_AVAILABLE:
            continue

        # Compute similarity
        score = max(
            fuzz.ratio(norm_target, norm_skill),
            fuzz.token_sort_ratio(norm_target, norm_skill),
        )

        if score > best_score:
            best_score = score
            best_match = skill

    if best_score >= threshold:
        return best_match, best_score

    return None, 0


def categorize_skill_overlap(
    candidate_skills: List[str],
    required_skills: List[str],
    preferred_skills: List[str],
    threshold: int = 85
) -> dict:
    """
    Full skill overlap analysis between candidate and job.

    Returns a structured breakdown of which skills match, which are missing,
    and which preferred skills the candidate happens to have.

    Args:
        candidate_skills  : Skills the candidate has
        required_skills   : Skills the job requires
        preferred_skills  : Skills the job prefers (nice to have)
        threshold         : Fuzzy match threshold

    Returns:
        Dict with keys:
            'matched_required'   : Required skills the candidate has
            'missing_required'   : Required skills the candidate lacks
            'matched_preferred'  : Preferred skills the candidate has
            'extra_skills'       : Candidate skills not on either list
            'match_percentage'   : % of required skills covered
    """
    matched_required = []
    missing_required = []
    matched_preferred = []
    candidate_accounted = set()

    # Check required skills
    for req_skill in required_skills:
        matched = False
        for i, cand_skill in enumerate(candidate_skills):
            if fuzzy_skill_match(req_skill, cand_skill, threshold):
                matched_required.append(req_skill)
                candidate_accounted.add(i)
                matched = True
                break
        if not matched:
            missing_required.append(req_skill)

    # Check preferred skills
    for pref_skill in preferred_skills:
        for cand_skill in candidate_skills:
            if fuzzy_skill_match(pref_skill, cand_skill, threshold):
                matched_preferred.append(pref_skill)
                break

    # Find "extra" candidate skills (not on either list — unique differentiators)
    all_job_skills = {normalize_skill(s) for s in required_skills + preferred_skills}
    extra_skills = [
        s for s in candidate_skills
        if normalize_skill(s) not in all_job_skills
    ]

    # Calculate match percentage
    total_required = len(required_skills)
    match_pct = (
        (len(matched_required) / total_required * 100)
        if total_required > 0 else 100.0
    )

    return {
        "matched_required": matched_required,
        "missing_required": missing_required,
        "matched_preferred": matched_preferred,
        "extra_skills": extra_skills,
        "match_percentage": round(match_pct, 1),
    }