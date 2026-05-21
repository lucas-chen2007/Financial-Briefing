from __future__ import annotations

from datetime import datetime

import requests

from .config import settings


def send_briefing_email(briefing: str) -> dict:
    payload = {
        'from': settings.email_from,
        'to': settings.email_to,
        'bcc': settings.email_bcc,
        'subject': f"Morning Financial Briefing -- {datetime.now().date().isoformat()}",
        'html': f'<div style="font-family: Arial, sans-serif; line-height: 1.6; max-width: 700px;">{briefing.replace(chr(10), "<br>")}</div>',
    }
    response = requests.post(
        'https://api.resend.com/emails',
        headers={
            'Authorization': f'Bearer {settings.resend_api_key}',
            'Content-Type': 'application/json',
        },
        json=payload,
        timeout=60,
    )
    response.raise_for_status()
    return response.json()
