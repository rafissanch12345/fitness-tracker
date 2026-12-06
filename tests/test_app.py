"""Meaningful API integration checks against isolated temporary SQLite files."""
from datetime import date
from pathlib import Path
import tempfile
import unittest
from src.app import create_app


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.temp.name) / 'tracker.sqlite3')
        self.config = {'TESTING': True, 'DATABASE': self.path, 'SECRET_KEY': 'isolated-test-secret'}
        self.app = create_app(self.config)
        self.client = self.app.test_client()
        self.client.get('/')
        with self.client.session_transaction() as session:
            self.headers = {'X-CSRF-Token': session['csrf_token']}

    def tearDown(self):
        self.temp.cleanup()

    def send(self, method, path, data):
        return self.client.open(path, method=method, json=data, headers=self.headers)

    def workout(self, **changes):
        payload = {'workout_date': '2026-12-02', 'activity': 'Walking', 'duration_minutes': 30, 'notes': 'Synthetic test record'}
        payload.update(changes)
        response = self.send('POST', '/api/workouts', payload)
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()['workout']

    def test_create_and_persist_after_restart(self):
        record = self.workout()
        restarted = create_app(self.config).test_client()
        records = restarted.get('/api/workouts').get_json()['workouts']
        self.assertEqual(records, [record])

    def test_validation_rejects_bad_workouts_without_writes(self):
        for field, value in [('activity', '  '), ('activity', 'x'*81), ('duration_minutes', 0), ('duration_minutes', 1441), ('duration_minutes', 2.5), ('duration_minutes', True), ('workout_date', '2026-02-30'), ('workout_date', '20261201'), ('notes', 'x'*1001)]:
            with self.subTest(field=field, value=str(value)[:20]):
                payload = {'workout_date': '2026-12-02', 'activity': 'Yoga', 'duration_minutes': 20}
                payload[field] = value
                result = self.send('POST', '/api/workouts', payload)
                self.assertEqual(result.status_code, 400)
                self.assertIn(field, result.get_json()['error']['fields'])
        self.assertEqual(self.client.get('/api/workouts').get_json()['workouts'], [])

    def test_inclusive_filters_order_and_unicode_casefold(self):
        first = self.workout(workout_date='2026-12-01', activity='YOGA')
        second = self.workout(workout_date='2026-12-01', activity='Yoga')
        self.workout(workout_date='2026-12-02', activity='Running')
        result = self.client.get('/api/workouts?start=2026-12-01&end=2026-12-01&activity=yoga').get_json()['workouts']
        self.assertEqual([r['id'] for r in result], [second['id'], first['id']])
        self.assertEqual(self.client.get('/api/workouts?start=2026-12-03&end=2026-12-01').status_code, 400)
        self.workout(activity='Straße')
        self.assertEqual(len(self.client.get('/api/workouts?activity=STRASSE').get_json()['workouts']), 1)

    def test_patch_preserves_fields_and_refreshes_summary(self):
        record = self.workout()
        result = self.send('PATCH', f"/api/workouts/{record['id']}", {'duration_minutes': 45}).get_json()['workout']
        self.assertEqual(result['notes'], record['notes'])
        self.assertEqual(self.client.get('/api/summary?week=2026-12-01').get_json()['minutes'], 45)
        self.assertEqual(self.send('PATCH', f"/api/workouts/{record['id']}", {}).status_code, 400)

    def test_delete_removes_record_and_updates_summary(self):
        record = self.workout()
        result = self.send('DELETE', f"/api/workouts/{record['id']}", {})
        self.assertEqual(result.status_code, 204)
        self.assertEqual(self.client.get('/api/summary?week=2026-12-01').get_json()['count'], 0)
        self.assertEqual(self.send('DELETE', f"/api/workouts/{record['id']}", {}).status_code, 404)

    def test_week_boundaries_goal_progress_and_isolation(self):
        self.workout(workout_date='2026-11-30', duration_minutes=30)
        self.workout(workout_date='2026-12-06', duration_minutes=60)
        self.workout(workout_date='2026-12-07', duration_minutes=50)
        self.assertEqual(self.send('PUT', '/api/goals/2026-12-02', {'target_minutes': 60}).status_code, 201)
        report = self.client.get('/api/summary?week=2026-12-06').get_json()
        self.assertEqual((report['week_start'], report['minutes'], report['count'], report['progress_percent'], report['active_days']), ('2026-11-30', 90, 2, 150.0, 2))
        self.assertEqual(report['days'][6]['minutes'], 60)
        following = self.client.get('/api/summary?week=2026-12-07').get_json()
        self.assertEqual(following['minutes'], 50)
        self.assertIsNone(following['target_minutes'])
        self.assertEqual(self.send('PUT', '/api/goals/2026-11-30', {'target_minutes': 90}).status_code, 200)
        self.assertEqual(self.client.get('/api/summary?week=2026-11-30').get_json()['progress_percent'], 100.0)

    def test_empty_week_has_zero_totals_and_no_goal(self):
        report = self.client.get('/api/summary?week=2026-12-02').get_json()
        self.assertEqual((report['minutes'], report['count'], report['active_days']), (0, 0, 0))
        self.assertIsNone(report['progress_percent'])
        self.assertEqual(len(report['days']), 7)

    def test_goals_reject_invalid_targets_and_dates(self):
        for target in [0, -1, 10081, 1.5, True, '150', None]:
            self.assertEqual(self.send('PUT', '/api/goals/2026-12-02', {'target_minutes': target}).status_code, 400)
        self.assertEqual(self.send('PUT', '/api/goals/not-a-date', {'target_minutes': 150}).status_code, 400)

    def test_csrf_origin_host_and_content_type_protection(self):
        self.assertEqual(self.client.post('/api/workouts', json={}).status_code, 403)
        self.assertEqual(self.client.post('/api/workouts', json={}, headers={**self.headers, 'Origin': 'https://elsewhere.example'}).status_code, 403)
        self.assertEqual(self.client.post('/api/workouts', data='{}', headers=self.headers).status_code, 415)
        self.assertEqual(self.client.get('/', headers={'Host': 'elsewhere.example'}).status_code, 400)

    def test_injection_is_data_and_unknown_fields_are_rejected(self):
        self.workout(activity="Walk'; DROP TABLE workouts; --", notes='<script>alert(1)</script>')
        self.assertEqual(len(self.client.get('/api/workouts').get_json()['workouts']), 1)
        self.assertEqual(self.send('POST', '/api/workouts', {'unexpected': 1}).status_code, 400)
        self.assertEqual(self.send('POST', '/api/workouts', []).status_code, 400)

    def test_missing_record_and_response_headers(self):
        self.assertEqual(self.send('PATCH', '/api/workouts/999', {'notes': 'none'}).status_code, 404)
        response = self.client.get('/')
        self.assertIn("frame-ancestors 'none'", response.headers['Content-Security-Policy'])
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
        self.assertEqual(self.client.get('/health').get_json()['status'], 'ok')


if __name__ == '__main__':
    unittest.main(verbosity=2)
