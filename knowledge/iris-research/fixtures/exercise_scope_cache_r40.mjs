import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";
import {webcrypto,createHash} from "node:crypto";
const here=new URL("./",import.meta.url);
const target="https://lab.example.invalid/iris-core-runtime/lab/continuation-r36.html";
const original=fs.readFileSync(new URL("continuation-client-r36.html",here));
const src=fs.readFileSync(new URL("sw-r40.js",here),"utf8");
const sha=x=>createHash("sha256").update(x).digest("hex");
function setup(){
 const handlers=new Map(), data=new Map();let network="valid",reads=0,writes=0;
 const cache={put:async(k,r)=>{writes++;data.set(k,r.clone())},match:async(k)=>data.get(k)?.clone()};
 const ctx=vm.createContext({self:{location:{href:target.replace("continuation-r36.html","sw-r40.js")},addEventListener:(n,f)=>handlers.set(n,f)},URL,Response,crypto:webcrypto,Uint8Array,Array,caches:{open:async()=>cache},fetch:async u=>{reads++;assert.equal(u,target);if(network==="offline")throw Error("offline");return new Response(network==="valid"?original:"tampered",{headers:{"Content-Type":"text/html","X-Test-Header":"unchanged"}})}});
 vm.runInContext(src,ctx);
 return{data,setNetwork:v=>network=v,get reads(){return reads},get writes(){return writes},install:()=>{let p;handlers.get("install")({waitUntil:v=>p=v});return p},navigate:(url=target,method="GET",mode="navigate")=>{let p;handlers.get("fetch")({request:{url,method,mode},respondWith:v=>p=v});return p}};
}
const results=[];
async function run(name,fn){try{await fn();results.push({name,pass:true})}catch(e){results.push({name,pass:false,error:e.message})}}
await run("install exact pinned snapshot; preserves headers",async()=>{const h=setup();await h.install();assert.equal(h.writes,1);let r=await h.data.get(target).clone();assert.deepEqual(Buffer.from(await r.arrayBuffer()),original);assert.equal(r.headers.get("X-Test-Header"),"unchanged")});
await run("wrong bytes during install never committed",async()=>{const h=setup();h.setNetwork("tampered");await assert.rejects(h.install(),/LAB_ASSET_PIN_MISMATCH/);assert.equal(h.writes,0)});
await run("cached navigation offline returns exact pin",async()=>{const h=setup();await h.install();h.setNetwork("offline");let r=await h.navigate();assert.equal(r.status,200);assert.deepEqual(Buffer.from(await r.arrayBuffer()),original);assert.equal(h.reads,1)});
await run("tampered cache plus offline refuses to serve",async()=>{const h=setup();await h.install();h.data.set(target,new Response("tampered"));h.setNetwork("offline");assert.equal((await h.navigate()).status,503)});
await run("cache miss plus network mismatch refuses to serve",async()=>{const h=setup();h.setNetwork("tampered");assert.equal((await h.navigate()).status,503);assert.equal(h.writes,0)});
await run("cache missing plus exact network repair",async()=>{const h=setup();assert.deepEqual(Buffer.from(await (await h.navigate()).arrayBuffer()),original);assert.equal(h.writes,1)});
await run("console/other origin/query/method never intercepted",async()=>{const h=setup();for(const a of [["https://lab.example.invalid/iris-core-runtime/"],["https://other.example.invalid/iris-core-runtime/lab/continuation-r36.html"],[target+"?x=1"],[target,"POST"],[target,"GET","cors"]])assert.equal(h.navigate(...a),undefined);assert.equal(h.reads,0)});
console.log(JSON.stringify({classification:"PUBLIC_LAB_ONLY",execution:"actual SW script in Node VM, simulated CacheStorage/fetch/event APIs, real WebCrypto/Response",html_sha256:sha(original),worker_sha256:sha(src),browser_device_tested:false,results,pass:results.filter(x=>x.pass).length,total:results.length},null,2));
if(results.some(x=>!x.pass))process.exitCode=1;
