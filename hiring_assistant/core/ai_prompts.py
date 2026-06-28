"""
core/ai_prompts.py
==================
AI Prompt Engineering Templates — SmartHire Intelligent Hiring Assistant

This module contains every AI prompt used in the system. Prompts are organized
by their purpose in the pipeline:

    1. EXTRACTION   — Help extract structured data from unstructured text
    2. CATEGORIZATION — Sort skills into buckets (technical / soft / domain)
    3. MATCHING     — Explain WHY a candidate fits (or doesn't fit) a role
    4. RECOMMENDATION — Generate tailored interview questions
    5. SUMMARY      — Produce executive-level hiring summaries
    6. FEEDBACK     — Analyze hiring manager feedback to improve future scores

Prompt Engineering Principles Used Here:
    ✓ Zero-shot  : Direct instruction, no examples
    ✓ Few-shot   : Instruction + examples showing desired output format
    ✓ Chain-of-thought : "Think step by step" for complex reasoning
    ✓ Role prompting : "You are a senior recruiter with 10 years experience..."
    ✓ Format control : Explicit output format instructions (JSON, bullet list, etc.)
    ✓ Constraint framing : What NOT to include

Usage:
    from core.ai_prompts import AI_PROMPTS, build_extraction_prompt

    prompt = build_extraction_prompt(resume_text)
    # → Send this to your LLM API of choice

Author: SmartHire Capstone Project
"""

from typing import Dict, List
from core.models import Candidate, JobRequirement, MatchResult


# ─────────────────────────────────────────────────────────────────────
# SYSTEM PROMPTS — Role definition for the AI
# ─────────────────────────────────────────────────────────────────────

SYSTEM_PROMPT_RECRUITER = """You are a senior technical recruiter with 15 years of 
experience at top technology companies including Google, Microsoft, and Amazon. 
You specialize in evaluating engineering, data science, and product management candidates.

Your evaluations are:
- Objective and based solely on the information provided
- Free from bias related to name, age, gender, or nationality
- Focused on demonstrated skills and measurable experience
- Clear and actionable for hiring managers

Always structure your responses with clear headers. Be concise but thorough.
Never fabricate information that isn't in the provided resume or job description."""


SYSTEM_PROMPT_INTERVIEWER = """You are an expert technical interviewer with deep 
knowledge across software engineering disciplines. You create interview questions 
that reveal a candidate's true depth of knowledge, problem-solving approach, 
and cultural fit.

Your questions:
- Range from foundational to advanced
- Are specific to the candidate's actual background, not generic
- Include behavioral questions tied to their listed experiences
- Test for skills mentioned in the job description
- Uncover how candidates think, not just what they know"""


SYSTEM_PROMPT_ANALYST = """You are a hiring analytics expert who reviews recruitment 
data to identify patterns, risks, and opportunities. You produce insights that help 
HR teams make better, faster, more equitable hiring decisions."""


# ─────────────────────────────────────────────────────────────────────
# PROMPT DICTIONARY — Central registry of all prompt templates
# ─────────────────────────────────────────────────────────────────────

