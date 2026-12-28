"""Configurable R5 adaptation for private release review. No engine, credentials or provider writes. Live adaptation NOT tested."""
import argparse,base64,datetime,hashlib,http.client,json,re,sys,time
from pathlib import Path
class Rejected(Exception):pass
# R3 telemetry-only: fixed enums and bounded scalar/hash fields. No raw exception/body/URL/IDs.
class StageTrace:
 def __init__(self,mode):self.mode=mode;self.phase='AUTHORITY';self.seq=0;self.started=0;self.http200=0;self.bodies=0;self.verified=0;self.find_started=0;self.find_exit0=0;self.find_validated=0
 def emit(self,event,**data):
  assert self.seq<24;self.seq+=1
  row={'schema':'forge.sprite.agent.stage.event.v1','seq':self.seq,'mode':self.mode,'phase':self.phase,'event':event,'get_started_count':self.started,'http200_count':self.http200,'bounded_body_count':self.bodies,'verified_input_count':self.verified,'find_started_count':self.find_started,'find_exit0_count':self.find_exit0,'find_validated_count':self.find_validated}
  row.update(data);print(json.dumps(row,sort_keys=True,separators=(',',':'),allow_nan=False),file=sys.stderr,flush=True)
 def set(self,phase):self.phase=phase
 def get_started(self):self.started+=1;self.emit('GET_STARTED')
 def http(self,code):
  if code==200:self.http200+=1
  self.emit('HTTP_STATUS',http_status=code if type(code)is int and 100<=code<=599 else None)
 def body(self,b):self.bodies+=1;self.emit('BODY_HASHED',body_sha256=hashlib.sha256(b).hexdigest(),body_size=len(b))
 def validated(self):self.verified+=1;self.emit('INPUT_VALIDATED')
 def terminal(self,ok,reason):self.emit('TERMINAL',status='PASS' if ok else 'HOLD_OR_REJECT',reason_code=reason,actual_connector_verified=ok and self.mode=='LIVE_CANDIDATE')
TRACE=None
def trace_phase(p):
 if TRACE is not None:TRACE.set(p)
def trace_event(e):
 if TRACE is not None:TRACE.emit(e)
def trace_reason(e):
 # Use exact allowlisted exception labels only. Unrecognized labels are never echoed.
 if isinstance(e,Rejected):
  return {'authority pin':'AUTHORITY_PIN','authority scope':'AUTHORITY_SCOPE','authority expiry':'AUTHORITY_TTL','authority expired':'AUTHORITY_TTL','authority or runtime deadline':'DEADLINE','hard deadline':'DEADLINE','hard deadline unavailable':'HARD_TIMER_UNAVAILABLE','gateway status':'HTTP_STATUS_NOT_200','response cap':'RESPONSE_TOO_LARGE','discovery':'DISCOVERY_SCHEMA','connector not uniquely connected':'CONNECTOR_NOT_UNIQUE_OR_RESTRICTED','connector scope':'CONNECTOR_SCOPE','contents metadata':'CONTENTS_METADATA','content cap':'CONTENT_TOO_LARGE','manifest size':'MANIFEST_SIZE','blob/raw pin':'MANIFEST_BLOB_OR_RAW_PIN','exact sanitized route fixture':'ROUTE_OR_JOB_PIN','manifest scope':'MANIFEST_SCOPE','manifest enum':'MANIFEST_ENUM','schema':'SCHEMA_KEYS','duplicate key':'DUPLICATE_KEY','JSON structure bound':'JSON_STRUCTURE_BOUND','JSON nesting':'JSON_STRUCTURE_BOUND','size':'SIZE_BOUND','file size':'SIZE_BOUND','UTC':'AUTHORITY_UTC_FORMAT','nonfinite':'NONFINITE','live/stub mismatch':'MODE_MISMATCH','live transport identity':'TRANSPORT_IDENTITY','mode':'MODE_MISMATCH','stub inputs required':'STUB_INPUT_MISSING','find executable unavailable':'FIND_EXECUTABLE_UNAVAILABLE','find subprocess deadline':'FIND_TIMEOUT','find output cap':'FIND_OUTPUT_TOO_LARGE','find subprocess failed':'FIND_NONZERO_OR_STDERR','find match not connected':'FIND_NOT_CONNECTED','find candidates ambiguous':'FIND_AMBIGUOUS'}.get(str(e),'VALIDATION_REJECTED')
 if isinstance(e,(OSError,http.client.HTTPException)):return 'TRANSPORT_OR_IO'
 if isinstance(e,(ValueError,KeyError,TypeError,IndexError,RecursionError)):return 'PARSE_OR_SCHEMA'
 return 'INTERNAL_REJECTED'
