"""Durable single-worker queue; expired leases require explicit reconciliation."""
import sqlite3
import time
import uuid

class Queue:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=10, isolation_level=None)
        self.db.execute('CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, state TEXT NOT NULL, token TEXT, deadline REAL)')
    def enqueue(self, key):
        self.db.execute("INSERT OR IGNORE INTO jobs VALUES (?, 'pending', NULL, NULL)", (key,))
    def claim(self, lease=300):
        if isinstance(lease,bool) or not 0 < lease < 86400: raise ValueError('invalid lease')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            self.db.execute("UPDATE jobs SET state='uncertain' WHERE state='running' AND deadline<=?", (time.time(),))
            if self.db.execute("SELECT 1 FROM jobs WHERE state IN ('running','uncertain')").fetchone(): return None
            row=self.db.execute("SELECT id FROM jobs WHERE state='pending' ORDER BY rowid LIMIT 1").fetchone()
            if not row: return None
            token=uuid.uuid4().hex
            self.db.execute("UPDATE jobs SET state='running', token=?, deadline=? WHERE id=?", (token,time.time()+lease,row[0]))
            return row[0],token
        except BaseException:
            self.db.execute('ROLLBACK')
            raise
        finally:
            if self.db.in_transaction: self.db.execute('COMMIT')
    def renew(self,key,token,lease=300):
        if isinstance(lease,bool) or not 0 < lease < 86400:
            raise ValueError('invalid lease')
        now=time.time()
        return self.db.execute("UPDATE jobs SET deadline=MAX(deadline,?) WHERE id=? AND token=? AND state='running' AND deadline>?",(now+lease,key,token,now)).rowcount==1
    def finish(self,key,token):
        return self.db.execute("UPDATE jobs SET state='done' WHERE id=? AND token=? AND state='running' AND deadline>?",(key,token,time.time())).rowcount==1
    def reconcile(self,key,token,confirmed_stopped):
        if confirmed_stopped is not True: raise ValueError('external stop confirmation required')
        return self.db.execute("UPDATE jobs SET state='pending',token=NULL,deadline=NULL WHERE id=? AND token=? AND state='uncertain'",(key,token)).rowcount==1
