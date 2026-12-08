"""SQLite storage and an owner-safe migration from the single-user edition."""
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
 verified_at TEXT, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS profiles (
 user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
 display_name TEXT NOT NULL, program TEXT NOT NULL DEFAULT '', bio TEXT NOT NULL DEFAULT '',
 fitness_goals TEXT NOT NULL DEFAULT '', experience TEXT NOT NULL DEFAULT 'beginner',
 interests TEXT NOT NULL DEFAULT '[]', availability TEXT NOT NULL DEFAULT '[]',
 discoverable INTEGER NOT NULL DEFAULT 0 CHECK(discoverable IN (0,1)), updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS auth_sessions (
 token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS verification_challenges (
 user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
 code_hash TEXT NOT NULL, expires_at INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
 sent_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS rate_limits (
 key TEXT PRIMARY KEY, count INTEGER NOT NULL, resets_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS partner_requests (
 id INTEGER PRIMARY KEY, sender_id INTEGER NOT NULL REFERENCES users(id),
 recipient_id INTEGER NOT NULL REFERENCES users(id),
 pair_low INTEGER NOT NULL REFERENCES users(id), pair_high INTEGER NOT NULL REFERENCES users(id),
 status TEXT NOT NULL CHECK(status IN ('pending','accepted','declined','canceled')),
 message TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 CHECK(sender_id != recipient_id), CHECK(pair_low < pair_high)
);
CREATE UNIQUE INDEX IF NOT EXISTS active_partner_pair ON partner_requests(pair_low,pair_high)
 WHERE status IN ('pending','accepted');
CREATE TABLE IF NOT EXISTS routines (
 id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), name TEXT NOT NULL,
 activity TEXT NOT NULL, duration_minutes INTEGER NOT NULL CHECK(typeof(duration_minutes)='integer' AND duration_minutes BETWEEN 1 AND 1440),
 instructions TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS workouts (
 id INTEGER PRIMARY KEY, workout_date TEXT NOT NULL, activity TEXT NOT NULL,
 duration_minutes INTEGER NOT NULL CHECK(typeof(duration_minutes)='integer' AND duration_minutes BETWEEN 1 AND 1440),
 notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 user_id INTEGER REFERENCES users(id), routine_id INTEGER REFERENCES routines(id) ON DELETE SET NULL,
 routine_name TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS workouts_owner_date ON workouts(user_id,workout_date);
CREATE TABLE IF NOT EXISTS weekly_goals (
 user_id INTEGER NOT NULL REFERENCES users(id), week_start TEXT NOT NULL,
 target_minutes INTEGER NOT NULL CHECK(typeof(target_minutes)='integer' AND target_minutes BETWEEN 1 AND 10080),
 updated_at TEXT NOT NULL, PRIMARY KEY(user_id,week_start)
);
CREATE TABLE IF NOT EXISTS shared_goals (
 id INTEGER PRIMARY KEY, creator_id INTEGER NOT NULL REFERENCES users(id),
 partner_id INTEGER NOT NULL REFERENCES users(id), title TEXT NOT NULL, week_start TEXT NOT NULL,
 target_minutes INTEGER NOT NULL CHECK(typeof(target_minutes)='integer' AND target_minutes BETWEEN 1 AND 20160),
 status TEXT NOT NULL CHECK(status IN ('pending','active','declined','archived')),
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL, CHECK(creator_id != partner_id)
);
"""


def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.create_function('CASEFOLD', 1, lambda value: (value or '').casefold())
    return db


def get_db():
    if 'db' not in g:
        g.db = connect(current_app.config['DATABASE'])
    return g.db


def close_db(_error=None):
    db = g.pop('db', None)
    if db:
        db.close()


def initialize(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as db:
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if version not in (0, 1, 2):
            raise RuntimeError('Unsupported database version. Preserve a backup before upgrading.')
        if version == 1:
            # Old records have no reliable owner. Keep them unclaimed and inaccessible to accounts.
            backup = Path(str(path) + '.before-student-accounts.bak')
            if backup.exists():
                raise RuntimeError('Migration backup already exists. Review the database before retrying migration.')
            with closing(sqlite3.connect(backup)) as destination:
                db.backup(destination)
            backup.chmod(0o600)
            db.executescript('''
                BEGIN IMMEDIATE;
                ALTER TABLE workouts ADD COLUMN user_id INTEGER REFERENCES users(id);
                ALTER TABLE workouts ADD COLUMN routine_id INTEGER REFERENCES routines(id) ON DELETE SET NULL;
                ALTER TABLE workouts ADD COLUMN routine_name TEXT NOT NULL DEFAULT '';
                ALTER TABLE weekly_goals RENAME TO legacy_weekly_goals;
            ''' + SCHEMA + '\nPRAGMA user_version=2;\nCOMMIT;')
        else:
            db.executescript('BEGIN IMMEDIATE;\n' + SCHEMA + '\nPRAGMA user_version=2;\nCOMMIT;')


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')
