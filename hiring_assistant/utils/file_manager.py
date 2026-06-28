"""
utils/file_manager.py
=====================
File I/O Utilities — SmartHire Intelligent Hiring Assistant

Handles all reading and writing operations in the system:
    - Loading resume .txt files from disk
    - Loading job descriptions from .json files
    - Saving MatchResults as JSON
    - Saving reports as .txt files
    - Batch loading (process a whole folder of resumes)
    - Creating output directories as needed

All file operations include:
    - Try/except error handling with informative messages
    - UTF-8 encoding with error replacement (graceful handling of odd characters)
    - Path existence checks before reading
    - Auto-creation of output directories

Author: SmartHire Capstone Project
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Optional, Any

import sys
# Reconfigure stdout/stderr to use UTF-8 to prevent encoding crashes on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
if hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import JobRequirement, MatchResult, Candidate


# ─────────────────────────────────────────────────────────────────────
# DIRECTORY MANAGEMENT
# ─────────────────────────────────────────────────────────────────────

def ensure_directory(path: str) -> None:
    """
    Create a directory (and all parent directories) if it doesn't exist.

    Args:
        path : Directory path to ensure exists

    Raises:
        OSError : If directory cannot be created (permissions, etc.)
    """
    try:
        os.makedirs(path, exist_ok=True)
    except OSError as e:
        raise OSError(f"Cannot create directory '{path}': {e}")


# ─────────────────────────────────────────────────────────────────────
# RESUME LOADING
# ─────────────────────────────────────────────────────────────────────

def load_resume_text(filepath: str) -> str:
    """
    Load raw resume text from a .txt file.

    Args:
        filepath : Path to the resume .txt file

    Returns:
        Raw text content of the resume

    Raises:
        FileNotFoundError : If the file doesn't exist
        IOError           : If the file can't be read
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(
            f"Resume file not found: '{filepath}'\n"
            f"Check that the file exists and the path is correct."
        )

    if not filepath.endswith('.txt'):
        print(f"[Warning] Expected a .txt file, got: {filepath}")

    try:
        with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
    except IOError as e:
        raise IOError(f"Could not read '{filepath}': {e}")

    if not content.strip():
        raise ValueError(f"Resume file is empty: '{filepath}'")

    return content


def load_all_resumes_from_folder(folder_path: str) -> Dict[str, str]:
    """
    Load all .txt resume files from a directory.

    Args:
        folder_path : Path to folder containing resume .txt files

    Returns:
        Dict mapping filename → raw text content
        e.g., {"john_doe.txt": "John Doe\njohn@email.com\n..."}

    Raises:
        FileNotFoundError : If the folder doesn't exist
    """
    if not os.path.exists(folder_path):
        raise FileNotFoundError(f"Resume folder not found: '{folder_path}'")

    if not os.path.isdir(folder_path):
        raise NotADirectoryError(f"'{folder_path}' is not a directory")

    resumes = {}
    txt_files = [f for f in os.listdir(folder_path) if f.endswith('.txt')]

    if not txt_files:
        print(f"[Warning] No .txt files found in '{folder_path}'")
        return resumes

    for filename in txt_files:
        filepath = os.path.join(folder_path, filename)
        try:
            resumes[filename] = load_resume_text(filepath)
            print(f"  ✓ Loaded: {filename}")
        except (IOError, ValueError) as e:
            print(f"  ✗ Skipped {filename}: {e}")

    print(f"\n[File Manager] Loaded {len(resumes)}/{len(txt_files)} resume(s) from '{folder_path}'")
    return resumes


# ─────────────────────────────────────────────────────────────────────
# JOB DESCRIPTION LOADING
# ─────────────────────────────────────────────────────────────────────

