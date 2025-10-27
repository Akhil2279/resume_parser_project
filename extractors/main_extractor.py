import os
from extractors.pdf_extractor import extract_text_from_pdf
from extractors.docx_extractor import extract_text_from_docx
from extractors.text_cleaner import clean_and_preprocess_text

def get_cleaned_resume_text(file_path, file_content):
    """
    Orchestrates text extraction and cleaning.
    file_path: Temporary path where the uploaded file is saved.
    file_content: Raw bytes of the uploaded file.
    """
    raw_text = ""
    if file_path.lower().endswith('.pdf'):
        raw_text = extract_text_from_pdf(file_path)
    elif file_path.lower().endswith('.docx'):
        raw_text = extract_text_from_docx(file_path)
    else:
        return "Unsupported file type.", ""

    cleaned_text = clean_and_preprocess_text(raw_text)
    return raw_text, cleaned_text