import json
import spacy

# Import our specialized parsers
from parser.regex_parser import extract_contact_info_regex
from parser.spacy_parser import extract_person_name, extract_skills_spacy, extract_education_spacy, extract_experience_spacy

# Load spaCy model once for potential general use within this module,
# though spacy_parser.py loads its own. This is a good practice if this
# module also needs to use nlp directly.
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Downloading spaCy model 'en_core_web_sm'. This may take a moment...")
    spacy.cli.download("en_core_web_sm")
    nlp = spacy.load("en_core_web_sm")


def parse_resume(cleaned_text):
    """
    Parses the cleaned resume text to extract structured information.
    Orchestrates calls to regex and spaCy based parsers.
    """
    parsed_data = {
        "Name": "N/A",
        "Email": "N/A",
        "Phone": "N/A",
        "LinkedIn": "N/A",
        "GitHub": "N/A",
        "Skills": [],
        "Education": [],
        "Experience": [],
        "Summary": "N/A" # This would be a more advanced NLP task (text summarization)
    }

    # --- Use regex_parser for contact info ---
    contact_info = extract_contact_info_regex(cleaned_text)
    parsed_data["Email"] = contact_info["Email"]
    parsed_data["Phone"] = contact_info["Phone"]
    parsed_data["LinkedIn"] = contact_info["LinkedIn"]
    parsed_data["GitHub"] = contact_info["GitHub"]

    # --- Use spacy_parser for other sections ---
    parsed_data["Name"] = extract_person_name(cleaned_text)
    parsed_data["Skills"] = extract_skills_spacy(cleaned_text)
    parsed_data["Education"] = extract_education_spacy(cleaned_text)
    parsed_data["Experience"] = extract_experience_spacy(cleaned_text)

    # Note: Summary extraction is a complex NLP task (summarization)
    # and is left as "N/A" for now. It would require more advanced techniques
    # like TextRank or transformer models.

    return parsed_data

# Example usage (for testing this file independently):
if __name__ == '__main__':
    test_cleaned_text = """
    JOHN DOE
    Senior Software Engineer
    john.doe@example.com | (123) 456-7890 | linkedin.com/in/johndoe | github.com/johndoe

    Experience
    Senior Software Engineer at Innovate Solutions
    Jan 2020 - Present
    Developed scalable APIs using Python, Flask.
    Led a team of 3 junior developers.

    Software Developer at Tech Innovations
    May 2018 - Dec 2019
    Implemented new features in Java.

    Education
    M.S. in Computer Science from University of Tech, 2018
    B.S. in Electrical Engineering from State University, 2016

    Skills
    Python, Java, SQL, Streamlit, AWS, Docker, Machine Learning, Data Analysis, Communication, Problem Solving.
    """
    parsed_resume = parse_resume(test_cleaned_text)
    print(json.dumps(parsed_resume, indent=4))