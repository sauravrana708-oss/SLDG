"""Persistent storage and small, testable helpers for the SLDG app."""

import hashlib
import hmac
import io
import re
import sqlite3
from pathlib import Path


PASSWORD_ITERATIONS = 180_000
RESUME_STOP_WORDS = {
    "and", "the", "for", "with", "you", "your", "are", "our", "this",
    "that", "from", "will", "have", "has", "who", "what", "all", "job",
    "role", "work", "years", "year", "ability", "skills", "experience",
    "required", "preferred", "about", "their", "they", "them", "into",
}


def create_connection(database_path):
    """Open the existing local database and apply additive schema upgrades."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path), check_same_thread=False, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute(
        """CREATE TABLE IF NOT EXISTS users(
            email TEXT PRIMARY KEY,
            name TEXT,
            password TEXT,
            salt TEXT,
            stage TEXT,
            city TEXT,
            budget INTEGER,
            interests TEXT,
            goal TEXT,
            created TEXT
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS progress(
            email TEXT,
            item TEXT,
            done INTEGER DEFAULT 0,
            PRIMARY KEY(email,item)
        )"""
    )
    user_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(users)")
    }
    if "language" not in user_columns:
        connection.execute(
            "ALTER TABLE users ADD COLUMN language TEXT NOT NULL DEFAULT 'English'"
        )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS assessments(
            email TEXT PRIMARY KEY,
            scores TEXT NOT NULL,
            answers TEXT NOT NULL,
            created TEXT NOT NULL
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS weekly_goals(
            email TEXT NOT NULL,
            week_start TEXT NOT NULL,
            target TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(email, week_start)
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS applications(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            status TEXT NOT NULL,
            applied_on TEXT,
            link TEXT,
            notes TEXT
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS mock_practice(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            created TEXT NOT NULL
        )"""
    )
    connection.commit()
    return connection


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"),
        PASSWORD_ITERATIONS,
    ).hex()


def verify_password(password, salt, expected_hash):
    return hmac.compare_digest(hash_password(password, salt), expected_hash)


def score_assessment(answers, questions):
    """Return normalized answer-alignment scores and the selected evidence."""
    appearances = {}
    selected = {}
    for question, answer in zip(questions, answers):
        for field_id, _label in question["choices"]:
            appearances[field_id] = appearances.get(field_id, 0) + 1
        if answer not in {field_id for field_id, _label in question["choices"]}:
            continue
        selected[answer] = selected.get(answer, 0) + 1

    return {
        field_id: round(selected.get(field_id, 0) / total * 100)
        for field_id, total in appearances.items()
    }, selected


def extract_resume(filename, raw):
    """Extract selectable text from supported resume formats."""
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(raw))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if suffix == ".docx":
        from docx import Document

        document = Document(io.BytesIO(raw))
        paragraphs = [paragraph.text for paragraph in document.paragraphs]
        table_rows = [
            " | ".join(cell.text for cell in row.cells)
            for table in document.tables
            for row in table.rows
        ]
        return "\n".join(paragraphs + table_rows)
    if suffix == ".txt":
        return raw.decode("utf-8-sig", errors="replace")
    raise ValueError("Unsupported resume format.")


def analyze_resume(text, job_description=""):
    """Return transparent structure and keyword feedback, not an ATS verdict."""
    lower_text = text.lower()
    sections = {
        "Contact details": bool(
            re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
            or re.search(r"(?:\+?\d[\d\s().-]{7,}\d)", text)
        ),
        "Summary / objective": any(
            phrase in lower_text for phrase in ("summary", "objective", "profile")
        ),
        "Education": "education" in lower_text,
        "Experience / internship": any(
            phrase in lower_text
            for phrase in ("experience", "internship", "employment")
        ),
        "Skills": "skills" in lower_text,
        "Projects": "projects" in lower_text,
        "Certifications": any(
            phrase in lower_text for phrase in ("certification", "certificates")
        ),
    }
    token_pattern = r"[a-zA-Z][a-zA-Z0-9+#.-]{1,}"
    resume_words = set(re.findall(token_pattern, lower_text))
    job_terms = {
        word
        for word in re.findall(token_pattern, job_description.lower())
        if word not in RESUME_STOP_WORDS
    }
    matched_terms = sorted(job_terms & resume_words)
    missing_terms = sorted(job_terms - resume_words)
    section_ratio = sum(sections.values()) / len(sections)
    keyword_ratio = len(matched_terms) / len(job_terms) if job_terms else None
    score = round(
        (section_ratio * 60)
        + ((keyword_ratio or 0) * 40 if keyword_ratio is not None else 0)
    )

    word_count = len(text.split())
    suggestions = []
    for section, present in sections.items():
        if not present:
            suggestions.append(f"Add a clear {section.lower()} section if relevant.")
    if job_terms and missing_terms:
        suggestions.append(
            "Review missing job-description terms and add only those that truthfully match your experience."
        )
    if word_count < 120:
        suggestions.append("Add relevant projects, responsibilities or outcomes; the extracted text is very short.")
    elif word_count > 1000:
        suggestions.append("Consider shortening the resume and prioritising the most relevant evidence.")
    if not suggestions:
        suggestions.append("Tailor project and experience bullets to the target role and use measurable outcomes.")
    return {
        "sections": sections,
        "matched_terms": matched_terms,
        "missing_terms": missing_terms,
        "score": score,
        "word_count": word_count,
        "keyword_ratio": keyword_ratio,
        "suggestions": suggestions,
    }
