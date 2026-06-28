"""
reports/exporter.py
===================
Multi-Format Report Exporter — SmartHire Intelligent Hiring Assistant

Exports MatchResults and candidate analysis reports in three formats:

    1. TXT  — Plain text report (the full candidate_report from reporter.py)
    2. JSON — Machine-readable structured data (for API integrations)
    3. HTML — Interactive web report with styling and visual score bars

The HTML report is a self-contained single-file dashboard that:
    - Displays a score gauge
    - Shows skill match with color-coded pills
    - Lists all sections in a clean, professional layout
    - Works offline (no external CDN dependencies for core styles)

Author: SmartHire Capstone Project
"""

import os
import json
from typing import List
from datetime import datetime

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import MatchResult, JobRequirement
from reports.reporter import generate_candidate_report, generate_comparison_report
from utils.file_manager import (
    save_report_text, save_match_result_json,
    save_batch_results_json, save_html_report, ensure_directory
)


# ─────────────────────────────────────────────────────────────────────
# TXT EXPORT
# ─────────────────────────────────────────────────────────────────────

def export_as_txt(
    result: MatchResult,
    output_dir: str = "data/outputs"
) -> str:
    """
    Export a candidate report as a plain-text .txt file.

    Args:
        result     : MatchResult to export
        output_dir : Directory to save into

    Returns:
        Path to the saved file
    """
    report_text = generate_candidate_report(result)
    filepath = save_report_text(
        report_text,
        result.candidate.name,
        output_dir
    )
    return filepath


