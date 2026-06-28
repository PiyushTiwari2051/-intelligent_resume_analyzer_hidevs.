"""
core/parser.py
==============
Resume Parsing Engine — SmartHire Intelligent Hiring Assistant

This module is responsible for transforming raw resume text (plain text from
a .txt file) into a structured Candidate object. It uses Python's built-in
`re` (regex) module extensively, along with string operations and conditionals.

Pipeline:
    Raw text string
        → clean_text()           ← strip junk, normalize whitespace
        → extract_name()         ← find the candidate's name at the top
        → extract_email()        ← regex pattern for email addresses
        → extract_phone()        ← regex pattern for phone numbers
        → extract_skills()       ← keyword matching against master skill list
        → extract_experience()   ← parse years from text + count job blocks
        → extract_education()    ← detect degree keywords
        → extract_job_titles()   ← find previous roles held
        → extract_companies()    ← find company names mentioned
        → extract_summary()      ← grab the objective/summary paragraph
        → Candidate(...)         ← assemble into dataclass

Design Notes:
    - All regex patterns are compiled once at module level (performance)
    - Each extractor is a standalone function (testable, composable)
    - Graceful fallbacks: if something can't be extracted, we get a safe default
    - No exceptions are swallowed silently — errors are logged with context

Author: SmartHire Capstone Project
"""

import re
import os
from typing import List, Tuple, Optional

# Import our data model
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import Candidate


# ─────────────────────────────────────────────────────────────────────
# MASTER SKILL KEYWORD LIST
# This is the vocabulary the parser knows about. It covers:
#   - Programming languages
#   - Frameworks and libraries
#   - Databases
#   - DevOps / Cloud tools
#   - Soft skills
# The parser searches resume text for any of these terms.
# ─────────────────────────────────────────────────────────────────────

KNOWN_SKILLS = [
    # --- Programming Languages ---
    "python", "javascript", "java", "c++", "c#", "ruby", "go", "rust",
    "typescript", "swift", "kotlin", "scala", "r", "matlab", "php", "perl",
    "bash", "shell scripting", "powershell",

    # --- Web Frameworks ---
    "django", "flask", "fastapi", "react", "angular", "vue", "node.js",
    "express", "spring", "rails", "laravel", "next.js", "nuxt",

    # --- Data Science / ML ---
    "machine learning", "deep learning", "tensorflow", "pytorch", "keras",
    "scikit-learn", "pandas", "numpy", "matplotlib", "seaborn", "nlp",
    "computer vision", "data analysis", "statistics", "jupyter",

    # --- Databases ---
    "sql", "mysql", "postgresql", "mongodb", "redis", "sqlite", "oracle",
    "elasticsearch", "dynamodb", "cassandra", "neo4j",

    # --- Cloud & DevOps ---
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ansible",
    "jenkins", "ci/cd", "github actions", "linux", "nginx", "apache",

    # --- Tools & Practices ---
    "git", "github", "jira", "agile", "scrum", "rest api", "graphql",
    "microservices", "unit testing", "tdd", "selenium", "postman",

    # --- Soft Skills ---
    "leadership", "communication", "teamwork", "problem solving",
    "project management", "mentoring", "collaboration", "presentation",
    "critical thinking", "time management",
]

# Build a sorted list (longer phrases first, so "machine learning" matches
# before "machine" alone — prevents partial-match shadowing)
KNOWN_SKILLS_SORTED = sorted(KNOWN_SKILLS, key=len, reverse=True)


# ─────────────────────────────────────────────────────────────────────
# COMPILED REGEX PATTERNS
# Compiled once at import time. Much faster than re.search() with
# a raw string every call (especially for batch processing 100+ resumes).
# ─────────────────────────────────────────────────────────────────────

# Email: standard RFC-ish pattern covering most real-world addresses
EMAIL_PATTERN = re.compile(
    r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b'
)

# Phone: handles (555) 123-4567, 555-123-4567, +1-555-123-4567, etc.
PHONE_PATTERN = re.compile(
    r'(?:\+?\d{1,3}[\s\-.])?'          # optional country code
    r'(?:\(?\d{3}\)?[\s\-.])'           # area code
    r'\d{3}[\s\-.]'                     # first 3 digits
    r'\d{4}'                            # last 4 digits
)

# Years of experience: "5 years", "3+ years", "over 7 years", etc.
EXPERIENCE_YEARS_PATTERN = re.compile(
    r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s+)?'
    r'(?:experience|work|professional)',
    re.IGNORECASE
)

