"""Send a mail to NOTIFY_EMAIL via Gmail SMTP. Usage: mail.py "subject" "body". Creds from env, never printed."""
import os, smtplib, sys
from email.message import EmailMessage
me = os.environ["NOTIFY_EMAIL"]
m = EmailMessage(); m["From"] = me; m["To"] = me; m["Subject"] = sys.argv[1]; m.set_content(sys.argv[2])
with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as s:
    s.login(me, os.environ["GMAIL_APP_PASSWORD"].replace(" ", "")); s.send_message(m)
print("mail sent")
