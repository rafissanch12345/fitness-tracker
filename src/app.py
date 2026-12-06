"""Fitness Tracker: a local, single-user Flask application."""
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
import os
from pathlib import Path
import re
import secrets
import sqlite3

from flask import Flask, g, jsonify, render_template, request, session
from werkzeug.exceptions import HTTPException

SCHEMA = """
CREATE TABLE IF NOT EXISTS workouts (
 id INTEGER PRIMARY KEY,
 workout_date TEXT NOT NULL,
 activity TEXT NOT NULL CHECK(length(activity) BETWEEN 1 AND 80),
 duration_minutes INTEGER NOT NULL CHECK(typeof(duration_minutes)='integer' AND duration_minutes BETWEEN 1 AND 1440),
 notes TEXT NOT NULL DEFAULT '' CHECK(length(notes)<=1000),
 created_at TEXT NOT NULL,
 updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS workouts_date ON workouts(workout_date);
CREATE TABLE IF NOT EXISTS weekly_goals (
 week_start TEXT NOT NULL PRIMARY KEY,
 target_minutes INTEGER NOT NULL CHECK(typeof(target_minutes)='integer' AND target_minutes BETWEEN 1 AND 10080),
 updated_at TEXT NOT NULL
);
PRAGMA user_version=1;
"""


class InvalidInput(Exception):
    def __init__(self, fields):
        self.fields = fields


def calendar_date(value, field):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise InvalidInput({field: 'Enter a date as YYYY-MM-DD.'})
    try:
        result = date.fromisoformat(value)
        # Leave enough range for week navigation and the following Monday.
        if not date(1900, 1, 1) <= result <= date(9998, 12, 31):
            raise ValueError
        return result
    except ValueError:
        raise InvalidInput({field: 'Enter a valid date between 1900 and 9998.'}) from None


