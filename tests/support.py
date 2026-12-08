from pathlib import Path
import re
import tempfile
import unittest
from src.app import create_app

PASSWORD = 'Synthetic-account-passphrase-42'


class StudentTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.messages = []
        self.config = {'TESTING': True, 'DATABASE': str(Path(self.temp.name)/'students.sqlite3'),
                       'SECRET_KEY': 'isolated-tests-only', 'VERIFY_COOLDOWN': 0,
                       'MAIL_MODE': 'preview', 'MAIL_PREVIEW_DIR': str(Path(self.temp.name)/'mail'),
                       'MAIL_SENDER': self.messages.append}
        self.app = create_app(self.config)

    def tearDown(self):
        self.temp.cleanup()

    def browser(self):
        client = self.app.test_client()
        client.csrf = client.get('/api/auth/session').json['csrf_token']
        return client

    def send(self, client, method, path, payload=None):
        response = client.open('/api'+path, method=method, json={} if payload is None else payload,
                               headers={'X-CSRF-Token': client.csrf})
        result = response.get_json(silent=True)
        if isinstance(result, dict) and result.get('csrf_token'):
            client.csrf = result['csrf_token']
        return response

    def code(self, email):
        message = next(message for message in reversed(self.messages) if message['To'] == email)
        return re.search(r'code is: (\d{8})', message.get_content())[1]

    def student(self, name='Alice', email='alice.demo@calstatela.edu', verify=True, discoverable=False):
        client = self.browser()
        result = self.send(client, 'POST', '/auth/register', {'display_name': name, 'email': email, 'password': PASSWORD})
        self.assertEqual(result.status_code, 201, result.json)
        identifier = result.json['user']['id']
        if verify:
            result = self.send(client, 'POST', '/auth/verify', {'code': self.code(email)})
            self.assertEqual(result.status_code, 200, result.json)
        if discoverable:
            response = self.send(client, 'PUT', '/profile', {'discoverable': True, 'interests': ['Strength'],
                'availability': [{'day': 0, 'start': '09:00', 'end': '10:00'}], 'fitness_goals': 'Build a consistent routine.'})
            self.assertEqual(response.status_code, 200, response.json)
        return client, identifier

    def workout(self, client, **changes):
        payload = {'workout_date': '2026-12-07', 'activity': 'Strength', 'duration_minutes': 30, 'notes': 'Synthetic private note'}
        payload.update(changes)
        response = self.send(client, 'POST', '/workouts', payload)
        self.assertEqual(response.status_code, 201, response.json)
        return response.json['workout']

    def connect_students(self, sender, target, recipient):
        response = self.send(sender, 'POST', '/partner-requests', {'recipient_id': target})
        self.assertEqual(response.status_code, 201, response.json)
        identifier = response.json['request']['id']
        self.assertEqual(self.send(recipient, 'POST', f'/partner-requests/{identifier}/respond', {'action': 'accept'}).status_code, 200)
        return identifier
