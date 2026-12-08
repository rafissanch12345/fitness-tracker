"""Explicit local mail previews or TLS-protected SMTP, with no token-returning API."""
from email.message import EmailMessage
from pathlib import Path
import os
import secrets
import smtplib
import ssl
from flask import current_app


def deliver_verification(address, code):
    message = EmailMessage()
    message['Subject'] = 'Verify your Fitness Tracker school email'
    message['From'] = current_app.config['MAIL_FROM']
    message['To'] = address
    message.set_content(f'Your Fitness Tracker verification code is: {code}\n\n'
                        'It expires in 15 minutes and can be used once.\n'
                        'If you did not request this code, ignore this message.\n')
    sender = current_app.config.get('MAIL_SENDER')
    if sender:
        sender(message)
        return 'test'
    if current_app.config['MAIL_MODE'] == 'preview':
        directory = Path(current_app.config['MAIL_PREVIEW_DIR'])
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        target = directory / (secrets.token_hex(12) + '.eml')
        descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, 'w') as stream:
            stream.write(message.as_string())
        return 'preview'
    if current_app.config['MAIL_MODE'] != 'smtp':
        raise RuntimeError('Email transport is unavailable.')
    host = current_app.config['SMTP_HOST']
    port = current_app.config['SMTP_PORT']
    with smtplib.SMTP(host, port, timeout=10) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        if current_app.config['SMTP_USERNAME']:
            smtp.login(current_app.config['SMTP_USERNAME'], current_app.config['SMTP_PASSWORD'])
        smtp.send_message(message)
    return 'smtp'
