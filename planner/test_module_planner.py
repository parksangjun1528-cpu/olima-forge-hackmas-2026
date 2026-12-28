import unittest,sys,subprocess,json,pathlib
import module_planner as m
def q():return {"schema":"forge.module.plan.v1","job_id":"a"*32,"revision":1,"genre":"RPG","requested_addons":[],"existing":[],"allow_synthetic_local_additions":True}
class T(unittest.TestCase):
 def test_closure(self):
  x=m.plan(q());ids=[i["id"] for i in x["required_modules"]];self.assertTrue(set(["core","hud","inventory","save","movement","qa"])<=set(ids));self.assertTrue(x["candidate_additions"]);self.assertFalse(x["dispatch_allowed"]);self.assertTrue(all(i["sha256"] is None for i in x["omission_expected"]))
 def test_optional_conflict(self):
  x=q();x["requested_addons"]=["turn_mode","realtime_mode"];r=m.plan(x);self.assertTrue(r["conflicts"]);self.assertFalse(r["candidate_additions"])
 def test_existing_conflict(self):
  x=q();x["requested_addons"]=["turn_mode"];x["existing"]=[{"id":"realtime_mode","version":"1.0","license":"ORIGINAL_SYNTHETIC","origin":"LOCAL_SYNTHETIC","metadata_sha256":"b"*64}];self.assertTrue(m.plan(x)["conflicts"])
 def test_license(self):
  x=q();x["existing"]=[{"id":"core","version":"1.0","license":"UNKNOWN","origin":"USER_PROVIDED","metadata_sha256":None}];r=m.plan(x);self.assertEqual(r["required_modules"][0]["status"],"HOLD_LICENSE_OR_METADATA");self.assertFalse(r["candidate_additions"])
 def test_version(self):
  x=q();x["existing"]=[{"id":"core","version":"2.0","license":"ORIGINAL_SYNTHETIC","origin":"LOCAL_SYNTHETIC","metadata_sha256":"b"*64}];self.assertEqual(m.plan(x)["required_modules"][0]["status"],"HOLD_VERSION_CONFLICT")
 def test_reuse(self):
  x=q();x["existing"]=[{"id":"core","version":"1.0","license":"ORIGINAL_SYNTHETIC","origin":"LOCAL_SYNTHETIC","metadata_sha256":"b"*64}];self.assertEqual(m.plan(x)["required_modules"][0]["status"],"REUSE_COMPATIBLE_FIXTURE")
 def test_real_source(self):
  x=q();x["existing"]=[{"id":"core","version":"1.0","license":"VERIFIED_LICENSE","origin":"USER_PROVIDED","metadata_sha256":"b"*64}];self.assertEqual(m.plan(x)["required_modules"][0]["status"],"HOLD_REAL_SOURCE_REVIEW")
 def test_unknown(self):
  x=q();x["requested_addons"]=["external_mod"]
  with self.assertRaises(ValueError):m.plan(x)
 def test_cli(self):
  p=pathlib.Path(__file__).with_name("module_planner.py");r=subprocess.run([sys.executable,"-B",str(p)],input=json.dumps(q()).encode(),capture_output=True);self.assertEqual(r.returncode,0);self.assertFalse(json.loads(r.stdout)["external_installation"])
if __name__=="__main__":unittest.main(verbosity=2)

