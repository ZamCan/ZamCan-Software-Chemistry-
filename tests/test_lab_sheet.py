import itertools
import unittest
from unittest.mock import patch
from zcm.lab_sheet import assess_sheet, CATALOG
from lcm.sheet_router import suggest
from scm.sheet_model import check_pattern


class TestSheet(unittest.TestCase):
    def test_empty_and_neutral(self):
        for value in ["uncertain", "not_tested", "other", "none"]:
            r = assess_sheet({"flame":value})
            self.assertFalse(r["review_required"])
            self.assertEqual(r["cation"]["evidence"], {})
            self.assertIsNone(r["cation"]["model_review_score"])

    def test_example(self):
        r = assess_sheet({"appearance":"blue", "texture":"powder", "flame":"blue_green",
                          "ammonia_excess":"deep_blue", "barium":"white"})
        self.assertEqual(r["cation"]["consistent"], ["Cu"])
        self.assertEqual(r["anion"]["consistent"], ["SO4"])
        self.assertEqual(r["status"], "unconfirmed")
        self.assertEqual(r["cation"]["test_families"], 2)
        self.assertLess(r["cation"]["model_review_score"], .5)

    def test_disjoint(self):
        r = assess_sheet({"appearance":"blue","flame":"yellow","barium":"white","silver":"white"})
        self.assertTrue(r["review_required"])
        self.assertTrue(r["anion"]["conflict"])
        self.assertEqual(r["cation"]["consistent"], [])
        self.assertEqual(set(r["cation"]["evidence"]), {"Na","Cu"})
        self.assertGreater(r["cation"]["model_review_score"], .5)

    def test_same_family_and_ambiguity(self):
        r = assess_sheet({"hydroxide":"white","hydroxide_excess":"clear","gas":"milky"})
        self.assertEqual(r["cation"]["consistent"], ["Pb", "Zn"])
        self.assertEqual(r["cation"]["test_families"], 1)
        self.assertEqual(r["anion"]["consistent"], ["CO3","HCO3"])

    def test_profile(self):
        for invalid in [{"unknown":"blue"},{"flame":"lilac"},{"barium":"blue"},{"silver":None}]:
            with self.assertRaises(ValueError):
                assess_sheet(invalid)
        self.assertEqual(assess_sheet({"flame":"lilac"}, extended=True)["cation"]["consistent"],["K"])
        for ext, count in [(False,13),(True,20)]:
            ions=set()
            for s in CATALOG["stages"]:
                for key,(_,ref) in s["options"].items():
                    if not ext and (s["source"]=="INT" or ref and set(ref)<=set(CATALOG["extension"])):
                        continue
                    r = assess_sheet({s["id"]:key},extended=ext)
                    for axis in ("cation","anion"):
                        ions.update(r[axis]["consistent"])
            self.assertEqual(len(ions),count)

    def test_review_does_not_depend_on_network(self):
        with patch("zcm.lab_sheet.check_pattern",return_value=0.):
            self.assertTrue(assess_sheet({"flame":"yellow","appearance":"blue"})["review_required"])
        self.assertIsNone(check_pattern([{"Cu"}]*13))

    def test_advisory(self):
        for s in ["", "white precipitate","maybe ammonia","titre or flame","unrelated", "a"*201]:
            self.assertIsNone(suggest(s))
        for s,y in [("blue powder","preliminary"),("naoh","hydroxide"),("silver test","anion"),
                    ("pendulum","physics"),("titre","titre")]:
            r = suggest(s)
            self.assertEqual(r["section"],y)
            self.assertFalse(r["execute"])
        self.assertFalse(assess_sheet({},query="blue powder")["cation"]["evidence"])

    def test_exhaustive_two_row_oracle(self):
        for axis in ("anion","cation"):
            rows=[s for s in CATALOG["stages"] if s["axis"]==axis]
            for s,t in itertools.combinations(rows,2):
                for a,(_,u) in s["options"].items():
                    for b,(_,v) in t["options"].items():
                        if u and v:
                            r=assess_sheet({s["id"]:a,t["id"]:b},extended=True)[axis]
                            self.assertEqual(r["conflict"],set(u).isdisjoint(v))
                            self.assertEqual(r["consistent"],sorted(set(u)&set(v)))
