"""
app.py
======
Flask Backend Server for SmartHire — Intelligent Hiring Assistant

Exposes REST APIs and serves the single-page dashboard frontend.
Allows users to upload resumes, manage job descriptions, run match scoring,
compare algorithms (A/B testing), and view candidate report leaderboards.
"""

import os
import sys
import json
from datetime import datetime
from flask import Flask, request, jsonify, render_template, send_from_directory

# Ensure hiring_assistant folder is in the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.models import Candidate, JobRequirement, MatchResult
from core.parser import parse_resume, parse_resume_from_file
from core.matcher import WeightedScoring, BasicScoring, ABTestRunner, rank_candidates
from core.ai_prompts import (
    build_extraction_prompt,
    build_categorization_prompt,
    build_matching_explanation_prompt,
    build_interview_questions_prompt,
    build_resume_feedback_prompt,
    build_score_explanation_prompt
)
from utils.file_manager import (
    load_all_resumes_from_folder,
    load_all_jobs_from_folder,
    load_job_from_json,
    list_output_files,
    ensure_directory
)
from reports.reporter import generate_candidate_report, generate_comparison_report, generate_quick_summary
from reports.exporter import ReportExporter

app = Flask(__name__, static_folder="static", template_folder="templates")

# Configure directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESUMES_DIR = os.path.join(BASE_DIR, "data", "resumes")
JOBS_DIR = os.path.join(BASE_DIR, "data", "jobs")
OUTPUTS_DIR = os.path.join(BASE_DIR, "data", "outputs")

# Ensure folders exist
ensure_directory(RESUMES_DIR)
ensure_directory(JOBS_DIR)
ensure_directory(OUTPUTS_DIR)

# Exporter
exporter = ReportExporter(OUTPUTS_DIR)


# ─────────────────────────────────────────────────────────────────────
# HTML ROUTES
# ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Render the dashboard UI."""
    return render_template("index.html")


# ─────────────────────────────────────────────────────────────────────
# API: JOBS
# ─────────────────────────────────────────────────────────────────────

@app.route("/api/jobs", methods=["GET"])
def get_jobs():
    """Retrieve all available job descriptions."""
    try:
        jobs = load_all_jobs_from_folder(JOBS_DIR)
        jobs_list = []
        for filename, job in jobs.items():
            job_dict = job.to_dict()
            job_dict["filename"] = filename
            jobs_list.append(job_dict)
        return jsonify(jobs_list)
    except Exception as e:
        return jsonify({"error": f"Failed to load jobs: {str(e)}"}), 500


@app.route("/api/jobs", methods=["POST"])
def create_job():
    """Create a new job description."""
    try:
        data = request.json
        if not data or "title" not in data:
            return jsonify({"error": "Missing required field 'title'"}), 400

        # Build job requirement to validate
        job = JobRequirement.from_dict(data)

        # Write to JSON
        safe_title = job.title.replace(" ", "_").lower()
        for char in ['/', '\\', ':', '*', '?', '"', '<', '>', '|']:
            safe_title = safe_title.replace(char, '')
        filename = f"{safe_title}.json"
        filepath = os.path.join(JOBS_DIR, filename)

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(job.to_dict(), f, indent=2, ensure_ascii=False)

        job_dict = job.to_dict()
        job_dict["filename"] = filename
        return jsonify({"message": "Job created successfully", "job": job_dict})
    except Exception as e:
        return jsonify({"error": f"Failed to save job: {str(e)}"}), 500


# ─────────────────────────────────────────────────────────────────────
# API: RESUMES
# ─────────────────────────────────────────────────────────────────────

@app.route("/api/resumes", methods=["GET"])
def get_resumes():
    """Retrieve list of available resume filenames."""
    try:
        files = [f for f in os.listdir(RESUMES_DIR) if f.endswith('.txt')]
        resumes = []
        for f in files:
            resumes.append({"filename": f})
        return jsonify(resumes)
    except Exception as e:
        return jsonify({"error": f"Failed to load resumes: {str(e)}"}), 500


