import unittest
from zcm.scientific_memory import ScientificMemory
from zcm.protein_memory import stage_protein
from zcm.annotation_identity import annotation_key
class ProteinMemoryTests(unittest.TestCase):
 def test_pending_and_review(self):
    m=ScientificMemory(":memory:")
    self.addCleanup(m.db.close)
    record={"primaryAccession":"P69905","comments":[{"commentType":"FUNCTION","texts":[{"value":"Oxygen transport","evidences":[{"evidenceCode":"ECO:0000269"}]}]}]}
    ids=stage_protein(m,record,"2026_04")
    self.assertEqual(ids,stage_protein(m,record,"2026_04"))
    topic=annotation_key("P69905","FUNCTION","Oxygen transport")
    self.assertEqual(m.recall(topic),[])
    m.review(ids[0],True,reviewer="test")
    self.assertEqual(m.recall(topic)[0]["value"]["evidence"][0]["evidenceCode"],"ECO:0000269")
 def test_reordering(self):
    m=ScientificMemory(":memory:")
    self.addCleanup(m.db.close)
    texts=[{"value":"A"},{"value":"B"}]
    record={"primaryAccession":"P69905","comments":[{"commentType":"FUNCTION","texts":texts}]}
    ids=stage_protein(m,record,"2026_04")
    texts.reverse()
    self.assertEqual(ids[::-1],stage_protein(m,record,"2026_04"))
