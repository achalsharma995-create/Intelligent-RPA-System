"""
email_engine.py
Core logic for the Email Automation module:
- send_email()  -> SMTP
- read_inbox()  -> IMAP

Credentials are never written to disk or the database — the UI layer keeps
them only in Streamlit's in-memory session state for the current session.
"""

import re
import smtplib
import imaplib
import email as email_lib
from email.mime.text import MIMEText
from email.header import decode_header

# Common provider presets so the user doesn't need to look up server names.
PROVIDER_PRESETS = {
    "Gmail": {
        "smtp_server": "smtp.gmail.com", "smtp_port": 587,
        "imap_server": "imap.gmail.com",
        "note": "Gmail requires a 16-character App Password (Google Account → "
                "Security → 2-Step Verification → App Passwords). Your normal "
                "login password will not work.",
    },
    "Outlook / Hotmail": {
        "smtp_server": "smtp.office365.com", "smtp_port": 587,
        "imap_server": "outlook.office365.com",
        "note": "Outlook may also require an App Password if 2-factor "
                "authentication is enabled on the account.",
    },
    "Yahoo Mail": {
        "smtp_server": "smtp.mail.yahoo.com", "smtp_port": 587,
        "imap_server": "imap.mail.yahoo.com",
        "note": "Yahoo requires an App Password generated from Account Security settings.",
    },
    "Custom": {
        "smtp_server": "", "smtp_port": 587, "imap_server": "",
        "note": "Enter your email provider's SMTP/IMAP server details manually.",
    },
}

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email(address):
    return bool(address) and bool(EMAIL_REGEX.match(address.strip()))


def send_email(smtp_server, smtp_port, sender_email, sender_password,
                to_email, subject, body, use_tls=True):
    """
    Send a plain-text email via SMTP. Raises an exception on failure
    (caller is expected to catch it and log a 'Failed' job).
    """
    if not is_valid_email(sender_email):
        raise ValueError("Sender email address looks invalid.")
    if not is_valid_email(to_email):
        raise ValueError("Recipient email address looks invalid.")
    if not subject.strip():
        raise ValueError("Subject cannot be empty.")

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = to_email

    with smtplib.SMTP(smtp_server, int(smtp_port), timeout=20) as server:
        server.ehlo()
        if use_tls:
            server.starttls()
            server.ehlo()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, [to_email], msg.as_string())

    return True


def _decode_mime_words(raw_value):
    """Decode a MIME-encoded email header (subject, from, etc.) into plain text."""
    if not raw_value:
        return ""
    decoded_parts = decode_header(raw_value)
    parts = []
    for text, charset in decoded_parts:
        if isinstance(text, bytes):
            parts.append(text.decode(charset or "utf-8", errors="ignore"))
        else:
            parts.append(text)
    return "".join(parts)


def _extract_snippet(msg, max_chars=200):
    """Pull a short plain-text preview out of an email.message.Message."""
    try:
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                disposition = str(part.get("Content-Disposition") or "")
                if content_type == "text/plain" and "attachment" not in disposition:
                    payload = part.get_payload(decode=True)
                    if payload:
                        return payload.decode(errors="ignore")[:max_chars].strip()
        else:
            payload = msg.get_payload(decode=True)
            if payload:
                return payload.decode(errors="ignore")[:max_chars].strip()
    except Exception:
        pass
    return "(no preview available)"


def read_inbox(imap_server, email_address, password, limit=10, folder="INBOX"):
    """
    Fetch the most recent `limit` emails from the given folder.
    Returns a list of dicts: subject, from, date, snippet — most recent first.
    Raises an exception on failure.
    """
    if not is_valid_email(email_address):
        raise ValueError("Email address looks invalid.")

    mail = imaplib.IMAP4_SSL(imap_server, timeout=20)
    try:
        mail.login(email_address, password)
        mail.select(folder)

        status, data = mail.search(None, "ALL")
        if status != "OK":
            raise RuntimeError("Could not search the mailbox.")

        all_ids = data[0].split()
        recent_ids = list(reversed(all_ids[-int(limit):]))

        results = []
        for eid in recent_ids:
            status, msg_data = mail.fetch(eid, "(RFC822)")
            if status != "OK" or not msg_data or not msg_data[0]:
                continue
            raw_email = msg_data[0][1]
            msg = email_lib.message_from_bytes(raw_email)

            results.append({
                "subject": _decode_mime_words(msg.get("Subject")) or "(No subject)",
                "from": _decode_mime_words(msg.get("From")) or "(Unknown sender)",
                "date": msg.get("Date") or "",
                "snippet": _extract_snippet(msg),
            })

        return results
    finally:
        try:
            mail.close()
        except Exception:
            pass
        mail.logout()
