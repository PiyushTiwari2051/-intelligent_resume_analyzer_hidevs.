"""
main.py
=======
Command-Line Interface (CLI) for SmartHire — Intelligent Hiring Assistant

Allows hiring managers and HR users to batch evaluate resumes, run A/B testing
between scoring algorithms, and export reports in TXT, JSON, and HTML format.
"""

import os
import argparse
import sys

# Reconfigure stdout to use UTF-8 to prevent encoding crashes on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Ensure hiring_assistant folder is in the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.parser import parse_resume_from_file
from core.matcher import rank_candidates, ABTestRunner, WeightedScoring, BasicScoring
from utils.file_manager import (
    load_all_resumes_from_folder,
    load_all_jobs_from_folder,
    load_job_from_json,
    list_output_files
)
from reports.reporter import generate_candidate_report, generate_comparison_report, generate_quick_summary
from reports.exporter import ReportExporter

def run_cli():
    parser = argparse.ArgumentParser(
        description="SmartHire — Intelligent Hiring Assistant CLI Engine"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # Command: list
    list_parser = subparsers.add_parser("list", help="List available jobs, resumes, or outputs")
    list_parser.add_argument(
        "--type", choices=["jobs", "resumes", "outputs", "all"], default="all",
        help="Type of resources to list"
    )

    # Command: match
    match_parser = subparsers.add_parser("match", help="Match a resume against a job description")
    match_parser.add_argument("--resume", required=True, help="Filename or full path of candidate resume (.txt)")
    match_parser.add_argument("--job", required=True, help="Filename or full path of job JSON description")
    match_parser.add_argument(
        "--strategy", choices=["basic", "weighted"], default="weighted",
        help="Scoring algorithm strategy (default: weighted)"
    )
    match_parser.add_argument("--export", action="store_true", help="Save the result in all export formats")

    # Command: batch
    batch_parser = subparsers.add_parser("batch", help="Batch rank all resumes in folder against a job")
    batch_parser.add_argument("--job", required=True, help="Filename or path of job JSON")
    batch_parser.add_argument("--resumes-dir", default="hiring_assistant/data/resumes", help="Path to resumes folder")
    batch_parser.add_argument("--top", type=int, help="Limit results to top N candidates")
    batch_parser.add_argument("--export", action="store_true", help="Save results as batch JSON and TXT report")

    # Command: abtest
    ab_parser = subparsers.add_parser("abtest", help="Run A/B testing on scoring strategies for a resume and job")
    ab_parser.add_argument("--resume", required=True, help="Filename or path of resume (.txt)")
    ab_parser.add_argument("--job", required=True, help="Filename or path of job JSON")

    args = parser.parse_args()

    # Default paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    resumes_default_dir = os.path.join(base_dir, "data", "resumes")
    jobs_default_dir = os.path.join(base_dir, "data", "jobs")
    outputs_default_dir = os.path.join(base_dir, "data", "outputs")

    if not args.command:
        parser.print_help()
        sys.exit(0)

    # Helper: resolve paths
    def resolve_resume(path):
        if os.path.exists(path):
            return path
        # Try local path inside resumes_default_dir
        local_path = os.path.join(resumes_default_dir, path)
        if os.path.exists(local_path):
            return local_path
        print(f"Error: Resume file '{path}' not found.")
        sys.exit(1)

    def resolve_job(path):
        if os.path.exists(path):
            return path
        # Try local path inside jobs_default_dir
        local_path = os.path.join(jobs_default_dir, path)
        if os.path.exists(local_path):
            return local_path
        print(f"Error: Job description file '{path}' not found.")
        sys.exit(1)

    # Execution
    if args.command == "list":
        if args.type in ["jobs", "all"]:
            print("\n📁 AVAILABLE JOBS:")
            if os.path.exists(jobs_default_dir):
                jobs = load_all_jobs_from_folder(jobs_default_dir)
                for f, j in jobs.items():
                    print(f"  • {f:<28} | {j.title:<25} ({j.department})")
            else:
                print("  No jobs directory found.")

        if args.type in ["resumes", "all"]:
            print("\n📄 AVAILABLE RESUMES:")
            if os.path.exists(resumes_default_dir):
                files = [f for f in os.listdir(resumes_default_dir) if f.endswith('.txt')]
                for f in files:
                    print(f"  • {f}")
            else:
                print("  No resumes directory found.")

        if args.type in ["outputs", "all"]:
            print("\n💾 SAVED REPORTS & OUTPUTS:")
            files_dict = list_output_files(outputs_default_dir)
            for ext, paths in files_dict.items():
                print(f"  • {ext.upper()} Files ({len(paths)}):")
                for p in paths[:10]: # show first 10
                    print(f"    - {os.path.basename(p)}")
                if len(paths) > 10:
                    print(f"    - ... and {len(paths) - 10} more")
        print()

    elif args.command == "match":
        resume_path = resolve_resume(args.resume)
        job_path = resolve_job(args.job)

        print(f"\n[SmartHire] Parsing candidate resume: {os.path.basename(resume_path)}")
        candidate = parse_resume_from_file(resume_path)

        print(f"[SmartHire] Loading job requirement: {os.path.basename(job_path)}")
        job = load_job_from_json(job_path)

        # Select strategy
        strategy = WeightedScoring() if args.strategy == "weighted" else BasicScoring()
        result = strategy.calculate(candidate, job)

        print("\n" + generate_quick_summary(result))
        print("\n" + generate_candidate_report(result))

        if args.export:
            exporter = ReportExporter(outputs_default_dir)
            paths = exporter.export_all_formats(result)
            print("\nReports successfully exported:")
            for fmt, path in paths.items():
                print(f"  • {fmt.upper()}: {os.path.abspath(path)}")

    elif args.command == "batch":
        job_path = resolve_job(args.job)
        resumes_dir = args.resumes_dir
        if resumes_dir == "hiring_assistant/data/resumes" and not os.path.exists(resumes_dir):
            resumes_dir = resumes_default_dir

        print(f"\n[SmartHire] Loading job description: {os.path.basename(job_path)}")
        job = load_job_from_json(job_path)

        print(f"[SmartHire] Scanning resumes in directory: {resumes_dir}")
        resumes_dict = load_all_resumes_from_folder(resumes_dir)
        if not resumes_dict:
            print("No resumes found to evaluate.")
            sys.exit(0)

        candidates = []
        for filename, text in resumes_dict.items():
            try:
                c = parse_resume_from_file(os.path.join(resumes_dir, filename))
                candidates.append(c)
            except Exception as e:
                print(f"  ✗ Failed to parse {filename}: {e}")

        print(f"\n[SmartHire] Evaluating {len(candidates)} candidates against '{job.title}'...")
        results = rank_candidates(candidates, job, WeightedScoring(), top_n=args.top)

        print("\n" + generate_comparison_report(results, job))

        if args.export:
            exporter = ReportExporter(outputs_default_dir)
            paths = exporter.export_batch(results, job)
            print("\nBatch reports successfully exported:")
            for key, path in paths.items():
                print(f"  • {key.replace('_', ' ').upper()}: {os.path.abspath(path)}")

    elif args.command == "abtest":
        resume_path = resolve_resume(args.resume)
        job_path = resolve_job(args.job)

        candidate = parse_resume_from_file(resume_path)
        job = load_job_from_json(job_path)

        print(f"\nRunning Algorithm A/B testing on {candidate.name}...")
        runner = ABTestRunner()
        comparison = runner.compare(candidate, job)
        print("\n" + comparison['summary'])

        # Display brief notes on strategies
        print("Scoring Strategy Parameters:")
        for res in comparison['results']:
            print(f"\n--- {res.algorithm_used} Breakdown ---")
            print(f"  Skill Match score     : {res.skill_score:.1f} pts")
            print(f"  Experience Fit score  : {res.experience_score:.1f} pts")
            print(f"  Education Match score : {res.education_score:.1f} pts")
            print(f"  Bonus score           : {res.candidate.score_breakdown.get('bonus_score', 0):.1f} pts")
            print(f"  Total score           : {res.total_score:.1f}/100")
        print()

if __name__ == "__main__":
    run_cli()
