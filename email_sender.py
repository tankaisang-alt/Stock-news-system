import os
import smtplib

from dotenv import load_dotenv
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

load_dotenv()


def send_email(subject, body):

    sender_email = os.getenv(
        "EMAIL_SENDER"
    )

    receiver_email = os.getenv(
        "EMAIL_RECEIVER"
    )

    app_password = os.getenv(
        "EMAIL_PASSWORD"
    )

    msg = MIMEMultipart('alternative')

    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = receiver_email

    msg.attach(
        MIMEText(
            body,
            "html",
            "utf-8"
        )
    )



    server = smtplib.SMTP(
        "smtp.gmail.com",
        587
    )

    server.starttls()

    server.login(
        sender_email,
        app_password
    )

    server.sendmail(
        sender_email,
        receiver_email,
        msg.as_string()
    )

    server.quit()