@app.route("/api/resumes/parse", methods=["POST"])
def parse_resume_endpoint():
    """Parse raw resume text or file."""
    try:
        if "file" in request.files:
            file = request.files["file"]
            if not file.filename.endswith(".txt"):
                return jsonify({"error": "Only plain text (.txt) files are supported"}), 400
            
            raw_text = file.read().decode("utf-8", errors="replace")
            # Save file to resumes folder
            filepath = os.path.join(RESUMES_DIR, file.filename)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(raw_text)
            
            candidate = parse_resume(raw_text)
            response_data = candidate.to_dict()
            response_data["filename"] = file.filename
            return jsonify(response_data)

        elif request.json and "text" in request.json:
            raw_text = request.json["text"]
            name = request.json.get("name", "pasted_resume")
            safe_name = name.replace(" ", "_").lower()
            filename = f"resume__{safe_name}__{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            
            filepath = os.path.join(RESUMES_DIR, filename)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(raw_text)
                
            candidate = parse_resume(raw_text)
            response_data = candidate.to_dict()
            response_data["filename"] = filename
            return jsonify(response_data)
        
        return jsonify({"error": "No resume file or text provided"}), 400
    except Exception as e:
        return jsonify({"error": f"Parsing failed: {str(e)}"}), 500


# ─────────────────────────────────────────────────────────────────────
# API: MATCHING & DECISION MAKING
# ─────────────────────────────────────────────────────────────────────

@app.route("/api/match", methods=["POST"])
def match_candidate_endpoint():
    """Match a specific candidate resume against a job."""
    try:
        data = request.json
        if not data or "resume_filename" not in data or "job_filename" not in data:
            return jsonify({"error": "Missing resume_filename or job_filename"}), 400

        resume_path = os.path.join(RESUMES_DIR, data["resume_filename"])
        job_path = os.path.join(JOBS_DIR, data["job_filename"])

        if not os.path.exists(resume_path) or not os.path.exists(job_path):
            return jsonify({"error": "Resume or Job file not found on disk"}), 404

        candidate = parse_resume_from_file(resume_path)
        job = load_job_from_json(job_path)

        strategy_name = data.get("strategy", "weighted")
        
        # Scoring strategy initialization
        if strategy_name == "basic":
            strategy = BasicScoring()
        else:
            skills_w = float(data.get("skills_weight", 50.0))
            exp_w = float(data.get("experience_weight", 30.0))
            edu_w = float(data.get("education_weight", 20.0))
            strategy = WeightedScoring(skills_w, exp_w, edu_w)

        result = strategy.calculate(candidate, job)

        # Export result formats
        export_paths = exporter.export_all_formats(result)
        
        # Build AI prompts based on the results
        ai_prompts = {
            "extraction": build_extraction_prompt(candidate.raw_text),
            "categorization": build_categorization_prompt(candidate.skills),
            "matching": build_matching_explanation_prompt(result),
            "recommendation": build_interview_questions_prompt(result),
            "resume_feedback": build_resume_feedback_prompt(result),
            "score_explanation": build_score_explanation_prompt(result)
        }

        response = {
            "match_result": result.to_dict(),
            "report_text": generate_candidate_report(result),
            "quick_summary": generate_quick_summary(result),
            "ai_prompts": ai_prompts,
            "exports": {
                "txt": os.path.basename(export_paths["txt"]),
                "json": os.path.basename(export_paths["json"]),
                "html": os.path.basename(export_paths["html"])
            }
        }
        return jsonify(response)
    except Exception as e:
        return jsonify({"error": f"Matching failed: {str(e)}"}), 500


@app.route("/api/abtest", methods=["POST"])
def abtest_endpoint():
    """Compare Basic vs Weighted scoring side-by-side."""
    try:
        data = request.json
        if not data or "resume_filename" not in data or "job_filename" not in data:
            return jsonify({"error": "Missing resume_filename or job_filename"}), 400

        resume_path = os.path.join(RESUMES_DIR, data["resume_filename"])
        job_path = os.path.join(JOBS_DIR, data["job_filename"])

        if not os.path.exists(resume_path) or not os.path.exists(job_path):
            return jsonify({"error": "Resume or Job file not found"}), 404

        candidate = parse_resume_from_file(resume_path)
        job = load_job_from_json(job_path)

        # Run custom weighted strategy if weights are provided
        skills_w = float(data.get("skills_weight", 50.0))
        exp_w = float(data.get("experience_weight", 30.0))
        edu_w = float(data.get("education_weight", 20.0))

        runner = ABTestRunner(strategies=[
            BasicScoring(),
            WeightedScoring(skills_w, exp_w, edu_w)
        ])

        comparison = runner.compare(candidate, job)

        # Construct serializable output
        response = {
            "scores": comparison["scores"],
            "average_score": comparison["average_score"],
            "agreement": comparison["agreement"],
            "summary": comparison["summary"],
            "details": [r.to_dict() for r in comparison["results"]]
        }
        return jsonify(response)
    except Exception as e:
        return jsonify({"error": f"A/B test execution failed: {str(e)}"}), 500


