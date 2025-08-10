#!/usr/bin/env python3
import argparse, smtplib, ssl, os, mimetypes
from email.message import EmailMessage

def attach_file(msg, path):
    ctype, _ = mimetypes.guess_type(path)
    maintype, subtype = (ctype or "application/octet-stream").split("/", 1)
    with open(path, "rb") as f:
        msg.add_attachment(f.read(), maintype=maintype, subtype=subtype, filename=os.path.basename(path))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smtp-host", required=True)
    ap.add_argument("--smtp-port", type=int, default=587)
    ap.add_argument("--smtp-user", required=True)
    ap.add_argument("--smtp-pass", required=True)
    ap.add_argument("--mail-from", required=True)
    ap.add_argument("--mail-to", required=True)
    ap.add_argument("--subject", required=True)
    ap.add_argument("--body", required=True)
    ap.add_argument("--attach", action="append", default=[])
    args = ap.parse_args()

    msg = EmailMessage()
    msg["From"] = args.mail_from
    msg["To"] = args.mail_to
    msg["Subject"] = args.subject
    msg.set_content(args.body)

    for p in args.attach:
        if p and os.path.exists(p):
            attach_file(msg, p)

    ctx = ssl.create_default_context()
    with smtplib.SMTP(args.smtp_host, args.smtp_port) as server:
        server.ehlo()
        server.starttls(context=ctx)  # STARTTLS upgrade
        server.login(args.smtp_user, args.smtp_pass)
        server.send_message(msg)

if __name__ == "__main__":
    main()
