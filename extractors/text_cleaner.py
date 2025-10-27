import re

def clean_and_preprocess_text(text):
    """
    Cleans and preprocesses the extracted text from a resume.
    Focuses on readability and structure for better parsing.
    """
    if not isinstance(text, str):
        return ""

    # 1. Normalize whitespace: Replace multiple spaces/tabs with a single space
    text = re.sub(r'\s+', ' ', text)

    # 2. Remove common resume noise like page numbers, headers/footers (can be tricky without context)
    text = re.sub(r'\n\s*\d+\s*\n', '\n', text) # remove standalone numbers on lines

    # 3. Handle bullet points and list items: Ensure consistent formatting.
    text = re.sub(r'•\s*|➢\s*|\s*|●\s*|[*]\s*|-\s*', '', text) # Remove common bullet characters

    # 4. Remove special characters that are not part of names, dates, or addresses
    #    Keeping alphanumeric, spaces, and some common punctuation like .,-,@
    text = re.sub(r'[^a-zA-Z0-9\s\.\,\-\/\@\(\)]', '', text)

    # 5. Normalize line breaks: Ensure a single line break between "paragraphs" or sections.
    text = re.sub(r'(\n\s*){2,}', '\n\n', text) # Convert multiple newlines to max two

    # 6. Strip leading/trailing whitespace from each line and the overall text
    lines = [line.strip() for line in text.split('\n')]
    text = '\n'.join(line for line in lines if line) # Remove empty lines

    # Final cleanup: Remove any excessive leading/trailing whitespace
    text = text.strip()

    return text