AI_PROMPTS: Dict[str, str] = {

    # ── EXTRACTION PROMPT ─────────────────────────────────────────
    # Purpose: Extract structured data from raw resume text
    # Technique: Few-shot with JSON output format
    "extraction": """
You are a resume parsing assistant. Extract structured information from the resume 
text below and return it as valid JSON only. Do not include any explanation text — 
only the JSON object.

Resume Text:
{resume_text}

Return a JSON object with exactly these fields:
{{
  "name": "Full Name",
  "email": "email@example.com",
  "phone": "phone number or empty string",
  "skills": ["skill1", "skill2", "skill3"],
  "experience_years": 5,
  "education": "Highest degree (e.g. Bachelor's, Master's, PhD)",
  "job_titles": ["Previous Title 1", "Previous Title 2"],
  "companies": ["Company A", "Company B"],
  "summary": "Professional summary paragraph if present, else empty string"
}}

Rules:
- skills: Include ALL technical skills, programming languages, tools, and frameworks
- experience_years: Count total years of professional work experience (integer)
- education: Use exactly one of: "PhD", "Master's", "Bachelor's", "Associate's", "High School", "Not specified"
- If a field cannot be determined, use empty string "" or empty list []
- Return ONLY valid JSON, no markdown code blocks, no explanation
""",

    # ── SKILL CATEGORIZATION PROMPT ──────────────────────────────
    # Purpose: Sort extracted skills into structured categories
    # Technique: Zero-shot with explicit category definitions
    "categorization": """
You are a skills taxonomy expert. Categorize the following skills list into 
structured categories. Return ONLY valid JSON.

Skills to categorize: {skills_list}

Return this JSON structure:
{{
  "technical_skills": {{
    "programming_languages": [],
    "frameworks_libraries": [],
    "databases": [],
    "cloud_devops": [],
    "tools": []
  }},
  "soft_skills": [],
  "domain_expertise": [],
  "certifications": [],
  "uncategorized": []
}}

Rules:
- Put each skill in exactly ONE category
- programming_languages: Python, Java, C++, JavaScript, etc.
- frameworks_libraries: React, Django, TensorFlow, etc.
- databases: SQL, MongoDB, PostgreSQL, etc.
- cloud_devops: AWS, Docker, Kubernetes, CI/CD, etc.
- tools: Git, Jira, Postman, etc.
- soft_skills: communication, leadership, teamwork, etc.
- domain_expertise: machine learning, data analysis, cybersecurity, etc.
- Return ONLY valid JSON
""",

    # ── MATCH EXPLANATION PROMPT ──────────────────────────────────
    # Purpose: Explain in plain English why a candidate got their score
    # Technique: Chain-of-thought + role prompting
    "matching": """
You are a senior recruiter reviewing a candidate match. Analyze the match 
data below and write a 2-3 paragraph plain-English explanation of why this 
candidate received their score.

Candidate: {candidate_name}
Job Title: {job_title}
Match Score: {score}/100

Matched Skills: {matched_skills}
Missing Skills: {missing_skills}
Bonus Skills: {bonus_skills}
Experience: {candidate_experience} years (Job requires {job_min_experience}+)
Education: {candidate_education} (Job requires: {job_required_education})

Write your explanation in this structure:
PARAGRAPH 1 — STRENGTHS: What the candidate brings to the table
PARAGRAPH 2 — GAPS: What they're missing and how significant those gaps are
PARAGRAPH 3 — RECOMMENDATION: Your honest hiring recommendation with reasoning

Keep it professional, specific, and actionable. Do not repeat the numbers 
verbatim — interpret them in human terms. Max 200 words total.
""",

    # ── INTERVIEW QUESTIONS PROMPT ────────────────────────────────
    # Purpose: Generate tailored interview questions for a specific candidate
    # Technique: Few-shot with role prompting
    "recommendation": """
You are an expert technical interviewer. Generate 8 targeted interview questions 
for the candidate below applying for the specified role.

Candidate: {candidate_name}
Role: {job_title}
Candidate Skills: {candidate_skills}
Years of Experience: {candidate_experience}
Previous Roles: {job_titles}
Missing Skills: {missing_skills}
Match Score: {score}/100

Generate questions in these categories:
1. TECHNICAL DEPTH (3 questions) — Test their claimed technical skills specifically
2. EXPERIENCE & JUDGMENT (2 questions) — Probe situations from their history
3. SKILL GAP EXPLORATION (2 questions) — Gently probe the missing skills
4. CULTURE & MOTIVATION (1 question) — Assess fit and drive

Format as a numbered list. Each question should:
- Reference something specific from their background (not generic)
- Be open-ended (no yes/no answers)
- Have a note in parentheses explaining what you're looking for

Example format:
1. You've worked with Python for {X} years. Walk me through a time when you 
   had to optimize a slow Python function for production. (Looking for: 
   knowledge of profiling tools, algorithmic thinking, real examples)
""",

    # ── BATCH SUMMARY PROMPT ──────────────────────────────────────
    # Purpose: Summarize a whole batch of candidates for a hiring manager
    # Technique: Structured output with chain-of-thought
    "batch_summary": """
You are a senior talent acquisition manager preparing a summary for an 
executive. Analyze this batch of candidate match results and write a 
concise hiring brief.

Job Title: {job_title}
Total Candidates Reviewed: {total_candidates}
Top Candidates (name and score): {top_candidates}
Average Score: {average_score}/100
Score Distribution: {score_distribution}
Most Common Missing Skills: {common_gaps}

Write a hiring brief with these sections:
## EXECUTIVE SUMMARY (2 sentences)
## TOP CANDIDATES TO INTERVIEW (bullet list with 1-line rationale each)
## TALENT POOL QUALITY ASSESSMENT (1 paragraph)
## SKILL GAPS ACROSS THE POOL (what most candidates lack)
## RECOMMENDATION (Should we proceed? Expand search? Lower bar on any criteria?)

Keep the entire brief under 300 words. Be specific and honest.
""",

    # ── RESUME FEEDBACK PROMPT ────────────────────────────────────
    # Purpose: Give constructive feedback to candidates about their resume
    # Technique: Role prompting (career coach)
    "resume_feedback": """
You are a compassionate but honest career coach reviewing a resume. 
Give actionable, specific feedback to help this candidate improve their 
chances in future applications.

Candidate: {candidate_name}
Current Score for {job_title}: {score}/100
Missing Required Skills: {missing_skills}
Years of Experience: {candidate_experience}
Education: {candidate_education}
Current Resume Summary: "{summary}"

Provide feedback in these sections:
## WHAT'S WORKING WELL 
(2-3 specific positives about their profile)

## IMMEDIATE IMPROVEMENTS
(3 concrete things they should fix or add to their resume right now)

## SKILL DEVELOPMENT PRIORITIES
(Top 3 skills from the missing list, with specific learning recommendations)

## RESUME PRESENTATION TIPS
(1-2 tips about how they're presenting their experience)

Tone: Encouraging but direct. Avoid vague advice like "add more skills."
Be specific: "Consider adding a project showcasing your Docker experience to GitHub."
Max 250 words.
""",

    # ── SCORING EXPLANATION PROMPT ────────────────────────────────
    # Purpose: Explain the scoring system to a non-technical user
    # Technique: Simple, clear explanation prompt
    "score_explanation": """
Explain in simple, non-technical terms what a match score of {score}/100 
means for candidate {candidate_name} applying for {job_title}.

Context:
- Skill match: {skill_score}/50 points
- Experience match: {experience_score}/30 points  
- Education match: {education_score}/20 points

Write 2-3 sentences that a hiring manager without a technical background 
would find clear and useful. Do not use jargon. 
End with one clear action recommendation.
""",
}


