"""
reports/reporter.py
===================
Human-Readable Report Generator — SmartHire Intelligent Hiring Assistant

Takes MatchResult objects and produces richly formatted text reports:

    1. Individual candidate report  — deep dive on one candidate vs one job
    2. Comparison report            — side-by-side of multiple candidates
    3. Batch summary report         — executive view of all candidates
    4. Skill gap report             — what the talent pool is missing

All reports use Python f-strings and string formatting for layout.
No external libraries required — everything is built from standard Python.

Report Design Principles:
    - Scannable: Headers, dividers, and bullet points make it fast to read
    - Complete: Every data point is accounted for
    - Actionable: Reports end with a clear recommendation
    - Human: Written like a recruiter wrote it, not like a database dump

Author: SmartHire Capstone Project
"""

from typing import List, Dict, Optional
from datetime import datetime
from collections import Counter

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import Candidate, JobRequirement, MatchResult


# ─────────────────────────────────────────────────────────────────────
# VISUAL ELEMENTS
# Consistent formatting elements used across all reports
# ─────────────────────────────────────────────────────────────────────

WIDTH = 70  # Character width of report

def _divider(char: str = "─", width: int = WIDTH) -> str:
    """Return a horizontal divider line."""
    return char * width

def _header_box(title: str, char: str = "═", width: int = WIDTH) -> str:
    """Return a boxed header line."""
    padding = max(0, width - len(title) - 4)
    left_pad = padding // 2
    right_pad = padding - left_pad
    return (
        f"{char * width}\n"
        f"{char}{char} {' ' * left_pad}{title}{' ' * right_pad} {char}{char}\n"
        f"{char * width}"
    )

def _section_header(title: str, width: int = WIDTH) -> str:
    """Return a section header."""
    return f"\n{'▌'} {title.upper()}\n{'─' * width}"

def _score_bar(score: float, width: int = 40) -> str:
    """
    Visual ASCII progress bar for a score.

    e.g., score=75 → [██████████████████████████████░░░░░░░░░░] 75%

    Args:
        score : Score value 0–100
        width : Width of the bar in characters

    Returns:
        A formatted bar string
    """
    score = max(0, min(100, score))  # Clamp to 0–100
    filled = int((score / 100) * width)
    empty = width - filled

    # Pick bar color symbol based on score
    if score >= 80:
        filled_char = "█"
    elif score >= 60:
        filled_char = "▓"
    elif score >= 40:
        filled_char = "▒"
    else:
        filled_char = "░"

    bar = f"[{filled_char * filled}{'░' * empty}] {score:.1f}%"
    return bar

def _skill_list(skills: List[str], prefix: str = "  • ", columns: int = 2) -> str:
    """
    Format a list of skills into neat columns.

    Args:
        skills  : List of skill strings
        prefix  : Prefix before each skill
        columns : Number of columns to arrange skills in

    Returns:
        Multi-line string of formatted skills
    """
    if not skills:
        return "  (none)"

    lines = []
    # Arrange into columns
    col_width = max(len(s) for s in skills) + len(prefix) + 4
    col_width = min(col_width, 35)  # Cap column width

    for i in range(0, len(skills), columns):
        row_skills = skills[i:i + columns]
        row = "".join(
            f"{prefix}{skill:<{col_width}}"
            for skill in row_skills
        )
        lines.append(row.rstrip())

    return "\n".join(lines)

def _recommendation_banner(score: float) -> str:
    """Return a visually prominent recommendation banner."""
    if score >= 80:
        emoji = "✅"
        label = "STRONGLY RECOMMEND"
        note = "Outstanding candidate — prioritize for interview"
        border_char = "█"
    elif score >= 60:
        emoji = "✓ "
        label = "RECOMMEND"
        note = "Good fit — schedule for phone screen"
        border_char = "▓"
    elif score >= 40:
        emoji = "⚠ "
        label = "MAYBE — REVIEW CAREFULLY"
        note = "Partial fit — consider if pipeline is thin"
        border_char = "▒"
    else:
        emoji = "✗ "
        label = "NOT RECOMMENDED"
        note = "Significant gaps — would need substantial upskilling"
        border_char = "░"

    width = WIDTH
    border = border_char * width
    inner_label = f"{emoji} {label}"
    inner_note = f"   {note}"

    return (
        f"\n{border}\n"
        f"  {inner_label}\n"
        f"{inner_note}\n"
        f"{border}"
    )


