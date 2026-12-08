"""Private workout routines and logged sessions, scoped to the authenticated owner."""
from flask import Blueprint, abort, jsonify, request
from ..db import get_db, now
from ..security import current_user, verified
from ..validation import InvalidInput, body, calendar_date, integer, text

workouts = Blueprint('workouts', __name__, url_prefix='/api')


def owned(table, identifier):
    if table not in ('workouts', 'routines'):
        raise ValueError('Unsupported resource')
    row = get_db().execute(f'SELECT * FROM {table} WHERE id=? AND user_id=?', (identifier, current_user()['id'])).fetchone()
    if not row:
        abort(404, description='This record is not available.')
    return dict(row)


def clean_workout(payload, previous=None):
    values = dict(previous or {})
    values.update(payload)
    errors, cleaned = {}, {}
    for field in ('workout_date', 'activity', 'duration_minutes', 'notes'):
        try:
            if field == 'workout_date':
                cleaned[field] = calendar_date(values.get(field), field).isoformat()
            elif field == 'duration_minutes':
                cleaned[field] = integer(values.get(field), field, 1440)
            else:
                cleaned[field] = text(values.get(field, ''), field, 80 if field == 'activity' else 1000, 1 if field == 'activity' else 0)
        except InvalidInput as error:
            errors.update(error.fields)
    if errors:
        raise InvalidInput(errors)
    routine_id = values.get('routine_id')
    if routine_id is not None:
        integer(routine_id, 'routine_id', 2**63-1)
        routine = owned('routines', routine_id)
        routine_name = routine['name']
    else:
        routine_name = previous.get('routine_name', '') if previous and 'routine_id' not in payload else ''
    cleaned.update(routine_id=routine_id, routine_name=routine_name)
    return cleaned


@workouts.get('/workouts')
@verified
def list_workouts():
    clauses, params = ['user_id=?'], [current_user()['id']]
    dates = {}
    for key, operator in [('start', '>='), ('end', '<=')]:
        if request.args.get(key):
            dates[key] = calendar_date(request.args[key], key).isoformat()
            clauses.append(f'workout_date {operator} ?')
            params.append(dates[key])
    if dates.get('start', '') > dates.get('end', '9999-12-31'):
        raise InvalidInput({'start': 'The start date must be on or before the end date.'})
    if request.args.get('activity', '').strip():
        clauses.append('CASEFOLD(activity)=?')
        params.append(text(request.args['activity'], 'activity', 80).casefold())
    rows = get_db().execute('SELECT * FROM workouts WHERE '+' AND '.join(clauses)+' ORDER BY workout_date DESC,id DESC', params).fetchall()
    return jsonify(workouts=[dict(row) for row in rows])


@workouts.post('/workouts')
@verified
def create_workout():
    values = clean_workout(body(('workout_date', 'activity', 'duration_minutes', 'notes', 'routine_id')))
    db = get_db()
    with db:
        cursor = db.execute('''INSERT INTO workouts(workout_date,activity,duration_minutes,notes,routine_id,routine_name,user_id,created_at,updated_at)
            VALUES (?,?,?,?,?,?,?,?,?)''', (*values.values(), current_user()['id'], now(), now()))
    return jsonify(workout=owned('workouts', cursor.lastrowid)), 201


@workouts.patch('/workouts/<int:identifier>')
@verified
def update_workout(identifier):
    previous = owned('workouts', identifier)
    payload = body(('workout_date', 'activity', 'duration_minutes', 'notes', 'routine_id'))
    if not payload:
        raise InvalidInput({'form': 'Provide at least one field to update.'})
    values = clean_workout(payload, previous)
    db = get_db()
    with db:
        db.execute('''UPDATE workouts SET workout_date=?,activity=?,duration_minutes=?,notes=?,routine_id=?,routine_name=?,updated_at=?
            WHERE id=? AND user_id=?''', (*values.values(), now(), identifier, current_user()['id']))
    return jsonify(workout=owned('workouts', identifier))


@workouts.delete('/workouts/<int:identifier>')
@verified
def delete_workout(identifier):
    owned('workouts', identifier)
    db = get_db()
    with db:
        db.execute('DELETE FROM workouts WHERE id=? AND user_id=?', (identifier, current_user()['id']))
    return '', 204


@workouts.get('/routines')
@verified
def list_routines():
    rows = get_db().execute('SELECT * FROM routines WHERE user_id=? ORDER BY updated_at DESC,id DESC', (current_user()['id'],)).fetchall()
    return jsonify(routines=[dict(row) for row in rows])


def clean_routine(payload, previous=None):
    values = dict(previous or {})
    values.update(payload)
    return {'name': text(values.get('name'), 'name', 80, 1),
            'activity': text(values.get('activity'), 'activity', 80, 1),
            'duration_minutes': integer(values.get('duration_minutes'), 'duration_minutes', 1440),
            'instructions': text(values.get('instructions', ''), 'instructions', 2000)}


@workouts.post('/routines')
@verified
def create_routine():
    values = clean_routine(body(('name', 'activity', 'duration_minutes', 'instructions')))
    db = get_db()
    with db:
        cursor = db.execute('''INSERT INTO routines(name,activity,duration_minutes,instructions,user_id,created_at,updated_at)
            VALUES (?,?,?,?,?,?,?)''', (*values.values(), current_user()['id'], now(), now()))
    return jsonify(routine=owned('routines', cursor.lastrowid)), 201


@workouts.patch('/routines/<int:identifier>')
@verified
def update_routine(identifier):
    previous = owned('routines', identifier)
    payload = body(('name', 'activity', 'duration_minutes', 'instructions'))
    if not payload:
        raise InvalidInput({'form': 'Provide at least one field to update.'})
    values = clean_routine(payload, previous)
    db = get_db()
    with db:
        db.execute('UPDATE routines SET name=?,activity=?,duration_minutes=?,instructions=?,updated_at=? WHERE id=? AND user_id=?', (*values.values(), now(), identifier, current_user()['id']))
    return jsonify(routine=owned('routines', identifier))


@workouts.delete('/routines/<int:identifier>')
@verified
def delete_routine(identifier):
    owned('routines', identifier)
    db = get_db()
    with db:
        db.execute('DELETE FROM routines WHERE id=? AND user_id=?', (identifier, current_user()['id']))
    return '', 204
