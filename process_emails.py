
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup


INPUT_FILE = Path("data/emails.json")
OUTPUT_FILE = Path("data/processed_emails.json")

def clean_email_body(body):
    """
    Convert an email body (HTML or plain text)
    into readable plain text.
    """

    if not body:
        return ""

    content = body.get("content", "")
    content_type = body.get("contentType", "").lower()

    if content_type == "html":

        soup = BeautifulSoup(content, "html.parser")

        for element in soup(["script", "style"]):
            element.decompose()

        text = soup.get_text(separator="\n")

    else:
        text = content

    text = text.replace("\xa0", " ")

    lines = [
        re.sub(r"[ \t]+", " ", line).strip()
        for line in text.splitlines()
    ]

    cleaned_lines = []
    previous_line_blank = False

    for line in lines:
        if line:
            cleaned_lines.append(line)
            previous_line_blank = False

        elif not previous_line_blank:
            cleaned_lines.append("")
            previous_line_blank = True

    return "\n".join(cleaned_lines).strip()

if not INPUT_FILE.exists():
    raise FileNotFoundError(
        "Could not find data/emails.json. "
        "Run main.py first."
    )

with INPUT_FILE.open("r", encoding="utf-8") as file:
    data = json.load(file)

emails = data.get("emails", [])

print(f"Loaded {len(emails)} emails.")


processed_emails = []

for email in emails:

    processed_email = email.copy()

    processed_email["body_text"] = clean_email_body(
        email.get("body", {})
    )

    processed_emails.append(processed_email)


output_data = {
    "email_count": len(processed_emails),
    "emails": processed_emails
}

with OUTPUT_FILE.open("w", encoding="utf-8") as file:
    json.dump(
        output_data,
        file,
        indent=2,
        ensure_ascii=False
    )

print(f"Processed {len(processed_emails)} emails.")
print(f"Saved to: {OUTPUT_FILE}")

if processed_emails:

    example = processed_emails[0]

    print("\nExample processed email:")
    print("------------------------------")
    print("Subject:", example.get("subject"))
    print("Sender:", example.get("from", {}).get(
        "emailAddress", {}
    ).get("address"))

    print("\nCleaned email body:")
    print(example.get("body_text", "")[:1500])
