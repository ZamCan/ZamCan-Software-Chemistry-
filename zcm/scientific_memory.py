"""Append-only scientific memory with explicit review and supersession."""
import sqlite3, hashlib, json
class ScientificMemory:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS facts (id TEXT PRIMARY KEY, topic TEXT NOT NULL, payload TEXT NOT NULL, source TEXT NOT NULL, version TEXT NOT NULL, status TEXT NOT NULL, supersedes TEXT)")
    def propose(self,topic,value,source,version,supersedes=None):
        if not all(isinstance(x,str) and x.strip() for x in (topic,source,version)): raise ValueError("Provenance required")
        payload=json.dumps(value,sort_keys=True,allow_nan=False)
        key=hashlib.sha256(json.dumps([topic,payload,source,version,supersedes]).encode()).hexdigest()
        with self.db:
            if supersedes:
                row=self.db.execute("SELECT topic FROM facts WHERE id=?",(supersedes,)).fetchone()
                if not row or row[0]!=topic: raise ValueError("Invalid predecessor")
            self.db.execute("INSERT OR IGNORE INTO facts VALUES (?,?,?,?,?,?,?)",(key,topic,payload,source,version,"pending",supersedes))
        return key
    def review(self,key,approved,*,reviewer):
        if not isinstance(reviewer,str) or not reviewer.strip(): raise ValueError("Reviewer required")
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS reviews (id TEXT PRIMARY KEY, reviewer TEXT, decision TEXT)")
            row=self.db.execute("SELECT topic,status,supersedes FROM facts WHERE id=?",(key,)).fetchone()
            if not row or row[1]!="pending": raise ValueError("Pending record required")
            if approved:
                active=self.db.execute("SELECT id FROM facts WHERE topic=? AND status='verified'",(row[0],)).fetchall()
                if active and active!=[(row[2],)]: raise ValueError("Conflicting active fact; review required")
                if row[2]:
                    if not active: raise ValueError("Predecessor is not active")
                    self.db.execute("UPDATE facts SET status='superseded' WHERE id=?",(row[2],))
            status="verified" if approved else "rejected"
            self.db.execute("UPDATE facts SET status=? WHERE id=?",(status,key))
            self.db.execute("INSERT INTO reviews VALUES (?,?,?)",(key,reviewer,status))
    def recall(self,topic):
        return [{"id":i,"value":json.loads(p),"source":s,"version":v} for i,p,s,v in self.db.execute("SELECT id,payload,source,version FROM facts WHERE topic=? AND status='verified'",(topic,))]
