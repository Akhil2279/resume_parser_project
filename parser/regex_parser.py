import re

def extract_contact_info_regex(text):
    """
    Extracts email, phone, and LinkedIn URLs using regular expressions.
    """
    email = None
    phone = None
    linkedin = None
    github = None

    # Email: Standard email pattern
    email_match = re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
    if email_match:
        email = email_match.group(0)

    # Phone: Common US/international formats (flexible)
    phone_match = re.search(r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}(?!\d)', text)
    if phone_match:
        phone = phone_match.group(0)

    # LinkedIn: linkedin.com/in/<username>
    linkedin_match = re.search(r'(linkedin\.com/in/[\w-]+)', text, re.IGNORECASE)
    if linkedin_match:
        linkedin = "https://" + linkedin_match.group(0)

    # GitHub: github.com/<username>
    github_match = re.search(r'(github\.com/[\w-]+)', text, re.IGNORECASE)
    if github_match:
        github = "https://" + github_match.group(0)

    return {
        "Email": email,
        "Phone": phone,
        "LinkedIn": linkedin,
        "GitHub": github
    }

# Example usage (for testing this file independently):
if __name__ == '__main__':
    test_text = """
    Contact: john.doe@example.com
    Phone: (123) 456-7890
    LinkedIn: linkedin.com/in/johndoe123
    GitHub: github.com/johndoe
    """
    contact_info = extract_contact_info_regex(test_text)
    print("Extracted Contact Info (Regex):", contact_info)