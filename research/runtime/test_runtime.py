import unittest, tempfile, sqlite3, json
from pathlib import Path
from autonomous_runtime import cycle
class RuntimeTests(unittest.TestCase):
    def test_persistent_integrated_cycles(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'state.db'
            for _ in range(2):
                result=cycle(db)
                self.assertTrue(result['passed'])
                self.assertEqual(len(result['checks']),5)
            with sqlite3.connect(db) as con:
                rows=con.execute('SELECT evidence FROM cycles').fetchall()
            self.assertEqual(len(rows),2)
            self.assertTrue(all(json.loads(r[0])['passed'] for r in rows))
