"""Registration, mailbox-code verification, login, and logout."""
from hashlib import sha256
import hmac
import re
import secrets
import sqlite3
import time
from flask import Blueprint, abort, current_app, g, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from ..db import get_db, now
from ..mail import deliver_verification
from ..security import csrf_token, current_user, digest, start_session, throttle
from ..validation import InvalidInput, body, text

auth = Blueprint('auth', __name__, url_prefix='/api/auth')


def email_address(value):
    value = text(value, 'email', 254, 3).lower()
    if not re.fullmatch(r'[a-z0-9.!#$%&\x27*+/=?^_`{|}~-]{1,64}@[a-z0-9.-]+', value):
        raise InvalidInput({'email': 'Enter a valid school email address.'})
    local = value.split('@')[0]
    if local.startswith('.') or local.endswith('.') or '..' in local:
        raise InvalidInput({'email': 'Enter a valid school email address.'})
    if value.split('@')[1] not in current_app.config['SCHOOL_DOMAINS']:
        domains = ', '.join('@'+domain for domain in current_app.config['SCHOOL_DOMAINS'])
        raise InvalidInput({'email': 'Use your school address: '+domains+'.'})
    return value


def code_digest(user_id, code):
    return hmac.new(current_app.secret_key.encode(), f'{user_id}:{code}'.encode(), sha256).hexdigest()


def issue_code(user):
    db = get_db()
    stamp = int(time.time())
    db.execute('BEGIN IMMEDIATE')
    row = db.execute('SELECT sent_at FROM verification_challenges WHERE user_id=?', (user['id'],)).fetchone()
    if row and stamp-row['sent_at'] < current_app.config['VERIFY_COOLDOWN']:
        db.rollback()
        abort(429, description='Please wait one minute before requesting another code.')
    code = f'{secrets.randbelow(100_000_000):08d}'
    hashed = code_digest(user['id'], code)
    db.execute('''INSERT INTO verification_challenges VALUES (?,?,?,0,?)
        ON CONFLICT(user_id) DO UPDATE SET code_hash=excluded.code_hash,
        expires_at=excluded.expires_at,attempts=0,sent_at=excluded.sent_at''',
               (user['id'], hashed, stamp+900, stamp))
    db.commit()
    try:
        return deliver_verification(user['email'], code)
    except (OSError, RuntimeError):
        # A delivery failure never verifies the account or leaks the code to the browser.
        with db:
            db.execute('DELETE FROM verification_challenges WHERE user_id=? AND code_hash=?', (user['id'], hashed))
        return 'unavailable'


def pending_session(user_id):
    if session.get('sid'):
        db = get_db()
        with db:
            db.execute('DELETE FROM auth_sessions WHERE token_hash=?', (digest(session['sid']),))
    session.clear()
    session['pending_id'] = user_id
    session.permanent = True
    g.pop('user', None)
    return csrf_token()


def account_state(delivery=None):
    user = current_user()
    if not user and session.get('pending_id'):
        row = get_db().execute('SELECT * FROM users WHERE id=?', (session['pending_id'],)).fetchone()
        user = dict(row) if row else None
    result = {'csrf_token': csrf_token(), 'user': None,
              'school_domains': list(current_app.config['SCHOOL_DOMAINS']),
              'mail_mode': current_app.config['MAIL_MODE']}
    if user:
        profile = get_db().execute('SELECT display_name FROM profiles WHERE user_id=?', (user['id'],)).fetchone()
        # pending_id is never an authenticated session, even if verified from another browser.
        result['user'] = {'id': user['id'], 'email': user['email'], 'display_name': profile['display_name'],
                          'verified': bool(user['verified_at']) and bool(session.get('sid'))}
    if delivery:
        result['delivery'] = delivery
    return result


@auth.get('/session')
def session_state():
    return jsonify(account_state())


