from __future__ import annotations

from datetime import datetime
from html import escape

import requests

from .config import settings


def send_briefing_email(briefing: str) -> dict:
    safe_body = escape(briefing).replace('\n', '<br>')
    payload = {
        'from': settings.email_from,
        'to': settings.email_to,
        'bcc': settings.email_bcc,
        'subject': f"Morning Financial Briefing -- {datetime.now().date().isoformat()}",
        'html': (
            '<div style="font-family: Arial, sans-serif; line-height: 1.6; max-width: 700px;">'
            f'{safe_body}'
            '</div>'
        ),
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
