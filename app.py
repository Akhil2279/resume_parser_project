# app.py (clean, minimal, bug-free)
import streamlit as st
import os
import json
import tempfile
import re
import pandas as pd

from parser import resume_parser
from extractors.main_extractor import get_cleaned_resume_text

st.set_page_config(layout="wide", page_title="Smart Resume Parser")
st.title("📄 Smart Resume Parser")
st.markdown("Upload resumes, define job requirements, and filter matching candidates.")

# ---------------- Session state ----------------
if 'parsed_resumes' not in st.session_state:
    st.session_state['parsed_resumes'] = []
if 'uploaded_file_names' not in st.session_state:
    st.session_state['uploaded_file_names'] = set()

# ---------------- Helpers ----------------
def _safe_get(d, *keys, default=""):
    """Return the first present key value from dict d, else default."""
    if not isinstance(d, dict):
        return default
    for k in keys:
        if k in d and d[k]:
            return d[k]
    return default

def _normalize_parsed(parsed: dict, file_name: str, raw_text: str, cleaned_text: str) -> dict:
    """
    Normalize parser output to canonical structure:
    - skills: list[str]
    - education: list[dict] with keys Degree, Institution, Year, text
    - experience: list[dict] with keys Title, Company, Dates, Description
    - total_experience_years: optional float (if parser provides)
    """
    # Skills
    skills = parsed.get('Skills') or parsed.get('skills') or []
    if isinstance(skills, str):
        skills = [s.strip() for s in skills.split(',') if s.strip()]

    # Education normalization
    raw_edu = parsed.get('Education') or parsed.get('education') or []
    norm_edu = []
    for e in raw_edu:
        if isinstance(e, dict):
            degree = _safe_get(e, 'Degree', 'degree', 'degree_name')
            institution = _safe_get(e, 'Institution', 'institution', 'school')
            year = _safe_get(e, 'Year', 'year')
            text = _safe_get(e, 'text', 'Text')
            # if all empty, stringify dict
            if not any([degree, institution, year, text]):
                text = json.dumps(e)
            norm_edu.append({
                'Degree': degree or '',
                'Institution': institution or '',
                'Year': year or '',
                'text': text or ''
            })
        else:
            norm_edu.append({'Degree': '', 'Institution': '', 'Year': '', 'text': str(e)})

    # Experience normalization
    raw_exp = parsed.get('Experience') or parsed.get('experience') or []
    norm_exp = []
    for ex in raw_exp:
        if isinstance(ex, dict):
            title = _safe_get(ex, 'Title', 'title', 'Position')
            company = _safe_get(ex, 'Company', 'company', 'Organization')
            dates = _safe_get(ex, 'Dates', 'dates', 'duration')
            description = _safe_get(ex, 'Description', 'description', 'text')
            if not any([title, company, dates, description]):
                description = json.dumps(ex)
            norm_exp.append({
                'Title': title or '',
                'Company': company or '',
                'Dates': dates or '',
                'Description': description or ''
            })
        else:
            norm_exp.append({'Title': '', 'Company': '', 'Dates': '', 'Description': str(ex)})

    # Try to read numeric total experience if parser gives it
    total_exp = None
    for k in ('total_experience_years', 'TotalExperience', 'total_experience', 'experience_years'):
        if k in parsed and parsed[k]:
            try:
                total_exp = float(parsed[k])
                break
            except Exception:
                total_exp = None

    return {
        'file_name': file_name,
        'name': parsed.get('Name') or parsed.get('name') or 'N/A',
        'email': parsed.get('Email') or parsed.get('email') or 'N/A',
        'phone': parsed.get('Phone') or parsed.get('phone') or 'N/A',
        'skills': skills,
        'education': norm_edu,
        'experience': norm_exp,
        'raw_text': raw_text or '',
        'cleaned_text': cleaned_text or '',
        'total_experience_years': total_exp
    }

