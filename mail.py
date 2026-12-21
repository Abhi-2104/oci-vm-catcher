"""Send mail to NOTIFY_EMAIL via Gmail SMTP. Usage: mail.py SUBJECT TEXT [HTML]. Creds from env, never printed."""
import os, smtplib, sys
from email.message import EmailMessage

def send(subject, text, html=None):
    me = os.environ["NOTIFY_EMAIL"]
    m = EmailMessage(); m["From"] = f"OCI VM catcher <{me}>"; m["To"] = me; m["Subject"] = subject
    m.set_content(text)
    if html: m.add_alternative(html, subtype="html")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as s:
        s.login(me, os.environ["GMAIL_APP_PASSWORD"].replace(" ", "")); s.send_message(m)
    print("mail sent")

if __name__ == "__main__":
    send(*sys.argv[1:4])