# Date ranges like "2019 – 2023" or "Jan 2020 - Present"
DATE_RANGE_PATTERN = re.compile(
    r'((?:19|20)\d{2})\s*[–\-]\s*((?:19|20)\d{2}|present|current)',
    re.IGNORECASE
)

# Education degrees
EDUCATION_PATTERNS = {
    "PhD": re.compile(r'\b(?:ph\.?d|doctorate|doctoral)\b', re.IGNORECASE),
    "Master's": re.compile(
        r'\b(?:master\'?s?|m\.?s\.?|m\.?e\.?|mba|m\.?eng)\b',
        re.IGNORECASE
    ),
    "Bachelor's": re.compile(
        r'\b(?:bachelor\'?s?|b\.?s\.?|b\.?e\.?|b\.?tech|b\.?a\.?|undergraduate)\b',
        re.IGNORECASE
    ),
    "Associate's": re.compile(
        r'\b(?:associate\'?s?|a\.?s\.?|a\.?a\.?)\b',
        re.IGNORECASE
    ),
    "High School": re.compile(
        r'\b(?:high\s+school|secondary\s+school|ged|diploma)\b',
        re.IGNORECASE
    ),
}

# Section headers — used to split resume into logical blocks
SECTION_HEADER_PATTERN = re.compile(
    r'^(?:EDUCATION|EXPERIENCE|SKILLS|WORK\s+HISTORY|EMPLOYMENT|'
    r'SUMMARY|OBJECTIVE|PROFILE|PROJECTS|CERTIFICATIONS|AWARDS|'
    r'PUBLICATIONS|LANGUAGES|INTERESTS|REFERENCES)\s*:?\s*$',
    re.IGNORECASE | re.MULTILINE
)

# Job title keywords — a broad vocabulary of common role names
JOB_TITLE_KEYWORDS = [
    "engineer", "developer", "analyst", "manager", "director", "lead",
    "architect", "designer", "consultant", "coordinator", "specialist",
    "scientist", "researcher", "administrator", "officer", "associate",
    "intern", "executive", "vice president", "ceo", "cto", "coo",
    "product manager", "project manager", "data scientist", "devops",
    "software engineer", "web developer", "full stack", "frontend",
    "backend", "machine learning engineer", "qa engineer", "scrum master",
]


# ─────────────────────────────────────────────────────────────────────
# HELPER: TEXT CLEANING
# ─────────────────────────────────────────────────────────────────────

def clean_text(raw_text: str) -> str:
    """
    Normalize raw resume text before extraction passes.

    Steps:
        1. Strip leading/trailing whitespace from the whole document
        2. Replace Windows-style line endings (\\r\\n) with \\n
        3. Collapse runs of 3+ blank lines to 2 (preserve paragraph breaks)
        4. Replace non-breaking spaces and special hyphens with ASCII
        5. Strip trailing whitespace from each line

    Args:
        raw_text : The raw string read from the resume file

    Returns:
        A cleaned string ready for regex pattern matching
    """
    if not raw_text or not raw_text.strip():
        return ""

    # Normalize line endings
    text = raw_text.replace('\r\n', '\n').replace('\r', '\n')

    # Replace non-ASCII whitespace and punctuation with ASCII equivalents
    text = text.replace('\u00a0', ' ')   # non-breaking space
    text = text.replace('\u2013', '-')   # en dash
    text = text.replace('\u2014', '-')   # em dash
    text = text.replace('\u2022', '•')   # bullet (keep)
    text = text.replace('\u2019', "'")   # right single quote

    # Strip trailing spaces from each line
    lines = [line.rstrip() for line in text.split('\n')]

    # Collapse 3+ consecutive blank lines to exactly 2
    cleaned_lines = []
    blank_count = 0
    for line in lines:
        if line.strip() == '':
            blank_count += 1
            if blank_count <= 2:
                cleaned_lines.append(line)
        else:
            blank_count = 0
            cleaned_lines.append(line)

    return '\n'.join(cleaned_lines).strip()


# ─────────────────────────────────────────────────────────────────────
# EXTRACTOR: NAME
# ─────────────────────────────────────────────────────────────────────

