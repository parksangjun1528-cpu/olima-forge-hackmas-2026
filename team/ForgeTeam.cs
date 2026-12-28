using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;

static class Team {
 static readonly JavaScriptSerializer J=new JavaScriptSerializer();
 public static object Get(Dictionary<string,object> d,string k){object v;return d!=null&&d.TryGetValue(k,out v)?v:null;}
 public static Dictionary<string,object> Map(object x){return x as Dictionary<string,object>;}
 public static object[] Arr(object x){return x as object[]??new object[0];}
 static string Prompt(int i,string a,string b){
 const string task="Original synthetic game asset: an unrigged decorative mesh has 12000 triangles; mobile budget 8000; no external assets or engine writes. ";
 if(i==0)return task+"Choose route A: optimize in Blender and measure before Unreal import; or B: import immediately without measuring. Reply exactly A or B.";
 if(i==1)return task+"ChatGPT selected "+a+". Independently check: A is optimize and measure before import, B is unmeasured import. Reply exactly OK if the selected route meets the constraints, otherwise HOLD.";
 return task+"ChatGPT selected "+a+"; Gemini review "+b+". Independently audit: A means optimize and measure before import, B means unmeasured import. Reply exactly PASS if route A and Gemini OK meet the planning constraints, otherwise HOLD. This is a planning review; no actual mesh has been optimized.";
 }
 public static string ParseOpen(string raw){
 var root=Map(J.DeserializeObject(raw));if(!Object.Equals(Get(root,"status"),"completed"))return "";
 StringBuilder s=new StringBuilder();foreach(var o in Arr(Get(root,"output"))){var m=Map(o);if(!Object.Equals(Get(m,"type"),"message")||!Object.Equals(Get(m,"role"),"assistant"))continue;foreach(var p in Arr(Get(m,"content"))){var c=Map(p);if(Object.Equals(Get(c,"type"),"output_text"))s.Append(Get(c,"text") as string);}}return s.ToString().Trim();
 }
 public static string ParseGem(string raw){
 var root=Map(J.DeserializeObject(raw));var cs=Arr(Get(root,"candidates"));if(cs.Length!=1)return "";var c=Map(cs[0]);if(!Object.Equals(Get(c,"finishReason"),"STOP"))return "";StringBuilder s=new StringBuilder();foreach(var p in Arr(Get(Map(Get(c,"content")),"parts"))){var m=Map(p);if(!Object.Equals(Get(m,"thought"),true))s.Append(Get(m,"text") as string);}return s.ToString().Trim();
 }
 public static string ParseClaude(string raw){var root=Map(J.DeserializeObject(raw));if(!Object.Equals(Get(root,"subtype"),"success")||!Object.Equals(Get(root,"is_error"),false)||Convert.ToString(Get(root,"num_turns"))!="1")return "";return (Get(root,"result") as string??"").Trim();}
 public sealed class Reply {public int code;public string value;}
 public sealed class Run {public string result="HOLD";public List<Dictionary<string,object>> stages=new List<Dictionary<string,object>>();}
 public delegate Task<Reply> Call(int i,string prompt);
 public static async Task<Run> Execute(Call call,Func<bool> stop,Action<string> report){
  var run=new Run();string a="",b="";for(int i=0;i<3;i++){
   if(stop()){run.result="STOPPED";break;}
   string prompt=Prompt(i,a,b);string name=new string[]{"ChatGPT","Gemini","Claude"}[i];
   report(name+" : 작업 중...");
   var sw=Stopwatch.StartNew();Reply r;
   try{r=await call(i,prompt);}catch{r=new Reply{code=0,value=""};}sw.Stop();
   string v=r.value??"";bool allowed=r.code==200&&(i==0?(v=="A"||v=="B"):i==1?(v=="OK"||v=="HOLD"):(v=="PASS"||v=="HOLD"));
   run.stages.Add(new Dictionary<string,object>{{"provider",name},{"status",r.code},{"elapsed_ms",sw.ElapsedMilliseconds},{"typed_result",allowed?v:"INVALID"},{"prompt_sha256",Hash(prompt)}});
   report(name+" : "+(allowed?v:"HOLD / 응답 검증 실패")+" ("+sw.ElapsedMilliseconds+" ms)");
   if(!allowed)break;
   if(i==0){a=v;if(a!="A")break;}
   if(i==1){b=v;if(b!="OK")break;}
   if(i==2&&v=="PASS")run.result="PASS_TYPED_SHARED_PLANNING";
  }return run;
 }
 static string Hash(string s){using(var h=System.Security.Cryptography.SHA256.Create())return BitConverter.ToString(h.ComputeHash(Encoding.UTF8.GetBytes(s))).Replace("-","").ToLowerInvariant();}
 public static bool ValidOpen(string x){return Regex.IsMatch(x??"",@"\Ask-[A-Za-z0-9_-]{17,509}\z");}
 public static bool ValidGem(string x){return Regex.IsMatch(x??"",@"\A(?!sk-)[A-Za-z0-9_.-]{20,512}\z");}
 public static async Task<Reply> Http(int i,string prompt,string key){
 ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
 using(var h=new HttpClientHandler{AllowAutoRedirect=false})using(var c=new HttpClient(h)){
 c.Timeout=TimeSpan.FromSeconds(25);c.MaxResponseContentBufferSize=1024*1024;
 string url=i==0?"https://api.openai.com/v1/responses":"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent";
 using(var q=new HttpRequestMessage(HttpMethod.Post,url)){
 if(i==0)q.Headers.Authorization=new AuthenticationHeaderValue("Bearer",key);else q.Headers.Add("x-goog-api-key",key);key=null;
 object body=i==0?(object)new Dictionary<string,object>{{"model","gpt-6.1-terra"},{"input",prompt},{"reasoning",new Dictionary<string,object>{{"effort","none"}}},{"max_output_tokens",32},{"store",false},{"tools",new object[0]}}:new Dictionary<string,object>{{"contents",new object[]{new Dictionary<string,object>{{"role","user"},{"parts",new object[]{new Dictionary<string,object>{{"text",prompt}}}}}}},{"generationConfig",new Dictionary<string,object>{{"maxOutputTokens",64}}}};
 q.Content=new StringContent(J.Serialize(body),Encoding.UTF8,"application/json");
 using(var resp=await c.SendAsync(q)){int status=(int)resp.StatusCode;return new Reply{code=status,value=status==200?(i==0?ParseOpen(await resp.Content.ReadAsStringAsync()):ParseGem(await resp.Content.ReadAsStringAsync())):""};}
 }
 }}
 public static Task<Reply> Claude(string prompt,string dir){return Task.Run(delegate{
 if(!Regex.IsMatch(prompt,@"\A[A-Za-z0-9 .,:;+\-]+\z"))return new Reply{code=0,value=""};
 string exe=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),@".local\bin\claude.exe");if(!File.Exists(exe))return new Reply{code=0,value=""};
 var psi=new ProcessStartInfo(exe,"--print --setting-sources=local --strict-mcp-config --tools= --disable-slash-commands --no-session-persistence --permission-mode dontAsk --model haiku --output-format json --system-prompt \"Return only the specified literal token. No tools or file operations.\" \""+prompt+"\""){WorkingDirectory=dir,UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true};
 psi.EnvironmentVariables.Remove("ANTHROPIC_API_KEY");psi.EnvironmentVariables.Remove("ANTHROPIC_AUTH_TOKEN");psi.EnvironmentVariables.Remove("CLAUDE_CODE_OAUTH_TOKEN");
 using(var p=Process.Start(psi)){var stdout=p.StandardOutput.ReadToEndAsync();var stderr=p.StandardError.ReadToEndAsync();if(!p.WaitForExit(35000)){try{p.Kill();}catch{}return new Reply{code=0,value=""};}if(!Task.WaitAll(new Task[]{stdout,stderr},2000)||p.ExitCode!=0||stdout.Result.Length>1048576)return new Reply{code=0,value=""};return new Reply{code=200,value=ParseClaude(stdout.Result)};}
 });}
}
sealed class TeamForm:Form{
 public readonly TextBox Open=new TextBox(),Gem=new TextBox();public readonly CheckBox Consent=new CheckBox();public readonly Button Go=new Button(),Stop=new Button();readonly TextBox Log=new TextBox();bool running,stop;
 readonly string root=AppDomain.CurrentDomain.BaseDirectory;string LockPath{get{return Path.Combine(root,"team_once.lock");}}
 public TeamForm(){Text="OLIMA Forge R6 | 3 AI 공동 작업";Font=new Font("Malgun Gothic",10);ClientSize=new Size(710,532);StartPosition=FormStartPosition.CenterScreen;FormBorderStyle=FormBorderStyle.FixedDialog;MaximizeBox=false;BackColor=Color.FromArgb(236,242,252);
 LabelAt("OLIMA Forge · 공동 작업 검증",16,13,670,32,18);
 LabelAt("실제 요청은 각 모델 최대 1회. 가상 에셋 설계만 전달.",20,53,670,27,10);
 LabelAt("ChatGPT API 키",20,85,175,25,10);SetupKey(Open,203,85);
 LabelAt("Gemini API 키",20,122,175,25,10);SetupKey(Gem,203,122);
 LabelAt("Claude : 기존 로그인 구독 사용 (별도 키 입력 없음)",20,159,670,28,10);
 Consent.Text="OpenAI 잔여 크레딧 / Gemini 무료 요금제 / Claude 추가 사용 OFF를 확인했고,\n각 모델 최대 한 번의 가상 공동 작업 요청을 승인합니다. 키는 저장하지 않습니다.";
 Consent.SetBounds(20,189,675,63);Controls.Add(Consent);
 Go.Text="공동 작업 1회 시작";Go.SetBounds(20,261,205,40);Controls.Add(Go);
 Stop.Text="다음 단계 중단";Stop.SetBounds(238,261,167,40);Stop.Enabled=false;Controls.Add(Stop);
 Log.Multiline=true;Log.ReadOnly=true;Log.ScrollBars=ScrollBars.Vertical;Log.SetBounds(20,318,670,194);Controls.Add(Log);ShowLine("대기 중 · 아직 외부 요청 없음");
 Go.Click+=async delegate{await RunLive();};Stop.Click+=delegate{stop=true;Stop.Enabled=false;ShowLine("중단 요청: 현재 전송된 요청은 끝날 수 있지만 다음 요청은 안 보냅니다.");};
 FormClosing+=delegate(object s,FormClosingEventArgs e){if(running){e.Cancel=true;stop=true;}else{Open.Clear();Gem.Clear();}};
 if(File.Exists(LockPath)){Go.Enabled=false;ShowLine("이미 사용한 1회 검증판입니다.");}
 }
 void LabelAt(string text,int x,int y,int w,int h,int size){var l=new Label{Text=text,Font=new Font("Malgun Gothic",size),Location=new Point(x,y),Size=new Size(w,h)};Controls.Add(l);}
 void SetupKey(TextBox t,int x,int y){t.SetBounds(x,y,485,29);t.UseSystemPasswordChar=true;t.ShortcutsEnabled=true;t.MaxLength=512;Controls.Add(t);}
 public void ShowLine(string s){Log.AppendText(DateTime.Now.ToString("HH:mm:ss")+"  "+s+Environment.NewLine);}
 async Task RunLive(){
 if(running||!Consent.Checked){ShowLine("비용 조건과 1회 승인에 체크하세요.");return;}
 string a=Open.Text.Trim(),b=Gem.Text.Trim();if(!Team.ValidOpen(a)||!Team.ValidGem(b)){ShowLine("두 전체 키를 각각 해당 칸에 붙여 넣으세요.");return;}
 try{using(var f=new FileStream(LockPath,FileMode.CreateNew,FileAccess.Write,FileShare.None)){} }catch{ShowLine("1회 제한: 이미 시작했거나 잠금 생성 실패.");Go.Enabled=false;return;}
 running=true;Go.Enabled=false;Stop.Enabled=true;Consent.Enabled=false;Open.Clear();Gem.Clear();Open.Enabled=false;Gem.Enabled=false;
 var dir=Path.Combine(root,"claude_empty");Directory.CreateDirectory(dir);
 var run=await Team.Execute(async delegate(int i,string prompt){if(i==0){var k=a;a=null;return await Team.Http(i,prompt,k);}if(i==1){var k=b;b=null;return await Team.Http(i,prompt,k);}return await Team.Claude(prompt,dir);},()=>stop,ShowLine);
 a=null;b=null;running=false;Stop.Enabled=false;string status=run.result;
 var receipt=new Dictionary<string,object>{{"scope","synthetic shared planning, not engine execution"},{"actual_attempt",true},{"status",status},{"stages",run.stages},{"private_data_sent",false},{"key_persisted",false},{"user_attested_free_only",true},{"max_per_provider",1}};
 try{using(var f=new FileStream(Path.Combine(root,"team_receipt.json"),FileMode.CreateNew))using(var w=new StreamWriter(f,new UTF8Encoding(false)))w.Write(new JavaScriptSerializer().Serialize(receipt));ShowLine("결과: "+status+" · 증빙 저장됨");}catch{ShowLine("결과: "+status+" · 증빙 저장 실패");}
 }
}
static class Program{
 [STAThread]static int Main(string[] args){Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);if(args.Length==1&&args[0]=="--selftest")return Check();Application.Run(new TeamForm());return 0;}
 static int Check(){
 using(var f=new TeamForm()){f.CreateControl();f.Open.Paste("sk-DUMMY_NOT_REAL_123456789");f.Gem.Paste("DUMMY_GEMINI_NOT_REAL_123456789");if(!f.Open.UseSystemPasswordChar||!f.Gem.UseSystemPasswordChar||f.Consent.Checked||!Team.ValidOpen(f.Open.Text)||!Team.ValidGem(f.Gem.Text))return 10;f.Open.Clear();f.Gem.Clear();}
 if(Team.ValidOpen("x")||Team.ValidGem("sk-ABC12345678901234567890"))return 11;
 if(Team.ParseOpen("{\"status\":\"completed\",\"output\":[{\"type\":\"message\",\"role\":\"assistant\",\"content\":[{\"type\":\"output_text\",\"text\":\"A\"}]}]}")!="A")return 12;
 if(Team.ParseGem("{\"candidates\":[{\"finishReason\":\"STOP\",\"content\":{\"parts\":[{\"text\":\"OK\"}]}}]}")!="OK")return 13;
 if(Team.ParseClaude("{\"subtype\":\"success\",\"is_error\":false,\"num_turns\":1,\"result\":\"PASS\"}")!="PASS")return 14;
 int n=0;var x=Team.Execute((i,p)=>{n++;if(i==1&&!p.Contains("selected A"))throw new Exception();if(i==2&&!p.Contains("review OK"))throw new Exception();return Task.FromResult(new Team.Reply{code=200,value=new[]{"A","OK","PASS"}[i]});},()=>false,s=>{}).GetAwaiter().GetResult();
 if(n!=3||x.result!="PASS_TYPED_SHARED_PLANNING"||x.stages.Count!=3)return 15;
 n=0;x=Team.Execute((i,p)=>{n++;return Task.FromResult(new Team.Reply{code=200,value="A;INJECT"});},()=>false,s=>{}).GetAwaiter().GetResult();if(n!=1||x.result!="HOLD")return 16;
 n=0;x=Team.Execute((i,p)=>{n++;return Task.FromResult(new Team.Reply{code=200,value="A"});},()=>n>0,s=>{}).GetAwaiter().GetResult();if(n!=1||x.result!="STOPPED")return 17;
 n=0;x=Team.Execute((i,p)=>{n++;return Task.FromResult(new Team.Reply{code=200,value=i==0?"A":"HOLD"});},()=>false,s=>{}).GetAwaiter().GetResult();if(n!=2||x.result!="HOLD")return 18;
 if(File.Exists(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"team_once.lock")))return 19;return 0;
 }
}