import smtplib
import ssl
from email.message import EmailMessage

SMTP_HOST = "mail.library.example"
SMTP_USER = "notices@library.example"
SMTP_PASSWORD = "maple-orbit-lantern-4821"


def build_message(row):
    message = EmailMessage()
    message["From"] = SMTP_USER
    message["To"] = row["email"]
    message["Subject"] = "Overdue book"
    message.set_content(f"{row['title']} was due on {row['due_at']}.")
    return message


def send_overdue(store, request, member):
    if member["role"] != "librarian":
        return 403, {"error": "forbidden"}
    rows = store.overdue_loans()
    with smtplib.SMTP_SSL(SMTP_HOST, 465, context=ssl.create_default_context(), timeout=20) as smtp:
        smtp.login(SMTP_USER, SMTP_PASSWORD)
        for row in rows:
            smtp.send_message(build_message(row))
    return 200, {"sent": len(rows)}