@app.route("/api/batch", methods=["POST"])
def batch_match_endpoint():
    """Match all resumes in data/resumes against a specific job."""
    try:
        data = request.json
        if not data or "job_filename" not in data:
            return jsonify({"error": "Missing job_filename"}), 400

        job_path = os.path.join(JOBS_DIR, data["job_filename"])
        if not os.path.exists(job_path):
            return jsonify({"error": "Job file not found"}), 404

        job = load_job_from_json(job_path)

        # Load all resumes
        resumes_dict = load_all_resumes_from_folder(RESUMES_DIR)
        if not resumes_dict:
            return jsonify({"error": "No resumes found in database"}), 400

        candidates = []
        for filename, text in resumes_dict.items():
            try:
                c = parse_resume_from_file(os.path.join(RESUMES_DIR, filename))
                candidates.append(c)
            except Exception as e:
                print(f"[API Warning] Failed to parse {filename}: {e}")

        # Weighted strategy setup
        skills_w = float(data.get("skills_weight", 50.0))
        exp_w = float(data.get("experience_weight", 30.0))
        edu_w = float(data.get("education_weight", 20.0))
        strategy = WeightedScoring(skills_w, exp_w, edu_w)

        results = rank_candidates(candidates, job, strategy)

        # Export batch reports
        batch_paths = exporter.export_batch(results, job)

        comparison_report = generate_comparison_report(results, job)

        # Return ranking summary
        response = {
            "job_title": job.title,
            "total_candidates": len(results),
            "leaderboard": [
                {
                    "rank": i + 1,
                    "candidate_name": r.candidate.name,
                    "filename": [f for f in os.listdir(RESUMES_DIR) if r.candidate.name.replace(" ", "_").lower() in f.replace(" ", "_").lower()][0] if any(r.candidate.name.replace(" ", "_").lower() in f.replace(" ", "_").lower() for f in os.listdir(RESUMES_DIR)) else "unknown.txt",
                    "score": r.total_score,
                    "skills_matched": len(r.matched_skills),
                    "total_required_skills": len(job.required_skills),
                    "experience": r.candidate.experience,
                    "recommendation": r.recommendation
                }
                for i, r in enumerate(results)
            ],
            "comparison_report": comparison_report,
            "exports": {
                "txt": os.path.basename(batch_paths["comparison_txt"]),
                "json": os.path.basename(batch_paths["batch_json"])
            }
        }
        return jsonify(response)
    except Exception as e:
        return jsonify({"error": f"Batch ranking failed: {str(e)}"}), 500


# ─────────────────────────────────────────────────────────────────────
# API: OUTPUTS & DOWNLOADS
# ─────────────────────────────────────────────────────────────────────

@app.route("/api/outputs", methods=["GET"])
def get_outputs():
    """Retrieve lists of generated output reports."""
    try:
        files = list_output_files(OUTPUTS_DIR)
        formatted_files = {
            "json": [os.path.basename(p) for p in files["json"]],
            "txt": [os.path.basename(p) for p in files["txt"]],
            "html": [os.path.basename(p) for p in files["html"]]
        }
        return jsonify(formatted_files)
    except Exception as e:
        return jsonify({"error": f"Failed to list output files: {str(e)}"}), 500


@app.route("/api/outputs/download/<filename>", methods=["GET"])
def download_output_file(filename):
    """Download a report file from the outputs directory."""
    try:
        return send_from_directory(OUTPUTS_DIR, filename, as_attachment=True)
    except Exception as e:
        return jsonify({"error": f"File download failed: {str(e)}"}), 404


if __name__ == "__main__":
    print("[SmartHire Server] Starting local Web Application Server...")
    print("  URL: http://127.0.0.1:5000/")
    app.run(debug=True, port=5000)