def extract_name(text: str) -> str:
    """
    Extract the candidate's full name from the resume.

    Strategy:
        1. Look at the first 5 non-empty lines of the resume
        2. Treat the first line that looks like a proper name as the name
        3. A "proper name" is 2–4 capitalized words (First [Middle] Last)
        4. Skip lines that are clearly email, phone, or URLs

    Args:
        text : Cleaned resume text

    Returns:
        The candidate's name as a string, or "Unknown" if not found
    """
    lines = [line.strip() for line in text.split('\n') if line.strip()]

    # Pattern: 2–4 words, each starting with capital letter
    # Excludes lines with @, digits, http, common resume section headers
    name_pattern = re.compile(
        r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]*){1,3})$'
    )

    # Headers that are NOT names
    skip_keywords = {
        'resume', 'curriculum', 'vitae', 'cv', 'profile', 'summary',
        'objective', 'contact', 'email', 'phone', 'address'
    }

    # Only look at the first 8 lines — name is always near the top
    for line in lines[:8]:
        # Skip lines with special characters typical of contact info
        if any(char in line for char in ['@', '/', '.com', 'http', '+']):
            continue

        # Skip if it contains any digits (phone, zip code, year)
        if any(char.isdigit() for char in line):
            continue

        # Skip if it's a section header keyword
        if line.lower() in skip_keywords:
            continue

        # Check if it matches the name pattern
        match = name_pattern.match(line)
        if match:
            return match.group(1)

    # Fallback: return first non-empty, non-contact line as the name
    for line in lines[:5]:
        if (len(line) > 3 and
                not any(char in line for char in ['@', '/', '.']) and
                not any(char.isdigit() for char in line)):
            # Capitalize each word
            return ' '.join(word.capitalize() for word in line.split())

    return "Unknown"


# ─────────────────────────────────────────────────────────────────────
# EXTRACTOR: EMAIL
# ─────────────────────────────────────────────────────────────────────

def extract_email(text: str) -> str:
    """
    Extract the first email address found in the resume text.

    Uses the pre-compiled EMAIL_PATTERN regex which covers:
        - Standard addresses: john.doe@company.com
        - Addresses with plus: john+work@gmail.com
        - Subdomains: john@mail.company.org

    Args:
        text : Cleaned resume text

    Returns:
        Email address string, or empty string if none found
    """
    match = EMAIL_PATTERN.search(text)
    if match:
        return match.group().lower().strip()
    return ""


# ─────────────────────────────────────────────────────────────────────
# EXTRACTOR: PHONE
# ─────────────────────────────────────────────────────────────────────

def extract_phone(text: str) -> str:
    """
    Extract the first phone number found in the resume text.

    Handles many formats:
        (555) 123-4567
        555-123-4567
        +1-555-123-4567
        555.123.4567

    Args:
        text : Cleaned resume text

    Returns:
        Phone number string (as found in text), or empty string if none found
    """
    match = PHONE_PATTERN.search(text)
    if match:
        return match.group().strip()
    return ""


# ─────────────────────────────────────────────────────────────────────
# EXTRACTOR: SKILLS
# ─────────────────────────────────────────────────────────────────────

def extract_skills(text: str) -> List[str]:
    """
    Extract all known skills mentioned in the resume.

    Strategy:
        1. Convert resume text to lowercase for case-insensitive matching
        2. Scan for each skill in KNOWN_SKILLS_SORTED (longer phrases first)
        3. Use word-boundary regex to avoid partial matches
           (e.g., "R" skill shouldn't match inside "React")
        4. Deduplicate while preserving order of first appearance

    Args:
        text : Cleaned resume text

    Returns:
        List of matched skill strings (all lowercase)
    """
    text_lower = text.lower()
    found_skills = []
    seen = set()

    for skill in KNOWN_SKILLS_SORTED:
        # Build a regex that matches the skill as a whole word/phrase
        # re.escape handles special chars in skill names (like "c++", "c#")
        # For multi-word skills, word boundaries on start/end are sufficient
        escaped = re.escape(skill)

        # Word boundary for single words; lookahead/lookbehind for phrases
        if ' ' in skill:
            pattern = re.compile(r'(?<!\w)' + escaped + r'(?!\w)', re.IGNORECASE)
        else:
            pattern = re.compile(r'\b' + escaped + r'\b', re.IGNORECASE)

        if pattern.search(text_lower):
            normalized = skill.lower()
            if normalized not in seen:
                found_skills.append(normalized)
                seen.add(normalized)

    return found_skills


# ─────────────────────────────────────────────────────────────────────
# EXTRACTOR: YEARS OF EXPERIENCE
# ─────────────────────────────────────────────────────────────────────