# ─────────────────────────────────────────────────────────────────────
# PROMPT BUILDER FUNCTIONS
# These functions take real data and fill in the template placeholders.
# They return ready-to-send prompts as strings.
# ─────────────────────────────────────────────────────────────────────

def build_extraction_prompt(resume_text: str) -> str:
    """
    Build the resume extraction prompt with actual resume text inserted.

    Args:
        resume_text : Raw text of the resume

    Returns:
        Complete prompt string ready to send to an LLM
    """
    return AI_PROMPTS["extraction"].format(resume_text=resume_text)


def build_categorization_prompt(skills: List[str]) -> str:
    """
    Build the skill categorization prompt.

    Args:
        skills : List of skill strings to categorize

    Returns:
        Complete prompt string
    """
    skills_list = ", ".join(skills) if skills else "none provided"
    return AI_PROMPTS["categorization"].format(skills_list=skills_list)


def build_matching_explanation_prompt(match_result: MatchResult) -> str:
    """
    Build the match explanation prompt from a MatchResult.

    Args:
        match_result : A completed MatchResult from the matching engine

    Returns:
        Complete prompt string
    """
    c = match_result.candidate
    j = match_result.job

    return AI_PROMPTS["matching"].format(
        candidate_name=c.name,
        job_title=j.title,
        score=match_result.total_score,
        matched_skills=", ".join(match_result.matched_skills) or "None",
        missing_skills=", ".join(match_result.missing_skills) or "None",
        bonus_skills=", ".join(match_result.bonus_skills) or "None",
        candidate_experience=c.experience,
        job_min_experience=j.min_experience,
        candidate_education=c.education,
        job_required_education=j.required_education,
    )


def build_interview_questions_prompt(match_result: MatchResult) -> str:
    """
    Build the interview questions prompt from a MatchResult.

    Args:
        match_result : A completed MatchResult

    Returns:
        Complete prompt string
    """
    c = match_result.candidate
    j = match_result.job

    return AI_PROMPTS["recommendation"].format(
        candidate_name=c.name,
        job_title=j.title,
        candidate_skills=", ".join(c.skills[:15]) or "Not specified",
        candidate_experience=c.experience,
        job_titles=", ".join(c.job_titles[:5]) or "Not specified",
        missing_skills=", ".join(match_result.missing_skills[:5]) or "None",
        score=match_result.total_score,
    )