def integer(value, field, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise InvalidInput({field: f'Enter a whole number from 1 to {maximum:,}.'})
    return value


def monday(value):
    return value - timedelta(days=value.weekday())


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    data_dir = Path(os.environ.get('FITNESS_DATA_DIR', app.instance_path))
    app.config.update(
        DATABASE=str(data_dir / 'fitness.sqlite3'),
        MAX_CONTENT_LENGTH=16 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Strict',
        TRUSTED_HOSTS=['localhost', '127.0.0.1', '[::1]'],
    )
    if config:
        app.config.update(config)
    Path(app.config['DATABASE']).parent.mkdir(parents=True, exist_ok=True)
    if not app.config.get('SECRET_KEY'):
        data_dir.mkdir(parents=True, exist_ok=True)
        secret_path = data_dir / '.session-key'
        try:
            fd = os.open(secret_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            pass
        else:
            with os.fdopen(fd, 'w') as stream:
                stream.write(secrets.token_hex(32))
        app.config['SECRET_KEY'] = secret_path.read_text()
    with closing(sqlite3.connect(app.config['DATABASE'])) as db:
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if version not in (0, 1):
            raise RuntimeError('Unsupported database version. Back up data before upgrading.')
        db.executescript(SCHEMA)

    def connection():
        if 'db' not in g:
            g.db = sqlite3.connect(app.config['DATABASE'], timeout=5)
            g.db.row_factory = sqlite3.Row
            g.db.create_function('CASEFOLD', 1, lambda text: text.casefold())
        return g.db

    @app.teardown_appcontext
    def close_connection(_error):
        if 'db' in g:
            g.pop('db').close()

    def error_response(status, code, message, fields=None):
        return jsonify(error={'code': code, 'message': message, 'fields': fields or {}}), status

    @app.before_request
    def protect_mutations():
        if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            origin = request.headers.get('Origin')
            if origin and origin != request.host_url.rstrip('/'):
                return error_response(403, 'origin_rejected', 'Use the application from its local browser address.')
            expected = session.get('csrf_token', '')
            supplied = request.headers.get('X-CSRF-Token', '')
            if not expected or not secrets.compare_digest(expected, supplied):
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

    def body(allowed):
        payload = request.get_json()
        if not isinstance(payload, dict):
            raise InvalidInput({'form': 'Send an object containing the form fields.'})
        if set(payload) - set(allowed):
            raise InvalidInput({'form': 'The request contains unsupported fields.'})
        return payload

    def workout_data(payload, old=None):
        values = dict(old or {})
        values.update(payload)
        fields = {}
        cleaned = {}
        for field in ('workout_date', 'activity', 'duration_minutes', 'notes'):
            value = values.get(field, '' if field == 'notes' else None)
            try:
                if field == 'workout_date':
                    cleaned[field] = calendar_date(value, field).isoformat()
                elif field == 'duration_minutes':
                    cleaned[field] = integer(value, field, 1440)
                elif field == 'activity':
                    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 80:
                        raise InvalidInput({field: 'Enter an activity name of 1–80 characters.'})
                    cleaned[field] = value.strip()
                else:
                    if not isinstance(value, str) or len(value) > 1000:
                        raise InvalidInput({field: 'Keep notes to 1,000 characters or fewer.'})
                    cleaned[field] = value
            except InvalidInput as error:
                fields.update(error.fields)
        if fields:
            raise InvalidInput(fields)
        return cleaned

    def get_workout(identifier):
        row = connection().execute('SELECT * FROM workouts WHERE id=?', (identifier,)).fetchone()
        if row is None:
            from flask import abort
            abort(404, description='This workout no longer exists. Refresh your history.')
        return dict(row)

    @app.get('/')
    def index():
        if 'csrf_token' not in session:
            session['csrf_token'] = secrets.token_urlsafe(32)
        return render_template('index.html', csrf_token=session['csrf_token'])

    @app.get('/health')
    def health():
        connection().execute('SELECT 1').fetchone()
        return jsonify(status='ok')

    @app.get('/api/workouts')
    def list_workouts():
        clauses, params = [], []
        dates = {}
        for key, operator in [('start', '>='), ('end', '<=')]:
            if request.args.get(key):
                dates[key] = calendar_date(request.args[key], key).isoformat()
                clauses.append(f'workout_date {operator} ?')
                params.append(dates[key])
        if dates.get('start', '') > dates.get('end', '9999-12-31'):
            raise InvalidInput({'start': 'The start date must be on or before the end date.'})
        activity = request.args.get('activity', '').strip()
        if activity:
            clauses.append('CASEFOLD(activity)=?')
            params.append(activity.casefold())
        where = ' WHERE ' + ' AND '.join(clauses) if clauses else ''
        rows = connection().execute('SELECT * FROM workouts' + where + ' ORDER BY workout_date DESC, id DESC', params).fetchall()
        return jsonify(workouts=[dict(row) for row in rows])

    @app.post('/api/workouts')
    def create_workout():
        values = workout_data(body(('workout_date', 'activity', 'duration_minutes', 'notes')))
        now = timestamp()
        db = connection()
        with db:
            cursor = db.execute('INSERT INTO workouts (workout_date,activity,duration_minutes,notes,created_at,updated_at) VALUES (?,?,?,?,?,?)', (*values.values(), now, now))
        return jsonify(workout=get_workout(cursor.lastrowid)), 201

    @app.patch('/api/workouts/<int:identifier>')
    def update_workout(identifier):
        previous = get_workout(identifier)
        payload = body(('workout_date', 'activity', 'duration_minutes', 'notes'))
        if not payload:
            raise InvalidInput({'form': 'Provide at least one field to update.'})
        values = workout_data(payload, previous)
        db = connection()
        with db:
            db.execute('UPDATE workouts SET workout_date=?,activity=?,duration_minutes=?,notes=?,updated_at=? WHERE id=?', (*values.values(), timestamp(), identifier))
        return jsonify(workout=get_workout(identifier))

    @app.delete('/api/workouts/<int:identifier>')
    def delete_workout(identifier):
        get_workout(identifier)
        db = connection()
        with db:
            db.execute('DELETE FROM workouts WHERE id=?', (identifier,))
        return '', 204

    @app.get('/api/summary')
    def summary():
        start = monday(calendar_date(request.args.get('week', date.today().isoformat()), 'week'))
        end = start + timedelta(days=7)
        db = connection()
        rows = db.execute('SELECT workout_date, duration_minutes FROM workouts WHERE workout_date>=? AND workout_date<?', (start.isoformat(), end.isoformat())).fetchall()
        goal = db.execute('SELECT target_minutes FROM weekly_goals WHERE week_start=?', (start.isoformat(),)).fetchone()
        total = sum(row['duration_minutes'] for row in rows)
        target = goal['target_minutes'] if goal else None
        days = [{'date': (start + timedelta(days=i)).isoformat(), 'minutes': 0} for i in range(7)]
        for row in rows:
            days[(date.fromisoformat(row['workout_date']) - start).days]['minutes'] += row['duration_minutes']
        return jsonify(week_start=start.isoformat(), minutes=total, count=len(rows), target_minutes=target,
                       progress_percent=round(total / target * 100, 1) if target else None,
                       active_days=sum(day['minutes'] > 0 for day in days), days=days)

    @app.put('/api/goals/<week>')
    def save_goal(week):
        start = monday(calendar_date(week, 'week')).isoformat()
        payload = body(('target_minutes',))
        target = integer(payload.get('target_minutes'), 'target_minutes', 10080)
        db = connection()
        exists = db.execute('SELECT 1 FROM weekly_goals WHERE week_start=?', (start,)).fetchone()
        with db:
            db.execute('INSERT INTO weekly_goals VALUES (?,?,?) ON CONFLICT(week_start) DO UPDATE SET target_minutes=excluded.target_minutes,updated_at=excluded.updated_at', (start, target, timestamp()))
        return jsonify(week_start=start, target_minutes=target), 200 if exists else 201

    return app
