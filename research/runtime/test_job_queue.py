import unittest,tempfile,os
from job_queue import Queue
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); p=os.path.join(self.tmp.name,'jobs.db'); self.a=Queue(p); self.b=Queue(p)
    def tearDown(self):
        self.a.db.close(); self.b.db.close(); self.tmp.cleanup()
    def test_duplicate(self):
        self.a.enqueue('x'); self.b.enqueue('x'); k,t=self.a.claim(); self.assertIsNone(self.b.claim()); self.assertTrue(self.a.finish(k,t)); self.assertIsNone(self.b.claim())
    def test_recovery(self):
        self.a.enqueue('x'); k,t=self.a.claim(); self.a.db.execute('UPDATE jobs SET deadline=0'); self.assertIsNone(self.b.claim()); self.assertFalse(self.a.finish(k,t)); self.assertRaises(ValueError,self.b.reconcile,k,t,False); self.assertTrue(self.b.reconcile(k,t,True)); k2,t2=self.b.claim(); self.assertEqual(k,k2); self.assertNotEqual(t,t2); self.assertFalse(self.a.finish(k,t)); self.assertTrue(self.b.finish(k2,t2))
    def test_order(self):
        self.a.enqueue('b'); self.a.enqueue('a'); k,t=self.a.claim(); self.assertEqual(k,'b'); self.a.finish(k,t); self.assertEqual(self.b.claim()[0],'a')
    def test_renew(self):
        self.a.enqueue('x'); k,t=self.a.claim(10)
        self.assertFalse(self.b.renew(k,'wrong',100))
        self.assertTrue(self.b.renew(k,t,100))
        self.assertIsNone(self.a.claim())
        self.a.db.execute('UPDATE jobs SET deadline=0')
        self.assertFalse(self.b.renew(k,t,100))
        self.assertIsNone(self.b.claim())
        self.assertTrue(self.b.reconcile(k,t,True))
        k,t2=self.a.claim(); self.assertFalse(self.b.renew(k,t,100))
        self.assertTrue(self.a.finish(k,t2))
    def test_invalid_renewal(self):
        for lease in (0,-1,86400,float('nan'),True):
            with self.assertRaises(ValueError): self.a.renew('x','t',lease)
if __name__=='__main__': unittest.main()