def require(x,msg):
 if not x:raise Rejected(msg)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def read_json(b,limit=65536):
 require(type(b)is bytes and 0<len(b)<=limit,'size')
 def pairs(xs):
  d={}
  for k,v in xs:require(k not in d,'duplicate key');d[k]=v
  return d
 try:q=json.loads(b,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(Rejected('nonfinite')))
 except RecursionError:raise Rejected('JSON nesting')
 count=0
 def walk(v,depth=0):
  nonlocal count
  count+=1;require(depth<=20 and count<=10000,'JSON structure bound')
  if type(v)is dict:
   for x in v.values():walk(x,depth+1)
  elif type(v)is list:
   for x in v:walk(x,depth+1)
 walk(q);return q
def bounded_bytes(path,limit=65536):
 with Path(path).open('rb') as f:b=f.read(limit+1)
 require(0<len(b)<=limit,'file size');return b
def exact(x,keys):require(type(x)is dict and set(x)==set(keys),'schema')
def match(x,p):return type(x)is str and re.fullmatch(p,x) is not None
def utc(s):
 require(match(s,r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ'),'UTC')
 return datetime.datetime.strptime(s,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc)
AUTH_KEYS=('schema','mode','job_id','connector_id','owner','repo','commit','blob_sha','manifest_sha256','issued_utc','expires_utc','scope','max_gets','max_find_commands','max_cost_usd','host_connector_info_sha256','historical_gateway_proof_sha256','config_sha256')
CONFIG_KEYS=('schema','job_id','connector_id','owner','repo','commit','blob_sha','manifest_sha256','route_request_sha256','planner_source_sha256','host_connector_info_sha256','historical_gateway_proof_sha256')
def configuration(raw,pin):
 require(match(pin,'[a-f0-9]{64}') and sha(raw)==pin,'authority pin')
 c=read_json(raw);exact(c,CONFIG_KEYS);require(c['schema']=='forge.sprite.agent.config.review.v1','authority scope')
 for k,p in [('job_id','[a-f0-9]{32}'),('connector_id','[A-Za-z0-9_-]{1,64}'),('owner','[A-Za-z0-9_-]{1,64}'),('repo','[A-Za-z0-9_-]{1,64}'),('commit','[a-f0-9]{40}'),('blob_sha','[a-f0-9]{40}'),('manifest_sha256','[a-f0-9]{64}'),('route_request_sha256','[a-f0-9]{64}'),('planner_source_sha256','[a-f0-9]{64}'),('host_connector_info_sha256','[a-f0-9]{64}'),('historical_gateway_proof_sha256','[a-f0-9]{64}')]:require(match(c[k],p),'authority scope')
 return c
def authority(raw,pin,mode,now,cfg,cfg_pin):
 require(mode in ('LIVE_CANDIDATE','OFFLINE_STUB'),'mode')
 require(match(pin,'[a-f0-9]{64}') and sha(raw)==pin,'authority pin')
 a=read_json(raw);exact(a,AUTH_KEYS)
 require(a['schema']=='forge.sprite.agent.authority.r5.v1' and a['mode']==mode and a['scope']=='READ_ONLY_FIXED_GATEWAY_PINNED_MANIFEST_TO_TYPED_PLAN' and type(a['max_gets'])is int and a['max_gets']==1 and type(a['max_find_commands'])is int and a['max_find_commands']==0 and type(a['max_cost_usd'])is int and a['max_cost_usd']==0,'authority scope')
 for k,p in [('job_id','[a-f0-9]{32}'),('connector_id','[A-Za-z0-9_-]{1,64}'),('owner','[A-Za-z0-9_-]{1,64}'),('repo','[A-Za-z0-9_-]{1,64}'),('commit','[a-f0-9]{40}'),('blob_sha','[a-f0-9]{40}'),('manifest_sha256','[a-f0-9]{64}')]:require(match(a[k],p),'authority '+k)
 require(all(a[k]==cfg[k] for k in ('job_id','connector_id','owner','repo','commit','blob_sha','manifest_sha256','host_connector_info_sha256','historical_gateway_proof_sha256')) and a['config_sha256']==cfg_pin,'connector scope')
 require(match(a['host_connector_info_sha256'],'[a-f0-9]{64}') and match(a['historical_gateway_proof_sha256'],'[a-f0-9]{64}'),'authority scope')
 i,e=utc(a['issued_utc']),utc(a['expires_utc']);require(i<=now<e and 0<(e-i).total_seconds()<=120,'authority expiry')
 return a
def gateway(a):
 return '/v1/gateway/custom_api/'+a['connector_id']
def upstream(a):
 return 'https://api.github.com/repos/'+a['owner']+'/'+a['repo']
def manifest(raw,a,cfg):
 x=read_json(raw);require(type(x)is dict and x.get('type')=='file' and x.get('path')=='manifest.json' and x.get('encoding')=='base64','contents metadata')
 require(type(x.get('content'))is str and len(x['content'])<=32768,'content cap')
 b=base64.b64decode(x['content'].replace('\n',''),validate=True)
 require(len(b)<=16384 and type(x.get('size'))is int and x['size']==len(b),'manifest size')
 blob=hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()
 require(blob==a['blob_sha']==x.get('sha') and sha(b)==a['manifest_sha256'],'blob/raw pin')
 m=read_json(b)
 if m.get('schema')=='forge.sprite.agent.manifest.route.v2':
  exact(m,('schema','job_id','route_request'))
  require(m['job_id']==a['job_id'] and sha(canonical(m['route_request']))==cfg['route_request_sha256'],'exact sanitized route fixture')
  return m
 raise Rejected('manifest scope')
def typed_plan(m,cfg):
 if m['schema']=='forge.sprite.agent.manifest.route.v2':
  return {'schema':'forge.sprite.agent.route.handoff.v1','job_id':m['job_id'],'target_schema':'forge.genre.route.request.v4','route_request':m['route_request'],'route_request_sha256':sha(canonical(m['route_request'])),'planner_source_sha256':cfg['planner_source_sha256'],'status':'READY_LOCAL_PLANNER_HANDOFF_ONLY','dispatch_allowed':False,'native_execution_verified':False}
 raise Rejected('manifest scope')
def direct_get(path,limit,timeout):
 # No redirects, custom host, credentials, provider writes or proxy environment.
 c=http.client.HTTPConnection('sprite.internal',80,timeout=timeout)
 try:
  c.request('GET',path,headers={'Accept':'application/json'})
  r=c.getresponse()
  if TRACE is not None:TRACE.http(r.status)
  require(r.status==200,'gateway status')
  b=r.read(limit+1);require(len(b)<=limit,'response cap');return b
 finally:c.close()
def run(raw,pin,mode,get,now,cfg,cfg_pin,clock=time.monotonic):
 require(mode!='LIVE_CANDIDATE' or get is direct_get,'live transport identity')
 t=clock();trace_phase('AUTHORITY');a=authority(raw,pin,mode,now,cfg,cfg_pin);trace_event('AUTHORITY_VALIDATED')
 budget=min(15.0,(utc(a['expires_utc'])-now).total_seconds());require(budget>0,'authority expired')
 deadline=t+budget
 def remaining():
  left=deadline-clock();require(left>0,'authority or runtime deadline');return left
 def call(path):
  timeout=min(5.0,remaining())
  if TRACE is not None:TRACE.get_started()
  b=get(path,65536,timeout);remaining()
  if TRACE is not None:TRACE.body(b)
  return b
 trace_phase('FIXED_GATEWAY');p=gateway(a);remaining();trace_event('FIXED_SCOPE_PIN_VALIDATED')
 trace_phase('CONTENTS_GET');response=call(p+'/contents/manifest.json?ref='+a['commit']);trace_phase('CONTENTS_VALIDATE');m=manifest(response,a,cfg)
 if TRACE is not None:TRACE.validated()
 trace_phase('HANDOFF');plan=typed_plan(m,cfg);remaining();trace_event('TYPED_HANDOFF_VALIDATED')
 result={'schema':'forge.sprite.agent.receipt.r5.review.v1','config_sha256':cfg_pin,'status':'PASS_OFFLINE_PLAN_ONLY' if mode=='OFFLINE_STUB' else 'PASS_CONNECTOR_TYPED_PLAN_ONLY','mode':mode,'job_id':a['job_id'],'authority_sha256':pin,'manifest_sha256':a['manifest_sha256'],'host_connector_info_sha256':a['host_connector_info_sha256'],'historical_gateway_proof_sha256':a['historical_gateway_proof_sha256'],'contents_response_sha256':sha(response),'plan':plan,'plan_sha256':sha(canonical(plan)),'get_count':1,'find_command_count':0,'actual_connector':mode=='LIVE_CANDIDATE','actual_engine':False,'actual_model':False,'actual_provider_write':False,'dispatch_allowed':False,'runtime_location_attested':False}
 result['receipt_sha256']=sha(canonical(result));remaining();return result
def main():
 global TRACE
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--config-sha256',required=True);p.add_argument('--authority',required=True);p.add_argument('--authority-sha256',required=True);p.add_argument('--live-approved',action='store_true');p.add_argument('--stub-contents');a=p.parse_args()
 TRACE=StageTrace('LIVE_CANDIDATE' if a.live_approved else 'OFFLINE_STUB')
 try:
  trace_event('START');cfg=configuration(bounded_bytes(a.config),a.config_sha256);raw=bounded_bytes(a.authority)
  now=datetime.datetime.now(datetime.timezone.utc)
  if a.live_approved:
   require(not a.stub_contents,'live/stub mismatch')
   # An external trusted controller must prove fresh owner approval, one-use grant,
   # exact no-cost scope and runtime location before allowing this candidate to run.
   import signal
   trace_phase('RUNTIME_TIMER');require(hasattr(signal,'SIGALRM'),'hard deadline unavailable')
   def alarm(*_):raise Rejected('hard deadline')
   signal.signal(signal.SIGALRM,alarm)
   get=direct_get;mode='LIVE_CANDIDATE'
   trace_phase('AUTHORITY');grant=authority(raw,a.authority_sha256,mode,now,cfg,a.config_sha256)
   trace_phase('RUNTIME_TIMER');signal.setitimer(signal.ITIMER_REAL,min(15.0,(utc(grant['expires_utc'])-now).total_seconds()));trace_event('HARD_TIMER_CONFIGURED')
  else:
   trace_phase('STUB_INPUT');require(a.stub_contents,'stub inputs required')
   stub=[bounded_bytes(a.stub_contents)]
   def get(path,limit,timeout):return stub.pop(0)
   mode='OFFLINE_STUB'
  r=run(raw,a.authority_sha256,mode,get,datetime.datetime.now(datetime.timezone.utc),cfg,a.config_sha256);print(canonical(r).decode());TRACE.terminal(True,'VERIFIED_TYPED_HANDOFF_ONLY');return 0
 except (Rejected,KeyError,TypeError,ValueError,OSError,IndexError,RecursionError,http.client.HTTPException) as e:TRACE.terminal(False,trace_reason(e));print('{"status":"HOLD_OR_REJECT","dispatch_allowed":false}');return 2
if __name__=='__main__':sys.exit(main())
