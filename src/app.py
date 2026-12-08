"""Application factory for student fitness accounts and partner collaboration."""
from datetime import timedelta
from email.parser import Parser
from pathlib import Path
import json
import os
import secrets
import sqlite3

import click
from flask import Flask, jsonify, render_template, request, session
from werkzeug.exceptions import HTTPException
from werkzeug.security import generate_password_hash
from .db import close_db, get_db, initialize
from .security import csrf_token
from .validation import InvalidInput


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    data_dir = Path(os.environ.get('FITNESS_DATA_DIR', app.instance_path))
    app.config.update(
        DATABASE=str(data_dir/'fitness.sqlite3'), MAX_CONTENT_LENGTH=16*1024,
        SCHOOL_DOMAINS=tuple(domain.strip().lower() for domain in os.environ.get('FITNESS_SCHOOL_DOMAINS', 'calstatela.edu').split(',') if domain.strip()),
        MAIL_MODE=os.environ.get('FITNESS_MAIL_MODE', 'preview'),
        MAIL_PREVIEW_DIR=str(data_dir/'mail-preview'),
        MAIL_FROM=os.environ.get('FITNESS_MAIL_FROM', 'Fitness Tracker <no-reply@fitness-tracker.local>'),
        SMTP_HOST=os.environ.get('FITNESS_SMTP_HOST', ''),
        SMTP_PORT=int(os.environ.get('FITNESS_SMTP_PORT', '587')),
        SMTP_USERNAME=os.environ.get('FITNESS_SMTP_USERNAME', ''),
        SMTP_PASSWORD=os.environ.get('FITNESS_SMTP_PASSWORD', ''),
        AUTH_TTL=8*3600, VERIFY_COOLDOWN=60,
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Strict',
        SESSION_COOKIE_SECURE=os.environ.get('FITNESS_COOKIE_SECURE') == '1',
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        TRUSTED_HOSTS=[host.strip() for host in os.environ.get('FITNESS_TRUSTED_HOSTS', 'localhost,127.0.0.1,[::1]').split(',')],
        SECRET_KEY=os.environ.get('FITNESS_SECRET_KEY'),
    )
    if config:
        app.config.update(config)
    if not app.config['SCHOOL_DOMAINS']:
        raise RuntimeError('At least one school email domain is required.')
    if app.config['MAIL_MODE'] not in ('preview', 'smtp'):
        raise RuntimeError('FITNESS_MAIL_MODE must be preview or smtp.')
    if app.config['MAIL_MODE'] == 'smtp' and not app.config['SMTP_HOST']:
        raise RuntimeError('SMTP mode requires FITNESS_SMTP_HOST and an authorized sender.')
    Path(app.config['DATABASE']).parent.mkdir(parents=True, exist_ok=True)
    if not app.config['SECRET_KEY']:
        directory = Path(app.config['DATABASE']).parent
        directory.mkdir(parents=True, exist_ok=True)
        path = directory/'.session-key'
        try:
            descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            pass
        else:
            with os.fdopen(descriptor, 'w') as stream:
                stream.write(secrets.token_hex(32))
        app.config['SECRET_KEY'] = path.read_text()
    initialize(app.config['DATABASE'])
    app.teardown_appcontext(close_db)
    app.extensions['dummy_password_hash'] = generate_password_hash(secrets.token_hex(24), method='scrypt')

    @app.before_request
    def protect_mutations():
        if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            origin = request.headers.get('Origin')
            if origin and origin != request.host_url.rstrip('/'):
                return error_response(403, 'origin_rejected', 'Use this application from its own browser address.')
            expected = session.get('csrf_token', '')
            supplied = request.headers.get('X-CSRF-Token', '')
            if not expected or not secrets.compare_digest(expected.encode(), supplied.encode()):
                return error_response(403, 'csrf_rejected', 'Refresh the page and try again.')
            if not request.is_json:
                return error_response(415, 'unsupported_type', 'Send a JSON request.')

    @app.after_request
    def response_headers(response):
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Cache-Control'] = 'no-store'
        return response

    def error_response(status, code, message, fields=None):
        return jsonify(error={'code': code, 'message': message, 'fields': fields or {}}), status

    @app.errorhandler(InvalidInput)
    def invalid_input(error):
        return error_response(400, 'validation_error', 'Check the highlighted fields.', error.fields)

    @app.errorhandler(sqlite3.Error)
    def database_error(_error):
        return error_response(503, 'storage_unavailable', 'Storage is unavailable. Please try again.')

    @app.errorhandler(HTTPException)
    def http_error(error):
        return error_response(error.code, error.name.lower().replace(' ', '_'), error.description)

    @app.errorhandler(Exception)
    def unexpected_error(error):
        if app.testing:
            raise error
        return error_response(500, 'server_error', 'Something went wrong. Please try again.')

    @app.get('/')
    def index():
        return render_template('index.html', csrf_token=csrf_token())

    @app.get('/health')
    def health():
        get_db().execute('SELECT 1').fetchone()
        return jsonify(status='ok')

    from .features.auth import auth
    from .features.profiles import profiles
    from .features.partners import partners
    from .features.workouts import workouts
    from .features.goals import goals
    for blueprint in (auth, profiles, partners, workouts, goals):
        app.register_blueprint(blueprint)

    @app.cli.command('mail-preview')
    @click.option('--email', required=True, help='School email used in a local demo registration.')
    def mail_preview(email):
        """Read the latest private local demo verification message for one address."""
        if app.config['MAIL_MODE'] != 'preview':
            raise click.ClickException('Mail preview is disabled in SMTP mode.')
        files = sorted(Path(app.config['MAIL_PREVIEW_DIR']).glob('*.eml'), key=lambda path: path.stat().st_mtime_ns, reverse=True)
        for path in files:
            message = Parser().parsestr(path.read_text())
            if message['To'].lower() == email.strip().lower():
                click.echo(message.get_payload())
                return
        raise click.ClickException('No local preview message exists for that email.')

    @app.cli.command('legacy-status')
    def legacy_status():
        """Report counts of quarantined old records without exposing their contents."""
        db = get_db()
        workouts_count = db.execute('SELECT count(*) FROM workouts WHERE user_id IS NULL').fetchone()[0]
        exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy_weekly_goals'").fetchone()
        goals_count = db.execute('SELECT count(*) FROM legacy_weekly_goals').fetchone()[0] if exists else 0
        click.echo(json.dumps({'unclaimed_workouts': workouts_count, 'unclaimed_goals': goals_count}))

    @app.cli.command('claim-legacy')
    @click.option('--email', required=True, help='Verified account of the confirmed owner of old single-user data.')
    @click.option('--yes', is_flag=True, help='Confirm that you have established ownership and kept the migration backup.')
    def claim_legacy(email, yes):
        """Explicit operator-only import. No first-registrant auto-assignment."""
        if not yes:
            raise click.ClickException('Confirm the data owner and retain a backup, then rerun with --yes.')
        db = get_db()
        owner = db.execute('SELECT id FROM users WHERE email=? AND verified_at IS NOT NULL', (email.strip().lower(),)).fetchone()
        if not owner:
            raise click.ClickException('The confirmed owner must have a verified account first.')
        with db:
            db.execute('BEGIN IMMEDIATE')
            exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy_weekly_goals'").fetchone()
            if exists and db.execute('SELECT 1 FROM weekly_goals w JOIN legacy_weekly_goals l ON w.week_start=l.week_start WHERE w.user_id=?', (owner['id'],)).fetchone():
                raise click.ClickException('A personal goal conflicts with a legacy week. Resolve the conflict before importing; no records were changed.')
            db.execute('UPDATE workouts SET user_id=? WHERE user_id IS NULL', (owner['id'],))
            if exists:
                db.execute('''INSERT INTO weekly_goals SELECT ?,week_start,target_minutes,updated_at FROM legacy_weekly_goals''', (owner['id'],))
                db.execute('DELETE FROM legacy_weekly_goals')
        click.echo('Legacy records assigned to the confirmed verified owner. Backup retained.')

    return app
