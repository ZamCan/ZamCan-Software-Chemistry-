import json
from pathlib import Path
import subprocess
import sys
import unittest

from zcm.perception_bridge import analyze_observation


def request():
    return {"schema":"zcm.observation.v1","request_id":"test-1","operation":"length_2d",
            "payload":{"a":[0,0],"b":[3,4]},
            "observation":{"source":"camera","device_id":"host-test","timestamp_ns":123,
                           "user_authorized":True}}


class BridgeTests(unittest.TestCase):
    def test_result_and_provenance(self):
        r=analyze_observation(request(),mode="professional")
        self.assertEqual(r["result"]["value"],5)
        self.assertEqual(r["result"]["unit"],"px")
        self.assertEqual(r["request_id"],"test-1")
        self.assertIn("not_independently_verified",r["observation"]["provenance"])

    def test_consent(self):
        r=request(); r["observation"]["user_authorized"]=False
        with self.assertRaises(PermissionError): analyze_observation(r,mode="professional")

    def test_mode_not_in_payload(self):
        r=request();r["mode"]="professional"
        with self.assertRaises(ValueError): analyze_observation(r,mode="learning")
        self.assertEqual(analyze_observation(r,mode="exam_practice")["status"],"restricted")

    def test_source_mismatch(self):
        r=request();r["observation"]["source"]="microphone"
        with self.assertRaises(ValueError): analyze_observation(r,mode="professional")

    def test_bad_timestamp(self):
        r=request();r["observation"]["timestamp_ns"]=True
        with self.assertRaises(ValueError): analyze_observation(r,mode="professional")

    def test_stdio_bridge_roundtrip(self):
        out=subprocess.run([sys.executable,"-m","zcm.perception_bridge","--mode","professional"],
                           input=json.dumps(request()),text=True,capture_output=True,check=True,
                           cwd=Path(__file__).resolve().parents[1],timeout=60)
        self.assertEqual(json.loads(out.stdout)["result"]["value"],5)
