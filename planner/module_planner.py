"""Deterministic fictional game module lifecycle planning; no real installation or execution."""
import hashlib,json,re,sys
CAT={
"core":{"version":"1.0","deps":[],"conflicts":[]},
"movement":{"version":"1.0","deps":["core"],"conflicts":[]},
"hud":{"version":"1.0","deps":["core"],"conflicts":[]},
"save":{"version":"1.0","deps":["core"],"conflicts":[]},
"inventory":{"version":"1.0","deps":["core","hud","save"],"conflicts":[]},
"qa":{"version":"1.0","deps":["core"],"conflicts":[]},
"realtime_mode":{"version":"1.0","deps":["core","movement"],"conflicts":["turn_mode"]},
"turn_mode":{"version":"1.0","deps":["core"],"conflicts":["realtime_mode"]},
"fictional_autoplay":{"version":"1.0","deps":["core","hud","qa"],"conflicts":[]},
"asset_preview":{"version":"1.0","deps":["core","qa"],"conflicts":[]},
"race_game":{"version":"1.0","deps":["movement","hud","qa"],"conflicts":[]},
}
GENRES={"RPG":["movement","inventory","save","qa"],"IDLE_RPG":["inventory","save","fictional_autoplay","qa"],"RACING":["race_game","realtime_mode","save"],"TURN_BASED":["turn_mode","hud","save","qa"],"ASSET_ONLY":["asset_preview"]}
def need(b,m):
 if not b:raise ValueError(m)
def exact(o,k):need(type(o) is dict and set(o)==set(k),"fields")
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def unique(pairs):
 x={}
 for k,v in pairs:need(k not in x,"duplicate key");x[k]=v
 return x
def plan(q):
 exact(q,["schema","job_id","revision","genre","requested_addons","existing","allow_synthetic_local_additions"])
 need(q["schema"]=="forge.module.plan.v1" and type(q["job_id"]) is str and re.fullmatch("[a-f0-9]{32}",q["job_id"]) and type(q["revision"]) is int and q["revision"]>=1,"identity")
 need(q["genre"] in GENRES and type(q["allow_synthetic_local_additions"]) is bool,"genre/scope")
 need(type(q["requested_addons"]) is list and all(type(x) is str and x in CAT for x in q["requested_addons"]) and len(set(q["requested_addons"]))==len(q["requested_addons"]),"unknown or duplicate addon")
 need(type(q["existing"]) is list and len(q["existing"])<=len(CAT),"existing list")
 ex={}
 for e in q["existing"]:
  exact(e,["id","version","license","origin","metadata_sha256"])
  need(e["id"] in CAT and e["id"] not in ex and type(e["version"]) is str and e["license"] in ("ORIGINAL_SYNTHETIC","VERIFIED_LICENSE","UNKNOWN") and e["origin"] in ("LOCAL_SYNTHETIC","USER_PROVIDED","EXTERNAL") and (e["metadata_sha256"] is None or isinstance(e["metadata_sha256"],str) and re.fullmatch("[a-f0-9]{64}",e["metadata_sha256"])),"existing metadata")
  ex[e["id"]]=e
 order=[]
 def visit(i):
  if i in order:return
  for d in CAT[i]["deps"]:visit(d)
  order.append(i)
 for i in GENRES[q["genre"]]+q["requested_addons"]:visit(i)
 # Existing incompatible modules cannot be silently removed.
 conflicts=sorted({tuple(sorted((i,c))) for i in order for c in CAT[i]["conflicts"] if c in order or c in ex})
 result=[];candidate=[];hold=bool(conflicts)
 for i in order:
  e=ex.get(i);v=CAT[i];state="REUSE_COMPATIBLE_FIXTURE" if e else "MISSING_PROPOSED_LOCAL_ORIGINAL"
  if e:
   if e["version"]!=v["version"]:state="HOLD_VERSION_CONFLICT"
   elif e["license"]=="UNKNOWN" or e["metadata_sha256"] is None:state="HOLD_LICENSE_OR_METADATA"
   elif e["origin"]!="LOCAL_SYNTHETIC" or e["license"]!="ORIGINAL_SYNTHETIC":state="HOLD_REAL_SOURCE_REVIEW"
  elif q["allow_synthetic_local_additions"] and not conflicts:
   state="PROPOSE_SYNTHETIC_ADD_ONLY";candidate.append({"id":i,"version":v["version"],"license":"ORIGINAL_SYNTHETIC","origin":"LOCAL_SYNTHETIC","metadata_sha256":digest({"fixture_module":i,"version":v["version"]})})
  if state.startswith("HOLD") or state.startswith("MISSING"):hold=True
  result.append({"id":i,"dependencies":v["deps"],"required_version":v["version"],"status":state})
 # Never claim dependency closure from candidate list; approval/recheck remains required.
 final={"schema":"forge.module.plan.receipt.v1","status":"HOLD_MODULE_CONFLICTS_OR_MISSING" if hold else "HOLD_SYNTHETIC_ADDITIONS_REVIEW","job_id":q["job_id"],"revision":q["revision"],"required_modules":result,"conflicts":conflicts,"candidate_additions":candidate if not hold else [],"new_revision":q["revision"]+1 if candidate and not hold else None,"existing_snapshot_sha256":digest(q["existing"]),"omission_expected":[{"id":i,"required":True,"dependencies":CAT[i]["deps"],"required_fields":["id","version","license","metadata_sha256"],"sha256":None} for i in order],"free_first":"Only local original synthetic fixture proposals; actual external license/cost/approval not verified","external_installation":False,"owner_approval_verified":False,"actual_engine":False,"dispatch_allowed":False}
 return final
if __name__=="__main__":
 try:print(json.dumps(plan(json.loads(sys.stdin.read(),object_pairs_hook=unique)),sort_keys=True))
 except (TypeError,ValueError,KeyError) as e:print(json.dumps({"status":"REJECT","reason":str(e),"dispatch_allowed":False}));sys.exit(2)

