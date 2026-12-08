"""Personal weekly targets and mutually accepted partner goals."""
from datetime import date, timedelta
from flask import Blueprint, abort, jsonify, request
from ..db import get_db, now
from ..security import current_user, throttle, verified
from ..validation import body, calendar_date, integer, monday, text
from .partners import accepted_partner

goals = Blueprint('goals', __name__, url_prefix='/api')


def total_minutes(user_id, start):
    end = (date.fromisoformat(start)+timedelta(days=7)).isoformat()
    return get_db().execute('SELECT coalesce(sum(duration_minutes),0) FROM workouts WHERE user_id=? AND workout_date>=? AND workout_date<?', (user_id, start, end)).fetchone()[0]


@goals.get('/summary')
@verified
def summary():
    start = monday(calendar_date(request.args.get('week', date.today().isoformat()), 'week'))
    end = start+timedelta(days=7)
    user_id = current_user()['id']
    db = get_db()
    rows = db.execute('SELECT workout_date,duration_minutes FROM workouts WHERE user_id=? AND workout_date>=? AND workout_date<?', (user_id, start.isoformat(), end.isoformat())).fetchall()
    goal = db.execute('SELECT target_minutes FROM weekly_goals WHERE user_id=? AND week_start=?', (user_id, start.isoformat())).fetchone()
    total = sum(row['duration_minutes'] for row in rows)
    target = goal['target_minutes'] if goal else None
    days = [{'date': (start+timedelta(days=i)).isoformat(), 'minutes': 0} for i in range(7)]
    for row in rows:
        days[(date.fromisoformat(row['workout_date'])-start).days]['minutes'] += row['duration_minutes']
    return jsonify(week_start=start.isoformat(), minutes=total, count=len(rows), target_minutes=target,
                   progress_percent=round(100*total/target, 1) if target else None,
                   active_days=sum(day['minutes'] > 0 for day in days), days=days)


@goals.put('/goals/<week>')
@verified
def save_personal_goal(week):
    start = monday(calendar_date(week, 'week')).isoformat()
    target = integer(body(('target_minutes',)).get('target_minutes'), 'target_minutes', 10080)
    user_id = current_user()['id']
    db = get_db()
    exists = db.execute('SELECT 1 FROM weekly_goals WHERE user_id=? AND week_start=?', (user_id, start)).fetchone()
    with db:
        db.execute('''INSERT INTO weekly_goals VALUES (?,?,?,?) ON CONFLICT(user_id,week_start)
            DO UPDATE SET target_minutes=excluded.target_minutes,updated_at=excluded.updated_at''', (user_id, start, target, now()))
    return jsonify(week_start=start, target_minutes=target), 200 if exists else 201


def shared(identifier):
    user_id = current_user()['id']
    row = get_db().execute('SELECT * FROM shared_goals WHERE id=? AND (creator_id=? OR partner_id=?)', (identifier, user_id, user_id)).fetchone()
    if not row:
        abort(404, description='This shared goal is not available.')
    return row


def shared_data(row):
    mine = current_user()['id']
    other_id = row['partner_id'] if row['creator_id'] == mine else row['creator_id']
    other = get_db().execute('SELECT display_name FROM profiles WHERE user_id=?', (other_id,)).fetchone()
    result = {'id': row['id'], 'title': row['title'], 'week_start': row['week_start'],
              'target_minutes': row['target_minutes'], 'status': row['status'],
              'created_by_me': row['creator_id'] == mine,
              'partner': {'id': other_id, 'display_name': other['display_name']},
              'my_minutes': None, 'partner_minutes': None, 'minutes': None, 'progress_percent': None}
    if row['status'] == 'active':
        mine_minutes = total_minutes(mine, row['week_start'])
        other_minutes = total_minutes(other_id, row['week_start'])
        result.update(my_minutes=mine_minutes, partner_minutes=other_minutes,
                      minutes=mine_minutes+other_minutes,
                      progress_percent=round(100*(mine_minutes+other_minutes)/row['target_minutes'], 1))
    return result


@goals.get('/shared-goals')
@verified
def list_shared():
    mine = current_user()['id']
    rows = get_db().execute('SELECT * FROM shared_goals WHERE creator_id=? OR partner_id=? ORDER BY updated_at DESC,id DESC', (mine, mine)).fetchall()
    return jsonify(goals=[shared_data(row) for row in rows])


@goals.get('/shared-goals/<int:identifier>')
@verified
def get_shared(identifier):
    return jsonify(goal=shared_data(shared(identifier)))


@goals.post('/shared-goals')
@verified
def propose_shared():
    mine = current_user()['id']
    payload = body(('partner_id', 'title', 'week', 'target_minutes'))
    partner_id = integer(payload.get('partner_id'), 'partner_id', 2**63-1)
    title = text(payload.get('title'), 'title', 80, 1)
    start = monday(calendar_date(payload.get('week'), 'week')).isoformat()
    target = integer(payload.get('target_minutes'), 'target_minutes', 20160)
    if mine == partner_id or not accepted_partner(mine, partner_id):
        abort(403, description='Choose an accepted partner before proposing a shared goal.')
    throttle('shared-goal:'+str(mine), 20, 3600)
    db = get_db()
    with db:
        cursor = db.execute("INSERT INTO shared_goals(creator_id,partner_id,title,week_start,target_minutes,status,created_at,updated_at) VALUES (?,?,?,?,?,'pending',?,?)", (mine, partner_id, title, start, target, now(), now()))
    return jsonify(goal=shared_data(shared(cursor.lastrowid))), 201


@goals.post('/shared-goals/<int:identifier>/respond')
@verified
def respond_shared(identifier):
    action = body(('action',)).get('action')
    if action not in ('accept', 'decline', 'archive'):
        abort(400, description='Choose accept, decline, or archive.')
    db = get_db()
    db.execute('BEGIN IMMEDIATE')
    row = shared(identifier)
    mine = current_user()['id']
    if action in ('accept', 'decline'):
        if row['partner_id'] != mine:
            db.rollback()
            abort(403, description='Only the invited partner can accept or decline this goal.')
        if row['status'] != 'pending':
            db.rollback()
            abort(409, description='This proposal has already been handled.')
        if not accepted_partner(row['creator_id'], row['partner_id']):
            db.rollback()
            abort(409, description='This partnership is no longer active.')
        status = 'active' if action == 'accept' else 'declined'
    else:
        if row['status'] not in ('pending', 'active'):
            db.rollback()
            abort(409, description='This goal is already inactive.')
        status = 'archived'
    db.execute('UPDATE shared_goals SET status=?,updated_at=? WHERE id=?', (status, now(), identifier))
    db.commit()
    return jsonify(goal=shared_data(shared(identifier)))
