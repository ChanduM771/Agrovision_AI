import os
import re
import smtplib
from email.mime.text import MIMEText

import requests

OTP_TTL_MINUTES = 10
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ContactError(ValueError):
    pass


class DeliveryNotConfigured(Exception):
    pass


class DeliveryFailed(Exception):
    pass


def normalize_contact(raw):
    value = (raw or "").strip()
    if not value:
        raise ContactError("Enter your email address or phone number.")
    if "@" in value:
        email = value.lower()
        if not EMAIL_RE.match(email) or len(email) > 254:
            raise ContactError("Enter a valid email address.")
        return "email", email

    cleaned = re.sub(r"[\s\-().]", "", value)
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    if cleaned.startswith("+"):
        digits = cleaned[1:]
        if not digits.isdigit() or not 8 <= len(digits) <= 15 or digits[0] == "0":
            raise ContactError("Enter a valid phone number with country code, like +91 98765 43210.")
        return "phone", "+" + digits
    if not cleaned.isdigit():
        raise ContactError("Enter a valid email address or phone number.")
    if len(cleaned) == 10 and cleaned[0] in "6789":
        return "phone", "+91" + cleaned
    if len(cleaned) == 12 and cleaned.startswith("91") and cleaned[2] in "6789":
        return "phone", "+" + cleaned
    raise ContactError("Add the country code to your phone number, like +91 98765 43210.")


def mask_contact(channel, contact):
    if channel == "email":
        local, _, domain = contact.partition("@")
        return f"{local[:1]}{'•' * 3}@{domain}"
    return f"{'•' * 6}{contact[-3:]}"


def dev_mode():
    return os.environ.get("AUTH_DEV_MODE", "").strip().lower() in {"1", "true", "yes", "on"}


def email_configured():
    return bool(os.environ.get("SMTP_HOST"))


def sms_provider():
    return os.environ.get("SMS_PROVIDER", "").strip().lower()


def sms_configured():
    provider = sms_provider()
    env = os.environ
    if provider == "twilio":
        return bool(env.get("TWILIO_ACCOUNT_SID") and env.get("TWILIO_AUTH_TOKEN") and (env.get("TWILIO_FROM") or env.get("TWILIO_MESSAGING_SERVICE_SID")))
    if provider == "msg91":
        return bool(env.get("MSG91_AUTH_KEY") and env.get("MSG91_TEMPLATE_ID"))
    return False


def channels_available():
    return {
        "email": email_configured() or dev_mode(),
        "phone": sms_configured() or dev_mode(),
        "dev_mode": dev_mode(),
    }


def _send_email(email, otp):
    host = os.environ["SMTP_HOST"]
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER", "")
    password = os.environ.get("SMTP_PASSWORD", "")
    sender = os.environ.get("SMTP_FROM") or user

    msg = MIMEText(
        f"Your AgroVision AI verification code is: {otp}\n\n"
        f"This code expires in {OTP_TTL_MINUTES} minutes. Never share it with anyone. "
        "If you didn't request it, you can ignore this email."
    )
    msg["Subject"] = "Your AgroVision AI verification code"
    msg["From"] = sender
    msg["To"] = email

    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=15) as server:
            if user:
                server.login(user, password)
            server.sendmail(sender, [email], msg.as_string())
    else:
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.starttls()
            if user:
                server.login(user, password)
            server.sendmail(sender, [email], msg.as_string())


def _send_sms_twilio(phone, otp):
    sid = os.environ["TWILIO_ACCOUNT_SID"]
    token = os.environ["TWILIO_AUTH_TOKEN"]
    body = f"Your AgroVision AI code is {otp}. It expires in {OTP_TTL_MINUTES} minutes. Don't share it with anyone."
    data = {"To": phone, "Body": body}
    if os.environ.get("TWILIO_MESSAGING_SERVICE_SID"):
        data["MessagingServiceSid"] = os.environ["TWILIO_MESSAGING_SERVICE_SID"]
    else:
        data["From"] = os.environ["TWILIO_FROM"]
    res = requests.post(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json", data=data, auth=(sid, token), timeout=15)
    if res.status_code >= 300:
        raise DeliveryFailed(f"Twilio returned {res.status_code}")


def _send_sms_msg91(phone, otp):
    params = {
        "template_id": os.environ["MSG91_TEMPLATE_ID"],
        "mobile": phone.lstrip("+"),
        "authkey": os.environ["MSG91_AUTH_KEY"],
        "otp": otp,
        "otp_expiry": str(OTP_TTL_MINUTES),
    }
    res = requests.post("https://control.msg91.com/api/v5/otp", params=params, json={}, timeout=15)
    try:
        ok = res.status_code < 300 and res.json().get("type") == "success"
    except ValueError:
        ok = False
    if not ok:
        raise DeliveryFailed(f"MSG91 returned {res.status_code}")


def deliver(channel, contact, otp):
    if channel == "email" and email_configured():
        try:
            _send_email(contact, otp)
        except Exception as exc:  # noqa: BLE001
            raise DeliveryFailed(str(exc)) from exc
        return True

    if channel == "phone" and sms_configured():
        provider = sms_provider()
        try:
            if provider == "twilio":
                _send_sms_twilio(contact, otp)
            else:
                _send_sms_msg91(contact, otp)
        except DeliveryFailed:
            raise
        except Exception as exc:  # noqa: BLE001
            raise DeliveryFailed(str(exc)) from exc
        return True

    if dev_mode():
        print(f"\n[AUTH_DEV_MODE] OTP for {contact} ({channel}) is: {otp}\n")
        return False

    raise DeliveryNotConfigured(channel)
