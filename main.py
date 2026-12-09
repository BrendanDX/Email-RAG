
import os
import json
from pathlib import Path
from datetime import datetime, timezone

import requests
import msal
from dotenv import load_dotenv



load_dotenv()

CLIENT_ID = os.getenv("CLIENT_ID")
AUTHORITY = os.getenv("AUTHORITY")

SCOPES = ["Mail.Read"]

GRAPH_URL = "https://graph.microsoft.com/v1.0/me/messages"

MAX_EMAILS = 200
PAGE_SIZE = 50

DATA_FOLDER = Path("data")
OUTPUT_FILE = DATA_FOLDER / "emails.json"


# Check that our environment variables exist
if not CLIENT_ID or not AUTHORITY:
    raise ValueError(
        "Missing CLIENT_ID or AUTHORITY. Check your .env file."
    )


app = msal.PublicClientApplication(
    client_id=CLIENT_ID,
    authority=AUTHORITY
)

flow = app.initiate_device_flow(scopes=SCOPES)

if "user_code" not in flow:
    raise RuntimeError("Could not start Microsoft authentication.")

print(flow["message"])

result = app.acquire_token_by_device_flow(flow)

if "access_token" not in result:
    raise RuntimeError(
        "Authentication failed: "
        + result.get("error_description", "Unknown error")
    )

access_token = result["access_token"]

print("\nSuccessfully authenticated!")


headers = {
    "Authorization": f"Bearer {access_token}",
    "Accept": "application/json"
}

params = {
    "$top": PAGE_SIZE,
    "$select": (
        "id,"
        "conversationId,"
        "subject,"
        "from,"
        "toRecipients,"
        "ccRecipients,"
        "receivedDateTime,"
        "sentDateTime,"
        "body,"
        "bodyPreview,"
        "hasAttachments,"
        "internetMessageId"
    ),
    "$orderby": "receivedDateTime desc"
}

emails = []
next_url = GRAPH_URL

while next_url and len(emails) < MAX_EMAILS:

    print(f"\nRetrieving emails... ({len(emails)} collected)")

    if next_url == GRAPH_URL:
        # First request: include our query parameters
        response = requests.get(
            next_url,
            headers=headers,
            params=params,
            timeout=30
        )
    else:
        # Subsequent requests: Graph supplies the complete next URL
        response = requests.get(
            next_url,
            headers=headers,
            timeout=30
        )

    if response.status_code != 200:
        raise RuntimeError(
            f"Microsoft Graph error: {response.status_code}\n"
            f"{response.text}"
        )

    page_data = response.json()

    page_emails = page_data.get("value", [])

    # Don't exceed our maximum email limit
    remaining = MAX_EMAILS - len(emails)
    emails.extend(page_emails[:remaining])

    # Microsoft Graph provides the URL for the next page
    next_url = page_data.get("@odata.nextLink")


print(f"\nFinished retrieving {len(emails)} emails.")


DATA_FOLDER.mkdir(exist_ok=True)

output_data = {
    "fetched_at": datetime.now(timezone.utc).isoformat(),
    "email_count": len(emails),
    "emails": emails
}

with OUTPUT_FILE.open("w", encoding="utf-8") as file:
    json.dump(
        output_data,
        file,
        indent=2,
        ensure_ascii=False
    )

print(f"\nEmails saved to: {OUTPUT_FILE}")


print("\nSample of retrieved emails:")

for email in emails[:5]:

    sender = (
        email.get("from", {})
        .get("emailAddress", {})
    )

    print("------------------------------")
    print("Subject:", email.get("subject"))
    print("Sender:", sender.get("address"))
    print("Received:", email.get("receivedDateTime"))
    print("Conversation ID:", email.get("conversationId"))
    print("Body type:", email.get("body", {}).get("contentType"))
