import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";
import {webcrypto} from "node:crypto";
const root=process.argv[2];
const passes=[];
function harness(file,initial){
 const elements=new Map(), calls=[], queue=[];
 const el=id=>{
  if(!elements.has(id))elements.set(id,{value:initial[id]||"",textContent:"",className:"",disabled:false,style:{},addEventListener(){},replaceChildren(){},append(){},focus(){}});
  return elements.get(id);
 };
 const location={protocol:"https:",origin:"https://synthetic.invalid",pathname:"/command.html",search:""};
 const ctx=vm.createContext({document:{getElementById:el,createElement:()=>el("dummy"),querySelectorAll:()=>[]},
  window:{location,addEventListener(){}},location,navigator:{},crypto:webcrypto,URL,URLSearchParams,btoa,Uint8Array,TextEncoder,AbortController,setTimeout,clearTimeout,
  fetch:async(url,opts={})=>{
   if(url==="./tools.json")return response(200,{tools:[]});
   calls.push({url,body:typeof opts.body==="string"?JSON.parse(opts.body):opts.body?.toString(),authorization:opts.headers?.Authorization});
   assert(queue.length,"unexpected outbound call");
   const next=queue.shift();if(next instanceof Error)throw next;return next;
  }});
 vm.runInContext(readFileSync(root+"/web/"+file,"utf8"),ctx,{filename:file});
 return {el,calls,queue,run:code=>vm.runInContext(code,ctx)};
}
function response(status,body){return {status,ok:status>=200&&status<300,json:async()=>body}}
const clean={success:true,status:"succeeded",selected_route:"primary",prior_effect_unresolved:false,output_retention:{status:"RETAINED_LOCAL"}};
const ack={success:false,status:"recovery_pending",prior_effect_unresolved:true,recovery:{cause:"ROUTE_ACKNOWLEDGED_OUTPUT_UNAVAILABLE"}};
const uncertain={...clean,prior_effect_unresolved:true};
const desktop=harness("app.js",{"api-base":"https://synthetic.invalid","api-token":"dummy","scope-id":"lab","request-body":JSON.stringify({evidence_id:"",payload:{operation:"dummy"}})});
desktop.queue.push(new Error("response lost"));
await desktop.run("dispatch()");
const first=desktop.calls[0].body;
assert.deepEqual(Object.keys(first).sort(),["evidence_id","payload","scope_id"]);
assert(first.evidence_id.startsWith("web-"));assert.equal(JSON.parse(desktop.el("response-output").textContent).status,"dispatch_outcome_unknown");
desktop.queue.push(response(200,ack));await desktop.run("dispatch()");
assert.deepEqual(desktop.calls[1].body,first);assert.match(desktop.el("dispatch-feedback").textContent,/acknowledged/);
passes.push("desktop exact contract and retained ID after lost response");
desktop.queue.push(response(200,{...uncertain}));await desktop.run("dispatch()");assert.match(desktop.el("dispatch-feedback").className,/warning/);assert.match(desktop.el("dispatch-feedback").textContent,/prior effect/);
desktop.queue.push(response(200,{success:true,selected_route:"primary"}));await desktop.run("dispatch()");assert.match(desktop.el("dispatch-feedback").textContent,/not reported/);
desktop.queue.push(response(200,{...clean,output_retention:{status:"REMOTE_RESULT_OWNER_UNBOUND"}}));await desktop.run("dispatch()");assert.match(desktop.el("dispatch-feedback").textContent,/REMOTE_RESULT_OWNER_UNBOUND/);
desktop.queue.push(response(200,clean));await desktop.run("dispatch()");assert.match(desktop.el("dispatch-feedback").className,/success/);
passes.push("desktop distinct acknowledged/prior effect/legacy/retention statuses");
desktop.el("scope-id").value="other";const count=desktop.calls.length;await desktop.run("dispatch()");assert.equal(desktop.calls.length,count);
desktop.el("request-body").value=JSON.stringify({evidence_id:"",payload:{operation:"new"}});
desktop.queue.push(response(200,clean));await desktop.run("dispatch()");assert.notEqual(desktop.calls.at(-1).body.evidence_id,first.evidence_id);
desktop.el("request-body").value=JSON.stringify({payload:{},routes:{}});await desktop.run("dispatch()");assert.equal(desktop.calls.length,count+1);
passes.push("desktop new explicit identity and invalid caller routes rejected locally");
const mobile=harness("command.js",{api:"https://synthetic.invalid///",token:"dummy",scope:"lab",command:"synthetic work"});
assert.equal(mobile.run("base()"),"https://synthetic.invalid");assert.equal(mobile.run("b64url(new Uint8Array([251,255]))"),"-_8");
mobile.queue.push(new Error("response lost"));await mobile.run("send()");const original=mobile.calls.at(-1).body;
assert.equal(JSON.parse(mobile.el("result").textContent).status,"command_outcome_unknown");
mobile.el("command").value="อ่านหลักฐาน";mobile.queue.push(response(200,{mode:"evidence"}));await mobile.run("send()");
mobile.el("command").value="synthetic work";mobile.queue.push(response(200,{mode:"dispatch",...ack}));await mobile.run("send()");
assert.deepEqual(mobile.calls.at(-1).body,original);assert.match(mobile.el("message").className,/warning/);
passes.push("mobile script parses, correct PKCE base64url; read evidence then original identity reused");
mobile.queue.push(response(200,{mode:"dispatch",...uncertain}));await mobile.run("send()");assert.match(mobile.el("message").className,/warning/);
mobile.queue.push(response(200,{mode:"dispatch",success:true}));await mobile.run("send()");assert.match(mobile.el("message").className,/warning/);
mobile.queue.push(response(200,{mode:"dispatch",...clean}));await mobile.run("send()");assert.match(mobile.el("message").className,/success/);
mobile.run("newWork()");mobile.queue.push(response(200,{mode:"dispatch",...clean}));await mobile.run("send()");
assert.notEqual(mobile.calls.at(-1).body.evidence_id,original.evidence_id);passes.push("mobile explicit new work and status distinctions");
mobile.run("refreshToken='dummy-refresh';accessToken='dummy-access'");
mobile.queue.push(response(401,{}),response(200,{access_token:"new-dummy",refresh_token:"another-dummy"}),response(200,{mode:"dispatch",...clean}));
await mobile.run("send()");const [before,refresh,after]=mobile.calls.slice(-3);assert.deepEqual(before.body,after.body);assert.equal(refresh.url,"https://synthetic.invalid/oauth/token");assert.equal(after.authorization,"Bearer new-dummy");
passes.push("OAuth refresh keeps exact original command identity/body");
mobile.queue.push({status:200,ok:true,json:async()=>{throw new SyntaxError("missing JSON")}});await mobile.run("send()");
assert.equal(JSON.parse(mobile.el("result").textContent).status,"command_outcome_unknown");
assert.equal(mobile.calls.at(-1).body.evidence_id,after.body.evidence_id);
passes.push("non-JSON received response does not claim BLOCKED or create another identity");
console.log(JSON.stringify({status:"PASS",cases:passes,count:passes.length,scope:"Actual console scripts in local Node VM synthetic DOM, HTTP and OAuth, no network/provider"},null,2));
