from contextlib import contextmanager
import json
import sqlite3

from .values import Refusal, wire


SCHEMA = '''
CREATE TABLE IF NOT EXISTS motions (
    step INTEGER PRIMARY KEY, glass TEXT NOT NULL, action TEXT NOT NULL, name TEXT NOT NULL,
    body TEXT NOT NULL, UNIQUE(glass, action, name)
);
CREATE INDEX IF NOT EXISTS motion_range ON motions(glass, action, step);
'''


class Journal:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=5.0, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        try:
            self.db.execute('PRAGMA synchronous = NORMAL')
            if self.db.execute('PRAGMA user_version').fetchone()[0] == 0:
                self.db.execute('PRAGMA journal_mode = WAL')
                self.db.executescript('BEGIN IMMEDIATE; ' + SCHEMA + ' PRAGMA user_version = 1; COMMIT;')
        except BaseException:
            self.db.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.db.close()

    @contextmanager
    def scope(self, writing):
        self.db.execute('BEGIN IMMEDIATE' if writing else 'BEGIN')
        try:
            yield
        except BaseException:
            self.db.rollback()
            raise
        else:
            self.db.commit()

    def add(self, glass, action, name, body):
        old = self.one(glass, action, name)
        if old is not None:
            if old['body'] != body:
                raise Refusal('conflict', f'{action} {name} already records different work')
            return old
        insert = self.db.execute('INSERT INTO motions(glass,action,name,body) VALUES (?,?,?,?)',
                                 (glass, action, name, wire(body)))
        return {'step': insert.lastrowid, 'action': action, 'name': name, 'body': body}

    def item(self, row):
        return {'step': row['step'], 'action': row['action'], 'name': row['name'], 'body': json.loads(row['body'])}

    def one(self, glass, action, name):
        row = self.db.execute('SELECT * FROM motions WHERE glass=? AND action=? AND name=?',
                              (glass, action, name)).fetchone()
        return self.item(row) if row is not None else None

    def series(self, glass, action):
        return [self.item(row) for row in self.db.execute(
            'SELECT * FROM motions WHERE glass=? AND action=? ORDER BY step', (glass, action))]

    def tail(self, glass, action, step=None):
        sql = 'SELECT * FROM motions WHERE glass=? AND action=?'
        args = (glass, action)
        if step is not None:
            sql += ' AND step<=?'
            args += (step,)
        row = self.db.execute(sql + ' ORDER BY step DESC LIMIT 1', args).fetchone()
        return self.item(row) if row is not None else None

    def page(self, glass, after, count):
        rows = self.db.execute('SELECT * FROM motions WHERE glass=? AND step>? ORDER BY step LIMIT ?',
                               (glass, after, count + 1)).fetchall()
        return [self.item(row) for row in rows[:count]], len(rows) > count
