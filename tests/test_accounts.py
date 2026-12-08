from contextlib import closing
from pathlib import Path
import json
import re
import sqlite3
import time
from unittest.mock import patch
from tests.support import PASSWORD, StudentTestCase


class AccountTests(StudentTestCase):
    def test_school_domain_and_password_rules(self):
        client = self.browser()
        for email, password in [('student@gmail.com', PASSWORD), ('student@calstatela.edu.evil.example', PASSWORD), ('student@sub.calstatela.edu', PASSWORD), ('student@calstatela.edu', 'short')]:
            response = self.send(client, 'POST', '/auth/register', {'email': email, 'password': password, 'display_name': 'Student'})
            self.assertEqual(response.status_code, 400)
        self.assertEqual(self.messages, [])

    def test_verification_required_and_code_not_returned(self):
        client, _ = self.student(verify=False)
        self.assertNotIn(self.code('alice.demo@calstatela.edu'), json.dumps(client.get('/api/auth/session').json))
        for path in ['/api/profile', '/api/students', '/api/partners', '/api/workouts', '/api/routines', '/api/shared-goals', '/api/summary']:
            self.assertEqual(client.get(path).status_code, 401)
        response = self.send(client, 'POST', '/auth/verify', {'code': self.code('alice.demo@calstatela.edu')})
        self.assertTrue(response.json['user']['verified'])
        self.assertEqual(client.get('/api/profile').status_code, 200)
        self.assertEqual(self.send(client, 'POST', '/auth/verify', {'code': self.code('alice.demo@calstatela.edu')}).status_code, 401)

    def test_codes_are_bound_expire_and_have_attempt_limit(self):
        alice, aid = self.student(verify=False)
        bob, _ = self.student('Bob', 'bob.demo@calstatela.edu', verify=False)
        wrong = self.code('bob.demo@calstatela.edu')
        for _ in range(5):
            self.assertEqual(self.send(alice, 'POST', '/auth/verify', {'code': wrong}).status_code, 400)
        self.assertEqual(self.send(alice, 'POST', '/auth/verify', {'code': self.code('alice.demo@calstatela.edu')}).status_code, 429)
        with closing(sqlite3.connect(self.config['DATABASE'])) as db:
            db.execute('UPDATE verification_challenges SET expires_at=1 WHERE user_id=?', (aid,))
            db.commit()
        self.assertEqual(self.send(alice, 'POST', '/auth/verify', {'code': wrong}).status_code, 400)
        self.assertFalse(alice.get('/api/auth/session').json['user']['verified'])

    def test_resend_invalidates_old_code_and_enforces_cooldown(self):
        client, _ = self.student(verify=False)
        old = self.code('alice.demo@calstatela.edu')
        self.assertEqual(self.send(client, 'POST', '/auth/resend').status_code, 200)
        self.assertEqual(self.send(client, 'POST', '/auth/verify', {'code': old}).status_code, 400)
        self.app.config['VERIFY_COOLDOWN'] = 60
        self.assertEqual(self.send(client, 'POST', '/auth/resend').status_code, 429)
        self.assertEqual(self.send(client, 'POST', '/auth/verify', {'code': self.code('alice.demo@calstatela.edu')}).status_code, 200)

    def test_password_hash_login_logout_and_expired_session(self):
        client, uid = self.student()
        with closing(sqlite3.connect(self.config['DATABASE'])) as db:
            hashed = db.execute('SELECT password_hash FROM users WHERE id=?', (uid,)).fetchone()[0]
        self.assertNotEqual(hashed, PASSWORD)
        self.assertTrue(hashed.startswith('scrypt:'))
        cookie = client.get_cookie('session')
        self.assertEqual(self.send(client, 'POST', '/auth/logout').status_code, 200)
        attacker = self.browser()
        attacker.set_cookie('session', cookie.value)
        self.assertEqual(attacker.get('/api/workouts').status_code, 401)
        self.assertEqual(self.send(client, 'POST', '/auth/login', {'email': 'alice.demo@calstatela.edu', 'password': 'wrong'}).status_code, 401)
        self.assertEqual(self.send(client, 'POST', '/auth/login', {'email': 'alice.demo@calstatela.edu', 'password': PASSWORD}).status_code, 200)
        with closing(sqlite3.connect(self.config['DATABASE'])) as db:
            db.execute('UPDATE auth_sessions SET expires_at=1')
            db.commit()
        self.assertEqual(client.get('/api/profile').status_code, 401)

    def test_local_preview_mail_is_private_and_has_no_http_inbox(self):
        self.app.config['MAIL_SENDER'] = None
        client = self.browser()
        response = self.send(client, 'POST', '/auth/register', {'display_name': 'Local demo', 'email': 'preview.demo@calstatela.edu', 'password': PASSWORD})
        self.assertEqual(response.json['delivery'], 'preview')
        files = list(Path(self.config['MAIL_PREVIEW_DIR']).glob('*.eml'))
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].stat().st_mode & 0o777, 0o600)
        code = re.search(r'code is: (\d{8})', files[0].read_text())[1]
        self.assertNotIn(code, response.get_data(as_text=True))
        self.assertEqual(client.get('/mail-preview/'+files[0].name).status_code, 404)
        result = self.app.test_cli_runner().invoke(args=['mail-preview', '--email', 'preview.demo@calstatela.edu'])
        self.assertIn(code, result.output)

    def test_delivery_failure_does_not_verify_or_expose_a_code(self):
        self.app.config['MAIL_SENDER'] = lambda message: (_ for _ in ()).throw(OSError('synthetic delivery error'))
        client = self.browser()
        response = self.send(client, 'POST', '/auth/register', {'display_name': 'Test', 'email': 'unavailable.demo@calstatela.edu', 'password': PASSWORD})
        self.assertEqual(response.json['delivery'], 'unavailable')
        self.assertFalse(response.json['user']['verified'])
        self.assertEqual(client.get('/api/workouts').status_code, 401)

    def test_csrf_origin_host_json_and_duplicate_registration(self):
        client, _ = self.student()
        self.assertEqual(client.post('/api/workouts', json={}).status_code, 403)
        self.assertEqual(client.post('/api/workouts', json={}, headers={'X-CSRF-Token': client.csrf, 'Origin': 'https://elsewhere.example'}).status_code, 403)
        self.assertEqual(client.post('/api/workouts', data='{}', headers={'X-CSRF-Token': client.csrf}).status_code, 415)
        self.assertEqual(client.get('/', headers={'Host': 'elsewhere.example'}).status_code, 400)
        second = self.browser()
        self.assertEqual(self.send(second, 'POST', '/auth/register', {'display_name': 'Duplicate', 'email': 'alice.demo@calstatela.edu', 'password': PASSWORD}).status_code, 409)

    def test_switching_to_pending_account_revokes_previous_session(self):
        client,_=self.student()
        copied=client.get_cookie('session')
        response=self.send(client,'POST','/auth/register',{'display_name':'Second','email':'second.demo@calstatela.edu','password':PASSWORD})
        self.assertEqual(response.status_code,201)
        attacker=self.browser();attacker.set_cookie('session',copied.value)
        self.assertEqual(attacker.get('/api/profile').status_code,401)

    def test_smtp_uses_tls_and_never_falls_back_to_preview(self):
        from src.mail import deliver_verification
        self.app.config.update(MAIL_SENDER=None,MAIL_MODE='smtp',SMTP_HOST='smtp.example.test',SMTP_USERNAME='synthetic',SMTP_PASSWORD='synthetic-only')
        with self.app.app_context(), patch('src.mail.smtplib.SMTP') as smtp:
            self.assertEqual(deliver_verification('demo@calstatela.edu','12345678'),'smtp')
            connection=smtp.return_value.__enter__.return_value
            connection.starttls.assert_called_once()
            connection.login.assert_called_once_with('synthetic','synthetic-only')
            connection.send_message.assert_called_once()
        self.assertFalse(Path(self.config['MAIL_PREVIEW_DIR']).exists())

    def test_login_rate_limit_and_security_headers(self):
        client=self.browser()
        for _ in range(15):
            self.assertEqual(self.send(client,'POST','/auth/login',{'email':'missing@calstatela.edu','password':'wrong'}).status_code,401)
        self.assertEqual(self.send(client,'POST','/auth/login',{'email':'missing@calstatela.edu','password':'wrong'}).status_code,429)
        response=client.get('/')
        self.assertIn("default-src 'self'",response.headers['Content-Security-Policy'])
        self.assertEqual(response.headers['Cache-Control'],'no-store')