# ─────────────────────────────────────────────────────────────────────
# REPORT 1: INDIVIDUAL CANDIDATE ANALYSIS REPORT
# ─────────────────────────────────────────────────────────────────────

def generate_candidate_report(result: MatchResult) -> str:
    """
    Generate a full, detailed analysis report for one candidate vs one job.

    Sections:
        1. Report header (title, date, job info)
        2. Candidate overview (name, contact, background)
        3. Score overview (visual bar + breakdown)
        4. Skills analysis (matched, missing, bonus)
        5. Experience analysis
        6. Education analysis
        7. AI prompts (ready to use)
        8. Final recommendation

    Args:
        result : A MatchResult from the matching engine

    Returns:
        Complete formatted report as a multi-line string
    """
    c = result.candidate
    j = result.job
    now = datetime.now().strftime("%B %d, %Y at %I:%M %p")

    lines = []

    # ── HEADER ──────────────────────────────────────────────────────
    lines.append(_header_box("SMARTHIRE — CANDIDATE ANALYSIS REPORT"))
    lines.append(f"  Generated : {now}")
    lines.append(f"  Algorithm : {result.algorithm_used}")
    lines.append(_divider())

    # ── CANDIDATE OVERVIEW ───────────────────────────────────────────
    lines.append(_section_header("Candidate Overview"))
    lines.append(f"  Name        : {c.name}")
    lines.append(f"  Email       : {c.email if c.email else 'Not found'}")
    lines.append(f"  Phone       : {c.phone if c.phone else 'Not found'}")
    lines.append(f"  Experience  : {c.experience} year(s)")
    lines.append(f"  Education   : {c.education}")

    if c.job_titles:
        lines.append(f"  Recent Role : {c.job_titles[0]}")
    if c.companies:
        lines.append(f"  Companies   : {', '.join(c.companies[:3])}")

    if c.summary:
        lines.append(f"\n  PROFESSIONAL SUMMARY:")
        # Word-wrap the summary to WIDTH-4 characters
        summary_words = c.summary.split()
        line_buf = "    "
        for word in summary_words:
            if len(line_buf) + len(word) + 1 > WIDTH - 2:
                lines.append(line_buf)
                line_buf = "    " + word + " "
            else:
                line_buf += word + " "
        if line_buf.strip():
            lines.append(line_buf)

    # ── JOB OVERVIEW ─────────────────────────────────────────────────
    lines.append(_section_header("Job Being Applied For"))
    lines.append(f"  Title           : {j.title}")
    lines.append(f"  Department      : {j.department}")
    lines.append(f"  Location        : {j.location}")
    lines.append(f"  Min Experience  : {j.min_experience} year(s)")
    lines.append(f"  Required Edu    : {j.required_education}")
    lines.append(f"  Salary Range    : {j.salary_range}")

    # ── SCORE OVERVIEW ────────────────────────────────────────────────
    lines.append(_section_header("Match Score Overview"))
    lines.append(f"\n  OVERALL SCORE:  {_score_bar(result.total_score)}")
    lines.append("")
    lines.append(f"  Skill Match     :  {_score_bar(result.skill_score * 2, 30)}")
    lines.append(f"                     ({result.skill_score:.1f} / 50.0 pts)")
    lines.append("")
    lines.append(f"  Experience Fit  :  {_score_bar(result.experience_score / 30 * 100, 30)}")
    lines.append(f"                     ({result.experience_score:.1f} / 30.0 pts)")
    lines.append("")
    lines.append(f"  Education Match :  {_score_bar(result.education_score / 20 * 100, 30)}")
    lines.append(f"                     ({result.education_score:.1f} / 20.0 pts)")

    if result.bonus_skills:
        bonus = c.score_breakdown.get('bonus_score', 0)
        lines.append("")
        lines.append(f"  Bonus Skills    :  +{bonus:.1f} pts "
                     f"({len(result.bonus_skills)} preferred skill(s))")

    # ── SKILLS ANALYSIS ───────────────────────────────────────────────
    lines.append(_section_header("Skills Analysis"))

    total_req = len(j.required_skills)
    total_matched = len(result.matched_skills)

    lines.append(
        f"  Required skills matched: {total_matched} of {total_req} "
        f"({(total_matched/max(total_req,1)*100):.0f}%)"
    )
    lines.append("")

    if result.matched_skills:
        lines.append("  ✓ MATCHED SKILLS:")
        lines.append(_skill_list(result.matched_skills))
    else:
        lines.append("  ✓ MATCHED SKILLS: None")

    lines.append("")

    if result.missing_skills:
        lines.append("  ✗ MISSING REQUIRED SKILLS:")
        lines.append(_skill_list(result.missing_skills))
    else:
        lines.append("  ✗ MISSING REQUIRED SKILLS: None — full match!")

    if result.bonus_skills:
        lines.append("")
        lines.append("  ⭐ BONUS (PREFERRED) SKILLS:")
        lines.append(_skill_list(result.bonus_skills))

    if c.skills:
        # Find skills the candidate has that aren't on either list
        req_set = {s.lower() for s in j.required_skills + j.preferred_skills}
        extra_skills = [s for s in c.skills if s.lower() not in req_set]
        if extra_skills:
            lines.append("")
            lines.append(f"  ℹ ADDITIONAL CANDIDATE SKILLS ({len(extra_skills)} total):")
            lines.append(_skill_list(extra_skills[:10]))
            if len(extra_skills) > 10:
                lines.append(f"    ... and {len(extra_skills) - 10} more")

    # ── EXPERIENCE ANALYSIS ───────────────────────────────────────────
    lines.append(_section_header("Experience Analysis"))
    lines.append(f"  Candidate experience : {c.experience} year(s)")
    lines.append(f"  Minimum required     : {j.min_experience} year(s)")
    if j.preferred_experience:
        lines.append(f"  Preferred experience : {j.preferred_experience} year(s)")

    exp_gap = j.min_experience - c.experience
    if exp_gap > 0:
        lines.append(f"  Gap                  : {exp_gap} year(s) below minimum")
    elif exp_gap == 0:
        lines.append(f"  Status               : Exactly meets minimum requirement")
    else:
        lines.append(f"  Exceeds minimum by   : {abs(exp_gap)} year(s)")

    if c.job_titles:
        lines.append("")
        lines.append("  PREVIOUS ROLES:")
        for title in c.job_titles[:5]:
            lines.append(f"    • {title}")

    if c.companies:
        lines.append("")
        lines.append("  COMPANIES WORKED AT:")
        for company in c.companies[:5]:
            lines.append(f"    • {company}")

    # ── EDUCATION ANALYSIS ────────────────────────────────────────────
    lines.append(_section_header("Education Analysis"))
    lines.append(f"  Candidate education  : {c.education}")
    lines.append(f"  Minimum required     : {j.required_education}")

    edu_map = {"phd": 5, "master's": 4, "bachelor's": 3,
               "associate's": 2, "high school": 1, "not specified": 0}
    cand_lvl = edu_map.get(c.education.lower(), 0)
    req_lvl = edu_map.get(j.required_education.lower(), 0)

    if req_lvl == 0:
        lines.append("  Status               : No education requirement for this role")
    elif cand_lvl >= req_lvl:
        lines.append("  Status               : ✓ Meets or exceeds requirement")
    else:
        gap = req_lvl - cand_lvl
        lines.append(f"  Status               : ✗ {gap} level(s) below requirement")

    # ── SCORING NOTES ─────────────────────────────────────────────────
    if result.notes:
        lines.append(_section_header("Scorer Notes"))
        for note in result.notes:
            lines.append(f"  ℹ {note}")

    # ── AI PROMPT HOOKS ───────────────────────────────────────────────
    lines.append(_section_header("AI Prompt Integration Points"))
    lines.append("  The following prompts are ready to send to an AI model:")
    lines.append("")
    lines.append("  1. MATCH EXPLANATION  → core/ai_prompts.build_matching_explanation_prompt(result)")
    lines.append("  2. INTERVIEW QUESTIONS → core/ai_prompts.build_interview_questions_prompt(result)")
    lines.append("  3. RESUME FEEDBACK    → core/ai_prompts.build_resume_feedback_prompt(result)")
    lines.append("  4. SCORE EXPLANATION  → core/ai_prompts.build_score_explanation_prompt(result)")

    # ── RECOMMENDATION ────────────────────────────────────────────────
    lines.append(_recommendation_banner(result.total_score))
    lines.append("")
    lines.append(_divider("═"))
    lines.append(f"  Report for: {c.name}  |  Job: {j.title}  |  Score: {result.total_score:.1f}/100")
    lines.append(_divider("═"))
    lines.append("")

    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────
