import fs from "node:fs";
import vm from "node:vm";
import {webcrypto,createHash} from "node:crypto";
import assert from "node:assert/strict";
const here=new URL("./",import.meta.url);
const original=fs.readFileSync(new URL("continuation-client-r36.html",here));
const html=fs.readFileSync(new URL("offline-enable-r41.html",here),"utf8");
const script=html.match(/<script type="module">([\s\S]*?)<\/script>/)[1];
const base="https://lab.example.invalid/iris-core-runtime/lab/";
const GOOD={scope:base,active:{state:"activated",scriptURL:base+"sw-r40.js"}};
const HASH="5a4e49a4da795d9249d40d6c8e695d89df3aee47148e637ab180eebfb9e723e4";
const sha=b=>createHash("sha256").update(b).digest("hex");
function setup({cache="valid",reg=GOOD,persisted=false,grant=false,secure=true,storage=true}={}){
 let current=cache,pcalls=0,matchCalls=0;
 const nodes=Object.fromEntries(["enable","state","open","check","persist","readiness"].map(id=>["#"+id,{hidden:id==="open",textContent:"",disabled:false}]));
 const nav={serviceWorker:{getRegistration:async u=>{assert.equal(u,base+"continuation-r36.html");return reg},register:async()=>reg}};
 if(storage)nav.storage={persisted:async()=>persisted,estimate:async()=>({usage:123,quota:456}),persist:async()=>{pcalls++;persisted=grant;return grant}};
 const ctx=vm.createContext({document:{querySelector:s=>nodes[s]},location:{href:base+"offline-enable-r41.html"},URL,crypto:webcrypto,Uint8Array,Response,Array,isSecureContext:secure,navigator:nav,caches:{match:async(u,o)=>{matchCalls++;assert.equal(u,base+"continuation-r36.html");assert.equal(o.cacheName,"iris-lab-continuation-sha256-"+HASH);return current==="missing"?undefined:current==="invalid"?new Response("bad",{status:503}):new Response(current==="valid"?original:"bad")},open:()=>{throw Error("readiness must not open/create cache")}},setTimeout,clearTimeout});
 vm.runInContext(script,ctx);
 return{nodes,setCache:c=>current=c,get pcalls(){return pcalls},get matchCalls(){return matchCalls},check:async()=>{await nodes["#check"].onclick();return JSON.parse(nodes["#readiness"].textContent)},persist:async()=>{await nodes["#persist"].onclick();return JSON.parse(nodes["#readiness"].textContent)},enable:async()=>{await nodes["#enable"].onclick();return JSON.parse(nodes["#readiness"].textContent)}};
}
const tests=[];
async function run(name,fn){try{await fn();tests.push({name,pass:true})}catch(e){tests.push({name,pass:false,error:e.message})}}
await run("exact cache and active worker exposes link without persistence request",async()=>{const h=setup(),r=await h.check();assert.equal(r.cache_status,"CACHED_EXACT_BYTES_MATCH");assert.equal(r.cached_bytes,5017);assert.equal(r.storage_persisted,false);assert.equal(r.device_offline_verified,false);assert.equal(h.nodes["#open"].hidden,false);assert.equal(h.pcalls,0)});
await run("active worker after eviction hides old link",async()=>{const h=setup();await h.check();h.setCache("missing");let r=await h.check();assert.equal(r.worker_active,true);assert.equal(r.cache_status,"CACHE_MISS_OR_EVICTED");assert.equal(h.nodes["#open"].hidden,true);assert.equal(h.pcalls,0)});
await run("corrupt cache cannot enable link",async()=>{const h=setup({cache:"corrupt"}),r=await h.check();assert.equal(r.cache_status,"CACHE_PIN_MISMATCH");assert.equal(h.nodes["#open"].hidden,true)});
await run("valid bytes with wrong worker scope cannot enable link",async()=>{const h=setup({reg:{...GOOD,scope:"https://lab.example.invalid/"}}),r=await h.check();assert.equal(r.cache_status,"CACHED_EXACT_BYTES_MATCH");assert.equal(r.worker_active,false);assert.equal(h.nodes["#open"].hidden,true)});
await run("explicit persistence grant does not prove cache available",async()=>{const h=setup({cache:"missing",grant:true}),r=await h.persist();assert.equal(h.pcalls,1);assert.equal(r.persist_request_result,"GRANTED");assert.equal(r.storage_persisted,true);assert.equal(r.cache_status,"CACHE_MISS_OR_EVICTED");assert.equal(r.device_offline_verified,false);assert.equal(h.nodes["#open"].hidden,true)});
await run("explicit persistence refusal retains valid cache snapshot",async()=>{const h=setup({grant:false}),r=await h.persist();assert.equal(h.pcalls,1);assert.equal(r.persist_request_result,"DECLINED");assert.equal(r.cache_status,"CACHED_EXACT_BYTES_MATCH");assert.equal(h.nodes["#open"].hidden,false)});
await run("registration active but missing cache does not expose link",async()=>{const h=setup({cache:"missing"}),r=await h.enable();assert.equal(r.worker_active,true);assert.equal(h.nodes["#open"].hidden,true)});
await run("storage API absent remains unknown, not false or permission request",async()=>{const h=setup({storage:false}),r=await h.check();assert.equal(r.storage_persisted,null);assert.equal(r.storage_quota_bytes,null);assert.equal(h.pcalls,0);assert.equal(h.nodes["#open"].hidden,false)});
console.log(JSON.stringify({classification:"PUBLIC_LAB_ONLY",execution:"actual opt-in page script in Node VM; mocked DOM, registration, CacheStorage, StorageManager; real WebCrypto/Response",page_sha256:sha(Buffer.from(html)),unchanged_target_sha256:sha(original),browser_device_tested:false,results:tests,pass:tests.filter(x=>x.pass).length,total:tests.length},null,2));
if(tests.some(x=>!x.pass))process.exitCode=1;