def _combined_text(resume: dict) -> str:
    """Combine useful fields into a lowercase searchable string."""
    parts = []
    parts.append(resume.get('raw_text', '') or '')
    parts.extend(resume.get('skills', []) or [])
    for job in resume.get('experience', []):
        if isinstance(job, dict):
            parts.extend([job.get('Title',''), job.get('Company',''), job.get('Dates',''), job.get('Description','')])
        else:
            parts.append(str(job))
    for edu in resume.get('education', []):
        if isinstance(edu, dict):
            parts.extend([edu.get('Degree',''), edu.get('Institution',''), edu.get('Year',''), edu.get('text','')])
        else:
            parts.append(str(edu))
    return " ".join([p for p in parts if p]).lower()

def _patterns_from_csv(csv_str: str):
    """Return list of compiled regex patterns for comma-separated keywords (IGNORECASE)."""
    items = [i.strip() for i in csv_str.split(',') if i.strip()]
    return [re.compile(r'\b' + re.escape(it) + r'\b', flags=re.IGNORECASE) for it in items]

# ---------------- 1) Upload & Parse ----------------
st.header("1. Upload & Parse Resumes")

uploaded_files = st.file_uploader("Upload multiple resumes (PDF or DOCX)", type=['pdf','docx'], accept_multiple_files=True)

if uploaded_files:
    for uploaded_file in uploaded_files:
        if uploaded_file.name in st.session_state['uploaded_file_names']:
            st.info(f"'{uploaded_file.name}' already uploaded.")
            continue

        # Save temp file and run extractor + parser
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp:
            tmp.write(uploaded_file.getbuffer())
            tmp_path = tmp.name

        with st.spinner(f"Parsing {uploaded_file.name}..."):
            try:
                raw_text, cleaned_text = get_cleaned_resume_text(tmp_path, uploaded_file.getbuffer().tobytes())
                parsed = resume_parser.parse_resume(cleaned_text)
            except Exception as e:
                st.error(f"Parsing failed for {uploaded_file.name}: {e}")
                parsed = None
            finally:
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

        if isinstance(parsed, dict) and parsed:
            normalized = _normalize_parsed(parsed, uploaded_file.name, raw_text, cleaned_text)
            st.session_state['parsed_resumes'].append(normalized)
            st.session_state['uploaded_file_names'].add(uploaded_file.name)
            st.success(f"Added: {uploaded_file.name}")
        else:
            st.error(f"Failed to parse: {uploaded_file.name}")

if not st.session_state['parsed_resumes']:
    st.info("No parsed resumes yet. Upload files above.")
else:
    st.markdown(f"**Parsed resumes:** {len(st.session_state['parsed_resumes'])}")

# ---------------- 2) Define Job Requirements ----------------
st.header("2. Define Job Requirements")

col1, col2 = st.columns([2,1])

with col1:
    skills_input = st.text_input("Required Skills (comma-separated)", placeholder="Python, Django, FastAPI")
    prog_lang_options = ["Python","Java","JavaScript","C++","C#","Go","Ruby","Rust","TypeScript","PHP","SQL"]
    prog_langs = st.multiselect("Programming Languages (optional)", prog_lang_options)
with col2:
    edu_input = st.text_input("Education Keywords (comma-separated)", placeholder="Bachelor, Master, Computer Science")
    min_years = st.number_input("Minimum years of experience (optional)", min_value=0.0, max_value=50.0, value=0.0, step=0.5)

min_skills_needed = st.slider("Minimum number of required skills to match", 0, 10, 0)
require_all_skills = st.checkbox("Require ALL specified skills", value=False)

# ---------------- 3) Filter & Compare ----------------
st.header("3. Filter & Compare Candidates")

