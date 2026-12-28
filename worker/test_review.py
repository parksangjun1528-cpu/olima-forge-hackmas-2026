import unittest,datetime,json,hashlib,subprocess,sys,tempfile
from pathlib import Path
import agent_review as a
R=Path(__file__).resolve().parent
raw=(R/'synthetic_config.json').read_bytes();P=a.sha(raw);C=a.configuration(raw,P);B=(R/'synthetic_contents.json').read_bytes()
N=datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
fmt=lambda x:x.strftime('%Y-%m-%dT%H:%M:%SZ')
def grant(**changes):
 d={k:C[k] for k in ('job_id','connector_id','owner','repo','commit','blob_sha','manifest_sha256','host_connector_info_sha256','historical_gateway_proof_sha256')}
 d.update(schema='forge.sprite.agent.authority.r5.v1',mode='OFFLINE_STUB',scope='READ_ONLY_FIXED_GATEWAY_PINNED_MANIFEST_TO_TYPED_PLAN',issued_utc=fmt(N-datetime.timedelta(seconds=1)),expires_utc=fmt(N+datetime.timedelta(seconds=60)),max_gets=1,max_find_commands=0,max_cost_usd=0,config_sha256=P)
 d.update(changes);b=a.canonical(d);return b,a.sha(b)
class T(unittest.TestCase):
 def test_one_fixed_get(self):
  b,p=grant();calls=[]
  def get(path,limit,timeout):calls.append((path,limit,timeout));return B
  x=a.run(b,p,'OFFLINE_STUB',get,N,C,P);self.assertEqual(calls[0][0],'/v1/gateway/custom_api/synthetic-connector/contents/manifest.json?ref='+'2'*40);self.assertEqual(len(calls),1);self.assertLessEqual(calls[0][2],5);self.assertEqual(calls[0][1],65536);self.assertFalse(x['actual_connector']);self.assertFalse(x['dispatch_allowed']);self.assertEqual(x['find_command_count'],0)
 def test_config_mismatch_before_read(self):
  for k,v in [('connector_id','other'),('owner','other'),('repo','other'),('commit','9'*40),('job_id','9'*32),('blob_sha','9'*40),('manifest_sha256','9'*64),('host_connector_info_sha256','9'*64),('historical_gateway_proof_sha256','9'*64),('config_sha256','9'*64),('max_gets',2),('max_find_commands',1),('max_cost_usd',1),('expires_utc',fmt(N))]:
   b,p=grant(**{k:v});self.assertRaises(a.Rejected,a.run,b,p,'OFFLINE_STUB',lambda *x:self.fail('unexpected read'),N,C,P)
  self.assertRaises(a.Rejected,a.configuration,raw,'9'*64)
  bad=dict(C,connector_id='evil/../x');bb=a.canonical(bad);self.assertRaises(a.Rejected,a.configuration,bb,a.sha(bb))
 def test_wrong_blob_and_route_and_oversize(self):
  b,p=grant()
  for payload in (B.replace(b'manifest.json',b'other.json'),B.replace(C['blob_sha'].encode(),b'9'*40),b' '*65537):
   self.assertRaises((a.Rejected,ValueError),a.run,b,p,'OFFLINE_STUB',lambda *x:payload,N,C,P)
  self.assertRaises(a.Rejected,a.run,b,p,'OFFLINE_STUB',lambda *x:B,N,dict(C,route_request_sha256='9'*64),P)
 def test_adversarial_transport_redirect_no_second_get(self):
  class Resp:
   status=302
   def read(self,*x):raise AssertionError('redirect read')
  class Conn:
   calls=[]
   def __init__(self,*a,**k):self.calls.append((a,k))
   def request(self,*a,**k):self.calls.append((a,k))
   def getresponse(self):return Resp()
   def close(self):pass
  old=a.http.client.HTTPConnection;a.http.client.HTTPConnection=Conn
  try:self.assertRaises(a.Rejected,a.direct_get,'/test',65536,5);self.assertEqual(len(Conn.calls),2);self.assertEqual(Conn.calls[0][0],('sprite.internal',80));self.assertEqual(Conn.calls[1][0][0],'GET')
  finally:a.http.client.HTTPConnection=old
 def test_actual_offline_cli(self):
  b,p=grant()
  with tempfile.TemporaryDirectory(dir=R)as t:
   q=Path(t)/'grant.json';q.write_bytes(b);res=subprocess.run([sys.executable,'-B',str(R/'agent_review.py'),'--config',str(R/'synthetic_config.json'),'--config-sha256',P,'--authority',str(q),'--authority-sha256',p,'--stub-contents',str(R/'synthetic_contents.json')],capture_output=True,timeout=10)
   self.assertEqual(res.returncode,0,res.stderr);x=json.loads(res.stdout);self.assertEqual(x['status'],'PASS_OFFLINE_PLAN_ONLY');self.assertFalse(x['actual_connector']);self.assertFalse(x['actual_engine']);self.assertEqual(x['config_sha256'],P)
 def test_deadline_and_live_injected_transport_reject(self):
  b,p=grant();ticks=iter([0,0,0,16]);self.assertRaises(a.Rejected,a.run,b,p,'OFFLINE_STUB',lambda *x:B,N,C,P,lambda:next(ticks));self.assertRaises(a.Rejected,a.run,b,p,'LIVE_CANDIDATE',lambda *x:B,N,C,P)
if __name__=='__main__':unittest.main(verbosity=2)
