import unittest
from zcm.scientific_memory import ScientificMemory
class MemoryTests(unittest.TestCase):
 def test_review_and_update(self):
    m=ScientificMemory(":memory:"); a=m.propose("x",1,"source","v1")
    self.assertEqual(m.recall("x"),[])
    m.review(a,True,reviewer="test"); self.assertEqual(m.recall("x")[0]["value"],1)
    b=m.propose("x",2,"source","v2",a); m.review(b,True,reviewer="test")
    self.assertEqual(m.recall("x")[0]["value"],2)
 def test_conflict(self):
    m=ScientificMemory(":memory:"); a=m.propose("x",1,"s","1"); m.review(a,True,reviewer="test")
    b=m.propose("x",2,"s","2")
    with self.assertRaises(ValueError): m.review(b,True,reviewer="test")
 def test_reject(self):
    m=ScientificMemory(":memory:"); a=m.propose("x",1,"s","1"); m.review(a,False,reviewer="test"); self.assertEqual(m.recall("x"),[])
