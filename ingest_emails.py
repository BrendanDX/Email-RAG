
import json
from sentence_transformers import SentenceTransformer
from pgvector.psycopg import register_vector
from psycopg.types.json import Jsonb

from db import get_connection

with open("data/processed_emails.json", "r", encoding="utf-8") as f:
    data = json.load(f)

emails = data["emails"]

print(f"Loaded {len(emails)} emails")


print("Loading embedding model...")
model = SentenceTransformer("all-MiniLM-L6-v2")


valid_emails = []

for email in emails:
    outlook_id = email.get("id")
    body = email.get("body_text") or email.get("bodyPreview") or ""

    if not outlook_id or not body.strip():
        continue

    subject = email.get("subject") or ""

    sender = email.get("from") or {}
    sender_details = sender.get("emailAddress") or {}
    sender_email = sender_details.get("address")

    text_to_embed = f"Subject: {subject}\n\n{body}"

    valid_emails.append({
        "outlook_id": outlook_id,
        "conversation_id": email.get("conversationId"),
        "subject": subject,
        "sender_email": sender_email,
        "received_at": email.get("receivedDateTime"),
        "body_text": body,
        "raw_email": email,
        "text_to_embed": text_to_embed
    })


print(f"Generating embeddings for {len(valid_emails)} emails...")

texts = [email["text_to_embed"] for email in valid_emails]

embeddings = model.encode(
    texts,
    batch_size=32,
    show_progress_bar=True,
    normalize_embeddings=True
)


inserted = 0

with get_connection() as conn:
    register_vector(conn)

    with conn.cursor() as cur:
        for email, embedding in zip(valid_emails, embeddings):
            cur.execute(
                """
                INSERT INTO emails (
                    outlook_id,
                    conversation_id,
                    subject,
                    sender_email,
                    received_at,
                    body_text,
                    raw_email,
                    embedding
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (outlook_id) DO NOTHING
                """,
                (
                    email["outlook_id"],
                    email["conversation_id"],
                    email["subject"],
                    email["sender_email"],
                    email["received_at"],
                    email["body_text"],
                    Jsonb(email["raw_email"]),
                    embedding
                )
            )

            inserted += cur.rowcount

print(f"Successfully inserted {inserted} new emails.")
print(f"Skipped {len(valid_emails) - inserted} existing emails.")