def export_batch_as_txt(
    results: List[MatchResult],
    job: JobRequirement,
    output_dir: str = "data/outputs"
) -> str:
    """
    Export a full comparison report for a batch of candidates as TXT.

    Args:
        results    : List of MatchResults
        job        : Job they were all scored against
        output_dir : Output directory

    Returns:
        Path to the saved file
    """
    comparison_text = generate_comparison_report(results, job)
    safe_job = job.title.replace(' ', '_').lower()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"comparison__{safe_job}__{timestamp}.txt"

    ensure_directory(output_dir)
    filepath = os.path.join(output_dir, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(comparison_text)
    return filepath


# ─────────────────────────────────────────────────────────────────────
# JSON EXPORT
# ─────────────────────────────────────────────────────────────────────

def export_as_json(
    result: MatchResult,
    output_dir: str = "data/outputs"
) -> str:
    """
    Export a MatchResult as a structured JSON file.

    Args:
        result     : MatchResult to export
        output_dir : Directory to save into

    Returns:
        Path to the saved file
    """
    return save_match_result_json(result, output_dir)


def export_batch_as_json(
    results: List[MatchResult],
    job: JobRequirement,
    output_dir: str = "data/outputs"
) -> str:
    """
    Export all results in a batch as one JSON file.

    Args:
        results    : All MatchResults
        job        : The job they were matched against
        output_dir : Output directory

    Returns:
        Path to the saved batch JSON file
    """
    return save_batch_results_json(results, job.title, output_dir)


# ─────────────────────────────────────────────────────────────────────
# HTML EXPORT
# ─────────────────────────────────────────────────────────────────────

def _score_color(score: float) -> str:
    """Return a CSS color hex code for a given score."""
    if score >= 80:
        return "#22c55e"   # green
    elif score >= 60:
        return "#3b82f6"   # blue
    elif score >= 40:
        return "#f59e0b"   # amber
    else:
        return "#ef4444"   # red


def _skill_pill(skill: str, matched: bool) -> str:
    """Return an HTML span element styled as a skill pill."""
    if matched:
        style = "background:#dcfce7; color:#166534; border:1px solid #86efac;"
        icon = "✓"
    else:
        style = "background:#fee2e2; color:#991b1b; border:1px solid #fca5a5;"
        icon = "✗"
    return (
        f'<span style="display:inline-block; padding:3px 10px; margin:3px; '
        f'border-radius:999px; font-size:13px; font-family:monospace; {style}">'
        f'{icon} {skill}</span>'
    )


def export_as_html(
    result: MatchResult,
    output_dir: str = "data/outputs"
) -> str:
    """
    Export a rich HTML report for a single candidate match.

    The HTML file is fully self-contained — no external resources needed.

    Args:
        result     : MatchResult to export
        output_dir : Directory to save into

    Returns:
        Path to the saved HTML file
    """
    c = result.candidate
    j = result.job
    score = result.total_score
    color = _score_color(score)
    now = datetime.now().strftime("%B %d, %Y at %I:%M %p")

    # Build skill pills
    matched_set = set(result.matched_skills)
    required_pills = "".join(
        _skill_pill(skill, skill in matched_set)
        for skill in j.required_skills
    ) if j.required_skills else "<em>No required skills specified</em>"

    preferred_pills = "".join(
        _skill_pill(skill, skill in result.bonus_skills)
        for skill in j.preferred_skills
    ) if j.preferred_skills else "<em>None specified</em>"

    extra_skills = [s for s in c.skills if s not in matched_set and s not in set(j.preferred_skills)]
    extra_pills = "".join(
        f'<span style="display:inline-block; padding:3px 10px; margin:3px; '
        f'border-radius:999px; font-size:13px; font-family:monospace; '
        f'background:#f1f5f9; color:#475569; border:1px solid #cbd5e1;">'
        f'{skill}</span>'
        for skill in extra_skills[:20]
    )

    # Score bar widths
    skill_pct = min(result.skill_score / 50 * 100, 100)
    exp_pct = min(result.experience_score / 30 * 100, 100)
    edu_pct = min(result.education_score / 20 * 100, 100)

    # Recommendation
    rec_label = c.recommendation_label
    rec_color = _score_color(score)

    # Notes list
    notes_html = "".join(
        f'<li style="margin-bottom:6px;">{note}</li>'
        for note in result.notes
    ) if result.notes else "<li>No additional notes.</li>"

    # Previous roles
    roles_html = "".join(
        f'<li>{title}</li>'
        for title in (c.job_titles[:5] if c.job_titles else [])
    ) or "<li>Not specified</li>"

    companies_html = "".join(
        f'<li>{company}</li>'
        for company in (c.companies[:5] if c.companies else [])
    ) or "<li>Not specified</li>"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>SmartHire Report — {c.name}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      background: #f8fafc;
      color: #1e293b;
      line-height: 1.6;
    }}
    .container {{ max-width: 900px; margin: 0 auto; padding: 24px; }}
    .header {{
      background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
      color: white;
      padding: 32px;
      border-radius: 12px;
      margin-bottom: 24px;
    }}
    .header h1 {{ font-size: 24px; font-weight: 700; margin-bottom: 4px; }}
    .header .subtitle {{ color: #94a3b8; font-size: 14px; }}
    .card {{
      background: white;
      border-radius: 12px;
      padding: 24px;
      margin-bottom: 20px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.1);
      border: 1px solid #e2e8f0;
    }}
    .card h2 {{
      font-size: 16px;
      font-weight: 600;
      color: #475569;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      margin-bottom: 16px;
      padding-bottom: 8px;
      border-bottom: 2px solid #f1f5f9;
    }}
    .score-circle {{
      width: 120px; height: 120px;
      border-radius: 50%;
      background: conic-gradient({color} {score}%, #e2e8f0 0);
      display: flex; align-items: center; justify-content: center;
      margin: 0 auto 16px;
      box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }}
    .score-inner {{
      width: 90px; height: 90px;
      border-radius: 50%;
      background: white;
      display: flex; align-items: center; justify-content: center;
      flex-direction: column;
    }}
    .score-number {{ font-size: 26px; font-weight: 800; color: {color}; }}
    .score-label {{ font-size: 10px; color: #94a3b8; font-weight: 500; }}
    .bar-container {{ margin-bottom: 16px; }}
    .bar-label {{
      display: flex; justify-content: space-between;
      font-size: 13px; margin-bottom: 4px; color: #64748b;
    }}
    .bar-track {{
      height: 10px; background: #f1f5f9;
      border-radius: 5px; overflow: hidden;
    }}
    .bar-fill {{
      height: 100%; border-radius: 5px;
      transition: width 0.3s ease;
    }}
    .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
    .info-row {{
      display: flex; justify-content: space-between;
      padding: 8px 0; border-bottom: 1px solid #f8fafc;
      font-size: 14px;
    }}
    .info-row:last-child {{ border-bottom: none; }}
    .info-label {{ color: #64748b; }}
    .info-value {{ font-weight: 500; }}
    .recommendation {{
      text-align: center; padding: 20px;
      border-radius: 12px;
      background: {color}18;
      border: 2px solid {color}40;
      font-size: 20px; font-weight: 700;
      color: {color};
    }}
    .footer {{
      text-align: center;
      color: #94a3b8;
      font-size: 12px;
      margin-top: 24px;
      padding: 16px;
    }}
    ul {{ padding-left: 20px; }}
    li {{ margin-bottom: 4px; font-size: 14px; }}
    @media (max-width: 600px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
<div class="container">

  <!-- HEADER -->
  <div class="header">
    <h1>🧠 SmartHire — Candidate Analysis Report</h1>
    <div class="subtitle">Generated {now} &nbsp;|&nbsp; Algorithm: {result.algorithm_used}</div>
  </div>

  <!-- SCORE -->
  <div class="card" style="text-align:center;">
    <h2>Overall Match Score</h2>
    <div class="score-circle">
      <div class="score-inner">
        <div class="score-number">{score:.0f}</div>
        <div class="score-label">OUT OF 100</div>
      </div>
    </div>
    <div class="recommendation">{rec_label}</div>
    <br>
    <div class="bar-container">
      <div class="bar-label"><span>Skill Match ({result.skill_score:.1f}/50)</span><span>{skill_pct:.0f}%</span></div>
      <div class="bar-track"><div class="bar-fill" style="width:{skill_pct}%;background:#6366f1;"></div></div>
    </div>
    <div class="bar-container">
      <div class="bar-label"><span>Experience ({result.experience_score:.1f}/30)</span><span>{exp_pct:.0f}%</span></div>
      <div class="bar-track"><div class="bar-fill" style="width:{exp_pct}%;background:#8b5cf6;"></div></div>
    </div>
    <div class="bar-container">
      <div class="bar-label"><span>Education ({result.education_score:.1f}/20)</span><span>{edu_pct:.0f}%</span></div>
      <div class="bar-track"><div class="bar-fill" style="width:{edu_pct}%;background:#a78bfa;"></div></div>
    </div>
  </div>

  <!-- CANDIDATE + JOB INFO -->
  <div class="grid-2">
    <div class="card">
      <h2>Candidate</h2>
      <div class="info-row"><span class="info-label">Name</span><span class="info-value">{c.name}</span></div>
      <div class="info-row"><span class="info-label">Email</span><span class="info-value">{c.email or '—'}</span></div>
      <div class="info-row"><span class="info-label">Phone</span><span class="info-value">{c.phone or '—'}</span></div>
      <div class="info-row"><span class="info-label">Experience</span><span class="info-value">{c.experience} year(s)</span></div>
      <div class="info-row"><span class="info-label">Education</span><span class="info-value">{c.education}</span></div>
      <div class="info-row"><span class="info-label">Skills Count</span><span class="info-value">{c.skill_count} skills</span></div>
    </div>
    <div class="card">
      <h2>Job Position</h2>
      <div class="info-row"><span class="info-label">Title</span><span class="info-value">{j.title}</span></div>
      <div class="info-row"><span class="info-label">Department</span><span class="info-value">{j.department}</span></div>
      <div class="info-row"><span class="info-label">Location</span><span class="info-value">{j.location}</span></div>
      <div class="info-row"><span class="info-label">Min Experience</span><span class="info-value">{j.min_experience} year(s)</span></div>
      <div class="info-row"><span class="info-label">Education Req</span><span class="info-value">{j.required_education}</span></div>
      <div class="info-row"><span class="info-label">Salary</span><span class="info-value">{j.salary_range}</span></div>
    </div>
  </div>

  <!-- SKILLS -->
  <div class="card">
    <h2>Required Skills ({len(result.matched_skills)}/{len(j.required_skills)} matched)</h2>
    <div>{required_pills}</div>
  </div>

  <div class="card">
    <h2>Preferred Skills</h2>
    <div>{preferred_pills}</div>
  </div>

  {"<div class='card'><h2>Additional Candidate Skills</h2><div>" + extra_pills + "</div></div>" if extra_pills else ""}

  <!-- WORK HISTORY -->
  <div class="grid-2">
    <div class="card">
      <h2>Previous Roles</h2>
      <ul>{roles_html}</ul>
    </div>
    <div class="card">
      <h2>Companies</h2>
      <ul>{companies_html}</ul>
    </div>
  </div>

  <!-- NOTES -->
  <div class="card">
    <h2>Scorer Notes & Observations</h2>
    <ul>{notes_html}</ul>
  </div>

  <!-- FOOTER -->
  <div class="footer">
    SmartHire Intelligent Hiring Assistant &nbsp;•&nbsp; Capstone Project &nbsp;•&nbsp; {now}
    <br>This report was generated algorithmically. All hiring decisions should involve human judgment.
  </div>

</div>
</body>
</html>"""

    filename_base = f"report_{c.name.replace(' ', '_').lower()}"
    filepath = save_html_report(html, filename_base, output_dir)
    return filepath


# ─────────────────────────────────────────────────────────────────────
# REPORT EXPORTER CLASS (Object-Oriented Interface)
# ─────────────────────────────────────────────────────────────────────

class ReportExporter:
    """
    Object-oriented facade for all export functions.

    Provides a single object that can be configured with an output
    directory and then used to export any result in any format.

    Usage:
        exporter = ReportExporter(output_dir="data/outputs")
        txt_path  = exporter.export_txt(result)
        json_path = exporter.export_json(result)
        html_path = exporter.export_html(result)
    """

    def __init__(self, output_dir: str = "data/outputs"):
        """
        Args:
            output_dir : Directory where all exported files will be saved
        """
        self.output_dir = output_dir
        ensure_directory(output_dir)

    def export_txt(self, result: MatchResult) -> str:
        """Export a single result as TXT. Returns path."""
        path = export_as_txt(result, self.output_dir)
        print(f"  [Exporter] TXT saved: {path}")
        return path

    def export_json(self, result: MatchResult) -> str:
        """Export a single result as JSON. Returns path."""
        path = export_as_json(result, self.output_dir)
        print(f"  [Exporter] JSON saved: {path}")
        return path

    def export_html(self, result: MatchResult) -> str:
        """Export a single result as HTML. Returns path."""
        path = export_as_html(result, self.output_dir)
        print(f"  [Exporter] HTML saved: {path}")
        return path

    def export_all_formats(self, result: MatchResult) -> dict:
        """
        Export a result in all three formats (TXT, JSON, HTML).

        Returns:
            Dict with keys 'txt', 'json', 'html' → file paths
        """
        return {
            "txt": self.export_txt(result),
            "json": self.export_json(result),
            "html": self.export_html(result),
        }

    def export_batch(
        self,
        results: List[MatchResult],
        job: JobRequirement
    ) -> dict:
        """
        Export a full batch of results.

        Returns:
            Dict with 'comparison_txt' and 'batch_json' paths
        """
        txt_path = export_batch_as_txt(results, job, self.output_dir)
        json_path = export_batch_as_json(results, job, self.output_dir)
        print(f"  [Exporter] Batch TXT saved:  {txt_path}")
        print(f"  [Exporter] Batch JSON saved: {json_path}")
        return {"comparison_txt": txt_path, "batch_json": json_path}