def load_job_from_json(filepath: str) -> JobRequirement:
    """
    Load a JobRequirement from a JSON file.

    JSON file structure must match JobRequirement.from_dict() expectations.

    Args:
        filepath : Path to the .json job description file

    Returns:
        A populated JobRequirement object

    Raises:
        FileNotFoundError  : If the file doesn't exist
        json.JSONDecodeError: If the file contains invalid JSON
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Job file not found: '{filepath}'")

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(
            f"Invalid JSON in '{filepath}': {e.msg}",
            e.doc, e.pos
        )
    except IOError as e:
        raise IOError(f"Could not read '{filepath}': {e}")

    try:
        job = JobRequirement.from_dict(data)
    except Exception as e:
        raise ValueError(f"Could not parse job from '{filepath}': {e}")

    return job


def load_all_jobs_from_folder(folder_path: str) -> Dict[str, JobRequirement]:
    """
    Load all .json job description files from a directory.

    Args:
        folder_path : Path to folder containing job .json files

    Returns:
        Dict mapping filename → JobRequirement object
    """
    if not os.path.exists(folder_path):
        raise FileNotFoundError(f"Jobs folder not found: '{folder_path}'")

    jobs = {}
    json_files = [f for f in os.listdir(folder_path) if f.endswith('.json')]

    for filename in json_files:
        filepath = os.path.join(folder_path, filename)
        try:
            jobs[filename] = load_job_from_json(filepath)
            print(f"  ✓ Loaded job: {filename}")
        except Exception as e:
            print(f"  ✗ Skipped {filename}: {e}")

    return jobs


# ─────────────────────────────────────────────────────────────────────
# SAVING RESULTS
# ─────────────────────────────────────────────────────────────────────

def save_match_result_json(
    result: MatchResult,
    output_dir: str = "data/outputs"
) -> str:
    """
    Save a single MatchResult to a JSON file.

    Filename is auto-generated as:
        {candidate_name}_{job_title}_{timestamp}.json

    Args:
        result     : The MatchResult to save
        output_dir : Directory to save into

    Returns:
        Full path to the saved file

    Raises:
        OSError  : If the directory can't be created or file can't be written
    """
    ensure_directory(output_dir)

    # Build safe filename (no spaces, no special chars)
    candidate_name = result.candidate.name.replace(' ', '_').lower()
    job_title = result.job.title.replace(' ', '_').lower()
    # Remove chars that are bad in filenames
    for char in ['/', '\\', ':', '*', '?', '"', '<', '>', '|']:
        candidate_name = candidate_name.replace(char, '')
        job_title = job_title.replace(char, '')

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{candidate_name}__{job_title}__{timestamp}.json"
    filepath = os.path.join(output_dir, filename)

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(result.to_dict(), f, indent=2, ensure_ascii=False)
    except IOError as e:
        raise IOError(f"Could not write result to '{filepath}': {e}")

    return filepath


def save_batch_results_json(
    results: List[MatchResult],
    job_title: str,
    output_dir: str = "data/outputs"
) -> str:
    """
    Save a list of MatchResults to a single batch JSON file.

    Args:
        results    : List of MatchResult objects (typically sorted by score)
        job_title  : Title of the job this batch was for (for filename)
        output_dir : Directory to save into

    Returns:
        Full path to the saved batch file
    """
    ensure_directory(output_dir)

    safe_job = job_title.replace(' ', '_').lower()
    for char in ['/', '\\', ':', '*', '?', '"', '<', '>', '|']:
        safe_job = safe_job.replace(char, '')

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"batch__{safe_job}__{timestamp}.json"
    filepath = os.path.join(output_dir, filename)

    batch_data = {
        "job_title": job_title,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_candidates": len(results),
        "results": [r.to_dict() for r in results],
    }

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(batch_data, f, indent=2, ensure_ascii=False)
    except IOError as e:
        raise IOError(f"Could not write batch results to '{filepath}': {e}")

    return filepath


def save_report_text(
    report_text: str,
    candidate_name: str,
    output_dir: str = "data/outputs"
) -> str:
    """
    Save a formatted text report to a .txt file.

    Args:
        report_text    : The formatted report string
        candidate_name : Used to build the filename
        output_dir     : Directory to save into

    Returns:
        Full path to the saved report file
    """
    ensure_directory(output_dir)

    safe_name = candidate_name.replace(' ', '_').lower()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"report__{safe_name}__{timestamp}.txt"
    filepath = os.path.join(output_dir, filename)

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report_text)
    except IOError as e:
        raise IOError(f"Could not write report to '{filepath}': {e}")

    return filepath


def save_html_report(
    html_content: str,
    filename_base: str,
    output_dir: str = "data/outputs"
) -> str:
    """
    Save an HTML report file.

    Args:
        html_content  : Full HTML string
        filename_base : Base for filename (no extension)
        output_dir    : Directory to save into

    Returns:
        Full path to the saved HTML file
    """
    ensure_directory(output_dir)

    safe_name = filename_base.replace(' ', '_').lower()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{safe_name}__{timestamp}.html"
    filepath = os.path.join(output_dir, filename)

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
    except IOError as e:
        raise IOError(f"Could not write HTML to '{filepath}': {e}")

    return filepath


# ─────────────────────────────────────────────────────────────────────
# LOADING SAVED RESULTS
# ─────────────────────────────────────────────────────────────────────

def load_result_from_json(filepath: str) -> dict:
    """
    Load a previously saved MatchResult JSON file back into a dict.

    Args:
        filepath : Path to the saved .json result file

    Returns:
        Dict with all match result data

    Raises:
        FileNotFoundError  : If file doesn't exist
        json.JSONDecodeError: If JSON is invalid
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Result file not found: '{filepath}'")

    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def list_output_files(output_dir: str = "data/outputs") -> Dict[str, List[str]]:
    """
    List all output files organized by type.

    Args:
        output_dir : Directory to scan

    Returns:
        Dict with keys 'json', 'txt', 'html' → list of file paths
    """
    if not os.path.exists(output_dir):
        return {"json": [], "txt": [], "html": []}

    all_files = os.listdir(output_dir)
    return {
        "json": [
            os.path.join(output_dir, f)
            for f in all_files if f.endswith('.json')
        ],
        "txt": [
            os.path.join(output_dir, f)
            for f in all_files if f.endswith('.txt')
        ],
        "html": [
            os.path.join(output_dir, f)
            for f in all_files if f.endswith('.html')
        ],
    }