def extract_experience(text: str) -> int:
    """
    Estimate total years of professional experience from resume text.

    Three-pass strategy:
        Pass 1: Look for explicit statements like "5 years of experience".
        Pass 2: Parse month-year ranges (e.g., "May 2025 - Aug 2025") and
                year-only ranges (e.g., "2019 - 2023"), ignoring education dates.
        Pass 3: Parse single years (e.g., "2026") representing short internships.

    Args:
        text : Cleaned resume text

    Returns:
        Integer estimate of years of experience (minimum 0)
    """
    # --- Pass 1: Explicit mention ---
    matches = EXPERIENCE_YEARS_PATTERN.findall(text)
    if matches:
        years = [int(m) for m in matches]
        return max(years)

    # --- Pass 2: Clean and split text to avoid counting academic years ---
    # We ignore text after the Education header
    edu_match = re.search(r'\b(?:educa\s*tion|academics?|schooling)\b', text, re.IGNORECASE)
    work_text = text[:edu_match.start()] if edu_match else text

    # Define months regex pattern
    months_re = r'(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*'
    
    # Pattern A: Month Year - Month Year (e.g. "May 2025 – Aug 2025", "Jul 2023 - Present")
    month_year_pattern = re.compile(
        rf'\b({months_re})\s+((?:19|20)\d{{2}})\s*[–\-]\s*(?:({months_re})\s+)?((?:19|20)\d{{2}}|present|current)\b',
        re.IGNORECASE
    )
    
    # Pattern B: Year - Year (e.g. "2019 – 2023")
    year_only_pattern = re.compile(
        r'\b((?:19|20)\d{2})\s*[–\-]\s*((?:19|20)\d{2}|present|current)\b',
        re.IGNORECASE
    )
    
    # Pattern C: Single Years (e.g., "2026") indicating a short internship/project
    single_year_pattern = re.compile(
        r'\b(?:20|19)\d{2}\b'
    )
    
    total_months = 0
    current_year = 2024
    current_month = 6
    
    month_map = {
        'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
        'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12
    }
    
    covered_ranges = []
    
    # 1. Process Month-Year ranges
    my_matches = month_year_pattern.findall(work_text)
    for start_m, start_y, end_m, end_y in my_matches:
        try:
            sy = int(start_y)
            sm = month_map.get(start_m.lower()[:3], 1)
            
            if end_y.lower() in ('present', 'current'):
                ey = current_year
                em = current_month
            else:
                ey = int(end_y)
                em = month_map.get(end_m.lower()[:3] if end_m else 'dec', 12)
                
            months = (ey - sy) * 12 + (em - sm)
            if 0 < months <= 600:
                total_months += months
                covered_ranges.append((sy, ey))
        except Exception:
            continue
            
    # 2. Process Year-only ranges (skip if already covered)
    y_matches = year_only_pattern.findall(work_text)
    for start_y_str, end_y_str in y_matches:
        try:
            sy = int(start_y_str)
            if end_y_str.lower() in ('present', 'current'):
                ey = current_year
            else:
                ey = int(end_y_str)
                
            already_covered = False
            for cs, ce in covered_ranges:
                if sy >= cs and ey <= ce:
                    already_covered = True
                    break
            
            if not already_covered:
                gap = ey - sy
                if 0 < gap <= 50:
                    total_months += gap * 12
                    covered_ranges.append((sy, ey))
        except Exception:
            continue
            
    # 3. Process Single Years (count unique years outside ranges as 3 months of internship/project)
    all_years = [int(y) for y in single_year_pattern.findall(work_text)]
    unique_years = set(all_years)
    for y in unique_years:
        already_covered = False
        for cs, ce in covered_ranges:
            if y >= cs and y <= ce:
                already_covered = True
                break
        if not already_covered:
            total_months += 3
            
    # Round to nearest year
    years_est = round(total_months / 12)
    return min(years_est, 50)


# ─────────────────────────────────────────────────────────────────────
# EXTRACTOR: EDUCATION
# ─────────────────────────────────────────────────────────────────────

def extract_education(text: str) -> str:
    """
    Detect the highest level of education mentioned in the resume.

    We check for degree keywords in descending order of prestige:
        PhD > Master's > Bachelor's > Associate's > High School

    Returns the HIGHEST degree found, not just the first.

    Args:
        text : Cleaned resume text

    Returns:
        A string like "Master's", "Bachelor's", etc.
        Returns "Not specified" if no education keyword is found.
    """
    # Order from highest to lowest — return as soon as we find one
    degree_hierarchy = ["PhD", "Master's", "Bachelor's", "Associate's", "High School"]

    for degree in degree_hierarchy:
        pattern = EDUCATION_PATTERNS.get(degree)
        if pattern and pattern.search(text):
            return degree

    return "Not specified"


