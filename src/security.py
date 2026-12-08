"""Verified-account authorization, revocable sessions, and persistent throttles."""
from functools import wraps
from hashlib import sha256
import secrets
import time
from flask import abort, current_app, g, session
from .db import get_db


def digest(token):
    return sha256(token.encode()).hexdigest()


def csrf_token():
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_urlsafe(32)
    return session['csrf_token']


def current_user():
    if 'user' not in g:
        sid = session.get('sid')
        row = None
        if sid:
            row = get_db().execute('''SELECT u.* FROM auth_sessions s JOIN users u ON s.user_id=u.id
                WHERE s.token_hash=? AND s.expires_at>?''', (digest(sid), int(time.time()))).fetchone()
        g.user = dict(row) if row else None
    return g.user


def verified(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = current_user()
        if not user:
            abort(401, description='Sign in to continue.')
        if not user['verified_at']:
            abort(403, description='Verify your school email before using this feature.')
        return view(*args, **kwargs)
    return wrapped


def start_session(user_id):
    db = get_db()
    old_sid = session.get('sid')
    if old_sid:
        db.execute('DELETE FROM auth_sessions WHERE token_hash=?', (digest(old_sid),))
    sid = secrets.token_urlsafe(32)
    with db:
        db.execute('DELETE FROM auth_sessions WHERE expires_at<=?', (int(time.time()),))
        db.execute('INSERT INTO auth_sessions VALUES (?,?,?)',
                   (digest(sid), user_id, int(time.time()) + current_app.config['AUTH_TTL']))
    session.clear()
    session['sid'] = sid
    session.permanent = True
    g.pop('user', None)
    return csrf_token()


def throttle(key, limit, seconds):
    db = get_db()
    stamp = int(time.time())
    with db:
        db.execute('''INSERT INTO rate_limits VALUES (?,1,?) ON CONFLICT(key) DO UPDATE SET
            count=CASE WHEN resets_at<=? THEN 1 ELSE count+1 END,
            resets_at=CASE WHEN resets_at<=? THEN excluded.resets_at ELSE resets_at END''',
                   (key, stamp+seconds, stamp, stamp))
    row = db.execute('SELECT count FROM rate_limits WHERE key=?', (key,)).fetchone()
    if row['count'] > limit:
        abort(429, description='Too many attempts. Please wait before trying again.')
