"""Recipient-controlled invitations and accepted partnerships."""
from datetime import datetime, timedelta, timezone
import sqlite3
from flask import Blueprint, abort, jsonify
from ..db import get_db, now
from ..security import current_user, throttle, verified
from ..validation import body, integer, text
from .profiles import profile_data

partners = Blueprint('partners', __name__, url_prefix='/api')


def accepted_partner(first, second):
    low, high = sorted((first, second))
    return get_db().execute("SELECT id FROM partner_requests WHERE pair_low=? AND pair_high=? AND status='accepted'", (low, high)).fetchone() is not None


def request_data(row):
    mine = current_user()['id']
    other_id = row['recipient_id'] if row['sender_id'] == mine else row['sender_id']
    other = get_db().execute('SELECT * FROM profiles WHERE user_id=?', (other_id,)).fetchone()
    return {'id': row['id'], 'direction': 'outgoing' if row['sender_id'] == mine else 'incoming',
            'status': row['status'], 'message': row['message'], 'student': profile_data(other),
            'created_at': row['created_at'], 'updated_at': row['updated_at']}


@partners.get('/partner-requests')
@verified
def list_requests():
    user_id = current_user()['id']
    rows = get_db().execute('''SELECT * FROM partner_requests WHERE sender_id=? OR recipient_id=?
        ORDER BY updated_at DESC,id DESC LIMIT 100''', (user_id, user_id)).fetchall()
    return jsonify(requests=[request_data(row) for row in rows])


@partners.post('/partner-requests')
@verified
def send_request():
    mine = current_user()['id']
    payload = body(('recipient_id', 'message'))
    target = integer(payload.get('recipient_id'), 'recipient_id', 2**63-1)
    message = text(payload.get('message', ''), 'message', 300)
    if mine == target:
        abort(400, description='Choose another student to invite.')
    throttle('partner-request:'+str(mine), 20, 3600)
    db = get_db()
    row = db.execute('''SELECT u.id FROM users u JOIN profiles p ON p.user_id=u.id
        WHERE u.id=? AND u.verified_at IS NOT NULL AND p.discoverable=1''', (target,)).fetchone()
    if not row:
        abort(404, description='This student is not available for a new invitation.')
    cutoff = (datetime.now(timezone.utc)-timedelta(days=1)).isoformat(timespec='seconds')
    declined = db.execute("SELECT 1 FROM partner_requests WHERE sender_id=? AND recipient_id=? AND status='declined' AND updated_at>?", (mine, target, cutoff)).fetchone()
    if declined:
        abort(409, description='Please wait 24 hours before inviting this student again.')
    low, high = sorted((mine, target))
    try:
        with db:
            cursor = db.execute('''INSERT INTO partner_requests(sender_id,recipient_id,pair_low,pair_high,status,message,created_at,updated_at)
                VALUES (?,?,?,?,'pending',?,?,?)''', (mine, target, low, high, message, now(), now()))
    except sqlite3.IntegrityError:
        abort(409, description='You already have an invitation or partnership with this student. Check Invitations.')
    return jsonify(request=request_data(db.execute('SELECT * FROM partner_requests WHERE id=?', (cursor.lastrowid,)).fetchone())), 201


@partners.post('/partner-requests/<int:identifier>/respond')
@verified
def respond(identifier):
    action = body(('action',)).get('action')
    if action not in ('accept', 'decline'):
        abort(400, description='Choose accept or decline.')
    db = get_db()
    db.execute('BEGIN IMMEDIATE')
    row = db.execute('SELECT * FROM partner_requests WHERE id=? AND recipient_id=?', (identifier, current_user()['id'])).fetchone()
    if not row:
        db.rollback()
        abort(404, description='This incoming invitation is not available.')
    if row['status'] != 'pending':
        db.rollback()
        abort(409, description='This invitation has already been handled.')
    db.execute('UPDATE partner_requests SET status=?,updated_at=? WHERE id=?', ('accepted' if action == 'accept' else 'declined', now(), identifier))
    db.commit()
    return jsonify(request=request_data(db.execute('SELECT * FROM partner_requests WHERE id=?', (identifier,)).fetchone()))


@partners.delete('/partner-requests/<int:identifier>')
@verified
def cancel(identifier):
    db = get_db()
    with db:
        cursor = db.execute("UPDATE partner_requests SET status='canceled',updated_at=? WHERE id=? AND sender_id=? AND status='pending'", (now(), identifier, current_user()['id']))
    if cursor.rowcount != 1:
        abort(404, description='This outgoing invitation is not available.')
    return '', 204


@partners.get('/partners')
@verified
def list_partners():
    user_id = current_user()['id']
    rows = get_db().execute("SELECT * FROM partner_requests WHERE (sender_id=? OR recipient_id=?) AND status='accepted' ORDER BY id DESC", (user_id, user_id)).fetchall()
    return jsonify(partners=[request_data(row)['student'] for row in rows])


@partners.delete('/partners/<int:partner_id>')
@verified
def end_partnership(partner_id):
    mine = current_user()['id']
    low, high = sorted((mine, partner_id))
    db = get_db()
    db.execute('BEGIN IMMEDIATE')
    cursor = db.execute("UPDATE partner_requests SET status='canceled',updated_at=? WHERE pair_low=? AND pair_high=? AND status='accepted'", (now(), low, high))
    if cursor.rowcount != 1:
        db.rollback()
        abort(404, description='This partnership is not available.')
    db.execute("UPDATE shared_goals SET status='archived',updated_at=? WHERE ((creator_id=? AND partner_id=?) OR (creator_id=? AND partner_id=?)) AND status IN ('pending','active')", (now(), mine, partner_id, partner_id, mine))
    db.commit()
    return '', 204