# REPORT 2: CANDIDATE COMPARISON REPORT
# ─────────────────────────────────────────────────────────────────────

def generate_comparison_report(results: List[MatchResult], job: JobRequirement) -> str:
    """
    Side-by-side comparison of multiple candidates for the same job.

    Args:
        results : List of MatchResult objects (will be sorted by score)
        job     : The job all candidates were scored against

    Returns:
        Formatted comparison report string
    """
    if not results:
        return "No candidates to compare."

    sorted_results = sorted(results, key=lambda r: r.total_score, reverse=True)
    now = datetime.now().strftime("%B %d, %Y at %I:%M %p")

    lines = []
    lines.append(_header_box("SMARTHIRE — CANDIDATE COMPARISON REPORT"))
    lines.append(f"  Generated : {now}")
    lines.append(f"  Position  : {job.title}")
    lines.append(f"  Evaluated : {len(results)} candidate(s)")
    lines.append(_divider())

    # Score leaderboard
    lines.append(_section_header("Score Leaderboard"))
    lines.append(f"  {'Rank':<5} {'Candidate':<25} {'Score':<10} {'Recommendation'}")
    lines.append(f"  {'─'*4} {'─'*24} {'─'*9} {'─'*30}")

    for rank, result in enumerate(sorted_results, 1):
        c = result.candidate
        rec_short = {
            "✅ STRONGLY RECOMMEND": "Strongly Recommend",
            "✓  RECOMMEND": "Recommend",
            "⚠  MAYBE — Review Carefully": "Maybe",
            "✗  NOT RECOMMENDED": "Not Recommended",
        }.get(c.recommendation_label, c.recommendation_label)

        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(rank, f"#{rank} ")
        lines.append(
            f"  {medal:<5} {c.name:<25} "
            f"{result.total_score:>5.1f}/100  {rec_short}"
        )

    # Detailed breakdown table
    lines.append(_section_header("Score Breakdown Comparison"))
    lines.append(
        f"  {'Candidate':<20} {'Skills':>8} {'Exp':>8} {'Edu':>8} {'Total':>8} {'Matched Skills':>5}"
    )
    lines.append(f"  {'─'*19} {'─'*8} {'─'*8} {'─'*8} {'─'*8} {'─'*5}")

    for result in sorted_results:
        c = result.candidate
        matched_pct = (
            f"{len(result.matched_skills)}/{len(job.required_skills)}"
            if job.required_skills else "N/A"
        )
        lines.append(
            f"  {c.name:<20} "
            f"{result.skill_score:>7.1f} "
            f"{result.experience_score:>7.1f} "
            f"{result.education_score:>7.1f} "
            f"{result.total_score:>7.1f} "
            f"  {matched_pct:>5}"
        )

    # Skill coverage across candidates
    lines.append(_section_header("Skill Coverage Matrix"))
    lines.append("  Which candidates cover which required skills:\n")

    if job.required_skills:
        # Header row (candidates)
        cand_names = [r.candidate.name.split()[0] for r in sorted_results[:5]]
        header = f"  {'Skill':<25}" + "".join(f" {n[:8]:<10}" for n in cand_names)
        lines.append(header)
        lines.append(f"  {'─'*24}" + "─" * (11 * len(cand_names)))

        for skill in job.required_skills[:15]:  # Show first 15 skills
            row = f"  {skill[:24]:<25}"
            for result in sorted_results[:5]:
                has_it = skill in result.matched_skills
                row += f" {'✓':<10}" if has_it else f" {'✗':<10}"
            lines.append(row)
    else:
        lines.append("  No required skills specified for this job.")

    # Common strengths and gaps
    lines.append(_section_header("Talent Pool Insights"))

    all_skills = []
    for r in sorted_results:
        all_skills.extend(r.candidate.skills)
    skill_counts = Counter(all_skills)

    # Most common skills in the pool
    common_skills = skill_counts.most_common(8)
    if common_skills:
        lines.append("  MOST COMMON SKILLS IN CANDIDATE POOL:")
        for skill, count in common_skills:
            pct = count / len(results) * 100
            lines.append(f"    • {skill:<30} {count}/{len(results)} candidates ({pct:.0f}%)")

    # Universal gaps (skills ALL candidates are missing)
    if job.required_skills:
        all_missing = []
        for r in sorted_results:
            all_missing.extend(r.missing_skills)
        missing_counts = Counter(all_missing)
        universal_gaps = [
            skill for skill, count in missing_counts.items()
            if count == len(results)
        ]

        if universal_gaps:
            lines.append("")
            lines.append("  SKILLS NO CANDIDATES HAVE (universal gaps):")
            for skill in universal_gaps[:5]:
                lines.append(f"    ✗ {skill} — consider lowering requirement or broadening search")

    # Summary
    scores = [r.total_score for r in results]
    avg = sum(scores) / len(scores)
    strongly_rec = sum(1 for s in scores if s >= 80)
    recommend = sum(1 for s in scores if 60 <= s < 80)

    lines.append(_section_header("Hiring Recommendation Summary"))
    lines.append(f"  Average score across pool : {avg:.1f}/100")
    lines.append(f"  Top candidate             : {sorted_results[0].candidate.name} ({sorted_results[0].total_score:.1f}/100)")
    lines.append(f"  Strongly recommend        : {strongly_rec} candidate(s)")
    lines.append(f"  Recommend                 : {recommend} candidate(s)")
    lines.append("")
    lines.append(f"  NEXT STEP: Interview the top {min(3, len(results))} candidates:")
    for result in sorted_results[:3]:
        c = result.candidate
        lines.append(
            f"    → {c.name} ({result.total_score:.1f}/100) — {c.email or 'no email'}"
        )

    lines.append("")
    lines.append(_divider("═"))

    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────
# REPORT 3: QUICK ONE-LINE SUMMARY (for logging / progress output)
# ─────────────────────────────────────────────────────────────────────

def generate_quick_summary(result: MatchResult) -> str:
    """
    One-line summary of a match result for console logging.

    Args:
        result : MatchResult object

    Returns:
        Single formatted line
    """
    c = result.candidate
    j = result.job

    # Determine recommendation symbol
    if result.total_score >= 80:
        symbol = "✅"
    elif result.total_score >= 60:
        symbol = "✓ "
    elif result.total_score >= 40:
        symbol = "⚠ "
    else:
        symbol = "✗ "

    return (
        f"{symbol} {c.name:<22} → {j.title:<30} "
        f"Score: {result.total_score:>5.1f}/100  "
        f"Skills: {len(result.matched_skills)}/{len(j.required_skills) or '?'}  "
        f"Exp: {c.experience}yr"
    )