def filter_candidates(resumes, skills_csv, prog_langs, edu_csv, min_skills, require_all, min_years):
    """
    Filter resumes by skills (partial, case-insensitive),
    programming languages, education keywords, and min experience years.
    """
    skills_list = [s.strip().lower() for s in skills_csv.split(",") if s.strip()]
    prog_set = {p.strip().lower() for p in prog_langs if p.strip()}
    edu_list = [e.strip().lower() for e in edu_csv.split(",") if e.strip()]

    results = []
    for r in resumes:
        ok = True

        # ---------- 1️⃣ SKILLS FILTER (partial + case-insensitive) ----------
        if skills_list:
            resume_skills = [s.lower() for s in (r.get("skills") or [])]
            matched_skills = [
                s for s in skills_list if any(s in rs for rs in resume_skills)
            ]
            if require_all:
                if len(matched_skills) != len(skills_list):
                    ok = False
            elif len(matched_skills) < min_skills:
                ok = False
        if not ok:
            continue

        # ---------- 2️⃣ PROGRAMMING LANGUAGES (loose text + skills search) ----------
        if prog_set:
            prog_ok = False
            resume_skills = [s.lower() for s in (r.get("skills") or [])]
            if prog_set.intersection(resume_skills):
                prog_ok = True
            else:
                full_text = _combined_text(r)
                if any(pl in full_text for pl in prog_set):
                    prog_ok = True
            if not prog_ok:
                ok = False
        if not ok:
            continue

        # ---------- 3️⃣ EDUCATION (substring search) ----------
        if edu_list:
            edu_ok = False
            edu_text = " ".join(
                f"{e.get('Degree','')} {e.get('Institution','')} {e.get('Year','')} {e.get('text','')}".lower()
                if isinstance(e, dict)
                else str(e).lower()
                for e in r.get("education", [])
            )
            if any(e in edu_text for e in edu_list):
                edu_ok = True
            else:
                raw_low = (r.get("raw_text") or "").lower()
                if any(e in raw_low for e in edu_list):
                    edu_ok = True
            if not edu_ok:
                ok = False
        if not ok:
            continue

        # ---------- 4️⃣ EXPERIENCE (skip if 0) ----------
        if min_years and min_years > 0:
            total_exp = r.get("total_experience_years")
            if total_exp is not None:
                try:
                    if float(total_exp) < float(min_years):
                        ok = False
                except Exception:
                    pass
        if not ok:
            continue

        # ---------- ✅ ADD MATCH ----------
        results.append(r)

    return results

if st.button("Apply Filter"):
    if not st.session_state['parsed_resumes']:
        st.warning("No parsed resumes available.")
    else:
        filtered = filter_candidates(
            st.session_state['parsed_resumes'],
            skills_input,
            prog_langs,
            edu_input,
            min_skills_needed,
            require_all_skills,
            min_years
        )

        if filtered:
            st.success(f"Found {len(filtered)} matching candidate(s).")
            # Build display dataframe
            rows = []
            for c in filtered:
                edu_summary = ", ".join(
                    [(e.get('Degree') or e.get('text') or '').strip() for e in c.get('education', []) if isinstance(e, dict)]
                ) or "N/A"
                exp_summary = ", ".join(
                    [f"{ex.get('Title','').strip()} at {ex.get('Company','').strip()}".strip() for ex in c.get('experience', []) if isinstance(ex, dict)]
                ) or "N/A"
                rows.append({
                    "File Name": c.get('file_name','N/A'),
                    "Name": c.get('name','N/A'),
                    "Email": c.get('email','N/A'),
                    "Skills": ", ".join(c.get('skills',[])[:8]),
                    "Education": edu_summary,
                    "Experience": exp_summary,
                    "Total Exp (yrs)": c.get('total_experience_years') or "N/A"
                })
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)

            # Download buttons
            st.download_button("Download Filtered JSON", data=json.dumps(filtered, indent=2), file_name="filtered_candidates.json", mime="application/json")
            st.download_button("Download Filtered CSV", data=df.to_csv(index=False).encode('utf-8'), file_name="filtered_candidates.csv", mime="text/csv")
        else:
            st.info("No candidates matched the provided requirements. Try loosening filters (e.g., fewer required skills or remove min years).")

# ---------------- End of app ----------------