def build_batch_summary_prompt(
    job: JobRequirement,
    results: List[MatchResult]
) -> str:
    """
    Build the batch summary prompt from a list of MatchResults.

    Args:
        job     : The job all candidates were matched against
        results : List of MatchResult objects (sorted by score)

    Returns:
        Complete prompt string
    """
    total = len(results)
    top_3 = results[:3]
    top_candidates_str = "; ".join(
        f"{r.candidate.name} ({r.total_score:.0f}/100)"
        for r in top_3
    )

    scores = [r.total_score for r in results]
    avg = sum(scores) / len(scores) if scores else 0

    # Score distribution buckets
    strongly_rec = sum(1 for s in scores if s >= 80)
    recommend = sum(1 for s in scores if 60 <= s < 80)
    maybe = sum(1 for s in scores if 40 <= s < 60)
    not_rec = sum(1 for s in scores if s < 40)
    distribution = (
        f"Strongly Recommend: {strongly_rec}, "
        f"Recommend: {recommend}, "
        f"Maybe: {maybe}, "
        f"Not Recommended: {not_rec}"
    )

    # Collect all missing skills and find most common
    from collections import Counter
    all_missing = []
    for r in results:
        all_missing.extend(r.missing_skills)
    common_gaps = [skill for skill, _ in Counter(all_missing).most_common(5)]
    common_gaps_str = ", ".join(common_gaps) if common_gaps else "None identified"

    return AI_PROMPTS["batch_summary"].format(
        job_title=job.title,
        total_candidates=total,
        top_candidates=top_candidates_str,
        average_score=f"{avg:.1f}",
        score_distribution=distribution,
        common_gaps=common_gaps_str,
    )


def build_resume_feedback_prompt(match_result: MatchResult) -> str:
    """
    Build the resume feedback prompt (candidate-facing).

    Args:
        match_result : A completed MatchResult

    Returns:
        Complete prompt string
    """
    c = match_result.candidate
    j = match_result.job

    return AI_PROMPTS["resume_feedback"].format(
        candidate_name=c.name,
        job_title=j.title,
        score=match_result.total_score,
        missing_skills=", ".join(match_result.missing_skills) or "None",
        candidate_experience=c.experience,
        candidate_education=c.education,
        summary=c.summary[:200] if c.summary else "No summary provided",
    )


def build_score_explanation_prompt(match_result: MatchResult) -> str:
    """
    Build a simple score explanation prompt for non-technical stakeholders.

    Args:
        match_result : A completed MatchResult

    Returns:
        Complete prompt string
    """
    return AI_PROMPTS["score_explanation"].format(
        score=match_result.total_score,
        candidate_name=match_result.candidate.name,
        job_title=match_result.job.title,
        skill_score=match_result.skill_score,
        experience_score=match_result.experience_score,
        education_score=match_result.education_score,
    )


# ─────────────────────────────────────────────────────────────────────
# PROMPT REGISTRY — Easy lookup by name
# ─────────────────────────────────────────────────────────────────────

PROMPT_BUILDERS = {
    "extraction": build_extraction_prompt,
    "categorization": build_categorization_prompt,
    "matching": build_matching_explanation_prompt,
    "recommendation": build_interview_questions_prompt,
    "batch_summary": build_batch_summary_prompt,
    "resume_feedback": build_resume_feedback_prompt,
    "score_explanation": build_score_explanation_prompt,
}


def get_prompt(prompt_name: str, **kwargs) -> str:
    """
    Convenience function to get any prompt by name.

    Args:
        prompt_name : Key from PROMPT_BUILDERS dict
        **kwargs    : Arguments passed to the matching builder function

    Returns:
        Complete prompt string

    Raises:
        KeyError : If prompt_name is not recognized
    """
    if prompt_name not in PROMPT_BUILDERS:
        valid = list(PROMPT_BUILDERS.keys())
        raise KeyError(
            f"Unknown prompt: '{prompt_name}'. "
            f"Valid options: {valid}"
        )
    return PROMPT_BUILDERS[prompt_name](**kwargs)