import spacy
from spacy.matcher import Matcher
import re

# Load a pre-trained spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Downloading spaCy model 'en_core_web_sm'. This may take a moment...")
    spacy.cli.download("en_core_web_sm")
    nlp = spacy.load("en_core_web_sm")

# Initialize spaCy Matcher for skills and education (more flexible than pure regex)
matcher = Matcher(nlp.vocab)

# --- Define common skills (you can expand this list in utils/constants.py) ---
# For now, inline for simplicity, but best to move to constants.py later.
SKILLS_LIST = [
    "Python", "Java", "C++", "JavaScript", "SQL", "MongoDB", "PostgreSQL",
    "React", "Angular", "Vue.js", "Node.js", "Django", "Flask", "Spring Boot",
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Git", "Jira",
    "Machine Learning", "Deep Learning", "Data Analysis", "Pandas", "NumPy",
    "Scikit-learn", "TensorFlow", "PyTorch", "Tableau", "Power BI",
    "HTML", "CSS", "REST API", "Microservices", "Agile", "Scrum",
    "Linux", "Shell Scripting", "Excel", "Project Management", "Communication",
    "Problem Solving", "Leadership", "Streamlit" # Add Streamlit!
]

# Add skill patterns to the matcher
for skill in SKILLS_LIST:
    # Handle multi-word skills
    if ' ' in skill:
        pattern = [{"LOWER": token.lower()} for token in skill.split()]
    else:
        pattern = [{"LOWER": skill.lower()}]
    matcher.add(skill, [pattern]) # Use the skill itself as the match ID


def extract_person_name(text):
    """
    Extracts the person's name using spaCy's Named Entity Recognition.
    Prioritizes the first PERSON entity found, often the name at the top.
    """
    doc = nlp(text)
    for ent in doc.ents:
        if ent.label_ == "PERSON" and len(ent.text.split()) >= 2: # Heuristic: at least two words for a full name
            return ent.text.strip()
    return "N/A"

def extract_skills_spacy(text):
    """
    Extracts skills using spaCy's Matcher.
    """
    doc = nlp(text)
    found_skills = set() # Use a set to avoid duplicates
    matches = matcher(doc)

    for match_id, start, end in matches:
        skill_name = nlp.vocab.strings[match_id]
        found_skills.add(skill_name)

    # You can also add more advanced keyword matching here
    # For example, searching for common "Skills" section headers
    skills_section_match = re.search(r'(?:Skills|Technical Skills|Proficiencies)\s*\n\s*(.*?)(?=\n\n|\Z)', text, re.DOTALL | re.IGNORECASE)
    if skills_section_match:
        section_text = skills_section_match.group(1)
        # Re-run spaCy matcher on just the section for context-specific skills
        doc_section = nlp(section_text)
        section_matches = matcher(doc_section)
        for match_id, start, end in section_matches:
            skill_name = nlp.vocab.strings[match_id]
            found_skills.add(skill_name)
    
    # Additional regex for common skills not in the list or just to catch more
    # This can be merged with the matcher for robustness
    more_skills_pattern = r'\b(?:SQL|Git|Docker|AWS|Azure|GCP|Jira|Agile|Scrum|Linux)\b'
    more_skills = re.findall(more_skills_pattern, text, re.IGNORECASE)
    found_skills.update([s.title() for s in more_skills]) # Title case for consistency


    return list(sorted(found_skills)) # Sort for consistent output


def extract_education_spacy(text):
    """
    Extracts education details using a combination of spaCy NER and rule-based regex patterns.
    """
    doc = nlp(text)
    education_list = []

    # Regex patterns for common education formats
    # Pattern 1: Degree, Major, University, Year
    edu_pattern1 = re.compile(
        r'(?:B\.A\.|B\.S\.|M\.A\.|M\.S\.|Ph\.D\.|Bachelor\'s|Master\'s|Doctorate)\s+in\s+'
        r'([A-Za-z\s]+?)\s*(?:from|at)\s*([A-Za-z,\s.]+)(?:,\s*(\d{4}))?',
        re.IGNORECASE
    )
    # Pattern 2: University, Degree, Major, Year
    edu_pattern2 = re.compile(
        r'([A-Za-z,\s.]+)\s*-\s*(?:B\.A\.|B\.S\.|M\.A\.|M\.S\.|Ph\.D\.|Bachelor\'s|Master\'s|Doctorate)\s+'
        r'in\s+([A-Za-z\s]+)(?:,\s*(\d{4}))?',
        re.IGNORECASE
    )
    # Pattern 3: Simple University Name + Year
    edu_pattern3 = re.compile(
        r'([A-Z][a-z]+(?: [A-Z][a-z]+){0,2})\s*(?:University|College|Institute|Polytechnic)'
        r'(?:,\s*\w+\s*\d{4})?',
        re.IGNORECASE
    )

    extracted_lines = set() # To store unique extracted education strings

    for match in edu_pattern1.finditer(text):
        major = match.group(1).strip() if match.group(1) else ""
        university = match.group(2).strip() if match.group(2) else ""
        year = match.group(3).strip() if match.group(3) else ""
        education_list.append(f"{university}, {major} ({year})".strip(', ()'))
        extracted_lines.add(match.group(0).strip())


    for match in edu_pattern2.finditer(text):
        university = match.group(1).strip() if match.group(1) else ""
        major = match.group(2).strip() if match.group(2) else ""
        year = match.group(3).strip() if match.group(3) else ""
        education_list.append(f"{university}, {major} ({year})".strip(', ()'))
        extracted_lines.add(match.group(0).strip())

    # Fallback for simpler university names
    for match in edu_pattern3.finditer(text):
        if match.group(0).strip() not in extracted_lines: # Avoid adding if already found by more specific patterns
            education_list.append(match.group(0).strip())

    return list(set(education_list)) # Remove duplicates

