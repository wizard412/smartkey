"""메일(SMTP)·문자(SMS_WEBHOOK_URL) 발송. 설정이 없으면 실제로 보내지 않고 '모의'로 기록."""
import json, os, smtplib, urllib.request
from email.message import EmailMessage

def send_email(to, subject, text):
    host = os.getenv("SMTP_HOST")
    if not host: return "모의", "SMTP_HOST 미설정"
    try:
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = os.getenv("SMTP_FROM") or os.getenv("SMTP_USER"), to, subject
        msg.set_content(text)
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=10) as smtp:
            smtp.starttls()
            if os.getenv("SMTP_USER"): smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            smtp.send_message(msg)
        return "성공", ""
    except Exception as e:
        return "실패", type(e).__name__

def send_sms(to, text):
    url = os.getenv("SMS_WEBHOOK_URL")
    if not url: return "모의", "SMS_WEBHOOK_URL 미설정"
    try:
        req = urllib.request.Request(url, json.dumps({"to": to, "text": text}).encode(), {"Content-Type": "application/json", "Authorization": os.getenv("SMS_WEBHOOK_AUTH", "")})
        urllib.request.urlopen(req, timeout=10).close()
        return "성공", ""
    except Exception as e:
        return "실패", type(e).__name__