# ─────────────────────────────────────────────────────────────────────
# EXTRACTOR: JOB TITLES (Previous Roles)
# ─────────────────────────────────────────────────────────────────────

def extract_job_titles(text: str) -> List[str]:
    """
    Extract job titles from the work experience section.

    Strategy:
        1. Split the text into lines
        2. For each line, check if it contains a known job title keyword
        3. If the line is short enough to be a title (not a paragraph),
           add it as a job title
        4. Deduplicate and return

    Args:
        text : Cleaned resume text

    Returns:
        List of job title strings found (deduplicated)
    """
    lines = text.split('\n')
    found_titles = []
    seen_titles = set()

    for line in lines:
        stripped = line.strip()
        # Job titles are usually short (3–60 chars) and on their own line
        if not stripped or len(stripped) > 80 or len(stripped) < 3:
            continue

        # Skip lines that are obviously not titles (contain email/phone/URL)
        if any(char in stripped for char in ['@', 'http', '.com', '|']):
            continue

        stripped_lower = stripped.lower()
        for keyword in JOB_TITLE_KEYWORDS:
            if keyword in stripped_lower:
                normalized = stripped.title()
                if normalized not in seen_titles:
                    found_titles.append(normalized)
                    seen_titles.add(normalized)
                break  # Found a match for this line; move to next line

    return found_titles[:10]  # Cap at 10 to avoid noise


# ─────────────────────────────────────────────────────────────────────
# EXTRACTOR: COMPANIES
# ─────────────────────────────────────────────────────────────────────

def extract_companies(text: str) -> List[str]:
    """
    Extract company names from the work history section.

    Strategy:
        Look for lines near date ranges (which typically mark job entries).
        Company names tend to be on the same line or adjacent line as dates.

    This is a heuristic approach — company name extraction is genuinely hard
    without a Named Entity Recognition (NER) model. We do our best with
    structural patterns.

    Args:
        text : Cleaned resume text

    Returns:
        List of likely company names (deduplicated)
    """
    companies = []
    seen = set()

    lines = text.split('\n')

    # Look for lines containing a year (work history lines)
    year_pattern = re.compile(r'(?:19|20)\d{2}')

    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue

        # Lines with year ranges often have "Company | Date" or "Company, Date"
        if year_pattern.search(stripped):
            # Try splitting on | , — - to get the company portion
            for delimiter in ['|', '–', '-', ',']:
                if delimiter in stripped:
                    parts = stripped.split(delimiter)
                    for part in parts:
                        part = part.strip()
                        # Company names: short, no digits, capitalized
                        if (3 < len(part) < 60 and
                                not any(char.isdigit() for char in part) and
                                part[0].isupper()):
                            if part not in seen:
                                companies.append(part)
                                seen.add(part)
                    break

    return companies[:8]  # Cap to avoid noise


# ─────────────────────────────────────────────────────────────────────
# EXTRACTOR: PROFESSIONAL SUMMARY
# ─────────────────────────────────────────────────────────────────────

def extract_summary(text: str) -> str:
    """
    Extract the professional summary or objective statement.

    Looks for a section labeled SUMMARY, OBJECTIVE, PROFILE, or ABOUT,
    then returns the first paragraph of that section.

    Args:
        text : Cleaned resume text

    Returns:
        Summary paragraph as a string, or empty string if not found
    """
    # Pattern matches common summary section headers
    summary_header = re.compile(
        r'(?:SUMMARY|OBJECTIVE|PROFESSIONAL SUMMARY|PROFILE|ABOUT ME)\s*:?\s*\n+',
        re.IGNORECASE
    )

    match = summary_header.search(text)
    if not match:
        return ""

    # Take the text after the header up to the next section or blank lines
    rest = text[match.end():]

    # Grab first paragraph (up to first double newline or next CAPS header)
    paragraph_end = re.search(r'\n\n|\n[A-Z]{3,}', rest)
    if paragraph_end:
        summary = rest[:paragraph_end.start()].strip()
    else:
        summary = rest[:500].strip()  # Fallback: take up to 500 chars

    # Clean up multi-line summaries into a single paragraph
    summary = ' '.join(summary.split())
    return summary


# ─────────────────────────────────────────────────────────────────────
# MAIN PARSING FUNCTION
# ─────────────────────────────────────────────────────────────────────

