"""Private profiles, opt-in student discovery, and availability validation."""
import json
import re
from flask import Blueprint, abort, jsonify, request
from ..db import get_db, now
from ..security import current_user, verified
from ..validation import InvalidInput, body, text

profiles = Blueprint('profiles', __name__, url_prefix='/api')
ACTIVITIES = ('Walking', 'Running', 'Strength', 'Yoga', 'Cycling', 'Swimming', 'Sports', 'Other')
EXPERIENCE = ('beginner', 'intermediate', 'advanced')


def profile_data(row, private=False):
    result = {key: row[key] for key in ('user_id', 'display_name', 'program', 'bio', 'fitness_goals', 'experience')}
    result['id'] = result.pop('user_id')
    result['interests'] = json.loads(row['interests'])
    result['availability'] = json.loads(row['availability'])
    if private:
        result['discoverable'] = bool(row['discoverable'])
        result['email'] = current_user()['email']
    return result


def own_profile():
    return profile_data(get_db().execute('SELECT * FROM profiles WHERE user_id=?', (current_user()['id'],)).fetchone(), True)


def relationship(other_id):
    mine = current_user()['id']
    low, high = sorted((mine, other_id))
    row = get_db().execute("SELECT * FROM partner_requests WHERE pair_low=? AND pair_high=? AND status IN ('pending','accepted')", (low, high)).fetchone()
    if not row:
        return {'status': 'none', 'request_id': None}
    status = 'partner' if row['status'] == 'accepted' else ('outgoing' if row['sender_id'] == mine else 'incoming')
    return {'status': status, 'request_id': row['id']}


def availability(value):
    if not isinstance(value, list) or len(value) > 14:
        raise InvalidInput({'availability': 'Choose up to 14 weekly availability slots.'})
    cleaned = []
    for slot in value:
        if not isinstance(slot, dict) or set(slot) != {'day', 'start', 'end'}:
            raise InvalidInput({'availability': 'Each slot needs a day, start time, and end time.'})
        day, start, end = slot['day'], slot['start'], slot['end']
        if type(day) is not int or not 0 <= day <= 6 or any(not isinstance(t, str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', t) for t in (start, end)) or start >= end:
            raise InvalidInput({'availability': 'Choose a valid day and an end time later than its start time.'})
        if any(item['day'] == day and start < item['end'] and end > item['start'] for item in cleaned):
            raise InvalidInput({'availability': 'Availability slots on the same day must not overlap.'})
        cleaned.append({'day': day, 'start': start, 'end': end})
    return sorted(cleaned, key=lambda item: (item['day'], item['start']))


@profiles.get('/profile')
@verified
def get_profile():
    return jsonify(profile=own_profile(), activities=ACTIVITIES, timezone='America/Los_Angeles')


@profiles.put('/profile')
@verified
def save_profile():
    payload = body(('display_name', 'program', 'bio', 'fitness_goals', 'experience', 'interests', 'availability', 'discoverable'))
    previous = own_profile()
    previous.update(payload)
    name = text(previous['display_name'], 'display_name', 60, 1)
    program = text(previous['program'], 'program', 80)
    bio = text(previous['bio'], 'bio', 500)
    goals = text(previous['fitness_goals'], 'fitness_goals', 300)
    experience = previous['experience']
    if experience not in EXPERIENCE:
        raise InvalidInput({'experience': 'Choose beginner, intermediate, or advanced.'})
    interests = previous['interests']
    if not isinstance(interests, list) or len(interests) > 8 or any(not isinstance(item, str) or item not in ACTIVITIES for item in interests) or len(set(interests)) != len(interests):
        raise InvalidInput({'interests': 'Choose unique activities from the available list.'})
    slots = availability(previous['availability'])
    discoverable = previous['discoverable']
    if type(discoverable) is not bool:
        raise InvalidInput({'discoverable': 'Choose whether to appear in student search.'})
    if discoverable and (not slots or not interests):
        raise InvalidInput({'availability': 'Add availability and at least one activity before appearing in search.'})
    db = get_db()
    with db:
        db.execute('''UPDATE profiles SET display_name=?,program=?,bio=?,fitness_goals=?,experience=?,
            interests=?,availability=?,discoverable=?,updated_at=? WHERE user_id=?''',
                   (name, program, bio, goals, experience, json.dumps(interests), json.dumps(slots), int(discoverable), now(), current_user()['id']))
    return jsonify(profile=own_profile())


@profiles.get('/students')
@verified
def search_students():
    mine = current_user()['id']
    query = text(request.args.get('q', ''), 'q', 80).casefold()
    activity = request.args.get('activity', '')
    day = request.args.get('day', '')
    if activity and activity not in ACTIVITIES:
        raise InvalidInput({'activity': 'Choose an activity from the list.'})
    if day and day not in tuple(str(i) for i in range(7)):
        raise InvalidInput({'day': 'Choose a valid day.'})
    try:
        page = int(request.args.get('page', '1'))
        if not 1 <= page <= 10000:
            raise ValueError
    except (ValueError, TypeError):
        raise InvalidInput({'page': 'Choose a valid results page.'}) from None
    clauses = ['p.user_id != ?', 'p.discoverable=1', 'u.verified_at IS NOT NULL', 'instr(CASEFOLD(p.display_name),?)>0']
    parameters = [mine, query]
    if activity:
        clauses.append('EXISTS (SELECT 1 FROM json_each(p.interests) WHERE value=?)')
        parameters.append(activity)
    if day:
        clauses.append("EXISTS (SELECT 1 FROM json_each(p.availability) WHERE json_extract(value,'$.day')=?)")
        parameters.append(int(day))
    where = ' AND '.join(clauses)
    db = get_db()
    total = db.execute('SELECT count(*) FROM profiles p JOIN users u ON u.id=p.user_id WHERE '+where, parameters).fetchone()[0]
    rows = db.execute('SELECT p.* FROM profiles p JOIN users u ON u.id=p.user_id WHERE '+where+' ORDER BY CASEFOLD(p.display_name),p.user_id LIMIT 24 OFFSET ?', (*parameters, (page-1)*24)).fetchall()
    result = []
    for row in rows:
        student = profile_data(row)
        student['relationship'] = relationship(row['user_id'])
        result.append(student)
    return jsonify(students=result, total=total, page=page, page_size=24)


@profiles.get('/students/<int:student_id>')
@verified
def student_profile(student_id):
    row = get_db().execute('SELECT p.* FROM profiles p JOIN users u ON u.id=p.user_id WHERE p.user_id=? AND u.verified_at IS NOT NULL', (student_id,)).fetchone()
    relation = relationship(student_id)
    if not row or (not row['discoverable'] and relation['status'] not in ('partner', 'incoming', 'outgoing')):
        abort(404, description='This student profile is not available.')
    return jsonify(student={**profile_data(row), 'relationship': relation})
