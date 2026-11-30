import smtplib
import secrets

from email.message import EmailMessage

from backend.config import SMTP_EMAIL, SMTP_APP_PASSWORD, SMTP_SERVER, SMTP_PORT


def generate_otp():
    return str(secrets.randbelow(900000) + 100000)


def send_otp_email(receiver_email, otp):
    message = EmailMessage()

    message["Subject"] = "SecureVault Login Verification"
    message["From"] = SMTP_EMAIL
    message["To"] = receiver_email

    message.set_content(
        f"""
Hello,

Your SecureVault login verification code is:

{otp}

This code expires in 5 minutes.

If you did not attempt to log in, ignore this email.

SecureVault
"""
    )

    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_EMAIL, SMTP_APP_PASSWORD)
            server.send_message(message)

        return True

    except Exception as error:
        print("OTP email sending failed:", error)
        return False