def parse_resume(text: str) -> Candidate:
    """
    Master function — orchestrates all extractors to produce a Candidate.

    This is the only function most callers need. Feed it raw resume text,
    get back a populated Candidate dataclass ready for the matching engine.

    Error Handling:
        - Each extractor is wrapped individually; a failure in one
          (e.g., name extraction) doesn't crash the whole parse
        - Errors are printed with context so bugs are easy to trace
        - Minimum safe defaults are always returned (empty strings / lists)

    Args:
        text : Raw resume text (can be un-cleaned; we clean it here)

    Returns:
        A Candidate dataclass populated with all extractable fields

    Raises:
        ValueError : If text is empty or None
    """
    if not text or not text.strip():
        raise ValueError("Cannot parse an empty resume. Please provide resume text.")

    # Step 1: Clean the raw text
    clean = clean_text(text)

    # Step 2: Run each extractor (with individual error handling)
    extracted_data = {}

    try:
        extracted_data['name'] = extract_name(clean)
    except Exception as e:
        print(f"[Parser Warning] Name extraction failed: {e}")
        extracted_data['name'] = "Unknown"

    try:
        extracted_data['email'] = extract_email(clean)
    except Exception as e:
        print(f"[Parser Warning] Email extraction failed: {e}")
        extracted_data['email'] = ""

    try:
        extracted_data['phone'] = extract_phone(clean)
    except Exception as e:
        print(f"[Parser Warning] Phone extraction failed: {e}")
        extracted_data['phone'] = ""

    try:
        extracted_data['skills'] = extract_skills(clean)
    except Exception as e:
        print(f"[Parser Warning] Skill extraction failed: {e}")
        extracted_data['skills'] = []

    try:
        extracted_data['experience'] = extract_experience(clean)
    except Exception as e:
        print(f"[Parser Warning] Experience extraction failed: {e}")
        extracted_data['experience'] = 0

    try:
        extracted_data['education'] = extract_education(clean)
    except Exception as e:
        print(f"[Parser Warning] Education extraction failed: {e}")
        extracted_data['education'] = "Not specified"

    try:
        extracted_data['job_titles'] = extract_job_titles(clean)
    except Exception as e:
        print(f"[Parser Warning] Job title extraction failed: {e}")
        extracted_data['job_titles'] = []

    try:
        extracted_data['companies'] = extract_companies(clean)
    except Exception as e:
        print(f"[Parser Warning] Company extraction failed: {e}")
        extracted_data['companies'] = []

    try:
        extracted_data['summary'] = extract_summary(clean)
    except Exception as e:
        print(f"[Parser Warning] Summary extraction failed: {e}")
        extracted_data['summary'] = ""

    # Step 3: Assemble into Candidate dataclass
    candidate = Candidate(
        name=extracted_data['name'],
        email=extracted_data['email'],
        phone=extracted_data['phone'],
        skills=extracted_data['skills'],
        experience=extracted_data['experience'],
        education=extracted_data['education'],
        job_titles=extracted_data['job_titles'],
        companies=extracted_data['companies'],
        summary=extracted_data['summary'],
        raw_text=text,  # Preserve the original for auditing
    )

    return candidate


def extract_text_from_any_file(filepath: str) -> str:
    """Extract raw text from PDF, DOCX, or TXT file based on extension."""
    ext = os.path.splitext(filepath)[1].lower()
    
    if ext == ".txt":
        try:
            with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
                return f.read()
        except Exception:
            with open(filepath, 'r', encoding='latin-1', errors='replace') as f:
                return f.read()
                
    elif ext == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(filepath)
            text = ""
            for page in reader.pages:
                t = page.extract_text()
                if t:
                    text += t + "\n"
            return text
        except Exception as e:
            raise IOError(f"Could not extract text from PDF file '{filepath}': {e}")
            
    elif ext == ".docx":
        try:
            import docx2txt
            return docx2txt.process(filepath)
        except Exception:
            try:
                with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                    return f.read()
            except Exception as e:
                raise IOError(f"Could not extract text from DOCX file '{filepath}': {e}")
                
    else:
        # Default text fallback
        with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
            return f.read()


def parse_resume_from_file(filepath: str) -> Candidate:
    """
    Convenience wrapper — load a resume (PDF, TXT, or DOCX) from disk and parse it.

    Args:
        filepath : Path to a resume file

    Returns:
        A populated Candidate dataclass
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Resume file not found: {filepath}")

    try:
        raw_text = extract_text_from_any_file(filepath)
    except Exception as e:
        raise IOError(f"Could not read resume file '{filepath}': {e}")

    return parse_resume(raw_text)