@auth.post('/register')
def register():
    throttle('register:'+digest(request.remote_addr or 'local'), 20, 3600)
    payload = body(('email', 'password', 'display_name'))
    address = email_address(payload.get('email'))
    name = text(payload.get('display_name'), 'display_name', 60, 1)
    password = payload.get('password')
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        raise InvalidInput({'password': 'Use a password of 12–128 characters.'})
    db = get_db()
    try:
        with db:
            cursor = db.execute('INSERT INTO users(email,password_hash,created_at) VALUES (?,?,?)',
                                (address, generate_password_hash(password, method='scrypt'), now()))
            user_id = cursor.lastrowid
            db.execute('INSERT INTO profiles(user_id,display_name,updated_at) VALUES (?,?,?)', (user_id, name, now()))
    except sqlite3.IntegrityError:
        abort(409, description='Registration could not be completed. If you already have an account, sign in instead.')
    pending_session(user_id)
    return jsonify(account_state(issue_code({'id': user_id, 'email': address}))), 201


@auth.post('/login')
def login():
    throttle('login-ip:'+digest(request.remote_addr or 'local'), 100, 300)
    payload = body(('email', 'password'))
    address = text(payload.get('email'), 'email', 254, 1).lower()
    throttle('login-email:'+digest(address), 15, 300)
    password = payload.get('password')
    if not isinstance(password, str) or len(password) > 128:
        abort(401, description='Email or password is incorrect.')
    row = get_db().execute('SELECT * FROM users WHERE email=?', (address,)).fetchone()
    hashed = row['password_hash'] if row else current_app.extensions['dummy_password_hash']
    valid = check_password_hash(hashed, password)
    if not row or not valid:
        abort(401, description='Email or password is incorrect.')
    if not row['verified_at']:
        pending_session(row['id'])
    else:
        start_session(row['id'])
    return jsonify(account_state())


@auth.post('/verify')
def verify_email():
    user_id = session.get('pending_id')
    if not user_id:
        abort(401, description='Sign in to the account you want to verify.')
    code = body(('code',)).get('code')
    code = code if isinstance(code, str) and len(code) <= 32 else ''
    db = get_db()
    db.execute('BEGIN IMMEDIATE')
    row = db.execute('SELECT * FROM verification_challenges WHERE user_id=?', (user_id,)).fetchone()
    if not row or row['expires_at'] <= int(time.time()):
        db.rollback()
        abort(400, description='This code has expired or is unavailable. Request a new code.')
    if row['attempts'] >= 5:
        db.rollback()
        abort(429, description='Too many incorrect codes. Request a new code after the cooldown.')
    if not hmac.compare_digest(row['code_hash'], code_digest(user_id, code)):
        db.execute('UPDATE verification_challenges SET attempts=attempts+1 WHERE user_id=?', (user_id,))
        db.commit()
        raise InvalidInput({'code': 'That code is incorrect. Check the message and try again.'})
    db.execute('UPDATE users SET verified_at=? WHERE id=?', (now(), user_id))
    db.execute('DELETE FROM verification_challenges WHERE user_id=?', (user_id,))
    db.commit()
    start_session(user_id)
    return jsonify(account_state())


@auth.post('/resend')
def resend_code():
    user_id = session.get('pending_id')
    if not user_id:
        abort(401, description='Sign in to request a verification code.')
    row = get_db().execute('SELECT * FROM users WHERE id=? AND verified_at IS NULL', (user_id,)).fetchone()
    if not row:
        abort(409, description='This account is already verified. Sign in to continue.')
    throttle('resend:'+str(user_id), 10, 3600)
    return jsonify(account_state(issue_code(row)))


@auth.post('/logout')
def logout():
    sid = session.get('sid')
    if sid:
        db = get_db()
        with db:
            db.execute('DELETE FROM auth_sessions WHERE token_hash=?', (digest(sid),))
    session.clear()
    g.pop('user', None)
    return jsonify(account_state())
