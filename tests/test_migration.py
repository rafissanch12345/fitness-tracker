from contextlib import closing
from pathlib import Path
import sqlite3
from src.app import create_app
from tests.support import StudentTestCase


class MigrationTests(StudentTestCase):
    def setUp(self):
        super().setUp()
        self.legacy=Path(self.temp.name)/'old.sqlite3'
        with closing(sqlite3.connect(self.legacy)) as db:
            db.executescript('''CREATE TABLE workouts(id INTEGER PRIMARY KEY,workout_date TEXT NOT NULL,activity TEXT NOT NULL,duration_minutes INTEGER NOT NULL,notes TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
            CREATE TABLE weekly_goals(week_start TEXT PRIMARY KEY,target_minutes INTEGER NOT NULL,updated_at TEXT NOT NULL);
            INSERT INTO workouts VALUES(1,'2026-12-07','Running',30,'Unclaimed old note','stamp','stamp');
            INSERT INTO weekly_goals VALUES('2026-12-07',100,'stamp');
            PRAGMA user_version=1;''')
        self.config['DATABASE']=str(self.legacy)
        self.app=create_app(self.config)

    def test_backup_preserved_and_records_not_given_to_first_account(self):
        client,uid=self.student()
        self.assertEqual(client.get('/api/workouts').json['workouts'],[])
        backup=Path(str(self.legacy)+'.before-student-accounts.bak')
        self.assertTrue(backup.exists());self.assertEqual(backup.stat().st_mode & 0o777,0o600)
        with closing(sqlite3.connect(backup)) as db:
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT notes FROM workouts').fetchone()[0],'Unclaimed old note')
        runner=self.app.test_cli_runner()
        self.assertIn('unclaimed_workouts',runner.invoke(args=['legacy-status']).output)
        args=['claim-legacy','--email','alice.demo@calstatela.edu']
        self.assertNotEqual(runner.invoke(args=args).exit_code,0)
        self.assertEqual(client.get('/api/workouts').json['workouts'],[])
        result=runner.invoke(args=args+['--yes']);self.assertEqual(result.exit_code,0,result.output)
        self.assertEqual(client.get('/api/workouts').json['workouts'][0]['user_id'],uid)
        self.assertEqual(client.get('/api/summary?week=2026-12-07').json['target_minutes'],100)
        self.assertTrue(backup.exists())

    def test_conflicting_goal_aborts_import_without_losing_any_records(self):
        client,uid=self.student()
        self.send(client,'PUT','/goals/2026-12-07',{'target_minutes':80})
        result=self.app.test_cli_runner().invoke(args=['claim-legacy','--email','alice.demo@calstatela.edu','--yes'])
        self.assertNotEqual(result.exit_code,0)
        self.assertIn('conflict',result.output)
        self.assertEqual(client.get('/api/workouts').json['workouts'],[])
        with closing(sqlite3.connect(self.legacy)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM legacy_weekly_goals').fetchone()[0],1)
            self.assertIsNone(db.execute('SELECT user_id FROM workouts').fetchone()[0])
        self.assertEqual(client.get('/api/summary?week=2026-12-07').json['target_minutes'],80)