def extract_experience_spacy(text):
    """
    Extracts experience details. This is often the trickiest part.
    We'll look for common section headers and then try to extract job titles, companies, and dates.
    """
    experience_list = []
    
    # Common experience section headers
    experience_section_match = re.search(
        r'(?:Experience|Work Experience|Professional Experience|Employment History)\s*\n+(.*?)(?=\n\n(?:Education|Skills|Projects|Certifications|$))',
        text,
        re.DOTALL | re.IGNORECASE
    )

    if experience_section_match:
        exp_text = experience_section_match.group(1).strip()
        # Split into individual job entries, typically separated by large gaps or new job titles
        # This regex tries to find a pattern like "Job Title - Company - Dates" or similar structure
        job_entries = re.split(r'\n\n(?=[A-Z][a-zA-Z\s]+(?:Engineer|Developer|Manager|Analyst))', exp_text) # Split by potential new job title
        
        for entry in job_entries:
            entry = entry.strip()
            if not entry:
                continue
            
            # Try to extract title, company, dates from each entry
            title = "N/A"
            company = "N/A"
            dates = "N/A"
            description = ""

            # More robust date extraction
            date_pattern = r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}\s*-\s*(?:(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}|Present|Current)'
            date_match = re.search(date_pattern, entry, re.IGNORECASE)
            if date_match:
                dates = date_match.group(0)
                # Remove dates from the entry to simplify title/company extraction
                entry_without_dates = entry.replace(dates, '').strip()
            else:
                entry_without_dates = entry

            # Use spaCy for NER on the rest of the entry to identify organizations (companies)
            doc_entry = nlp(entry_without_dates)
            organizations = [ent.text for ent in doc_entry.ents if ent.label_ == "ORG"]
            
            # Simple title extraction (look for common job titles at the beginning of lines)
            title_match = re.search(r'^(?:Senior|Junior|Staff|Lead|Principal)?\s*(?:Software Engineer|Developer|Analyst|Manager|Scientist|Architect)\b', entry_without_dates, re.IGNORECASE | re.MULTILINE)
            if title_match:
                title = title_match.group(0).strip()
                # Remove title from text to help find company
                entry_without_dates = entry_without_dates.replace(title, '', 1).strip()

            if organizations:
                company = organizations[0] # Take the first organization as the company
                entry_without_dates = entry_without_dates.replace(company, '', 1).strip()

            # The rest can be considered description
            description = entry_without_dates.strip()

            experience_list.append({
                "Title": title,
                "Company": company,
                "Dates": dates,
                "Description": description
            })
    
    # Fallback for simpler experience entries (e.g., if no explicit section header)
    if not experience_list:
        job_title_pattern = r'(?:Senior|Junior|Staff|Lead|Principal)?\s*(?:Software Engineer|Developer|Analyst|Manager|Scientist|Architect)'
        simple_titles = re.findall(job_title_pattern, text, re.IGNORECASE)
        for title in list(set(simple_titles)): # Deduplicate
            experience_list.append({"Title": title, "Company": "N/A", "Dates": "N/A", "Description": ""})


    return experience_list


# Example usage (for testing this file independently):
if __name__ == '__main__':
    test_resume_text = """
    JOHN DOE
    Senior Software Engineer

    Experience
    Senior Software Engineer at Innovate Solutions
    Jan 2020 - Present
    • Developed scalable APIs using Python, Flask.
    • Led a team of 3 junior developers.

    Software Developer at Tech Innovations
    May 2018 - Dec 2019
    • Implemented new features in Java.

    Education
    M.S. in Computer Science from University of Tech, 2018
    B.S. in Electrical Engineering from State University, 2016

    Skills
    Python, Java, SQL, Streamlit, AWS, Docker, Machine Learning, Data Analysis
    """
    
    name = extract_person_name(test_resume_text)
    skills = extract_skills_spacy(test_resume_text)
    education = extract_education_spacy(test_resume_text)
    experience = extract_experience_spacy(test_resume_text)

    print("\nExtracted Name (spaCy):", name)
    print("Extracted Skills (spaCy):", skills)
    print("Extracted Education (spaCy):", education)
    print("Extracted Experience (spaCy):", experience)